from pib.adapters.postgres.database import Database, owner_scope
from pib.core.errors import ErrorCategory
from pib.identity.models import Principal
from pib.memory.models import ContextEvidence, ContextKind, ContextRequest, ContextResult
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.persistence.models import ConversationEvidence, EvidenceMetadata
from pib.runtime.policy import fail


class PostgresMemory:
    """Bounded retrieval of supplied immutable refs, with enforced owner/scope."""

    def __init__(self, database: Database, conversation_id: str) -> None:
        self.database = database
        self.conversation_id = conversation_id

    async def lookup(self, principal: Principal, request: ContextRequest) -> ContextResult:
        evidence: list[ContextEvidence] = []
        async with self.database.transaction() as connection:
            for ref in request.candidate_refs[: request.max_items + 1]:
                if request.kind != ContextKind.CONVERSATION:
                    cursor = await connection.execute(
                        "SELECT body,metadata FROM pii.context_evidence "
                        "WHERE owner_scope=%s AND evidence_ref=%s AND kind=%s",
                        (owner_scope(principal), ref, request.kind),
                    )
                    row = await cursor.fetchone()
                    if row is None:
                        continue
                    metadata = EvidenceMetadata.model_validate(row["metadata"])
                    if metadata.conversation_id not in (None, self.conversation_id):
                        raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONTEXT_CONVERSATION_SCOPE")
                    evidence.append(ContextEvidence.model_validate(row["body"]))
                    continue
                cursor = await connection.execute(
                    "SELECT body,metadata,conversation_id FROM pii.evidence "
                    "WHERE owner_scope=%s AND evidence_ref=%s",
                    (owner_scope(principal), ref),
                )
                row = await cursor.fetchone()
                if row is None:
                    continue
                if row["conversation_id"] != self.conversation_id:
                    raise fail(ErrorCategory.AUTHORIZATION_DENIED, "CONTEXT_CONVERSATION_SCOPE")
                metadata = EvidenceMetadata.model_validate(row["metadata"])
                body = ConversationEvidence.model_validate(row["body"])
                if request.kind == ContextKind.CONVERSATION:
                    evidence.append(
                        ContextEvidence(
                            evidence_ref=ref,
                            kind=request.kind,
                            original_expression=body.original_expression,
                            inferred=False,
                            source_refs=metadata.source_refs,
                            conversation_role="user" if body.role == "user" else "assistant",
                        )
                    )
                else:
                    raise fail(ErrorCategory.INVALID_OPERATION, "CONTEXT_KIND_UNSUPPORTED")
        return ContextResult(
            evidence=tuple(evidence[: request.max_items]),
            truncated=len(evidence) > request.max_items,
        )

    async def append_context(
        self,
        principal: Principal,
        evidence: ContextEvidence,
        metadata: EvidenceMetadata,
    ) -> None:
        """Trusted ingestion only; this is not exposed as user assertion authority."""
        from psycopg.types.json import Jsonb

        from pib.persistence.models import EvidenceKind

        if contains_obvious_secret_or_payment_data(evidence.original_expression):
            raise fail(ErrorCategory.INVALID_OPERATION, "CONTEXT_TECHNICAL_PRIVACY_DENIED")

        if (
            evidence.kind == ContextKind.CONVERSATION
            or metadata.evidence_ref != evidence.evidence_ref
            or metadata.owner_user_id != principal.user_id
            or metadata.tenant_id != principal.tenant_id
            or not metadata.immutable
            or metadata.source_refs != evidence.source_refs
            or metadata.kind
            != (
                EvidenceKind.INFERRED_CONTEXT
                if evidence.inferred
                else EvidenceKind.EXPLICIT_CONTEXT
            )
        ):
            raise fail(ErrorCategory.INVALID_OPERATION, "INVALID_CONTEXT_METADATA")
        async with self.database.transaction() as connection:
            body, meta = evidence.model_dump(mode="json"), metadata.model_dump(mode="json")
            await connection.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s||':retention',0))",
                (owner_scope(principal),),
            )
            await connection.execute(
                "INSERT INTO pii.context_evidence(owner_scope,evidence_ref,kind,body,metadata) "
                "VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                (
                    owner_scope(principal),
                    evidence.evidence_ref,
                    evidence.kind,
                    Jsonb(body),
                    Jsonb(meta),
                ),
            )
            cursor = await connection.execute(
                "SELECT body,metadata FROM pii.context_evidence "
                "WHERE owner_scope=%s AND evidence_ref=%s",
                (owner_scope(principal), evidence.evidence_ref),
            )
            row = await cursor.fetchone()
            if row is None or row["body"] != body or row["metadata"] != meta:
                raise fail(ErrorCategory.CONCURRENCY_CONFLICT, "CONTEXT_IDEMPOTENCY_CONFLICT")
