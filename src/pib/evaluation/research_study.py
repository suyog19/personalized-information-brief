"""Offline study of authorized persisted research exports, never automated-review gold.

Run after real executions: ``python -m pib.evaluation.research_study MANIFEST EXPORTS
--audits AUDITS --summary-audits SUMMARY_AUDITS --output-prefix REPORT``.
EXPORTS is a JSON list of ResearchStudyExport
envelopes; AUDITS is a JSON list of IndependentSourceAudit records. Owner authorization
must occur before export. The harness validates bindings, not an IAM signature. A report
without independent source and summary audits is a pending study, not semantic acceptance evidence.
"""

import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

from pydantic import AwareDatetime, Field, model_validator

from pib.core.types import Contract


def text_fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def json_fingerprint(value: dict[str, Any]) -> str:
    return text_fingerprint(json.dumps(value, sort_keys=True, separators=(",", ":")))


class ResearchStudyCase(Contract):
    case_ref: str = Field(min_length=1, max_length=128)
    partition: Literal["DEV", "VALIDATION"]
    expression: str = Field(min_length=1, max_length=4000)
    purpose: str = Field(min_length=1, max_length=1000)
    coverage_questions: tuple[str, ...] = Field(min_length=1, max_length=15)


class ResearchStudyManifest(Contract):
    schema_version: Literal["research-study-v0.1"] = "research-study-v0.1"
    study_ref: str = Field(min_length=1, max_length=128)
    cases: tuple[ResearchStudyCase, ...] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def unique(self) -> "ResearchStudyManifest":
        if len({case.case_ref for case in self.cases}) != len(self.cases):
            raise ValueError("duplicate study case")
        return self


class ResearchStudyBinding(Contract):
    case_ref: str
    expression_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    canonical_ref: str = Field(min_length=1)
    canonical_version: int = Field(strict=True, gt=0)
    run_id: str = Field(min_length=1)


class ResearchStudyExport(Contract):
    binding: ResearchStudyBinding
    authorized_export: Literal[True]
    exported_at: AwareDatetime
    view: dict[str, Any]

    @model_validator(mode="after")
    def binding_matches(self) -> "ResearchStudyExport":
        for name in ("run_id", "canonical_ref", "canonical_version"):
            if self.view.get(name) != getattr(self.binding, name):
                raise ValueError("research view binding mismatch")
        if len(json.dumps(self.view).encode("utf-8")) > 5_000_000:
            raise ValueError("study export exceeds bound")
        return self


class IndependentSourceAudit(Contract):
    """Operator asserts an actual original-source check, bound to exact exported data."""

    run_id: str
    export_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    finding_ref: str
    observation_ref: str
    claim_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    passage_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    audit_ref: str = Field(min_length=1, max_length=512)
    operator_ref: str = Field(min_length=1, max_length=128)
    checked_at: AwareDatetime
    original_source_checked: Literal[True]
    verdict: Literal["SUPPORTED", "UNSUPPORTED", "UNCERTAIN"]
    note: str = Field(min_length=1, max_length=4000)


class IndependentSummaryAudit(Contract):
    """Mandatory operator check of summary assertions, separate from finding citations."""

    run_id: str
    export_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    summary_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    observation_refs: tuple[str, ...] = Field(default=(), max_length=40)
    audit_ref: str = Field(min_length=1, max_length=512)
    operator_ref: str = Field(min_length=1, max_length=128)
    checked_at: AwareDatetime
    original_sources_checked: Literal[True]
    summary_support: Literal["SUPPORTED", "UNSUPPORTED", "UNCERTAIN"]
    note: str = Field(min_length=1, max_length=4000)


