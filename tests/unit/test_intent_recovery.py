"""Synthetic Development controls; no provider calls or semantic acceptance claims."""

import asyncio
import json
from datetime import UTC, datetime

import pytest

from pib.agents.intent_formation.canonicalization import (
    CanonicalizationRequest,
    RepairableValidationError,
)
from pib.agents.intent_formation.models import (
    IntentFormationInput,
    ValidationFinding,
    WorkingIntent,
)
from pib.agents.intent_formation.prompt_assets import load_prompt
from pib.application.orchestration.recovery import formation_recovery
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.intent_execution import IntentExecution
from pib.core.errors import ErrorCategory, PortError
from pib.memory.models import ContextEvidence, ContextResult
from pib.model.capacity import OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.feasibility import check_run_sequence
from pib.runtime.models import ResourceLimits, RunSnapshot
from pib.runtime.records import AgentRunRecord
from tests.unit.test_canonicalization import request_data, setup


def run(value):
    return asyncio.run(value)


def test_new_product_admission_pins_the_existing_funded_capacity_without_changing_allowances():
    from pib.identity.models import Principal
    from pib.model.capacity import OperationCapacity

    policy = OutputCapacityPolicy(
        planning=OperationCapacity(max_input_bytes=240000, max_output_tokens=4096)
    )
    orchestrator = ApplicationOrchestrator(
        None, deployed_versions("test", "test"), formation_capacity=policy
    )
    record = orchestrator.create_record(Principal(user_id="synthetic"), "Compare cycling routes")
    assert record.start.limits.output_capacity_policy == policy
    assert record.start.limits.model_dump(
        exclude={"output_capacity_policy"}
    ) == ResourceLimits().model_dump(exclude={"output_capacity_policy"})


def test_simulated_capability_is_truthfully_unavailable_without_a_retry_action():
    snapshot = RunSnapshot(
        agent_run_id="run:synthetic",
        status="FAILED",
        revision=2,
        versions=deployed_versions("test", "test"),
        usage={},
        error={
            "category": "INVALID_OPERATION",
            "code": "SIMULATED_MODEL_CAPABILITY_UNAVAILABLE",
            "model_execution": {"operation_ref": "model:synthetic", "phase": "BEFORE_DISPATCH"},
        },
    )
    recovery, message = formation_recovery(snapshot)
    assert recovery.reason == "capability_unavailable" and "simulated providers" in message
    assert recovery.actions == ("refresh",)


@pytest.mark.parametrize("maximum", [2, 3])
def test_repair_pair_checks_the_existing_funded_ledger_and_capacity_profile(tmp_path, maximum):
    from pib.model.capacity import OperationCapacity
    from tests.unit.test_prospective_model_budget import fixture

    async def exercise():
        execution, ledger, model, _ = execution_fixture()
        budget, _, body = fixture(tmp_path)
        policy = OutputCapacityPolicy(
            planning=OperationCapacity(
                max_input_bytes=240000,
                max_output_tokens=4096,
            )
        )
        body["max_calls"] = maximum
        budget.path.write_text(json.dumps(body), encoding="utf-8")
        budget.provider, budget.output_capacity_policy = model, policy
        execution.model = budget
        execution.input_token_price_usd = budget.input_price
        execution.output_token_price_usd = budget.output_price
        ledger.record = ledger.record.model_copy(
            update={
                "limits": ledger.record.limits.model_copy(
                    update={"output_capacity_policy": policy},
                )
            }
        )
        await advance(execution, ledger)
        if maximum == 2:
            with pytest.raises(PortError, match="CORRECTION_SEQUENCE_FUNDED_MODEL_CALLS"):
                await advance(execution, ledger)
            assert len(model.calls) == 1
        else:
            await advance(execution, ledger)
            assert (await advance(execution, ledger)).result_ref.endswith("@1")
            assert len(model.calls) == 3
        stored = json.loads(budget.path.read_text(encoding="utf-8"))
        assert len(stored["calls"]) == len(model.calls)
        assert stored["max_calls"] == maximum and stored["max_usd"] == 2.0

    run(exercise())


