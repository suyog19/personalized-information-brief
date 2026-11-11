"""Disposable PostgreSQL and actual protected POSIX witness; no provider or DEV calls."""

import asyncio
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import psycopg
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.source_policy import PostgresSourcePolicies
from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.application.source_policy import SourcePolicyService
from pib.core.errors import PortError
from pib.runtime.policy import fingerprint
from pib.tools.source_policy import PolicyConflict, PolicyUnavailable, SourcePolicy
from tests.source_policy_support import ADMIN, enroll, policy_fixture
from tests.unit.test_research_configuration import configuration

DSN = os.environ.get("PIB_SOURCE_POLICY_TEST_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.name != "posix" or getattr(os, "geteuid", lambda: -1)() != 0,
    reason="explicit disposable PostgreSQL and isolated POSIX operator required",
)


def pg_archive(database, *, restore=None):
    """Real backup/restore against the explicitly owned TEST server, not reconstructed rows."""
    info = psycopg.conninfo.conninfo_to_dict(database.dsn)
    container = os.environ.get("PIB_TEST_POSTGRES_CONTAINER")
    binary = "pg_restore" if restore is not None else "pg_dump"
    if container:
        command = [
            "docker",
            "exec",
            "-i",
            container,
            binary,
            "--username=" + info["user"],
            "--dbname=" + info["dbname"],
        ]
    else:
        command = [
            str(Path(os.environ.get("PIB_TEST_PG_BIN", "/usr/bin")) / binary),
            "--dbname=" + database.dsn,
        ]
    command += ["--no-owner"] if restore is not None else ["--format=custom", "--no-owner"]
    return subprocess.run(
        command, input=restore, capture_output=True, check=True, timeout=60
    ).stdout


@pytest.fixture
def isolated_database():
    name = "pib165_" + uuid4().hex
    with psycopg.connect(DSN, autocommit=True) as cx:
        cx.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))
    target = psycopg.conninfo.make_conninfo(DSN, dbname=name)
    yield Database(target)
    with psycopg.connect(DSN, autocommit=True) as cx:
        cx.execute(
            psycopg.sql.SQL("DROP DATABASE {} WITH (FORCE)").format(psycopg.sql.Identifier(name))
        )


async def installed(db, tmp_path):
    await db.migrate_all(Path("migrations"))
    config = configuration()
    from pib.bootstrap.research import install_program

    await install_program(db, config)
    service, memory, witness, policy = policy_fixture()
    grant = config.source_rights[0]
    from pib.tools.source_policy import GrantVersion, SourceRule

    policy = SourcePolicy(
        policy_id="synthetic-policy",
        revision=1,
        rules=(
            SourceRule(
                positive=True,
                restrictions=True,
                version=GrantVersion(grant_id="fixture", revision=1, grant=grant),
            ),
        ),
    )
    authority = service.authority.model_copy(
        update={
            "programme_ref": config.program.program_ref,
            "programme_fingerprint": fingerprint(config.program.model_dump(mode="json")),
            "baseline_digest": config.program.source_policy_ref,
        }
    )
    control = tmp_path / "independent-operator-store"
    control.mkdir(mode=0o750)
    external = FileSourcePolicyWitness(control, authority)
    external.initialize()
    repo = PostgresSourcePolicies(db)
    return (
        SourcePolicyService(repo, external, authority, recovery_check=AsyncMock(return_value=True)),
        repo,
        external,
        policy,
        config,
    )


