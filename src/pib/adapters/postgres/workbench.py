"""Bounded public dialogue projection from retained PII records, not model traces."""

from pib.adapters.postgres.database import Database, owner_scope
from pib.application.models import TrackingRecord
from pib.application.workbench import ConversationHistory, ConversationTurn
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data


class PostgresConversationHistory:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def read(self, record: TrackingRecord) -> ConversationHistory:
        principal = record.start.principal
        scope = owner_scope(principal)
        conversation = str(record.start.input["conversation_id"])
        limitations = [
            "Historical choice controls and clarification timestamps were not recorded. "
            "Submitted choices are shown using the exact persisted response text.",
            "Only retained, timestamped user evidence and its answered clarifications are shown. "
            "Missing, expired, oversized or unsubmitted turns are not reconstructed.",
        ]
        async with self.database.transaction() as cx:
            # Link each question only to its actual accepted response evidence.
            # Do not read operation payloads, working state or context candidates.
            rows = await (
                await cx.execute(
                    "SELECT e.evidence_ref,e.body->>'original_expression' AS text,e.created_at, "
                    "i.interaction_ref,i.record->'request'->'payload'->>'question' AS question "
                    "FROM pii.evidence e "
                    "LEFT JOIN pii.interactions i ON "
                    "i.record->>'response_evidence_ref'=e.evidence_ref "
                    "AND EXISTS(SELECT 1 FROM pii.runs r WHERE r.run_id=i.run_id "
                    "AND r.owner_scope=e.owner_scope AND r.conversation_id=e.conversation_id "
                    "AND r.record->>'agent_definition'=%s "
                    "AND r.created_at>now()-interval '30 days' "
                    "AND NOT EXISTS(SELECT 1 FROM pii.retention_run_revocations d "
                    "WHERE d.owner_scope=r.owner_scope AND d.run_id=r.run_id)) "
                    "WHERE e.owner_scope=%s AND e.conversation_id=%s "
                    "AND e.body->>'role'='user' AND e.created_at IS NOT NULL "
                    "AND octet_length(e.body->>'original_expression')<=32768 "
                    "AND e.created_at>now()-interval '30 days' "
                    "AND e.created_at<=(SELECT updated_at FROM pii.runs "
                    "WHERE run_id=%s AND owner_scope=%s) "
                    "AND NOT EXISTS(SELECT 1 FROM pii.evidence_revocations d "
                    "WHERE d.owner_scope=e.owner_scope AND d.evidence_ref=e.evidence_ref) "
                    "ORDER BY e.created_at,e.evidence_ref LIMIT 201",
                    (
                        record.start.agent_definition,
                        scope,
                        conversation,
                        record.start.agent_run_id,
                        scope,
                    ),
                )
            ).fetchall()
        turns = []
        if len(rows) > 200:
            limitations.append("History exceeds the 200 retained user-turn display limit.")
        if len({row["created_at"] for row in rows}) != len(rows):
            limitations.append(
                "Some user turns share a timestamp; their relative order is unknown."
            )
        for row in rows[:200]:
            if not row["text"] or contains_obvious_secret_or_payment_data(row["text"]):
                limitations.append("A turn was withheld by the technical privacy policy.")
                continue
            if row["question"]:
                if len(row["question"].encode("utf-8")) > 32768:
                    limitations.append("An oversized clarification was omitted.")
                elif contains_obvious_secret_or_payment_data(row["question"]):
                    limitations.append(
                        "A clarification was withheld by the technical privacy policy."
                    )
                else:
                    turns.append(
                        ConversationTurn(
                            role="assistant",
                            text=row["question"],
                            evidence_ref=row["interaction_ref"],
                        )
                    )
            turns.append(
                ConversationTurn(
                    role="user",
                    text=row["text"],
                    evidence_ref=row["evidence_ref"],
                    recorded_at=row["created_at"],
                )
            )
        return ConversationHistory(
            status="PARTIAL" if turns else "UNAVAILABLE",
            turns=tuple(turns),
            limitations=tuple(dict.fromkeys(limitations)),
        )
