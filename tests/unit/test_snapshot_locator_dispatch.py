"""Uninspected locator dependencies fence fresh dispatch, raw attempts and replay."""

import asyncio
import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import SecretStr

from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.application.research_capabilities import research_capability_snapshot
from pib.application.source_policy import SourcePolicyAccess
from pib.bootstrap.research import AuthorizedResearchTools
from pib.bootstrap.research_execution import _AuthorizedResearchModel
from pib.core.errors import PortError
from pib.model.guarded import model_dispatch_scope, revalidate_model_dispatch_scope
from pib.model.models import ModelUsage
from pib.runtime.policy import fingerprint
from pib.tools.source_policy import GrantVersion, SourcePolicy, SourceRule
from tests.source_policy_support import ADMIN, enroll, policy_fixture
from tests.unit.test_guarded_model_accounting import Answer, build
from tests.unit.test_research_configuration import configuration
from tests.unit.test_snapshot_tools import tools


async def authority(tmp_path, *, enabled=True):
    provider, library, original = tools()
    config = configuration()
    config = config.model_copy(
        update={
            "source_rights": original["rights"],
            "program": config.program.model_copy(
                update={
                    "source_policy_ref": fingerprint(
                        [g.model_dump(mode="json") for g in original["rights"]]
                    )
                }
            ),
        }
    )
    service, _, witness, _ = policy_fixture()
    service.authority = witness.authority = service.authority.model_copy(
        update={
            "programme_ref": config.program.program_ref,
            "programme_fingerprint": fingerprint(config.program.model_dump(mode="json")),
            "baseline_digest": config.program.source_policy_ref,
        }
    )
    policy = SourcePolicy(
        policy_id="synthetic-snapshot-policy",
        revision=1,
        rules=tuple(
            SourceRule(
                positive=True,
                restrictions=True,
                version=GrantVersion(grant_id=f"fixture-{i}", revision=1, grant=grant),
            )
            for i, grant in enumerate(original["rights"])
        ),
    )
    await enroll(service, policy)
    access = SourcePolicyAccess(service)
    provider.snapshot_inspector.source_policy = access
    path = tmp_path / "configuration.json"
    path.write_text(config.model_dump_json())
    sessions = SimpleNamespace(
        retained_record=AsyncMock(),
        inspection_metadata=AsyncMock(return_value={}),
        observations=AsyncMock(return_value=()),
        permits=AsyncMock(return_value=()),
    )
    authorized = AuthorizedResearchTools(
        provider,
        sessions,
        path,
        config,
        source_policy=access,
        snapshot_release=library.digest,
        snapshot_locator_metadata=enabled,
    )
    scopes = authorized.access_scopes()

    async def change(kind):
        if kind == "revoke":
            await service.change(
                ADMIN,
                kind="REVOKE",
                expected_epoch=1,
                idempotency_key="revoke-uninspected",
                approval_ref="synthetic-approval",
                reason="Synthetic dispatch regression",
                revoke=(scopes[0].scope_ref,),
            )
        elif kind == "retire":
            following = SourcePolicy(policy_id=policy.policy_id, revision=2)
            await service.stage(ADMIN, following)
            await service.change(
                ADMIN,
                kind="ACTIVATE",
                expected_epoch=1,
                idempotency_key="retire-uninspected",
                approval_ref="synthetic-approval",
                reason="Synthetic enumeration withdrawal",
                policy=following,
            )
        elif kind == "expiry":
            provider.snapshot_inspector.clock = lambda: (
                original["rights"][0].expires_at + timedelta(seconds=1)
            )
        elif kind == "document-expiry":
            provider.snapshot_inspector.clock = lambda: (
                library.release.documents[0].expires_at + timedelta(seconds=1)
            )
        elif kind == "metadata":
            provider.snapshot_metadata.grant = lambda: None
        elif kind == "restore":
            witness.unavailable = True
        else:
            raise AssertionError(kind)

    return authorized, scopes, change


def guarded(delegate, authorized, check):
    return _AuthorizedResearchModel(
        delegate,
        SimpleNamespace(check=AsyncMock()),
        authorized,
        ADMIN,
        "synthetic-run",
        AsyncMock(),
        metadata_check=check,
    )


@pytest.mark.parametrize(
    "change_kind", ["revoke", "retire", "expiry", "document-expiry", "metadata", "restore"]
)
def test_projected_uninspected_title_is_denied_before_model_execution(tmp_path, change_kind):
    async def exercise():
        authorized, scopes, change = await authority(tmp_path)
        gateway, request, provider, operations, sessions = build()
        request = request.model_copy(
            update={
                "input_json": json.dumps(
                    {"source_scopes": [s.model_dump(mode="json") for s in scopes]}
                )
            }
        )

        async def check():
            await authorized.revalidate_locator_metadata(scopes)

        model = guarded(gateway, authorized, check)
        await change(change_kind)
        with pytest.raises(PortError, match="METADATA_STALE|SOURCE_POLICY_UNAVAILABLE"):
            await model.generate(request, Answer)
        assert provider.generate.await_count == 0
        assert operations.record is None and not sessions.reservations and not sessions.settlements

    asyncio.run(exercise())


