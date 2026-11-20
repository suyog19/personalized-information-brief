"""Reader-context authority, fingerprints and vetoes; no semantic-quality claim."""

import asyncio
import json
from dataclasses import replace

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.application.personalization import presentation_context
from pib.core.errors import ErrorCategory, PortError
from pib.core.final_brief import QualifiedBriefContent, validate_composition
from pib.identity.models import Principal
from pib.memory.personalization import AdvisoryContext
from pib.memory.user_knowledge import KnowledgeDenied, Narrative
from pib.model.guarded import RevalidatingModel
from pib.runtime.policy import fail
from tests.unit.test_brief_rendering import ACCEPT
from tests.unit.test_final_brief import ScriptedModel, fixture
from tests.unit.test_personalization import semantic_input, setup


def guidance():
    return AdvisoryContext(
        "task",
        "presentation",
        "AVAILABLE",
        (Narrative("reader:1", 1, "Experienced in the subject; prefers concise plain language."),),
        2,
        "snapshot:1",
    )


@pytest.mark.parametrize("personalized", [False, True])
def test_same_guidance_in_both_existing_calls_and_bound_reviews(personalized):
    input, content = fixture()
    model = ScriptedModel(
        [
            QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
                mode="json"
            ),
            ACCEPT,
        ]
    )
    result = asyncio.run(
        BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
        ).compose(
            input,
            operation_ref="reader",
            now=lambda: input.outcome.evaluated_at,
            presentation_guidance=guidance() if personalized else None,
        )
    )
    assert len(model.requests) == 2
    assert result.prompt_version == "brief-composition-v0.13"
    assert result.fidelity_version == "brief-fidelity-v0.15"
    assert validate_composition(input, result) == content
    assert (result.presentation_binding_fingerprint is not None) == personalized
    for request in model.requests:
        payload = json.loads(request.input_json)
        assert ("presentation_guidance" in payload) == personalized
        assert "expertise does not imply" in request.instructions
        assert "current accepted requirements" in request.instructions
        if personalized:
            assert payload["presentation_guidance"] == json.loads(
                json.dumps(guidance().model_payload())
            )
            assert "task_ref" not in payload["presentation_guidance"]
    assert "Experienced" not in result.model_dump_json()
    if personalized:
        changed = result.model_copy(update={"presentation_binding_fingerprint": "f" * 64})
        with pytest.raises(ValueError, match="stale"):
            validate_composition(input, changed)
        assert "do not quote private memory" in model.requests[1].instructions


@pytest.mark.parametrize("category", ["INVENTION", "CERTAINTY", "QUALIFICATION", "OMISSION"])
def test_material_fidelity_veto_survives_reader_wording(category):
    input, content = fixture()
    rejection = {
        "verdict": "ACCEPT",
        "summary": "Material defect despite label",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": category,
                "message": "Unsupported explanation or lost scope",
                "context_refs": [input.outcome.findings[0].finding_ref],
            }
        ],
    }
    model = ScriptedModel(
        [
            QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
                mode="json"
            ),
            rejection,
        ]
    )
    result = asyncio.run(
        BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
            max_attempts=1,
        ).compose(
            input,
            operation_ref="reader",
            now=lambda: input.outcome.evaluated_at,
            presentation_guidance=guidance(),
        )
    )
    assert result.disposition == "WITHHELD"
    with pytest.raises(ValueError, match="withheld"):
        validate_composition(input, result)


@pytest.mark.parametrize(
    "change", ["consent", "delete", "owner", "task", "snapshot", "restore", "source"]
)
def test_presentation_reuses_authority_and_exact_snapshot(change):
    class Fence:
        allowed = True

        async def verify(self):
            return self.allowed

    async def exercise():
        fence = Fence()
        repo, port, _ = await setup(fence=fence)
        principal = semantic_input().principal
        original = await port.retrieve(principal, "task", "research")
        assert (await presentation_context(port, principal, original)).purpose == "presentation"
        if change == "consent":
            await repo.set_controls(principal, learning=True, personalization=False)
        elif change == "delete":
            await repo.clear_all(principal)
        elif change == "owner":
            principal = Principal(user_id="foreign")
        elif change == "task":
            original = replace(original, task_ref="foreign-task")
        elif change == "snapshot":
            original = replace(original, snapshot_ref="foreign-snapshot")
        elif change == "source":

            class ExpiredSource:
                async def revalidate_narratives(self, principal, narratives):
                    raise KnowledgeDenied("Source expired")

            port.knowledge.source_access = ExpiredSource()
        else:
            fence.allowed = False
        with pytest.raises(PortError):
            await presentation_context(port, principal, original)

    asyncio.run(exercise())