async def assert_restored_authority_fences_release(service, config, path):
    """Real restored SQL/witness authority gates each application entry before content I/O."""
    from pib.application.capabilities import CapabilitySettings
    from pib.application.services.briefs import BriefApplicationService
    from pib.application.source_policy import SourcePolicyAccess
    from pib.application.world import WorldKnowledge
    from pib.bootstrap.research import AuthorizedResearchTools
    from pib.core.errors import ErrorCategory
    from pib.tools.models import ToolRequest

    path.write_text(config.model_dump_json())
    provider, sessions = AsyncMock(), AsyncMock()
    tools = AuthorizedResearchTools(
        provider, sessions, path, config, source_policy=SourcePolicyAccess(service)
    )
    brief_repository = SimpleNamespace(revoke=AsyncMock())
    briefs = BriefApplicationService(None, brief_repository, None, tools)
    # Content/repository fixtures are deliberately unreachable: the real authority
    # must fail before disclosing context, inspecting a URL or changing a brief.
    brief = SimpleNamespace(expires_at=config.program.expires_at)
    world_repository = SimpleNamespace(
        source_runs=AsyncMock(return_value=("synthetic-retained-run",)),
        tracking_ref=AsyncMock(return_value="synthetic-tracking"),
    )
    authorization = SimpleNamespace(authorize=AsyncMock(return_value=SimpleNamespace(allowed=True)))
    world = WorldKnowledge(world_repository, authorization, tools)
    settings = CapabilitySettings(
        allow_fetch_all_public=True, allow_inspect_all_public=True, allow_store_all_public=True
    )
    for operation in (
        lambda: tools.refresh(),
        lambda: tools.source_access(settings),
        lambda: tools.execute(
            ToolRequest(
                operation_ref="synthetic:restore-source",
                tool_name="research.inspect",
                tool_version="v0.1",
                arguments={"url": "https://source.example/doc"},
            )
        ),
        lambda: tools.revalidate_evidence(ADMIN, "synthetic-retained-run"),
        lambda: briefs._live(ADMIN, brief),
        lambda: world.revalidate_run(ADMIN, "synthetic-derived-run"),
    ):
        with pytest.raises(PortError) as error:
            await operation()
        assert error.value.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE
    provider.execute.assert_not_awaited()
    sessions.retained_record.assert_not_awaited()
    brief_repository.revoke.assert_not_awaited()
    return tools


@pytest.mark.parametrize("restore", ["pre_enrollment", "pre_retirement", "pre_revocation"])
def test_real_restore_fence_reconciliation_and_financial_identity(
    isolated_database, tmp_path, restore
):
    async def scenario():
        db = isolated_database
        service, repo, witness, policy, config = await installed(db, tmp_path)
        async with db.transaction() as cx:
            original = await (
                await cx.execute("SELECT fingerprint,body FROM pii.research_programs")
            ).fetchall()
        archive = pg_archive(db) if restore == "pre_enrollment" else None
        await enroll(service, policy)
        if restore != "pre_enrollment":
            archive = pg_archive(db)
            if restore == "pre_retirement":
                await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
                await service.change(
                    ADMIN,
                    approval_ref="synthetic-source-policy-approval",
                    kind="ACTIVATE",
                    expected_epoch=1,
                    idempotency_key="retire",
                    reason="Synthetic retirement",
                    policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
                )
            else:
                await service.change(
                    ADMIN,
                    approval_ref="synthetic-source-policy-approval",
                    kind="REVOKE",
                    expected_epoch=1,
                    idempotency_key="revoke",
                    reason="Synthetic revocation",
                    revoke=(policy.rules[0].version.grant.rights_ref,),
                )
        expected = await service.read()
        # A separate disposable restored database has the old approved programme.
        # Restore control prefixes in another disposable DB; never disable immutable triggers.
        name = "pib165_restore_" + uuid4().hex
        with psycopg.connect(DSN, autocommit=True) as cx:
            cx.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))
        try:
            restored = Database(psycopg.conninfo.make_conninfo(DSN, dbname=name))
            assert archive is not None
            pg_archive(restored, restore=archive)
            old_repo = PostgresSourcePolicies(restored)
            from pib.bootstrap.research import source_policy_control

            # The restored protected configuration predates the optional policy pin.
            # The independent catalogue is consulted before selecting legacy behavior.
            assert config.source_policy is None
            discovered = source_policy_control(config, directory=witness.directory, required=True)
            assert discovered is not None
            reader = SourcePolicyService(
                old_repo,
                discovered,
                discovered.authority,
                recovery_check=AsyncMock(return_value=True),
            )
            with pytest.raises(PolicyUnavailable):
                await reader.read()
            tools = await assert_restored_authority_fences_release(
                reader, config, tmp_path / "restored-configuration.json"
            )
            await reader.reconcile(ADMIN)
            assert await reader.read() == expected
            from pib.application.capabilities import CapabilitySettings

            assert (await tools.source_access(CapabilitySettings())).readiness == "CURRENT"
            async with restored.transaction() as cx:
                after = await (
                    await cx.execute("SELECT fingerprint,body FROM pii.research_programs")
                ).fetchall()
                assert await (
                    await cx.execute("SELECT count(*) AS n FROM pii.research_budget_operations")
                ).fetchone() == {"n": 0}
            assert after == original
        finally:
            with psycopg.connect(DSN, autocommit=True) as cx:
                cx.execute(
                    psycopg.sql.SQL("DROP DATABASE {} WITH (FORCE)").format(
                        psycopg.sql.Identifier(name)
                    )
                )

    asyncio.run(scenario())


