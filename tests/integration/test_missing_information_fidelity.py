"""Real PostgreSQL qualification persistence; authored semantics and fixture IAM only."""

import os

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.agents.research.agent import ResearchAgent
from pib.agents.research.models import ResearchInput
from pib.core.final_brief import FinalBriefContent, composition_input, required_qualifications
from pib.core.research import ResearchPublication, SourceObservation
from pib.core.research_review import ResearchCompletion
from scripts.cluster5_missing_information import cases
from tests.integration.test_integrated_research_storage import integrated_fixture
from tests.integration.test_research_storage import run
from tests.unit.test_final_brief import accepted
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import review_fixture

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


@pytest.mark.parametrize("name", ["unreported-required", "explicit-measured-zero"])
def test_declared_comparison_scope_persists_without_zero_or_missing_reinterpretation(name):
    async def exercise():
        case = cases()[name]
        # The authored accepted need is a setup precondition, not an Agent #1 result.
        values, sessions, _, intent, permit = await integrated_fixture(
            semantic_payload=case["input"]["intent"]["semantic_payload"]
        )
        db, owner, _, _, record, admission, _, original_source, original = values
        original_canonical = intent.model_dump_json()
        sources = tuple(
            SourceObservation.model_validate(
                {
                    **o,
                    "retrieved_at": original_source.retrieved_at,
                    "source_origin_ref": original_source.source_origin_ref,
                }
            )
            for o in case["input"]["observations"]
        )
        for source in sources:
            await sessions.store_source(
                owner,
                admission.run_ref,
                source,
                permit.model_copy(
                    update={
                        "observation_ref": source.observation_ref,
                        "source_lineage": (str(source.source_url),),
                    }
                ),
            )
        data = case["candidate"]
        proposed = ResearchPublication.model_validate(
            {
                **data,
                "outcome": {
                    **data["outcome"],
                    "run_ref": admission.run_ref,
                    "intent": admission.intent.model_dump(),
                    "evaluated_at": original.outcome.evaluated_at,
                },
                "briefing": {
                    **data["briefing"],
                    "run_ref": admission.run_ref,
                    "intent": admission.intent.model_dump(),
                    "observed_through": original.outcome.evaluated_at,
                },
            }
        )
        context = ResearchInput(
            intent=intent,
            run_ref=admission.run_ref,
            remaining_actions=0,
            observations=sources,
            observed_at=original.outcome.evaluated_at,
        )
        proposed = await ResearchAgent(model=Model(proposed.model_dump(mode="json"))).propose(
            context, operation_ref="fixture:comparative:propose"
        )
        review = review_fixture(intent, proposed, sources)
        completion = ResearchCompletion(
            proposal=proposed, review=review, disposition=review.publication_disposition
        )
        input = composition_input(intent, completion, sources)
        uncertainty, limits, unmet = required_qualifications(input)
        content = FinalBriefContent(
            title=proposed.briefing.title,
            summary={
                "text": proposed.briefing.summary,
                "finding_refs": [f.finding_ref for f in proposed.outcome.findings],
            },
            findings=proposed.briefing.findings,
            uncertainties=tuple(sorted(uncertainty)),
            limitations=tuple(sorted(limits)),
            unresolved_requirements=tuple(sorted(unmet)),
        )
        repository = PostgresFinalBriefs(db)
        if unmet:
            lost = content.model_copy(update={"unresolved_requirements": ()})
            with pytest.raises(ValueError):
                await sessions.finish(
                    owner, admission.run_ref, intent, completion, accepted(input, lost)
                )
            assert await repository.list(owner, record.id) == ()
        composition = accepted(input, content)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        stored = (await PostgresFinalBriefs(db).list(owner, record.id))[0]
        assert stored.content == content
        assert stored.outcome == proposed.outcome
        assert stored.intent == admission.intent
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await repository.list(owner, record.id) == (stored,)
        assert intent.model_dump_json() == original_canonical
        assert await repository.get(owner, record.id, stored.brief_ref) == stored

    run(exercise())
