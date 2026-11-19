"""Version-bound research launch, approved programme and observable records."""

from datetime import datetime
from re import fullmatch
from typing import Any, Literal, Protocol

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.conversation import FocusedInvestigationScope
from pib.core.pdf import PdfPageProvenance
from pib.core.research_review import ResearchCompletion as ResearchCompletion
from pib.core.snapshots import SnapshotProvenance
from pib.core.types import Contract, PositiveInt, Reference
from pib.identity.models import Principal
from pib.model.capacity import OutputCapacityPolicy
from pib.persistence.research import ResearchAdmission, ResearchStorageRecord
from pib.runtime.models import ResourceLimits, StartRequest
from pib.runtime.policy import fingerprint
from pib.tools.research import SourceOperationPermission

ACADEMIC_DEMO_CORRECTION_PROFILE: Literal["academic-demo-correction-v0.1"] = (
    "academic-demo-correction-v0.1"
)
ACADEMIC_DEMO_CORRECTION_LIMITS = {
    "max_total_tokens": 5_000_000,
    "max_model_calls": 60,
    "max_steps": 50,
    "max_cost_usd": 12,
}


class ResearchToolAllocation(Contract):
    """Immutable ordinary/recovery quotas within the existing global tool limit."""

    version: Literal["research-tool-allocation-v0.1"] = "research-tool-allocation-v0.1"
    initial_tool_calls: int = Field(ge=1, le=30, strict=True)
    recovery_tool_calls: int = Field(ge=1, le=3, strict=True)


class ResearchProgram(Contract):
    tool_allocation: ResearchToolAllocation | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    specialization_skill_ids: tuple[str, ...] = Field(
        default=(), max_length=8, exclude_if=lambda v: not v
    )
    program_ref: str = Field(min_length=1, max_length=128)
    approval_ref: str = Field(min_length=1, max_length=512)
    approved_budget_usd: float = Field(gt=0, allow_inf_nan=False)
    uat_reserve_usd: float = Field(ge=0, allow_inf_nan=False)
    expires_at: AwareDatetime
    model_provider: str
    model: str
    input_token_price_usd: float = Field(gt=0, allow_inf_nan=False)
    output_token_price_usd: float = Field(gt=0, allow_inf_nan=False)
    tariff_ref: str
    provider_rights_ref: str
    source_policy_ref: str
    limits: ResourceLimits
    stage: Literal["DEVELOPMENT", "UAT"] = "DEVELOPMENT"
    brief_composition_approval_ref: str | None = Field(
        default=None, min_length=1, max_length=512, exclude_if=lambda value: value is None
    )
    recurring_approval_ref: str | None = Field(
        default=None, min_length=1, max_length=512, exclude_if=lambda value: value is None
    )
    world_knowledge_approval_ref: str | None = Field(
        default=None, min_length=1, max_length=512, exclude_if=lambda value: value is None
    )
    attention_approval_ref: str | None = Field(
        default=None, min_length=1, max_length=512, exclude_if=lambda value: value is None
    )
    communication_meaning_version: Literal["v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    personalization_approval_ref: str | None = Field(
        default=None, min_length=1, max_length=512, exclude_if=lambda value: value is None
    )

    @property
    def execution_supported(self) -> bool:
        """Retain experimental artifacts without admitting the unfinished v0.1 path.

        Development integration is not functional acceptance. Historical-reference
        admission and prompt attribution must be corrected before re-enabling it.
        This property is not a new serialized flag or a change to historic schemas.
        """
        return self.communication_meaning_version is None

    @model_validator(mode="after")
    def coherent(self) -> "ResearchProgram":
        if self.tool_allocation is not None and (
            self.tool_allocation.initial_tool_calls + self.tool_allocation.recovery_tool_calls
            != self.limits.max_tool_calls
        ):
            raise ValueError("Phase tool allocation must equal the existing global tool limit")
        if len(set(self.specialization_skill_ids)) != len(self.specialization_skill_ids) or any(
            not item.strip() or len(item) > 80 for item in self.specialization_skill_ids
        ):
            raise ValueError("specialization grants need distinct bounded identifiers")
        if self.communication_meaning_version and not self.attention_approval_ref:
            raise ValueError("reviewed communication meaning requires approved Attention")
        if self.uat_reserve_usd >= self.approved_budget_usd:
            raise ValueError("UAT reserve must leave a development allowance")
        if self.limits.max_attempts != 1 or self.limits.max_tool_calls < 1:
            raise ValueError("Research uses conservative single attempts and admitted tools")
        return self


