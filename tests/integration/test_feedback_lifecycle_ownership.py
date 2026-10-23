"""Fixture proposals cannot mutate two live C2 plans or protected C4 obligations."""

import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from psycopg import sql

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.fulfilment import PostgresMonitoring
from pib.application.fulfilment import MonitoringSchedule
from pib.bootstrap.feedback_learning import FeedbackEffectLedger
from pib.core.feedback import FeedbackReview, ReviewedFeedback
from tests.integration.test_attention import FixtureModel, evaluate, prepared
from tests.integration.test_feedback_learning import LearningWire, captured, runtime_for
from tests.integration.test_recurring_fulfilment import save_fixture_plan
from tests.integration.test_research_storage import run
from tests.unit.test_feedback_adaptation import interpretation
from tests.unit.test_fulfilment import recurrence

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"),
    reason="disposable PostgreSQL required",
)


def test_feedback_lifecycle_proposals_preserve_two_plans_occurrences_and_required_communications():
    async def exercise():
        db, owner, _, original, attention, sources, _ = await captured()
        monitored = []
        for index in range(2):
            parts = await prepared(principal=owner)
            record = parts[0][4]
            need = parts[7].model_copy(update={"communication": "REQUIRED", "permitted": False})
            await evaluate(parts, FixtureModel("BLOCK", "BLOCKED"), "protected-" + str(index), need)
            _, pending, _ = await parts[5].history(owner, (record.id,))
            assert len(pending) == 1 and pending[0].state == "BLOCKED"
            now = datetime.now(UTC)
            cadence = recurrence(
                kind="INTERVAL",
                interval_minutes=60,
                local_hour=None,
                local_minute=None,
                weekdays=[],
                starts_at=now - timedelta(hours=2),
            )
            repository = PostgresMonitoring(db)
            schedule = MonitoringSchedule(
                schedule_ref="sch_" + uuid4().hex,
                tracking_ref=record.id,
                edit_token=record.edit_token,
                canonical_ref=record.canonical_ref,
                canonical_version=record.canonical_version,
                status="ACTIVE",
                reason="Unpaid accepted fixture",
                recurrence=cadence,
                next_due=cadence.starts_at,
                created_at=now,
            )
            schedule = await save_fixture_plan(repository, owner, schedule)
            occurrence = await repository.due(owner, schedule, now)
            assert occurrence["occurrence_ref"]
            monitored.append(record.id)
        model = LearningWire()
        _, learning = await runtime_for(db, sources, model)
        ledger = FeedbackEffectLedger(learning)

        async def protected_state():
            result = {}
            async with db.transaction() as cx:
                for table in (
                    "tracking",
                    "canonical_heads",
                    "canonical_versions",
                    "fulfilment_plans",
                    "fulfilment_schedules",
                    "fulfilment_occurrences",
                    "fulfilment_transitions",
                    "attention_transitions",
                    "final_briefs",
                ):
                    result[table] = await (
                        await cx.execute(
                            sql.SQL(
                                "SELECT to_jsonb(t) AS body FROM pii.{} t WHERE owner_scope=%s "
                                "ORDER BY to_jsonb(t)::text"
                            ).format(sql.Identifier(table)),
                            (owner_scope(owner),),
                        )
                    ).fetchall()
            return result

        before = await protected_state()
        for expression, kinds in (
            ("This one is too long.", ("PRESENTATION",)),
            ("Too frequent.", ("CLARIFICATION",)),
            ("Change these reports to monthly.", ("SCHEDULE_REVISION",)),
            ("Pause only alerts; keep monitoring.", ("COMMUNICATION",)),
            ("Pause monitoring.", ("SCHEDULE_REVISION",)),
            ("Cancel this tracked need.", ("INTENT_REVISION",)),
            ("Pause that one, whichever it was.", ("CLARIFICATION",)),
        ):
            feedback = original.model_copy(
                update={
                    "feedback_ref": "atf_" + uuid4().hex,
                    "expression": expression,
                    "recorded_at": datetime.now(UTC),
                }
            )
            await attention.feedback(owner, feedback)
            proposed = ReviewedFeedback(
                feedback=feedback,
                interpretation=interpretation(kinds),
                review=FeedbackReview(verdict="ACCEPT", input_fingerprint="0" * 64, objections=()),
            )
            proposed = proposed.model_copy(
                update={
                    "review": proposed.review.model_copy(
                        update={"input_fingerprint": proposed.digest()},
                    )
                }
            )
            await ledger.capture(owner, proposed)
            first = await ledger.reconcile(owner, feedback.feedback_ref)
            assert first[0].status == (
                "CLARIFICATION_REQUIRED" if kinds == ("CLARIFICATION",) else "UNSUPPORTED"
            )
            assert await ledger.reconcile(owner, feedback.feedback_ref) == first
            assert await protected_state() == before
        assert len(monitored) == 2 and not model.calls

    run(exercise())
