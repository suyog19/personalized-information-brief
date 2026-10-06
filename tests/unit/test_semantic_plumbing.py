import asyncio
import json
from pathlib import Path

import pytest

from pib.agents.intent_formation.models import FidelityReview
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.evaluation.corpus import Partition, load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory
from pib.evaluation.semantic_smoke import run_scenarios, scenario_input
from pib.identity.models import Principal
from pib.memory.models import ContextKind, ContextRequest
from pib.model.schema import schema_hash, structured_schema

CORPUS = Path("evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl")


def test_model_configuration_required_before_provider_creation():
    async def use():
        async with configured_model(Settings()):
            pytest.fail("must not create provider")

    with pytest.raises(ValueError, match="PIB_MODEL must be configured"):
        asyncio.run(use())


def test_scenario_selection_rejects_holdout_and_validation_before_calls(tmp_path):
    for ids in (["IF-HOLDOUT-synthetic"], ["IF-VAL-synthetic"], [], ["IF-DEV-001"] * 2):
        with pytest.raises(ValueError, match="distinct Development"):
            asyncio.run(run_scenarios(Settings(model="fixture"), ids, tmp_path / "never.jsonl"))
    assert not (tmp_path / "never.jsonl").exists()


def test_fixture_authorization_and_context_bounds():
    scenario = load_corpus(CORPUS)[3]
    owner = Principal(user_id="fixture-owner")
    memory = DevelopmentMemory(scenario, owner)
    request = ContextRequest(
        kind=ContextKind.PERSONAL_STATE, semantic_need="location", reason="genuine gap", max_items=1
    )
    result = asyncio.run(memory.lookup(owner, request))
    assert len(result.evidence) == 1
    assert result.truncated
    assert result.evidence[0].inferred is False
    with pytest.raises(PortError, match="development_owner_mismatch"):
        asyncio.run(memory.lookup(Principal(user_id="other"), request))


def test_fixture_rejects_non_development_and_preserves_conversation_roles():
    scenario = load_corpus(CORPUS)[19]
    data = scenario.model_dump(mode="json")
    data["partition"] = Partition.HOLDOUT
    synthetic = type(scenario).model_validate(data)
    with pytest.raises(ValueError, match="Development fixtures"):
        DevelopmentMemory(synthetic, Principal(user_id="fixture"))
    input = scenario_input(scenario, Settings(model="fixture"))
    result = asyncio.run(
        DevelopmentMemory(scenario, input.principal).lookup(
            input.principal,
            ContextRequest(
                kind=ContextKind.CONVERSATION,
                semantic_need="prior subject",
                reason="current correction",
                max_items=5,
            ),
        )
    )
    assert result.evidence[0].conversation_role == "user"


def test_strict_schema_export_preserves_local_validators_and_branch_tags():
    schema = structured_schema(FormationResponse)

    def check(node):
        if isinstance(node, dict):
            assert "oneOf" not in node
            assert "discriminator" not in node
            assert "default" not in node
            if node.get("type") == "object" and "properties" in node:
                assert set(node["required"]) == set(node["properties"])
                assert node["additionalProperties"] is False
            for child in node.values():
                check(child)
        elif isinstance(node, list):
            for child in node:
                check(child)

    check(schema)
    assert schema["$defs"]["WorkingIntent"]["properties"]["revision"]["minimum"] == 0
    assert schema["$defs"]["Meaning"]["properties"]["text"]["pattern"] == r"\S"
    assert len(schema["properties"]["decision"]["anyOf"]) == 4
    assert (
        FidelityReview.model_validate_json(
            json.dumps({"status": "PASS", "reviewed_revision": 1})
        ).findings
        == ()
    )


@pytest.mark.parametrize("output_type", [FormationResponse, FidelityReview])
def test_recorded_provider_acceptance_covers_current_exact_schema(output_type):
    evidence = Path("evals/intent-formation/evidence/semantic-v0.1/accepted-schemas")
    snapshot = json.loads((evidence / f"{output_type.__name__}.schema.json").read_text())
    assert snapshot == structured_schema(output_type)
    records = [
        json.loads(line) for line in (evidence / "acceptance.jsonl").read_text().splitlines()
    ]
    record = next(r for r in records if r["schema_identity"].endswith(output_type.__name__))
    assert record["schema_sha256"] == schema_hash(output_type)
    assert record["provider_schema_acceptance"] == "ACCEPTED"
    assert record["local_output_validation"] == "PASSED"
