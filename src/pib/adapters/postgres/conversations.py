"""Pilot owner-private threads. No model, learning, research or canonical writes."""

from typing import Any

from psycopg.types.json import Jsonb

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.research import Connection
from pib.adapters.postgres.trace_erasure import erase_owner_traces
from pib.application.models import ProductError
from pib.core.conversation import ContextManifest, ConversationCompletion, ConversationFence
from pib.identity.models import Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.persistence.conversations import (
    PILOT_HISTORY_POLICY,
    ConversationThread,
    ConversationTurn,
)
from pib.runtime.models import StartRequest
from pib.runtime.policy import fingerprint


def thread(row: dict[str, Any]) -> ConversationThread:
    return ConversationThread(
        thread_ref=row["thread_ref"],
        fence=ConversationFence.model_validate(row["fence"]),
        state=row["state"],
        revision=row["revision"],
        policy_ref=row["policy_ref"],
        created_at=row["created_at"],
        expires_at=row["expires_at"],
    )


def turn(row: dict[str, Any]) -> ConversationTurn:
    return ConversationTurn(
        turn_ref=row["turn_ref"],
        submission_key=row["request_key"],
        thread_ref=row["thread_ref"],
        expression=row["expression"],
        admitted_at=row["admitted_at"],
        state=row["state"],
        response_code=row["response_code"],
    )


