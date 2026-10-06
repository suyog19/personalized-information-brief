"""Real Development observations and schema acceptance; no grading or quality scores."""

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import (
    FidelityReview,
    FormationPolicy,
    IntentFormationInput,
    UserInput,
)
from pib.agents.intent_formation.prompt_assets import (
    AGENT_VERSION,
    PROMPT_VERSION,
    SCHEMA_VERSION,
    load_prompt,
)
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.core.types import VersionEnvelope
from pib.evaluation.corpus import Partition, Scenario, load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry, ObservedModel
from pib.identity.models import Principal
from pib.model.models import ModelRequest
from pib.model.ports import ModelPort
from pib.model.schema import schema_hash, structured_schema


def metadata(settings: Settings) -> dict[str, Any]:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    return {
        "recorded_at": datetime.now(UTC).isoformat(),
        "git_commit": commit.stdout.strip(),
        "worktree_dirty": bool(status.stdout.strip()),
        "provider": settings.model_provider,
        "configured_model": settings.model,
        "agent_version": AGENT_VERSION,
        "prompt_version": PROMPT_VERSION,
        "schema_version": SCHEMA_VERSION,
        "schema_hashes": {t.__name__: schema_hash(t) for t in (FormationResponse, FidelityReview)},
        "limits": settings.limits.model_dump(mode="json"),
        "evidence_kind": "UNSCORED_REAL_MODEL_OBSERVATION",
    }


def scenario_input(scenario: Scenario, settings: Settings) -> IntentFormationInput:
    if scenario.partition not in (Partition.DEVELOPMENT, Partition.VALIDATION):
        raise ValueError("Development/Validation scenarios only; no HOLDOUT execution")
    if settings.model is None:
        raise ValueError("PIB_MODEL must be configured")
    return IntentFormationInput(
        agent_run_id=str(uuid4()),
        conversation_id=str(uuid4()),
        principal=Principal(user_id="development-fixture"),
        latest_user_input=UserInput(
            kind="NATURAL_LANGUAGE", evidence_ref="turn:current", original_expression=scenario.input
        ),
        conversation_evidence_refs=tuple(
            f"conversation:{i}" for i in range(1, len(scenario.prior_conversation) + 1)
        ),
        authorized_context_refs=tuple(
            f"context:{i}" for i in range(1, len(scenario.authorized_context) + 1)
        ),
        policy=FormationPolicy(
            consequence_confirmation_rules=scenario.policy.consequence_confirmation_rules
        ),
        versions=VersionEnvelope(
            agent_definition=AGENT_VERSION,
            agent_contract="v0.1",
            prompt=PROMPT_VERSION,
            schema_version=SCHEMA_VERSION,
            semantic_policy="v0.1",
            model_provider="openai",
            model=settings.model,
            runtime="development-nondurable",
            runtime_configuration="no-retries-no-canonical-commit",
            capability_versions={"memory": "development-fixture-v0.1"},
        ),
    )


async def observe_scenario(
    scenario: Scenario, settings: Settings, model: ModelPort
) -> dict[str, Any]:
    input = scenario_input(scenario, settings)
    observed = ObservedModel(model, settings.limits.max_model_calls)
    telemetry = DevelopmentTelemetry()
    agent = IntentFormationAgent(
        model=observed,
        memory=DevelopmentMemory(scenario, input.principal),
        telemetry=telemetry,
        max_cycles=min(4, settings.limits.max_steps),
        max_output_tokens=settings.limits.max_output_tokens,
    )
    record: dict[str, Any] = {
        **metadata(settings),
        "scenario_id": scenario.scenario_id,
        "partition": scenario.partition.value,
        "agent_run_id": input.agent_run_id,
    }
    try:
        record["agent_step"] = (await agent.step(input)).model_dump(mode="json")
    except PortError as error:
        record["error"] = error.error.model_dump(mode="json")
    record["model_calls"] = observed.calls
    record["semantic_events"] = [event.model_dump(mode="json") for event in telemetry.events]
    return record


async def run_scenarios(settings: Settings, ids: list[str], output: Path) -> None:
    selected = {s.scenario_id: s for s in load_corpus(settings.corpus_path)}
    if not ids or len(ids) > 10 or len(set(ids)) != len(ids) or any(i not in selected for i in ids):
        raise ValueError("select 1–10 distinct Development scenario IDs")
    # Validate selection and configuration before creating an output or making calls.
    async with configured_model(settings) as model:
        output.parent.mkdir(parents=True, exist_ok=True)
        failed = False
        with output.open("x", encoding="utf-8") as target:
            for scenario_id in ids:
                record = await observe_scenario(selected[scenario_id], settings, model)
                failed = failed or "error" in record
                target.write(json.dumps(record, ensure_ascii=False) + "\n")
                target.flush()
                step = record.get("agent_step", {})
                print(
                    json.dumps(
                        {
                            "scenario_id": scenario_id,
                            "action": step.get("decision", {}).get("action"),
                            "model_calls": len(record["model_calls"]),
                            "error": record.get("error"),
                            "output": str(output),
                        }
                    )
                )
        if failed:
            raise ValueError(f"Agent execution errors preserved in {output}")


async def check_schemas(settings: Settings, output: Path) -> None:
    """Generic non-corpus fixture, exact same adapter/schema path as semantic use."""
    async with configured_model(settings) as model:
        output.mkdir(parents=True, exist_ok=True)
        failed = False
        with (output / "acceptance.jsonl").open("x", encoding="utf-8") as target:
            for operation, output_type in (
                ("formation", FormationResponse),
                ("fidelity", FidelityReview),
            ):
                observed = ObservedModel(model, 1)
                request = ModelRequest(
                    operation_ref=f"schema-check:{uuid4()}",
                    instructions=load_prompt(
                        "formation" if operation == "formation" else "fidelity"
                    ),
                    input_json=json.dumps(
                        {
                            "latest_user_input": {
                                "kind": "NATURAL_LANGUAGE",
                                "evidence_ref": "turn:current",
                                "original_expression": "Explain how rainbows form once.",
                            },
                            "working_intent": {"revision": 0},
                            "next_revision": 1,
                            "evidence": [],
                            "available_context_refs": [],
                            "remaining_clarifications": 3,
                        }
                    ),
                    prompt_version=f"{operation}-{PROMPT_VERSION}",
                    output_schema_version=SCHEMA_VERSION,
                    max_output_tokens=settings.limits.max_output_tokens,
                )
                record = metadata(settings)
                record["schema_identity"] = f"{output_type.__module__}.{output_type.__name__}"
                record["schema_sha256"] = schema_hash(output_type)
                schema_path = output / f"{output_type.__name__}.schema.json"
                schema_path.write_text(
                    json.dumps(structured_schema(output_type), indent=2) + "\n", encoding="utf-8"
                )
                try:
                    await observed.generate(request, output_type)
                    record["provider_schema_acceptance"] = "ACCEPTED"
                    record["local_output_validation"] = "PASSED"
                except PortError as error:
                    failed = True
                    record["provider_schema_acceptance"] = (
                        "REJECTED" if error.error.code == "provider_schema_rejected" else "UNPROVEN"
                    )
                    record["error"] = error.error.model_dump(mode="json")
                record["model_calls"] = observed.calls
                target.write(json.dumps(record, ensure_ascii=False) + "\n")
                target.flush()
                print(
                    json.dumps(
                        {
                            "schema": output_type.__name__,
                            "acceptance": record["provider_schema_acceptance"],
                        }
                    )
                )
        if failed:
            raise ValueError(f"Schema rejection or unproven acceptance preserved in {output}")
