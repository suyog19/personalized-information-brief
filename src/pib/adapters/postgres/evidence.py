from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import Database, owner_scope
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.persistence.models import ConversationEvidence, EvidenceKind, EvidenceMetadata
from pib.runtime.policy import fail


async def append_evidence(
    connection: psycopg.AsyncConnection[dict[str, Any]],
    principal: Principal,
    evidence: ConversationEvidence,
    kind: EvidenceKind,
) -> None:
    if contains_obvious_secret_or_payment_data(evidence.original_expression):
        raise fail(ErrorCategory.INVALID_OPERATION, "EVIDENCE_TECHNICAL_PRIVACY_DENIED")
    await connection.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))",
        (owner_scope(principal),),
    )
    metadata = EvidenceMetadata(
        evidence_ref=evidence.evidence_ref,
        owner_user_id=principal.user_id,
        tenant_id=principal.tenant_id,
        conversation_id=evidence.conversation_id,
        kind=kind,
        immutable=True,
        source_refs=evidence.derived_from_refs,
    )
    body = evidence.model_dump(mode="json")
    meta = metadata.model_dump(mode="json")
    await connection.execute(
        "INSERT INTO pii.evidence "
        "(owner_scope,evidence_ref,conversation_id,body,metadata) "
        "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
        (
            owner_scope(principal),
            evidence.evidence_ref,
            evidence.conversation_id,
            Jsonb(body),
            Jsonb(meta),
        ),
    )
    cursor = await connection.execute(
        "SELECT body,metadata FROM pii.evidence WHERE owner_scope=%s AND evidence_ref=%s",
        (owner_scope(principal), evidence.evidence_ref),
    )
    previous = await cursor.fetchone()
    if previous is None or previous["body"] != body or previous["metadata"] != meta:
        raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "EVIDENCE_IDEMPOTENCY_CONFLICT")


class PostgresConversationRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def append(self, principal: Principal, evidence: ConversationEvidence) -> None:
        evidence = ConversationEvidence.model_validate_json(evidence.model_dump_json())
        async with self.database.transaction() as connection:
            await append_evidence(
                connection,
                principal,
                evidence,
                EvidenceKind.USER_EXPRESSION if evidence.role == "user" else EvidenceKind.ASSISTANT,
            )

    async def get(self, principal: Principal, evidence_ref: str) -> ConversationEvidence | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT body FROM pii.evidence WHERE owner_scope=%s AND evidence_ref=%s",
                (owner_scope(principal), evidence_ref),
            )
            row = await cursor.fetchone()
            return ConversationEvidence.model_validate(row["body"]) if row else None


class PostgresEvidenceMetadata:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def resolve(self, principal: Principal, evidence_ref: str) -> EvidenceMetadata | None:
        async with self.database.transaction() as connection:
            cursor = await connection.execute(
                "SELECT metadata FROM pii.evidence WHERE owner_scope=%s AND evidence_ref=%s",
                (owner_scope(principal), evidence_ref),
            )
            row = await cursor.fetchone()
            if row is None:
                cursor = await connection.execute(
                    "SELECT metadata FROM pii.context_evidence "
                    "WHERE owner_scope=%s AND evidence_ref=%s",
                    (owner_scope(principal), evidence_ref),
                )
                row = await cursor.fetchone()
            return EvidenceMetadata.model_validate(row["metadata"]) if row else None
