"""Synthetic capacity counterexamples, not semantic acceptance or live funding."""

import json
from datetime import UTC, datetime

import pytest
from pydantic import BaseModel

from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.application.research_sequence import ResearchSequence, finishing_roles
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.capacity import OperationCapacity, OutputCapacityPolicy
from pib.model.models import ModelRequest
from pib.model.reservation import quote_model_request
from pib.model.wire_schema import accounting_schema_bytes, register_wire_schema
from pib.runtime.feasibility import check_run_sequence, sequence_scope
from pib.runtime.models import ResourceLimits, RunSnapshot
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from tests.integration.test_postgres_runtime import versions
from tests.unit.test_research_product_service import service_fixture


class Output(BaseModel):
    value: str


def request(ref="correction", text="retained synthetic context"):
    return ModelRequest(
        operation_ref=ref,
        instructions="Preserve all evidence and caveats.",
        input_json=json.dumps({"context": text}),
        prompt_version="fixture-v1",
        output_schema_version="fixture-v1",
        max_output_tokens=4096,
    )


def record(*, available=100000, pending=0, cost=10, calls=20):
    now = datetime.now(UTC)
    return AgentRunRecord(
        snapshot=RunSnapshot(
            agent_run_id="synthetic-sequence",
            status="RUNNING",
            revision=0,
            versions=versions(),
            usage={"reserved_tokens": pending},
        ),
        principal=Principal(user_id="synthetic-owner"),
        conversation_id="synthetic-conversation",
        agent_definition="fixture",
        limits=ResourceLimits(max_total_tokens=available, max_cost_usd=cost, max_model_calls=calls),
        working_state={},
        created_at=now,
        updated_at=now,
    )


def sequence(current, policy=None, roles=None, *, unknown=False):
    return ResearchSequence(
        {"general": 2} if roles is None else roles,
        policy,
        provider="fixture",
        input_price=0.000001,
        output_price=0.000002,
        scope=sequence_scope(
            current.principal,
            current.snapshot.agent_run_id,
            current.limits,
            current.snapshot.versions.model_dump(mode="json"),
        ),
        funding="synthetic-funding-digest",
        context="synthetic-original-review-digest",
        unknown=unknown,
    )


def prospective(current, budget, policy, req=None):
    req = policy.prepare(req or request(), Output)
    quote = quote_model_request(req, Output, "fixture", 0.000001, 0.000002)
    demand = budget.demand(req, Output)
    operation = RuntimeOperationRecord(
        agent_run_id=current.snapshot.agent_run_id,
        operation_ref=req.operation_ref,
        request_fingerprint="synthetic-request-digest",
        kind="MODEL",
        status="STARTED",
        attribution={
            "token_reservation": quote.tokens,
            "cost_reservation": quote.cost_usd,
            "remaining_sequence": demand.model_dump(mode="json"),
        },
    )
    return operation, quote, demand


@pytest.mark.parametrize("extra", [0, -1, 1])
def test_joint_capacity_equality_and_single_token_shortfall(extra):
    policy = OutputCapacityPolicy()
    current = record()
    _, quote, demand = prospective(current, sequence(current, policy), policy)
    current = record(available=quote.tokens + demand.tail_tokens + extra)
    operation, *_ = prospective(current, sequence(current, policy), policy)
    if extra < 0:
        with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOKENS"):
            check_run_sequence(current, operation)
    else:
        check_run_sequence(current, operation)


def test_conservative_false_refusal_and_tighter_existing_profile_restore_fit():
    loose = OutputCapacityPolicy()
    tight = OutputCapacityPolicy(
        general=OperationCapacity(max_input_bytes=12000, max_output_tokens=4096)
    )
    current = record(available=30000)
    operation, quote, demand = prospective(current, sequence(current, loose), loose)
    assert quote.tokens < 30000  # Old next-request admission permits the first work.
    assert quote.tokens + 10000 < 30000  # A realized small review could fit.
    assert quote.tokens + demand.tail_tokens > 30000
    with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOKENS"):
        check_run_sequence(current, operation)
    operation, *_ = prospective(current, sequence(current, tight), tight)
    check_run_sequence(current, operation)
    # The fixture supplies its own pre-existing policy. The gate never shrinks it.