def test_real_versions_cas_and_immutable_tombstones(isolated_database, tmp_path):
    async def scenario():
        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        await enroll(service, policy)
        assert await service.read() is not None
        with pytest.raises(PolicyConflict):
            await service.change(
                ADMIN,
                approval_ref="synthetic-source-policy-approval",
                kind="ACTIVATE",
                expected_epoch=0,
                idempotency_key="stale",
                reason="Stale",
                policy=policy,
            )
        version = policy.rules[0].version
        different = version.model_copy(
            update={"grant": version.grant.model_copy(update={"host": "other.example"})}
        )
        from pib.tools.source_policy import SourceRule

        with pytest.raises(PolicyConflict):
            await repo.stage(
                SourcePolicy(
                    policy_id="other",
                    revision=1,
                    rules=(SourceRule(positive=True, restrictions=True, version=different),),
                )
            )
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="REVOKE",
            expected_epoch=1,
            idempotency_key="revoke",
            reason="Revoke",
            revoke=(version.grant.rights_ref,),
        )
        for table in [
            "source_grant_versions",
            "source_policy_revisions",
            "source_policy_transitions",
            "source_policy_revocations",
        ]:
            with pytest.raises(PortError):
                async with isolated_database.transaction() as cx:
                    await cx.execute(
                        psycopg.sql.SQL("DELETE FROM pii.{}").format(psycopg.sql.Identifier(table))
                    )
        assert (await service.read()).revoked == (version.grant.rights_ref,)

    asyncio.run(scenario())


@pytest.mark.parametrize("case", ["unstaged", "policy_collision", "grant_collision"])
def test_activation_requires_exact_prior_stage(isolated_database, tmp_path, case):
    async def scenario():
        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        first = await enroll(service, policy)
        assert await repo.staged(policy.policy_id, policy.revision) == policy
        target = SourcePolicy(policy_id=policy.policy_id, revision=2)
        if case == "policy_collision":
            await service.stage(ADMIN, target)
            target = target.model_copy(update={"rules": policy.rules})
            with pytest.raises(PolicyConflict):
                await service.stage(ADMIN, target)
        elif case == "grant_collision":
            rule = policy.rules[0]
            changed = rule.version.model_copy(
                update={"grant": rule.version.grant.model_copy(update={"host": "other.example"})}
            )
            target = target.model_copy(
                update={"rules": (rule.model_copy(update={"version": changed}),)}
            )
            with pytest.raises(PolicyConflict):
                await service.stage(ADMIN, target)
        command = dict(
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="reviewed-activation",
            reason="Require a separate exact stage",
            approval_ref="synthetic-source-policy-approval",
            policy=target,
        )
        with pytest.raises(PolicyConflict, match="already-staged"):
            await service.change(ADMIN, **command)
        assert await service.read() == first.state and witness.pending() is None
        if case != "policy_collision":
            assert await repo.staged(policy.policy_id, 2) is None
        valid = SourcePolicy(policy_id=policy.policy_id, revision=3)
        await service.stage(ADMIN, valid)
        assert await service.read() == first.state
        command["policy"] = valid
        result = await service.change(ADMIN, **command)
        assert await service.change(ADMIN, **command) == result
        assert result.state.epoch == 2 and result.state.policy == valid
        async with isolated_database.transaction() as cx:
            row = await (
                await cx.execute("SELECT count(*) AS n FROM pii.source_policy_transitions")
            ).fetchone()
        assert row == {"n": 2}

    asyncio.run(scenario())