@pytest.mark.parametrize("role", ["formation", "fidelity"])
def test_resume_rule_reaches_both_new_provider_prompts_without_changing_legacy(role):
    current, legacy = load_prompt(role), load_prompt(role, "v0.12")
    assert (
        "A resumed clarification is current evidence; previous turns become earlier evidence"
        in current
    )
    assert "blanket reaffirmation" in current and "fresh Fidelity" in current
    assert "clarification-attribution" not in legacy
    assert "Clarification attribution projection v0.2" not in legacy


def test_precise_authority_feedback_does_not_reclassify_immutable_source_veto():
    service, _, evidence, _ = setup()
    data = request_data()
    from pib.persistence.models import EvidenceKind

    evidence.add("turn:answer", EvidenceKind.STRUCTURED_USER_RESPONSE)
    data["current_user_evidence_ref"] = "turn:answer"
    with pytest.raises(RepairableValidationError) as caught:
        run(service.canonicalize(CanonicalizationRequest.model_validate(data)))
    finding = caught.value.finding
    assert finding.field_path == "goal" and finding.candidate_revision == 1
    assert finding.support_refs == ("turn:current",)
    assert finding.source_classes == ("USER_EXPRESSION",)
    evidence.items["turn:current"] = evidence.items["turn:current"].model_copy(
        update={"immutable": False}
    )
    with pytest.raises(PortError) as caught:
        run(service.canonicalize(CanonicalizationRequest.model_validate(data)))
    assert not isinstance(caught.value, RepairableValidationError)
    assert caught.value.error.code == "SEMANTIC_AUTHORITY_INVALID"


class Ledger:
    def __init__(self):
        self.values = {}
        self.record = None

    async def begin_operation(self, principal, value):
        prior = self.values.get(value.operation_ref)
        if prior:
            assert prior.request_fingerprint == value.request_fingerprint
            return prior
        check_run_sequence(self.record, value)
        if value.kind == "MODEL":
            usage = self.record.snapshot.usage.model_copy(
                update={
                    "model_calls": self.record.snapshot.usage.model_calls + 1,
                }
            )
            self.record = self.record.model_copy(
                update={
                    "snapshot": self.record.snapshot.model_copy(update={"usage": usage}),
                }
            )
        self.values[value.operation_ref] = value.model_copy(update={"attempt_count": 1})
        return self.values[value.operation_ref]

    async def finish_operation(self, principal, value, usage_delta=None):
        self.values[value.operation_ref] = value

    async def operation(self, principal, run_id, ref):
        return self.values.get(ref)

    async def authority_wait_safe(self, principal, run_id):
        return all(v.status != "STARTED" for v in self.values.values())

    async def get(self, principal, run_id):
        assert self.record.principal == principal
        return self.record

    async def checkpoint(self, record, expected_revision, interaction=None):
        assert self.record.snapshot.revision == expected_revision
        self.record = record


class Model:
    def __init__(self, repeat=False):
        self.calls, self.repeat = [], repeat

    async def generate(self, request, output_type):
        self.calls.append(request)
        value = json.loads(request.input_json)
        if request.prompt_version.startswith("fidelity-"):
            output = {"status": "PASS", "reviewed_revision": value["working_intent"]["revision"]}
        else:
            working = WorkingIntent(
                revision=value["next_revision"],
                goal={
                    "text": "Compare community garden methods",
                    "evidence_refs": ["turn:current"],
                    "authority": "EARLIER_USER"
                    if value.get("validation_feedback") and not self.repeat
                    else "CURRENT_USER",
                },
            )
            output = {
                "working_intent": working.model_dump(mode="json"),
                "decision": {"action": "REVIEW_FIDELITY"},
            }
        return ModelResponse(
            output=output,
            provider="test",
            model="test",
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0),
        )