@pytest.mark.parametrize("resource", ["cost", "pending", "calls"])
def test_money_existing_pending_tokens_and_call_counts_are_independent(resource):
    policy = OutputCapacityPolicy()
    current = (
        record(cost=0.01)
        if resource == "cost"
        else record(pending=90000)
        if resource == "pending"
        else record(calls=1)
    )
    operation, *_ = prospective(current, sequence(current, policy), policy)
    with pytest.raises(PortError, match="SEQUENCE_CAPACITY_"):
        check_run_sequence(current, operation)


@pytest.mark.parametrize("policy,unknown", [(None, False), (OutputCapacityPolicy(), True)])
def test_unknown_is_explicit_without_a_provider_call(policy, unknown):
    current = record()
    with pytest.raises(PortError, match="CORRECTION_SEQUENCE_UNKNOWN"):
        sequence(current, policy, unknown=unknown).demand(request(), Output)


def test_full_wire_quote_includes_utf8_escaping_schema_margin_and_output_policy():
    register_wire_schema(
        "sequence-fixture-wire", "v1", lambda schema: {**schema, "description": "x" * 3000}
    )
    policy = OutputCapacityPolicy()
    req = policy.prepare(request(text='cafÃ© \\"\n' * 20), Output)
    quote = quote_model_request(req, Output, "sequence-fixture-wire", 0.000001, 0.000002)
    incoming = (
        len(req.instructions.encode())
        + len(req.input_json.encode())
        + accounting_schema_bytes(Output, "sequence-fixture-wire")
        + 1024
    )
    assert quote.tokens == incoming + policy.general.max_output_tokens
    assert quote.cost_usd == incoming * 0.000001 + req.max_output_tokens * 0.000002
    assert (
        quote.input_tokens
        > quote_model_request(req, Output, "fixture", 0.000001, 0.000002).input_tokens
    )


def test_scope_change_and_foreign_operation_cannot_reuse_a_plan():
    current = record()
    policy = OutputCapacityPolicy()
    operation, *_ = prospective(current, sequence(current, policy), policy)
    with pytest.raises(PortError, match="SEQUENCE_SCOPE_MISMATCH"):
        check_run_sequence(
            current.model_copy(update={"principal": Principal(user_id="other")}), operation
        )
    with pytest.raises(PortError, match="SEQUENCE_OPERATION_MISMATCH"):
        check_run_sequence(current, operation.model_copy(update={"operation_ref": "other"}))


@pytest.mark.parametrize(
    "composition,attention,correction",
    [(False, False, False), (True, False, False), (True, True, False), (True, True, True)],
)
def test_every_enabled_bounded_followon_is_included(composition, attention, correction):
    roles = finishing_roles(
        reference_repair=True,
        audit_repair=True,
        selectors=3,
        composition=composition,
        composition_attempts=2,
        attention=attention,
        attention_correction=correction,
    )
    assert roles["synthesis"] == 2 and roles["decision"] == 3
    assert roles["evaluation"] == 2 + ((1 + int(correction)) if composition and attention else 0)
    assert roles.get("composition", 0) == (2 if composition else 0)
    assert roles.get("fidelity", 0) == (2 if composition else 0)


@pytest.mark.parametrize("mutation", [None, "root", "version", "dependency"])
def test_new_pin_is_opt_in_and_dependency_checked(mutation):
    _, stored, *_ = service_fixture()
    snapshot = research_capability_snapshot()
    assert "research-sequence-feasibility" not in snapshot["versions"]
    snapshot["versions"]["research-sequence-feasibility"] = "v0.1"
    start = stored.start.model_copy(update={"input": {"research_capabilities": snapshot}})
    root = start.versions.model_copy(
        update={
            "capability_versions": {
                **start.versions.capability_versions,
                "research-revision": "v0.2",
            }
        }
    )
    start = start.model_copy(update={"versions": root})
    if mutation == "root":
        start = start.model_copy(
            update={
                "versions": root.model_copy(
                    update={
                        "capability_versions": {
                            **root.capability_versions,
                            "research-sequence-feasibility": "v0.1",
                        }
                    }
                )
            }
        )
    elif mutation == "version":
        snapshot["versions"]["research-sequence-feasibility"] = "v0.9"
    elif mutation == "dependency":
        snapshot["versions"]["research-finishing-capacity"] = "v0.1"
    if mutation:
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(start)
    else:
        assert component_versions(start)["research-sequence-feasibility"] == "v0.1"


