"""Issue 161: real isolated PostgreSQL discovery, scope and pagination witnesses."""

import base64
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.api.product_api import ProductAPI
from pib.application.models import ProductError
from pib.identity.models import Principal
from pib.model.execution_trace import invocation_context, trace
from tests.integration.test_execution_trace_followup import operation, tracking
from tests.integration.test_execution_trace_postgres import diagnostic_admin, fixture
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(not os.getenv("PIB_TEST_POSTGRES_DSN"), reason="isolated TEST PG")


async def seed(cx, owner, need, run_ref, at, *, kind="ATTEMPT_STARTED", status="FAILED"):
    identity = uuid4().hex
    await cx.execute(
        "INSERT INTO pii.llm_trace_invocations(trace_id,owner_scope,principal,runtime_run_ref,"
        "conversation_id,tracking_ref,operation_ref,prompt_version,schema_version) "
        "VALUES(%s,%s,%s,%s,'',%s,%s,'fixture:v1','fixture:v1')",
        (
            identity,
            owner_scope(owner),
            Jsonb(owner.model_dump(mode="json")),
            run_ref,
            need,
            identity,
        ),
    )
    await cx.execute(
        "INSERT INTO pii.llm_trace_events(trace_id,attempt,event,occurred_at) VALUES(%s,1,%s,%s)",
        (identity, Jsonb({"event": kind, "at": at.isoformat(), "status": status}), at),
    )
    return identity


async def title(cx, owner, need, value):
    # Retained, owner/version-bound diagnostic metadata; no presentation generation.
    await cx.execute(
        "UPDATE pii.tracking SET record=record || %s WHERE id=%s AND owner_scope=%s",
        (Jsonb({"canonical_ref": need, "canonical_version": 1}), need, owner_scope(owner)),
    )
    await cx.execute(
        "INSERT INTO pii.intent_presentations(owner_scope,presentation_key,key_metadata,body,"
        "lease_token,lease_until) "
        "VALUES(%s,%s,%s,%s,'fixture',now())",
        (
            owner_scope(owner),
            need,
            Jsonb({"canonical_ref": need, "canonical_version": 1}),
            Jsonb({"representation": {"title": value}}),
        ),
    )


def test_admin_search_intersection_titles_totals_gaps_receipts_and_originals():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        admin = diagnostic_admin(owner)
        need = await tracking(db, owner, invocation.run_id, invocation.conversation_id)
        await operation(db, invocation.run_id)
        async with db.transaction() as cx:
            await title(cx, owner, need.id, "Rare diagnostic title 100%_match")
            await seed(cx, admin, "own-need", "own-run", datetime.now(UTC))
            foreign = Principal(user_id=owner.user_id, tenant_id="different-tenant")
            await seed(cx, foreign, need.id, "foreign-run", datetime.now(UTC))
        with invocation_context(invocation):
            await trace("REQUEST", artifact=b'{"synthetic":"other-owner"}')
        selected = {"user": owner.user_id, "q": "100%_MATCH"}
        listing = await sink.index(admin, selected)
        assert len(listing["items"]) == 1
        event = listing["items"][0]
        assert event["title"] == "Rare diagnostic title 100%_match"
        assert listing["totals"]["provider_attempts"] == 1
        assert len(listing["gaps"]) == 1
        assert listing["financial"]["summary"]["logical_model_operations"] == 1
        assert listing["financial"]["operations"][0]["run_id"] == invocation.run_id
        assert base64.b64decode((await sink.artifact(admin, event["id"]))["base64"]) == (
            b'{"synthetic":"other-owner"}'
        )
        async with db.transaction() as cx:
            audit = await (
                await cx.execute(
                    "SELECT event FROM pii.audit WHERE event->>'event_id'=%s "
                    "AND event->>'event'='llm_trace.read'",
                    (str(event["id"]),),
                )
            ).fetchone()
            assert audit["event"]["actor"] == admin.user_id
        all_records = await sink.index(admin, {"view": "needs"})
        assert {owner.user_id, admin.user_id} <= {c["user_id"] for c in all_records["cards"]}
        assert "foreign-run" not in {
            e["runtime_run_ref"] for e in (await sink.index(admin, {"run": "foreign-run"}))["items"]
        }
        for filters in (
            {"user": admin.user_id, "q": "100%_match"},
            {"user": "unknown-user"},
            {"q": "no such retained title"},
        ):
            empty = await sink.index(admin, filters)
            assert empty["items"] == [] and empty["gaps"] == []
            assert empty["totals"]["provider_attempts"] == 0
            assert empty["financial"]["summary"]["logical_model_operations"] == 0
        assert (await sink.index(admin, {"q": need.id}))["items"][0]["id"] == event["id"]
        assert (await sink.index(admin, {"q": "rare DIAGNOSTIC"}))["items"][0]["id"] == event["id"]
        other = Principal(user_id="other:" + uuid4().hex)
        async with db.transaction() as cx:
            await seed(cx, other, need.id, "same-tenant-other-owner", datetime.now(UTC))
        other_listing = await sink.index(admin, {"user": other.user_id})
        assert len(other_listing["items"]) == 1 and other_listing["items"][0]["title"] is None
        assert (await sink.index(admin, {"user": other.user_id, "q": "100%_match"}))["items"] == []
        # Removed titles cannot be discovered by a stale presentation.
        async with db.transaction() as cx:
            await cx.execute("UPDATE pii.tracking SET removed_at=now() WHERE id=%s", (need.id,))
        assert (await sink.index(admin, {"q": "100%_match"}))["items"] == []
        assert (await sink.artifact(admin, event["id"]))["capture_status"] == "WITHHELD_BY_POLICY"

    run(exercise())