def execution_fixture(repeat=False, calls=10):
    canonical, repository, evidence, telemetry = setup()
    from pib.identity.models import AuthorizationDecision, Principal
    from pib.persistence.models import EvidenceKind

    principal = Principal(user_id="alice", tenant_id="tenant:1")
    evidence.add("turn:answer", EvidenceKind.STRUCTURED_USER_RESPONSE)
    semantic = IntentFormationInput(
        agent_run_id="run:synthetic",
        conversation_id="conversation:1",
        principal=principal,
        latest_user_input={
            "kind": "STRUCTURED_RESPONSE",
            "evidence_ref": "turn:answer",
            "original_expression": "Outdoor plots",
        },
        conversation_evidence_refs=("turn:current",),
        policy={},
        versions=deployed_versions("test", "test"),
        clarification_count=1,
    )
    ledger, model = Ledger(), Model(repeat)
    ledger.record = AgentRunRecord(
        snapshot=RunSnapshot(
            agent_run_id="run:synthetic",
            status="RUNNING",
            revision=1,
            versions=semantic.versions,
            usage={"clarifications": 1},
        ),
        principal=principal,
        conversation_id="conversation:1",
        agent_definition=semantic.versions.agent_definition,
        limits={"output_capacity_policy": OutputCapacityPolicy(), "max_model_calls": calls},
        working_state={
            "semantic_input": semantic.model_dump(mode="json"),
            "expected_canonical_version": None,
        },
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )

    class Memory:
        async def lookup(self, principal, request):
            return ContextResult(
                evidence=(
                    ContextEvidence(
                        evidence_ref="turn:current",
                        kind="CONVERSATION",
                        original_expression="Compare community garden methods",
                        inferred=False,
                        source_refs=(),
                        conversation_role="user",
                    ),
                ),
                truncated=False,
            )

    class Authorization:
        async def authorize(self, request):
            return AuthorizationDecision(
                allowed=True, policy_version="fixture", reason_code="fixture"
            )

    execution = IntentExecution(
        model=model,
        memory_factory=lambda _: Memory(),
        canonical_factory=lambda _: canonical,
        canonical_repository=repository,
        operations=ledger,
        runtime_state=ledger,
        authorization=Authorization(),
        telemetry=telemetry,
    )
    return execution, ledger, model, repository


async def advance(execution, ledger):
    result = await execution.step(ledger.record)
    ledger.record = ledger.record.model_copy(
        update={
            "working_state": result.working_state,
            "snapshot": ledger.record.snapshot.model_copy(
                update={
                    "revision": ledger.record.snapshot.revision + 1,
                }
            ),
        }
    )
    return result


