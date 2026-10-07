"""Deterministic presentation boundary evidence, not semantic quality claims."""

import asyncio
import hashlib
import json
from pathlib import Path

import pytest

from pib.application.models import ProductError
from pib.application.presentation.models import (
    PresentationCandidate,
    PresentationContext,
    PresentationFidelityReview,
    PresentationKey,
)
from pib.identity.models import Principal
from pib.model.schema import structured_schema
from tests.presentation_support import (
    OWNER,
    CanonicalReader,
    ScriptedModel,
    canonical,
    meaning,
    run,
    service,
)


def test_exact_version_owned_lookup_precedes_cache_and_no_read_model_calls():
    reader = CanonicalReader(canonical(), canonical(2, subjects=[meaning("Physics")]))
    presentation, model, repository, telemetry = service(reader)
    first = run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert len(model.calls) == 2
    for _ in range(3):
        assert run(presentation.read(OWNER, "conversation:one", "canonical:one", 1)) == first
        assert run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1)) == first
    assert len(model.calls) == 2
    second = run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 2))
    assert second.title == "Physics" and second.canonical_version == 2
    assert first != second and len(model.calls) == 4 and len(repository.values) == 2
    assert "NEVER_DISPLAY_THIS" not in first.model_dump_json()
    assert {e.name for e in telemetry.events} >= {
        "intent.presentation.requested",
        "intent.presentation.rendered",
        "intent.presentation.fidelity_passed",
    }
    assert reader.lookups[0] == (OWNER, "conversation:one", 1)
    for principal, conversation, ref, version in (
        (Principal(user_id="foreign"), "conversation:one", "canonical:one", 1),
        (OWNER.model_copy(update={"tenant_id": "other"}), "conversation:one", "canonical:one", 1),
        (OWNER, "conversation:other", "canonical:one", 1),
        (OWNER, "conversation:one", "canonical:foreign", 1),
        (OWNER, "conversation:one", "canonical:one", 3),
    ):
        with pytest.raises(ProductError, match="UNAVAILABLE"):
            run(presentation.read(principal, conversation, ref, version))
    assert len(model.calls) == 4


def test_context_key_and_separate_presentations_leave_canonical_untouched():
    artifact = canonical()
    presentation, model, repository, _ = service(CanonicalReader(artifact))
    before = artifact.model_dump_json()
    default = PresentationContext()
    future = PresentationContext(language="Marathi", conversational_style="concise")
    assert default.fingerprint == PresentationContext().fingerprint != future.fingerprint
    assert presentation.key("canonical:one", 1, default) != presentation.key(
        "canonical:one", 1, future
    )
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1, future))
    assert len(repository.values) == 2 and len(model.calls) == 4
    assert artifact.model_dump_json() == before
    assert json.loads(model.calls[2][0].input_json)["presentation_context"]["language"] == "Marathi"


def test_each_key_dimension_invalidates_derived_reuse():
    presentation, model, repository, _ = service()
    key = presentation.key("canonical:one", 1, PresentationContext())
    for field in PresentationKey.model_fields:
        changes = {field: 2 if field == "canonical_version" else "changed"}
        changed = PresentationKey.model_validate({**key.model_dump(), **changes})
        assert changed.fingerprint != key.fingerprint
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    presentation.renderer.configuration_version = "new-model-config"
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    presentation.fidelity.configuration_version = "new-fidelity-config"
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert len(model.calls) == 6 and len(repository.values) == 3


@pytest.mark.parametrize(
    "statuses,calls,fallback_used",
    [
        (("PASS",), 2, False),
        (("REVISE", "PASS"), 4, False),
        (("REVISE", "REVISE"), 4, True),
        (("FAIL",), 2, True),
    ],
)
def test_bounded_revision_and_conservative_fallback(statuses, calls, fallback_used):
    presentation, model, repository, _ = service(model=ScriptedModel(statuses))
    result = run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert len(model.calls) == calls
    stored = next(iter(repository.values.values()))
    assert stored.fallback_used == fallback_used
    assert len(stored.usage) == calls
    assert result.summary == "Follow astronomy"
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert len(model.calls) == calls
    if calls == 4:
        revised = json.loads(model.calls[2][0].input_json)
        assert revised["revision_findings"]["status"] == "REVISE"
        assert revised["candidate"]


def test_renderer_failure_persists_fallback_and_never_reads_evidence():
    artifact = canonical(cadence=meaning("Weekly"), geography=meaning("India"))
    presentation, model, repository, telemetry = service(
        CanonicalReader(artifact),
        ScriptedModel(failure=True),
    )
    assert (
        run(presentation.read(OWNER, "conversation:one", "canonical:one", 1)).summary
        == "Follow astronomy"
    )
    assert not model.calls
    result = run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert next(iter(repository.values.values())).fallback_used
    assert {d.key: d.value for d in result.details} == {"geography": "India", "cadence": "Weekly"}
    for _ in range(3):
        run(presentation.read(OWNER, "conversation:one", "canonical:one", 1))
        run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert len(model.calls) == 1
    assert "intent.presentation.failed" in {e.name for e in telemetry.events}