def test_different_payload_cannot_hide_behind_same_generation():
    async def exercise():
        _, port, _ = await setup()
        principal = semantic_input().principal
        original = await port.retrieve(principal, "task", "research")

        class ChangedPort:
            async def retrieve(self, principal, task, purpose):
                return replace(original, purpose=purpose, max_chars=100)

            async def revalidate(self, principal, context):
                return True

        with pytest.raises(PortError):
            await presentation_context(ChangedPort(), principal, original)

    asyncio.run(exercise())


def test_successful_replay_is_fenced_without_new_provider_operation():
    async def exercise():
        checks = []

        async def check():
            checks.append(1)
            if len(checks) > 1:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "revoked_after_replay")

        input, content = fixture()
        replay = ScriptedModel(
            [
                QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
                    mode="json"
                )
            ]
        )
        model = RevalidatingModel(replay, check)
        with pytest.raises(PortError, match="revoked_after_replay"):
            await BriefComposer(
                model, qualification_rendering=True, reader_composition=True
            ).compose(
                input,
                operation_ref="same-operation",
                now=lambda: input.outcome.evaluated_at,
            )
        assert len(replay.requests) == 1  # No Fidelity/replacement dispatch after invalidation.
        assert replay.requests[0].operation_ref == "same-operation:compose:0"

    asyncio.run(exercise())


def test_reader_pin_is_optional_strict_and_uses_composer_availability():
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )
    from tests.unit.test_research_product_service import service_fixture

    _, launch, *_ = service_fixture()
    snapshot = research_capability_snapshot(reader_composition_version="v0.1")
    start = launch.start.model_copy(
        update={
            "input": {
                **launch.start.input,
                "admin_capabilities": {"enable_brief_composition": True},
                "research_capabilities": snapshot,
            }
        }
    )
    assert component_versions(start)["brief-reader-composition"] == "v0.1"
    assert "brief-reader-composition" not in component_versions(
        start.model_copy(
            update={
                "input": {
                    **start.input,
                    "admin_capabilities": {"enable_brief_composition": False},
                }
            }
        )
    )
    assert "brief-reader-composition" not in component_versions(
        start.model_copy(
            update={
                "input": {
                    **start.input,
                    "research_capabilities": research_capability_snapshot(reader_composition=False),
                }
            }
        )
    )
    snapshot["versions"]["brief-reader-composition"] = "unknown"
    with pytest.raises(PortError):
        component_versions(start)


@pytest.mark.parametrize("text", ["api_key=private", "x" * 193000], ids=["secret", "overbound"])
def test_unsafe_or_overbound_guidance_never_reaches_a_model(text):
    input, _ = fixture()
    model = ScriptedModel([])
    context = replace(guidance(), narratives=(Narrative("reader:1", 1, text),))
    with pytest.raises(ValueError, match="privacy|bound"):
        asyncio.run(
            BriefComposer(
                model,
                qualification_rendering=True,
                reader_composition=True,
            ).compose(
                input,
                operation_ref="reader",
                now=lambda: input.outcome.evaluated_at,
                presentation_guidance=context,
            )
        )
    assert not model.requests


def test_reader_paraphrase_uses_original_catalog_and_cannot_drop_a_distinct_caveat():
    from tests.unit.test_qualification_rendering import case

    input, _, rendered, _ = case()
    model = ScriptedModel([rendered.model_dump(mode="json"), ACCEPT])
    result = asyncio.run(
        BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
        ).compose(input, operation_ref="qualified-reader", now=lambda: input.outcome.evaluated_at)
    )
    assert validate_composition(input, result) == rendered.content
    broken = rendered.model_copy(
        update={
            "content": rendered.content.model_copy(update={"limitations": ()}),
        }
    )
    model = ScriptedModel([broken.model_dump(mode="json")])
    result = asyncio.run(
        BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
            max_attempts=1,
        ).compose(input, operation_ref="qualified-reader", now=lambda: input.outcome.evaluated_at)
    )
    assert result.disposition == "WITHHELD"
    assert len(model.requests) == 1  # Structural omission does not acquire a review acceptance.


def test_outer_guard_fences_actual_durable_success_replay_without_recharging():
    from tests.unit.test_guarded_model_accounting import Answer, build

    async def exercise():
        gateway, request, provider, operations, sessions = build()
        await gateway.generate(request, Answer)
        receipt = operations.record.model_dump_json()
        settlements = dict(sessions.settlements)
        allowed = True

        async def check():
            if not allowed:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "RESEARCH_PERSONALIZATION_STALE")

        guarded = RevalidatingModel(gateway, check)
        await guarded.generate(request, Answer)
        assert provider.generate.await_count == 1  # The second response was a ledger replay.
        allowed = False
        with pytest.raises(PortError, match="RESEARCH_PERSONALIZATION_STALE"):
            await guarded.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert operations.record.model_dump_json() == receipt
        assert sessions.settlements == settlements

    asyncio.run(exercise())