def test_generic_tail_includes_future_tools_and_steps_without_enabling_acquisition():
    current = record()
    policy = OutputCapacityPolicy()
    operation, _, demand = prospective(current, sequence(current, policy), policy)
    for fields, reason in [({"tail_tool_calls": 6}, "TOOL_CALLS"), ({"tail_steps": 21}, "STEPS")]:
        updated = demand.model_copy(update=fields)
        checked = operation.model_copy(
            update={
                "attribution": {
                    **operation.attribution,
                    "remaining_sequence": updated.model_dump(mode="json"),
                }
            }
        )
        with pytest.raises(PortError, match="SEQUENCE_CAPACITY_" + reason):
            check_run_sequence(current, checked)


def test_bounded_size_sweep_measures_false_refusals_separately_from_avoided_waste():
    policy = OutputCapacityPolicy()
    result = {
        "admitted": 0,
        "false_refusals": 0,
        "reference_affordable": 0,
        "baseline_admits": 0,
        "baseline_refuses": 0,
        "incremental_avoided_starts": 0,
    }
    future = policy.prepare(request("review", "x" * 8000), Output)
    future_quote = quote_model_request(future, Output, "fixture", 0.000001, 0.000002)
    for length in (1000, 8000, 24000, 35000):
        for available in (25000, 60000, 100000):
            current = record(available=available)
            _, quote, demand = prospective(
                current, sequence(current, policy), policy, request(text="x" * length)
            )
            fits = quote.tokens + demand.tail_tokens <= available
            # This reference uses two constructed quotes, not settled provider usage.
            reference_fits = quote.tokens + future_quote.tokens <= available
            baseline_starts = quote.tokens <= available
            result["admitted"] += int(fits)
            result["reference_affordable"] += int(reference_fits)
            result["false_refusals"] += int(not fits and reference_fits)
            result["baseline_admits"] += int(baseline_starts)
            result["baseline_refuses"] += int(not baseline_starts)
            result["incremental_avoided_starts"] += int(
                baseline_starts and not fits and not reference_fits
            )
            assert not fits or reference_fits
    assert result == {
        "admitted": 5,
        "false_refusals": 4,
        "reference_affordable": 9,
        "baseline_admits": 10,
        "baseline_refuses": 2,
        "incremental_avoided_starts": 1,
    }
    print("synthetic size sweep:", result)


def test_completed_synthesis_removes_only_impossible_future_producer_slots():
    from pib.core.research_review import ResearchReviewResponse
    from pib.runtime.feasibility import check_sequence_capacity

    policy = OutputCapacityPolicy()
    req = policy.prepare(request("independent-review"), ResearchReviewResponse)
    quote = quote_model_request(req, ResearchReviewResponse, "fixture", 0.000001, 0.000002)
    current = record(available=quote.tokens + 1)
    # The primary producer returned; one optional producer repair was unused.
    budget = sequence(current, policy, {"synthesis": 1, "evaluation": 1})
    conservative = budget.demand(req, ResearchReviewResponse)
    with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOKENS"):
        check_sequence_capacity(current, conservative, quote.tokens, quote.cost_usd)
    budget.finish_synthesis()
    remaining = budget.demand(req, ResearchReviewResponse)
    assert remaining.tail_tokens == remaining.tail_model_calls == 0
    assert remaining.plan_fingerprint == conservative.plan_fingerprint
    check_sequence_capacity(current, remaining, quote.tokens, quote.cost_usd)
    # Closing the producer phase cannot grant a new synthesis call.
    from pib.core.research import ResearchPublication

    with pytest.raises(PortError, match="CORRECTION_SEQUENCE_UNKNOWN"):
        budget.demand(
            policy.prepare(request("extra-producer"), ResearchPublication), ResearchPublication
        )


