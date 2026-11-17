"""Real PostgreSQL binding/publication fences with unpaid deterministic model responses."""

import asyncio
import os

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.agents.brief_composer import BriefComposer
from pib.application.personalization import presentation_context
from pib.core.errors import PortError
from pib.core.final_brief import (
    FinalBriefContent,
    QualifiedBriefContent,
    composition_fingerprint,
    composition_input,
    fidelity_fingerprint,
    required_qualifications,
)
from pib.core.research_review import review_fingerprint
from pib.runtime.policy import fingerprint
from tests.integration.test_integrated_research_storage import (
    completion_fixture,
    integrated_fixture,
)
from tests.integration.test_personalized_research import personal_fixture
from tests.unit.test_brief_rendering import ACCEPT
from tests.unit.test_final_brief import ScriptedModel

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


@pytest.mark.parametrize("change", ["valid", "consent", "generation", "binding"])
@pytest.mark.parametrize("reader_version", ["v0.1", "v0.2", "v0.3"])
def test_current_binding_required_even_for_self_consistent_forged_review(change, reader_version):
    async def exercise():
        values, sessions, launch, canonical, context, state, knowledge = await personal_fixture(
            reader=True, reader_version=reader_version
        )
        db, owner, _, _, record, admission, _, observation, proposal = values
        completion = completion_fixture(canonical, proposal, observation)
        review = completion.review.model_copy(
            update={"personalization_context_fingerprint": fingerprint(context.model_payload())}
        )
        review = review.model_copy(
            update={
                "input_fingerprint": review_fingerprint(
                    canonical,
                    proposal,
                    (observation,),
                    personalization_context_fingerprint=review.personalization_context_fingerprint,
                )
            }
        )
        completion = completion.model_copy(update={"review": review})
        input = composition_input(canonical, completion, (observation,))
        content = FinalBriefContent(
            title="Factual reader fixture",
            summary={
                "text": proposal.briefing.summary,
                "finding_refs": [f.finding_ref for f in proposal.outcome.findings],
            },
            findings=proposal.briefing.findings,
            limitations=tuple(
                sorted(
                    set(proposal.outcome.limitations)
                    | set(review.caveats)
                    | {t for a in proposal.assessments for t in a.limitations}
                )
            ),
            uncertainties=tuple(f.uncertainty for f in proposal.outcome.findings if f.uncertainty),
            unresolved_requirements=proposal.outcome.unmet_requirements,
        )
        presentation = await presentation_context(state.personalization, owner, context)
        model = ScriptedModel(
            [
                QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
                    mode="json"
                ),
                ACCEPT,
            ]
        )
        composed = await BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=True,
            reader_composition_version=reader_version,
        ).compose(
            input,
            operation_ref="reader",
            now=lambda: input.outcome.evaluated_at,
            presentation_guidance=presentation,
        )
        assert composed.disposition == "PUBLISHED"
        if change == "consent":
            await knowledge.set_controls(owner, learning=True, personalization=False)
        elif change == "generation":
            await knowledge.clear_all(owner)
        elif change == "binding":
            forged = "f" * 64
            last = composed.attempts[-1]
            judgment = last.fidelity.model_copy(
                update={
                    "input_fingerprint": fidelity_fingerprint(
                        input,
                        content,
                        qualification_renderings=(),
                        presentation_binding_fingerprint=forged,
                    )
                }
            )
            composed = composed.model_copy(
                update={
                    "presentation_binding_fingerprint": forged,
                    "input_fingerprint": composition_fingerprint(
                        input,
                        presentation_binding_fingerprint=forged,
                    ),
                    "attempts": (last.model_copy(update={"fidelity": judgment}),),
                }
            )
        if change != "valid":
            with pytest.raises(PortError):
                await sessions.finish(owner, admission.run_ref, canonical, completion, composed)
            assert not await PostgresFinalBriefs(db).list(owner, record.id)
        else:
            await sessions.finish(owner, admission.run_ref, canonical, completion, composed)
            original = await PostgresFinalBriefs(db).list(owner, record.id)
            assert len(original) == 1
            assert "Prefer primary studies" not in original[0].model_dump_json()
            await knowledge.clear_all(owner)
            assert await PostgresFinalBriefs(db).list(owner, record.id) == original

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "pin,returned",
    [
        ("v0.1", "v0.1"),
        ("v0.2", "v0.2"),
        ("v0.3", "v0.3"),
        ("v0.3", "v0.2"),
        ("v0.2", "v0.3"),
        ("v0.1", "v0.3"),
        ("v0.3", "v0.1"),
        (None, "v0.3"),
        ("v0.3", None),
        ("v0.3", "v0.3-bad-review"),
        ("v0.3", "v0.3-bad-fidelity"),
        ("v0.3", "v0.3-bad-schema"),
        ("v0.3", "v0.3-withheld-bad-review"),
        ("v0.1", "v0.2"),
        ("v0.2", "v0.1"),
        (None, "v0.2"),
        ("v0.2", None),
        ("v0.2", "v0.2-bad-review"),
        ("v0.2", "v0.2-bad-fidelity"),
        ("v0.2", "v0.2-bad-schema"),
        ("v0.2", "v0.2-withheld-bad-review"),
        ("v0.1", "v0.1-bad-review"),
        ("v0.1", "v0.1-bad-fidelity"),
        ("v0.1", "v0.1-bad-schema"),
        ("v0.1", "v0.1-withheld-bad-review"),
    ],
)
def test_reader_tuple_must_match_admission_even_without_personalization(pin, returned):
    from pib.application.research_capabilities import research_capability_snapshot

    async def exercise():
        values, sessions, launch, canonical, permit = await integrated_fixture(
            enable_composition=True,
            capability_versions={"brief-qualification-rendering": "v0.1"},
            research_capabilities=research_capability_snapshot(
                reader_composition=pin is not None, reader_composition_version=pin or "v0.1"
            ),
        )
        db, owner, _, _, record, admission, _, observation, proposal = values
        await sessions.store_source(owner, admission.run_ref, observation, permit)
        completion = completion_fixture(canonical, proposal, observation)
        input = composition_input(canonical, completion, (observation,))
        uncertainty, limitations, unmet = required_qualifications(input)
        content = FinalBriefContent(
            title="Version-bound publication",
            summary={
                "text": proposal.briefing.summary,
                "finding_refs": [f.finding_ref for f in proposal.outcome.findings],
            },
            findings=proposal.briefing.findings,
            uncertainties=tuple(sorted(uncertainty)),
            limitations=tuple(sorted(limitations)),
            unresolved_requirements=tuple(sorted(unmet)),
        )
        model = ScriptedModel(
            [
                QualifiedBriefContent(content=content, qualification_renderings=()).model_dump(
                    mode="json"
                ),
                ACCEPT,
            ]
        )
        composed = await BriefComposer(
            model,
            qualification_rendering=True,
            reader_composition=returned is not None,
            reader_composition_version=(returned or "v0.1").split("-")[0],
        ).compose(input, operation_ref="no-personal-input", now=lambda: input.outcome.evaluated_at)
        assert composed.presentation_binding_fingerprint is None
        if returned and "bad-" in returned:
            other_fidelity = "brief-fidelity-v0.16" if pin == "v0.1" else "brief-fidelity-v0.15"
            if "bad-review" in returned:
                last = composed.attempts[-1]
                composed = composed.model_copy(
                    update={
                        "attempts": (
                            last.model_copy(
                                update={
                                    "fidelity": last.fidelity.model_copy(
                                        update={"version": other_fidelity}
                                    )
                                }
                            ),
                        )
                    }
                )
            elif "bad-fidelity" in returned:
                composed = composed.model_copy(update={"fidelity_version": other_fidelity})
            else:
                composed = composed.model_copy(
                    update={"schema_version": "final-brief-content-v0.1"}
                )
            if "withheld" in returned:
                composed = composed.model_copy(update={"disposition": "WITHHELD"})
            with pytest.raises(PortError, match="BRIEF_READER_VERSION_MISMATCH"):
                await sessions.finish(owner, admission.run_ref, canonical, completion, composed)
            assert not await PostgresFinalBriefs(db).list(owner, record.id)
            return
        if pin != returned:
            with pytest.raises(PortError, match="BRIEF_READER_NOT_ADMITTED"):
                await sessions.finish(owner, admission.run_ref, canonical, completion, composed)
            assert not await PostgresFinalBriefs(db).list(owner, record.id)
            return
        await sessions.finish(owner, admission.run_ref, canonical, completion, composed)
        original = await PostgresFinalBriefs(db).list(owner, record.id)
        assert len(original) == 1 and original[0].composition == composed
        await sessions.finish(owner, admission.run_ref, canonical, completion, composed)
        assert await PostgresFinalBriefs(db).list(owner, record.id) == original

    asyncio.run(exercise())
