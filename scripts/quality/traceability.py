"""Read-only QE registry validation; never imports/executes mapped tests or changes inputs."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import posixpath
import re
from collections import Counter
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

ROOT = Path(__file__).resolve().parents[2]
QUALITY = "docs/quality"
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local_path(root: Path, value: str) -> Path:
    """Reject absolute paths, traversal and symlinks escaping the checkout."""
    path = (root / value).resolve()
    if "\\" in value or ":" in value or value.startswith("/") or ".." in value.split("/"):
        raise ValueError(f"unsafe repository reference: {value}")
    if not path.is_relative_to(root.resolve()):
        raise ValueError(f"reference escapes repository: {value}")
    return path


def workbook_rows(path: Path) -> list[dict[str, str]]:
    """Read OOXML values without recalculation or workbook writes (including inline strings)."""
    with ZipFile(path) as archive:
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            strings = [
                "".join(s.itertext()) for s in ET.fromstring(archive.read("xl/sharedStrings.xml"))
            ]
        book = ET.fromstring(archive.read("xl/workbook.xml"))
        sheet = next(
            s
            for s in book.findall("s:sheets/s:sheet", NS)
            if s.get("name") == "Capability Register"
        )
        rel_id = sheet.attrib[
            "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        ]
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        target = next(r.attrib["Target"] for r in rels if r.get("Id") == rel_id)
        member = posixpath.normpath(posixpath.join("xl", target))
        if target.startswith("/"):
            member = target.lstrip("/")
        result = []
        for row in ET.fromstring(archive.read(member)).findall("s:sheetData/s:row", NS):
            values = {}
            for cell in row:
                column = re.sub(r"\d", "", cell.attrib["r"])
                value = cell.findtext("s:v", "", NS)
                if cell.get("t") == "s":
                    value = strings[int(value)]
                elif cell.get("t") == "inlineStr":
                    value = "".join(cell.find("s:is", NS).itertext())  # type: ignore[union-attr]
                values[column] = value
            if re.fullmatch(r"[A-Z]+-\d{2}", values.get("A", "")):
                result.append(
                    {
                        "id": values["A"],
                        "row": row.attrib["r"],
                        "name": values.get("C", ""),
                        "status": values.get("E", ""),
                        "owner": values.get("J", ""),
                    }
                )
        return result


def read_json(root: Path, name: str) -> Any:
    return json.loads(local_path(root, name).read_text(encoding="utf-8"))


def validate(root: Path = ROOT) -> dict[str, Any]:
    """Return structural errors separately from honest coverage gaps; do not run tests."""
    registry = read_json(root, f"{QUALITY}/registry-v0.1.json")
    nfr = read_json(root, f"{QUALITY}/nfr-v0.1.json")
    errors: list[str] = []
    warnings: list[str] = []
    for name, data in (("registry", registry), ("nfr", nfr)):
        schema = read_json(root, f"{QUALITY}/schemas/{name}-v0.1.schema.json")
        Draft202012Validator.check_schema(schema)
        errors.extend(
            f"{name} schema {list(e.path)}: {e.message}"
            for e in Draft202012Validator(schema).iter_errors(data)
        )
    if errors:
        return {"valid": False, "errors": sorted(errors), "warnings": []}

    source = registry["workbook"]
    rows = workbook_rows(local_path(root, source["path"]))
    if digest(local_path(root, source["path"])) != source["sha256"]:
        errors.append("workbook digest changed: review/reconcile, never promote automatically")
    if len(rows) != 78:
        errors.append(f"workbook denominator changed: expected 78, found {len(rows)}")

    def index(items: list[dict[str, Any]], kind: str) -> dict[str, dict[str, Any]]:
        ids = [x["id"] for x in items]
        errors.extend(f"duplicate {kind}: {i}" for i, count in Counter(ids).items() if count > 1)
        return {x["id"]: x for x in items}

    caps = index(registry["capabilities"], "capability")
    baseline = index(rows, "workbook capability")
    nfrs = index(nfr["requirements"], "NFR")
    behaviors = index(registry["behaviors"], "behavior")
    scenarios = index(registry["scenarios"], "scenario")
    mappings = index(registry["mappings"], "mapping")
    evidence = index(registry["evidence"], "evidence")
    reviews = index(registry["reviews"], "review")
    all_ids = [
        x["id"]
        for group in (
            registry["capabilities"],
            nfr["requirements"],
            registry["behaviors"],
            registry["scenarios"],
            registry["mappings"],
            registry["evidence"],
            registry["reviews"],
        )
        for x in group
    ]
    errors.extend(
        f"cross-record duplicate ID: {i}" for i, count in Counter(all_ids).items() if count > 1
    )
    for missing in sorted(baseline.keys() - caps.keys()):
        errors.append(f"unaccounted workbook capability: {missing}")
    for extra in sorted(caps.keys() - baseline.keys()):
        errors.append(f"unknown capability: {extra}")
    for cid, cap in caps.items():
        if cid in baseline and str(cap["row"]) != baseline[cid]["row"]:
            errors.append(f"stale workbook row: {cid}")
        if cap["state"] == "OUT_OF_SCOPE" and not any(
            rid in reviews
            and cid in reviews[rid]["capability_ids"]
            and reviews[rid]["scope_kind"] == "CAPABILITY_EXCLUSION"
            and reviews[rid]["decision"] == "EXCLUDE_FROM_SCOPE"
            for rid in cap["review_ids"]
        ):
            errors.append(f"unreviewed exclusion: {cid}")
        if cap["state"] == "DEFINED" and not any(cid in b["parents"] for b in behaviors.values()):
            errors.append(f"DEFINED capability has no behavior: {cid}")
        if cap["state"] != "DEFINED" and any(cid in b["parents"] for b in behaviors.values()):
            errors.append(f"behavior attached to undefined/excluded capability: {cid}")
        for rid in cap["review_ids"]:
            if rid not in reviews:
                errors.append(f"unknown capability review: {cid}/{rid}")

    def references(values: list[str], targets: dict[str, Any], context: str) -> None:
        for value in values:
            if value not in targets:
                errors.append(f"orphan reference: {context} -> {value}")

    def file_check(ref: dict[str, Any], context: str) -> None:
        try:
            path = local_path(root, ref["path"])
            if not path.is_file():
                errors.append(f"missing file: {context}/{ref['path']}")
            elif digest(path) != ref["sha256"]:
                errors.append(f"stale file digest: {context}/{ref['path']}")
        except ValueError as exc:
            errors.append(str(exc))

    for eid, item in evidence.items():
        file_check(item, eid)
        if not any(eid in s["evidence_ids"] for s in scenarios.values()):
            warnings.append(f"orphan historical evidence: {eid}")
    for rid, review in reviews.items():
        file_check(review, rid)
        references(review["capability_ids"], caps, rid)
        if (review["scope_kind"] == "CAPABILITY_EXCLUSION") != (
            review["decision"] == "EXCLUDE_FROM_SCOPE"
        ):
            errors.append(f"review scope/decision mismatch: {rid}")
        if not any(rid in b["review_ids"] for b in behaviors.values()) and not any(
            rid in c["review_ids"] for c in caps.values()
        ):
            warnings.append(f"orphan review: {rid}")
    for nid, item in nfrs.items():
        references(item["capability_ids"], caps, nid)
        if not any(nid in b["parents"] for b in behaviors.values()):
            warnings.append(f"NFR behavior/verification gap: {nid}")
    for bid, behavior in behaviors.items():
        references(behavior["parents"], caps | nfrs, bid)
        references(behavior["review_ids"], reviews, bid)
        for ref in behavior["sources"]:
            file_check(ref, bid)
        if not any(bid in s["behavior_ids"] for s in scenarios.values()):
            warnings.append(f"behavior without scenario: {bid}")
    for sid, scenario in scenarios.items():
        references(scenario["behavior_ids"], behaviors, sid)
        references(scenario["evidence_ids"], evidence, sid)
        if (
            scenario["state"] in {"INCONCLUSIVE", "INVALID_EVALUATION"}
            and not scenario["evidence_ids"]
        ):
            errors.append(f"assessment requires retained evidence: {sid}")

    selector_results = []
    mapped: set[str] = set()
    mapped_scenarios: set[str] = set()
    for mid, mapping in mappings.items():
        error_count = len(errors)
        references(mapping["scenario_ids"], scenarios, mid)
        references(mapping["behavior_ids"], behaviors, mid)
        references(mapping.get("capability_ids", []), caps, mid)
        linked = {
            b
            for s in mapping["scenario_ids"]
            if s in scenarios
            for b in scenarios[s]["behavior_ids"]
        }
        if not set(mapping["behavior_ids"]).issubset(linked):
            errors.append(f"mapping behavior/scenario mismatch: {mid}")
        for sid in mapping["scenario_ids"]:
            if sid in scenarios and not set(mapping["behavior_ids"]) & set(
                scenarios[sid]["behavior_ids"]
            ):
                errors.append(f"mapping behavior/scenario mismatch: {mid}/{sid}")
        try:
            path = local_path(root, mapping["path"])
            file_check(mapping, mid)
            tree = ast.parse(path.read_text(encoding="utf-8"))
            # Explicit top-level pytest functions only. No import, fixture setup, or execution.
            functions = {
                n.name
                for n in tree.body
                if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
                and n.name.startswith("test_")
            }
            if mapping["selector"] not in functions:
                errors.append(f"missing selector: {mid}/{mapping['selector']}")
            selector_results.append(
                {
                    "id": mid,
                    "node": mapping["path"] + "::" + mapping["selector"],
                    "static_exists": mapping["selector"] in functions,
                    "counts_for_coverage": len(errors) == error_count
                    and mapping["coverage_role"] == "SCENARIO_CONTRIBUTION",
                    "coverage_role": mapping["coverage_role"],
                    "behavior_ids": mapping["behavior_ids"],
                    "scenario_ids": mapping["scenario_ids"],
                    "capability_ids": mapping.get("capability_ids", []),
                    "purpose": mapping["purpose"],
                    "collection": "UNVERIFIED",
                    "execution": "NOT_RUN",
                }
            )
        except (ValueError, OSError, SyntaxError) as exc:
            errors.append(f"invalid selector: {mid}: {exc}")
        if len(errors) == error_count and mapping["coverage_role"] == "SCENARIO_CONTRIBUTION":
            mapped.update(mapping["behavior_ids"])
            mapped_scenarios.update(mapping["scenario_ids"])
    for sid in scenarios:
        if sid not in mapped_scenarios:
            warnings.append(f"scenario without executable mapping: {sid}")
    for bid in behaviors:
        if bid not in mapped:
            warnings.append(f"behavior verification gap: {bid}")
    coverage = []
    for row in rows:
        cid = row["id"]
        bs = [b for b in behaviors.values() if cid in b["parents"]]
        ss = [s for s in scenarios.values() if set(s["behavior_ids"]) & {b["id"] for b in bs}]
        coverage.append(
            {
                **row,
                "definition": caps.get(cid, {}).get("state", "MISSING"),
                "behaviors": len(bs),
                "mapped_behaviors": sum(b["id"] in mapped for b in bs),
                "scenario_states": dict(sorted(Counter(s["state"] for s in ss).items())),
            }
        )
    return {
        "version": "qe-coverage-v0.1",
        "baseline_revision": registry["baseline_revision"],
        "input_sha256": {
            name: digest(local_path(root, name))
            for name in (
                source["path"],
                f"{QUALITY}/registry-v0.1.json",
                f"{QUALITY}/nfr-v0.1.json",
                f"{QUALITY}/schemas/registry-v0.1.schema.json",
                f"{QUALITY}/schemas/nfr-v0.1.schema.json",
                "scripts/quality/traceability.py",
            )
        },
        "valid": not errors,
        "errors": sorted(errors),
        "warnings": sorted(warnings),
        "metrics": {
            "functional_denominator": len(rows),
            "accounted": len(caps.keys() & baseline.keys()),
            "definition_states": dict(sorted(Counter(c["state"] for c in caps.values()).items())),
            "defined_behaviors": len(behaviors),
            "mapped_behaviors": len(mapped),
            "scenarios": len(scenarios),
            "mappings": len(mappings),
            "scenario_mappings": sum(
                m["coverage_role"] == "SCENARIO_CONTRIBUTION" for m in mappings.values()
            ),
            "component_only_mappings": sum(
                m["coverage_role"] == "COMPONENT_ONLY" for m in mappings.values()
            ),
            "current_registry_executions": 0,
            "current_registry_passes": 0,
            "collection_valid": "UNVERIFIED",
            "semantic_adequacy": "NOT_ESTABLISHED",
            "owner_acceptance": "NOT_ASSESSED_BY_THIS_REGISTRY",
            "nfr_denominator": len(nfrs),
            "approved_nfr_targets": 0,
        },
        "capabilities": coverage,
        "selectors": selector_results,
        "scenario_gaps": [
            {
                "id": s["id"],
                "state": s["state"],
                "orientation": s["orientation"],
                "dimensions": s["dimensions"],
                "has_valid_mapping": s["id"] in mapped_scenarios,
                "gap": s["gap"],
                "evidence_ids": s["evidence_ids"],
                "assessment": s["assessment"],
                "owner_acceptance": s["owner_acceptance"],
            }
            for s in scenarios.values()
        ],
        "historical_evidence": list(evidence.values()),
        "unmapped_test_inventory": "NOT_SCANNED: no claim about unrelated tests or Holdout",
    }


def markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Derived QE traceability coverage v0.1",
        "",
        "Read-only structural validation: "
        + ("VALID" if report["valid"] else "INVALID")
        + ". This is not capability acceptance.",
        "",
    ]
    if "metrics" not in report:
        return "\n".join(lines + report["errors"]) + "\n"
    m = report["metrics"]
    lines += [
        f"Baseline: `{report['baseline_revision']}`.",
        "",
        f"Functional inventory: **{m['accounted']}/{m['functional_denominator']} accounted for**; "
        f"definition states: {m['definition_states']}. No exclusions from the denominator.",
        "",
        f"Pilot definition population: {m['defined_behaviors']} behaviors, "
        f"{m['scenarios']} scenarios. "
        f"{m['mapped_behaviors']}/{m['defined_behaviors']} behaviors have mapped selectors; "
        f"{m['mappings']} mappings. Static existence is weaker than collection or execution.",
        f"Of these, {m['scenario_mappings']} are scenario contributions and "
        f"{m['component_only_mappings']} are component-only context, excluded from coverage.",
        "",
        "Current registry executions: **0**; current registry passes: **0**. Collection-valid "
        "coverage UNVERIFIED; semantic adequacy NOT_ESTABLISHED. Historical artifacts retain "
        "their original scope/revisions and do not become current-registry results. Owner "
        "acceptance is not assessed or inferred. Unrelated test inventory is not scanned.",
        "",
        f"Separate NFR population: {m['nfr_denominator']}; approved targets: 0; all PROPOSED.",
        "",
        "| Capability | Workbook name | Workbook status | Definition | Behaviors | Mapped |",
        "| --- | --- | --- | --- | ---: | ---: |",
    ]
    for c in report["capabilities"]:
        lines.append(
            f"| {c['id']} | {c['name']} | {c['status']} | {c['definition']} | "
            f"{c['behaviors']} | {c['mapped_behaviors']} |"
        )
    lines += [
        "",
        "## Pilot evidence gaps",
        "",
        "| Scenario | Orientation | Dimensions | State | Gap |",
        "| --- | --- | --- | --- | --- |",
    ]
    lines += [
        f"| {s['id']} | {s['orientation']} | {', '.join(s['dimensions'])} | "
        f"{s['state']} | {s['gap']} |"
        for s in report["scenario_gaps"]
    ]
    lines += ["", "## Retained historical evidence (context only)", ""]
    lines += [
        f"- {e['id']}: `{e['path']}`, source `{e['source_revision']}`, "
        f"run/campaign `{e['run_ref']}`, original {e['original_disposition']}. "
        f"SHA256 `{e['sha256']}`. {e['limitations']}"
        for e in report["historical_evidence"]
    ]
    lines += ["", "## Selector inspection (static only)", ""]
    lines += [
        f"- `{s['node']}`: static_exists={s['static_exists']}; collection UNVERIFIED; "
        f"execution NOT_RUN; role {s['coverage_role']}; "
        f"counts_for_coverage={s['counts_for_coverage']}. {s['purpose']}"
        for s in report["selectors"]
    ]
    lines += ["", "## Structural findings", ""]
    lines += [f"- ERROR: {e}" for e in report["errors"]]
    lines += [f"- WARNING: {w}" for w in report["warnings"]]
    lines += ["", "## Reproducibility", "", "Input SHA256 digests:", ""]
    lines += [f"- `{p}`: `{h}`" for p, h in report["input_sha256"].items()]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    args = parser.parse_args()
    try:
        report = validate()
    except (
        OSError,
        ValueError,
        KeyError,
        StopIteration,
        ET.ParseError,
        BadZipFile,
        SchemaError,
    ) as exc:
        report = {"valid": False, "errors": [f"invalid input: {exc}"], "warnings": []}
    if args.format == "markdown":
        print(markdown(report), end="")
    else:
        print(json.dumps(report, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
