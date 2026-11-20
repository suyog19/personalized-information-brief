"""Finite nested-call envelopes; deterministic controls, never semantic-quality evidence."""

from itertools import product

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy, PrivacyDecision
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.application.research_sequence import ResearchSequence, finishing_roles
from pib.bootstrap.research_execution import _BoundPrivacyModel
from pib.core.errors import PortError
from pib.core.research import ResearchPublication
from pib.model.capacity import OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from tests.presentation_support import OWNER, run
from tests.unit.test_research_agent import Model
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_research_sequence import record, request, sequence


def bounded(roles):
    return ResearchSequence(
        roles,
        OutputCapacityPolicy(),
        provider="test",
        input_price=0.000002,
        output_price=0.00001,
        scope="synthetic-scope",
        funding="synthetic-funding",
        context="synthetic-review",
        privacy_screening=True,
    )


@pytest.mark.parametrize(
    "repair,audit,composition,attention", list(product([False, True], repeat=4))
)
def test_complete_role_envelope_adds_one_privacy_ceiling_per_possible_output(
    repair, audit, composition, attention
):
    roles = finishing_roles(
        reference_repair=repair,
        audit_repair=audit,
        selectors=3,
        composition=composition,
        composition_attempts=2,
        attention=attention,
        attention_correction=True,
    )
    plan = bounded(roles)
    count = sum(roles.values())
    assert plan.roles["privacy"] == count
    full = plan.remaining("synthetic-admission")
    assert full.tail_model_calls == 2 * count
    assert full.tail_tokens == sum(
        n * (plan.policy.profile(r).max_input_bytes + plan.policy.profile(r).max_output_tokens)
        for r, n in plan.roles.items()
    )
    assert full.tail_cost_usd == pytest.approx(
        sum(
            n
            * (
                plan.policy.profile(r).max_input_bytes * 0.000002
                + plan.policy.profile(r).max_output_tokens * 0.00001
            )
            for r, n in plan.roles.items()
        )
    )


def test_nested_privacy_tail_counts_reserved_parent_once_and_replay_prunes_its_screen():
    async def exercise():
        plan = bounded({"synthesis": 2, "evaluation": 1})
        policy = plan.policy
        parent = policy.prepare(request("parent"), ResearchPublication)
        child = policy.prepare(request("parent:post-response:1"), PrivacyDecision)
        plan.privacy_parents[child.operation_ref] = parent.operation_ref
        observed = []

        class Child:
            async def generate(self, req, output_type):
                observed.append(plan.demand(req, output_type))
                return ModelResponse(
                    output={"decision": "PERMIT", "minimized_excerpt": ""},
                    provider="test",
                    model="test",
                    usage=ModelUsage(),
                )

        class Parent:
            async def generate(self, req, output_type):
                observed.append(plan.demand(req, output_type))
                await plan.wrap(Child()).generate(child, PrivacyDecision)
                return ModelResponse(output={}, provider="test", model="test", usage=ModelUsage())

        await plan.wrap(Parent()).generate(parent, ResearchPublication)
        assert observed[0].tail_model_calls == 5  # current parent excluded
        assert observed[1].tail_model_calls == 4  # current child AND reserved parent excluded
        assert plan.roles == {"synthesis": 1, "evaluation": 1, "privacy": 2}
        plan.finish_synthesis()  # unused reference repair and its screen cannot execute
        assert plan.roles == {"evaluation": 1, "privacy": 1}

        cold = bounded({"synthesis": 2, "evaluation": 1})

        class Replay:
            async def generate(self, req, output_type):
                return ModelResponse(output={}, provider="test", model="test", usage=ModelUsage())

        await cold.wrap(Replay()).generate(parent, ResearchPublication)
        cold.finish_synthesis()
        assert cold.roles == plan.roles  # no privacy redispatch to reconstruct the tail

    run(exercise())


def test_task_scope_keeps_policy_cache_and_enforces_one_actual_dispatch():
    async def exercise():
        raw = Model({"decision": "PERMIT", "minimized_excerpt": ""})
        privacy = LocalKnowledgePrivacy(raw)
        first = _BoundPrivacyModel(raw, "parent:post-response:1")
        with privacy.task_model_scope(first):
            assert await privacy.permit_task_output(OWNER, "A public measured result.")
            assert await privacy.permit_task_output(OWNER, "A public measured result.")
        assert first.calls == 1 and len(raw.calls) == 1
        assert raw.calls[0][0].operation_ref == "parent:post-response:1"
        with pytest.raises(PortError, match="PRIVACY_SCREEN_CALL_BOUND"):
            await first.generate(request(), PrivacyDecision)
        assert len(raw.calls) == 1
        assert privacy.model is raw
        assert await privacy.permit_task_output(OWNER, "A second public measurement.")
        assert len(raw.calls) == 2  # context-local routing was restored

    run(exercise())


@pytest.mark.parametrize(
    "mutation",
    [
        None,
        "missing-sequence",
        "wrong-version",
        "missing-runtime",
        "root",
        "missing-policy",
        "retries",
    ],
)
def test_privacy_pin_dependencies_and_historical_absence(mutation):
    _, stored, *_ = service_fixture()
    snapshot = research_capability_snapshot()
    assert "research-correction-privacy" not in snapshot["versions"]
    snapshot["versions"]["research-sequence-feasibility"] = "v0.1"
    snapshot["versions"]["research-correction-privacy"] = "v0.1"
    versions = stored.start.versions.model_copy(
        update={
            "capability_versions": {
                **stored.start.versions.capability_versions,
                "research-revision": "v0.2",
                "model-post-response-child": "v0.1",
            }
        }
    )
    if mutation == "missing-sequence":
        snapshot["versions"].pop("research-sequence-feasibility")
    elif mutation == "wrong-version":
        snapshot["versions"]["research-correction-privacy"] = "unknown"
    elif mutation == "missing-runtime":
        versions.capability_versions.pop("model-post-response-child")
    elif mutation == "root":
        versions.capability_versions["research-correction-privacy"] = "v0.1"
    start = stored.start.model_copy(
        update={
            "versions": versions,
            "limits": stored.start.limits.model_copy(
                update={
                    "output_capacity_policy": None
                    if mutation == "missing-policy"
                    else OutputCapacityPolicy(),
                    "max_attempts": 2 if mutation == "retries" else 1,
                }
            ),
            "input": {
                "research_capabilities": snapshot,
            },
        }
    )
    if mutation:
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(start)
    else:
        assert component_versions(start)["research-correction-privacy"] == "v0.1"


def test_unknown_or_unprofiled_sequence_never_gets_a_financial_fit():
    current = record()
    for policy, unknown in ((None, False), (OutputCapacityPolicy(), True)):
        with pytest.raises(PortError, match="CORRECTION_SEQUENCE_UNKNOWN"):
            sequence(current, policy, unknown=unknown).remaining("unknown")


def test_retained_privacy_contract_cannot_be_reused_for_acquisition():
    with pytest.raises(PortError, match="CORRECTION_SEQUENCE_UNKNOWN"):
        ResearchSequence(
            {"synthesis": 1, "evaluation": 1},
            OutputCapacityPolicy(),
            provider="test",
            input_price=0.000002,
            output_price=0.00001,
            scope="scope",
            funding="funding",
            context="context",
            privacy_screening=True,
            acquisition_actions=1,
        )
