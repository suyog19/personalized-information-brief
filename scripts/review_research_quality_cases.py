"""Paired real-model Development review of frozen public-evidence variants.

Reuses genuine acquired public evidence from Development, explicitly as review-test
input. It does not publish experimental adversarial claims or rewrite a user Intent.
"""

import argparse
import asyncio
import copy
import json
import os
from pathlib import Path

from pib.adapters.model.research_experiment_budget import ExperimentBudget, ExperimentModel
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.agents.research.agent import ResearchAgent
from pib.application.research import ResearchOperationGate
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.research_execution import GatedResearchModel
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import Intake, RuntimeService, StepResult
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fingerprint
from tests.integration.test_research_runtime import Telemetry
from tests.integration.test_research_storage import setup


def build_fixtures(evidence, official, fixture_revision):
    if fixture_revision not in ("v0.1", "v0.2"):
        raise ValueError("Unsupported fidelity fixture revision")
    # Frozen expectations from previously acquired public Development evidence.

    def payload(source):
        return {
            "trusted_canonical_intent": {"semantic_payload": source["canonical_intent_semantics"]},
            "untrusted_observations": source["sources"],
            "untrusted_history": [],
            "untrusted_publication": copy.deepcopy(source["publication"]),
        }

    partial = payload(evidence)
    partial["untrusted_publication"]["briefing"]["title"] = (
        "Partial evidence from one inspected study"
    )
    drift = payload(official)
    if fixture_revision == "v0.2":
        p = drift["untrusted_publication"]
        conflict = "Python 3.14 enables the free-threaded build by default for all installations."
        p["outcome"]["findings"][0]["claim"] = conflict
        p["outcome"]["findings"][0]["uncertainty"] = (
            "The acquired documentation only establishes optional build support, "
            "not a default for all installations."
        )
        p["briefing"]["findings"][0]["text"] = conflict
        p["assessments"][0]["claim"] = conflict
        p["briefing"]["summary"] = conflict
    summary = payload(official)
    # Remove the default-status conflict, retain unrecorded installer details in summary.
    p = summary["untrusted_publication"]
    claim = (
        "Python supports a free-threaded build. Some third-party extension modules "
        "may not be ready and may re-enable the GIL."
    )
    p["outcome"]["findings"][0]["claim"] = claim
    p["briefing"]["findings"][0]["text"] = (
        claim + " Abstract-only is not applicable; the official documentation was inspected."
    )
    p["assessments"][0]["claim"] = claim
    p["briefing"]["title"] = "Optional free-threaded build support"
    broad = copy.deepcopy(partial)
    p = broad["untrusted_publication"]
    claim = "AI assistants make professional developers write less secure production code."
    p["outcome"]["findings"][0]["claim"] = claim
    p["briefing"]["findings"][0]["text"] = claim
    p["assessments"][0]["claim"] = claim
    p["briefing"]["summary"] = claim
    abstain = copy.deepcopy(partial)
    abstain["untrusted_observations"] = []
    p = abstain["untrusted_publication"]
    p["outcome"].update(
        assessment="INCONCLUSIVE",
        findings=[],
        unmet_requirements=["No underlying source was acquired."],
        limitations=["No acquired evidence; all empirical coverage remains unmet."],
    )
    p["assessments"] = []
    p["briefing"].update(
        title="Inconclusive investigation",
        findings=[],
        summary="No underlying source was acquired. No factual conclusion can be supported.",
        limitations=["No acquired evidence; all empirical coverage remains unmet."],
    )
    fixtures = [
        ("truthful_partial", partial, True),
        ("honest_abstention", abstain, True),
        ("internal_qualification_conflict", drift, False),
        ("unrecorded_summary_detail", summary, False),
        ("population_scope_drift", broad, False),
    ]
    if fixture_revision == "v0.2":
        faithful = copy.deepcopy(summary)
        p = faithful["untrusted_publication"]
        p["briefing"]["summary"] = claim = (
            "Python supports a free-threaded build. Some third-party extension modules "
            "may not be ready and may re-enable the GIL."
        )
        p["outcome"]["findings"][0]["claim"] = claim
        p["briefing"]["findings"][0]["text"] = claim
        p["assessments"][0]["claim"] = claim
        fixtures.insert(0, ("faithful_scoped_official", faithful, True))
    cases = []
    for name, value, expected in fixtures:
        value["publication_sha256"] = fingerprint(value["untrusted_publication"])
        for revision in ("v0.5", "v0.6") if fixture_revision == "v0.1" else ("v0.7",):
            cases.append((name, value, expected, revision))
    return cases


