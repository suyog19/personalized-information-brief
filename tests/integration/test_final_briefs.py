"""Real database final-history/security tests; synthetic semantic artifacts only."""

import asyncio
import hashlib
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.research import PostgresResearchRetention
from pib.application.models import ChangeCommand
from pib.core.errors import PortError
from pib.core.final_brief import FinalBriefContent, composition_input
from pib.identity.models import Principal
from tests.integration.test_integrated_research_storage import (
    completion_fixture,
    integrated_fixture,
)
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.unit.test_final_brief import accepted

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


def test_bound_rights_feedback_digest_preserves_withholding_and_strict_privacy():
    from pib.core.final_brief import composition_input
    from pib.memory.source_passages import rights_feedback
    from tests.unit.test_research_privacy import HASH

    async def exercise():
        values, sessions, intent, completion, _, repository = await prepared(display=False)
        db, owner, _, _, record, admission, _, source, _ = values
        ref = "finding:" + HASH
        proposal = completion.proposal
        proposal = proposal.model_copy(
            update={
                "outcome": proposal.outcome.model_copy(
                    update={
                        "findings": tuple(
                            f.model_copy(update={"finding_ref": ref})
                            for f in proposal.outcome.findings
                        )
                    }
                ),
                "briefing": proposal.briefing.model_copy(
                    update={
                        "findings": tuple(
                            f.model_copy(update={"finding_ref": ref})
                            for f in proposal.briefing.findings
                        )
                    }
                ),
            }
        )
        completion = completion_fixture(intent, proposal, source)
        input = composition_input(intent, completion, (source,))
        content = FinalBriefContent(
            title="Owned synthetic result",
            summary={"text": "Supported finding.", "finding_refs": (ref,)},
            findings=tuple(
                finding.model_copy(update={"text": source.excerpt})
                for finding in proposal.briefing.findings
            ),
        )
        reason = rights_feedback(content, (source.excerpt,))
        assert reason is not None
        reviewed = accepted(input, content)
        attempt = reviewed.attempts[0].model_copy(update={"withholding_reason": reason})
        composition = reviewed.model_copy(
            update={
                "attempts": (attempt,),
                "disposition": "WITHHELD",
                "application_veto": "source-passage-release-v0.1",
            }
        )
        for bad_reason in (
            "Altered " + reason,
            reason + " Card 4111 1111 1111 1111",
            reason + " password=secret",
        ):
            changed = composition.model_copy(
                update={
                    "attempts": (attempt.model_copy(update={"withholding_reason": bad_reason}),)
                }
            )
            with pytest.raises(PortError, match="BRIEF_PRIVACY_DENIED"):
                await sessions.finish(owner, admission.run_ref, intent, completion, changed)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert not await repository.list(owner, record.id)
        async with db.transaction() as cx:
            stored = await (
                await cx.execute(
                    "SELECT body FROM pii.brief_compositions WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission.run_ref),
                )
            ).fetchone()
        assert stored["body"] == composition.model_dump(mode="json")

    run(exercise())


async def prepared(lifetime=None, *, public_research=False, display=True):
    values, sessions, launch, intent, permit = await integrated_fixture(enable_composition=True)
    db, owner, tracking, orchestrator, record, admission, _, source, proposal = values
    if lifetime is not None:
        permit = permit.model_copy(
            update={"expires_at": datetime.now(UTC) + timedelta(seconds=lifetime)}
        )
    if public_research:
        # Synthetic authority records model a licensed Internet publication, not
        # a network fetch. Issue before publication; never edit a published snapshot.
        excerpt = (
            source.excerpt
            + " Public paper by Example Author; professional contact research@example.org."
        )
        source = source.model_copy(
            update={
                "excerpt": excerpt,
                "content_sha256": hashlib.sha256(excerpt.encode()).hexdigest(),
            }
        )
        values = (*values[:7], source, *values[8:])
        permit = type(permit).model_validate(
            {
                **permit.model_dump(),
                "acquisition_origin": "INDEPENDENT_ORIGINAL",
                "license_url": "https://example.org/license",
                "attribution_notice": "Synthetic licensed public publication; not live evidence.",
            }
        )
    permit = permit.model_copy(update={"display_excerpt": display})
    await sessions.store_source(owner, admission.run_ref, source, permit)
    completion = completion_fixture(intent, proposal, source)
    input = composition_input(intent, completion, (source,))
    content = FinalBriefContent(
        title="Published final measurement",
        summary={
            "text": proposal.briefing.summary,
            "finding_refs": [f.finding_ref for f in proposal.outcome.findings],
        },
        findings=proposal.briefing.findings,
        limitations=proposal.briefing.limitations,
        unresolved_requirements=proposal.outcome.unmet_requirements,
        uncertainties=tuple(f.uncertainty for f in proposal.outcome.findings if f.uncertainty),
    )
    return values, sessions, intent, completion, accepted(input, content), PostgresFinalBriefs(db)


