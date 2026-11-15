"""Frozen import admission and command boundaries; no model judgments."""

import hashlib
import json
from importlib.resources import files

import pytest

from pib.bootstrap.demo_users import FixtureTaskScope, ReviewedDemoUsers, profiles
from pib.demo_fixtures.users import FIXTURE_SHA256, load_fixture
from pib.identity.models import Principal


def test_reviewed_fixture_exact_bytes_controls_and_independent_incarnations():
    fixture = load_fixture()
    assert FIXTURE_SHA256 == "12b80cd688bfa1e12bc2afc6285179a8f8b74a2a56c5b88ae3a1dcc70165ce87"
    assert len(fixture.users) == 10
    assert sum(len(u.statements) for u in fixture.users) == 45
    assert fixture.users[-1].narratives(1) == ()
    for i, user in enumerate(fixture.users, 1):
        assert user.email == f"user{i}@demo.test"
        assert not user.learning_enabled
        assert user.personalization_enabled == (i < 10)
        assert not ({n.id for n in user.narratives(1)} & {n.id for n in user.narratives(2)})
        assert all(n.basis == "EXPLICIT" and not n.evidence_refs for n in user.narratives(1))


@pytest.mark.parametrize(
    "mutation", ["missing_hash", "prose", "email", "duplicate", "controls", "id"]
)
def test_unapproved_bytes_rejected_even_when_valid_json(mutation):
    value = json.loads(files("pib.demo_fixtures").joinpath("users-v1.json").read_bytes())
    if mutation == "missing_hash":
        content = b""
    else:
        if mutation == "prose":
            value["users"][0]["statements"][0]["prose"] = "I expect a favourable research result."
        elif mutation == "email":
            value["users"][0]["email"] = "actual@example.com"
        elif mutation == "duplicate":
            value["users"][1]["email"] = value["users"][0]["email"]
        elif mutation == "controls":
            value["users"][0]["learning_enabled"] = True
        else:
            value["users"][0]["statements"][1]["id"] = "user1-s1"
        content = json.dumps(value).encode()
    assert hashlib.sha256(content).hexdigest() != FIXTURE_SHA256
    with pytest.raises(ValueError, match="hash mismatch"):
        load_fixture(content)


def test_optional_experiments_do_not_mutate_primary_profiles():
    primary = profiles()
    off, on = profiles("user2-off")[0], profiles("user2-on")[0]
    assert off.statements == on.statements == primary[1].statements
    assert off.email != on.email and not off.personalization_enabled and on.personalization_enabled
    variant = profiles("user2-maintenance")[0]
    assert variant.statements[2].prose == (
        "I'm especially interested in AI-assisted repository maintenance and dependency updates."
    )
    assert all(
        a == b
        for i, (a, b) in enumerate(zip(variant.statements, on.statements, strict=True))
        if i != 2
    )
    assert profiles() == primary
    with pytest.raises(ValueError):
        profiles("unapproved")


@pytest.mark.parametrize("mode", ["cloud", "platform", "synthetic", "wrong-instance", "no-demo"])
def test_non_academic_or_wrong_installation_rejected_before_database(mode, monkeypatch, tmp_path):
    env = {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEV_PROVIDERS": "simulated",
        "PIB_ACADEMIC_DEMO": "1",
        "PIB_DEV_INSTANCE": "a" * 32,
    }
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    if mode == "cloud":
        monkeypatch.setenv("PIB_CLOUD_LIVE", "1")
    elif mode in {"platform", "synthetic"}:
        monkeypatch.setenv("PIB_DEV_AUTH", mode)
    elif mode == "wrong-instance":
        monkeypatch.setenv("PIB_DEV_INSTANCE", "b" * 32)
    else:
        monkeypatch.delenv("PIB_ACADEMIC_DEMO")
    with pytest.raises(Exception, match="academic|Academic"):
        ReviewedDemoUsers(None, tmp_path, "a" * 32)


def test_verification_scope_cannot_authorize_another_owner():
    import asyncio

    from pib.adapters.postgres.database import owner_scope

    alice, bob = Principal(user_id="alice"), Principal(user_id="bob")
    assert asyncio.run(
        FixtureTaskScope().permitted(alice, "demo-fixture-verification:" + owner_scope(alice))
    )
    assert not asyncio.run(
        FixtureTaskScope().permitted(bob, "demo-fixture-verification:" + owner_scope(alice))
    )


def test_reset_refuses_active_owner_work_before_any_mutation(monkeypatch, tmp_path):
    import asyncio
    from contextlib import asynccontextmanager

    from pib.bootstrap import demo_users
    from pib.bootstrap.developer_auth import LocalIdentity
    from pib.memory.user_knowledge import KnowledgeConflict

    queries = []

    class Connection:
        async def execute(self, query, parameters):
            queries.append(query)
            return self

        async def fetchone(self):
            return {"active": 1}

    class Database:
        @asynccontextmanager
        async def transaction(self):
            yield Connection()

    service = object.__new__(ReviewedDemoUsers)
    service.database, service.root, service.instance = Database(), tmp_path, "a" * 32
    service.identity = LocalIdentity(service.instance, email_mode=True)
    monkeypatch.setattr(demo_users, "validate_serving", lambda *args: None)
    with pytest.raises(KnowledgeConflict, match="active work"):
        asyncio.run(service.operate("user1", "reset"))
    assert len(queries) == 2 and all(query.startswith("SELECT") for query in queries)
