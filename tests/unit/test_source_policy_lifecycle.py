"""Source-policy lifecycle and exact capability/control-path regressions; no live calls."""

import asyncio
import itertools
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.adapters.research_tools.http import PublicSourceInspector, SourceDenied
from pib.application.capabilities import CapabilitySettings
from pib.application.models import ProductError
from pib.application.source_policy import SourcePolicyAccess
from pib.identity.models import Principal
from pib.tools.source_policy import (
    GrantVersion,
    PolicyConflict,
    PolicyUnavailable,
    SourcePolicy,
    SourceRule,
)
from tests.source_policy_support import ADMIN, enroll, policy_fixture


def run(coro):
    return asyncio.run(coro)


@pytest.mark.parametrize("transition", ["add", "retire", "update", "revoke"])
def test_future_and_historical_authority_are_distinct(transition):
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        grant = policy.rules[0].version.grant
        inspector = PublicSourceInspector(
            lambda: (grant,), source_policy=SourcePolicyAccess(service)
        )
        assert (
            await inspector.operation_permission("https://source.example/doc", "fetch")
        ).basis == "SOURCE_RIGHTS"
        if transition == "revoke":
            await service.change(
                ADMIN,
                approval_ref="synthetic-source-policy-approval",
                kind="REVOKE",
                expected_epoch=1,
                idempotency_key="revoke",
                reason="Explicit synthetic revocation",
                revoke=(grant.rights_ref,),
            )
        else:
            rules = (
                ()
                if transition == "retire"
                else (
                    SourceRule(
                        positive=True,
                        restrictions=True,
                        version=GrantVersion(
                            grant_id="synthetic-addition"
                            if transition == "add"
                            else "synthetic-source",
                            revision=2,
                            grant=grant.model_copy(
                                update={
                                    "rights_ref": "synthetic-source-v2",
                                    "host": "added.example" if transition == "add" else grant.host,
                                }
                            ),
                        ),
                    ),
                )
            )
            if transition == "add":
                rules = (*policy.rules, *rules)
            target = SourcePolicy(policy_id=policy.policy_id, revision=2, rules=rules)
            await service.stage(ADMIN, target)
            assert (await service.read()).policy == policy
            if transition == "add":
                with pytest.raises(SourceDenied):
                    await inspector.operation_permission("https://added.example/doc", "fetch")
            await service.change(
                ADMIN,
                approval_ref="synthetic-source-policy-approval",
                kind="ACTIVATE",
                expected_epoch=1,
                idempotency_key=transition,
                reason="Synthetic future-only change",
                policy=target,
            )
        if transition == "retire":
            with pytest.raises(SourceDenied):
                await inspector.operation_permission("https://source.example/doc", "fetch")
        elif transition in {"add", "update"}:
            fresh = await inspector.operation_permission(
                "https://added.example/doc"
                if transition == "add"
                else "https://source.example/doc",
                "fetch",
            )
            assert (
                fresh.authorization_ref == "synthetic-source-v2" and fresh.source_policy.epoch == 2
            )
        if transition == "revoke":
            with pytest.raises(SourceDenied):
                inspector.retained_permission(
                    "https://source.example/doc", grant.rights_ref, display=True
                )
        else:
            inspector.retained_permission(
                "https://source.example/doc", grant.rights_ref, display=True
            )
        assert witness.head == repo.state

    run(scenario())


@pytest.mark.parametrize("flags", tuple(itertools.product((False, True), repeat=3)))
def test_empty_active_policy_respects_each_public_operation(flags):
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="retire",
            reason="Retire positive grant",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        settings = CapabilitySettings(
            **dict(
                zip(
                    (
                        "allow_fetch_all_public",
                        "allow_inspect_all_public",
                        "allow_store_all_public",
                    ),
                    flags,
                    strict=True,
                )
            )
        )
        inspector = PublicSourceInspector(
            lambda: (),
            source_policy=SourcePolicyAccess(service),
            capabilities=SimpleNamespace(current=AsyncMock(return_value=settings)),
        )
        for operation, allowed in zip(("fetch", "inspect", "store"), flags, strict=True):
            if allowed:
                p = await inspector.operation_permission("https://unlisted.example/doc", operation)
                assert p.basis == "ADMIN_PUBLIC" and p.source_policy.epoch == 2
            else:
                with pytest.raises(SourceDenied):
                    await inspector.operation_permission("https://unlisted.example/doc", operation)

    run(scenario())


