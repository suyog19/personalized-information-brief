"""Standalone Research evaluation (#216); offline by default, no PIB imports.

Mirrors brief_composer_evaluation: private immutable preparation, strict external
judging, explicit priced admission, retained receipts and no automatic retries.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import zipfile
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path, PurePosixPath
from typing import Any, TextIO

import httpx
import jsonschema

ROOT = Path(__file__).resolve().parent
MODEL = "gpt-6-sol"
MAX_OUTPUT_TOKENS = 6144
RUBRIC_SHA256 = "5981d630833a18c94c4751e8bc3a7eb57d97081a0f14992a1d59ce19c0a27bf6"
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
UNKNOWN = "INSUFFICIENT_INFORMATION"
ACTIONS = {"search", "search_parallel", "inspect", "retrieve_knowledge", "finish"}
DECISION_FIELDS = {
    "source_access",
    "pdf_inspection_version",
    "inspection_feedback_version",
    "gap_recovery",
    "gap_requirement_refs",
    "gap_recovery_closure",
    "world_authority_version",
    "discovery_catalog_version",
    "discovery_capabilities",
    "historical_source_leads",
    "new_world_identity_refs",
    "world_knowledge_available",
    "world_context",
    "intent",
    "run_ref",
    "historical_context",
    "discovery_available",
    "source_scopes",
    "original_dialogue",
    "dialogue_status",
    "dialogue_limitations",
    "observations",
    "inspection_windows",
    "candidates",
    "history",
    "evaluator_objections",
    "remaining_actions",
    "observed_at",
    "advisory",
    "focused_scope",
    "curated_sources",
    "curated_source_selection",
    "curated_source_conditions",
    "directory_catalog",
    "directory_gap_search_available",
    "specialization_catalog",
    "selected_specializations",
    "locator_judgment_version",
    "correction_feedback",
    "correction_context",
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encoded(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def read(path: Path) -> Any:
    data = path.read_bytes()
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("input file exceeds local size bound")
    return json.loads(
        data.decode("utf-16") if data.startswith(b"\xff\xfe") else data.decode("utf-8-sig")
    )


def checked_private_path(path: Path) -> os.stat_result:
    info = path.lstat()
    if (
        stat.S_ISLNK(info.st_mode)
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        or not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))
        or (stat.S_ISREG(info.st_mode) and info.st_nlink != 1)
    ):
        raise ValueError("private artifacts cannot be links or special files")
    return info


def protect(path: Path, *, recursive: bool = False) -> None:
    """Restrict local artifacts, without changing their contents or PIB policy."""
    info = checked_private_path(path)
    if os.name == "nt":
        # Replace the DACL: merely removing inheritance leaves explicit foreign grants.
        script = """$ErrorActionPreference = 'Stop'
