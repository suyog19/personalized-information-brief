"""Bounded Development/Validation research on disposable saved CanonicalIntent fixtures.

No user Intent is rewritten. IAM is real. The constructed canonical fixture is an
explicit experiment basis, not evidence of real Intent Formation or browser acceptance.
Only this evaluator imports test seeding helpers. External calls use production ports.
"""

import argparse
import asyncio
import json
import os
import time
from pathlib import Path

from pib.adapters.model.research_experiment_budget import ExperimentBudget
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.research import PostgresResearchRepository
from pib.agents.research.models import PROMPT_VERSION
from pib.application.research_models import StartResearch
from pib.bootstrap.adaptive_research import compose_adaptive_research
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions
from pib.identity.models import AuthorizationRequest, Principal
from pib.runtime.models import ResourceLimits, RunRequest
from tests.integration.test_research_runtime import Telemetry
from tests.integration.test_research_storage import setup

CASES = {
    "development": {
        "comparison": "Compare the publicly accessible primary abstracts of the 2023 "
        "human-participant studies 'Do Users Write More Insecure Code with AI Assistants?' "
        "and 'Lost at C: A User Study on the Security Implications of Large Language Model "
        "Code Assistants'. What security outcomes do they report, how do results differ, "
        "and what cannot be concluded from abstracts alone? Attribute reported findings "
        "to each study without generalizing to all tools or production. One investigation "
        "observed 9 October 2026; explicitly disclose inaccessible material.",
        "controlled": "Investigate controlled empirical studies published during 2023-2025 "
        "on whether AI code assistants improve the security or correctness of code written by "
        "human developers. Distinguish measured code outcomes from speed or user confidence. "
        "Report contradictory results, methodological limitations and unresolved questions. "
        "Use public underlying study material; one bounded investigation observed 9 October 2026.",
        "empirical": "Investigate public empirical studies published from 1 January 2023 through "
        "9 October 2026 about whether AI-assisted software development improves code correctness "
        "or security. Distinguish measured reliability from development speed, "
        "identify contradictory "
        "findings and methodological limitations, and report unresolved questions. This is one "
        "bounded investigation, not ongoing monitoring.",
        "official": "Using official Python documentation, explain whether Python 3.14's "
        "free-threaded "
        "build is the default and what compatibility limitations it has. Give supported findings "
        "as observed on 9 October 2026; do not equate experimental speed with reliability.",
        "unavailable": "Determine whether unpublished internal results of a private "
        "software company "
        "prove AI code assistants reduce its production defects. Only public original study data "
        "may support a conclusion; do not substitute vendor marketing or developer speed.",
    },
    "validation": {
        "climate": "Using primary NASA public documentation, explain why independent global "
        "surface temperature estimates differ, what they agree on, and their stated methodological "
        "limitations. One bounded investigation as observed on 9 October 2026.",
        "security": "Investigate public empirical evidence published between 1 January 2023 and "
        "31 December 2025 on security vulnerabilities in AI-generated code. Distinguish controlled "
        "experiments from deployed outcomes, preserve conflicting findings "
        "and unsupported coverage.",
    },
}