def test_successful_durable_replay_is_fenced_without_changing_receipt_or_money(tmp_path):
    async def exercise():
        authorized, scopes, change = await authority(tmp_path)
        gateway, request, provider, operations, sessions = build()

        async def check():
            await authorized.revalidate_locator_metadata(scopes)

        gateway.provider.metadata_check = check  # Existing raw-attempt wrapper.
        model = guarded(gateway, authorized, check)
        await model.generate(request, Answer)
        await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        receipt = operations.record.model_dump_json()
        reservations, settlements = dict(sessions.reservations), dict(sessions.settlements)
        await change("revoke")
        with pytest.raises(PortError, match="METADATA_STALE"):
            await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert operations.record.model_dump_json() == receipt
        assert sessions.reservations == reservations and sessions.settlements == settlements

    asyncio.run(exercise())


@pytest.mark.parametrize("known_usage", [False, True])
def test_revocation_after_response_preserves_charge_and_blocks_output_and_another_attempt(
    tmp_path, known_usage
):
    async def exercise():
        authorized, scopes, change = await authority(tmp_path)
        gateway, request, provider, operations, sessions = build(
            usage=None if known_usage else ModelUsage()
        )

        async def check():
            await authorized.revalidate_locator_metadata(scopes)

        async def generate(request, output_type):
            await change("revoke")
            return provider.generate.return_value

        provider.generate.side_effect = generate
        gateway.provider.metadata_check = check
        model = guarded(gateway, authorized, check)
        for _ in range(2):
            with pytest.raises(PortError, match="METADATA_STALE"):
                await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert operations.record.status == "FAILED" and operations.record.result is None
        assert operations.record.error.model_execution.phase == "AFTER_RESPONSE"
        assert operations.record.attribution["provider_response_ref"] == "fixture-response"
        if known_usage:
            assert sessions.settlements == {request.operation_ref: 0.03}
        else:
            assert operations.record.attribution["financial_outcome"] == "UNRESOLVED"
            assert "cost_usd" not in operations.record.usage and not sessions.settlements

    asyncio.run(exercise())


def test_revocation_between_durable_claim_and_raw_attempt_retains_zero_charge_failure(tmp_path):
    async def exercise():
        authorized, scopes, change = await authority(tmp_path)
        gateway, request, provider, operations, sessions = build()

        async def check():
            await authorized.revalidate_locator_metadata(scopes)

        gateway.provider.metadata_check = check
        reserve = sessions.reserve

        async def revoke_after_reservation(*args):
            await reserve(*args)
            await change("revoke")

        sessions.reserve = revoke_after_reservation
        with pytest.raises(PortError, match="METADATA_STALE"):
            await guarded(gateway, authorized, check).generate(request, Answer)
        assert provider.generate.await_count == 0
        assert operations.record.operation_ref == request.operation_ref
        assert operations.record.status == "FAILED" and operations.record.result is None
        assert operations.record.error.model_execution.phase == "BEFORE_DISPATCH"
        assert sessions.settlements == {request.operation_ref: 0.0}

    asyncio.run(exercise())


def test_raw_attempt_and_nested_funded_dispatch_revalidate_after_projection(tmp_path):
    async def exercise():
        authorized, scopes, change = await authority(tmp_path)
        _, request, provider, _, _ = build()

        async def check():
            await authorized.revalidate_locator_metadata(scopes)

        async def nested(request, output_type):
            await change("revoke")
            await revalidate_model_dispatch_scope()
            return await provider.generate(request, output_type)

        model = guarded(SimpleNamespace(generate=nested), authorized, check)
        with pytest.raises(PortError, match="METADATA_STALE"):
            await model.generate(request, Answer)
        # A later technical invocation keeps the same identity and still cannot dispatch.
        with pytest.raises(PortError, match="METADATA_STALE") as error:
            await model.generate(request, Answer)
        assert error.value.error.model_execution.phase == "BEFORE_DISPATCH"
        assert provider.generate.await_count == 0

    asyncio.run(exercise())


