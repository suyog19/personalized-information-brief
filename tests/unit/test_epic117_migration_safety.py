"""Migration witnesses accept disposable TEST identity, never an owner deployment."""

import json

import pytest

from tests.integration import test_epic117_initial_migrations as migrations


def target(
    monkeypatch, *, host="localhost", port="55432", labels=None, bind="0.0.0.0", published="55432"
):
    monkeypatch.setenv("PIB_TEST_POSTGRES_CONTAINER", "synthetic-test-postgres")
    monkeypatch.delenv("PGHOSTADDR", raising=False)
    monkeypatch.delenv("PGSERVICE", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    info = {
        "Config": {
            "Image": "pii-postgres:local-dev",
            "Labels": labels or {"pib.task": "synthetic-test"},
        },
        "NetworkSettings": {"Ports": {"5432/tcp": [{"HostPort": published, "HostIp": bind}]}},
    }
    monkeypatch.setattr(
        migrations.subprocess, "check_output", lambda args: json.dumps([info]).encode()
    )
    return f"host={host} port={port} user=synthetic_test dbname=pib_runtime_tests"


@pytest.mark.parametrize("host,port", [("localhost", "55432"), ("synthetic-test-postgres", "5432")])
def test_explicit_disposable_migration_target_is_portable(monkeypatch, host, port):
    assert (
        migrations.isolated_test_target(target(monkeypatch, host=host, port=port))["host"] == host
    )


def test_migration_target_accepts_nondefault_loopback_port(monkeypatch):
    dsn = target(monkeypatch, host="127.0.0.1", port="49155", bind="127.0.0.1", published="49155")
    assert migrations.isolated_test_target(dsn)["port"] == "49155"


@pytest.mark.parametrize(
    "change",
    ["host=remote.example", "port=5433", "dbname=pib", "hostaddr=192.0.2.1", "service=owner"],
)
def test_migration_target_rejects_owner_or_alternate_routes(monkeypatch, change):
    dsn = target(monkeypatch)
    with pytest.raises(AssertionError):
        migrations.isolated_test_target(dsn + " " + change)


def test_migration_target_rejects_owner_container_even_with_test_database(monkeypatch):
    dsn = target(monkeypatch, labels={"com.docker.compose.project": "owner-dev"})
    with pytest.raises(AssertionError, match="Owner DEV"):
        migrations.isolated_test_target(dsn)


def test_migration_target_requires_task_identity_outside_hosted_ci(monkeypatch):
    dsn = target(monkeypatch, labels={"unrelated": "container"})
    with pytest.raises(AssertionError, match="task-owned"):
        migrations.isolated_test_target(dsn)


def test_migration_target_rejects_nonloopback_container_bind(monkeypatch):
    dsn = target(monkeypatch, bind="192.0.2.1")
    with pytest.raises(AssertionError, match="port/bind"):
        migrations.isolated_test_target(dsn)