class PostgresConversations:
    def __init__(self, database: Database) -> None:
        self.database = database

    async def _parent(
        self,
        cx: Connection,
        scope: str,
        tracking_ref: str,
        brief_ref: str,
    ) -> dict[str, Any]:
        await cx.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope + ":retention",)
        )
        parent = await (
            await cx.execute(
                "SELECT record FROM pii.tracking WHERE owner_scope=%s AND id=%s "
                "AND removed_at IS NULL FOR UPDATE",
                (scope, tracking_ref),
            )
        ).fetchone()
        brief = await (
            await cx.execute(
                "SELECT body,expires_at,clock_timestamp() AS now FROM pii.final_briefs b "
                "WHERE owner_scope=%s AND tracking_ref=%s AND brief_ref=%s "
                "AND expires_at>clock_timestamp() AND NOT EXISTS "
                "(SELECT 1 FROM pii.final_brief_revocations r WHERE r.owner_scope=b.owner_scope "
                "AND r.brief_ref=b.brief_ref)",
                (scope, tracking_ref, brief_ref),
            )
        ).fetchone()
        if not parent or not brief:
            raise ProductError("NOT_FOUND")
        return {
            "record": parent["record"],
            "brief": brief["body"],
            "expires_at": brief["expires_at"],
            "now": brief["now"],
        }

    async def _locked(
        self,
        cx: Connection,
        scope: str,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
    ) -> dict[str, Any]:
        parent = await self._parent(cx, scope, tracking_ref, brief_ref)
        row = await (
            await cx.execute(
                "SELECT * FROM pii.conversation_threads WHERE owner_scope=%s AND tracking_ref=%s "
                "AND brief_ref=%s AND thread_ref=%s AND state<>'UNAVAILABLE' "
                "AND expires_at>clock_timestamp() FOR UPDATE",
                (scope, tracking_ref, brief_ref, thread_ref),
            )
        ).fetchone()
        if row is None:
            raise ProductError("NOT_FOUND")
        fence = ConversationFence.model_validate(row["fence"])
        current = parent["record"]
        if (current["canonical_ref"], current["canonical_version"], current["edit_token"]) != (
            fence.current_intent.canonical_ref,
            fence.current_intent.canonical_version,
            fence.edit_token,
        ):
            raise ProductError("NOT_FOUND")
        return row

    async def create(
        self,
        principal: Principal,
        fence: ConversationFence,
        key: str,
    ) -> ConversationThread:
        scope = owner_scope(principal)
        if fence.owner_scope != scope or not key or len(key) > 128:
            raise ProductError("INVALID_REQUEST")
        async with self.database.transaction() as cx:
            parent = await self._parent(cx, scope, fence.tracking_ref, fence.brief_ref)
            current, historical = parent["record"], parent["brief"]["intent"]
            if (
                current["state"] != "saved"
                or current["edit_token"] != fence.edit_token
                or historical != fence.parent_intent.model_dump(mode="json")
                or (current["canonical_ref"], current["canonical_version"])
                != (fence.current_intent.canonical_ref, fence.current_intent.canonical_version)
            ):
                raise ProductError("CONFLICT")
            digest = fingerprint(fence.model_dump(mode="json"))
            prior = await (
                await cx.execute(
                    "SELECT * FROM pii.conversation_threads "
                    "WHERE owner_scope=%s AND tracking_ref=%s "
                    "AND brief_ref=%s AND request_key=%s",
                    (scope, fence.tracking_ref, fence.brief_ref, key),
                )
            ).fetchone()
            if prior:
                if prior["request_fingerprint"] != digest:
                    raise ProductError("CONFLICT")
                if prior["state"] == "UNAVAILABLE" or prior["expires_at"] <= parent["now"]:
                    raise ProductError("NOT_FOUND")
                return thread(prior)
            identity = "cvt_" + fingerprint([scope, fence.tracking_ref, fence.brief_ref, key])[:32]
            row = await (
                await cx.execute(
                    "INSERT INTO pii.conversation_threads(owner_scope,thread_ref,tracking_ref,"
                    "brief_ref,request_key,request_fingerprint,fence,state,policy_ref,created_at,"
                    "expires_at) VALUES(%s,%s,%s,%s,%s,%s,%s,'ACTIVE',%s,%s,"
                    "least(%s,%s::timestamptz+interval '30 days')) RETURNING *",
                    (
                        scope,
                        identity,
                        fence.tracking_ref,
                        fence.brief_ref,
                        key,
                        digest,
                        Jsonb(fence.model_dump(mode="json")),
                        PILOT_HISTORY_POLICY,
                        parent["now"],
                        parent["expires_at"],
                        parent["now"],
                    ),
                )
            ).fetchone()
            assert row is not None
            return thread(row)

    async def read(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
    ) -> tuple[ConversationThread, tuple[ConversationTurn, ...]]:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            row = await self._locked(cx, scope, tracking_ref, brief_ref, thread_ref)
            values = await (
                await cx.execute(
                    "SELECT t.*,e.expression,coalesce(x.state,t.state) AS state "
                    "FROM pii.conversation_turns t "
                    "JOIN pii.conversation_expressions e USING(owner_scope,turn_ref) "
                    "LEFT JOIN pii.conversation_executions x USING(owner_scope,turn_ref) "
                    "WHERE t.owner_scope=%s AND t.thread_ref=%s ORDER BY t.revision LIMIT 80",
                    (scope, thread_ref),
                )
            ).fetchall()
            return thread(row), tuple(turn(value) for value in values)

    async def append(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
        key: str,
        expected_revision: int,
        expression: str,
        *,
        request: StartRequest | None = None,
        mode: str = "QUESTION",
        historical_authorized: bool = False,
    ) -> ConversationTurn:
        if (
            not expression.strip()
            or len(expression) > 8000
            or not key
            or len(key) > 128
            or contains_obvious_secret_or_payment_data(expression)
        ):
            raise ProductError("INVALID_REQUEST")
        scope = owner_scope(principal)
        digest = fingerprint(
            [expression, expected_revision]
            + ([request.model_dump(mode="json"), mode, historical_authorized] if request else [])
        )
        async with self.database.transaction() as cx:
            await PostgresCapabilities.in_transaction(cx, fence=True)
            row = await self._locked(cx, scope, tracking_ref, brief_ref, thread_ref)
            old = await (
                await cx.execute(
                    "SELECT t.*,e.expression FROM pii.conversation_turns t "
                    "JOIN pii.conversation_expressions e USING(owner_scope,turn_ref) "
                    "WHERE t.owner_scope=%s AND t.thread_ref=%s AND t.request_key=%s",
                    (scope, thread_ref, key),
                )
            ).fetchone()
            if old:
                if old["request_fingerprint"] != digest:
                    raise ProductError("CONFLICT")
                return turn(old)
            if row["state"] != "ACTIVE" or row["revision"] != expected_revision:
                raise ProductError("CONFLICT")
            if request is not None:
                if (
                    request.principal != principal
                    or request.agent_definition != "conversation-intelligence-v0.1"
                    or request.input.get("thread_ref") != thread_ref
                    or request.input.get("turn_ref")
                    != "ctn_" + fingerprint([scope, thread_ref, key])[:32]
                ):
                    raise ProductError("INVALID_REQUEST")
                active = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.conversation_executions WHERE owner_scope=%s "
                        "AND thread_ref=%s AND state IN ('ADMITTED','RUNNING')",
                        (scope, thread_ref),
                    )
                ).fetchone()
                if active:
                    raise ProductError("CONFLICT")
            count = await (
                await cx.execute(
                    "SELECT count(*) AS total FROM pii.conversation_turns "
                    "WHERE owner_scope=%s AND thread_ref=%s",
                    (scope, thread_ref),
                )
            ).fetchone()
            if not count or count["total"] >= 80:
                raise ProductError("UNAVAILABLE")
            identity = "ctn_" + fingerprint([scope, thread_ref, key])[:32]
            # No execution configuration is admitted in this foundation. Fixed truthful
            # failure is durable, never a synthetic semantic answer or owner receipt.
            value = await (
                await cx.execute(
                    "INSERT INTO pii.conversation_turns("
                    "owner_scope,thread_ref,turn_ref,request_key,"
                    "request_fingerprint,revision,state,response_code) "
                    "VALUES(%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                    (
                        scope,
                        thread_ref,
                        identity,
                        key,
                        digest,
                        expected_revision + 1,
                        "ADMITTED" if request else "FAILED",
                        "RECONCILIATION_REQUIRED" if request else "UNAVAILABLE",
                    ),
                )
            ).fetchone()
            await cx.execute(
                "INSERT INTO pii.conversation_expressions VALUES(%s,%s,%s)",
                (scope, identity, expression),
            )
            if request is not None:
                await cx.execute(
                    "INSERT INTO pii.conversation_executions VALUES(%s,%s,%s,%s,%s,%s,"
                    "'ADMITTED',%s,%s,%s)",
                    (
                        scope,
                        thread_ref,
                        identity,
                        request.agent_run_id,
                        Jsonb(request.model_dump(mode="json")),
                        digest,
                        mode,
                        historical_authorized,
                        row["expires_at"],
                    ),
                )
            if request is not None and mode == "FEEDBACK":
                from pib.adapters.postgres.attention import PostgresAttentionRepository
                from pib.core.attention import AttentionFeedback
                from pib.persistence.research_execution import utc_now

                await PostgresAttentionRepository.capture_feedback(
                    cx,
                    principal,
                    AttentionFeedback(
                        feedback_ref="atf_" + fingerprint([scope, identity])[:32],
                        brief_ref=brief_ref,
                        kind="USEFULNESS",
                        expression=expression,
                        recorded_at=utc_now(),
                    ),
                )
                await cx.execute(
                    "INSERT INTO pii.conversation_feedback_bindings VALUES(%s,%s,%s)",
                    (scope, identity, "atf_" + fingerprint([scope, identity])[:32]),
                )
            await cx.execute(
                "UPDATE pii.conversation_threads SET revision=revision+1 "
                "WHERE owner_scope=%s AND thread_ref=%s",
                (scope, thread_ref),
            )
            assert value is not None
            return turn({**value, "expression": expression})

    async def list_threads(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
    ) -> tuple[ConversationThread, ...]:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            await self._parent(cx, scope, tracking_ref, brief_ref)
            rows = await (
                await cx.execute(
                    "SELECT * FROM pii.conversation_threads WHERE owner_scope=%s "
                    "AND tracking_ref=%s AND brief_ref=%s AND state<>'UNAVAILABLE' "
                    "AND expires_at>clock_timestamp() ORDER BY created_at DESC LIMIT 20",
                    (scope, tracking_ref, brief_ref),
                )
            ).fetchall()
        return tuple(thread(row) for row in rows)

    async def execution(self, principal: Principal, turn_ref: str) -> dict[str, Any]:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            association = await (
                await cx.execute(
                    "SELECT c.tracking_ref,c.brief_ref,c.thread_ref FROM "
                    "pii.conversation_threads c "
                    "JOIN pii.conversation_executions e USING(owner_scope,thread_ref) "
                    "WHERE e.owner_scope=%s AND e.turn_ref=%s",
                    (scope, turn_ref),
                )
            ).fetchone()
            if association is None:
                raise ProductError("NOT_FOUND")
            await self._locked(cx, scope, **association)
            row = await (
                await cx.execute(
                    "SELECT e.*,x.expression FROM pii.conversation_executions e "
                    "JOIN pii.conversation_expressions x USING(owner_scope,turn_ref) "
                    "WHERE e.owner_scope=%s AND e.turn_ref=%s "
                    "AND pii.conversation_execution_live(e.owner_scope,e.run_ref)",
                    (scope, turn_ref),
                )
            ).fetchone()
            if row is None:
                raise ProductError("NOT_FOUND")
            return row

    async def artifact(
        self,
        principal: Principal,
        turn_ref: str,
        kind: str,
    ) -> dict[str, Any] | None:
        await self.execution(principal, turn_ref)
        async with self.database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT a.body FROM pii.conversation_artifacts a "
                    "JOIN pii.conversation_executions e USING(owner_scope,turn_ref) "
                    "WHERE a.owner_scope=%s AND a.turn_ref=%s AND a.kind=%s "
                    "AND a.expires_at>clock_timestamp() "
                    "AND pii.conversation_execution_live(e.owner_scope,e.run_ref)",
                    (owner_scope(principal), turn_ref, kind),
                )
            ).fetchone()
        return row["body"] if row else None

    async def store_artifact(
        self,
        principal: Principal,
        turn_ref: str,
        kind: str,
        body: dict[str, Any],
        manifest: ContextManifest,
    ) -> None:
        scope = owner_scope(principal)
        if manifest.turn_ref != turn_ref or manifest.fence.owner_scope != scope:
            raise ProductError("INVALID_REQUEST")
        if kind == "RESPONSE":
            value = ConversationCompletion.model_validate(body)
            if value.manifest != manifest:
                raise ProductError("INVALID_REQUEST")
        async with self.database.transaction() as cx:
            await self._locked(
                cx,
                scope,
                manifest.fence.tracking_ref,
                manifest.fence.brief_ref,
                manifest.thread_ref,
            )
            live = await (
                await cx.execute(
                    "SELECT pii.conversation_execution_live(owner_scope,run_ref) AS live "
                    "FROM pii.conversation_executions WHERE owner_scope=%s AND turn_ref=%s",
                    (scope, turn_ref),
                )
            ).fetchone()
            if not live or not live["live"]:
                raise ProductError("NOT_FOUND")
            old = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.conversation_artifacts WHERE owner_scope=%s "
                    "AND turn_ref=%s AND kind=%s",
                    (scope, turn_ref, kind),
                )
            ).fetchone()
            digest = fingerprint(body)
            if old:
                if old["fingerprint"] != digest:
                    raise ProductError("CONFLICT")
                return
            await cx.execute(
                "INSERT INTO pii.conversation_artifacts VALUES(%s,%s,%s,%s,%s,%s)",
                (scope, turn_ref, kind, digest, Jsonb(body), manifest.deadline),
            )

    async def invalidate_response(self, principal: Principal, turn_ref: str) -> None:
        async with self.database.transaction() as cx:
            scope = owner_scope(principal)
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope + ":retention",)
            )
            await cx.execute(
                "INSERT INTO pii.conversation_invalidations(owner_scope,turn_ref,reason_code) "
                "SELECT owner_scope,turn_ref,'CONTEXT_UNAVAILABLE' FROM "
                "pii.conversation_executions "
                "WHERE owner_scope=%s AND turn_ref=%s ON CONFLICT DO NOTHING",
                (scope, turn_ref),
            )

    async def set_state(self, principal: Principal, turn_ref: str, state: str) -> None:
        # Cancellation is also allowed when context is no longer readable. No content
        # is returned, and ownership is still derived from authenticated attribution.
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            await cx.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (scope + ":retention",)
            )
            await cx.execute(
                "UPDATE pii.conversation_executions SET state=%s WHERE owner_scope=%s "
                "AND turn_ref=%s AND state IN ('ADMITTED','RUNNING','WAITING_FOR_USER')",
                (state, scope, turn_ref),
            )

    async def close(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
        expected_revision: int,
    ) -> None:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            row = await self._locked(cx, scope, tracking_ref, brief_ref, thread_ref)
            if row["revision"] != expected_revision:
                raise ProductError("CONFLICT")
            if row["state"] == "ACTIVE":
                await cx.execute(
                    "UPDATE pii.conversation_threads SET state='CLOSED',revision=revision+1 "
                    "WHERE owner_scope=%s AND thread_ref=%s",
                    (scope, thread_ref),
                )

    async def remove(
        self,
        principal: Principal,
        tracking_ref: str,
        brief_ref: str,
        thread_ref: str,
        expected_revision: int,
    ) -> None:
        scope = owner_scope(principal)
        async with self.database.transaction() as cx:
            row = await self._locked(cx, scope, tracking_ref, brief_ref, thread_ref)
            if row["revision"] != expected_revision:
                raise ProductError("CONFLICT")
            await erase_owner_traces(cx, scope)
            await cx.execute(
                "UPDATE pii.conversation_threads SET "
                "state='UNAVAILABLE',revision=revision+1,erased_at=clock_timestamp() "
                "WHERE owner_scope=%s AND thread_ref=%s",
                (scope, thread_ref),
            )
