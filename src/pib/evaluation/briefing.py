"""Cluster 1 composer-only Development evaluation. No research or publication."""

import argparse
import asyncio
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.agents.brief_composer import COMPOSE_INSTRUCTIONS, FIDELITY_INSTRUCTIONS, BriefComposer
from pib.bootstrap.briefing_evaluation import authorized_evaluation_model
from pib.core.errors import PortError
from pib.core.final_brief import (
    BRIEF_SCHEMA,
    COMPOSER_PROMPT,
    FIDELITY_VERSION,
    FidelityResponse,
    FinalBriefContent,
    fingerprint,
    validate_composition,
)
from pib.evaluation.briefing_budget import (
    AccountedBriefModel,
    BriefEvaluationLedger,
    EvaluationStop,
)
from pib.evaluation.briefing_fixtures import DEVELOPMENT, ROOT, admitted_cases, fixture_input
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.model.ports import ModelPort

RUN = "briefing-dev-v0.3"


class CandidateSeed:
    """Explicit unbilled adversarial fixture, followed by real review/revision."""

    def __init__(self, inner: ModelPort, candidate: FinalBriefContent) -> None:
        self.inner, self.candidate, self.used = inner, candidate, False

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        if not self.used:
            if output_type != FinalBriefContent:
                raise EvaluationStop("Seed may only replace the first composition fixture")
            self.used = True
            return ModelResponse(
                output=self.candidate.model_dump(mode="json"),
                provider="authored-development-fixture",
                model="unbilled-adversarial-seed",
                usage=ModelUsage(input_tokens=0, output_tokens=0, cost_usd=0),
            )
        return await self.inner.generate(request, output_type)


def write_once(path: Path, value: dict[str, Any]) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())


async def evaluate(model: ModelPort, output: Path, ledger: BriefEvaluationLedger) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for case in admitted_cases():
        target = output / (case["id"] + ".json")
        if target.exists():
            continue
        input, candidate = fixture_input(case)
        negative = case["expected_fidelity"] == "REJECT"
        actual = CandidateSeed(model, candidate) if negative else model
        record: dict[str, Any] = {
            "partition": "DEVELOPMENT",
            "case_id": case["id"],
            "admitted_input": input.model_dump(mode="json"),
            "evidence_kind": "REAL_MODEL_ON_OWNER_APPROVED_SYNTHETIC_RESEARCH",
            "adversarial_seed": candidate.model_dump(mode="json") if negative else None,
            "seed_is_model_output": False,
            "expected_first_fidelity": case["expected_fidelity"],
            "before": ledger.summary(),
            "production_publication": False,
        }
        try:
            composition = await BriefComposer(actual).compose(
                input, operation_ref=RUN + ":case:" + case["id"], now=lambda: datetime.now(UTC)
            )
            record["composition"] = composition.model_dump(mode="json")
            if composition.disposition == "PUBLISHED":
                validate_composition(input, composition)
            first = composition.attempts[0].fidelity
            record["expected_verdict_observed"] = (
                first is not None and first.verdict == case["expected_fidelity"]
            )
            # This is control-path evidence, never the independent semantic assessment.
            record["independent_source_assessment"] = "PENDING_AUTHOR_REVIEW"
        except (PortError, EvaluationStop, ValueError) as error:
            record["error_code"] = (
                error.error.code if isinstance(error, PortError) else type(error).__name__
            )
            record["after"] = ledger.summary()
            write_once(target, record)
            raise
        record["after"] = ledger.summary()
        write_once(target, record)
        print(
            json.dumps(
                {
                    "case": case["id"],
                    "budget": ledger.summary(),
                    "disposition": composition.disposition,
                    "expected_first_verdict": record["expected_verdict_observed"],
                }
            )
        )