def test_newest_attempts_stable_group_pages_and_search_beyond_first_page():
    async def exercise():
        db, owner, sink, _ = await fixture()
        tenant = "test-tenant:" + uuid4().hex
        admin = Principal(user_id="admin", tenant_id=tenant, roles=("ADMIN",))
        users = [
            Principal(user_id="u1", tenant_id=tenant),
            Principal(user_id="u2", tenant_id=tenant),
        ]
        at = datetime(2026, 1, 1, tzinfo=UTC)
        expected = []
        prefix = uuid4().hex
        async with db.transaction() as cx:
            for i in range(107):
                user = users[i % 2]
                need = f"{prefix}need-{i:03}"
                expected.append((owner_scope(user), need))
                await seed(
                    cx,
                    user,
                    need,
                    f"run-{i}",
                    at,
                    status=["SUCCEEDED", "FAILED", "CANCELLED", "WITHHELD", "INCONCLUSIVE"][i % 5],
                )
            for i, created in [(0, "2025-01-01"), (1, "2026-01-01")]:
                await cx.execute(
                    "INSERT INTO pii.tracking(id,owner_scope,record) VALUES(%s,%s,%s)",
                    (f"{prefix}need-{i:03}", owner_scope(users[i]), Jsonb({"created_at": created})),
                )
            # The older need's newly failed attempt outranks the newer need.
            await seed(cx, users[0], prefix + "need-000", "newly-failed", at + timedelta(days=2))
            await seed(
                cx,
                users[1],
                prefix + "need-001",
                "receipt-reuse",
                at + timedelta(days=20),
                kind="REPLAYED",
            )
            # Later recorded outcome/ingestion must not move an old attempt above it.
            identity = await seed(
                cx, users[1], prefix + "need-001", "old-attempt", at + timedelta(days=1)
            )
            await cx.execute(
                "INSERT INTO pii.llm_trace_events(trace_id,attempt,event,occurred_at) "
                "VALUES(%s,1,%s,%s)",
                (
                    identity,
                    Jsonb({"event": "ACCOUNTED", "at": (at + timedelta(days=9)).isoformat()}),
                    at + timedelta(days=9),
                ),
            )
        first = await sink.index(admin, {"view": "needs"})
        assert len(first["cards"]) == 100 and first["next"]
        assert [c["ref"] for c in first["cards"][:2]] == [prefix + "need-000", prefix + "need-001"]
        statuses = await sink.index(admin, {"view": "events"})
        assert {e["event"].get("status") for e in statuses["items"]} >= {
            "SUCCEEDED",
            "FAILED",
            "CANCELLED",
            "WITHHELD",
            "INCONCLUSIVE",
        }
        second = await sink.index(admin, {"view": "needs", "after": first["next"]})
        assert len(second["cards"]) == 7 and second["next"] is None
        actual = [(c["owner_scope"], c["ref"]) for c in first["cards"] + second["cards"]]
        assert len(set(actual)) == 107
        assert actual[2:] == sorted(
            pair for pair in expected if pair[1] not in {prefix + "need-000", prefix + "need-001"}
        )
        target = second["cards"][-1]["ref"]
        assert (await sink.index(admin, {"view": "needs", "q": target}))["cards"][0][
            "ref"
        ] == target
        target_owner = next(
            u for u in users if owner_scope(u) == second["cards"][-1]["owner_scope"]
        )
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.tracking(id,owner_scope,record) VALUES(%s,%s,'{}')",
                (target, owner_scope(target_owner)),
            )
            await title(cx, target_owner, target, "A title beyond the initial discovery page")
        found = await sink.index(admin, {"view": "needs", "q": "beyond the initial"})
        assert found["cards"][0]["ref"] == target
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            await sink.index(admin, {"view": "needs", "user": "u1", "after": first["next"]})
        journeys = await sink.index(admin, {"view": "journeys", "tracking": prefix + "need-000"})
        assert [c["ref"] for c in journeys["cards"]] == ["newly-failed", "run-0"]
        # Journey pagination also crosses a page with deterministic timestamp ties.
        async with db.transaction() as cx:
            for i in range(103):
                await seed(cx, users[0], "many-journeys", f"journey-{i:03}", at)
            await seed(cx, users[0], "request-fallback", "request-fallback", at, kind="REQUEST")
            await seed(cx, users[0], "event-fallback", "event-fallback", at, kind="REPLAYED")
        query = {"view": "journeys", "tracking": "many-journeys"}
        page = await sink.index(admin, query)
        rest = await sink.index(admin, {**query, "after": page["next"]})
        assert [c["ref"] for c in page["cards"] + rest["cards"]] == [
            f"journey-{i:03}" for i in range(103)
        ]
        for need, basis in [
            ("request-fallback", "FIRST_REQUEST"),
            ("event-fallback", "FIRST_RECORDED_EVENT"),
        ]:
            result = await sink.index(admin, {"view": "needs", "tracking": need})
            assert result["cards"][0]["time_basis"] == basis

    run(exercise())


