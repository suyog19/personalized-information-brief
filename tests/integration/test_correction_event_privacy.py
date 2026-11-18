"""Real event persistence keeps safe metadata and rejects unsafe content."""

import os
from datetime import UTC, datetime

import pytest

from pib.bootstrap.research_execution import timeline_data
from pib.core.errors import PortError
from pib.persistence.research_execution import ResearchEvent
from pib.runtime.feasibility import RemainingSequence
from tests.integration.test_personalized_correction_sequence import fixture, run
from tests.unit.test_correction_event_privacy import generated_resource_digest

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


def test_typed_resource_event_persists_and_neither_privacy_boundary_can_be_bypassed():
    async def exercise():
        _, research, service, owner, launch, _ = await fixture()
        digest = generated_resource_digest()
        envelope = RemainingSequence(
            scope_fingerprint=digest,
            plan_fingerprint=digest,
            funding_fingerprint=digest,
            operation_ref="synthetic-correction-admission",
            tail_tokens=456960,
            tail_cost_usd=1.2416,
            tail_model_calls=8,
        )
        data = {
            "privacy_contract": "research-correction-privacy-v0.1",
            "envelope": envelope.model_dump(mode="json"),
            "capacity_policy_ref": digest,
        }
        event = ResearchEvent(
            event_ref="synthetic-resource-event",
            actor="application",
            kind="research.correction.admission",
            summary="Synthetic resource metadata persistence control.",
            occurred_at=datetime.now(UTC),
            data=timeline_data(data),
        )
        stored = await research.sessions.event(owner, launch.admission.run_ref, event)
        assert stored.data == data
        before = await research.sessions.events(owner, launch.admission.run_ref)
        for value in ("4111 1111 1111 1111", "password=synthetic-test-only", digest):
            unsafe = {**data, "nested": {"summary": value}}
            with pytest.raises(PortError, match="RESEARCH_EVENT_PRIVACY_DENIED"):
                timeline_data(unsafe)
            # The persistence guard also rejects it if a caller omits projection.
            with pytest.raises(PortError, match="RESEARCH_EVENT_PRIVACY_DENIED"):
                await research.sessions.event(
                    owner, launch.admission.run_ref, event.model_copy(update={"data": unsafe})
                )
        assert await research.sessions.events(owner, launch.admission.run_ref) == before
        current = await service.repository.get(owner, launch.start.agent_run_id)
        assert current.snapshot.usage.model_calls == 0
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref)
        ).operation_count == 0

    run(exercise())
