"""Actual storage/publication boundaries; synthetic evaluation, no paid calls."""

import os

import pytest

from pib.core.final_brief import composition_input
from pib.memory.source_passages import brief_narrative, contains_source_passage
from tests.integration.test_final_briefs import prepared
from tests.integration.test_research_storage import run
from tests.unit.test_final_brief import accepted

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


@pytest.mark.parametrize("mode", ["factual", "copied", "split"])
def test_retention_only_evidence_allows_factual_brief_and_vetoes_copied_passage(mode):
    copied = mode != "factual"

    async def scenario():
        values, sessions, intent, completion, composition, repository = await prepared(
            display=False
        )
        _, owner, _, _, record, admission, _, source, _ = values
        assert (await sessions.observations(owner, admission.run_ref))[0].excerpt == source.excerpt
        permit = (await sessions.permits(owner, admission.run_ref))[0]
        assert not permit.display_excerpt
        content = composition.attempts[0].content
        summary = content.summary.model_copy(
            update={
                "text": source.excerpt
                if copied
                else "A limited measurement was reported; its applicability remains narrow."
            }
        )
        content = content.model_copy(update={"summary": summary})
        if mode == "split":
            words = source.excerpt.split()
            content = content.model_copy(
                update={
                    "summary": summary.model_copy(update={"text": " ".join(words[:3])}),
                    "findings": (
                        content.findings[0].model_copy(update={"text": " ".join(words[3:])}),
                    ),
                }
            )
        assert contains_source_passage(brief_narrative(content), (source.excerpt,)) == copied
        composition = accepted(composition_input(intent, completion, (source,)), content)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        # Re-delivery preserves the original attempted content and operation identity.
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await sessions.completion(owner, admission.run_ref) == completion
        receipt = await repository.composition(owner, admission.run_ref)
        briefs = await repository.list(owner, record.id)
        if copied:
            assert not briefs
            assert receipt["disposition"] == "WITHHELD"
            assert receipt["application_veto"] == "source-passage-release-v0.1"
            assert receipt["attempts"][0]["content"] == content.model_dump(mode="json")
            assert receipt["attempts"][0]["fidelity"]["verdict"] == "ACCEPT"
        else:
            assert len(briefs) == 1 and not briefs[0].permits[0].display_excerpt
            assert briefs[0].content == content
            assert briefs[0].assessments[0].supporting_excerpt

    run(scenario())