def test_unexpected_adapter_failure_is_persisted_as_availability_fallback():
    class BrokenModel:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            raise RuntimeError("Protected adapter error text")

    presentation, model, repository, telemetry = service(model=BrokenModel())
    result = run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert (
        result.summary == "Follow astronomy"
        and next(iter(repository.values.values())).fallback_used
    )
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert model.calls == 1
    assert "Protected adapter" not in "".join(e.model_dump_json() for e in telemetry.events)


def test_concurrent_ensure_deduplicates_provider_calls_and_stale_lease_is_fenced():
    presentation, model, repository, _ = service()

    async def exercise():
        await asyncio.gather(
            *[presentation.ensure(OWNER, "conversation:one", "canonical:one", 1) for _ in range(8)]
        )
        value = next(iter(repository.values.values()))
        assert not await repository.put(OWNER, value, "stale-lease")
        assert await repository.get(Principal(user_id="other"), value.key) is None

    run(exercise())
    assert len(model.calls) == 2


def test_canonical_defect_persists_terminal_fallback_without_repair_or_retry():
    class DefectReviewer(ScriptedModel):
        async def generate(self, request, output_type):
            result = await super().generate(request, output_type)
            if output_type is PresentationFidelityReview:
                return result.model_copy(
                    update={
                        "output": {
                            "status": "FAIL",
                            "findings": [{"code": "CANONICAL_DEFECT", "target": "goal"}],
                        }
                    }
                )
            return result

    artifact = canonical()
    presentation, model, repository, telemetry = service(
        CanonicalReader(artifact), DefectReviewer()
    )
    before = artifact.model_dump_json()
    result = run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    stored = next(iter(repository.values.values()))
    assert result.summary == "Follow astronomy"
    assert stored.fallback_used
    assert stored.review is not None
    assert stored.review.status == "FAIL"
    assert stored.review.findings[0].code == "CANONICAL_DEFECT"
    assert len(model.calls) == 2
    for _ in range(3):
        run(presentation.read(OWNER, "conversation:one", "canonical:one", 1))
        run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 1))
    assert len(model.calls) == 2
    assert "intent.presentation.failed" in {e.name for e in telemetry.events}
    assert artifact.model_dump_json() == before


def test_fidelity_schema_rejects_inconsistent_pass_and_canonical_repair():
    for value in (
        {"status": "PASS", "findings": [{"code": "MATERIAL_OMISSION", "target": "details"}]},
        {"status": "REVISE", "findings": []},
        {"status": "REVISE", "findings": [{"code": "CANONICAL_DEFECT", "target": "goal"}]},
    ):
        with pytest.raises(ValueError):
            PresentationFidelityReview.model_validate(value)


def test_real_provider_acceptance_evidence_matches_current_presentation_schemas():
    evidence = json.loads(
        Path("docs/implementation/intent-presentation-smoke-v0.1.json").read_text()
    )
    assert evidence["status"] == "PASS_MANUALLY_REVIEWED"
    assert evidence["provider_calls"] == 10 and evidence["presentation_calls"] == 6
    for output_type in (PresentationCandidate, PresentationFidelityReview):
        schema = json.dumps(structured_schema(output_type), sort_keys=True, separators=(",", ":"))
        receipt = evidence["provider_schema_acceptance"][output_type.__name__]
        assert receipt["schema_sha256"] == hashlib.sha256(schema.encode()).hexdigest()
        assert receipt["successful_calls"] == 3


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"subjects": [meaning("Astronomy"), meaning("Physics")]},
        {
            "requirements": [
                {"meaning": meaning("Observations"), "strength": "REQUIRED", "polarity": "INCLUDE"}
            ]
        },
        {
            "requirements": [
                {
                    "meaning": meaning("Opinion"),
                    "strength": "PREFERRED",
                    "polarity": "EXCLUDE",
                    "condition": meaning("Except expert commentary"),
                }
            ]
        },
        {
            "source_requirements": [
                {
                    "meaning": meaning("Official publications"),
                    "strength": "EXCLUSIVE",
                    "polarity": "INCLUDE",
                }
            ]
        },
        {
            "source_requirements": [
                {"meaning": meaning("Preprints"), "strength": "ALLOWED", "polarity": "INCLUDE"}
            ]
        },
        {"geography": meaning("India")},
        {"temporal_scope": meaning("Next month")},
        {"cadence": meaning("Weekly")},
        {"delivery": meaning("Email")},
        {"lifecycle": "ONE_SHOT", "lifecycle_basis": meaning("One report")},
        {
            "unresolved_items": [
                {
                    "item_ref": "unresolved:duration",
                    "target": "Duration",
                    "classification": "SAFE_TO_PRESERVE",
                    "reason": "Not specified",
                }
            ]
        },
    ],
)
def test_renderer_review_receive_exact_artifact_and_no_transcript(payload):
    artifact = canonical(2, **payload)
    presentation, model, _, _ = service(CanonicalReader(artifact))
    run(presentation.ensure(OWNER, "conversation:one", "canonical:one", 2))
    for request, _ in model.calls:
        value = json.loads(request.input_json)
        assert value["canonical_intent"] == artifact.model_dump(mode="json")
        assert (
            "conversation_history" not in value and "original_expression" not in request.input_json
        )
        assert value["presentation_context"] == PresentationContext().model_dump(mode="json")
    assert model.calls[0][1] is PresentationCandidate
    assert model.calls[1][1] is PresentationFidelityReview