def test_policy_changes_preserve_capacity_launch_known_spend_and_uncertain_hold(
    isolated_database, tmp_path, monkeypatch
):
    async def scenario():
        from pib.persistence.research_execution import ResearchTokenCapacity
        from tests.integration import test_research_storage
        from tests.integration.test_integrated_research_storage import integrated_fixture

        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        monkeypatch.setattr(test_research_storage, "DSN", isolated_database.dsn)
        capacity = ResearchTokenCapacity(
            program_ref=config.program.program_ref,
            program_fingerprint=fingerprint(config.program.model_dump(mode="json")),
            approval_ref="synthetic-token-approval",
            expires_at=config.program.expires_at,
            max_total_tokens=500000,
        )
        values, sessions, launch, _, _ = await integrated_fixture(
            config.program, token_capacity=capacity
        )
        owner = values[1]
        await sessions.reserve(owner, launch, "known-model", 0.5, "original-model-request")
        await sessions.settle(owner, launch, "known-model", 0.25)
        await sessions.reserve(owner, launch, "uncertain-source", 1.25, "original-source-request")

        async def financial_rows():
            async with isolated_database.transaction() as cx:
                return {
                    table: await (
                        await cx.execute(
                            psycopg.sql.SQL(
                                "SELECT to_jsonb(r) AS record FROM pii.{} r "
                                "ORDER BY to_jsonb(r)::text"
                            ).format(psycopg.sql.Identifier(table))
                        )
                    ).fetchall()
                    for table in (
                        "research_programs",
                        "research_launches",
                        "research_budget_operations",
                    )
                }

        original = await financial_rows()
        await enroll(service, policy)
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="retire",
            reason="Future retirement",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="REVOKE",
            expected_epoch=2,
            idempotency_key="revoke",
            reason="Explicit historical withdrawal",
            revoke=(policy.rules[0].version.grant.rights_ref,),
        )
        await service.stage(ADMIN, policy)
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="ACTIVATE",
            expected_epoch=3,
            idempotency_key="rollback",
            reason="Rollback does not remove revocation",
            policy=policy,
        )
        assert (await service.read()).revoked == (policy.rules[0].version.grant.rights_ref,)
        assert await financial_rows() == original
        assert await sessions.launch(owner, launch.admission.run_ref) == launch
        assert launch.token_capacity == capacity
        assert await sessions.remaining_budget(owner, launch) == 6.5

    asyncio.run(scenario())


def test_concurrent_activation_and_serving_role_cannot_mutate_heads(isolated_database, tmp_path):
    async def scenario():
        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        await enroll(service, policy)
        from pib.bootstrap.local_dev import migrate_database

        # Actual startup reapplies broad grants; migration-only revokes are insufficient.
        await migrate_database(isolated_database, migrations_directory=Path("migrations"))
        await migrate_database(isolated_database, migrations_directory=Path("migrations"))

        async def activate(revision):
            await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=revision))
            return await service.change(
                ADMIN,
                approval_ref="synthetic-source-policy-approval",
                kind="ACTIVATE",
                expected_epoch=1,
                idempotency_key="concurrent-" + str(revision),
                reason="Concurrent activation",
                policy=SourcePolicy(policy_id=policy.policy_id, revision=revision),
            )

        results = await asyncio.gather(activate(2), activate(3), return_exceptions=True)
        assert len([r for r in results if not isinstance(r, Exception)]) == 1
        assert (await service.read()).epoch == 2
        async with isolated_database.transaction() as cx:
            for table in (
                "source_policy_bindings",
                "source_policy_transitions",
                "source_policy_revocations",
            ):
                row = await (
                    await cx.execute(
                        "SELECT has_table_privilege('pii_app',%s,'UPDATE') AS update, "
                        "has_table_privilege('pii_app',%s,'INSERT') AS insert",
                        ("pii." + table, "pii." + table),
                    )
                ).fetchone()
                assert row == {"update": False, "insert": False}
            app = Database(psycopg.conninfo.make_conninfo(isolated_database.dsn, user="pii_app"))
        assert await PostgresSourcePolicies(app).current(service.authority.programme_ref)
        await PostgresSourcePolicies(app).stage(
            SourcePolicy(policy_id="synthetic-staged-only", revision=1)
        )
        with pytest.raises(PortError):
            async with app.transaction() as cx:
                await cx.execute("DELETE FROM pii.source_policy_bindings")

    asyncio.run(scenario())