$path = '__PRIVATE_PATH__'
$sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$items = @(Get-Item -LiteralPath $path -Force)
if (__RECURSIVE__) {
    $items += @(Get-ChildItem -LiteralPath $path -Recurse -Force)
}
foreach ($item in $items) {
if ($item.PSIsContainer) {
    $acl = New-Object System.Security.AccessControl.DirectorySecurity
    $inherit = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
} else {
    $acl = New-Object System.Security.AccessControl.FileSecurity
    $inherit = [System.Security.AccessControl.InheritanceFlags]::None
}
$acl.SetOwner($sid)
$acl.SetAccessRuleProtection($true, $false)
$rule = New-Object System.Security.AccessControl.FileSystemAccessRule(
    $sid, 'FullControl', $inherit, 'None', 'Allow')
$acl.AddAccessRule($rule)
$item.SetAccessControl($acl)
}
"""
        script = script.replace("__RECURSIVE__", "$true" if recursive else "$false").replace(
            "__PRIVATE_PATH__", str(path).replace("'", "''")
        )
        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-EncodedCommand",
                base64.b64encode(script.encode("utf-16-le")).decode(),
            ],
            check=True,
            capture_output=True,
        )
    else:
        if sys.platform != "win32" and info.st_uid != os.getuid():
            raise ValueError("private artifacts must belong to the current user")
        if sys.platform == "darwin":
            subprocess.run(["chmod", "-N", str(path)], check=True, capture_output=True)
        path.chmod(0o700 if path.is_dir() else 0o600)


@contextmanager
def private_text(path: Path, *, exclusive: bool = True) -> Iterator[TextIO]:
    if path.exists() or path.is_symlink():
        protect(path)
    flags = os.O_WRONLY | os.O_CREAT | (os.O_EXCL if exclusive else os.O_TRUNC)
    descriptor = os.open(path, flags | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        # New Windows files inherit the owner-only DACL of their private parent.
        if os.name != "nt":
            protect(path)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as stream:
            descriptor = -1
            yield stream
    finally:
        if descriptor != -1:
            os.close(descriptor)


def save(path: Path, value: Any) -> None:
    with private_text(path) as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def retain(path: Path, value: Any) -> None:
    """Only identical preparation may be reused; never replace evidence."""
    if path.exists():
        if read(path) != value:
            raise ValueError("output contains different retained preparation")
    else:
        save(path, value)


def private_directory(path: Path) -> Path:
    if path.is_symlink() or (
        path.exists()
        and getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("private artifacts cannot use linked directories")
    resolved = path.resolve()
    if any((p / ".git").exists() for p in (resolved, *resolved.parents)):
        raise ValueError("evaluation artifacts must be outside Git checkouts")
    missing = [p for p in (resolved, *resolved.parents) if not p.exists()]
    for folder in reversed(missing):
        folder.mkdir(mode=0o700)
        protect(folder)
    children = list(resolved.rglob("*"))
    for child in children:
        checked_private_path(child)
    protect(resolved, recursive=True)
    if os.name != "nt":
        for child in children:
            protect(child)
    return resolved


def rubric() -> dict[str, Any]:
    raw = (ROOT / "rubric-v0.1.json").read_bytes()
    if digest(raw) != RUBRIC_SHA256:
        raise ValueError("rubric changed without a versioned digest update")
    value: dict[str, Any] = json.loads(raw)
    return value


def local_schema(value: Any) -> None:
    """No schema retrieval, including dynamic refs or nested remote base IDs."""
    if isinstance(value, dict):
        for key in ("$ref", "$dynamicRef", "$recursiveRef", "$id"):
            if key in value and not str(value[key]).startswith("#"):
                raise ValueError("external schema references/IDs are not supported")
        for child in value.values():
            local_schema(child)
    elif isinstance(value, list):
        for child in value:
            local_schema(child)


def resolve(document: Any, reference: str) -> Any:
    """Evidence citations are exact local JSON pointers, never URLs or fuzzy IDs."""
    if not reference.startswith("#/"):
        raise ValueError("evidence reference must be a local JSON pointer")
    current = document
    for token in reference[2:].split("/"):
        if re.search(r"~(?![01])", token):
            raise ValueError("invalid JSON pointer escape")
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(current, list):
            if not re.fullmatch(r"0|[1-9][0-9]*", token):
                raise ValueError("invalid array reference")
            current = current[int(token)]
        elif isinstance(current, dict):
            current = current[token]
        else:
            raise ValueError("reference descends into scalar")
    return current


def check(status: str, reason: str, refs: list[str] | None = None) -> dict[str, Any]:
    return {"status": status, "reason": reason, "evidence_refs": refs or []}


def mechanical(request: dict[str, Any], output: dict[str, Any]) -> dict[str, Any]:
    context = request["input"]
    schema = request["text"]["format"]["schema"]
    local_schema(schema)
    jsonschema.Draft202012Validator.check_schema(schema)
    options = schema.get("properties", {}).get("action", {}).get("enum")
    if not isinstance(options, list) or not options or not set(options) <= ACTIONS:
        raise ValueError("not a supported captured next-action schema")
    errors = sorted(
        jsonschema.Draft202012Validator(schema).iter_errors(output), key=lambda e: str(e.path)
    )
    checks = {
        "captured_schema": check(
            "FAIL" if errors else "PASS",
            "; ".join(f"{list(e.path)}: {e.message}" for e in errors) or "Matches captured schema.",
            ["#/request/text/format/schema", "#/selected_output"],
        )
    }
    action = output.get("action")
    args_ok = action in ACTIONS
    if action == "inspect":
        args_ok = (
            isinstance(output.get("url"), str)
            and bool(re.match(r"^https?://", output["url"]))
            and type(output.get("offset")) is int
            and output["offset"] >= 0
        )
    elif action == "search":
        args_ok = isinstance(output.get("query"), str) and bool(output["query"].strip())
    elif action == "search_parallel":
        choices = output.get("discovery_choices")
        args_ok = (
            isinstance(choices, list)
            and 2 <= len(choices) <= 3
            and all(
                isinstance(c, dict) and isinstance(c.get("query"), str) and bool(c["query"].strip())
                for c in choices
            )
        )
    elif action == "retrieve_knowledge":
        args_ok = isinstance(output.get("knowledge_query"), dict)
    checks["action_arguments"] = check(
        "PASS" if args_ok else "FAIL", "Action-specific required arguments.", ["#/selected_output"]
    )
    allowance = context.get("remaining_actions")
    parallel = output.get("discovery_choices")
    needed = len(parallel) if action == "search_parallel" and isinstance(parallel, list) else 1
    checks["action_allowance"] = check(
        "PASS"
        if action == "finish"
        else UNKNOWN
        if type(allowance) is not int
        else "PASS"
        if allowance >= needed
        else "FAIL",
        "Only the captured allowance is checked; future recovery is not guaranteed.",
        ["#/request/input", "#/selected_output"],
    )
    if action in {"search", "search_parallel"}:
        choices = (
            parallel if action == "search_parallel" and isinstance(parallel, list) else [output]
        )
        catalog = context.get("discovery_capabilities")
        offered = {c.get("capability_ref") for c in catalog or [] if isinstance(c, dict)}
        refs = [c.get("discovery_capability_ref") for c in choices if isinstance(c, dict)]
        if context.get("discovery_available") is False:
            status = "FAIL"
        elif catalog is None:
            status = UNKNOWN
        elif not refs or any(not ref or ref not in offered for ref in refs):
            status = "FAIL"
        else:
            status = "PASS"
            for choice in choices:
                cap = next(
                    c
                    for c in catalog
                    if c.get("capability_ref") == choice.get("discovery_capability_ref")
                )
                contract = cap.get("argument_contract")
                registry, provider = choice.get("registry_options"), choice.get("provider_options")
                if contract == "metadata-query-v0.1" and (
                    registry is not None or provider is not None
                ):
                    status = "FAIL"
                elif contract == "registry-query-v0.1" and (
                    not isinstance(registry, dict)
                    or provider is not None
                    or registry.get("collection") not in {"publications", "notices"}
                    or registry.get("record_kind") not in {"primary", "amendment"}
                ):
                    status = "FAIL"
                elif contract and contract not in {"metadata-query-v0.1", "registry-query-v0.1"}:
                    provider_name = str(contract).removesuffix("-query-v0.1").replace("-", "_")
                    selected_options = [k for k, v in (provider or {}).items() if v is not None]
                    if registry is not None or selected_options != [provider_name]:
                        status = "FAIL"
                elif not contract:
                    status = UNKNOWN
        checks["offered_capability"] = check(
            status,
            "Selected discovery must be in the captured offered catalog.",
            ["#/request/input", "#/selected_output"],
        )
    elif action == "retrieve_knowledge":
        enabled = context.get("world_knowledge_available")
        checks["offered_capability"] = check(
            "PASS" if enabled is True else "FAIL" if enabled is False else UNKNOWN,
            "Captured World retrieval capability.",
            ["#/request/input"],
        )
    else:
        checks["offered_capability"] = check("N/A", "No discovery/knowledge operation selected.")
    checks["source_navigation"] = check("N/A", "No inspection selected.")
    if action == "inspect":
        url = output.get("url")
        candidates = context.get("candidates", [])
        denied = any(
            c.get("url") == url and c.get("eligibility") == "DENIED"
            for c in candidates
            if isinstance(c, dict)
        )
        observations = {o.get("observation_ref"): o for o in context.get("observations", [])}
        windows = [
            w
            for w in context.get("inspection_windows", [])
            if observations.get(w.get("observation_ref"), {}).get("source_url") == url
        ]
        section = output.get("section")
        menus = [s for w in windows for s in w.get("sections", [])]
        for h in context.get("history", []):
            attempt = h.get("inspection") or {}
            if (attempt.get("request") or {}).get("url") == url:
                menus.extend(attempt.get("sections", []))
        if denied:
            status, reason = "FAIL", "Selected candidate is explicitly denied."
        elif section is not None:
            status = "PASS" if section in menus else "FAIL" if menus else UNKNOWN
            reason = (
                "Exact section against supplied source-specific menus; "
                "absent menus establish no known heading."
            )
        elif windows:
            total = max((w.get("total_characters", 0) for w in windows), default=0)
            offset = output.get("offset")
            frontier = max((w.get("continuation_offset", 0) for w in windows), default=0)
            status = (
                "FAIL"
                if type(offset) is not int or offset < 0 or (total and offset >= total)
                else "PASS"
            )
            if frontier and type(offset) is int and offset > frontier:
                status = "FAIL"
            reason = "Offset is within known source length; semantic usefulness needs judgment."
        else:
            status, reason = (
                UNKNOWN,
                "No source-specific navigation supplied; URL is not verified evidence.",
            )
        checks["source_navigation"] = check(
            status, reason, ["#/request/input", "#/selected_output"]
        )
    recovery = context.get("gap_recovery")
    if recovery is None:
        checks["recovery_scope"] = check("N/A", "Not a recovery decision.")
    elif action == "finish":
        checks["recovery_scope"] = check("N/A", "Recovery finish acquires nothing.")
    else:
        requirements = recovery.get("requirements", [])
        eligible = {
            r.get("requirement_ref")
            for r in requirements
            if r.get("material")
            and r.get("status") not in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
        }
        aligned = context.get("gap_requirement_refs")
        if aligned is not None:
            eligible |= {
                ref
                for ref, r in zip(aligned, requirements, strict=False)
                if ref
                and r.get("material")
                and r.get("status") not in {"ESTABLISHED", "REPORTING_OMISSION_ESTABLISHED"}
            }
        eligible.discard(None)
        selected = output.get("requirement_refs")
        if not eligible:
            status = UNKNOWN  # Legacy recovery uses literal gap strings instead of typed refs.
        else:
            status = (
                "PASS"
                if isinstance(selected, list) and selected and set(selected) <= eligible
                else "FAIL"
            )
        if context.get("gap_recovery_closure"):
            status = "FAIL"
        checks["recovery_scope"] = check(
            status,
            "Only offered eligible recovery requirements.",
            ["#/request/input/gap_recovery", "#/selected_output"],
        )
    checks["current_dispatch_authority"] = check(
        UNKNOWN,
        "Offline captures cannot establish current rights, finances or dispatch authority.",
    )
    return checks


def decision_context(request: Any, output: Any) -> dict[str, Any]:
    if not isinstance(request, dict) or not isinstance(output, dict):
        raise ValueError("request and actual output must be JSON objects")
    inp = request.get("input")
    inp = json.loads(inp) if isinstance(inp, str) else inp
    if not isinstance(inp, dict) or not has_question(inp.get("intent")):
        raise ValueError("original input with accepted intent is required")
    if set(inp) - DECISION_FIELDS:
        raise ValueError("unknown input fields; refuse possible future-context leakage")
    schema = request["text"]["format"]["schema"]
    if not isinstance(request.get("instructions"), str):
        raise ValueError("original instructions are required")
    # No archive metadata, future calls, tool returns, reviews or labels enter this projection.
    captured = {
        "instructions": request["instructions"],
        "input": inp,
        "text": {"format": {"schema": schema}},
    }
    return {
        "level": "decision",
        "request": captured,
        "selected_output": output,
        "mechanical_checks": mechanical(captured, output),
    }


def has_question(value: Any) -> bool:
    """A canonical identity alone is not the accepted information need."""
    if not isinstance(value, dict):
        return False
    body = value.get("semantic_payload", value)
    if not isinstance(body, dict):
        return False
    question = body.get("goal") or body.get("exact_question") or body.get("question")
    if isinstance(question, dict):
        question = question.get("text")
    return isinstance(question, str) and bool(question.strip())


def result_context(bundle: Any) -> tuple[dict[str, Any], list[str]]:
    if not isinstance(bundle, dict):
        return {
            "level": "research",
            "research": {},
            "missing_material": ["retained research bundle"],
        }, ["retained research bundle"]
    required = ["accepted_need", "research_output", "observations", "history", "provenance"]
    missing = [key for key in required if key not in bundle or bundle[key] is None]
    research_output = bundle.get("research_output")
    if not isinstance(research_output, dict) or not isinstance(
        research_output.get("outcome"), dict
    ):
        missing.append("retained research_output.outcome")
    elif not isinstance(research_output.get("assessments"), list):
        missing.append("retained research_output.assessments")
    if not has_question(bundle.get("accepted_need")):
        missing.append("full accepted question; a canonical reference alone is insufficient")
    for key in ("observations", "history"):
        if key not in missing and not isinstance(bundle.get(key), list):
            missing.append(key + " list")
    if not isinstance(bundle.get("provenance"), dict) or not bundle["provenance"]:
        missing.append("retained artifact provenance")
    # Composer text, publication labels, prior judge scores and arbitrary extras are excluded.
    allowed = required + ["capabilities", "source_rights", "inspection_windows"]
    research = {key: bundle[key] for key in allowed if key in bundle}
    return {
        "level": "research",
        "research": research,
        "missing_material": sorted(set(missing)),
    }, missing


def build_request(level: str, context: dict[str, Any]) -> dict[str, Any]:
    definition = rubric()
    return {
        "model": MODEL,
        "instructions": definition["judge_instructions"],
        "input": json.dumps(context, ensure_ascii=False),
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "service_tier": "default",
        "store": False,
        "prompt_cache_options": {"mode": "explicit"},
        "text": {
            "format": {
                "type": "json_schema",
                "name": definition["schema_names"][level],
                "schema": definition["schemas"][level],
                "strict": True,
            }
        },
    }


def assessment_errors(value: Any, payload: dict[str, Any]) -> list[str]:
    errors = [
        e.message
        for e in jsonschema.Draft202012Validator(payload["text"]["format"]["schema"]).iter_errors(
            value
        )
    ]
    if errors:
        return errors
    context = json.loads(payload["input"])
    for metric, entry in value["metrics"].items():
        if type(entry["score"]) is int and entry["score"] <= 2 and not entry["concerns"]:
            errors.append(metric + ": low score requires concrete concerns")
        if entry["score"] == 5 and entry["concerns"]:
            errors.append(metric + ": score 5 conflicts with concerns")
        for concern in entry["concerns"]:
            if concern["alternative_applicable"] and (
                not concern["feasible_alternative"] or not concern["alternative_refs"]
            ):
                errors.append(metric + ": a better alternative needs visible feasibility evidence")
            if not concern["alternative_applicable"] and not concern["alternative_reason"]:
                errors.append(metric + ": explain why a feasible alternative is not applicable")

    def citations(node: Any) -> None:
        if isinstance(node, dict):
            for key, child in node.items():
                if key in {"evidence_refs", "alternative_refs"}:
                    for ref in child:
                        try:
                            resolve(context, ref)
                        except (ValueError, KeyError, IndexError, TypeError):
                            errors.append("Unresolvable evidence reference: " + ref)
                else:
                    citations(child)
        elif isinstance(node, list):
            for item in node:
                citations(item)

    citations(value)
    return errors


def capture_files(path: Path) -> dict[str, bytes]:
    """Read bounded local artifacts without extracting ZIPs or following archive paths."""
    files: dict[str, bytes] = {}
    if path.is_file():
        with zipfile.ZipFile(path) as archive:
            infos = archive.infolist()
            if len(infos) > 10000 or sum(i.file_size for i in infos) > MAX_ARCHIVE_BYTES:
                raise ValueError("archive exceeds local bounds")
            names: set[str] = set()
            for info in infos:
                name = PurePosixPath(info.filename)
                if (
                    name.is_absolute()
                    or ".." in name.parts
                    or "\\" in info.orig_filename
                    or "\x00" in info.orig_filename
                    or ":" in info.filename
                    or info.filename in names
                    or stat.S_ISLNK(info.external_attr >> 16)
                ):
                    raise ValueError("unsafe or duplicate archive member")
                names.add(info.filename)
                if info.file_size > MAX_FILE_BYTES:
                    raise ValueError("archive member exceeds local bound")
                if not info.is_dir() and name.suffix == ".json":
                    files[info.filename] = archive.read(info)
    elif path.is_dir():
        for child in sorted(path.rglob("*.json")):
            if child.is_symlink() or not child.resolve().is_relative_to(path.resolve()):
                raise ValueError("capture directory contains a link outside its root")
            body = child.read_bytes()
            if (
                len(body) > MAX_FILE_BYTES
                or sum(map(len, files.values())) + len(body) > MAX_ARCHIVE_BYTES
            ):
                raise ValueError("capture directory exceeds local bounds")
            files[child.relative_to(path).as_posix()] = body
    else:
        raise ValueError("capture ZIP or extracted directory does not exist")
    return files


def final_output(value: Any) -> Any:
    if isinstance(value, dict) and isinstance(value.get("output"), list):
        messages = [
            c["text"]
            for item in value["output"]
            if item.get("type") == "message"
            for c in item.get("content", [])
            if c.get("type") == "output_text"
        ]
        if len(messages) != 1 or value.get("status") != "completed":
            raise ValueError("captured provider response has no complete single final message")
        return json.loads(messages[0])
    return value


def load_captures(path: Path) -> list[dict[str, Any]]:
    files = capture_files(path)
    anchors = {
        "request.raw.json",
        "request.decoded.json",
        "request.json",
        "actual-output.json",
        "response.json",
        "capture-metadata.json",
        "missing-capture.json",
    }
    folders = sorted(
        {str(PurePosixPath(n).parent) for n in files if PurePosixPath(n).name in anchors}
    )
    captures: list[dict[str, Any]] = []
    seen: dict[str, str] = {}
    for folder in folders:

        def member(name: str, current_folder: str = folder) -> Any:
            key = str(PurePosixPath(current_folder) / name)
            return json.loads(files[key]) if key in files else None

        hashes = {n: digest(b) for n, b in files.items() if str(PurePosixPath(n).parent) == folder}
        record: dict[str, Any] = {
            "source_folder": folder,
            "source_hashes": hashes,
            "request": None,
            "output": None,
            "errors": [],
        }
        try:
            meta = member("capture-metadata.json") or {}
            raw = member("request.raw.json")
            decoded = member("request.decoded.json")
            request = raw if raw is not None else decoded
            if request is None:
                request = member("request.json")
            output = member("actual-output.json")
            if output is None:
                output = member("response.json")
            output = final_output(output)
            if raw is not None and decoded is not None:
                if {**raw, "input": json.loads(raw["input"])} != decoded:
                    raise ValueError("raw and decoded requests disagree")
            if raw is not None:
                expected = meta.get(
                    "original_request_expected_sha256", meta.get("original_request_sha256")
                )
                if expected and hashes[str(PurePosixPath(folder) / "request.raw.json")] != expected:
                    raise ValueError("original request hash mismatch")
            inp = request.get("input", {}) if isinstance(request, dict) else {}
            inp = json.loads(inp) if isinstance(inp, str) else inp
            run_ref = inp.get("run_ref") or meta.get("research_run_ref") or meta.get("run_ref")
            record.update(
                {
                    "request": request,
                    "output": output,
                    "run_ref": run_ref,
                    "case_id": meta.get("case_id") or PurePosixPath(folder).parent.name or folder,
                    "operation_ref": meta.get("operation_ref"),
                    "attempt": meta.get("attempt", 1),
                    "decision_step": meta.get("decision_step"),
                    "missing_capture": member("missing-capture.json"),
                }
            )
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            record["errors"].append(str(error))
        record.setdefault("case_id", folder)
        identity = f"{record.get('operation_ref') or folder}:attempt:{record.get('attempt', 1)}"
        fingerprint = digest(encoded([record["request"], record["output"], record["errors"]]))
        if identity in seen:
            if seen[identity] != fingerprint:
                raise ValueError("conflicting duplicate operation capture")
            continue
        seen[identity] = fingerprint
        record["identity"] = identity
        captures.append(record)
    if not captures:
        raise ValueError("no captured decision files found")
    return captures


def retained_bundles(path: Path) -> list[dict[str, Any]]:
    """Explicit result bundles or the campaign's retained-records export; no PIB API."""
    if path.is_file():
        value = read(path)
        return value if isinstance(value, list) else [value]
    bundles: list[dict[str, Any]] = []
    retained = sorted(path.rglob("retained-records.json"))
    for source in retained:
        data = read(source)
        outcome_path = source.parent / "outcome.json"
        outcome = read(outcome_path) if outcome_path.exists() else {}
        target = outcome.get("run")
        if not target:
            continue
        admissions = [r for r in data.get("research_runs", []) if r.get("run_ref") == target]
        completions = [
            r for r in data.get("research_completions", []) if r.get("run_ref") == target
        ]
        admission = admissions[0] if len(admissions) == 1 else {}
        runtime_ref = admission.get("runtime_run_ref")
        runtime = [r for r in data.get("runs", []) if r.get("run_id") == runtime_ref]
        state = runtime[0].get("record", {}).get("working_state", {}) if len(runtime) == 1 else {}
        completion = completions[0].get("body", {}) if len(completions) == 1 else {}
        completion = json.loads(completion) if isinstance(completion, str) else completion
        observations = [
            r["body"] for r in data.get("research_observations", []) if r.get("run_ref") == target
        ]
        observations = [json.loads(o) if isinstance(o, str) else o for o in observations]
        admitted_intent = admission.get("admission", {}).get("intent") or {}
        accepted_need = admitted_intent if has_question(admitted_intent) else None
        accepted_need_source = "complete accepted question in admission"
        if accepted_need is None:
            matches = []
            for row in data.get("canonical_versions", []):
                body = row.get("body", {})
                body = json.loads(body) if isinstance(body, str) else body
                if not isinstance(body, dict):
                    continue
                if (
                    admission.get("owner_scope")
                    and admission.get("conversation_id")
                    and admitted_intent.get("canonical_ref")
                    and type(admitted_intent.get("canonical_version")) is int
                    and row.get("owner_scope") == admission.get("owner_scope")
                    and row.get("conversation_id") == admission.get("conversation_id")
                    and body.get("conversation_id") == row.get("conversation_id")
                    and row.get("version") == admitted_intent.get("canonical_version")
                    and body.get("version") == row.get("version")
                    and body.get("canonical_ref") == admitted_intent.get("canonical_ref")
                    and has_question(body)
                ):
                    matches.append(body)
            if len(matches) == 1:
                accepted_need = matches[0]
            accepted_need_source = "exact owner/conversation/ref/version retained canonical"
        history = state.get("history")
        history_source = "retained runtime action history"
        if history is None:
            # Some advisory runs retain working state inside the privacy wrapper.
            # Use actual retained action/tool event bodies, never reconstructed requests.
            event_bodies = [
                e.get("body", {})
                for e in data.get("research_events", [])
                if e.get("run_ref") == target
            ]
            event_bodies = [json.loads(e) if isinstance(e, str) else e for e in event_bodies]
            history = [
                e
                for e in event_bodies
                if e.get("kind")
                in {"research.decision", "research.inspect", "research.snapshot_search"}
            ] or None
            history_source = "retained original research action/tool events"
        bundle = {
            "case_id": source.parent.name,
            "run_ref": target,
            "accepted_need": accepted_need,
            "research_output": completion.get("proposal"),
            "observations": observations,
            "history": history,
            "inspection_windows": state.get("inspection_windows", []),
            "source_rights": [
                r["body"]
                for r in data.get("research_source_permits", [])
                if r.get("run_ref") == target
            ],
            "provenance": {
                "retained_artifact_sha256": digest(source.read_bytes()),
                "history_source": history_source,
                "accepted_need_source": accepted_need_source,
                "extraction": (
                    "Selected-run admission, proposal, observations and action history; "
                    "no Composer or reviewer output."
                ),
            },
        }
        bundles.append(bundle)
    if not retained:
        for source in sorted(path.glob("*.json")):
            value = read(source)
            if isinstance(value, dict) and "research_output" in value:
                bundles.append(value)
    return bundles


