"""Guard failures preserve money without retaining rejected model output. No live I/O."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import BaseModel

from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.research_execution import ResearchBudgetOperations, _AuthorizedResearchModel
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.model.guarded import RevalidatingModel
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.model import DurableModelGateway
from pib.runtime.policy import fail

OWNER = Principal(user_id="synthetic-accounting-owner")


class Answer(BaseModel):
    text: str


class Operations:
    def __init__(self):
        self.record = None
        self.fail_persist = False

    async def begin_operation(self, principal, operation):
        if self.record:
            assert self.record.request_fingerprint == operation.request_fingerprint
            if self.record.status == "STARTED":
                raise fail(ErrorCategory.INVALID_OPERATION, "AMBIGUOUS_OPERATION")
            return self.record
        self.record = operation.model_copy(update={"attempt_count": 1})
        return self.record

    async def finish_operation(self, principal, operation, usage_delta):
        if self.fail_persist:
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "SYNTHETIC_PERSISTENCE_FAILURE")
        self.record = operation.model_copy(update={"usage": usage_delta})


class Sessions:
    def __init__(self):
        self.reservations, self.settlements, self.events = {}, {}, {}
        self.crash = None

    async def reserve(self, principal, launch, ref, amount, fingerprint):
        assert self.reservations.setdefault(ref, (amount, fingerprint)) == (amount, fingerprint)

    async def settle(self, principal, launch, ref, amount):
        if self.crash == "settlement":
            self.crash = None
            raise RuntimeError("synthetic settlement interruption")
        assert self.settlements.setdefault(ref, amount) == amount

    async def event(self, principal, ref, event):
        if self.crash == "event":
            self.crash = None
            raise RuntimeError("synthetic event interruption")
        assert self.events.setdefault(event.event_ref, event).data == event.data


def build(*, post_fail=False, pre_fail=False, provider_error=None, usage=None, privacy=False):
    response = ModelResponse(
        output={"text": "private fixture output"},
        provider="fixture",
        model="fixture",
        provider_response_ref="fixture-response",
        usage=usage
        or ModelUsage(
            input_tokens=10,
            output_tokens=5,
            cost_usd=0.03,
        ),
    )
    provider = SimpleNamespace(
        generate=AsyncMock(return_value=response, side_effect=provider_error)
    )
    checks = 0

    async def check():
        nonlocal checks
        checks += 1
        if pre_fail or (post_fail and checks == 2):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHORIZATION_UNAVAILABLE")

    guarded = _AuthorizedResearchModel(
        provider,
        SimpleNamespace(check=check),
        SimpleNamespace(revalidate_evidence=AsyncMock()),
        OWNER,
        "synthetic-run",
        AsyncMock(),
    )
    if privacy:

        async def deny(request, result, output_type):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PRIVATE_OUTPUT_DENIED")

        guarded = RevalidatingModel(guarded, AsyncMock(), typed_screen=deny, preserve_receipt=True)
    operations, sessions = Operations(), Sessions()
    budget = ResearchBudgetOperations(
        operations,
        sessions,
        SimpleNamespace(
            admission=SimpleNamespace(run_ref="synthetic-run"), start=SimpleNamespace(input={})
        ),
        SimpleNamespace(check=AsyncMock()),
    )
    model = DurableModelGateway(
        provider=guarded,
        repository=budget,
        principal=OWNER,
        agent_run_id="synthetic-run",
        conversation_id="synthetic-conversation",
        versions=deployed_versions("fixture", "fixture"),
        telemetry=SimpleNamespace(emit=lambda event: None),
        input_token_price_usd=0.001,
        output_token_price_usd=0.002,
        backoff_seconds=0,
    )
    request = ModelRequest(
        operation_ref="synthetic-operation",
        instructions="fixture",
        input_json="{}",
        prompt_version="fixture-v1",
        output_schema_version="fixture-v1",
        max_output_tokens=100,
    )
    return model, request, provider, operations, sessions


def test_pre_dispatch_denial_never_calls_provider_and_has_proven_zero_receipt():
    async def exercise():
        model, request, provider, operations, sessions = build(pre_fail=True)
        with pytest.raises(PortError, match="PLATFORM_AUTHORIZATION_UNAVAILABLE"):
            await model.generate(request, Answer)
        assert provider.generate.await_count == 0
        assert operations.record.error.model_execution.phase == "BEFORE_DISPATCH"
        assert operations.record.result is None
        assert sessions.settlements[request.operation_ref] == 0

    asyncio.run(exercise())


@pytest.mark.parametrize("privacy", [False, True])
def test_post_response_denial_records_fee_and_ref_without_output_or_redispatch(privacy):
    async def exercise():
        model, request, provider, operations, sessions = build(
            post_fail=not privacy, privacy=privacy
        )
        for _ in range(2):
            with pytest.raises(PortError):
                await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert operations.record.status == "FAILED" and operations.record.result is None
        assert "private fixture output" not in operations.record.model_dump_json()
        assert operations.record.attribution["provider_response_ref"] == "fixture-response"
        assert operations.record.error.model_execution.phase == "AFTER_RESPONSE"
        assert operations.record.usage["cost_usd"] == 0.03
        assert sessions.settlements == {request.operation_ref: 0.03}
        assert len(sessions.events) == 1

    asyncio.run(exercise())


@pytest.mark.parametrize("crash", ["settlement", "event"])
def test_failed_receipt_recovers_accounting_after_interruption_without_provider_retry(crash):
    async def exercise():
        model, request, provider, operations, sessions = build(post_fail=True)
        sessions.crash = crash
        with pytest.raises(RuntimeError, match="synthetic"):
            await model.generate(request, Answer)
        assert operations.record.status == "FAILED"
        with pytest.raises(PortError):
            await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert sessions.settlements == {request.operation_ref: 0.03}
        assert len(sessions.events) == 1

    asyncio.run(exercise())


def test_success_receipt_is_persisted_and_replayed_once():
    async def exercise():
        model, request, provider, operations, sessions = build()
        for _ in range(2):
            response = await model.generate(request, Answer)
            assert response.output["text"] == "private fixture output"
        assert provider.generate.await_count == 1
        assert operations.record.status == "SUCCEEDED"
        assert sessions.settlements == {request.operation_ref: 0.03}

    asyncio.run(exercise())


@pytest.mark.parametrize("usage", [ModelUsage(), ModelUsage(output_tokens=5)])
def test_successful_response_with_unknown_fee_is_not_settled_as_zero_after_denial(usage):
    async def exercise():
        model, request, provider, operations, sessions = build(post_fail=True, usage=usage)
        with pytest.raises(PortError):
            await model.generate(request, Answer)
        assert "cost_usd" not in operations.record.usage
        assert operations.record.attribution["financial_outcome"] == "UNRESOLVED"
        assert not sessions.settlements

    asyncio.run(exercise())


def test_ambiguous_provider_error_cannot_be_retried_even_if_old_error_code_was_retryable():
    async def exercise():
        model, request, provider, operations, sessions = build(
            provider_error=fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503"),
        )
        for _ in range(2):
            with pytest.raises(PortError):
                await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert operations.record.error.model_execution.phase == "DISPATCH"
        assert operations.record.attribution["financial_outcome"] == "UNRESOLVED"
        assert not sessions.settlements

    asyncio.run(exercise())


def test_receipt_persistence_failure_leaves_attempt_ambiguous_without_redispatch():
    async def exercise():
        model, request, provider, operations, sessions = build()
        operations.fail_persist = True
        with pytest.raises(PortError, match="SYNTHETIC_PERSISTENCE_FAILURE"):
            await model.generate(request, Answer)
        operations.fail_persist = False
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert operations.record.status == "STARTED" and not sessions.settlements

    asyncio.run(exercise())


def test_post_response_cancellation_preserves_receipt_without_releasing_output():
    async def exercise():
        model, request, provider, operations, sessions = build()

        async def cancelled(request, response, output_type):
            raise asyncio.CancelledError()

        model.provider = RevalidatingModel(
            model.provider, AsyncMock(), typed_screen=cancelled, preserve_receipt=True
        )
        with pytest.raises(PortError):
            await model.generate(request, Answer)
        assert sessions.settlements == {request.operation_ref: 0.03}
        assert operations.record.result is None
        assert operations.record.error.model_execution.phase == "AFTER_RESPONSE"
        assert provider.generate.await_count == 1

    asyncio.run(exercise())


def test_valid_long_provider_reference_cannot_mask_fee_or_original_guard_error():
    async def exercise():
        model, request, provider, operations, sessions = build(post_fail=True)
        response = provider.generate.return_value
        provider.generate.return_value = response.model_copy(
            update={"provider_response_ref": "x" * 300}
        )
        with pytest.raises(PortError, match="PLATFORM_AUTHORIZATION_UNAVAILABLE"):
            await model.generate(request, Answer)
        assert operations.record.attribution["provider_response_ref"] == "x" * 300
        assert sessions.settlements == {request.operation_ref: 0.03}

    asyncio.run(exercise())


def test_returned_token_receipt_without_explicit_cost_uses_configured_tariff():
    async def exercise():
        model, request, provider, operations, sessions = build(
            post_fail=True,
            usage=ModelUsage(input_tokens=10, output_tokens=5),
        )
        with pytest.raises(PortError):
            await model.generate(request, Answer)
        assert sessions.settlements[request.operation_ref] == pytest.approx(0.02)

    asyncio.run(exercise())


def test_nested_screen_operation_receipt_cannot_be_charged_to_outer_research_operation():
    from pib.core.errors import ControlError, ModelExecutionEvidence

    async def exercise():
        model, request, provider, operations, sessions = build()

        async def nested_failure(request, response, output_type):
            raise PortError(
                ControlError(
                    category=ErrorCategory.AUTHORIZATION_DENIED,
                    code="NESTED_PRIVACY_FAILURE",
                    model_execution=ModelExecutionEvidence(
                        operation_ref="separate-privacy-operation",
                        phase="AFTER_RESPONSE",
                        cost_usd=5,
                    ),
                )
            )

        model.provider = RevalidatingModel(
            model.provider,
            AsyncMock(),
            typed_screen=nested_failure,
            preserve_receipt=True,
        )
        with pytest.raises(PortError, match="NESTED_PRIVACY_FAILURE"):
            await model.generate(request, Answer)
        assert sessions.settlements == {request.operation_ref: 0.03}
        assert operations.record.error.model_execution.operation_ref == request.operation_ref
        assert operations.record.result is None

    asyncio.run(exercise())


def test_runtime_deadline_keeps_explicit_unknown_outcome_and_never_retries_provider():
    async def exercise():
        model, request, provider, operations, sessions = build()

        async def slow(*args):
            await asyncio.sleep(1)
            return provider.generate.return_value

        provider.generate.side_effect = slow
        model.timeout_seconds = 0.001
        for _ in range(2):
            with pytest.raises(PortError, match="MODEL_TIMEOUT"):
                await model.generate(request, Answer)
        assert provider.generate.await_count == 1
        assert operations.record.attribution["financial_outcome"] == "UNRESOLVED"
        assert not sessions.settlements

    asyncio.run(exercise())


@pytest.mark.parametrize("mode", ["before_unavailable", "after_unavailable", "after_denied"])
def test_research_step_cannot_continue_or_publish_after_iam_failure(monkeypatch, mode):
    from pib.bootstrap import research_execution as execution_module
    from tests.unit.test_research_dialogue_execution import fixture, runtime_record

    async def exercise():
        execution, launch, _, authorization, raw, sessions, observations = fixture(monkeypatch)
        record = await runtime_record(execution, launch, observations)
        operations = Operations()
        execution.operations = operations
        execution.telemetry = SimpleNamespace(emit=lambda event: None)
        sessions.reserve, sessions.settle = AsyncMock(), AsyncMock()
        # Real sessions return the retained event (including observed_at) on replay.
        retained_events = {event.event_ref: event for event in sessions.events}
        original_event = sessions.event

        async def event(principal, ref, value):
            if value.event_ref not in retained_events:
                retained_events[value.event_ref] = await original_event(principal, ref, value)
            return retained_events[value.event_ref]

        sessions.event = event
        execution.tools.execute = AsyncMock()
        monkeypatch.setattr(execution_module, "DurableModelGateway", DurableModelGateway)
        original_generate, original_authorize = raw.generate, authorization.authorize
        returned = False
        restored = False

        async def generate(request, output_type):
            nonlocal returned
            response = await original_generate(request, output_type)
            returned = True
            return response.model_copy(
                update={
                    "usage": ModelUsage(input_tokens=10, output_tokens=5, cost_usd=0.00003),
                    "provider_response_ref": "fixture-step-receipt",
                }
            )

        async def authorize(request):
            failing = not restored and (mode == "before_unavailable" or returned)
            if request.action == "pii.research.execute" and failing:
                if mode == "after_denied":
                    from pib.identity.models import AuthorizationDecision

                    return AuthorizationDecision(
                        allowed=False,
                        policy_version="synthetic",
                        reason_code="DENIED",
                    )
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PLATFORM_AUTHORIZATION_UNAVAILABLE")
            return await original_authorize(request)

        raw.generate, authorization.authorize = generate, authorize
        with pytest.raises(PortError):
            await execution.step(record)
        assert len(raw.calls) == (0 if mode == "before_unavailable" else 1)
        assert sessions.finished is None
        execution.tools.execute.assert_not_awaited()
        assert not any(
            event.kind in {"research.review", "research.completed"} for event in sessions.events
        )
        if mode != "before_unavailable":
            assert operations.record.status == "FAILED" and operations.record.result is None
            assert operations.record.usage["cost_usd"] == 0.00003
            assert operations.record.attribution["provider_response_ref"] == "fixture-step-receipt"
            restored = True
            with pytest.raises(PortError):
                await execution.step(record)
            assert len(raw.calls) == 1 and sessions.finished is None
            execution.tools.execute.assert_not_awaited()

    asyncio.run(exercise())
