"""Synthetic source authority and crash controls; no live IAM/provider evidence."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

from pib.application.source_policy import SourcePolicyService
from pib.identity.models import Principal
from pib.runtime.policy import fingerprint
from pib.tools.research import SourceRightsGrant
from pib.tools.source_policy import (
    GrantVersion,
    PolicyConflict,
    PolicyUnavailable,
    SourcePolicy,
    SourcePolicyAuthority,
    SourceRule,
)

ADMIN = Principal(user_id="synthetic-operator", tenant_id="synthetic-tenant", roles=("ADMIN",))


def policy_fixture():
    grant = SourceRightsGrant(
        rights_ref="synthetic-source-v1",
        host="source.example",
        path_prefix="/",
        expires_at=datetime.now(UTC) + timedelta(days=2),
        retention_until=datetime.now(UTC) + timedelta(days=2),
        allow_fetch=True,
        allow_retain=True,
        allow_display=True,
        attribution_notice="Synthetic original fixture",
        acquisition_origin="CONTROLLED_FIXTURE",
    )
    policy = SourcePolicy(
        policy_id="synthetic-policy",
        revision=1,
        rules=(
            SourceRule(
                positive=True,
                restrictions=True,
                version=GrantVersion(grant_id="synthetic-source", revision=1, grant=grant),
            ),
        ),
    )
    authority = SourcePolicyAuthority(
        installation_id="synthetic-installation",
        witness_store_id="synthetic-store",
        programme_ref="synthetic-programme",
        programme_fingerprint=fingerprint("synthetic-programme"),
        baseline_digest=fingerprint([grant.model_dump(mode="json")]),
        tenant_id=ADMIN.tenant_id,
        approval_ref="synthetic-approval",
    )
    repo = MemoryPolicies()
    witness = MemoryWitness(authority)
    return (
        SourcePolicyService(repo, witness, authority, recovery_check=AsyncMock(return_value=True)),
        repo,
        witness,
        policy,
    )


class MemoryPolicies:
    def __init__(self):
        self.state = None
        self.versions = {}
        self.policies = {}
        self.manifests = {}
        self.transitions = {}
        self.fail = False
        self.programme_ok = True

    async def programme_matches(self, authority):
        return self.programme_ok

    async def stage(self, policy):
        if policy.digest != self.policies.setdefault(
            (policy.policy_id, policy.revision), policy.digest
        ):
            raise PolicyConflict("Policy collision")
        for r in policy.rules:
            v = r.version
            for old in self.versions.values():
                if (old.grant_id, old.revision) == (v.grant_id, v.revision) and old != v:
                    raise PolicyConflict("Grant collision")
            if self.versions.setdefault(v.grant.rights_ref, v) != v:
                raise PolicyConflict("Reference collision")
        self.manifests[policy.policy_id, policy.revision] = policy

    async def current(self, programme_ref):
        return self.state

    async def staged(self, policy_id, revision):
        return self.manifests.get((policy_id, revision))

    async def archived(self, rights_ref):
        return self.versions.get(rights_ref)

    async def transition(self, transition_id):
        return self.transitions.get(transition_id)

    async def command(self, key):
        return next((t for t in self.transitions.values() if t.command_key == key), None)

    async def commit(self, transition):
        if self.fail:
            raise PolicyUnavailable("Synthetic interrupted database commit")
        prior = self.transitions.get(transition.state.transition_id)
        if prior:
            if prior != transition:
                raise PolicyConflict("Transition collision")
            return
        if (self.state.digest if self.state else None) != transition.previous_digest:
            raise PolicyConflict("CAS conflict")
        self.transitions[transition.state.transition_id] = transition
        self.state = transition.state


class MemoryWitness:
    def __init__(self, authority):
        self.authority = authority
        self.head = None
        self.prepared = None
        self.receipts = []
        self.versions = {}
        self.unavailable = False
        self.fail_finish = False

    @contextmanager
    def guard(self, *, exclusive=False):
        if self.unavailable:
            raise PolicyUnavailable("Synthetic witness outage")
        yield

    def verify(self, state, authority):
        if authority != self.authority or self.prepared is not None or state != self.head:
            raise PolicyUnavailable("Witness mismatch/pending")

    def pending(self):
        return self.prepared

    def prepare(self, transition):
        if self.prepared:
            raise PolicyUnavailable("Pending")
        assert transition.previous_digest == (self.head.digest if self.head else None)
        self.prepared = transition
        for r in transition.state.policy.rules:
            self.versions[r.version.grant.rights_ref] = r.version

    def committed(self, transition):
        if self.fail_finish:
            raise PolicyUnavailable("Synthetic external commit interrupted")
        assert self.prepared == transition
        self.head = transition.state
        self.receipts.append(transition)
        self.prepared = None

    def history(self):
        return tuple(self.receipts)

    def state(self):
        if self.unavailable or self.prepared is not None:
            raise PolicyUnavailable("Witness unavailable")
        return self.head

    def archived(self, ref):
        if ref not in self.versions:
            raise PolicyUnavailable("Missing archive")
        return self.versions[ref]

    def archived_key(self, key):
        for ref, version in self.versions.items():
            if fingerprint(ref) == key:
                return version
        raise PolicyUnavailable("Missing archive")


async def enroll(service, policy):
    return await service.change(
        ADMIN,
        approval_ref="synthetic-source-policy-approval",
        kind="ENROLL",
        expected_epoch=0,
        idempotency_key="synthetic-enrollment",
        reason="Synthetic explicit enrollment",
        policy=policy,
    )