@pytest.mark.parametrize("phase", ["before_database", "before_external_commit"])
def test_incomplete_transition_requires_explicit_forward_reconciliation(phase):
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        repo.fail = phase == "before_database"
        witness.fail_finish = phase == "before_external_commit"
        with pytest.raises(PolicyUnavailable):
            await enroll(service, policy)
        assert witness.prepared is not None
        with pytest.raises(PolicyUnavailable):
            await service.read()
        repo.fail = witness.fail_finish = False
        await service.reconcile(ADMIN)
        assert (await service.read()).epoch == 1
        assert len(repo.transitions) == 1

    run(scenario())


@pytest.mark.parametrize("restore_before", ["enroll", "retire", "revoke"])
def test_independent_witness_detects_old_database_and_recovers_exact_control(restore_before):
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        before = None
        await enroll(service, policy)
        if restore_before != "enroll":
            before = repo.state
            if restore_before == "retire":
                await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
                await service.change(
                    ADMIN,
                    approval_ref="synthetic-source-policy-approval",
                    kind="ACTIVATE",
                    expected_epoch=1,
                    idempotency_key="retire",
                    reason="Retire",
                    policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
                )
            else:
                await service.change(
                    ADMIN,
                    approval_ref="synthetic-source-policy-approval",
                    kind="REVOKE",
                    expected_epoch=1,
                    idempotency_key="revoke",
                    reason="Revoke",
                    revoke=(policy.rules[0].version.grant.rights_ref,),
                )
        expected = repo.state
        repo.state = before
        repo.transitions = {
            k: t for k, t in repo.transitions.items() if before and t.state.epoch <= before.epoch
        }
        with pytest.raises(PolicyUnavailable):
            await service.read()
        await service.reconcile(ADMIN)
        assert await service.read() == expected

    run(scenario())


def test_outage_is_unavailable_and_recovery_does_not_revoke():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        original = repo.state
        witness.unavailable = True
        with pytest.raises(PolicyUnavailable):
            await service.read()
        assert repo.state == original and repo.state.revoked == ()
        witness.unavailable = False
        assert await service.read() == original

    run(scenario())


def test_authority_idempotency_collisions_and_funding_binding():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        for principal in (
            Principal(user_id="user", tenant_id=ADMIN.tenant_id),
            Principal(user_id="admin", tenant_id="other", roles=("ADMIN",)),
        ):
            with pytest.raises(ProductError):
                await service.stage(principal, policy)
        first = await enroll(service, policy)
        assert await enroll(service, policy) == first
        with pytest.raises(PolicyConflict):
            await service.change(
                ADMIN,
                approval_ref="synthetic-source-policy-approval",
                kind="ENROLL",
                expected_epoch=0,
                idempotency_key="synthetic-enrollment",
                reason="Changed content",
                policy=policy,
            )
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
        repo.programme_ok = False
        with pytest.raises(PolicyUnavailable):
            await service.read()
        assert repo.state.authority == service.authority

    run(scenario())


def test_activate_requires_exact_staged_revision_without_implicit_writes():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        # Enrollment intentionally imports the exact baseline without separate staging.
        first = await enroll(service, policy)
        target = SourcePolicy(policy_id=policy.policy_id, revision=2)
        command = dict(
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="explicit-activation",
            reason="Retire only after reviewable staging",
            approval_ref="synthetic-source-policy-approval",
            policy=target,
        )
        before = (dict(repo.policies), dict(repo.versions), dict(repo.transitions))
        with pytest.raises(PolicyConflict, match="already-staged"):
            await service.change(ADMIN, **command)
        assert (repo.policies, repo.versions, repo.transitions) == before
        assert await service.read() == first.state and witness.pending() is None
        assert await service.stage(ADMIN, target) == target.digest
        assert await service.read() == first.state  # Staging alone is not activation.

        # A colliding revision must neither replace the archive nor become activatable.
        mismatch = target.model_copy(update={"rules": policy.rules})
        with pytest.raises(PolicyConflict):
            await service.stage(ADMIN, mismatch)
        with pytest.raises(PolicyConflict, match="already-staged"):
            await service.change(ADMIN, **{**command, "policy": mismatch})
        assert await service.read() == first.state and witness.pending() is None
        result = await service.change(ADMIN, **command)
        assert result.state.policy == target and result.state.epoch == 2
        assert await service.change(ADMIN, **command) == result
        assert len(repo.transitions) == 2 and len(witness.receipts) == 2
        with pytest.raises(PolicyConflict, match="Idempotency"):
            await service.change(ADMIN, **{**command, "reason": "Changed command"})
        with pytest.raises(PolicyConflict, match="Stale"):
            await service.change(ADMIN, **{**command, "idempotency_key": "new-stale-key"})
        assert await service.read() == result.state

    run(scenario())