def unavailable(level: str, reason: str) -> dict[str, Any]:
    return {
        "level": level,
        "metrics": {
            name: {
                "score": UNKNOWN,
                "explanation": reason,
                "evidence_refs": ["#/missing_material"],
                "concerns": [],
            }
            for name in rubric()["metrics"][level]
        },
        "uncertainties": [reason],
    }


def prepare(
    output: Path, captures: list[dict[str, Any]], bundles: list[dict[str, Any]], level: str = "both"
) -> list[dict[str, Any]]:
    output = private_directory(output)
    tasks: list[dict[str, Any]] = []
    groups: dict[str, dict[str, Any]] = {}
    for capture in captures:
        group = str(capture.get("run_ref") or capture["case_id"])
        groups.setdefault(group, {"case_id": capture["case_id"], "run_ref": capture.get("run_ref")})
        if level == "research":
            continue
        key = "decision-" + digest(capture["identity"].encode())[:24]
        task = {
            "key": key,
            "level": "decision",
            "case_id": capture["case_id"],
            "identity": capture["identity"],
            "source_hashes": capture["source_hashes"],
            "scenario_key": (
                f"decision:{capture['case_id']}:{capture.get('decision_step')}:"
                f"{capture.get('attempt', 1)}"
            ),
        }
        context: dict[str, Any]
        try:
            if capture["errors"]:
                raise ValueError("; ".join(capture["errors"]))
            if capture["request"] is None or capture["output"] is None:
                task["status"] = UNKNOWN
                context = {
                    "level": "decision",
                    "missing_material": [
                        "original request" if capture["request"] is None else "original response"
                    ],
                }
            else:
                context = decision_context(capture["request"], capture["output"])
                task["status"] = "PREPARED"
                task["mechanical_checks"] = context["mechanical_checks"]
        except (ValueError, KeyError, TypeError, AttributeError, jsonschema.SchemaError) as error:
            task["status"] = "INVALID_CAPTURE"
            context = {"level": "decision", "missing_material": [str(error)]}
        original = context.get("request", {})
        task["comparison_scope_sha256"] = digest(
            encoded({"input": original.get("input"), "schema": original.get("text")})
        )
        tasks.append(prepare_task(output, task, context))
    bundle_map: dict[str, dict[str, Any]] = {}
    for artifact in bundles:
        if not isinstance(artifact, dict) or not artifact.get("case_id"):
            raise ValueError("research bundles require a case_id")
        key = str(artifact.get("run_ref") or artifact["case_id"])
        if not artifact.get("run_ref"):
            matching_groups = [g for g, m in groups.items() if m["case_id"] == artifact["case_id"]]
            if len(matching_groups) == 1:
                key = matching_groups[0]
        if key in bundle_map:
            raise ValueError("duplicate whole-research artifact identity")
        bundle_map[key] = artifact
        groups.setdefault(key, {"case_id": artifact["case_id"], "run_ref": artifact.get("run_ref")})
    if level != "decision":
        for group, meta in groups.items():
            bundle = bundle_map.get(group)
            if bundle is None:
                matches = [
                    b
                    for b in bundles
                    if b.get("case_id") == meta["case_id"] and not b.get("run_ref")
                ]
                bundle = matches[0] if len(matches) == 1 else None
            context, missing = result_context(bundle)
            task = {
                "key": "research-" + digest(group.encode())[:24],
                "level": "research",
                "case_id": meta["case_id"],
                "identity": group,
                "scenario_key": "research:" + str(meta["case_id"]),
                "status": UNKNOWN if missing else "PREPARED",
                "mechanical_checks": {
                    "authentic_result_material": check(
                        UNKNOWN if missing else "PASS",
                        "Retained material presence, not a semantic authenticity certificate.",
                    )
                },
                "source_hashes": {"bundle": digest(encoded(bundle))},
                "comparison_scope_sha256": digest(
                    encoded(
                        {
                            "accepted_need": (bundle or {}).get("accepted_need"),
                            "comparison_scope": (bundle or {}).get("comparison_scope"),
                        }
                    )
                )
                if (bundle or {}).get("comparison_scope") is not None
                else None,
            }
            tasks.append(prepare_task(output, task, context))
    if not tasks:
        raise ValueError("no cases to prepare")
    protocol = {
        "rubric_sha256": RUBRIC_SHA256,
        "version": rubric()["version"],
        "model": MODEL,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "service_tier": "default",
        "store": False,
        "cache": "explicit",
    }
    retain(output / "prepared.json", {"protocol": protocol, "tasks": tasks})
    reports(output)
    return tasks


