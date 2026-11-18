"""Application-owned conservative finishing envelopes; no new spending authority.

Future inputs use admitted, enforced role ceilings, including the full repeated
review context and future proposal. They are admissible envelopes, not forecasts
of generated length or a promise that every future input will fit its profile.
"""

from decimal import ROUND_CEILING, Decimal
from math import isfinite

from pydantic import BaseModel

from pib.core.errors import ErrorCategory
from pib.model.capacity import OutputCapacityPolicy, operation_role
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.reservation import quote_model_request
from pib.runtime.feasibility import RemainingSequence
from pib.runtime.policy import fail, fingerprint


def finishing_roles(
    *,
    reference_repair: bool,
    audit_repair: bool,
    selectors: int,
    composition: bool,
    composition_attempts: int,
    attention: bool,
    attention_correction: bool,
) -> dict[str, int]:
    """One synthesis/review, optional bounded repairs, then enabled finishing.

    Rights revision is within composition_attempts. Rendering conflict terminates
    this composition path; it does not open an unbounded reassessment loop.
    """
    result = {
        "synthesis": 1 + int(reference_repair),
        "evaluation": 1 + int(audit_repair),
        "decision": selectors,
    }
    if composition:
        result.update(composition=composition_attempts, fidelity=composition_attempts)
        if attention:
            result["planning"] = 1 + int(attention_correction)
            result["evaluation"] += 1 + int(attention_correction)
    return {role: count for role, count in result.items() if count}


