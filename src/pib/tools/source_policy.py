"""PII-owned source authority contracts; revisions never constitute funding authority."""

from typing import Literal

from pydantic import AwareDatetime, Field, StrictBool, model_validator

from pib.core.types import Contract
from pib.runtime.policy import fingerprint
from pib.tools.research import SourceRightsGrant


class PolicyUnavailable(Exception):
    """Missing or uncertain authority; never a definitive rights revocation."""


class PolicyConflict(Exception):
    """Immutable identity collision or stale transition."""


class GrantVersion(Contract):
    grant_id: str = Field(min_length=1, max_length=128)
    revision: int = Field(gt=0, le=2**63 - 1, strict=True)
    grant: SourceRightsGrant

    @property
    def digest(self) -> str:
        return fingerprint(self.model_dump(mode="json"))


class SourceRule(Contract):
    version: GrantVersion
    positive: StrictBool
    restrictions: StrictBool

    @property
    def has_restrictions(self) -> bool:
        g = self.version.grant
        return not (g.allow_fetch and g.allow_retain and g.allow_display)


class SourcePolicy(Contract):
    version: Literal["source-policy-v0.1"] = "source-policy-v0.1"
    policy_id: str = Field(min_length=1, max_length=128)
    revision: int = Field(gt=0, le=2**63 - 1, strict=True)
    rules: tuple[SourceRule, ...] = Field(default=(), max_length=100)

    @model_validator(mode="after")
    def bounded(self) -> "SourcePolicy":
        refs = [r.version.grant.rights_ref for r in self.rules]
        if len(set(refs)) != len(refs) or len(self.model_dump_json().encode()) > 131072:
            raise ValueError("Duplicate or oversized source policy")
        return self

    @property
    def digest(self) -> str:
        return fingerprint(self.model_dump(mode="json"))

    def restrictions_preserved(self, target: "SourcePolicy") -> bool:
        """Retirement cannot implicitly discard any restrictive legacy field."""
        following = {r.version.digest for r in target.rules if r.restrictions}
        return all(
            r.version.digest in following
            for r in self.rules
            if r.restrictions and r.has_restrictions
        )


class SourcePolicyAuthority(Contract):
    installation_id: str = Field(min_length=1, max_length=128)
    witness_store_id: str = Field(min_length=1, max_length=128)
    programme_ref: str = Field(min_length=1, max_length=128)
    programme_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    baseline_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    tenant_id: str | None
    approval_ref: str = Field(min_length=1, max_length=512)


class PolicyState(Contract):
    authority: SourcePolicyAuthority
    epoch: int = Field(ge=1, le=2**63 - 1, strict=True)
    policy: SourcePolicy
    revoked: tuple[str, ...] = ()
    transition_id: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def unique_revocations(self) -> "PolicyState":
        if tuple(sorted(set(self.revoked))) != self.revoked:
            raise ValueError("Revocations must be unique and ordered")
        return self

    @property
    def digest(self) -> str:
        return fingerprint(self.model_dump(mode="json"))


class PolicyTransition(Contract):
    command_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    kind: Literal["ENROLL", "ACTIVATE", "REVOKE"]
    previous_digest: str | None
    state: PolicyState
    actor: str = Field(min_length=1, max_length=512)
    tenant_id: str | None
    approval_ref: str = Field(min_length=1, max_length=512)
    reason: str = Field(min_length=1, max_length=1000)
    restriction_change: bool = False
    created_at: AwareDatetime

    @property
    def digest(self) -> str:
        return fingerprint(self.model_dump(mode="json"))


class SourceAccessObservation(Contract):
    version: Literal["research-source-access-v0.1"] = "research-source-access-v0.1"
    settings_version: int = Field(ge=0, strict=True)
    observed_at: AwareDatetime
    public_fetch: bool
    public_inspect: bool
    public_store: bool
    readiness: Literal["CURRENT", "UNAVAILABLE"]
    policy_id: str | None = None
    policy_revision: int | None = None
    activation_epoch: int | None = None
    policy_digest: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    catalogue: Literal["NOT_ENUMERATED", "BOUNDED_LOCATORS"]
    exhaustive: Literal[False] = False