@pytest.mark.parametrize("producer_calls", [1, 2])
@pytest.mark.parametrize("audit_repair", [False, True])
@pytest.mark.parametrize("attention", [False, True])
def test_completed_producer_and_receipt_reconstruction_preserve_executable_tail(
    producer_calls,
    audit_repair,
    attention,
):
    import asyncio

    from pib.core.research import ResearchPublication
    from pib.core.research_review import ResearchReviewResponse
    from pib.model.models import ModelResponse, ModelUsage

    async def exercise():
        policy = OutputCapacityPolicy()
        current = record()
        roles = finishing_roles(
            reference_repair=True,
            audit_repair=audit_repair,
            selectors=2,
            composition=True,
            composition_attempts=2,
            attention=attention,
            attention_correction=attention,
        )

        class Receipts:
            async def generate(self, request, output_type):
                return ModelResponse(
                    provider="fixture", model="fixture", output={}, usage=ModelUsage()
                )

        demands = []
        for _ in range(2):  # Fresh local reconstruction from the same exact receipts.
            budget = sequence(current, policy, roles)
            wrapped = budget.wrap(Receipts())
            for index in range(producer_calls):
                req = policy.prepare(request("producer:" + str(index)), ResearchPublication)
                await wrapped.generate(req, ResearchPublication)
                await wrapped.generate(req, ResearchPublication)  # Same receipt consumes once.
            assert budget.roles["synthesis"] == 2 - producer_calls
            budget.finish_synthesis()
            assert budget.roles == {r: count for r, count in roles.items() if r != "synthesis"}
            review = policy.prepare(request("review"), ResearchReviewResponse)
            demand = budget.demand(review, ResearchReviewResponse)
            expected_calls = 1 + int(audit_repair) + 2 + 2 + 2 + (4 if attention else 0)
            assert demand.tail_model_calls == expected_calls - 1
            assert demand.tail_tokens == sum(
                (count - int(role == "evaluation"))
                * (policy.profile(role).max_input_bytes + policy.profile(role).max_output_tokens)
                for role, count in budget.roles.items()
            )
            demands.append(demand)
        assert demands[0] == demands[1]

    asyncio.run(exercise())


def test_historical_shaped_quote_pair_is_refused_before_corrective_dispatch():
    from pib.core.research import ResearchPublication
    from pib.core.research_review import ResearchReviewResponse
    from pib.runtime.feasibility import check_sequence_capacity

    policy = OutputCapacityPolicy(
        synthesis=OperationCapacity(max_input_bytes=240000, max_output_tokens=8192),
        evaluation=OperationCapacity(max_input_bytes=108036, max_output_tokens=6144),
    )
    current = record(available=500000)
    current = current.model_copy(
        update={
            "snapshot": current.snapshot.model_copy(
                update={
                    "usage": current.snapshot.usage.model_copy(update={"input_tokens": 365733}),
                }
            )
        }
    )
    empty = policy.prepare(request(text=""), ResearchPublication)
    base = quote_model_request(empty, ResearchPublication, "fixture", 0.000001, 0.000002)
    prepared = policy.prepare(request(text="x" * (131021 - base.tokens)), ResearchPublication)
    quote = quote_model_request(prepared, ResearchPublication, "fixture", 0.000001, 0.000002)
    budget = sequence(current, policy, {"synthesis": 1, "evaluation": 1})
    demand = budget.demand(prepared, ResearchPublication)
    assert quote.tokens == 131021 and demand.tail_tokens == 114180
    assert 365733 + quote.tokens <= current.limits.max_total_tokens
    # The reconstructed actual correction usage still leaves review short.
    assert 365733 + 36854 == 402587
    assert demand.tail_tokens - (500000 - 402587) == 16767
    with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOKENS"):
        check_sequence_capacity(current, demand, quote.tokens, quote.cost_usd)
    # Finite reviewer cap is distinct from current producer size; no future
    # response length, private payload or provider dispatch was fabricated.
    assert policy.prepare(request("review"), ResearchReviewResponse).max_output_tokens == 6144