def test_fresh_content_commit_rechecks_policy_while_historical_permit_survives(
    isolated_database, tmp_path
):
    async def scenario():
        import httpx

        from pib.adapters.postgres.research_content import inspection_permit
        from pib.adapters.research_tools.http import (
            ExaSearchAdapter,
            PublicSourceInspector,
            ResearchToolProvider,
        )
        from pib.application.source_policy import SourcePolicyAccess
        from pib.bootstrap.research import AuthorizedResearchTools
        from pib.core.errors import ErrorCategory
        from pib.tools.research import InspectRequest
        from tests.unit.test_research_source_tools import page, public_dns

        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        await enroll(service, policy)
        access = SourcePolicyAccess(service)
        inspector = PublicSourceInspector(
            lambda: (),
            source_policy=access,
            transport=httpx.MockTransport(page),
            resolver=public_dns,
        )
        grant = policy.rules[0].version.grant
        result = await inspector.inspect(
            InspectRequest(url="https://" + grant.host + grant.path_prefix), "synthetic:admission"
        )
        assert result.status == "OK"
        permit = inspection_permit(result)
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(
            ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector),
            None,
            path,
            config,
            source_policy=access,
        )
        async with isolated_database.transaction() as cx:
            await tools.check_source_admission(cx, permit)
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="retire-inflight",
            approval_ref="synthetic-source-policy-approval",
            reason="Retire before new content commits",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        # A source receipt in flight may not grandfather a new durable admission.
        with pytest.raises(PortError) as error:
            async with isolated_database.transaction() as cx:
                await tools.check_source_admission(cx, permit)
        assert error.value.error.category == ErrorCategory.AUTHORIZATION_DENIED
        # The same exact version remains valid for content already committed earlier.
        await tools.check_stored_source(permit)
        witness.directory.joinpath("head.json").unlink()
        with pytest.raises(PortError) as error:
            await tools.check_stored_source(permit)
        assert error.value.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE

    asyncio.run(scenario())


@pytest.mark.parametrize("outcome", ["known", "ambiguous"])
def test_policy_epoch_does_not_rewrite_or_redispatch_original_model_operation(
    isolated_database, tmp_path, outcome
):
    async def scenario():
        from pib.core.research_review import ResearchReviewResponse
        from pib.identity.models import Principal
        from pib.model.models import ModelResponse, ModelUsage
        from tests.integration.test_model_capacity_runtime import prepared
        from tests.integration.test_openai_adapter import request

        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        await enroll(service, policy)

        class Provider:
            calls = 0

            async def generate(self, req, output_type):
                self.calls += 1
                if outcome == "ambiguous":
                    raise TimeoutError("Synthetic unknown provider outcome")
                return ModelResponse(
                    output={"verdict": "ACCEPT", "summary": "Synthetic review"},
                    provider="fixture",
                    model="fixture",
                    usage=ModelUsage(input_tokens=20, output_tokens=10),
                )

        provider = Provider()
        owner = Principal(user_id="synthetic-model-owner", tenant_id=ADMIN.tenant_id)
        operations, start, gateway = await prepared(isolated_database, owner, provider)
        req = request()
        if outcome == "ambiguous":
            with pytest.raises(PortError):
                await gateway.generate(req, ResearchReviewResponse)
        else:
            await gateway.generate(req, ResearchReviewResponse)
        original = await operations.operation(owner, start.agent_run_id, req.operation_ref)
        assert provider.calls == 1
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="after-model",
            approval_ref="synthetic-source-policy-approval",
            reason="Policy update after original model operation",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        # Restart the gateway from the same durable identities, not a new operation.
        from pib.runtime.model import DurableModelGateway

        resumed = DurableModelGateway(
            provider=provider,
            repository=operations,
            principal=owner,
            agent_run_id=start.agent_run_id,
            conversation_id=gateway.conversation_id,
            versions=gateway.versions,
            telemetry=gateway.telemetry,
            input_token_price_usd=gateway.input_token_price_usd,
            output_token_price_usd=gateway.output_token_price_usd,
            output_capacity_policy=gateway.output_capacity_policy,
        )
        if outcome == "ambiguous":
            with pytest.raises(PortError):
                await resumed.generate(req, ResearchReviewResponse)
        else:
            await resumed.generate(req, ResearchReviewResponse)
        assert await operations.operation(owner, start.agent_run_id, req.operation_ref) == original
        assert provider.calls == 1

    asyncio.run(scenario())