@pytest.mark.parametrize(
    "change",
    ["unchanged", "restore", "snapshot", "task", "unwired", "missing", "committed"],
)
def test_staged_commit_fences_personalization_without_recalling_existing_acceptance(change):
    from dataclasses import replace

    from pib.memory.personalization import AdvisoryContext
    from pib.memory.user_knowledge import Narrative

    async def exercise():
        execution, ledger, model, repository = execution_fixture()

        class Personalization:
            valid = True
            checks = 0
            context = AdvisoryContext(
                "task:synthetic",
                "intent_formation",
                "AVAILABLE",
                (Narrative("style", 1, "Private advisory prose"),),
                generation=1,
                snapshot_ref="snapshot:1",
            )

            async def retrieve(self, principal, task_ref, purpose):
                return self.context

            async def revalidate(self, principal, context):
                self.checks += 1
                return self.valid

        port = Personalization()
        task = "task:synthetic"

        async def resolve(principal, run_id):
            return task

        execution.personalization, execution.personalization_task = port, resolve
        await advance(execution, ledger)  # Correct the initial attribution finding.
        candidate = await advance(execution, ledger)
        assert candidate.working_state["pending_proposal"]
        dependency = candidate.working_state["personalization_dependency"]
        assert dependency["task_ref"] == task
        assert "Private advisory prose" not in json.dumps(candidate.working_state)
        calls, checks = len(model.calls), port.checks
        if change == "committed":
            pending = ledger.record.model_copy(deep=True)
            committed = await advance(execution, ledger)
            ledger.record = pending  # Lost commit acknowledgment.
            port.valid = False
        elif change == "restore":
            port.valid = False  # Same fingerprint, invalid current authority.
        elif change == "snapshot":
            port.context = replace(port.context, generation=2, snapshot_ref="snapshot:2")
        elif change == "task":
            task = None
        elif change == "unwired":
            execution.personalization = execution.personalization_task = None
        elif change == "missing":
            ledger.record.working_state.pop("personalization_dependency")
        if change in {"unchanged", "committed"}:
            result = await advance(execution, ledger)
            assert result.result_ref.endswith("@1")
            if change == "committed":
                assert result.result_ref == committed.result_ref
                assert port.checks == checks + 1  # Only the original commit admission.
            else:
                assert port.checks == checks + 1
            assert (
                await repository.current(ledger.record.principal, ledger.record.conversation_id)
            ).version == 1
        else:
            with pytest.raises(PortError, match="personalization_snapshot_stale"):
                await advance(execution, ledger)
            assert (
                await repository.current(ledger.record.principal, ledger.record.conversation_id)
                is None
            )
        assert len(model.calls) == calls

    run(exercise())


@pytest.mark.parametrize(
    "actor,maximum,funded",
    [
        (False, 3, False),
        (False, 4, False),
        (True, 4, False),
        (True, 5, False),
        (False, 3, True),
        (False, 4, True),
    ],
)
def test_specialized_repair_includes_uncached_selector_and_mandatory_review(
    tmp_path, actor, maximum, funded
):
    from pib.specialization.consumption import SkillSelection, SpecializationSession
    from pib.specialization.domains import domain_skill_catalog, domain_skill_ids
    from tests.unit.test_prospective_model_budget import fixture

    class SpecializedModel(Model):
        async def generate(self, request, output_type):
            if output_type is SkillSelection:
                self.calls.append(request)
                return ModelResponse(
                    output={"references": [], "rationale": "Generic processing suffices."},
                    provider="test",
                    model="test",
                    usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0),
                )
            return await super().generate(request, output_type)

    async def exercise():
        execution, ledger, _, _ = execution_fixture(calls=10 if funded else maximum)
        model = SpecializedModel()
        execution.model = model
        ledger.record = ledger.record.model_copy(
            update={
                "limits": ledger.record.limits.model_copy(
                    update={"max_total_tokens": 1000000},
                )
            }
        )
        if funded:
            budget, _, body = fixture(tmp_path)
            body["max_calls"] = maximum
            budget.path.write_text(json.dumps(body), encoding="utf-8")
            budget.provider = model
            execution.model = budget
            execution.input_token_price_usd, execution.output_token_price_usd = (
                budget.input_price,
                budget.output_price,
            )
        catalog = domain_skill_catalog()
        grants = domain_skill_ids("understand-need", "intent-evaluation", purpose="evaluator")
        if actor:
            grants += domain_skill_ids("understand-need", "intent-formation", purpose="actor")

        async def check():
            return None

        async def session(principal, run_id):
            return SpecializationSession(
                catalog,
                grants,
                context_ref="intent:synthetic",
                check=check,
                load_record=lambda ref: ledger.operation(principal, run_id, ref),
            )

        execution.specialization_session = session
        await advance(execution, ledger)
        initial_calls = 1 + int(actor)
        assert len(model.calls) == initial_calls
        if maximum < initial_calls + 3:
            reason = (
                "CORRECTION_SEQUENCE_FUNDED_MODEL_CALLS"
                if funded
                else "SEQUENCE_CAPACITY_MODEL_CALLS"
            )
            with pytest.raises(PortError, match=reason):
                await advance(execution, ledger)
            assert len(model.calls) == initial_calls
        else:
            await advance(execution, ledger)
            assert (await advance(execution, ledger)).result_ref.endswith("@1")
            assert len(model.calls) == initial_calls + 3
            assert sum(call.prompt_version.startswith("fidelity-") for call in model.calls) == 1

    run(exercise())


