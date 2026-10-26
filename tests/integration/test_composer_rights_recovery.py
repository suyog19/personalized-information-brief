"""Composer correction through real final transaction and inbox, synthetic models only."""

import os

import pytest

from pib.adapters.postgres.database import owner_scope
from pib.agents.brief_composer import BriefComposer
from pib.core.errors import PortError
from pib.core.final_brief import composition_input
from pib.memory.source_passages import restricted_passages
from tests.integration.test_final_briefs import prepared
from tests.integration.test_research_storage import run
from tests.unit.test_brief_rendering import ACCEPT
from tests.unit.test_final_brief import ScriptedModel

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


async def corrected(*, repeat=False):
    values, sessions, intent, completion, composition, repository = await prepared(display=False)
    db, owner, _, _, record, admission, _, source, _ = values
    content = composition.attempts[0].content
    copied = content.model_copy(update={"title": source.excerpt})
    # This synthetic source is very short; independently express all narrative fields.
    revised = content.model_copy(
        update={
            "title": "A sample measurement",
            "summary": content.summary.model_copy(
                update={"text": "The reported measurement has a value of 42."}
            ),
            "findings": (
                content.findings[0].model_copy(
                    update={"text": "The reported measurement has a value of 42."}
                ),
            ),
        }
    )
    model = ScriptedModel(
        [
            copied.model_dump(mode="json"),
            ACCEPT,
            (copied if repeat else revised).model_dump(mode="json"),
            ACCEPT,
        ]
    )
    composition = await BriefComposer(model).compose(
        composition_input(intent, completion, (source,)),
        operation_ref="correct:fixture",
        now=lambda: completion.review.assessed_at,
        restricted_source_passages=restricted_passages(
            (source,), await sessions.permits(owner, admission.run_ref)
        ),
    )
    return values, sessions, intent, completion, composition, repository


@pytest.mark.parametrize("repeat", [False, True])
def test_corrected_or_repeated_overlap_has_authoritative_transactional_outcome(repeat):
    async def exercise():
        values, sessions, intent, completion, composition, repository = await corrected(
            repeat=repeat
        )
        db, owner, _, _, record, admission, _, source, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        receipt = await repository.composition(owner, admission.run_ref)
        assert receipt["disposition"] == ("WITHHELD" if repeat else "PUBLISHED")
        assert len(receipt["attempts"]) == 2
        events = [
            e
            for e in await sessions.events(owner, admission.run_ref)
            if e["kind"] == "brief.publication.completed"
        ]
        assert len(events) == 1
        assert events[0]["data"]["disposition"] == receipt["disposition"]
        briefs = await repository.list(owner, record.id)
        assert len(briefs) == (0 if repeat else 1)
        if briefs:
            assert not briefs[0].permits[0].display_excerpt
            assert briefs[0].observations[0].content_sha256 == source.content_sha256
            assert await repository.get(owner, record.id, briefs[0].brief_ref) == briefs[0]
        async with db.transaction() as cx:
            count = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.final_briefs "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission.run_ref),
                )
            ).fetchone()
        assert count["n"] == (0 if repeat else 1)

    run(exercise())


def test_publication_and_outcome_event_roll_back_together(monkeypatch):
    async def exercise():
        values, sessions, intent, completion, composition, repository = await corrected()
        _, owner, _, _, record, admission, *_ = values

        async def failed_event(*args, **kwargs):
            raise ValueError("synthetic final event persistence failure")

        monkeypatch.setattr("pib.adapters.postgres.final_briefs._publication_outcome", failed_event)
        with pytest.raises(ValueError, match="synthetic final event"):
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await repository.list(owner, record.id) == ()
        assert await repository.composition(owner, admission.run_ref) is None
        assert await sessions.completion(owner, admission.run_ref) is None
        assert not any(
            e["kind"] == "brief.publication.completed"
            for e in await sessions.events(owner, admission.run_ref)
        )

    run(exercise())


def test_final_event_keeps_existing_timeline_bound():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await corrected()
        db, owner, _, _, record, admission, *_ = values
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.research_events(owner_scope,run_ref,event_ref,fingerprint,body) "
                "SELECT %s,%s,'synthetic-event:'||i::text,'synthetic-timeline', '{}'::jsonb "
                "FROM generate_series(1,300) i",
                (owner_scope(owner), admission.run_ref),
            )
        with pytest.raises(PortError) as failure:
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert failure.value.error.code == "RESEARCH_TIMELINE_LIMIT"
        assert await repository.list(owner, record.id) == ()
        assert await repository.composition(owner, admission.run_ref) is None
        assert await sessions.completion(owner, admission.run_ref) is None

    run(exercise())