class ResearchTokenCapacity(Contract):
    """Owner-approved admission capacity; never a new financial programme."""

    version: Literal[
        "research-token-capacity-v0.1", "research-capacity-v0.2", "academic-demo-correction-v0.1"
    ] = "research-token-capacity-v0.1"
    output_capacity_policy: OutputCapacityPolicy | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    tool_allocation: ResearchToolAllocation | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    program_ref: Reference
    program_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    approval_ref: Reference
    expires_at: AwareDatetime
    max_total_tokens: PositiveInt

    def limits_for(self, program: ResearchProgram) -> ResourceLimits:
        if (
            self.program_ref != program.program_ref
            or self.program_fingerprint != fingerprint(program.model_dump(mode="json"))
            or self.expires_at > program.expires_at
            or (
                self.version == "research-token-capacity-v0.1"
                and (
                    self.max_total_tokens <= program.limits.max_total_tokens
                    or self.output_capacity_policy is not None
                    or self.tool_allocation is not None
                )
            )
            or (
                self.version != "research-token-capacity-v0.1"
                and (
                    self.max_total_tokens < program.limits.max_total_tokens
                    or self.output_capacity_policy is None
                    or any(
                        self.output_capacity_policy.profile(role).max_output_tokens
                        > program.limits.max_output_tokens
                        for role in OutputCapacityPolicy.model_fields
                        if role != "version"
                    )
                )
            )
        ):
            raise ValueError(
                "Capacity must bind the original programme, expiry and bounded output authority"
            )
        if self.tool_allocation is not None and (
            self.tool_allocation.initial_tool_calls + self.tool_allocation.recovery_tool_calls
            != program.limits.max_tool_calls
        ):
            raise ValueError("Capacity amendment must preserve the total tool allowance")
        demo_limits = {}
        if self.version == ACADEMIC_DEMO_CORRECTION_PROFILE:
            installation = program.approval_ref.removeprefix("academic-demo-v1:")
            if (
                program.stage != "DEVELOPMENT"
                or fullmatch(r"academic-demo-v1:[a-f0-9]{32}", program.approval_ref) is None
                or program.program_ref != f"academic-demo-{installation}"
                or program.personalization_approval_ref != program.approval_ref
                or self.approval_ref != f"{program.approval_ref}:{self.version}"
                or self.max_total_tokens != ACADEMIC_DEMO_CORRECTION_LIMITS["max_total_tokens"]
                or self.tool_allocation is None
                or any(
                    getattr(program.limits, limit) > ceiling
                    for limit, ceiling in ACADEMIC_DEMO_CORRECTION_LIMITS.items()
                )
            ):
                raise ValueError("Correction capacity requires the exact Academic Demo approval")
            demo_limits = ACADEMIC_DEMO_CORRECTION_LIMITS
        return ResourceLimits.model_validate(
            {
                **program.limits.model_dump(),
                "max_total_tokens": self.max_total_tokens,
                **demo_limits,
                **(
                    {"output_capacity_policy": self.output_capacity_policy}
                    if self.output_capacity_policy is not None
                    else {}
                ),
            }
        )


class ResearchLaunch(Contract):
    focused_scope: FocusedInvestigationScope | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    admission: ResearchAdmission
    start: StartRequest
    program: ResearchProgram

    @property
    def token_capacity(self) -> ResearchTokenCapacity | None:
        value = self.start.input.get("research_token_capacity")
        return ResearchTokenCapacity.model_validate(value) if value is not None else None

    @property
    def tool_allocation(self) -> ResearchToolAllocation | None:
        capacity = self.token_capacity
        return (
            capacity.tool_allocation
            if capacity and capacity.tool_allocation
            else self.program.tool_allocation
        )

    @model_validator(mode="after")
    def capacity_binding(self) -> "ResearchLaunch":
        binding = self.admission.source_binding
        if (
            self.start.input.get("source_binding")
            != (binding.model_dump(mode="json") if binding else None)
            or self.start.input.get("previous_run") != self.admission.previous_run
        ):
            raise ValueError("Research launch source binding differs from admission")
        if self.token_capacity is not None:
            capacity = self.token_capacity.model_dump(mode="json")
            if (
                self.start.limits != self.token_capacity.limits_for(self.program)
                or self.start.input.get("research_token_capacity") != capacity
                or self.start.input.get("research_token_capacity_fingerprint")
                != fingerprint(capacity)
            ):
                raise ValueError("Research launch must retain exact token-capacity authority")
        elif self.start.input.get("research_token_capacity_fingerprint") is not None:
            raise ValueError("Research launch has an unbound token-capacity fingerprint")
        return self


