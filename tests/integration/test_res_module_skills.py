"""Exact skill-version evidence retained in real PostgreSQL across platform changes.

These are deterministic lifecycle/storage controls. The Dapr module journey provides
full orchestration evidence; neither fixture is real-model semantic evidence.
"""

import os
from datetime import UTC, datetime
from uuid import uuid4

import pytest

from pib.agents.research.specializations import (
    AI_ML_RESEARCH,
    SkillApproval,
    default_specialization_catalog,
)
from pib.persistence.research_execution import ResearchEvent
from tests.integration.test_integrated_research_storage import integrated_fixture
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL TEST required"
)


def test_approved_version_upgrade_rollback_and_revocation_preserve_durable_attribution():
    async def exercise():
        values, sessions, _, _, _ = await integrated_fixture()
        database, owner, _, _, _, admission, *_ = values
        catalog = default_specialization_catalog()
        snapshot = catalog.snapshot((AI_ML_RESEARCH.skill_id,))
        original = AI_ML_RESEARCH.reference
        event = ResearchEvent(
            event_ref="skill-version:" + uuid4().hex,
            actor="researcher",
            kind="research.decision",
            summary="Fixture exact approved AI research instruction selection.",
            occurred_at=datetime.now(UTC),
            data={
                "specializations": [original.model_dump(mode="json")],
                "catalog": snapshot.model_dump(mode="json"),
            },
        )
        await sessions.event(owner, admission.run_ref, event)
        before = await sessions.events(owner, admission.run_ref)
        revision = AI_ML_RESEARCH.model_copy(
            update={
                "version": "v0.3",
                "instructions": AI_ML_RESEARCH.instructions
                + " Check correction timestamps explicitly.",
            }
        )
        catalog.register(
            revision,
            SkillApproval(
                reference=revision.reference,
                approved_by="synthetic-platform-review",
                independent_evaluation_refs=("synthetic-independent-review:v0.3",),
            ),
        )
        catalog.activate(revision.reference)
        assert catalog.snapshot((revision.skill_id,)).definitions == (revision,)
        # An approved version switch does not edit an existing run's instruction pin.
        assert catalog.revalidate(snapshot, (original,)) == (AI_ML_RESEARCH,)
        assert await sessions.events(owner, admission.run_ref) == before
        catalog.rollback(original)
        assert catalog.snapshot((original.skill_id,)).definitions == (AI_ML_RESEARCH,)
        catalog.deactivate(original.skill_id)
        with pytest.raises(ValueError, match="disabled"):
            catalog.revalidate(snapshot, (original,))
        assert await sessions.events(owner, admission.run_ref) == before
        catalog.activate(original)
        catalog.deprecate(original)
        with pytest.raises(ValueError, match="deprecated"):
            catalog.revalidate(snapshot, (original,))
        assert await sessions.events(owner, admission.run_ref) == before
        await database.close()

    run(exercise())
