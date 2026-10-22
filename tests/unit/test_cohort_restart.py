"""Startup races and content-free failure localization; no external I/O."""

import asyncio
import hashlib
import json
from types import SimpleNamespace

import httpx
import pytest

from tests.local_cohort import test_restart as restart


def test_readiness_retries_only_startup_failures():
    calls = []

    def respond(request):
        calls.append(request.url.path)
        if len(calls) == 1:
            raise httpx.ConnectError("synthetic private text", request=request)
        if len(calls) == 2:
            raise httpx.ConnectTimeout("synthetic private text", request=request)
        return httpx.Response(503 if len(calls) == 3 else 200, json={})

    async def exercise():
        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.MockTransport(respond)
        ) as client:
            assert (await restart.wait_for_runner(client)).status_code == 200

    asyncio.run(exercise())
    assert calls == ["/__test/identity"] * 4


@pytest.mark.parametrize("failure", ["connection", "timeout", "status"])
def test_permanent_unreadiness_has_one_overall_deadline(failure):
    def respond(request):
        if failure == "connection":
            raise httpx.ConnectError("private", request=request)
        if failure == "timeout":
            raise httpx.ReadTimeout("private", request=request)
        return httpx.Response(503)

    async def exercise():
        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.MockTransport(respond)
        ) as client:
            with pytest.raises(TimeoutError):
                await restart.wait_for_runner(client, timeout_seconds=0.02)

    asyncio.run(exercise())


def test_unexpected_readiness_error_is_not_retried():
    calls = []

    def respond(request):
        calls.append(request)
        raise ValueError("private")

    async def exercise():
        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.MockTransport(respond)
        ) as client:
            with pytest.raises(ValueError):
                await restart.wait_for_runner(client)

    asyncio.run(exercise())
    assert len(calls) == 1


@pytest.mark.parametrize(
    "identity",
    [
        {"project": "owned", "app_id": "worker"},
        {"project": "foreign", "app_id": "worker"},
        {"project": "owned", "app_id": "foreign"},
        {"project": "owned", "app_id": "worker", "extra": True},
        "<html>SPA fallback</html>",
    ],
)
def test_owned_identity_is_required_before_persisted_reads(monkeypatch, tmp_path, identity):
    monkeypatch.setenv("PII_TEST_EVIDENCE", str(tmp_path))
    expected = {"project": "owned", "app_id": "worker"}
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(200, json=identity)

    async def exercise():
        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.MockTransport(respond)
        ) as client:
            await restart.require_owned_runner(client, expected)

    if identity == expected:
        asyncio.run(exercise())
    else:
        with pytest.raises(AssertionError):
            asyncio.run(exercise())
    assert len(calls) == 1


@pytest.mark.parametrize(
    "error,category",
    [
        (httpx.ConnectError("private"), "connection"),
        (httpx.ReadTimeout("private"), "timeout"),
        (TimeoutError("private"), "timeout"),
        (AssertionError("private"), "assertion"),
        (ValueError("private"), "other"),
    ],
)
def test_diagnostics_keep_stage_and_category_without_exception_text(
    monkeypatch, tmp_path, error, category
):
    monkeypatch.setenv("PII_TEST_EVIDENCE", str(tmp_path))
    with pytest.raises(type(error)) as raised, restart.stage("readiness"):
        raise error
    assert raised.value is error
    safe = (tmp_path / "timings.jsonl").read_text()
    assert "private" not in safe
    failed = json.loads(safe.splitlines()[-1])
    assert (failed["stage"], failed["outcome"], failed["category"]) == (
        "readiness",
        "failed",
        category,
    )


@pytest.mark.parametrize(
    "failure",
    [
        None,
        "tracking_snapshot",
        "knowledge_snapshot",
        "research_status",
        "tracking_record",
        "dialogue_digest",
        "foreign_owner",
    ],
)
def test_persisted_and_owner_failures_are_localized_and_never_retried(
    monkeypatch, tmp_path, failure
):
    monkeypatch.setenv("PII_TEST_EVIDENCE", str(tmp_path))
    private = "Bearer private-token; postgres://private; private-user-content"
    personas = [{"id": f"fixture-{n}", "token": f"owner-{n}"} for n in range(8)]
    monkeypatch.setattr(restart, "PERSONAS", personas)
    before = {
        "users": {
            p["id"]: {
                "steps": [
                    dict(
                        outcome="PASS",
                        tracking_id="tracking",
                        tracking={"state": "retained"},
                        knowledge={"value": "retained"},
                        research_run="run",
                        research_status="retained",
                        dialogue_sha256=hashlib.sha256(private.encode()).hexdigest(),
                    )
                    for _ in range(8)
                ]
            }
            for p in personas
        }
    }

    class Repository:
        def __init__(self, database):
            pass

        async def get(self, principal, tracking_id):
            return None if failure == "tracking_record" else object()

    class History:
        def __init__(self, database):
            pass

        async def read(self, record):
            return SimpleNamespace(
                model_dump_json=lambda: "changed" if failure == "dialogue_digest" else private
            )

    monkeypatch.setattr(restart, "PostgresTrackingRepository", Repository)
    monkeypatch.setattr(restart, "PostgresConversationHistory", History)
    calls = []

    def respond(request):
        calls.append(request)
        if request.url.path.endswith("/knowledge"):
            value = {"value": "retained"}
            current = "knowledge_snapshot"
        elif "/research/" in request.url.path:
            value = {"status": "retained"}
            current = "research_status"
        elif len(calls) % 4 == 0:
            return httpx.Response(200 if failure == "foreign_owner" else 404)
        else:
            value = {"state": "retained"}
            current = "tracking_snapshot"
        return httpx.Response(
            200, json={k: private for k in value} if current == failure else value
        )

    async def exercise():
        async with httpx.AsyncClient(
            base_url="http://test", transport=httpx.MockTransport(respond)
        ) as client:
            return await restart.verify_persisted_owners(
                client, object(), {"project": "owned"}, before
            )

    if failure:
        with pytest.raises(AssertionError):
            asyncio.run(exercise())
    else:
        assert asyncio.run(exercise()) == [{"persona": p["id"], "result": "PASS"} for p in personas]
    safe = (tmp_path / "timings.jsonl").read_text()
    assert private not in safe and "private-token" not in safe and "postgres://" not in safe
    failures = [r for r in map(json.loads, safe.splitlines()) if r["outcome"] == "failed"]
    assert [r["stage"] for r in failures] == ([failure] if failure else [])
    assert (
        len(calls)
        == {
            "tracking_snapshot": 1,
            "knowledge_snapshot": 2,
            "research_status": 3,
            "tracking_record": 3,
            "dialogue_digest": 3,
            "foreign_owner": 4,
            None: 32,
        }[failure]
    )
