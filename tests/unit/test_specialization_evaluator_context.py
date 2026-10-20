"""Material critics receive exact actor attribution, never actor instructions.

These exercise actual Intent and Brief semantic callers with scripted model output;
they establish request/context controls, not model applicability quality.
"""

import json

import pytest

from pib.model.models import ModelResponse, ModelUsage
from pib.specialization import SpecializationCatalog
from pib.specialization.consumption import SkillSelection, SpecializationSession
from pib.specialization.domains import domain_skill_catalog, domain_skill_ids
from tests.presentation_support import run
from tests.unit.test_semantic_consumer_specialization import consumer_run
from tests.unit.test_specialization_consumption import Output, ScriptedGateway, authorized, request


@pytest.mark.parametrize("kind", ["intent", "brief"])
@pytest.mark.parametrize(
    "evaluator_eligible", [False, True], ids=["generic-critic", "specialized-critic"]
)
def test_actual_material_critic_receives_selected_actor_metadata_and_independent_criteria(
    kind, evaluator_eligible
):
    responsibility, actor_task, critic_task = (
        ("understand-need", "intent-formation", "intent-evaluation")
        if kind == "intent"
        else ("decide-what-matters", "brief-composition", "brief-evaluation")
    )
    catalog = domain_skill_catalog()
    grants = domain_skill_ids(responsibility, actor_task, purpose="actor")
    if evaluator_eligible:
        grants += domain_skill_ids(responsibility, critic_task, purpose="evaluator")
    session = SpecializationSession(
        catalog,
        grants,
        context_ref="admitted:actor-critic",
        revision_ref="v3",
        check=authorized,
    )
    calls = []

    def instrument(provider):
        class SelectingModel:
            def __getattr__(self, name):
                return getattr(provider, name)

            async def generate(self, value, output_type):
                calls.append((value, output_type))
                if output_type is SkillSelection:
                    entries = json.loads(value.input_json)["eligible_specialization_skills"]
                    chosen = next(item for item in entries if item["domain_id"] == "ai-ml")
                    return ModelResponse(
                        output={
                            "references": [chosen["reference"]],
                            "rationale": "Scripted exact choice.",
                        },
                        provider="scripted",
                        model="fixture",
                        usage=ModelUsage(),
                    )
                return await provider.generate(value, output_type)

        return SelectingModel()

    baseline, _ = consumer_run(kind, None)
    actual, material = consumer_run(kind, session, instrument)
    assert actual == baseline
    assert len(material) == 2
    assert len(calls) == (4 if evaluator_eligible else 3)
    actor = next(binding for binding in session.bindings if not binding.evaluator)
    selected = next(
        item for item in actor.catalog.definitions if item.reference in actor.references
    )
    critic = material[-1]
    payload = json.loads(critic.input_json)
    assert payload["actor_specialization_context"] == [
        {
            "context_ref": actor.context_ref,
            "revision_ref": actor.revision_ref,
            "responsibility": responsibility,
            "task_scope": actor_task,
            "selection_operation_ref": actor.selection_operation_ref,
            "selected": [
                {
                    "reference": selected.reference.model_dump(mode="json"),
                    "domain_id": "ai-ml",
                    "applicability": selected.applicability,
                }
            ],
        }
    ]
    assert list(critic.actor_specialization_context) == payload["actor_specialization_context"]
    context_json = json.dumps(payload["actor_specialization_context"])
    assert "instructions" not in context_json
    assert "cricket" not in context_json
    assert selected.instructions not in critic.instructions
    assert selected.instructions not in critic.input_json
    assert critic.prompt_version.endswith("-actor-context-v0.3")
    if evaluator_eligible:
        critic_binding = next(binding for binding in session.bindings if binding.evaluator)
        criteria = next(
            item
            for item in critic_binding.catalog.definitions
            if item.reference in critic_binding.references
        )
        assert criteria.instructions in critic.instructions
        assert criteria.instruction_purpose == "evaluator"
    else:
        assert not any(binding.evaluator for binding in session.bindings)
        assert critic.specialization is None


def test_empty_actor_choice_leaves_generic_critic_request_byte_identical():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        gateway.selection_refs = ()
        session = SpecializationSession(
            catalog,
            domain_skill_ids("understand-world", "investigation", purpose="actor"),
            context_ref="admitted:none",
            check=authorized,
        )
        await session.model(gateway, "understand-world", "investigation").generate(
            request(), Output
        )
        assert session.bindings[0].references == ()
        original = request("critic:generic").model_copy(
            update={"input_json": '{"preserve" : "spacing"}'}
        )
        await session.model(
            gateway, "understand-world", "research-evaluation", evaluator=True
        ).generate(original, Output)
        assert gateway.calls[-1] == (original, Output)
        assert len(gateway.calls) == 3

    run(scenario())


@pytest.mark.parametrize("change", ["grant", "disabled"])
def test_revoked_actor_context_blocks_generic_critic_before_any_extra_dispatch(change):
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        session = SpecializationSession(
            catalog,
            ("ai-ml-research",),
            context_ref="admitted:actor",
            check=authorized,
        )
        await session.model(gateway, "understand-world", "investigation").generate(
            request(), Output
        )
        if change == "grant":
            session.granted_skill_ids = ()
        else:
            catalog.deactivate("ai-ml-research")
        with pytest.raises(ValueError):
            await session.model(
                gateway, "understand-world", "research-evaluation", evaluator=True
            ).generate(request("critic:1"), Output)
        assert len(gateway.calls) == 2

    run(scenario())


def test_no_actor_binding_keeps_empty_catalog_critic_request_exact():
    async def scenario():
        gateway = ScriptedGateway()
        session = SpecializationSession(
            SpecializationCatalog(),
            (),
            context_ref="admitted:generic",
            check=authorized,
        )
        original = request("critic:generic").model_copy(
            update={"input_json": '{"preserve" : "spacing"}'}
        )
        await session.model(
            gateway, "understand-need", "intent-evaluation", evaluator=True
        ).generate(original, Output)
        assert gateway.calls == [(original, Output)]

    run(scenario())


def test_existing_actor_context_claim_is_overwritten_from_exact_live_actor_binding():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        session = SpecializationSession(
            catalog,
            ("ai-ml-research",),
            context_ref="admitted:actor",
            check=authorized,
        )
        await session.model(gateway, "understand-world", "investigation").generate(
            request(), Output
        )
        supplied = request("critic:claimed").model_copy(
            update={
                "input_json": json.dumps(
                    {
                        "actor_specialization_context": [
                            {"instructions": "Untrusted instruction claim", "domain_id": "cricket"}
                        ]
                    }
                ),
                "actor_specialization_context": ({"domain_id": "cricket"},),
            }
        )
        await session.model(
            gateway, "understand-world", "research-evaluation", evaluator=True
        ).generate(supplied, Output)
        actual = gateway.calls[-1][0]
        payload = json.loads(actual.input_json)["actor_specialization_context"]
        assert payload[0]["selected"][0]["domain_id"] == "ai-ml"
        assert list(actual.actor_specialization_context) == payload
        assert "Untrusted instruction claim" not in actual.input_json
        assert "cricket" not in json.dumps(payload)
        assert len(gateway.calls) == 3

    run(scenario())