@pytest.mark.parametrize("late_rejection", [False, True])
def test_repair_is_checkpointed_replayed_and_freshly_reviewed_before_single_commit(late_rejection):
    async def exercise():
        execution, ledger, model, repository = execution_fixture()
        if late_rejection:

            async def no_advisory_gate(**kwargs):
                pass

            execution.canonical_factory("run:synthetic").check_candidate = no_advisory_gate
            await advance(execution, ledger)  # Passing review alone does not authorize commit.
        rejected = await advance(execution, ledger)
        assert not rejected.result_ref
        first_calls = 2 if late_rejection else 1
        assert len(model.calls) == first_calls
        assert (
            ledger.record.working_state["validation_history"][0]["finding"]["field_path"] == "goal"
        )
        retained = ledger.record.model_copy(deep=True)
        proposal = await advance(execution, ledger)
        assert proposal.working_state["pending_proposal"] and len(model.calls) == first_calls + 2
        assert json.loads(model.calls[-1].input_json)["working_intent"]["revision"] == 2
        assert "validation_feedback" in json.loads(model.calls[-2].input_json)
        # Crash before checkpoint acknowledgment: repeat the exact repair inputs.
        ledger.record = retained
        await advance(execution, ledger)
        assert len(model.calls) == first_calls + 2
        candidate = ledger.record.model_copy(deep=True)
        completed = await advance(execution, ledger)
        assert completed.result_ref.endswith("@1")
        ledger.record = candidate
        replay = await advance(execution, ledger)
        assert replay.result_ref == completed.result_ref and len(model.calls) == first_calls + 2
        assert (
            await repository.current(candidate.principal, candidate.conversation_id)
        ).version == 1
        assert candidate.snapshot.usage.clarifications == 1
        assert all(
            "Clarification attribution projection v0.2" in call.instructions for call in model.calls
        )

    run(exercise())


def test_explicit_legacy_run_keeps_pinned_instructions_and_canonical_identity():
    async def exercise():
        execution, ledger, model, _ = execution_fixture()
        legacy = ledger.record.snapshot.versions.model_copy(
            update={
                "agent_definition": "semantic-v0.13",
                "prompt": "v0.12",
            }
        )
        semantic = IntentFormationInput.model_validate(
            ledger.record.working_state["semantic_input"]
        )
        ledger.record = ledger.record.model_copy(
            update={
                "agent_definition": legacy.agent_definition,
                "snapshot": ledger.record.snapshot.model_copy(update={"versions": legacy}),
                "working_state": {
                    **ledger.record.working_state,
                    "semantic_input": semantic.model_copy(update={"versions": legacy}).model_dump(
                        mode="json"
                    ),
                },
            }
        )
        with pytest.raises(PortError, match="SEMANTIC_AUTHORITY_INVALID"):
            await advance(execution, ledger)
        assert len(model.calls) == 2
        assert all(
            "Clarification attribution projection v0.2" not in call.instructions
            for call in model.calls
        )
        assert "run:synthetic:canonicalize" in ledger.values
        assert "validation_history" not in ledger.record.working_state

    run(exercise())


def test_repeated_identical_defect_stops_without_review_commit_or_clarification():
    async def exercise():
        execution, ledger, model, repository = execution_fixture(repeat=True)
        await advance(execution, ledger)
        terminal = await advance(execution, ledger)
        assert (
            terminal.semantic_terminal
            and terminal.working_state["interruption"] == "REPAIR_EXHAUSTED"
        )
        assert len(model.calls) == 2
        assert (
            await repository.current(ledger.record.principal, ledger.record.conversation_id) is None
        )
        assert ledger.record.snapshot.usage.clarifications == 1

    run(exercise())


