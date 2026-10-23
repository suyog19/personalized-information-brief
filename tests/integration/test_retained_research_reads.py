"""Retained-history boundaries on disposable PostgreSQL; no provider calls."""

import asyncio

import pytest

from pib.adapters.postgres.database import owner_scope
from pib.application.models import ChangeCommand
from pib.core.errors import PortError
from pib.identity.models import Principal
from tests.integration.test_final_briefs import prepared
from tests.integration.test_research_storage import DSN, run

pytestmark = pytest.mark.skipif(not DSN, reason="disposable PostgreSQL required")


@pytest.mark.parametrize(
    "boundary", ["owner", "tenant", "revoked", "removed", "edited", "source_expired"]
)
def test_retained_history_does_not_bypass_owner_lifecycle_or_retention(boundary):
    async def exercise():
        values, sessions, intent, completion, composition, final = await prepared(
            lifetime=1 if boundary == "source_expired" else None
        )
        db, owner, tracking, orchestrator, record, admission, *_ = values
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert await sessions.retained_record(owner, admission.run_ref)
        actor = owner
        if boundary == "owner":
            actor = Principal(user_id="foreign")
        elif boundary == "tenant":
            actor = owner.model_copy(update={"tenant_id": "foreign"})
        elif boundary == "removed":
            await tracking.remove(owner, record.id)
        elif boundary == "edited":
            await tracking.change(
                owner,
                ChangeCommand(
                    tracking_id=record.id,
                    expected_token=record.edit_token,
                    message_fingerprint="owned-synthetic-edit",
                    record=orchestrator.change_record(record, "Changed synthetic need"),
                ),
            )
        elif boundary == "source_expired":
            await asyncio.sleep(1.1)
        else:
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.research_runs SET revoked_at=clock_timestamp() "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission.run_ref),
                )
        with pytest.raises(PortError):
            await sessions.retained_record(actor, admission.run_ref)

    run(exercise())
