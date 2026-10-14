"""Four-request Development fidelity follow-up; no research or final publication."""

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from pib.agents.brief_composer import FIDELITY_INSTRUCTIONS
from pib.bootstrap.briefing_evaluation import authorized_evaluation_model
from pib.core.final_brief import (
    FIDELITY_VERSION,
    BriefInput,
    FidelityResponse,
    FinalBriefContent,
    fidelity_fingerprint,
    fingerprint,
    validate_content,
    validate_fidelity_references,
)
from pib.evaluation.briefing import write_once
from pib.evaluation.briefing_budget import (
    AccountedBriefModel,
    BriefEvaluationLedger,
    EvaluationStop,
)
from pib.evaluation.briefing_fixtures import DEVELOPMENT, ROOT, admitted_cases, fixture_input
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.model.models import ModelRequest
from pib.model.ports import ModelPort
from pib.model.schema import structured_schema

RUN = "briefing-fidelity-dev-v0.4"
SCOPE = "cluster1-fidelity-v0.3-2026-10-14"


def requests(previous: Path) -> list[tuple[str, str, ModelRequest, BriefInput]]:
    raw = previous.read_bytes()
    manifest = json.loads((DEVELOPMENT / "results-v0.3.json").read_text(encoding="utf-8"))
    recorded = next(c for c in manifest["cases"] if c["case_id"] == "missing-source-requirement")
    if hashlib.sha256(raw).hexdigest() != recorded["private_record_sha256"]:
        raise EvaluationStop("Preserved v0.2 result digest differs")
    record = json.loads(raw)
    input = BriefInput.model_validate(record["admitted_input"])
    if fingerprint(input.model_dump(mode="json")) != recorded["input_fingerprint"]:
        raise EvaluationStop("Preserved admitted input differs")
    revision = FinalBriefContent.model_validate(record["composition"]["attempts"][-1]["content"])
    seed = FinalBriefContent.model_validate(record["composition"]["attempts"][0]["content"])
    extra, faithful = fixture_input(
        {
            "id": "qualified-missing-period-v0.4",
            "need": "Compare July and August measurements for this pilot.",
            "source_passage": (
                "The pilot report records an August measurement of 17. "
                "No July measurement was available."
            ),
            "approved_findings": ["The pilot report records an August measurement of 17."],
            "links": [[0]],
            "qualification": (
                "Only this pilot and August are represented; no July measurement was available."
            ),
            "unmet_requirement": "The requested July measurement was unavailable.",
            "candidate_summary": (
                "The pilot report records 17 for August; the July comparison remains unavailable."
            ),
        }
    )
    uncertain, adverse = fixture_input(
        next(c for c in admitted_cases() if c["id"] == "strengthened-conclusion")
    )
    values = [
        ("recorded-faithful-partial", "ACCEPT", input, revision),
        ("qualified-missing-period", "ACCEPT", extra, faithful),
        ("unsupported-verification", "REJECT", input, seed),
        ("strengthened-uncertainty", "REJECT", uncertain, adverse),
    ]
    result = []
    for ident, expected, approved, content in values:
        validate_content(approved, content)
        body = {
            "approved_research": approved.model_dump(mode="json"),
            "brief": content.model_dump(mode="json"),
        }
        if contains_research_secret_or_payment_data(body):
            raise EvaluationStop("Public Development request violates privacy preflight")
        request = ModelRequest(
            operation_ref=f"{RUN}:case:{ident}:fidelity:0",
            instructions=FIDELITY_INSTRUCTIONS,
            input_json=json.dumps(body),
            prompt_version=FIDELITY_VERSION,
            output_schema_version=FIDELITY_VERSION,
            max_output_tokens=2500,
        )
        result.append((ident, expected, request, approved))
    return result