def test_two_round_ceiling_counts_different_rejections_and_never_resets():
    execution, ledger, _, _ = execution_fixture()
    semantic = IntentFormationInput.model_validate(ledger.record.working_state["semantic_input"])
    state = dict(ledger.record.working_state)
    for index in range(3):
        result = execution._repair(
            semantic,
            WorkingIntent(revision=index + 1),
            ValidationFinding(
                field_path=f"subjects[{index}]",
                candidate_revision=index + 1,
                support_refs=("turn:current",),
                source_classes=("USER_EXPRESSION",),
            ),
            state,
            f"operation:{index}",
        )
        state = result.working_state
        semantic = IntentFormationInput.model_validate(state["semantic_input"])
        assert result.semantic_terminal == (index == 2)
    assert semantic.repair_round == 2 and len(state["validation_history"]) == 3


def test_repair_pair_refuses_dispatch_when_mandatory_review_cannot_fit():
    async def exercise():
        execution, ledger, model, _ = execution_fixture(calls=1)
        await advance(execution, ledger)
        with pytest.raises(PortError, match="SEQUENCE_CAPACITY_MODEL_CALLS"):
            await advance(execution, ledger)
        assert len(model.calls) == 1

    run(exercise())


@pytest.mark.parametrize("known_cost", [True, False])
def test_schema_repair_requires_a_settled_receipt_and_never_replays_unknown_charge(known_cost):
    class SchemaModel(Model):
        async def generate(self, request, output_type):
            if not self.calls:
                self.calls.append(request)
                return ModelResponse(
                    output={"unexpected": "invalid response"},
                    provider="test",
                    model="test",
                    usage=ModelUsage(
                        input_tokens=10, output_tokens=10, cost_usd=0 if known_cost else None
                    ),
                )
            return await super().generate(request, output_type)

    async def exercise():
        execution, ledger, _, _ = execution_fixture()
        model = SchemaModel()
        execution.model = model
        if known_cost:
            result = await advance(execution, ledger)
            assert (
                result.working_state["validation_history"][0]["finding"]["reason"]
                == "SCHEMA_INVALID"
            )
            await advance(execution, ledger)
            assert len(model.calls) == 3
        else:
            with pytest.raises(PortError, match="MODEL_OUTPUT_SCHEMA"):
                await advance(execution, ledger)
            assert "validation_history" not in ledger.record.working_state
            assert len(model.calls) == 1
            failed = next(item for item in ledger.values.values() if item.kind == "MODEL")
            assert failed.attribution["financial_outcome"] == "UNRESOLVED"

    run(exercise())


@pytest.mark.parametrize(
    "category,reason",
    [
        (ErrorCategory.AUTHORIZATION_DENIED, "access_required"),
        (ErrorCategory.TIMEOUT, "reconciliation_required"),
        (ErrorCategory.RESOURCE_LIMIT_REACHED, "limit_reached"),
        (ErrorCategory.VERSION_INCOMPATIBLE, "version_required"),
        (ErrorCategory.CONCURRENCY_CONFLICT, "changed"),
        (ErrorCategory.MODEL_UNAVAILABLE, "service_unavailable"),
        (ErrorCategory.INVALID_OPERATION, "interrupted"),
    ],
)
def test_failure_routes_never_grant_paid_retry_or_edit_for_control_vetoes(category, reason):
    snapshot = RunSnapshot(
        agent_run_id="run:synthetic",
        status="FAILED",
        revision=8,
        versions=deployed_versions("test", "test"),
        usage={},
        error={"category": category, "code": "synthetic"},
    )
    recovery, message = formation_recovery(snapshot)
    assert recovery.reason == reason and "edit_request" not in recovery.actions
    assert recovery.draft is None and recovery.diagnostic_ref and message