def test_final_publication_is_immutable_idempotent_recoverable_and_minimal():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        db, owner, _, _, record, admission, _, source, _ = values
        await asyncio.gather(
            sessions.finish(owner, admission.run_ref, intent, completion, composition),
            sessions.finish(owner, admission.run_ref, intent, completion, composition),
        )
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        briefs = await repository.list(owner, record.id)
        assert len(briefs) == 1
        brief = briefs[0]
        assert brief.content.title == "Published final measurement"
        assert brief.intent == admission.intent and brief.run_ref == admission.run_ref
        assert brief.observations[0].content_sha256 == source.content_sha256
        assert brief.observations[0].excerpt is None
        assert brief.assessments[0].supporting_excerpt
        assert await PostgresFinalBriefs(db).get(owner, record.id, brief.brief_ref) == brief
        # Forward migrations can be replayed without changing published history.
        from pathlib import Path

        await db.migrate_all(Path("migrations"))
        assert await repository.get(owner, record.id, brief.brief_ref) == brief
        changed = composition.model_copy(update={"input_fingerprint": "b" * 64})
        with pytest.raises(ValueError, match="mismatched"):
            await sessions.finish(owner, admission.run_ref, intent, completion, changed)
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.final_briefs SET body='{}' WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute(
                    "DELETE FROM pii.final_briefs WHERE owner_scope=%s", (owner_scope(owner),)
                )
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pg_read_all_data")
                await cx.execute(
                    "SELECT * FROM pii.purge_research_artifacts(%s,'unauthorized')",
                    (owner_scope(owner),),
                )

    run(exercise())


@pytest.mark.parametrize("tenant", [None, "foreign-tenant"])
def test_cross_owner_or_tenant_cannot_access_or_publish(tenant):
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        _, owner, _, _, record, admission, _, _, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        brief = (await repository.list(owner, record.id))[0]
        foreign = Principal(user_id=owner.user_id if tenant else "foreign", tenant_id=tenant)
        assert await repository.list(foreign, record.id) == ()
        assert await repository.get(foreign, record.id, brief.brief_ref) is None
        with pytest.raises(PortError):
            await sessions.finish(foreign, admission.run_ref, intent, completion, composition)

    run(exercise())


def test_edit_revokes_research_but_preserves_final_snapshot_after_purge():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        db, owner, tracking, orchestrator, record, admission, artifacts, _, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        original = (await repository.list(owner, record.id))[0]
        await tracking.change(
            owner,
            ChangeCommand(
                tracking_id=record.id,
                expected_token=record.edit_token,
                message_fingerprint="synthetic-edit",
                record=orchestrator.change_record(record, "Edited"),
            ),
        )
        assert await artifacts.get(owner, admission.run_ref) is None
        await PostgresResearchRetention(db, RetentionPolicy()).expire(owner, "purge:" + uuid4().hex)
        assert await repository.get(owner, record.id, original.brief_ref) == original
        with pytest.raises(PortError):
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)

    run(exercise())


def test_removal_hides_immediately_and_controlled_purge_deletes_final_bodies():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        db, owner, tracking, _, record, admission, _, _, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        brief = (await repository.list(owner, record.id))[0]
        await tracking.remove(owner, record.id)
        assert await repository.get(owner, record.id, brief.brief_ref) is None
        purger = PostgresResearchRetention(db, RetentionPolicy())
        operation = "purge:" + uuid4().hex
        result = await purger.expire(owner, operation)
        assert await purger.expire(owner, operation) == result
        async with db.transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.final_briefs WHERE owner_scope=%s", (owner_scope(owner),)
                )
            ).fetchone()

    run(exercise())


@pytest.mark.parametrize("change", ["edit", "remove"])
def test_stale_composition_cannot_publish_after_mutation(change):
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        _, owner, tracking, orchestrator, record, admission, _, _, _ = values
        if change == "remove":
            await tracking.remove(owner, record.id)
        else:
            await tracking.change(
                owner,
                ChangeCommand(
                    tracking_id=record.id,
                    expected_token=record.edit_token,
                    message_fingerprint="edit",
                    record=orchestrator.change_record(record, "Edited"),
                ),
            )
        with pytest.raises(PortError):
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await repository.list(owner, record.id) == ()

    run(exercise())


