"""Actual operator bootstrap/restart safety on disposable PostgreSQL and POSIX volumes."""

import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.bootstrap.demo_setup import (
    CAPACITY_PROFILE,
    DemoSettings,
    config_digest,
    setup,
    validate_serving,
)
from pib.bootstrap.developer_auth import LocalIdentity
from pib.persistence.research_execution import ACADEMIC_DEMO_CORRECTION_PROFILE
from pib.runtime.policy import fingerprint

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.name != "posix" or os.geteuid() != 0,
    reason="Privileged disposable PostgreSQL and container operator required",
)


@pytest.fixture
def database():
    name = "academic_demo_" + uuid4().hex
    with psycopg.connect(DSN, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    db = Database(make_conninfo(**{**conninfo_to_dict(DSN), "dbname": name}))
    asyncio.run(db.migrate_all(Path("migrations")))
    try:
        yield db
    finally:
        with psycopg.connect(DSN, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_one_time_initialization_preserves_settings_usage_and_missing_authority(database, tmp_path):
    root, witness = tmp_path / "demo", tmp_path / "witness"
    root.mkdir()
    witness.mkdir()
    instance = uuid4().hex

    async def exercise():
        await setup(database, instance, root=root, witness=witness)
        settings = (root / "settings.json").read_bytes()
        config = (root / "research.json").read_bytes()
        fresh = DemoSettings.model_validate_json(settings)
        assert fresh.capacity_profile == ACADEMIC_DEMO_CORRECTION_PROFILE
        assert fresh.configuration().effective_limits.max_cost_usd == 12
        actor = LocalIdentity(instance, email_mode=True).email_principal("alice@example.test")
        controls = PostgresOperatorProviderControls(database)
        # User preferences are retained, not compared with/replaced by demo defaults.
        from pib.application.provider_administration import (
            ProviderConfigurationBatch,
            ProviderConfigurationPatch,
        )

        current = next(
            r for r in (await controls.list(actor))["items"] if r["provider"] == "openai"
        )
        await controls.batch(
            actor,
            ProviderConfigurationBatch(
                updates=(
                    ProviderConfigurationPatch(
                        provider="openai",
                        expected_version=current["version"],
                        enabled=False,
                        model_id="gpt-6.2-sol",
                    ),
                )
            ),
        )
        ledger_path = root / "accounting/model-ledger.json"
        ledger = json.loads(ledger_path.read_text())
        ledger["calls"].append(
            {"status": "COMPLETED", "input_tokens": 10, "output_tokens": 10, "charged_usd": 0.00012}
        )
        ledger_path.write_text(json.dumps(ledger))
        retained = ledger_path.read_bytes()
        await setup(database, instance, root=root, witness=witness)
        active = await controls.active()
        assert not active["enabled"]
        assert active["model_id"] == "gpt-6.2-sol"
        assert ledger_path.read_bytes() == retained
        assert (root / "settings.json").read_bytes() == settings
        assert (root / "research.json").read_bytes() == config
        with pytest.raises(ValueError, match="no overwrite or refill"):
            await setup(database, instance, 200, root, witness)
        # Unknown/held charges block; no reset/release/replenishment.
        ledger["calls"][0]["status"] = "AMBIGUOUS_OR_FAILED"
        ledger_path.write_text(json.dumps(ledger))
        with pytest.raises(ValueError, match="allowance"):
            await setup(database, instance, root=root, witness=witness)
        assert json.loads(ledger_path.read_text())["calls"][0]["status"] == "AMBIGUOUS_OR_FAILED"
        ledger_path.write_bytes(retained)
        # Deleting any certification must not manufacture a replacement.
        for path in (root / "ready.json", root / "knowledge/authority.json"):
            content = path.read_bytes()
            path.unlink()
            with pytest.raises((OSError, ValueError)):
                await setup(database, instance, root=root, witness=witness)
            assert not path.exists()
            path.write_bytes(content)
        (root / "settings.json").unlink()
        with pytest.raises(ValueError, match="Partial"):
            await setup(database, instance, root=root, witness=witness)
        # Losing BOTH file volumes cannot make retained DB state look empty.
        other, other_witness = tmp_path / "lost-demo", tmp_path / "lost-witness"
        other.mkdir()
        other_witness.mkdir()
        with pytest.raises(ValueError, match="empty installation"):
            await setup(database, instance, root=other, witness=other_witness)
        assert not list(other.iterdir()) and not list(other_witness.iterdir())

    asyncio.run(exercise())


def test_interrupted_initialization_is_never_repaired(database, tmp_path, monkeypatch):
    from pib.bootstrap import demo_setup

    root, witness = tmp_path / "demo", tmp_path / "witness"
    root.mkdir()
    witness.mkdir()
    instance = uuid4().hex

    async def interrupted(*args):
        raise ValueError("injected operator failure")

    monkeypatch.setattr(demo_setup, "initialize_knowledge", interrupted)
    with pytest.raises(ValueError, match="injected"):
        asyncio.run(setup(database, instance, root=root, witness=witness))
    assert (root / "settings.json").exists() and not (root / "ready.json").exists()
    before = (root / "accounting/model-ledger.json").read_bytes()
    with pytest.raises(FileNotFoundError):
        asyncio.run(setup(database, instance, root=root, witness=witness))
    assert (root / "accounting/model-ledger.json").read_bytes() == before


def legacy_installation(root, profile="base-v1"):
    """Decode the pre-review fixture's exact authority; programme/witness unchanged."""
    saved = DemoSettings.model_validate_json((root / "settings.json").read_text())
    legacy = saved.model_copy(update={"capacity_profile": profile})
    (root / "settings.json").write_text(legacy.model_dump_json())
    (root / "research.json").write_text(legacy.configuration().model_dump_json())
    (root / "ready.json").write_text(
        json.dumps(
            {
                "settings": fingerprint(legacy.model_dump(mode="json")),
                "configuration": config_digest(root / "research.json"),
            }
        )
    )
    return legacy


@pytest.mark.parametrize(
    "profile,correction",
    [("base-v1", False), ("pib-dev-20261114", False), (CAPACITY_PROFILE, True)],
)
def test_explicit_capacity_upgrade_preserves_funding_witness_and_prior_configuration(
    database, tmp_path, profile, correction
):
    root, witness = tmp_path / "demo", tmp_path / "witness"
    root.mkdir()
    witness.mkdir()
    instance = uuid4().hex

    async def exercise():
        await setup(database, instance, root=root, witness=witness)
        legacy = legacy_installation(root, profile)
        # A second amendment cannot overwrite the first amendment's evidence.
        prior_archive = root / "limits-before-pib-dev-20261114"
        prior_archive.mkdir()
        (prior_archive / "preserved.txt").write_text("Earlier amendment evidence")
        # Normal restart cannot silently amend a retained installation.
        await setup(database, instance, root=root, witness=witness)
        originals = {
            name: (root / name).read_bytes()
            for name in (
                "settings.json",
                "research.json",
                "ready.json",
                "accounting/model-ledger.json",
                "knowledge/authority.json",
            )
        }
        external = {p.name: p.read_bytes() for p in witness.iterdir() if p.is_file()}
        async with database.transaction() as cx:
            programmes = await (await cx.execute("SELECT * FROM pii.research_programs")).fetchall()
        option = {"enable_research_correction": True} if correction else {"upgrade_limits": True}
        await setup(database, instance, root=root, witness=witness, **option)
        updated = DemoSettings.model_validate_json((root / "settings.json").read_text())
        target = ACADEMIC_DEMO_CORRECTION_PROFILE if correction else CAPACITY_PROFILE
        assert updated.capacity_profile == target
        assert updated.created_at == legacy.created_at and updated.budget_usd == legacy.budget_usd
        assert updated.configuration().program == legacy.configuration().program
        assert (
            updated.configuration().effective_limits.output_capacity_policy.decision.max_input_bytes
            == 160000
        )
        assert (
            updated.configuration().effective_limits.output_capacity_policy.planning.max_input_bytes
            == 240000
        )
        for name in ("accounting/model-ledger.json", "knowledge/authority.json"):
            assert (root / name).read_bytes() == originals[name]
        for name in ("settings.json", "research.json", "ready.json"):
            assert (root / ("limits-before-" + target) / name).read_bytes() == originals[name]
        assert (prior_archive / "preserved.txt").read_text() == "Earlier amendment evidence"
        assert external == {p.name: p.read_bytes() for p in witness.iterdir() if p.is_file()}
        async with database.transaction() as cx:
            assert (
                programmes
                == await (await cx.execute("SELECT * FROM pii.research_programs")).fetchall()
            )
        retained = (root / "research.json").read_bytes()
        await setup(database, instance, root=root, witness=witness, **option)
        # The earlier planning amendment cannot downgrade the correction profile.
        await setup(database, instance, root=root, witness=witness, upgrade_limits=True)
        assert (root / "research.json").read_bytes() == retained
        await setup(database, instance, root=root, witness=witness)
        assert not (root / "limits-upgrade.pending").exists()

    asyncio.run(exercise())


def test_interrupted_capacity_upgrade_blocks_startup_without_repair(
    database, tmp_path, monkeypatch
):
    from pib.bootstrap import demo_setup

    root, witness = tmp_path / "demo", tmp_path / "witness"
    root.mkdir()
    witness.mkdir()
    instance = uuid4().hex
    asyncio.run(setup(database, instance, root=root, witness=witness))
    legacy_installation(root)
    ledger = (root / "accounting/model-ledger.json").read_bytes()
    original = demo_setup.write_new

    def interrupted(path, value, **kwargs):
        if path.name == "research.next.json":
            raise OSError("injected staging interruption")
        return original(path, value, **kwargs)

    monkeypatch.setattr(demo_setup, "write_new", interrupted)
    with pytest.raises(OSError, match="injected"):
        asyncio.run(setup(database, instance, root=root, witness=witness, upgrade_limits=True))
    assert (root / "limits-upgrade.pending").exists()
    with pytest.raises(ValueError, match="Interrupted"):
        validate_serving(root, instance)
    with pytest.raises(ValueError, match="Interrupted"):
        asyncio.run(setup(database, instance, root=root, witness=witness))
    assert (root / "accounting/model-ledger.json").read_bytes() == ledger


def test_discovery_default_and_explicit_retained_upgrade_preserve_original_stores(
    database, tmp_path
):
    root, witness = tmp_path / "demo", tmp_path / "witness"
    root.mkdir()
    witness.mkdir()
    instance = uuid4().hex

    async def exercise():
        await setup(database, instance, root=root, witness=witness)
        fresh = DemoSettings.model_validate_json((root / "settings.json").read_text())
        assert fresh.web_discovery == "shared-exa-v1"
        assert fresh.configuration().discovery_admitted()
        actor = LocalIdentity(instance, email_mode=True).email_principal("operator@example.test")
        providers = await PostgresOperatorProviderControls(database).list(actor)
        assert next(p for p in providers["items"] if p["provider"] == "exa")["enabled"]
        # Decode a pre-feature installation without rewriting its immutable programme.
        legacy = fresh.model_copy(update={"web_discovery": None})
        (root / "settings.json").write_text(legacy.model_dump_json())
        (root / "research.json").write_text(legacy.configuration().model_dump_json())
        (root / "ready.json").write_text(
            json.dumps(
                {
                    "settings": fingerprint(legacy.model_dump(mode="json")),
                    "configuration": config_digest(root / "research.json"),
                }
            )
        )
        originals = {
            name: (root / name).read_bytes()
            for name in (
                "settings.json",
                "research.json",
                "ready.json",
                "accounting/model-ledger.json",
                "knowledge/authority.json",
            )
        }
        external = {p.name: p.read_bytes() for p in witness.iterdir() if p.is_file()}
        async with database.transaction() as cx:
            programmes = await (await cx.execute("SELECT * FROM pii.research_programs")).fetchall()
        await setup(database, instance, root=root, witness=witness)
        assert (root / "settings.json").read_bytes() == originals["settings.json"]
        await setup(database, instance, root=root, witness=witness, enable_web_discovery=True)
        current = DemoSettings.model_validate_json((root / "settings.json").read_text())
        assert current.configuration().discovery_admitted()
        assert current.configuration().program == legacy.configuration().program
        assert current.created_at == legacy.created_at and current.budget_usd == legacy.budget_usd
        for name in ("accounting/model-ledger.json", "knowledge/authority.json"):
            assert (root / name).read_bytes() == originals[name]
        assert external == {p.name: p.read_bytes() for p in witness.iterdir() if p.is_file()}
        async with database.transaction() as cx:
            assert (
                programmes
                == await (await cx.execute("SELECT * FROM pii.research_programs")).fetchall()
            )
        for name in ("settings.json", "research.json", "ready.json"):
            assert (root / "discovery-before-shared-exa-v1" / name).read_bytes() == originals[name]
        retained = {name: (root / name).read_bytes() for name in originals}
        await setup(database, instance, root=root, witness=witness)
        await setup(database, instance, root=root, witness=witness, enable_web_discovery=True)
        assert retained == {name: (root / name).read_bytes() for name in retained}

    asyncio.run(exercise())


def test_interrupted_discovery_upgrade_blocks_startup_without_repair(
    database, tmp_path, monkeypatch
):
    from pib.bootstrap import demo_setup

    root, witness = tmp_path / "demo", tmp_path / "witness"
    root.mkdir()
    witness.mkdir()
    instance = uuid4().hex
    asyncio.run(setup(database, instance, root=root, witness=witness))
    saved = DemoSettings.model_validate_json((root / "settings.json").read_text())
    legacy = saved.model_copy(update={"web_discovery": None})
    (root / "settings.json").write_text(legacy.model_dump_json())
    (root / "research.json").write_text(legacy.configuration().model_dump_json())
    (root / "ready.json").write_text(
        json.dumps(
            {
                "settings": fingerprint(legacy.model_dump(mode="json")),
                "configuration": config_digest(root / "research.json"),
            }
        )
    )
    ledger = (root / "accounting/model-ledger.json").read_bytes()
    original = demo_setup.write_new

    def interrupted(path, value, **kwargs):
        if path.name == "research.next.json":
            raise OSError("injected discovery staging interruption")
        return original(path, value, **kwargs)

    monkeypatch.setattr(demo_setup, "write_new", interrupted)
    with pytest.raises(OSError, match="injected"):
        asyncio.run(
            setup(database, instance, root=root, witness=witness, enable_web_discovery=True)
        )
    assert (root / "discovery-upgrade.pending").exists()
    with pytest.raises(ValueError, match="Interrupted"):
        validate_serving(root, instance)
    with pytest.raises(ValueError, match="Interrupted"):
        asyncio.run(setup(database, instance, root=root, witness=witness))
    assert (root / "accounting/model-ledger.json").read_bytes() == ledger
