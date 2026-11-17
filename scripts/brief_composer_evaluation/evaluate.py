"""External Composer assessment, derived from the November 2026 owner study.

No PIB application imports. Default execution only prepares a private request.
Paid execution is one explicitly approved call, without retries or publication.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx
import jsonschema

ROOT = Path(__file__).resolve().parent
MODEL = "gpt-6-sol"
MAX_OUTPUT_TOKENS = 6144
INSTRUCTIONS_SHA256 = "dd809b662a6a352740e33dd34e51a96c826de193a2bc8575f0a30068467dba19"
SCHEMA_SHA256 = "060aa43bd346f112ad7b0a4894fa44858e042c9931c82d3e4d69132f0cdb5c4f"


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def rubric() -> dict[str, Any]:
    value: dict[str, Any] = read(ROOT / "rubric-v0.2.json")
    if digest(value["judge_instructions"].encode()) != value["judge_instructions_sha256"]:
        raise ValueError("evaluator instruction digest mismatch")
    if value["judge_instructions_sha256"] != INSTRUCTIONS_SHA256:
        raise ValueError("evaluator instructions changed without a new version")
    raw_schema = json.dumps(value["schema"], sort_keys=True, separators=(",", ":")).encode()
    if digest(raw_schema) != SCHEMA_SHA256:
        raise ValueError("evaluator schema changed without a new version")
    return value


def local_schema(value: Any) -> None:
    """Preparation must never resolve a remote schema or make an implicit request."""
    if isinstance(value, dict):
        if "$ref" in value and not str(value["$ref"]).startswith("#"):
            raise ValueError("external schema references are not supported")
        for child in value.values():
            local_schema(child)
    elif isinstance(value, list):
        for child in value:
            local_schema(child)


def structural(request: dict[str, Any], draft: dict[str, Any]) -> dict[str, Any]:
    """Same checks as the retained study; they do not prove semantic fidelity."""
    inp = json.loads(request["input"])
    content = draft.get("content", {})
    research = inp["approved_research"]
    findings = {f["finding_ref"]: f for f in research["outcome"]["findings"]}
    assessments = {a["assessment_ref"]: a for a in research["assessments"]}
    fs = content.get("findings", [])
    catalog = {q["qualification_ref"]: q for q in inp.get("qualification_catalog", [])}
    maps = {q["qualification_ref"]: q["text"] for q in draft.get("qualification_renderings", [])}
    schema = request["text"]["format"]["schema"]
    local_schema(schema)
    result = {
        "schema_valid": not list(jsonschema.Draft202012Validator(schema).iter_errors(draft)),
        "findings_exactly_once": len(fs) == len(findings)
        and {f.get("finding_ref") for f in fs} == set(findings),
        "citations_match_supported_observations": all(
            f.get("finding_ref") in findings
            and set(f.get("citation_observation_refs", []))
            == {
                assessments[a]["observation_ref"]
                for a in findings[f["finding_ref"]]["assessment_refs"]
                if assessments[a]["support"] == "SUPPORTED"
            }
            for f in fs
        ),
        "all_qualifications_visible": all(
            maps.get(q, entry["text"])
            in content.get("uncertainties" if entry["kind"] == "UNCERTAINTY" else "limitations", [])
            for q, entry in catalog.items()
        ),
        "qualification_refs_known": set(maps) <= set(catalog),
        "unmet_requirements_preserved": content.get("unresolved_requirements", [])
        == inp.get("unresolved_requirements", []),
        "qualification_count": len(catalog),
        "visible_limitations": len(content.get("limitations", [])),
        "semantic_fidelity": (
            "Requires independent judgment; structural checks alone do not establish it."
        ),
    }
    result["narrative_words"] = sum(
        len(s.split())
        for k, x in content.items()
        if k != "title"
        for s in (
            [x]
            if isinstance(x, str)
            else [x.get("text", "")]
            if isinstance(x, dict)
            else [a.get("text", "") if isinstance(a, dict) else a for a in x]
        )
    )
    return result


def build_request(
    composer_request: dict[str, Any], draft: dict[str, Any], rights: list[Any]
) -> dict[str, Any]:
    definition = rubric()
    inp = json.loads(composer_request["input"])
    data = {
        "accepted_input": inp,
        "draft": draft,
        "reader_context": {
            "supplied_to_composer": bool(inp.get("presentation_guidance")),
            "context_source": "Use only authorized reader context present in accepted_input. "
            "External test biography is not supplied to the evaluator.",
        },
        "historical_source_rights": rights,
        "current_product_publication_authorization": "NOT_EXERCISED",
        "structural_check": structural(composer_request, draft),
    }
    return {
        "model": MODEL,
        "instructions": definition["judge_instructions"],
        "input": json.dumps(data, ensure_ascii=False),
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "service_tier": "default",
        "store": False,
        "prompt_cache_options": {"mode": "explicit"},
        "text": {
            "format": {
                "type": "json_schema",
                "name": "ExternalBriefAssessmentV02",
                "schema": definition["schema"],
                "strict": True,
            }
        },
    }


def assessment_errors(value: Any) -> list[str]:
    definition = rubric()
    errors = [
        str(e) for e in jsonschema.Draft202012Validator(definition["schema"]).iter_errors(value)
    ]
    if errors:
        return errors
    for metric in definition["metrics"]:
        entry = value["reader_utility"][metric]
        if entry["score"] < 5 and not entry["deductions"]:
            errors.append(metric + ": score below 5 requires an evidence-backed feasible deduction")
        if entry["score"] == 5 and entry["deductions"]:
            errors.append(metric + ": score 5 conflicts with recorded deductions")
    return errors


def private_directory(path: Path) -> Path:
    resolved = path.resolve()
    if any((parent / ".git").exists() for parent in (resolved, *resolved.parents)):
        raise ValueError("evaluation artifacts must be outside Git checkouts")
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def pricing_rates(pricing: dict[str, Any]) -> tuple[Decimal, Decimal, Decimal]:
    if pricing.get("model") != MODEL or not pricing.get("as_of") or not pricing.get("source_url"):
        raise ValueError("dated, source-attributed pricing for the evaluator model is required")
    rates = tuple(
        Decimal(str(pricing[k])) / 1_000_000
        for k in ("input_per_million", "cached_input_per_million", "output_per_million")
    )
    if any(not value.is_finite() or value < 0 for value in rates):
        raise ValueError("invalid pricing")
    return rates[0], rates[1], rates[2]


def execute(
    output: Path,
    payload: dict[str, Any],
    pricing: dict[str, Any],
    ceiling: Decimal,
    approval_ref: str,
    *,
    transport: httpx.BaseTransport | None = None,
) -> None:
    output = private_directory(output)
    if payload.get("model") != MODEL or payload.get("max_output_tokens") != MAX_OUTPUT_TOKENS:
        raise ValueError("unexpected evaluator transport profile; no dispatch")
    if not approval_ref.strip() or not ceiling.is_finite() or ceiling <= 0:
        raise ValueError("explicit approval reference and finite positive cost ceiling required")
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    incoming, cached, outgoing = pricing_rates(pricing)
    reserve = Decimal(len(raw) + 1024) * max(incoming, cached)
    reserve += Decimal(MAX_OUTPUT_TOKENS) * outgoing
    if reserve > ceiling:
        raise ValueError("cost ceiling cannot cover conservative reservation; no dispatch")
    if (output / "admission.json").exists():
        raise ValueError("prior admission retained; no retry, replacement or reserve release")
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key or key.encode() in raw:
        raise ValueError("authorized credential required; credential must not occur in input")
    if (
        os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        != "https://api.openai.com/v1"
    ):
        raise ValueError("only the original provider endpoint is supported")
    descriptor = os.open(output / "operator.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.write(descriptor, str(os.getpid()).encode())
        # Recheck after taking the process lock. Never retry an uncertain dispatch.
        if (output / "admission.json").exists():
            raise ValueError("prior admission retained; no dispatch")
        save(
            output / "admission.json",
            {
                "at": datetime.now(UTC).isoformat(),
                "request_sha256": digest(raw),
                "utility_sha256": digest(Path(__file__).read_bytes()),
                "approval_ref": approval_ref,
                "evaluator_version": rubric()["version"],
                "model": MODEL,
                "max_output_tokens": MAX_OUTPUT_TOKENS,
                "instructions_sha256": INSTRUCTIONS_SHA256,
                "schema_sha256": SCHEMA_SHA256,
                "max_calls": 1,
                "retries": 0,
                "ceiling_usd": str(ceiling),
                "reserved_usd": str(reserve),
                "pricing": pricing,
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
                    headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                )
            if key.encode() in response.content:
                raise ValueError("credential echo; response body withheld")
            (output / "response.json").write_bytes(response.content)
            result = response.json()
            usage = result.get("usage") or {}
            tokens_in, tokens_out = usage.get("input_tokens"), usage.get("output_tokens")
            cache = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
            cost = None
            if (
                type(tokens_in) is int
                and type(tokens_out) is int
                and type(cache) is int
                and 0 <= cache <= tokens_in
                and tokens_out >= 0
            ):
                cost = (tokens_in - cache) * incoming + cache * cached + tokens_out * outgoing
            save(
                output / "receipt.json",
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
            if (
                response.status_code != 200
                or result.get("status") != "completed"
                or result.get("model") != MODEL
            ):
                raise ValueError("failed, incomplete or unexpected-model response retained")
            text = "".join(
                p["text"]
                for x in result.get("output", [])
                if x.get("type") == "message"
                for p in x.get("content", [])
                if p.get("type") == "output_text"
            )
            value = json.loads(text)
            errors = assessment_errors(value)
            save(output / "assessment-validation.json", {"valid": not errors, "errors": errors})
            save(output / ("invalid-assessment.json" if errors else "assessment.json"), value)
            if errors:
                raise ValueError("invalid assessment retained; no score repair or retry")
        except Exception as error:
            save(
                output / "failure.json",
                {
                    "type": type(error).__name__,
                    "retry_performed": False,
                    "financial_exposure": (
                        "Use receipt if known; otherwise retain full admission reservation"
                    ),
                },
            )
            raise
    finally:
        os.close(descriptor)
        (output / "operator.lock").unlink()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--composer-request", type=Path, required=True)
    parser.add_argument("--brief", type=Path, required=True)
    parser.add_argument("--historical-rights", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--approval-ref")
    parser.add_argument("--max-cost-usd", type=Decimal)
    parser.add_argument("--pricing", type=Path)
    args = parser.parse_args()
    if args.execute and not (args.approval_ref and args.max_cost_usd and args.pricing):
        parser.error("--execute requires --approval-ref, --max-cost-usd and --pricing")
    rights = read(args.historical_rights) if args.historical_rights else []
    if not isinstance(rights, list):
        raise ValueError("historical rights must be a JSON list")
    payload = build_request(read(args.composer_request), read(args.brief), rights)
    output = private_directory(args.output_dir)
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
    request_path = output / "request.json"
    if request_path.exists():
        if request_path.read_bytes() != raw:
            raise ValueError("output directory contains a different request; preserved")
    else:
        with request_path.open("xb") as stream:
            stream.write(raw)
    if args.execute:
        execute(output, payload, read(args.pricing), args.max_cost_usd, args.approval_ref)
    print(
        json.dumps(
            {
                "mode": "executed" if args.execute else "prepared_without_provider_call",
                "request_sha256": digest(raw),
                "output_dir": str(output),
            }
        )
    )


if __name__ == "__main__":
    main()