def _items(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError("malformed research view collection")
    return value


def _checkpoint_family(event: dict[str, Any]) -> str:
    kind = str(event.get("kind", "")).lower()
    actor = str(event.get("actor", "")).lower()
    if "search" in kind or "discovery" in kind:
        return "discovery"
    if "inspect" in kind or "source" in kind:
        return "acquisition"
    if "review" in kind or "evaluat" in kind or actor == "evaluator":
        return "independent_evaluation"
    if "propos" in kind or "synth" in kind:
        return "synthesis"
    if "publication" in kind:
        return "publication"
    if "decision" in kind:
        data = event.get("data", {})
        return (
            "stopping" if isinstance(data, dict) and data.get("action") == "finish" else "strategy"
        )
    return "runtime"


def assess_batch(
    manifest: ResearchStudyManifest,
    exports: tuple[ResearchStudyExport, ...],
    audits: tuple[IndependentSourceAudit, ...] = (),
    *,
    baseline: dict[str, Any] | None = None,
    summary_audits: tuple[IndependentSummaryAudit, ...] = (),
) -> dict[str, Any]:
    """Synthesize actual observations; operator checks are distinct from model verdicts."""
    cases = {case.case_ref: case for case in manifest.cases}
    if len({item.binding.case_ref for item in exports}) != len(exports):
        raise ValueError("one run per case per batch required")
    if len({item.binding.run_id for item in exports}) != len(exports):
        raise ValueError("duplicate run export")
    audit_map: dict[tuple[str, str, str], IndependentSourceAudit] = {}
    summary_map = {audit.run_id: audit for audit in summary_audits}
    if len(summary_map) != len(summary_audits):
        raise ValueError("duplicate independent summary audit")
    used_summary_audits: set[str] = set()
    for supplied_audit in audits:
        key = (supplied_audit.run_id, supplied_audit.finding_ref, supplied_audit.observation_ref)
        if key in audit_map:
            raise ValueError("duplicate independent audit")
        audit_map[key] = supplied_audit
    used_audits: set[tuple[str, str, str]] = set()
    reports: list[dict[str, Any]] = []
    failures: Counter[str] = Counter()
    supported_runs = 0
    audited_supported_runs = 0
    unsupported_supported_runs = 0
    published_runs = 0
    audited_published_runs = 0
    unsupported_published_runs = 0
    total_cost = 0.0
    unknown_costs = 0
    for export in exports:
        binding, view = export.binding, export.view
        case = cases.get(binding.case_ref)
        if case is None or binding.expression_sha256 != text_fingerprint(case.expression):
            raise ValueError("export does not bind the declared case expression")
        status = view.get("status")
        if status not in {
            "QUEUED",
            "RUNNING",
            "COMPLETED",
            "FAILED",
            "CANCELLED",
            "SUPERSEDED",
            "REVOKED",
        }:
            raise ValueError("unknown research status")
        outcome = view.get("outcome") or {}
        publication = view.get("publication") or {}
        assessment = outcome.get("assessment", "UNKNOWN")
        eligible = publication.get("eligible") is True
        published = publication.get("disposition") == "PUBLISHED"
        supported = status == "COMPLETED" and assessment == "SUFFICIENT" and eligible and published
        accepted_publication = status == "COMPLETED" and eligible and published
        published_runs += int(accepted_publication)
        supported_runs += int(supported)
        evaluation = view.get("evaluation") or {}
        issues = _items(evaluation.get("issues", []))
        run_failures = set()
        if status == "FAILED":
            run_failures.add("technical_execution_failure")
        if published and any(issue.get("severity") in {"MATERIAL", "CRITICAL"} for issue in issues):
            run_failures.add("publication_veto_failure")
        if publication.get("disposition") == "WITHHELD":
            run_failures.add("proposal_withheld_for_review")
        if outcome.get("unmet_requirements"):
            run_failures.add("mandatory_coverage_unmet")
        observations = {
            item["observation_ref"]: item for item in _items(view.get("observations", []))
        }
        briefing = view.get("briefing") or {}
        findings = _items(briefing.get("findings", []))
        claims = {item["finding_ref"]: item for item in _items(outcome.get("findings", []))}
        export_hash = json_fingerprint(view)
        checklist = []
        complete_audit = bool(findings)
        unsupported = False
        unsupported_claim = False
        for finding in findings:
            claim = claims.get(finding["finding_ref"], {}).get("claim")
            if not isinstance(claim, str) or finding.get("text") != claim:
                run_failures.add("claim_lineage_or_representation_failure")
                complete_audit = False
                continue
            citations = finding.get("citation_observation_refs", [])
            if not citations:
                run_failures.add("citation_closure_failure")
                complete_audit = False
            for ref in citations:
                observation = observations.get(ref)
                key = (binding.run_id, finding["finding_ref"], ref)
                audit = audit_map.get(key)
                passage = observation.get("excerpt") if observation else None
                audit_status = "PENDING"
                if observation is None:
                    run_failures.add("citation_closure_failure")
                if audit:
                    if (
                        audit.export_sha256 != export_hash
                        or audit.claim_sha256 != text_fingerprint(claim)
                        or not isinstance(passage, str)
                        or audit.passage_sha256 != text_fingerprint(passage)
                    ):
                        raise ValueError("independent source audit binding mismatch")
                    used_audits.add(key)
                    audit_status = audit.verdict
                    unsupported |= audit.verdict == "UNSUPPORTED"
                    unsupported_claim |= audit.verdict == "UNSUPPORTED"
                    if audit.verdict == "UNCERTAIN":
                        run_failures.add("independent_audit_uncertain")
                        complete_audit = False
                else:
                    complete_audit = False
                checklist.append(
                    {
                        "finding_ref": finding["finding_ref"],
                        "claim": claim,
                        "claim_sha256": text_fingerprint(claim),
                        "observation_ref": ref,
                        "source_url": observation.get("source_url") if observation else None,
                        "passage_sha256": text_fingerprint(passage)
                        if isinstance(passage, str)
                        else None,
                        "status": audit_status,
                        "checks": [
                            "Open the original source within current rights",
                            "Compare the exact claim with the original passage and context",
                            "Check quantifiers, dates, causal limits and contradictions",
                            "Check accepted mandatory need and source/time constraints",
                        ],
                        "audit_ref": audit.audit_ref if audit else None,
                    }
                )
        summary = briefing.get("summary")
        summary_audit = summary_map.get(binding.run_id)
        summary_status = "PENDING"
        if summary_audit:
            if (
                summary_audit.export_sha256 != export_hash
                or not isinstance(summary, str)
                or summary_audit.summary_sha256 != text_fingerprint(summary)
                or not set(summary_audit.observation_refs).issubset(observations)
            ):
                raise ValueError("independent summary audit binding mismatch")
            used_summary_audits.add(binding.run_id)
            summary_status = summary_audit.summary_support
            unsupported |= summary_status == "UNSUPPORTED"
            if summary_status == "UNSUPPORTED":
                run_failures.add("independently_detected_unsupported_summary")
            if summary_status == "UNCERTAIN":
                run_failures.add("independent_summary_audit_uncertain")
        complete_publication_audit = complete_audit and summary_status in {
            "SUPPORTED",
            "UNSUPPORTED",
        }
        if unsupported_claim:
            run_failures.add("independently_detected_unsupported_claim")
        if unsupported:
            if accepted_publication:
                run_failures.add("evaluator_false_acceptance")
        if accepted_publication and complete_publication_audit:
            audited_published_runs += 1
            unsupported_published_runs += int(unsupported)
        if supported and complete_publication_audit:
            audited_supported_runs += 1
            unsupported_supported_runs += int(unsupported)
        events = _items(view.get("events", []))
        sequences: list[int] = []
        for event in events:
            sequence = event.get("sequence")
            if not isinstance(sequence, int) or isinstance(sequence, bool):
                raise ValueError("timeline order or identity invalid")
            sequences.append(sequence)
        if sequences != sorted(set(sequences)):
            raise ValueError("timeline order or identity invalid")
        checkpoints = [
            {
                "event_ref": event.get("event_ref"),
                "sequence": event["sequence"],
                "family": _checkpoint_family(event),
                "summary": event.get("summary"),
                "assessment": "OBSERVED_NOT_INDEPENDENTLY_SCORED",
            }
            for event in events
        ]
        usage = view.get("usage") or {}
        cost = usage.get("cost_usd")
        if isinstance(cost, (int, float)) and cost >= 0 and cost < float("inf"):
            total_cost += cost
        else:
            cost = "UNKNOWN"
            unknown_costs += 1
        latency: float | str = "UNKNOWN"
        if view.get("started_at") and view.get("completed_at"):
            latency = (
                datetime.fromisoformat(view["completed_at"].replace("Z", "+00:00"))
                - datetime.fromisoformat(view["started_at"].replace("Z", "+00:00"))
            ).total_seconds() * 1000
            if latency < 0:
                raise ValueError("negative run duration")
        failures.update(run_failures)
        reports.append(
            {
                "case_ref": case.case_ref,
                "expression_sha256": binding.expression_sha256,
                "partition": case.partition,
                "run_id": binding.run_id,
                "canonical_ref": binding.canonical_ref,
                "canonical_version": binding.canonical_version,
                "export_sha256": export_hash,
                "status": status,
                "assessment": assessment,
                "publication": publication,
                "automated_verdict": evaluation.get("verdict", "NOT_EVALUATED"),
                "source_audit_status": "AUDITED" if complete_audit else "PENDING",
                "source_audit_checklist": checklist,
                "summary_audit_status": summary_status,
                "summary_support": summary_status,
                "summary_audit_checklist": {
                    "summary": summary,
                    "summary_sha256": text_fingerprint(summary)
                    if isinstance(summary, str)
                    else None,
                    "status": summary_status,
                    "checks": [
                        "Identify every material assertion in the exact summary",
                        "Compare each assertion with original sources and inspected context",
                        "Ensure summary preserves uncertainty and mandatory need coverage",
                        "Do not infer support from evaluator ACCEPT or supported findings",
                    ],
                    "audit_ref": summary_audit.audit_ref if summary_audit else None,
                },
                "observed_checkpoints": checkpoints,
                "automated_checkpoint_assessments": evaluation.get("checkpoints", []),
                "coverage_questions": list(case.coverage_questions),
                "coverage_assessment": "PENDING_OPERATOR_REVIEW",
                "utility_assessment": "PENDING_OPERATOR_REVIEW",
                "readability_assessment": "PENDING_OPERATOR_REVIEW",
                "unmet_requirements": outcome.get("unmet_requirements", []),
                "cost_usd": cost,
                "latency_ms": latency,
                "distinct_source_host_count": len(
                    {
                        urlsplit(str(item.get("source_url", ""))).hostname
                        for item in observations.values()
                        if item.get("source_url")
                    }
                ),
                "source_independence_assessment": "PENDING_OPERATOR_REVIEW",
                "failure_classes": sorted(run_failures),
            }
        )
    if set(audit_map) != used_audits:
        raise ValueError("unused audit or audit for unavailable claim")
    if set(summary_map) != used_summary_audits:
        raise ValueError("unused independent summary audit")
    rate: float | str = "UNKNOWN"
    if supported_runs and supported_runs == audited_supported_runs:
        rate = unsupported_supported_runs / supported_runs
    all_publication_rate: float | str = "UNKNOWN"
    if published_runs and published_runs == audited_published_runs:
        all_publication_rate = unsupported_published_runs / published_runs
    report: dict[str, Any] = {
        "schema_version": "research-study-report-v0.1",
        "study_ref": manifest.study_ref,
        "evidence_status": "REAL_EXPORTS_SOURCE_AUDIT_PENDING"
        if any(
            item["source_audit_status"] == "PENDING"
            or item["summary_audit_status"] in {"PENDING", "UNCERTAIN"}
            for item in reports
        )
        else "EXPORTED_CLAIMS_AUDITED_NEED_COVERAGE_PENDING",
        "notice": "Automated evaluator is not gold; operator need-coverage review "
        "and UAT remain separate.",
        "runs": reports,
        "missing_case_refs": sorted(set(cases) - {export.binding.case_ref for export in exports}),
        "metrics": {
            "export_count": len(exports),
            "supported_published_runs": supported_runs,
            "all_eligible_published_runs": published_runs,
            "audited_all_eligible_published_runs": audited_published_runs,
            "all_publication_material_unsupported_approval_rate": all_publication_rate,
            "all_publication_unsupported_approval_definition": "Fraction of all completed "
            "eligible published runs, including partial outcomes, with at least one "
            "independently unsupported finding-source linkage or summary assertion; UNKNOWN "
            "until all eligible published runs have complete determinate source "
            "and summary audits.",
            "audited_supported_runs": audited_supported_runs,
            "material_unsupported_approval_rate": rate,
            "unsupported_approval_definition": "Fraction of sufficient published runs with "
            "at least one independently unsupported finding-source linkage or summary assertion; "
            "UNKNOWN until "
            "all such runs have complete, determinate source and summary audits.",
            "false_abstention_rate": "UNKNOWN",
            "cost_usd_observed_total": total_cost,
            "cost_unknown_run_count": unknown_costs,
            "failure_classes": dict(sorted(failures.items())),
        },
        "improvement_review": {
            "status": "PENDING_WHOLE_BATCH_SYNTHESIS",
            "instruction": "Review recurring classes across the whole batch before generic "
            "changes; "
            "retest prior DEV plus fresh VALIDATION. Holdout remains sealed.",
        },
    }
    if not reports:
        report["evidence_status"] = "NO_RUN_EXPORTS"
    if baseline is not None:
        prior = {item["case_ref"]: item for item in baseline.get("runs", [])}
        for item in reports:
            previous = prior.get(item["case_ref"])
            if previous and previous.get("expression_sha256") != item["expression_sha256"]:
                raise ValueError("baseline comparison changes declared expression")
        report["comparison"] = [
            {
                "case_ref": item["case_ref"],
                "baseline_run_id": prior.get(item["case_ref"], {}).get("run_id"),
                "retest_run_id": item["run_id"],
                "baseline_failures": prior.get(item["case_ref"], {}).get("failure_classes", []),
                "retest_failures": item["failure_classes"],
                "new_validation": item["partition"] == "VALIDATION"
                and item["case_ref"] not in prior,
                "semantic_improvement": "PENDING_INDEPENDENT_REVIEW",
                "execution_evidence": "REUSED_EXPORT_NO_RETEST"
                if prior.get(item["case_ref"], {}).get("run_id") == item["run_id"]
                else "NEW_RUN_EXPORT",
            }
            for item in reports
        ]
    return report


def readable_report(report: dict[str, Any]) -> str:
    lines = [
        f"# Research study: {report['study_ref']}",
        "",
        report["notice"],
        "",
        f"Evidence status: {report['evidence_status']}",
        "",
        "| Case | Run status | Outcome | Source audit | Summary audit | Cost USD | Latency ms |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in report["runs"]:
        lines.append(
            f"| {item['case_ref']} | {item['status']} | {item['assessment']} | "
            f"{item['source_audit_status']} | {item['summary_audit_status']} | "
            f"{item['cost_usd']} | {item['latency_ms']} |"
        )
    lines.extend(
        [
            "",
            "Unsupported approval rate: "
            + str(report["metrics"]["material_unsupported_approval_rate"]),
            "All eligible publications unsupported approval rate (including partial): "
            + str(report["metrics"]["all_publication_material_unsupported_approval_rate"]),
            "",
            "Coverage, false abstention, whole-batch improvement decisions and manual UAT "
            "remain pending.",
            "",
            "Source audit checklist and observed checkpoint links are in the companion JSON.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("exports", type=Path)
    parser.add_argument("--audits", type=Path)
    parser.add_argument("--summary-audits", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--output-prefix", type=Path, required=True)
    args = parser.parse_args()
    manifest = ResearchStudyManifest.model_validate_json(args.manifest.read_text(encoding="utf-8"))
    exports = tuple(
        ResearchStudyExport.model_validate(item)
        for item in json.loads(args.exports.read_text(encoding="utf-8"))
    )
    audits = (
        tuple(
            IndependentSourceAudit.model_validate(item)
            for item in json.loads(args.audits.read_text(encoding="utf-8"))
        )
        if args.audits
        else ()
    )
    baseline = json.loads(args.baseline.read_text(encoding="utf-8")) if args.baseline else None
    summary_audits = (
        tuple(
            IndependentSummaryAudit.model_validate(item)
            for item in json.loads(args.summary_audits.read_text(encoding="utf-8"))
        )
        if args.summary_audits
        else ()
    )
    report = assess_batch(
        manifest, exports, audits, baseline=baseline, summary_audits=summary_audits
    )
    args.output_prefix.parent.mkdir(parents=True, exist_ok=True)
    args.output_prefix.with_suffix(".json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    args.output_prefix.with_suffix(".md").write_text(readable_report(report), encoding="utf-8")


if __name__ == "__main__":
    main()