async def evaluate(
    model: ModelPort, values: list[tuple[str, str, ModelRequest, BriefInput]], output: Path
) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for ident, expected, request, approved in values:
        target = output / (ident + ".json")
        # Always enter the accounted model; a matching successful receipt replays,
        # while failed/unknown requests cannot become a second provider attempt.
        response = await model.generate(request, FidelityResponse)
        judgment = FidelityResponse.model_validate(response.output)
        validate_fidelity_references(approved, judgment)
        content = FinalBriefContent.model_validate(json.loads(request.input_json)["brief"])
        record: dict[str, Any] = {
            "partition": "DEVELOPMENT",
            "case_id": ident,
            "expected_verdict": expected,
            "request": request.model_dump(mode="json"),
            "input_content_fingerprint": fidelity_fingerprint(approved, content),
            "schema_sha256": fingerprint(structured_schema(FidelityResponse)),
            "response": response.model_dump(mode="json"),
            "verdict_matches_expected": judgment.verdict == expected,
            "independent_source_assessment": "PENDING_AUTHOR_REVIEW",
            "evidence_kind": "REAL_MODEL_ON_PUBLIC_SYNTHETIC_DEVELOPMENT_RESEARCH",
            "production_publication": False,
        }
        if target.exists():
            if json.loads(target.read_text(encoding="utf-8")) != record:
                raise EvaluationStop("Recorded result differs; preserve both and stop")
        else:
            write_once(target, record)
        print(
            json.dumps({"case": ident, "verdict": judgment.verdict, "expected": expected}),
            flush=True,
        )


async def dispatch(subject: str, previous: Path, approval: str) -> None:
    if not approval or os.environ.get("AWS_PROFILE") != "pii-dev-workload":
        raise EvaluationStop("Fresh explicit approval and own DEV workload profile required")
    if FIDELITY_VERSION != "brief-fidelity-v0.3":
        raise EvaluationStop("Approved active fidelity version differs")
    values = requests(previous)
    output = ROOT / "local-dev-private/cluster1-fidelity-evaluation-v0.4"
    ledger_root = (
        Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
        / "PIB/cluster1-evaluation"
    )
    async with authorized_evaluation_model(subject) as authorized:
        output.mkdir(parents=True, exist_ok=True)
        authority = {
            "approval_ref": approval,
            "owner_hash": authorized.owner_hash,
            "authority": "FRESH_SIGV4_DEV_OPERATOR",
            "scope": SCOPE,
            "model": "gpt-6-sol",
            "max_calls": 4,
            "max_usd_including_unresolved": 0.60,
            "request_fingerprints": [
                fingerprint(r.model_dump(mode="json")) for _, _, r, _ in values
            ],
            "original_v02_result_sha256": hashlib.sha256(previous.read_bytes()).hexdigest(),
        }
        path = output / "authority.json"
        if path.exists():
            if json.loads(path.read_text(encoding="utf-8")) != authority:
                raise EvaluationStop("Immutable authority/plan differs")
        else:
            write_once(path, authority)
        ledger = BriefEvaluationLedger(
            ledger_root / "approved-fidelity-v04-20261014.sqlite3",
            max_calls=4,
            max_usd=0.60,
            scope=SCOPE,
            max_output_tokens=2500,
        )
        model = AccountedBriefModel(
            authorized.model, ledger, output / "usage-events.jsonl", preflight=authorized.check
        )
        try:
            await evaluate(model, values, output)
        finally:
            print(json.dumps({"accounting": ledger.summary()}), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous-result", type=Path, required=True)
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument("--subject-id")
    parser.add_argument("--approval-ref")
    args = parser.parse_args()
    values = requests(args.previous_result)
    if not args.dispatch:
        print(
            json.dumps(
                {
                    "cases": [i for i, _, _, _ in values],
                    "provider_calls": 0,
                    "maximum_calls": 4,
                    "maximum_usd": 0.60,
                }
            )
        )
    elif not args.subject_id or not args.approval_ref:
        raise EvaluationStop("Actual DEV owner and explicit approval required")
    else:
        asyncio.run(dispatch(args.subject_id, args.previous_result, args.approval_ref))


if __name__ == "__main__":
    main()
