"""Generate pilot reports from validated execution records and the unchanged registry."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from scripts.quality.execution import REGISTRY, import_run, registry, source
from scripts.quality.traceability import ROOT, digest, workbook_rows

PILOTS = ("RES-05", "BRF-06", "USR-09")


def build(root: Path, runs: list[dict[str, Any]]) -> dict[str, Any]:
    r = registry(root)
    identities = [x.get("run", {}).get("run_id") for x in runs]
    if len(identities) != len(set(identities)):
        raise ValueError("duplicate run identity")
    rows = {x["id"]: x for x in workbook_rows(root / r["workbook"]["path"])}
    caps = []
    for cid in PILOTS:
        behaviors = [b for b in r["behaviors"] if cid in b["parents"]]
        bids = {b["id"] for b in behaviors}
        scenarios = [s for s in r["scenarios"] if bids.intersection(s["behavior_ids"])]
        mappings = []
        for m in r["mappings"]:
            if not (bids.intersection(m["behavior_ids"]) or cid in m.get("capability_ids", [])):
                continue
            attempts = [
                {**case, "run_id": run["run"]["run_id"], "executed_at": run["run"]["started_at"]}
                for run in runs
                if run["eligible"]
                for case in run["results"]
                if case["mapping_id"] == m["id"]
            ]
            # Latest by actual case, never erase a failure from retained attempts.
            latest: dict[str, Any] = {}
            for a in sorted(attempts, key=lambda x: x["executed_at"]):
                latest[a["nodeid"]] = a
            mappings.append(
                {
                    **m,
                    "static_exists": True,
                    "collection": "COLLECTED" if attempts else "UNVERIFIED",
                    "execution": "RECORDED" if attempts else "NOT_RUN",
                    "latest_cases": list(latest.values()),
                    "attempts": attempts,
                }
            )
        caps.append(
            {
                **rows[cid],
                "behaviors": behaviors,
                "scenarios": scenarios,
                "mappings": mappings,
                "assessment": "DETERMINISTIC_CONTRIBUTIONS_ONLY; FULL_CAPABILITY_NOT_ESTABLISHED",
                "semantic_adequacy": "NOT_ESTABLISHED",
                "formal_acceptance": "NOT_INFERRED; existing owner decisions unchanged",
                "outstanding_acceptance_conditions": [
                    {
                        "scenario_id": s["id"],
                        "required_verification_types": s["dimensions"],
                        "retained_state": s["state"],
                        "gap": s["gap"],
                        "limitation": s["assessment"],
                        "owner_acceptance": s["owner_acceptance"],
                    }
                    for s in scenarios
                ],
            }
        )
    compact = []
    for run in runs:
        p = run.get("run", {})
        compact.append(
            {
                **{k: v for k, v in run.items() if k != "run"},
                "run": {
                    **{k: v for k, v in p.items() if k != "source"},
                    "source": {k: v for k, v in p.get("source", {}).items() if k != "files"},
                },
            }
        )
    return {
        "version": "qe-capability-evidence-pilot-v1",
        "registry_sha256": digest(root / REGISTRY),
        "workbook": r["workbook"],
        "source_context_sha256": source(root)["context_sha256"],
        "functional_denominator": len(rows),
        "scenario_denominator": len(r["scenarios"]),
        "outcomes": dict(
            Counter(c["outcome"] for x in runs if x["eligible"] for c in x["results"])
        ),
        "runs": compact,
        "capabilities": caps,
        "limits": [
            "Only declared selected executions are imported; missing mappings remain NOT_RUN.",
            "PASS is an assertion outcome, never scenario adequacy or capability acceptance.",
            "Deterministic fixtures do not establish real-model semantic correctness.",
            "Integration mappings NOT_RUN: Issue #91 launcher exposes a fixed local_stack witness, "
            "not selected native integration/JUnit execution; harness extension excluded here.",
            "Historical records preserve their identities and original limitations; no CI totals "
            "are converted to scenario results.",
            "Raw receipts/logs/XML remain outside Git. Re-import requires these artifacts; "
            "committed summaries alone are not raw-artifact validation or signed attestation.",
        ],
        "historical_evidence": r["evidence"],
    }


def render(report: dict[str, Any], cid: str | None = None) -> str:
    lines = [
        f"# {cid or 'Aggregate'} capability evidence pilot",
        "",
        f"Inventory: {report['functional_denominator']}/78 capabilities; "
        f"{report['scenario_denominator']}/12 unchanged scenarios.",
        "",
        f"Selected eligible outcomes: {report['outcomes']}.",
        "",
        "Eligibility was evaluated at import against the recorded source context. "
        "Re-rendering normalized records does not refresh eligibility or validate raw artifacts.",
        "",
    ]
    for run in report["runs"]:
        p = run.get("run", {})
        lines += [
            f"Run `{p.get('run_id')}`: eligible={run['eligible']}; "
            f"errors={run['errors']}. Source `{p.get('source', {}).get('revision')}`; "
            f"started {p.get('started_at')}; profile `{p.get('profile')}`.",
            "",
            f"Receipt `{run['receipt_ref']}` SHA256 `{run.get('receipt_sha256')}`.",
            "",
        ]
    for cap in report["capabilities"]:
        if cid and cap["id"] != cid:
            continue
        lines += [
            f"## {cap['id']} - {cap['name']}",
            "",
            f"Authoritative workbook status: **{cap['status']}** (row {cap['row']}). "
            f"Assessment: {cap['assessment']}. {cap['formal_acceptance']}.",
            "",
        ]
        for b in cap["behaviors"]:
            lines += [
                f"### {b['id']}",
                "",
                b["expected"],
                "",
                b["prohibited"],
                "",
                "Sources: "
                + "; ".join(f"`{s['path']}` SHA256 `{s['sha256']}`" for s in b["sources"]),
                "",
            ]
            for s in cap["scenarios"]:
                if b["id"] not in s["behavior_ids"]:
                    continue
                lines += [
                    f"Scenario `{s['id']}`; requires {', '.join(s['dimensions'])}; "
                    f"retained assessment state **{s['state']}**.",
                    "",
                    f"Outstanding acceptance evidence: {s['gap']} {s['assessment']}",
                    "",
                    "Retained evidence: " + (", ".join(s["evidence_ids"]) or "none"),
                    "",
                ]
                linked = [m for m in cap["mappings"] if s["id"] in m["scenario_ids"]]
                if not linked:
                    lines += [
                        "No executable mapping; execution NOT_RUN; adequacy NOT_ESTABLISHED.",
                        "",
                    ]
                for m in linked:
                    lines += mapping_lines(m)
        components = [m for m in cap["mappings"] if m["coverage_role"] == "COMPONENT_ONLY"]
        if components:
            lines += ["### Component context (excluded from scenario coverage)", ""]
            for m in components:
                lines += mapping_lines(m)
    lines += [
        "## Limitations",
        "",
        *[f"- {v}" for v in report["limits"]],
        "",
        "## Historical context (unchanged; not current scenario executions)",
        "",
    ]
    evidence_ids = {
        e
        for c in report["capabilities"]
        if not cid or c["id"] == cid
        for s in c["scenarios"]
        for e in s["evidence_ids"]
    }
    for e in report["historical_evidence"]:
        if e["id"] in evidence_ids:
            lines += [
                f"- {e['id']}: `{e['path']}`, SHA256 `{e['sha256']}`, "
                f"source `{e['source_revision']}`, run `{e['run_ref']}`, "
                f"original {e['original_disposition']}. {e['limitations']}"
            ]
    return "\n".join(lines) + "\n"


def mapping_lines(m: dict[str, Any]) -> list[str]:
    lines = [
        f"Mapping `{m['id']}` ({m['coverage_role']}), selector "
        f"`{m['path']}::{m['selector']}`; exists=True; collection={m['collection']}; "
        f"execution={m['execution']}.",
        "",
        m["purpose"],
        "",
    ]
    for case in m["latest_cases"]:
        lines += [
            f"- **{case['outcome']}** `{case['nodeid']}`; "
            f"{case['duration_seconds']} s; run `{case['run_id']}`; "
            f"call executed={case['call_executed']}; "
            f"scenario contribution={case['contributes']}; "
            f"mapping version `{case['mapping_version']}`.",
            f"  Artifact `{case['artifact_ref']}`, SHA256 `{case['artifact_sha256']}`.",
        ]
    if m["attempts"]:
        lines += [f"Retained attempts: {dict(Counter(x['outcome'] for x in m['attempts']))}.", ""]
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", nargs="*", type=Path)
    parser.add_argument("--revision")
    parser.add_argument(
        "--records", type=Path, help="Re-render existing normalized report; no revalidation"
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.records:
        if args.receipts or args.revision:
            parser.error("--records cannot re-import artifacts")
        report = json.loads(args.records.read_text(encoding="utf-8"))
    else:
        if not args.receipts or not args.revision:
            parser.error("receipts and --revision required for import")
        report = build(ROOT, [import_run(ROOT, p.resolve(), args.revision) for p in args.receipts])
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "pilot-evidence-v1.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    for cid in (*PILOTS, None):
        name = cid or "pilot"
        (args.output / f"{name}-evidence-v1.md").write_text(render(report, cid), encoding="utf-8")
    if any(not run["eligible"] for run in report["runs"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