@pytest.mark.parametrize("crash", ["tool.reserved", "tool.received", "tool.succeeded"])
def test_tool_crash_recovery_after_epoch_change_preserves_receipt_and_unknown_exposure(
    isolated_database, tmp_path, monkeypatch, crash
):
    async def scenario():
        from pib.adapters.postgres.runtime import PostgresRuntimeRepository
        from tests.integration import test_research_storage as storage
        from tests.integration.test_research_runtime import (
            Provider,
            Telemetry,
            client,
            prepared,
            request,
        )

        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        await enroll(service, policy)
        monkeypatch.setattr(storage, "DSN", isolated_database.dsn)
        values, operations, versions = await prepared()
        provider = Provider()
        tool = client(values, operations, versions, provider, telemetry=Telemetry(crash))
        with pytest.raises(RuntimeError, match="synthetic process failure"):
            await tool.execute(request())
        owner, run_ref = values[1], values[5].runtime_run_ref
        original = await operations.operation(owner, run_ref, request().operation_ref)
        assert original is not None
        before = await operations.get(owner, run_ref)
        count = provider.calls
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="after-tool-crash",
            approval_ref="synthetic-source-policy-approval",
            reason="Epoch change while original tool receipt or charge is unresolved",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        resumed = client(
            values, PostgresRuntimeRepository(isolated_database, versions), versions, provider
        )
        if crash == "tool.succeeded":
            assert (await resumed.execute(request())).cost_usd == 0.01
        else:
            with pytest.raises(PortError):
                await resumed.execute(request())
        assert provider.calls == count
        assert await operations.operation(owner, run_ref, request().operation_ref) == original
        assert await operations.get(owner, run_ref) == before

    asyncio.run(scenario())


def test_activation_and_content_transaction_contention_is_bounded_and_fail_closed(
    isolated_database, tmp_path, monkeypatch
):
    async def scenario():
        from contextlib import contextmanager

        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        await enroll(service, policy)
        acquired = asyncio.Event()
        original = witness.guard

        @contextmanager
        def guard(*, exclusive=False):
            with original(exclusive=exclusive):
                if exclusive:
                    acquired.set()
                yield

        monkeypatch.setattr(witness, "guard", guard)
        pending = None
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        async with isolated_database.transaction() as cx:
            # The content boundary has already linearized on the SQL fence.
            await cx.execute("SELECT pg_advisory_xact_lock_shared(710165)")
            pending = asyncio.create_task(
                service.change(
                    ADMIN,
                    kind="ACTIVATE",
                    expected_epoch=1,
                    idempotency_key="content-contention",
                    approval_ref="synthetic-source-policy-approval",
                    reason="Activate at content boundary",
                    policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
                )
            )
            await asyncio.wait_for(acquired.wait(), timeout=5)
            assert not pending.done()
            # A release never waits on an exclusive local guard while retaining SQL locks.
            with pytest.raises(PolicyUnavailable):
                await asyncio.wait_for(service.read(), timeout=1)
        await asyncio.wait_for(pending, timeout=5)
        assert (await service.read()).epoch == 2

    asyncio.run(scenario())


