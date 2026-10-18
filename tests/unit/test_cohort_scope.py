"""Scope and single-attempt protection for the opt-in cohort composition."""

import asyncio

import pytest

from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest, Principal
from scripts import local_test_stack as stack
from tests.local_cohort.support import PERSONAS, Authentication, Authorization
from tests.unit.test_local_test_stack import manifest


def test_cohort_authentication_and_authorization_fail_closed() -> None:
    async def exercise() -> None:
        auth, policy = Authentication("owned"), Authorization("owned")
        for p in PERSONAS:
            principal = await auth.authenticate(p["token"])
            assert (
                await policy.authorize(
                    AuthorizationRequest(
                        principal=principal,
                        action="pii.knowledge.manage",
                        resource_ref="knowledge:owner",
                    )
                )
            ).allowed
        for token in ("owner", "foreign", "", "per-unknown-09"):
            with pytest.raises(PortError):
                await auth.authenticate(token)
        for principal in (
            Principal(user_id="runtime-test:other:" + PERSONAS[0]["token"]),
            Principal(user_id="runtime-test:owned:" + PERSONAS[0]["token"], tenant_id="foreign"),
        ):
            assert not (
                await policy.authorize(
                    AuthorizationRequest(
                        principal=principal, action="pii.knowledge.retrieve", resource_ref="task"
                    )
                )
            ).allowed
        own = await auth.authenticate(PERSONAS[0]["token"])
        assert not (
            await policy.authorize(
                AuthorizationRequest(principal=own, action="pii.unsupported", resource_ref="task")
            )
        ).allowed

    asyncio.run(exercise())


def test_restart_requires_completed_cohort_before_dispatch(monkeypatch, tmp_path) -> None:
    calls = []
    monkeypatch.setattr(stack, "docker", lambda *a, **k: calls.append(a))
    for profile, result in (
        ("boundary-v1", "passed"),
        ("cohort-v1", "failed"),
        ("cohort-v1", "UNKNOWN"),
    ):
        m = manifest()
        m.update(profile=profile, test_result=result)
        with pytest.raises(stack.Rejected):
            stack.run(tmp_path, m, after_restart=True)
    assert calls == []


def test_unknown_profile_is_rejected() -> None:
    m = manifest()
    m["profile"] = "arbitrary-suite"
    with pytest.raises(stack.Rejected):
        stack.validate_manifest(m)
