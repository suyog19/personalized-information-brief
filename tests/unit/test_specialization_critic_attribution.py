"""Actual durable model attribution/replay controls; no paid or external calls."""

import copy
import json

import pytest

from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import PortError
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.model import DurableModelGateway
from pib.specialization.consumption import SkillSelection, SpecializationSession
from pib.specialization.domains import domain_skill_catalog
from tests.presentation_support import OWNER, run
from tests.unit.test_discovery_reuse import Ledger
from tests.unit.test_specialization_consumption import Output, authorized, request


def test_generic_critic_durably_attributes_actor_context_without_applied_actor_instructions():
    async def exercise():
        calls = []

        class Provider:
            async def generate(self, value, output_type):
                calls.append((value, output_type))
                if output_type is SkillSelection:
                    entry = json.loads(value.input_json)["eligible_specialization_skills"][0]
                    output = {"references": [entry["reference"]], "rationale": "Scripted choice."}
                else:
                    output = {"value": "reviewed"}
                return ModelResponse(
                    output=output, provider="scripted", model="fixture", usage=ModelUsage()
                )

        class Telemetry:
            def emit(self, event):
                pass

        ledger = Ledger()
        gateway = DurableModelGateway(
            provider=Provider(),
            repository=ledger,
            principal=OWNER,
            agent_run_id="runtime:critic-attribution",
            conversation_id="conversation:critic-attribution",
            versions=deployed_versions("scripted", "fixture"),
            telemetry=Telemetry(),
        )
        session = SpecializationSession(
            domain_skill_catalog(),
            ("ai-ml-research",),
            context_ref="admitted:critic-attribution",
            check=authorized,
        )
        await session.model(gateway, "understand-world", "investigation").generate(
            request("actor:1"), Output
        )
        critic = session.model(gateway, "understand-world", "research-evaluation", evaluator=True)
        await critic.generate(request("critic:1"), Output)
        assert len(calls) == 3  # One actor selection, actor work, and generic critic work.
        material = calls[-1][0]
        context = list(session.actor_context())
        saved = ledger.operations["critic:1"]
        retained = saved.model_dump(mode="json")
        assert material.specialization is None
        assert saved.attribution["actor_specialization_context"] == context
        assert "specialization" not in saved.attribution
        assert json.loads(material.input_json)["actor_specialization_context"] == context
        assert "instructions" not in json.dumps(context)
        assert material.prompt_version.endswith("-actor-context-v0.3")
        await critic.generate(request("critic:1"), Output)
        assert len(calls) == 3
        assert ledger.operations["critic:1"].model_dump(mode="json") == retained

        changed = copy.deepcopy(context)
        changed[0]["revision_ref"] = "different-admitted-revision"
        changed_request = material.model_copy(
            update={
                "actor_specialization_context": tuple(changed),
                "input_json": json.dumps(
                    {**json.loads(material.input_json), "actor_specialization_context": changed}
                ),
            }
        )
        with pytest.raises(PortError, match="OPERATION_CONFLICT"):
            await gateway.generate(changed_request, Output)
        assert len(calls) == 3
        assert ledger.operations["critic:1"].model_dump(mode="json") == retained

    run(exercise())


def test_absent_actor_context_retains_original_request_serialization():
    value = request("critic:generic")
    assert value.actor_specialization_context is None
    assert "actor_specialization_context" not in value.model_dump(mode="json")