def test_real_action_snapshot_replays_identical_context_after_retirement_and_flag_change(
    isolated_database, tmp_path, monkeypatch
):
    async def scenario():
        from datetime import UTC, datetime

        from pib.adapters.postgres.database import owner_scope
        from pib.agents.research.agent import ResearchAgent
        from pib.agents.research.models import ResearchInput, SourceAccessSnapshot
        from pib.application.capabilities import CapabilitySettings
        from pib.application.source_policy import SourcePolicyAccess
        from pib.bootstrap.research import AuthorizedResearchTools
        from pib.persistence.research_execution import ResearchEvent
        from tests.integration import test_research_storage as storage
        from tests.integration.test_integrated_research_storage import integrated_fixture
        from tests.unit.test_research_agent import Model

        service, repo, witness, policy, config = await installed(isolated_database, tmp_path)
        await enroll(service, policy)
        monkeypatch.setattr(storage, "DSN", isolated_database.dsn)
        values, sessions, launch, intent, permit = await integrated_fixture(config.program)
        owner = values[1]
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(
            None, sessions, path, config, source_policy=SourcePolicyAccess(service)
        )
        access = await tools.source_access(CapabilitySettings(version=7))
        scopes = tools.access_scopes()
        snapshot = SourceAccessSnapshot(
            source_access=access,
            source_scope_fingerprints=tuple(fingerprint(s.scope_ref) for s in scopes),
            source_scopes_fingerprint=fingerprint([s.model_dump(mode="json") for s in scopes]),
        )
        event = ResearchEvent(
            event_ref="synthetic:action:started",
            actor="runtime",
            kind="action.started",
            summary="Synthetic source capability admission",
            occurred_at=datetime.now(UTC),
            data={"iteration": 0, "source_access_snapshot": snapshot.model_dump(mode="json")},
        )
        saved = await sessions.event(owner, launch.admission.run_ref, event)
        assert (
            await sessions.recorded_event(owner, launch.admission.run_ref, event.event_ref) == saved
        )
        input = ResearchInput(
            intent=intent,
            run_ref=launch.admission.run_ref,
            observed_at=saved.occurred_at,
            remaining_actions=1,
            source_access=access,
            source_scopes=scopes,
        )
        first = Model({"action": "finish", "skill": "synthesis", "summary": "Synthetic stop"})
        await ResearchAgent(model=first).decide(input, operation_ref="synthetic:source-context")
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="after-metadata",
            approval_ref="synthetic-source-policy-approval",
            reason="Retire after immutable action admission",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        current = await tools.source_access(
            CapabilitySettings(
                version=8,
                allow_fetch_all_public=True,
                allow_inspect_all_public=True,
                allow_store_all_public=True,
            )
        )
        assert current.activation_epoch == 2 and current.public_fetch
        retained = await sessions.recorded_event(owner, launch.admission.run_ref, event.event_ref)
        assert retained == saved
        restored = SourceAccessSnapshot.model_validate(retained.data["source_access_snapshot"])
        old_scopes = tools.replay_scopes(
            restored.source_scope_fingerprints, restored.source_access.observed_at
        )
        assert (
            fingerprint([s.model_dump(mode="json") for s in old_scopes])
            == restored.source_scopes_fingerprint
        )
        replay = input.model_copy(
            update={"source_access": restored.source_access, "source_scopes": old_scopes}
        )
        second = Model({"action": "finish", "skill": "synthesis", "summary": "Synthetic stop"})
        await ResearchAgent(model=second).decide(replay, operation_ref="synthetic:source-context")
        assert first.calls[0][0].model_dump_json() == second.calls[0][0].model_dump_json()
        async with isolated_database.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.research_events "
                    "WHERE owner_scope=%s AND run_ref=%s AND event_ref=%s",
                    (owner_scope(owner), launch.admission.run_ref, event.event_ref),
                )
            ).fetchone()
            assert row == {"n": 1}

    asyncio.run(scenario())