@pytest.mark.parametrize(
    "principal",
    (
        Principal(user_id="ordinary", tenant_id=ADMIN.tenant_id, roles=("USER",)),
        Principal(user_id="foreign-admin", tenant_id="other", roles=("ADMIN",)),
        Principal(user_id="unprivileged", tenant_id=ADMIN.tenant_id),
    ),
)
def test_staged_target_does_not_confer_activation_authority(principal):
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        first = await enroll(service, policy)
        target = SourcePolicy(policy_id=policy.policy_id, revision=2)
        await service.stage(ADMIN, target)
        with pytest.raises(ProductError):
            await service.change(
                principal,
                kind="ACTIVATE",
                expected_epoch=1,
                idempotency_key="unauthorized-activation",
                reason="Staging cannot confer operator authority",
                approval_ref="synthetic-source-policy-approval",
                policy=target,
            )
        assert await service.read() == first.state
        assert len(repo.transitions) == 1 and witness.pending() is None

    run(scenario())


def test_locator_hint_bound_does_not_truncate_active_permission_rules():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        grant = policy.rules[0].version.grant
        rules = tuple(
            SourceRule(
                positive=True,
                restrictions=True,
                version=GrantVersion(
                    grant_id=f"synthetic-added-{i}",
                    revision=1,
                    grant=grant.model_copy(
                        update={
                            "rights_ref": f"synthetic-added-{i}:v1",
                            "host": f"source{i}.example",
                        }
                    ),
                ),
            )
            for i in range(1, 100)
        )
        target = SourcePolicy(policy_id=policy.policy_id, revision=2, rules=(*policy.rules, *rules))
        await service.stage(ADMIN, target)
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="large-manifest",
            reason="All active rules remain operative beyond the model hint bound",
            approval_ref="synthetic-source-policy-approval",
            policy=target,
        )
        inspector = PublicSourceInspector(lambda: (), source_policy=SourcePolicyAccess(service))
        permission = await inspector.operation_permission("https://source99.example/doc", "fetch")
        assert permission.authorization_ref == "synthetic-added-99:v1"
        assert len((await service.read()).policy.rules) == 100

    run(scenario())


def test_admin_retention_survives_flags_off_and_unrelated_positive_retirement():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        settings = SimpleNamespace(
            current=AsyncMock(
                return_value=CapabilitySettings(
                    version=7,
                    allow_fetch_all_public=True,
                    allow_inspect_all_public=True,
                    allow_store_all_public=True,
                )
            )
        )
        inspector = PublicSourceInspector(
            lambda: (), source_policy=SourcePolicyAccess(service), capabilities=settings
        )
        url = "https://unlisted.example/doc"
        permissions = tuple(
            [
                await inspector.operation_permission(url, operation)
                for operation in ("fetch", "inspect", "store")
            ]
        )
        settings.current.return_value = CapabilitySettings(version=8)
        target = SourcePolicy(policy_id=policy.policy_id, revision=2)
        await service.stage(ADMIN, target)
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="retire-unrelated",
            reason="Retirement does not relabel original Admin retention",
            approval_ref="synthetic-source-policy-approval",
            policy=target,
        )
        original = permissions[-1]
        inspector.retained_permission(
            url, original.authorization_ref, display=False, permissions=permissions
        )
        assert original.basis == "ADMIN_PUBLIC" and original.source_policy.epoch == 1
        with pytest.raises(SourceDenied):
            inspector.retained_permission(
                url, original.authorization_ref, display=True, permissions=permissions
            )
        with pytest.raises(SourceDenied):
            await inspector.operation_permission(url, "store")

    run(scenario())