def test_revocation_while_resolving_provider_credentials_cannot_reach_raw_adapter(tmp_path):
    async def exercise():
        authorized, scopes, change = await authority(tmp_path)
        _, request, raw, _, _ = build()
        raw.last_response_metadata = {}
        row = {"provider": "openai", "model_id": "gpt-6-sol", "enabled": True}

        async def credential(provider):
            await change("revoke")
            return SecretStr("synthetic-test-credential")

        selected = DatabaseControlledModel(
            SimpleNamespace(active=AsyncMock(return_value=row), require_active=AsyncMock()),
            secret_store=SimpleNamespace(get=credential),
        )
        selected.adapter = lambda *args: raw

        async def check():
            await authorized.revalidate_locator_metadata(scopes)

        with pytest.raises(PortError, match="METADATA_STALE"):
            await guarded(selected, authorized, check).generate(request, Answer)
        assert raw.generate.await_count == 0

    asyncio.run(exercise())


def test_late_provider_hook_does_not_reenter_existing_funding_scope():
    async def exercise():
        _, request, raw, _, _ = build()
        raw.last_response_metadata = {}
        row = {"provider": "openai", "model_id": "gpt-6-sol", "enabled": True}
        selected = DatabaseControlledModel(
            SimpleNamespace(active=AsyncMock(return_value=row), require_active=AsyncMock()),
            secret_store=SimpleNamespace(
                get=AsyncMock(return_value=SecretStr("synthetic-test-credential"))
            ),
        )
        selected.adapter = lambda *args: raw
        funding_check = AsyncMock(side_effect=AssertionError("funding lock already held"))
        async with model_dispatch_scope(funding_check):
            await selected.generate(request, Answer)
        funding_check.assert_not_awaited()
        assert raw.generate.await_count == 1

    asyncio.run(exercise())


@pytest.mark.parametrize("enabled", [False, True])
@pytest.mark.parametrize("source_access", [False, True])
@pytest.mark.parametrize("withdraw", [False, True])
def test_actual_execution_wires_metadata_guard_and_preserves_legacy(
    monkeypatch, tmp_path, enabled, source_access, withdraw
):
    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        authorized, _, change = await authority(tmp_path, enabled=enabled)
        for name in (
            "catalog",
            "access_scopes",
            "replay_scopes",
            "source_access",
            "revalidate_locator_metadata",
        ):
            setattr(execution.tools, name, getattr(authorized, name))
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "input": {
                            **launch.start.input,
                            "research_capabilities": research_capability_snapshot(
                                snapshot_locator_metadata=enabled, source_access=source_access
                            ),
                            "source_binding": {
                                "mode": "SNAPSHOT",
                                "release_sha256": authorized.snapshot_release,
                            },
                        }
                    }
                )
            }
        )
        sessions.value = launch
        record = await runtime_record(execution, launch, observations)
        revoked = False

        async def revalidate_evidence(principal, ref):
            nonlocal revoked
            if (
                withdraw
                and not revoked
                and any(e.kind == "action.started" for e in sessions.events)
            ):
                await change("revoke")
                revoked = True

        execution.tools.revalidate_evidence = revalidate_evidence
        if enabled and withdraw:
            with pytest.raises(PortError, match="METADATA_STALE"):
                await execution.step(record)
            assert not model.calls and sessions.finished is None
        else:
            assert (await execution.step(record)).result_ref
            assert sessions.finished and len(model.calls) == 3
            assert ("Local replay title" in model.calls[0].input_json) is enabled

    asyncio.run(exercise())


def test_execution_cannot_replay_success_without_the_outer_metadata_guard(monkeypatch, tmp_path):
    from pib.bootstrap import research_execution as module
    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        authorized, _, change = await authority(tmp_path)
        for name in (
            "catalog",
            "access_scopes",
            "replay_scopes",
            "source_access",
            "revalidate_locator_metadata",
        ):
            setattr(execution.tools, name, getattr(authorized, name))
        launch = launch.model_copy(
            update={
                "start": launch.start.model_copy(
                    update={
                        "input": {
                            **launch.start.input,
                            "research_capabilities": research_capability_snapshot(),
                            "source_binding": {
                                "mode": "SNAPSHOT",
                                "release_sha256": authorized.snapshot_release,
                            },
                        }
                    }
                )
            }
        )
        sessions.value = launch
        record = await runtime_record(execution, launch, observations)

        class Replay:
            async def generate(self, request, output_type):
                # Cached success bypasses kwargs["provider"] entirely.
                response = await model.generate(request, output_type)
                await change("revoke")
                return response

        monkeypatch.setattr(module, "DurableModelGateway", lambda **kwargs: Replay())
        with pytest.raises(PortError, match="METADATA_STALE"):
            await execution.step(record)
        assert len(model.calls) == 1  # No synthesis/review after the invalid replay.
        assert sessions.finished is None

    asyncio.run(exercise())
