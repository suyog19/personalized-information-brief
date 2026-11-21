"""Installation capability availability, separate from task and financial authority."""

from typing import Protocol

from pydantic import Field, StrictBool, model_validator

from pib.core.types import Contract
from pib.identity.models import Principal

FLAGS = (
    "allow_fetch_all_public",
    "allow_inspect_all_public",
    "allow_store_all_public",
    "enable_brief_composition",
    "enable_recurring_monitoring",
    "enable_world_knowledge",
    "enable_attention_intelligence",
    "enable_personalized_research",
    "enable_feedback_adaptation",
    "continue_after_review_rejection",
)


class CapabilitySettings(Contract):
    version: int = Field(default=0, ge=0, strict=True)
    allow_fetch_all_public: StrictBool = False
    allow_inspect_all_public: StrictBool = False
    allow_store_all_public: StrictBool = False
    enable_brief_composition: StrictBool = False
    enable_recurring_monitoring: StrictBool = False
    enable_world_knowledge: StrictBool = False
    enable_attention_intelligence: StrictBool = False
    enable_personalized_research: StrictBool = False
    enable_feedback_adaptation: StrictBool = False
    continue_after_review_rejection: StrictBool = Field(default=False, exclude_if=lambda v: not v)


class CapabilityPatch(Contract):
    expected_version: int = Field(ge=0, strict=True)
    allow_fetch_all_public: StrictBool | None = None
    allow_inspect_all_public: StrictBool | None = None
    allow_store_all_public: StrictBool | None = None
    enable_brief_composition: StrictBool | None = None
    enable_recurring_monitoring: StrictBool | None = None
    enable_world_knowledge: StrictBool | None = None
    enable_attention_intelligence: StrictBool | None = None
    enable_personalized_research: StrictBool | None = None
    enable_feedback_adaptation: StrictBool | None = None
    continue_after_review_rejection: StrictBool | None = None

    @model_validator(mode="after")
    def nonempty_boolean_patch(self) -> "CapabilityPatch":
        fields = self.model_fields_set - {"expected_version"}
        if not fields or any(getattr(self, name) is None for name in fields):
            raise ValueError("Supply at least one Boolean capability setting")
        return self


class CapabilityReader(Protocol):
    async def current(self) -> CapabilitySettings: ...


class DisabledCapabilities:
    """Safe default for compositions without a configured settings repository."""

    async def current(self) -> CapabilitySettings:
        return CapabilitySettings()


class CapabilityAdministration(CapabilityReader, Protocol):
    async def read(self, principal: Principal) -> CapabilitySettings: ...
    async def update(self, principal: Principal, patch: CapabilityPatch) -> CapabilitySettings: ...