class ResearchFinancialStatus(Contract):
    """Owner-scoped financial receipts; Runtime reserved usage is a separate value."""

    operation_count: int = Field(ge=0)
    unsettled_operation_count: int = Field(ge=0)
    unresolved_operation_count: int = Field(ge=0)
    actual_cost_usd: float = Field(ge=0, allow_inf_nan=False)
    unresolved_cost_usd: float = Field(ge=0, allow_inf_nan=False)
    all_operations_succeeded: bool
    exact_settlement_complete: bool


class ResearchEvent(Contract):
    event_ref: str = Field(min_length=1, max_length=256)
    actor: str = Field(min_length=1, max_length=64)
    kind: str = Field(min_length=1, max_length=80)
    summary: str = Field(min_length=1, max_length=2000)
    occurred_at: AwareDatetime
    data: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def bounded(self) -> "ResearchEvent":
        if len(self.model_dump_json().encode("utf-8")) > 16384:
            raise ValueError("Research event exceeds the durable projection bound")
        return self


class SourcePermit(Contract):
    snapshot: SnapshotProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    pdf: PdfPageProvenance | None = Field(default=None, exclude_if=lambda v: v is None)
    extraction_version: Literal["v0.2", "pdf-text-v0.1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    operation_permissions: tuple[SourceOperationPermission, ...] = Field(
        default=(), max_length=18, exclude_if=lambda value: not value
    )
    observation_ref: str
    rights_ref: str
    expires_at: AwareDatetime
    display_excerpt: bool
    offset: int = Field(ge=0)
    source_type: str
    truncated: bool
    attribution_notice: str | None = Field(default=None, max_length=4000)
    license_url: HttpUrl | None = None
    source_mapping_url: HttpUrl | None = None
    acquisition_origin: Literal["INDEPENDENT_ORIGINAL", "CONTROLLED_FIXTURE"] | None = None
    source_lineage: tuple[str, ...] = Field(default=(), max_length=6)
    lineage_rights_refs: tuple[str, ...] = Field(default=(), max_length=6)

    @model_validator(mode="after")
    def pdf_coordinates(self) -> "SourcePermit":
        if self.snapshot is not None and (
            self.acquisition_origin != "CONTROLLED_FIXTURE"
            or self.source_lineage != (self.snapshot.locator,)
            or len(self.operation_permissions) != 3
            or {p.operation for p in self.operation_permissions} != {"fetch", "inspect", "store"}
            or any(
                p.basis != "SOURCE_RIGHTS" or str(p.source_url) != self.snapshot.locator
                for p in self.operation_permissions
            )
        ):
            raise ValueError("Snapshot permit lacks exact replay source authority")
        if self.pdf is not None or self.extraction_version == "pdf-text-v0.1":
            if (
                self.pdf is None
                or self.extraction_version != "pdf-text-v0.1"
                or self.offset != self.pdf.text_offset
                or self.source_type != "application/pdf"
            ):
                raise ValueError("PDF permit coordinates differ")
        return self


class ResearchSessionPort(Protocol):
    async def admit(self, principal: Principal, launch: ResearchLaunch) -> ResearchLaunch: ...
    async def launch(self, principal: Principal, run_ref: str) -> ResearchLaunch | None: ...
    async def latest(
        self, principal: Principal, tracking_id: str, *, on_demand_only: bool = False
    ) -> ResearchLaunch | None: ...
    async def event(
        self, principal: Principal, run_ref: str, event: ResearchEvent
    ) -> ResearchEvent: ...
    async def recorded_event(
        self, principal: Principal, run_ref: str, event_ref: str
    ) -> ResearchEvent | None: ...
    async def live_record(self, principal: Principal, run_ref: str) -> ResearchStorageRecord: ...
    async def retained_record(
        self, principal: Principal, run_ref: str
    ) -> ResearchStorageRecord: ...
    async def reserve(
        self,
        principal: Principal,
        launch: ResearchLaunch,
        operation_ref: str,
        amount: float,
        fingerprint: str,
    ) -> None: ...
    async def settle(
        self,
        principal: Principal,
        launch: ResearchLaunch,
        operation_ref: str,
        amount: float,
    ) -> None: ...


def utc_now() -> datetime:
    from datetime import UTC

    return datetime.now(UTC)