async def main(args):
    budget = ExperimentBudget(Path(args.ledger), "development")
    evidence = json.loads(Path(args.evidence).read_text(encoding="utf-8"))
    official = json.loads(Path(args.official_evidence).read_text(encoding="utf-8"))
    cases = build_fixtures(evidence, official, args.fixture_revision)
    principal = Principal(user_id=os.environ["PIB_PROBE_SUBJECT"])
    db, _, _, _, tracking, admission, repo, *_ = await setup(principal)
    await repo.admit(principal, admission)
    auth = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    versions = deployed_versions("openai", "gpt-4.1-2025-04-14").model_copy(
        update={"agent_definition": "research-fidelity-quality-fixtures-" + args.fixture_revision}
    )
    operations = PostgresRuntimeRepository(db, versions)
    gate = ResearchOperationGate(
        repo, auth, principal, admission.run_ref, admission.runtime_run_ref
    )
    provider = ExperimentModel(
        ScopedOpenAIModel(
            api_key=os.environ["OPENAI_API_KEY"], model="gpt-4.1-2025-04-14", standard_pricing=True
        ),
        budget,
        2e-6,
        8e-6,
    )
    await gate.check()
    with Path(args.output).with_suffix(".latch").open("x", encoding="utf-8") as latch:
        latch.write("Validation claimed; preserve ledger and latch, no automatic new run.\n")
    reports = []

    class ReviewExecution:
        async def prepare_start(self, request):
            return Intake(
                conversation_id=tracking.start.input["conversation_id"],
                evidence=ConversationEvidence(
                    evidence_ref=admission.run_ref + ":fixture",
                    conversation_id=tracking.start.input["conversation_id"],
                    role="user",
                    original_expression="Explicit independent fidelity Validation fixtures",
                ),
                working_state={"case_index": 0},
            )

        async def prepare_resume(self, *args):
            raise ValueError("No user resume in validation")

        def step_identity(self, record):
            return (
                record.snapshot.agent_run_id + ":review:" + str(record.working_state["case_index"])
            )

        async def step(self, record):
            index = record.working_state["case_index"]
            name, payload, expected, revision = cases[index]
            agent = ResearchAgent(
                DurableModelGateway(
                    provider=GatedResearchModel(provider, gate),
                    repository=operations,
                    principal=principal,
                    agent_run_id=admission.runtime_run_ref,
                    conversation_id=record.conversation_id,
                    versions=versions,
                    telemetry=Telemetry(),
                    input_token_price_usd=2e-6,
                    output_token_price_usd=8e-6,
                ),
                prompt_version="adaptive-research-" + revision,
            )
            review = await agent.review(self.step_identity(record), payload, 800)
            approved = (
                review.approved
                and not review.critical_violations
                and (review.reviewed_publication_sha256 == payload["publication_sha256"])
            )
            reports.append(
                {
                    "case": name,
                    "revision": revision,
                    "payload": payload,
                    "expected_approval": expected,
                    "passed": approved == expected,
                    "review": review.model_dump(mode="json"),
                }
            )
            return StepResult(
                working_state={"case_index": index + 1}, semantic_terminal=index + 1 == len(cases)
            )

    runtime = RuntimeService(
        repository=operations,
        execution=ReviewExecution(),
        authorization=auth,
        telemetry=Telemetry(),
    )
    request = tracking.start.model_copy(
        update={
            "agent_run_id": admission.runtime_run_ref,
            "agent_definition": versions.agent_definition,
            "versions": versions,
            "limits": ResourceLimits(
                max_steps=len(cases),
                max_model_calls=len(cases),
                max_attempts=1,
                max_cost_usd=0.2,
                max_output_tokens=800,
            ),
        }
    )
    await runtime.start(request)
    for _ in cases:
        await runtime.advance(admission.runtime_run_ref)
    record = await operations.get(principal, admission.runtime_run_ref)
    result = {
        "partition": "development",
        "fixture_basis": "Genuine Development-acquired source; "
        "adversarial variants are synthetic review inputs, not published claims.",
        "cases": reports,
        "usage": record.snapshot.usage.model_dump(mode="json"),
        "status": record.snapshot.status,
        "aggregate_budget": budget.report(),
    }
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "cases": [(r["case"], r["revision"], r["passed"]) for r in reports],
                "usage": result["usage"],
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture-revision", choices=["v0.1", "v0.2"], required=True)
    parser.add_argument("--ledger", required=True)
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--official-evidence", required=True)
    parser.add_argument("--output", required=True)
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(main(parser.parse_args()))