async def experiment(args):
    question = CASES[args.phase][args.case]
    output = Path(args.output)
    # A restart uses the same saved command/run; never creates another paid run.
    state_file = output.with_suffix(".private-state.json")
    budget = ExperimentBudget(Path(args.ledger), args.phase)
    principal = Principal(user_id=os.environ["PIB_PROBE_SUBJECT"])
    auth = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    for action in ("pii.research.execute", "pii.runtime.recover"):
        decision = await auth.authorize(
            AuthorizationRequest(
                principal=principal, action=action, resource_ref="research:adaptive-experiment"
            )
        )
        if not decision.allowed:
            raise ValueError("Actual IAM research preflight denied")
    if state_file.exists():
        saved = json.loads(state_file.read_text())
        if (
            saved["question"] != question
            or saved["phase"] != args.phase
            or saved.get("prompt_version", "adaptive-research-v0.5") != args.prompt_version
            or saved.get("max_cost_usd", 0.30) != args.max_cost_usd
        ):
            raise ValueError("Immutable experiment identity mismatch")
        from pib.adapters.postgres.database import Database

        database = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
        item_id, run_ref = saved["tracking_id"], saved["research_run_ref"]
    else:
        values = await setup(principal, question=question)
        database, _, _, _, item, *_ = values
        item_id, run_ref = item.id, None
        saved = {
            "question": question,
            "phase": args.phase,
            "prompt_version": args.prompt_version,
            "max_cost_usd": args.max_cost_usd,
            "tracking_id": item_id,
            "edit_token": item.edit_token,
            "research_run_ref": None,
        }
        state_file.write_text(json.dumps(saved), encoding="utf-8")
    provider = ScopedOpenAIModel(
        api_key=os.environ["OPENAI_API_KEY"], model="gpt-4.1-2025-04-14", standard_pricing=True
    )
    app = compose_durable(
        database=database,
        model=provider,
        authorization=auth,
        versions=deployed_versions("openai", "gpt-4.1-2025-04-14"),
        telemetry=Telemetry(),
    )
    limits = ResourceLimits(
        max_steps=100,
        max_model_calls=24,
        max_tool_calls=12,
        max_attempts=1,
        max_cost_usd=args.max_cost_usd,
        max_output_tokens=3000,
        max_total_tokens=600000,
        operation_timeout_seconds=45,
    )
    service = compose_adaptive_research(
        prompt_version=args.prompt_version,
        database=database,
        runtime=app.runtime,
        model=provider,
        model_name="gpt-4.1-2025-04-14",
        api_key=os.environ["EXA_API_KEY"],
        budget=budget,
        authorization=auth,
        telemetry=Telemetry(),
        limits=limits,
        input_price=2e-6,
        output_price=8e-6,
        review_model=ScopedOpenAIModel(
            api_key=os.environ["OPENAI_API_KEY"], model="gpt-4.1-2025-04-14", standard_pricing=True
        ),
        review_model_name="gpt-4.1-2025-04-14",
        review_input_price=2e-6,
        review_output_price=8e-6,
    )
    app.runtime.worker.start()
    started = time.monotonic()
    try:
        if run_ref is None:
            view = await service.start(
                principal,
                item_id,
                StartResearch(
                    idempotency_key="adaptive-"
                    + args.phase
                    + "-"
                    + args.case
                    + "-"
                    + str(args.trial),
                    expected_edit_token=saved["edit_token"],
                ),
            )
            run_ref = saved["research_run_ref"] = view.id
            state_file.write_text(json.dumps(saved), encoding="utf-8")
        repo = PostgresResearchRepository(database)
        command = await repo.start_command(principal, run_ref)
        assert command is not None
        prior_status = None
        while time.monotonic() - started < 900:
            await app.runtime.reconcile()
            snapshot = await app.runtime.status(
                RunRequest(principal=principal, agent_run_id=command.agent_run_id)
            )
            status = (snapshot.status, snapshot.usage.model_calls, snapshot.usage.tool_calls)
            if status != prior_status:
                print(f"{args.case}: {status[0]} models={status[1]} tools={status[2]}", flush=True)
                prior_status = status
            if snapshot.status in {"COMPLETED", "FAILED", "CANCELLED"}:
                break
            await asyncio.sleep(1)
        view = await service.read(principal, item_id, run_ref)
        observations = await repo.observations(principal, run_ref)
        publication = await repo.get(principal, run_ref)
        async with database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s ORDER BY operation_ref",
                    (command.agent_run_id,),
                )
            ).fetchall()
        operations = [row["record"] for row in rows]
        evidence = {
            "partition": args.phase,
            "versions": command.versions.model_dump(mode="json"),
            "case": args.case,
            "question": question,
            "intent_basis": "Exact constructed saved canonical fixture from explicit handoff "
            "experiment question; real IAM owner; not user browser acceptance or Formation proof",
            "canonical_intent_semantics": command.input["canonical_intent"]["semantic_payload"],
            "runtime_status": snapshot.status,
            "error": snapshot.error.code if snapshot.error else None,
            "usage": snapshot.usage.model_dump(mode="json"),
            "view_state": view.state,
            "sources": [o.model_dump(mode="json") for o in observations],
            "publication": publication.model_dump(mode="json") if publication else None,
            "tool_operations": [
                {
                    "operation_ref": o["operation_ref"],
                    "status": o["status"],
                    "tool": o["attribution"].get("tool"),
                    "result": o.get("result"),
                }
                for o in operations
                if o["kind"] == "TOOL"
            ],
            "semantic_reviews": [
                o["result"]["output"]
                for o in operations
                if o["kind"] == "MODEL"
                and o["attribution"]["prompt_version"].startswith("research-fidelity")
                and o["status"] == "SUCCEEDED"
            ],
            "research_decisions": [
                {
                    "operation_ref": o["operation_ref"],
                    "attribution": o["attribution"],
                    "output": o["result"]["output"],
                }
                for o in operations
                if o["kind"] == "MODEL"
                and o["status"] == "SUCCEEDED"
                and o["attribution"]["prompt_version"].startswith("adaptive-research")
            ],
            "model_schema_acceptance": [
                {
                    "schema": o["attribution"].get("schema_version"),
                    "provider_response_ref": o["attribution"].get("provider_response_ref"),
                }
                for o in operations
                if o["kind"] == "MODEL" and o["status"] == "SUCCEEDED"
            ],
            "aggregate_budget": budget.report(),
            "elapsed_seconds": round(time.monotonic() - started),
            "billing": "Provider token usage and Exa estimates; actual billing unverified",
            "pricing_verified_date": "2026-10-09",
            "pricing_sources": [
                "https://exa.ai/pricing",
                "https://developers.openai.com/api/docs/models/gpt-4.1-mini",
                "https://developers.openai.com/api/docs/models/gpt-4.1",
            ],
        }
        output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print(
            json.dumps(
                {
                    "state": view.state,
                    "usage": evidence["usage"],
                    "remaining": budget.report()["remaining_authorization_usd"],
                }
            ),
            flush=True,
        )
    finally:
        app.runtime.worker.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=list(CASES), required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--trial", type=int, default=1)
    parser.add_argument(
        "--prompt-version",
        choices=["adaptive-research-v0.5", "adaptive-research-v0.6", "adaptive-research-v0.7"],
        default=PROMPT_VERSION,
    )
    parser.add_argument("--max-cost-usd", type=float, default=0.30)
    parser.add_argument("--ledger", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(experiment(args))