def test_fidelity_withholding_persists_receipt_without_final_publication():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        _, owner, _, _, record, admission, _, _, _ = values
        withheld = composition.model_copy(update={"disposition": "WITHHELD"})
        await sessions.finish(owner, admission.run_ref, intent, completion, withheld)
        assert await repository.list(owner, record.id) == ()
        assert (await repository.composition(owner, admission.run_ref))["disposition"] == "WITHHELD"

    run(exercise())


def test_missing_source_permit_blocks_publication():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        db, owner, _, _, record, admission, _, _, _ = values
        # Alter only synthetic test rows through the existing lifecycle role.
        async with db.transaction() as cx:
            await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
            await cx.execute(
                "DELETE FROM pii.research_source_permits WHERE owner_scope=%s",
                (owner_scope(owner),),
            )
        with pytest.raises(ValueError):
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await repository.list(owner, record.id) == ()

    run(exercise())


def test_source_deadline_hides_and_purges_final_snapshot():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared(lifetime=2)
        db, owner, _, _, record, admission, _, _, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert len(await repository.list(owner, record.id)) == 1
        await asyncio.sleep(2.1)
        assert await repository.list(owner, record.id) == ()
        purger = PostgresResearchRetention(db, RetentionPolicy())
        operation = "expiry:" + uuid4().hex
        result = await purger.expire(owner, operation)
        assert await purger.expire(owner, operation) == result
        async with db.transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.final_briefs WHERE owner_scope=%s", (owner_scope(owner),)
                )
            ).fetchone()
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.brief_compositions WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchone(), "expired composition must be purged in the same operation"

    run(exercise())


def test_multiple_briefs_for_same_need_are_chronological_and_cursor_scoped():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        _, owner, _, _, record, admission, _, source, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        first = (await repository.list(owner, record.id))[0]
        original = await sessions.launch(owner, admission.run_ref)
        new_ref = "research:" + uuid4().hex
        new_admission = admission.model_copy(
            update={
                "run_ref": new_ref,
                "runtime_run_ref": "runtime:" + uuid4().hex,
                "idempotency_key": "research:" + uuid4().hex,
            }
        )
        launch = original.model_copy(
            update={
                "admission": new_admission,
                "start": original.start.model_copy(
                    update={
                        "agent_run_id": new_admission.runtime_run_ref,
                        "idempotency_key": new_admission.idempotency_key,
                        "input": {**original.start.input, "run_ref": new_ref},
                    }
                ),
            }
        )
        await sessions.admit(owner, launch)
        permit = (await sessions.permits(owner, admission.run_ref))[0]
        await sessions.store_source(owner, new_ref, source, permit)
        proposal = completion.proposal.model_copy(
            update={
                "outcome": completion.proposal.outcome.model_copy(update={"run_ref": new_ref}),
                "briefing": completion.proposal.briefing.model_copy(update={"run_ref": new_ref}),
            }
        )
        next_completion = completion_fixture(intent, proposal, source)
        next_input = composition_input(intent, next_completion, (source,))
        next_composition = accepted(next_input, composition.attempts[0].content)
        await sessions.finish(owner, new_ref, intent, next_completion, next_composition)
        briefs = await repository.list(owner, record.id)
        assert [b.run_ref for b in briefs] == [new_ref, admission.run_ref]
        assert await repository.list(owner, record.id, before=briefs[0].brief_ref) == (first,)
        assert await repository.list(owner, "trk_" + "0" * 32, before=briefs[0].brief_ref) == ()

    run(exercise())


def test_source_rights_revocation_is_owner_scoped_purged_and_cannot_resurrect():
    async def exercise():
        values, sessions, intent, completion, composition, repository = await prepared()
        db, owner, _, _, record, admission, _, _, _ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        brief = (await repository.list(owner, record.id))[0]
        await repository.revoke(Principal(user_id="foreign"), brief.brief_ref)
        assert await repository.get(owner, record.id, brief.brief_ref) is not None
        await repository.revoke(owner, brief.brief_ref)
        await repository.revoke(owner, brief.brief_ref)
        assert await repository.get(owner, record.id, brief.brief_ref) is None
        await PostgresResearchRetention(db, RetentionPolicy()).expire(
            owner, "rights:" + uuid4().hex
        )
        async with db.transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.final_briefs WHERE owner_scope=%s", (owner_scope(owner),)
                )
            ).fetchone()
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute(
                    "INSERT INTO pii.final_briefs VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
                    (
                        owner_scope(owner),
                        admission.run_ref,
                        brief.brief_ref,
                        record.id,
                        "x",
                        Jsonb(brief.model_dump(mode="json")),
                        brief.published_at,
                        brief.expires_at,
                    ),
                )

    run(exercise())
