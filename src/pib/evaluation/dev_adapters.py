"""Explicit Development-only fixtures/observability, never production defaults."""

import json
from typing import Any

from pydantic import BaseModel

from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.evaluation.corpus import Partition, Scenario
from pib.identity.models import Principal
from pib.memory.models import ContextEvidence, ContextKind, ContextRequest, ContextResult
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import schema_hash
from pib.observability.models import TelemetryEvent
from pib.runtime.control import enforce_limit


class DevelopmentMemory:
    def __init__(self, scenario: Scenario, principal: Principal) -> None:
        if scenario.partition not in (Partition.DEVELOPMENT, Partition.VALIDATION):
            raise ValueError("Development/Validation fixtures only; no HOLDOUT context")
        self._principal = principal
        self._items = tuple(
            ContextEvidence(
                evidence_ref=f"conversation:{index}",
                kind=ContextKind.CONVERSATION,
                original_expression=turn.text,
                conversation_role=turn.role,
                inferred=False,
                source_refs=(),
            )
            for index, turn in enumerate(scenario.prior_conversation, 1)
        ) + tuple(
            ContextEvidence(
                evidence_ref=f"context:{index}",
                kind=ContextKind.PERSONAL_STATE,
                original_expression=item.fact,
                inferred=False,
                source_refs=(),
            )
            for index, item in enumerate(scenario.authorized_context, 1)
        )

    async def lookup(self, principal: Principal, request: ContextRequest) -> ContextResult:
        if principal != self._principal:
            raise PortError(
                ControlError(
                    category=ErrorCategory.AUTHORIZATION_DENIED, code="development_owner_mismatch"
                )
            )
        matching = tuple(
            item
            for item in self._items
            if item.kind == request.kind
            and (not request.candidate_refs or item.evidence_ref in request.candidate_refs)
        )
        # This bounded fixture only has explicitly supplied authorized data.
        # Semantic relevance is decided by the Agent, not keyword retrieval.
        return ContextResult(
            evidence=matching[: request.max_items], truncated=len(matching) > request.max_items
        )


class DevelopmentTelemetry:
    def __init__(self) -> None:
        self.events: list[TelemetryEvent] = []

    def emit(self, event: TelemetryEvent) -> None:
        self.events.append(event)


class ObservedModel:
    """One-run Development call budget and raw structured evidence. No retries."""

    def __init__(self, inner: ModelPort, max_calls: int) -> None:
        self._inner = inner
        self._max_calls = max_calls
        self.calls: list[dict[str, Any]] = []

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        enforce_limit(len(self.calls), self._max_calls, request.operation_ref, "model_call_limit")
        record: dict[str, Any] = {
            "input": json.loads(request.input_json),
            "operation_ref": request.operation_ref,
            "prompt_version": request.prompt_version,
            "schema_version": request.output_schema_version,
            "schema_identity": f"{output_type.__module__}.{output_type.__name__}",
            "schema_sha256": schema_hash(output_type),
            "max_output_tokens": request.max_output_tokens,
        }
        self.calls.append(record)
        try:
            response = await self._inner.generate(request, output_type)
        except PortError as error:
            record["error"] = error.error.model_dump(mode="json")
            raise
        record["response"] = json.loads(response.model_dump_json())
        return response