@pytest.mark.parametrize("invalid", ["user@example.test", "a" * 64, "a b", "\nuser", "x" * 241])
def test_invalid_user_ids_never_fall_back(invalid):
    async def exercise():
        _, owner, sink, _ = await fixture()
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            await sink.index(diagnostic_admin(owner), {"user": invalid})

    run(exercise())


def test_authenticated_api_keeps_user_denial_and_private_responses():
    async def exercise():
        db, owner, sink, invocation = await fixture()
        admin = diagnostic_admin(owner)
        with invocation_context(invocation):
            await trace("RESPONSE", artifact=b"synthetic")
        event = (await sink.index(admin, {"user": owner.user_id}))["items"][0]

        class Authentication:
            async def authenticate(self, token):
                return admin if token == "admin" else Principal(user_id=owner.user_id)

        api = ProductAPI(
            None,
            Authentication(),
            execution_trace=sink,
            administration=PostgresOperatorProviderControls(db),
        )
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            for path in [
                "/api/v1/admin/llm-traces?user=" + owner.user_id,
                f"/api/v1/admin/llm-traces/artifacts/{event['id']}",
            ]:
                response = await client.get(path, headers={"Authorization": "Bearer user"})
                assert response.status_code == 404
            result = await client.get(
                "/api/v1/admin/llm-traces",
                params={"user": owner.user_id, "q": "", "view": "needs"},
                headers={"Authorization": "Bearer admin"},
            )
            assert result.status_code == 200
            assert "no-store" in result.headers["cache-control"]
            invalid = await client.get(
                "/api/v1/admin/llm-traces?user=user%40example.test",
                headers={"Authorization": "Bearer admin"},
            )
            assert invalid.status_code == 400

    run(exercise())


def test_shared_reference_ambiguity_is_detected_across_the_full_event_index():
    async def exercise():
        db, _, sink, _ = await fixture()
        tenant = "collision:" + uuid4().hex
        admin = Principal(user_id="diagnostic-admin", tenant_id=tenant, roles=("ADMIN",))
        first = Principal(user_id="first-owner", tenant_id=tenant)
        second = Principal(user_id="second-owner", tenant_id=tenant)
        ref = "shared:" + uuid4().hex
        at = datetime(2026, 1, 1, tzinfo=UTC)
        async with db.transaction() as cx:
            for i in range(101):
                await seed(cx, first, ref, "first-run", at + timedelta(seconds=i))
            await seed(cx, second, ref, "second-run", at + timedelta(days=1))
        combined = await sink.index(admin, {"tracking": ref})
        assert len(combined["items"]) == 100 and combined["next"]
        assert {e["runtime_run_ref"] for e in combined["items"]} == {"first-run"}
        assert combined["ambiguous_owner"] is True
        for user, expected in [(first, "first-run"), (second, "second-run")]:
            selected = await sink.index(admin, {"tracking": ref, "user": user.user_id})
            assert selected["ambiguous_owner"] is False
            assert {e["runtime_run_ref"] for e in selected["items"]} == {expected}
        cards = await sink.index(admin, {"tracking": ref, "view": "needs"})
        assert {c["user_id"] for c in cards["cards"]} == {first.user_id, second.user_id}

    run(exercise())