class ResearchSequence:
    def __init__(
        self,
        roles: dict[str, int],
        policy: OutputCapacityPolicy | None,
        *,
        provider: str,
        input_price: float,
        output_price: float,
        scope: str,
        funding: str,
        context: str,
        unknown: bool = False,
        acquisition_actions: int = 0,
        tool_cost_usd: float = 0,
        privacy_screening: bool = False,
    ) -> None:
        if privacy_screening and acquisition_actions:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
        self.roles = dict(roles)
        self.privacy_screening = privacy_screening
        if privacy_screening:
            if "privacy" in roles:
                raise ValueError("privacy slots are derived from the complete substantive tail")
            self.roles["privacy"] = sum(roles.values())
        self.active: dict[str, str] = {}
        self.privacy_parents: dict[str, str] = {}
        self.screened: set[str] = set()
        self.policy = policy
        self.provider, self.input_price, self.output_price = provider, input_price, output_price
        self.scope, self.funding = scope, funding
        self.unknown = unknown
        if not 0 <= acquisition_actions <= 3 or not isfinite(tool_cost_usd) or tool_cost_usd < 0:
            raise ValueError("invalid bounded acquisition envelope")
        self.tool_calls = acquisition_actions
        self.tool_cost_usd = tool_cost_usd
        self.tail_steps = acquisition_actions
        # The existing agent returns finish without a model call at zero actions.
        # An earlier voluntary finish replaces an action decision, not an extra call.
        self.acquisition_decisions = acquisition_actions
        if self.acquisition_decisions:
            self.roles["decision"] = self.roles.get("decision", 0) + self.acquisition_decisions
        self.plan = fingerprint(
            [
                self.roles,
                policy.model_dump(mode="json") if policy else None,
                provider,
                input_price,
                output_price,
                scope,
                funding,
                context,
                *([acquisition_actions, tool_cost_usd] if acquisition_actions else []),
                *(["research-correction-privacy-v0.1"] if privacy_screening else []),
            ]
        )
        self.completed: set[str] = set()
        self.claimed_tools: set[str] = set()

    def finish_acquisition_decision(self, tool_actions: int, *, generated: bool = True) -> None:
        """Prune only decisions/steps excluded by the now-known current action."""
        if self.acquisition_decisions:
            self.acquisition_decisions -= int(generated)  # A zero-allowance finish is unpaid.
            skipped = max(0, tool_actions - 1)  # A parallel batch shares this decision/step.
            self.roles["decision"] -= skipped
            self.acquisition_decisions -= skipped
            self.tail_steps = max(0, self.tail_steps - skipped)

    def finish_acquisition(self) -> None:
        if self.acquisition_decisions:
            self.roles["decision"] -= self.acquisition_decisions
        self.acquisition_decisions = self.tool_calls = self.tail_steps = 0

    def tool_demand(self, operation_ref: str, cost: float) -> RemainingSequence:
        if self.tool_calls < 1 or cost > self.tool_cost_usd:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
        return self._tail(operation_ref, None, current_tool=1)

    def claim_tool(self, operation_ref: str) -> None:
        if operation_ref not in self.claimed_tools:
            if self.tool_calls < 1:
                raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_UNPLANNED_RECEIPT")
            self.tool_calls -= 1
            self.claimed_tools.add(operation_ref)

    def finish_synthesis(self) -> None:
        """The producer returned, including its optional reference repair.

        No later finishing branch can execute another synthesis. This removes
        only a prospective slot; receipts, consumption and reservations stay intact.
        A cold replay reconstructs the same phase after replaying the producer.
        """
        unused = self.roles.pop("synthesis", 0)
        if self.privacy_screening:
            self.roles["privacy"] -= unused

    def remaining(self, operation_ref: str) -> RemainingSequence:
        """Full prospective envelope, before any operation is claimed."""
        return self._tail(operation_ref, None)

    def demand(self, request: ModelRequest, output_type: type[BaseModel]) -> RemainingSequence:
        role = operation_role(output_type)
        if self.unknown or self.policy is None or self.roles.get(role, 0) < 1:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
        quote = quote_model_request(
            request, output_type, self.provider, self.input_price, self.output_price
        )
        # For this opt-in only, enforce the full provider-accounted byte bound.
        # Never narrow a future profile or discard context to make admission fit.
        profile = self.policy.profile(role)
        if (
            request.capacity_policy_ref != self.policy.digest
            or quote.input_tokens > profile.max_input_bytes
            or quote.output_tokens != profile.max_output_tokens
        ):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_INPUT_BOUND")
        return self._tail(request.operation_ref, role)

    def _tail(
        self, operation_ref: str, role: str | None, *, current_tool: int = 0
    ) -> RemainingSequence:
        if self.unknown or self.policy is None:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "CORRECTION_SEQUENCE_UNKNOWN")
        tail_tokens, tail_calls = 0, 0
        tail_cost = Decimal(str(self.tool_cost_usd)) * (self.tool_calls - current_tool)
        for pending_role, count in self.pending_roles(operation_ref, role).items():
            bound = self.policy.profile(pending_role)
            tail_calls += count
            tail_tokens += count * (bound.max_input_bytes + bound.max_output_tokens)
            tail_cost += count * (
                Decimal(bound.max_input_bytes) * Decimal(str(self.input_price))
                + Decimal(bound.max_output_tokens) * Decimal(str(self.output_price))
            )
        return RemainingSequence(
            scope_fingerprint=self.scope,
            plan_fingerprint=self.plan,
            funding_fingerprint=self.funding,
            operation_ref=operation_ref,
            tail_tokens=tail_tokens,
            tail_model_calls=tail_calls,
            tail_tool_calls=self.tool_calls - current_tool,
            tail_steps=self.tail_steps,
            tail_cost_usd=float(tail_cost.quantize(Decimal("0.000000001"), rounding=ROUND_CEILING)),
        )

    def pending_roles(self, operation_ref: str, role: str | None = None) -> dict[str, int]:
        result = {}
        for pending_role, count in self.roles.items():
            count -= sum(r == pending_role for r in self.active.values()) + int(
                pending_role == role and operation_ref not in self.active
            )
            if count < 0:
                raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_UNPLANNED_RECEIPT")
            if count:
                result[pending_role] = count
        return result

    def wrap(self, model: ModelPort) -> ModelPort:
        sequence = self

        class CompletingModel:
            async def generate(
                self, request: ModelRequest, output_type: type[BaseModel]
            ) -> ModelResponse:
                ref, role = request.operation_ref, operation_role(output_type)
                if sequence.privacy_screening:
                    if (
                        ref in sequence.active
                        or (role != "privacy" and sequence.active)
                        or (
                            role == "privacy"
                            and sequence.privacy_parents.get(ref) not in sequence.active
                        )
                    ):
                        raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_CONCURRENT_OPERATION")
                    sequence.active[ref] = role
                try:
                    response = await model.generate(request, output_type)
                finally:
                    sequence.active.pop(ref, None)
                if ref not in sequence.completed:
                    if sequence.roles.get(role, 0) < 1:
                        raise fail(ErrorCategory.INVALID_OPERATION, "SEQUENCE_UNPLANNED_RECEIPT")
                    sequence.roles[role] -= 1
                    sequence.completed.add(ref)
                    if sequence.privacy_screening:
                        if role == "privacy":
                            sequence.screened.add(sequence.privacy_parents[ref])
                        elif ref not in sequence.screened:
                            # A durable parent replay already includes its permitted
                            # screen; consume its prospective slot without a new call.
                            sequence.roles["privacy"] -= 1
                            sequence.screened.add(ref)
                return response

        return CompletingModel()