def prepare_task(output: Path, task: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    folder = output / task["key"]
    # The campaign root already hardened existing children; new ones inherit it.
    folder.mkdir(mode=0o700, exist_ok=True)
    retain(folder / "context.json", context)
    if task["status"] == "PREPARED":
        payload = build_request(task["level"], context)
        retain(folder / "judge-request.json", payload)
        task["judge_request_sha256"] = digest(encoded(payload))
    else:
        retain(
            folder / "unassessable.json",
            unavailable(
                task["level"],
                "; ".join(context.get("missing_material", ["Missing original material."])),
            ),
        )
    retain(folder / "preparation.json", task)
    return task


def pricing_rates(pricing: dict[str, Any]) -> tuple[Decimal, Decimal, Decimal]:
    if pricing.get("model") != MODEL or not pricing.get("as_of") or not pricing.get("source_url"):
        raise ValueError("dated source-attributed pricing for the pinned judge model is required")
    rates = [
        Decimal(str(pricing[k])) / 1_000_000
        for k in ("input_per_million", "cached_input_per_million", "output_per_million")
    ]
    if any(not r.is_finite() or r < 0 for r in rates):
        raise ValueError("invalid pricing")
    return rates[0], rates[1], rates[2]


def selected_tasks(
    prepared: dict[str, Any], case_keys: list[str] | None, batch_id: str | None
) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = prepared["tasks"]
    if case_keys is None and batch_id is None:
        return [t for t in tasks if t["status"] == "PREPARED"]
    if (
        not case_keys
        or not batch_id
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", batch_id)
    ):
        raise ValueError("cohorts require a safe --batch-id and explicit --case-key selections")
    if len(case_keys) != len(set(case_keys)):
        raise ValueError("duplicate case-key selection")
    indexed = {t["key"]: t for t in tasks}
    if set(case_keys) - indexed.keys():
        raise ValueError("unknown case-key selection")
    if any(indexed[key]["status"] != "PREPARED" for key in case_keys):
        raise ValueError("selected case lacks prepared judge material; retained unscored")
    # Keep campaign order and identities, independent of selector argument order.
    return [t for t in tasks if t["key"] in case_keys]


def prior_exposure(output: Path, tasks: list[dict[str, Any]]) -> Decimal:
    known = Decimal(0)
    for task in tasks:
        folder = output / task["key"]
        if not (folder / "admission.json").exists():
            continue
        receipt = read(folder / "receipt.json") if (folder / "receipt.json").exists() else {}
        if receipt.get("estimated_cost_usd") is None:
            raise ValueError("unresolved prior charge; preserve reservation and stop")
        cost = Decimal(receipt["estimated_cost_usd"])
        if not cost.is_finite() or cost < 0:
            raise ValueError("invalid prior charge; stop")
        known += cost
    return known


def execute(
    output: Path,
    pricing: dict[str, Any],
    ceiling: Decimal,
    approval_ref: str,
    *,
    transport: httpx.BaseTransport | None = None,
    case_keys: list[str] | None = None,
    batch_id: str | None = None,
) -> None:
    """Explicit cohorts share one inventory and cumulative ceiling; no case retries."""
    output = private_directory(output)
    if not approval_ref.strip() or not ceiling.is_finite() or ceiling <= 0:
        raise ValueError("explicit approval and finite positive campaign ceiling required")
    rates = pricing_rates(pricing)
    prepared = read(output / "prepared.json")
    expected_protocol = {
        "rubric_sha256": RUBRIC_SHA256,
        "version": rubric()["version"],
        "model": MODEL,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "service_tier": "default",
        "store": False,
        "cache": "explicit",
    }
    if prepared["protocol"] != expected_protocol:
        raise ValueError("prepared rubric/profile mismatch")
    ready = selected_tasks(prepared, case_keys, batch_id)
    batch = private_directory(output / "cohorts" / batch_id) if batch_id else output
    if not ready:
        return
    if (batch / "batch-admission.json").exists():
        raise ValueError("prior batch admission retained; no retry or reserve release")
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        raise ValueError("authorized OPENAI_API_KEY is required")
    if (
        os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        != "https://api.openai.com/v1"
    ):
        raise ValueError("only original provider endpoint supported")
    requests = []
    for task in ready:
        payload = read(output / task["key"] / "judge-request.json")
        context = read(output / task["key"] / "context.json")
        if payload != build_request(task["level"], context):
            raise ValueError("prepared judge request differs from pinned context/profile")
        raw = encoded(payload)
        if digest(raw) != task["judge_request_sha256"] or key.encode() in raw:
            raise ValueError("prepared hash mismatch or credential in input")
        reserve = Decimal(len(raw) + 1024) * max(rates[0], rates[1])
        reserve += MAX_OUTPUT_TOKENS * rates[2]
        requests.append((task, payload, raw, reserve))
    # Reserve a complete finite batch before any dispatch. No implicit partial campaign.
    total_reserve = sum((r[3] for r in requests), Decimal(0))
    descriptor = os.open(output / "operator.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        protect(output / "operator.lock")
        os.write(descriptor, str(os.getpid()).encode())
        if (batch / "batch-admission.json").exists():
            raise ValueError("prior batch admission retained")
        if any((output / t["key"] / "admission.json").exists() for t in ready):
            raise ValueError(
                "selected case already admitted; no duplicate, retry or reserve release"
            )
        previous = prior_exposure(output, prepared["tasks"])
        if previous + total_reserve > ceiling:
            raise ValueError(
                "campaign ceiling cannot cover prior costs and batch reservation; no dispatch"
            )
        save(
            batch / "batch-admission.json",
            {
                "at": datetime.now(UTC).isoformat(),
                "approval_ref": approval_ref,
                "ceiling_usd": str(ceiling),
                "conservative_batch_reservation_usd": str(total_reserve),
                "max_calls": len(requests),
                "batch_id": batch_id,
                "selected_case_keys": [t["key"] for t in ready],
                "campaign_case_count": len(prepared["tasks"]),
                "prior_known_cost_usd": str(previous),
                "retries": 0,
                "pricing": pricing,
                "protocol": prepared["protocol"],
                "utility_sha256": digest(Path(__file__).read_bytes()),
                "prepared_sha256": digest((output / "prepared.json").read_bytes()),
            },
        )
        exposure = previous
        for task, payload, raw, reserve in requests:
            folder = output / task["key"]
            if exposure + reserve > ceiling:
                raise ValueError("remaining campaign ceiling exhausted; no further dispatch")
            save(
                folder / "admission.json",
                {
                    "at": datetime.now(UTC).isoformat(),
                    "request_sha256": digest(raw),
                    "reserved_usd": str(reserve),
                    "approval_ref": approval_ref,
                    "max_calls": 1,
                    "batch_id": batch_id,
                    "retries": 0,
                },
            )
            try:
                with httpx.Client(
                    transport=transport or httpx.HTTPTransport(retries=0),
                    timeout=180,
                    follow_redirects=False,
                ) as client:
                    response = client.post(
                        "https://api.openai.com/v1/responses",
                        content=raw,
                        headers={
                            "Authorization": "Bearer " + key,
                            "Content-Type": "application/json",
                        },
                    )
                if key.encode() in response.content:
                    raise ValueError("credential echo; raw body withheld")
                with private_text(folder / "response.json") as stream:
                    stream.buffer.write(response.content)
                result = response.json()
                usage = result.get("usage") or {}
                incoming, outgoing = usage.get("input_tokens"), usage.get("output_tokens")
                cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
                cost = None
                if (
                    result.get("model") == MODEL
                    and type(incoming) is int
                    and type(outgoing) is int
                    and type(cached) is int
                    and 0 <= cached <= incoming
                    and outgoing >= 0
                ):
                    cost = (incoming - cached) * rates[0] + cached * rates[1] + outgoing * rates[2]
                save(
                    folder / "receipt.json",
                    {
                        "http_status": response.status_code,
                        "status": result.get("status"),
                        "response_id": result.get("id"),
                        "request_id": response.headers.get("x-request-id"),
                        "usage": usage,
                        "estimated_cost_usd": str(cost) if cost is not None else None,
                        "unresolved_reservation_usd": str(reserve) if cost is None else "0",
                        "response_sha256": digest(response.content),
                        "retry_performed": False,
                    },
                )
                if cost is None:
                    raise ValueError("unknown charge retained; stop all further dispatch")
                exposure += cost
                if exposure > ceiling or cost > reserve:
                    raise ValueError("actual exposure exceeded admission estimate; stop")
                if response.status_code != 200 or result.get("status") != "completed":
                    raise ValueError("provider failure/incomplete response retained")
                value = final_output(result)
                errors = assessment_errors(value, payload)
                save(folder / "assessment-validation.json", {"valid": not errors, "errors": errors})
                save(folder / ("invalid-assessment.json" if errors else "assessment.json"), value)
                if errors:
                    raise ValueError("invalid judgment retained; no repair or retry")
            except Exception as error:
                save(
                    folder / "failure.json",
                    {
                        "type": type(error).__name__,
                        "retry_performed": False,
                        "financial_exposure": (
                            "Use retained receipt; without known usage retain full reservation."
                        ),
                    },
                )
                raise
    finally:
        os.close(descriptor)
        (output / "operator.lock").unlink()
        reports(output)


def reports(output: Path) -> dict[str, Any]:
    prepared = read(output / "prepared.json")
    results = []
    distributions: dict[str, Counter[str]] = {}
    known, unresolved = Decimal(0), Decimal(0)
    for task in prepared["tasks"]:
        folder = output / task["key"]
        row = dict(task)
        assessment_path = folder / "assessment.json"
        if assessment_path.exists():
            row["status"] = "JUDGED"
            row["assessment"] = read(assessment_path)
        elif (folder / "failure.json").exists():
            row["status"] = "JUDGE_FAILED"
        elif (folder / "admission.json").exists():
            row["status"] = "ADMITTED_WITHOUT_VALID_JUDGMENT"
        if (folder / "unassessable.json").exists():
            row["assessment"] = read(folder / "unassessable.json")
        row["metric_scores"] = {
            k: v["score"] for k, v in row.get("assessment", {}).get("metrics", {}).items()
        }
        for metric in rubric()["metrics"][task["level"]]:
            distributions.setdefault(task["level"] + ":" + metric, Counter())[
                str(row["metric_scores"].get(metric, row["status"]))
            ] += 1
        admission = (
            read(folder / "admission.json") if (folder / "admission.json").exists() else None
        )
        row["batch_id"] = admission.get("batch_id") if admission else None
        receipt = read(folder / "receipt.json") if (folder / "receipt.json").exists() else None
        if receipt and receipt.get("estimated_cost_usd") is not None:
            known += Decimal(receipt["estimated_cost_usd"])
        elif admission:
            unresolved += Decimal(admission["reserved_usd"])
        row["mechanical_failures"] = [
            k for k, v in task.get("mechanical_checks", {}).items() if v["status"] == "FAIL"
        ]
        # A semantic score never converts a mechanical failure into validity.
        row["mechanical_status"] = (
            "FAIL"
            if row["mechanical_failures"]
            else (
                UNKNOWN
                if any(v["status"] == UNKNOWN for v in task.get("mechanical_checks", {}).values())
                else "PASS"
                if task.get("mechanical_checks")
                else UNKNOWN
            )
        )
        results.append(row)
    summary = {
        "protocol": prepared["protocol"],
        "cases": len(results),
        "cohorts": [
            read(path) for path in sorted((output / "cohorts").glob("*/batch-admission.json"))
        ],
        "status_counts": dict(Counter(r["status"] for r in results)),
        "score_distributions": {k: dict(v) for k, v in distributions.items()},
        "mechanical_check_distributions": {
            name: dict(
                Counter(
                    r.get("mechanical_checks", {}).get(name, {}).get("status", UNKNOWN)
                    for r in results
                    if r["level"] == "decision"
                )
            )
            for name in sorted(
                {
                    k
                    for r in results
                    for k in r.get("mechanical_checks", {})
                    if r["level"] == "decision"
                }
            )
        },
        "known_tariff_usd": str(known),
        "unresolved_exposure_usd": str(unresolved),
        "no_weighted_average_or_acceptance_threshold": True,
    }
    # These are regenerable views; original preparation, responses and receipts never change.
    for name, value in [("results.json", results), ("summary.json", summary)]:
        with private_text(output / name, exclusive=False) as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
    with private_text(output / "results.csv", exclusive=False) as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=[
                "key",
                "case_id",
                "level",
                "identity",
                "status",
                "mechanical_status",
                "mechanical_failures",
                "batch_id",
                *rubric()["metrics"]["decision"],
                *rubric()["metrics"]["research"],
            ],
        )
        writer.writeheader()
        for row in results:
            cells = {
                k: row[k]
                for k in (
                    "key",
                    "case_id",
                    "level",
                    "identity",
                    "status",
                    "mechanical_status",
                    "batch_id",
                )
            }
            cells["mechanical_failures"] = ";".join(row["mechanical_failures"])
            cells.update(row["metric_scores"])
            writer.writerow(
                {
                    k: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
                    for k, v in cells.items()
                }
            )
    return summary


def compare(output: Path, baseline: Path) -> dict[str, Any]:
    old_summary, new_summary = read(baseline / "summary.json"), read(output / "summary.json")
    if old_summary["protocol"] != new_summary["protocol"]:
        raise ValueError("judge rubric/model/settings differ; no paired quality comparison")

    def indexed(rows: list[dict[str, Any]]) -> dict[str, Any]:
        mapping = {r["scenario_key"]: r for r in rows}
        if len(mapping) != len(rows):
            raise ValueError("ambiguous duplicate comparison scenario")
        return mapping

    old, new = indexed(read(baseline / "results.json")), indexed(read(output / "results.json"))
    changes = []
    for key in sorted(old.keys() | new.keys()):
        a, b = old.get(key), new.get(key)
        status = "PAIRED"
        if a is None or b is None:
            status = "MISSING_BASELINE" if a is None else "MISSING_CANDIDATE"
        elif a["comparison_scope_sha256"] is None or b["comparison_scope_sha256"] is None:
            status = "MISSING_COMPARISON_SCOPE"
        elif a["comparison_scope_sha256"] != b["comparison_scope_sha256"]:
            status = "DIFFERENT_CONTEXT"
        metrics = {}
        if status == "PAIRED":
            assert a is not None and b is not None
            for metric in rubric()["metrics"][a["level"]]:
                before, after = (
                    a["metric_scores"].get(metric, a["status"]),
                    b["metric_scores"].get(metric, b["status"]),
                )
                delta = after - before if type(before) is int and type(after) is int else None
                metrics[metric] = {
                    "baseline": before,
                    "candidate": after,
                    "ordinal_change": delta,
                    "direction": "REGRESSION"
                    if delta is not None and delta < 0
                    else "IMPROVEMENT"
                    if delta is not None and delta > 0
                    else "TIE"
                    if delta == 0
                    else "UNASSESSABLE",
                }
        changes.append(
            {
                "scenario_key": key,
                "status": status,
                "metrics": metrics,
                "baseline_mechanical": a.get("mechanical_status") if a else None,
                "candidate_mechanical": b.get("mechanical_status") if b else None,
            }
        )
    result = {
        "protocol": new_summary["protocol"],
        "paired_changes": changes,
        "no_averages_or_acceptance_claim": True,
    }
    retain(output / "comparison.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, help="Private decision ZIP or extracted directory")
    parser.add_argument("--request", type=Path, help="Single original decision request")
    parser.add_argument("--response", type=Path, help="Single final decision or provider response")
    parser.add_argument(
        "--research-artifacts", type=Path, help="Explicit result bundles or campaign directory"
    )
    parser.add_argument("--level", choices=["decision", "research", "both"], default="both")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--batch-id", help="New cohort name within this campaign output")
    parser.add_argument(
        "--case-key", action="append", help="Exact prepared case key; repeat to select"
    )
    parser.add_argument("--approval-ref")
    parser.add_argument("--max-cost-usd", type=Decimal)
    parser.add_argument("--pricing", type=Path)
    parser.add_argument("--compare-baseline", type=Path)
    args = parser.parse_args()
    if args.execute and not (args.approval_ref and args.max_cost_usd and args.pricing):
        parser.error("--execute requires --approval-ref, --max-cost-usd and --pricing")
    if bool(args.request) != bool(args.response) or (args.captures and args.request):
        parser.error("supply either --captures or both --request and --response")
    output = private_directory(args.output_dir)
    captures = load_captures(args.captures) if args.captures else []
    if args.request:
        request, response = read(args.request), final_output(read(args.response))
        captures = [
            {
                "identity": "single-decision",
                "case_id": "single-decision",
                "request": request,
                "output": response,
                "errors": [],
                "decision_step": 0,
                "source_hashes": {
                    "request": digest(args.request.read_bytes()),
                    "response": digest(args.response.read_bytes()),
                },
            }
        ]
    bundles = retained_bundles(args.research_artifacts) if args.research_artifacts else []
    if args.captures or args.request or args.research_artifacts:
        prepare(output, captures, bundles, args.level)
    elif not (output / "prepared.json").exists():
        parser.error("provide original captures/result artifacts or an existing prepared output")
    selected = selected_tasks(read(output / "prepared.json"), args.case_key, args.batch_id)
    try:
        if args.execute:
            execute(
                output,
                read(args.pricing),
                args.max_cost_usd,
                args.approval_ref,
                case_keys=args.case_key,
                batch_id=args.batch_id,
            )
    finally:
        summary = reports(output)
    if args.compare_baseline:
        compare(output, args.compare_baseline)
    print(
        json.dumps(
            {
                "mode": "executed" if args.execute else "prepared_without_provider_call",
                "output_dir": str(output),
                "selected_case_keys": [t["key"] for t in selected],
                **summary,
            }
        )
    )


if __name__ == "__main__":
    main()
