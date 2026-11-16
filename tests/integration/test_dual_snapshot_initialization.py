"""Disposable POSIX operator, real PostgreSQL and independent witness; no Research Now."""

import asyncio
import json

import pytest

from pib.adapters.postgres.source_policy import PostgresSourcePolicies
from pib.adapters.research_tools.http import PublicSourceInspector, SourceDenied
from pib.adapters.research_tools.snapshots import SnapshotInspector
from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.application.models import ProductError
from pib.application.source_policy import SourcePolicyAccess, SourcePolicyService
from pib.bootstrap import demo_setup
from pib.bootstrap.demo_setup import DemoSettings, select_release, setup, validate_serving, verify
from pib.bootstrap.demo_snapshots import COMPLETE_T0_RELEASE, DUAL_CHOICE, REBENCH_RELEASE
from pib.bootstrap.developer_auth import LocalIdentity
from pib.identity.models import Principal
from pib.snapshots import SnapshotLibrary
from pib.tools.source_policy import PolicyUnavailable
from tests.integration.test_academic_demo_initialization import database as demo_database
from tests.integration.test_academic_demo_initialization import pytestmark  # noqa: F401

database = demo_database


def test_dual_initialization_switch_restart_authority_and_preservation(
    database, tmp_path, monkeypatch
):
    from uuid import uuid4

    root, witness = tmp_path / "demo", tmp_path / "witness"
    root.mkdir()
    witness.mkdir()
    instance = uuid4().hex
    monkeypatch.setattr(demo_setup, "WITNESS", witness)
    for name, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_ACADEMIC_DEMO": "1",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("PIB_CLOUD_LIVE", "PIB_CLOUD_WORKLOAD", "PIB_BROWSER_ORIGIN"):
        monkeypatch.delenv(name, raising=False)

    async def exercise():
        await setup(database, instance, root=root, witness=witness, snapshot_library=DUAL_CHOICE)
        assert len(list((root / "snapshots/assets").iterdir())) == 19
        assert len(list((root / "snapshots/releases").iterdir())) == 2
        assert SnapshotLibrary.active(root / "snapshots").digest == COMPLETE_T0_RELEASE
        settings = DemoSettings.model_validate_json((root / "settings.json").read_bytes())
        authority = settings.configuration().source_policy
        control = FileSourcePolicyWitness.discover(witness, authority)
        service = SourcePolicyService(PostgresSourcePolicies(database), control, authority)
        state = await service.read()
        assert state.epoch == 2 and len(state.policy.rules) == 37
        assert control.pending() is None and control.state() == state
        assert all(
            r.version.grant.expires_at <= settings.configuration().program.expires_at
            for r in state.policy.rules
        )
        access = SourcePolicyAccess(service)
        await access.verify()
        r0 = SnapshotLibrary(root / "snapshots", COMPLETE_T0_RELEASE)
        delta = SnapshotLibrary(root / "snapshots", REBENCH_RELEASE)
        old_inspector = SnapshotInspector(
            r0, PublicSourceInspector(lambda: (), source_policy=access)
        )
        new_inspector = SnapshotInspector(
            delta, PublicSourceInspector(lambda: (), source_policy=access)
        )
        for library, inspector in ((r0, old_inspector), (delta, new_inspector)):
            for document in library.release.documents:
                permission = await inspector.access_for(document.provenance(library.digest).locator)
                assert {p.basis for p in permission.permissions} == {"SOURCE_RIGHTS"}
        candidate = next(d for d in delta.release.documents if d not in r0.release.documents)
        with pytest.raises(SourceDenied):
            await old_inspector.access_for(str(candidate.original_url))
        with pytest.raises(ProductError):
            await service.stage(
                Principal(user_id="foreign", tenant_id="foreign", roles=("ADMIN",)), state.policy
            )
        preserved = {
            str(p.relative_to(root)): p.read_bytes()
            for p in root.rglob("*")
            if p.is_file() and p.name != "active.json"
        }
        external = {p.name: p.read_bytes() for p in witness.iterdir() if p.is_file()}
        with pytest.raises(ValueError, match="changed"):
            await select_release(
                database, instance, REBENCH_RELEASE, REBENCH_RELEASE, root, witness
            )
        with pytest.raises(ValueError, match="inconsistent"):
            await select_release(
                database, "f" * 32, REBENCH_RELEASE, COMPLETE_T0_RELEASE, root, witness
            )
        # Generic unresolved work remains a veto even if its parent is terminal.
        async with database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,status,record,"
                "workflow_id) VALUES ('test-run','test-owner','test-conversation',0,'COMPLETED',"
                "'{}','test-workflow')"
            )
            await cx.execute(
                "INSERT INTO pii.operations(run_id,operation_ref,fingerprint,record) "
                "VALUES ('test-run','test-operation','fixture','{\"status\":\"STARTED\"}')"
            )
        with pytest.raises(ValueError, match="Unresolved Runtime"):
            await select_release(
                database, instance, REBENCH_RELEASE, COMPLETE_T0_RELEASE, root, witness
            )
        async with database.transaction() as cx:
            await cx.execute('UPDATE pii.operations SET record=\'{"status":"SUCCEEDED"}\'')
            await cx.execute("UPDATE pii.runs SET status='RUNNING'")
        with pytest.raises(ValueError, match="active work"):
            await select_release(
                database, instance, REBENCH_RELEASE, COMPLETE_T0_RELEASE, root, witness
            )
        async with database.transaction() as cx:
            await cx.execute("UPDATE pii.runs SET status='COMPLETED'")
        await select_release(
            database, instance, REBENCH_RELEASE, COMPLETE_T0_RELEASE, root, witness
        )
        await setup(database, instance, root=root, witness=witness)  # Ordinary retained restart.
        assert validate_serving(root, instance) == settings
        assert SnapshotLibrary.active(root / "snapshots").digest == REBENCH_RELEASE
        SnapshotLibrary(root / "snapshots", COMPLETE_T0_RELEASE).validate()
        assert all((root / name).read_bytes() == body for name, body in preserved.items())
        assert {p.name: p.read_bytes() for p in witness.iterdir() if p.is_file()} == external
        with pytest.raises(ValueError, match="selection differs"):
            await setup(database, instance, root=root, witness=witness, snapshot_library="t0-v2")
        operator = LocalIdentity(instance, email_mode=True).email_principal("operator@example.test")
        await service.change(
            operator,
            kind="REVOKE",
            expected_epoch=2,
            idempotency_key="withdraw",
            reason="Synthetic rights withdrawal",
            approval_ref="test-only",
            revoke=(f"snapshot:{REBENCH_RELEASE}:{candidate.version_id}",),
        )
        assert (await service.read()).revoked
        with pytest.raises(SourceDenied):
            await new_inspector.access_for(candidate.provenance(REBENCH_RELEASE).locator)
        await old_inspector.access_for(
            r0.release.documents[0].provenance(COMPLETE_T0_RELEASE).locator
        )
        with pytest.raises(ValueError, match="source authority"):
            await select_release(
                database, instance, COMPLETE_T0_RELEASE, REBENCH_RELEASE, root, witness
            )
        # No re-enrollment for damaged witness, no implicit repair of a pending selector.
        (root / "snapshots/active.pending").write_text("interrupted")
        with pytest.raises(ValueError, match="Interrupted"):
            validate_serving(root, instance)
        assert (root / "snapshots/active.pending").exists()
        assert json.loads((root / "accounting/model-ledger.json").read_text())["calls"] == []
        # Missing/corrupt independent authority remains a hard refusal on retained verification.
        (witness / "pending.json").write_text("corrupt")
        with pytest.raises((PolicyUnavailable, ValueError, OSError)):
            await verify(database, settings, root, witness)

    asyncio.run(exercise())