def test_retirement_preserves_negative_bits_and_expired_original_deadline():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        restricted = policy.rules[0].version.grant.model_copy(update={"allow_display": False})
        rule = SourceRule(
            positive=True,
            restrictions=True,
            version=GrantVersion(grant_id="restrictive", revision=1, grant=restricted),
        )
        policy = SourcePolicy(policy_id="restricted", revision=1, rules=(rule,))
        from pib.runtime.policy import fingerprint

        authority = service.authority.model_copy(
            update={"baseline_digest": fingerprint([restricted.model_dump(mode="json")])}
        )
        service.authority = witness.authority = authority
        await enroll(service, policy)
        with pytest.raises(PolicyConflict):
            await service.change(
                ADMIN,
                approval_ref="synthetic-source-policy-approval",
                kind="ACTIVATE",
                expected_epoch=1,
                idempotency_key="bad-retire",
                reason="Cannot discard negative bit",
                policy=SourcePolicy(policy_id="restricted", revision=2),
            )
        target = SourcePolicy(
            policy_id="restricted", revision=2, rules=(rule.model_copy(update={"positive": False}),)
        )
        await service.stage(ADMIN, target)
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="retire",
            reason="Keep restriction",
            policy=target,
        )
        inspector = PublicSourceInspector(lambda: (), source_policy=SourcePolicyAccess(service))
        inspector.retained_permission(
            "https://source.example/doc", restricted.rights_ref, display=False
        )
        with pytest.raises(SourceDenied):
            inspector.retained_permission(
                "https://source.example/doc", restricted.rights_ref, display=True
            )
        inspector.clock = lambda: datetime.now(UTC) + timedelta(days=4)
        with pytest.raises(SourceDenied):
            inspector.retained_permission(
                "https://source.example/doc", restricted.rights_ref, display=False
            )

    run(scenario())


def test_future_only_reduced_rights_do_not_become_positive_permission_or_historical_revocation():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        original = policy.rules[0].version.grant
        reduced = original.model_copy(
            update={
                "rights_ref": "synthetic-source-v2",
                "allow_fetch": False,
                "allow_display": False,
            }
        )
        rule = SourceRule(
            positive=True,
            restrictions=False,
            version=GrantVersion(grant_id="synthetic-source", revision=2, grant=reduced),
        )
        target = SourcePolicy(policy_id=policy.policy_id, revision=2, rules=(rule,))
        await service.stage(ADMIN, target)
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="future-only",
            reason="Future grant only, not a source-wide prohibition",
            policy=target,
            approval_ref="synthetic-source-policy-approval",
        )
        inspector = PublicSourceInspector(lambda: (), source_policy=SourcePolicyAccess(service))
        with pytest.raises(SourceDenied):
            await inspector.operation_permission("https://source.example/doc", "fetch")
        assert (
            await inspector.operation_permission("https://source.example/doc", "store")
        ).basis == "SOURCE_RIGHTS"
        inspector.retained_permission(
            "https://source.example/doc", original.rights_ref, display=True
        )
        assert not inspector.display_allowed("https://source.example/doc")
        inspector.capabilities = SimpleNamespace(
            current=AsyncMock(return_value=CapabilitySettings(allow_fetch_all_public=True))
        )
        assert (
            await inspector.operation_permission("https://source.example/doc", "fetch")
        ).basis == "ADMIN_PUBLIC"

    run(scenario())


def test_activation_during_settings_lookup_cannot_hide_a_new_restriction():
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        grant = policy.rules[0].version.grant
        restricted = grant.model_copy(
            update={"rights_ref": "synthetic-restriction-v2", "allow_fetch": False}
        )
        target = SourcePolicy(
            policy_id=policy.policy_id,
            revision=2,
            rules=(
                SourceRule(
                    positive=True,
                    restrictions=True,
                    version=GrantVersion(grant_id="synthetic-source", revision=2, grant=restricted),
                ),
            ),
        )

        async def current():
            await service.stage(ADMIN, target)
            await service.change(
                ADMIN,
                kind="ACTIVATE",
                expected_epoch=1,
                idempotency_key="during-settings",
                approval_ref="synthetic-source-policy-approval",
                reason="New explicit restriction",
                policy=target,
            )
            return CapabilitySettings(allow_fetch_all_public=True)

        inspector = PublicSourceInspector(lambda: (), source_policy=SourcePolicyAccess(service))
        inspector.capabilities = SimpleNamespace(current=current)
        with pytest.raises(SourceDenied, match="Explicit source restriction"):
            await inspector.operation_permission("https://source.example/doc", "fetch")

    run(scenario())
