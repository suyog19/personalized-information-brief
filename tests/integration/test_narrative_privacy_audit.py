"""Existing private audit stores fixed privacy diagnostics, not admission authority."""

import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.identity.models import Principal
from pib.runtime.policy import fingerprint
from tests.unit.test_narrative_privacy_diagnostics import Provider

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="Disposable PostgreSQL required")


def test_reason_diagnostics_persist_without_owner_or_rejected_prose():
    async def exercise():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        owner = Principal(user_id="private-fixture-" + uuid4().hex)
        text = "Fixture colleague's private disclosure " + uuid4().hex
        policy = LocalKnowledgePrivacy(
            Provider("DENY", "THIRD_PARTY_PRIVATE"), narrative_telemetry=PostgresTelemetry(DSN)
        )
        assert not await policy.permit_narrative(owner, text)
        trace = "privacy-review:" + fingerprint(
            "local-privacy:" + fingerprint([owner.model_dump(), "NARRATIVE", text])
        )
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT event FROM pii.audit WHERE event->>'name'="
                    "'knowledge.privacy.review.v0.1' AND run_id=%s",
                    (trace,),
                )
            ).fetchall()
        assert len(rows) == 1
        event = rows[0]["event"]
        assert event["attributes"]["reason"] == "THIRD_PARTY_PRIVATE"
        assert event["attributes"]["outcome"] == "DENY"
        assert text not in json.dumps(event) and owner.user_id not in json.dumps(event)
        assert not event["evidence_refs"]

    asyncio.run(exercise())