async def probes(model: ModelPort, output: Path) -> None:
    input, candidate = fixture_input(admitted_cases()[0])
    for role, kind, instructions, version, body in (
        (
            "compose",
            FinalBriefContent,
            COMPOSE_INSTRUCTIONS,
            BRIEF_SCHEMA,
            {"approved_research": input.model_dump(mode="json")},
        ),
        (
            "fidelity",
            FidelityResponse,
            FIDELITY_INSTRUCTIONS,
            FIDELITY_VERSION,
            {
                "approved_research": input.model_dump(mode="json"),
                "brief": candidate.model_dump(mode="json"),
            },
        ),
    ):
        target = output / ("probe-" + role + ".json")
        if target.exists():
            continue
        response = await model.generate(
            ModelRequest(
                operation_ref=RUN + ":probe:" + role + ":0",
                instructions=instructions,
                input_json=json.dumps(body),
                prompt_version=COMPOSER_PROMPT if role == "compose" else version,
                output_schema_version=version,
                max_output_tokens=1000,
            ),
            kind,
        )
        write_once(
            target,
            {
                "exact_schema": kind.__name__,
                "response": response.model_dump(mode="json"),
                "semantic_acceptance": False,
            },
        )


async def dispatch(subject: str, output: Path, approval: str) -> None:
    if os.environ.get("AWS_PROFILE") != "pii-dev-workload" or not approval:
        raise EvaluationStop("Real DEV workload profile and explicit approval reference required")
    plan = json.loads((DEVELOPMENT / "plan-v0.3.json").read_text(encoding="utf-8"))
    if (
        plan["model"] != "gpt-6-sol"
        or plan["maximum_paid_calls"] != 38
        or plan["proposed_ceiling_usd_including_unresolved_exposure"] != 6
        or plan["active_fidelity_version"] != FIDELITY_VERSION
    ):
        raise EvaluationStop("Approved Development plan differs")
    for case in admitted_cases():
        input, _ = fixture_input(case)
        if contains_research_secret_or_payment_data(input.model_dump(mode="json")):
            raise EvaluationStop("Fixture privacy preflight rejected")
    root = (
        Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
        / "PIB/cluster1-evaluation"
    )
    ledger = BriefEvaluationLedger(root / "approved-20261014.sqlite3")
    output.mkdir(parents=True, exist_ok=True)
    async with authorized_evaluation_model(subject) as authorized:
        authority = {
            "approval_ref": approval,
            "owner_hash": authorized.owner_hash,
            "authority": "FRESH_SIGV4_DEV_OPERATOR",
            "plan_sha256": fingerprint(plan),
        }
        if (output / "authority.json").exists():
            if json.loads((output / "authority.json").read_text()) != authority:
                raise EvaluationStop("Recorded authority/plan differs; no replacement permitted")
        else:
            write_once(output / "authority.json", authority)
        model = AccountedBriefModel(
            authorized.model, ledger, output / "usage-events.jsonl", preflight=authorized.check
        )
        try:
            await probes(model, output)
            await evaluate(model, output, ledger)
        finally:
            print(json.dumps({"final_accounting": ledger.summary()}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument(
        "--subject-id", help="Actual configured DEV owner; never a synthetic identity"
    )
    parser.add_argument("--approval-ref")
    args = parser.parse_args()
    try:
        cases = admitted_cases()
        for case in cases:
            fixture_input(case)
        if not args.dispatch:
            print(
                json.dumps(
                    {
                        "partition": "DEVELOPMENT",
                        "cases": [c["id"] for c in cases],
                        "provider_calls": 0,
                        "hard_max_calls": 38,
                        "hard_max_usd": 6,
                    }
                )
            )
            return
        if not args.subject_id or not args.approval_ref:
            raise EvaluationStop("Real owner and approval required")
        output = ROOT / "local-dev-private/cluster1-semantic-evaluation-v0.3"
        asyncio.run(dispatch(args.subject_id, output, args.approval_ref))
    except (EvaluationStop, PortError, ValueError, OSError, KeyError):
        raise SystemExit(
            "Evaluation stopped; preserve private receipts and allowance. No blind retry."
        ) from None


if __name__ == "__main__":
    main()
