"""Runtime ledger around an injected semantic learner; never a model provider."""

import asyncio
import json
from collections.abc import Callable
from dataclasses import asdict
from typing import Any

from pib.application.user_knowledge_learning import (
    LearningSignal,
    NarrativeProposal,
    SemanticLearningPort,
)
from pib.application.user_understanding import PrivacyReview, PrivacyReviewUnavailable
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.memory.knowledge_changes import NarrativeRef
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeDenied, Narrative
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.runtime.persistence import RuntimeOperationRepository
from pib.runtime.policy import fail, fingerprint, retryable
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord


def decode_proposal(value: dict[str, Any]) -> NarrativeProposal:
    return NarrativeProposal(
        **{
            **value,
            "affected": tuple(NarrativeRef(**r) for r in value["affected"]),
            "evidence_refs": tuple(value["evidence_refs"]),
            "additional_narratives": tuple(
                Narrative(**{**n, "evidence_refs": tuple(n["evidence_refs"])})
                for n in value["additional_narratives"]
            ),
        }
    )


class DurableLearningSemantics:
    def __init__(
        self,
        delegate: SemanticLearningPort,
        repository: RuntimeOperationRepository,
        run_id: str,
        timeout_seconds: int,
        telemetry: TelemetryPort,
        privacy: PrivacyReview,
        attribution: dict[str, Any] | None = None,
        usage: Callable[[], dict[str, int | float]] | None = None,
    ) -> None:
        self.delegate = delegate
        self.repository = repository
        self.run_id = run_id
        self.timeout_seconds = timeout_seconds
        self.telemetry = telemetry
        self.privacy = privacy
        self.attribution = attribution or {}
        self.usage = usage

    def event(self, name: str, event_ref: str) -> None:
        self.telemetry.emit(
            TelemetryEvent(
                name="learning.semantic." + name,
                agent_run_id=self.run_id,
                trace_ref=self.run_id,
                attributes={"event_ref": fingerprint(event_ref)},
            )
        )

    async def evaluate(
        self, principal: Principal, signal: LearningSignal
    ) -> tuple[NarrativeProposal, ...]:
        operation = RuntimeOperationRecord(
            agent_run_id=self.run_id,
            operation_ref="learning:" + signal.event_ref,
            kind=OperationKind.MODEL,
            status=OperationStatus.STARTED,
            request_fingerprint=fingerprint(asdict(signal)),
            attribution=self.attribution,
        )
        while True:
            claimed = await self.repository.begin_operation(principal, operation)
            if claimed.status == OperationStatus.SUCCEEDED:
                self.event("replayed", signal.event_ref)
                assert claimed.result is not None
                values = claimed.result["proposals"]
                if not isinstance(values, list) or not all(isinstance(v, dict) for v in values):
                    raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "LEARNING_OUTPUT_INVALID")
                return tuple(decode_proposal(v) for v in values if isinstance(v, dict))
            try:
                self.event("requested", signal.event_ref)
                async with asyncio.timeout(self.timeout_seconds):
                    proposals = await self.delegate.evaluate(principal, signal)
                if len(proposals) > 20:
                    raise fail(ErrorCategory.INVALID_STRUCTURED_OUTPUT, "LEARNING_BATCH_LIMIT")
                # Screen all proposed content before the durable operation ledger.
                # A future integrated learner may supply the same review result;
                # this injected policy does not require a second provider call.
                for proposal in proposals:
                    narratives = (
                        Narrative(
                            proposal.narrative_id,
                            1,
                            proposal.prose,
                            proposal.basis,
                            proposal.applicability,
                        ),
                        *proposal.additional_narratives,
                    )
                    for narrative in narratives:
                        if not narrative.prose:
                            continue
                        text = narrative.prose + " " + narrative.applicability
                        if contains_obvious_secret_or_payment_data(text):
                            raise fail(
                                ErrorCategory.AUTHORIZATION_DENIED, "LEARNING_PRIVACY_DENIED"
                            )
                        try:
                            permitted = await self.privacy.permit_narrative(principal, text)
                        except Exception:
                            raise PrivacyReviewUnavailable("Privacy review unavailable") from None
                        if not permitted:
                            raise fail(
                                ErrorCategory.AUTHORIZATION_DENIED, "LEARNING_PRIVACY_DENIED"
                            )
                normalized = json.loads(json.dumps([asdict(p) for p in proposals]))
            except Exception as error:
                if isinstance(error, KnowledgeDenied):
                    error = fail(ErrorCategory.AUTHORIZATION_DENIED, "LEARNING_PRIVACY_UNAVAILABLE")
                safe = (
                    error
                    if isinstance(error, PortError)
                    else fail(
                        ErrorCategory.TIMEOUT
                        if isinstance(error, TimeoutError)
                        else ErrorCategory.MODEL_UNAVAILABLE,
                        "LEARNING_TIMEOUT"
                        if isinstance(error, TimeoutError)
                        else "LEARNING_UNAVAILABLE",
                    )
                )
                failed = claimed.model_copy(
                    update={
                        "status": OperationStatus.FAILED,
                        "error": safe.error,
                        "error_code": safe.error.code,
                    }
                )
                await self.repository.finish_operation(
                    principal, failed, self.usage() if self.usage else None
                )
                if retryable(safe.error):
                    await asyncio.sleep(min(0.1 * claimed.attempt_count, 1))
                    continue
                raise safe from None
            succeeded = RuntimeOperationRecord.model_validate(
                {
                    **claimed.model_dump(),
                    "status": OperationStatus.SUCCEEDED,
                    "result": {"proposals": normalized},
                }
            )
            await self.repository.finish_operation(
                principal, succeeded, self.usage() if self.usage else None
            )
            self.event("succeeded", signal.event_ref)
            return proposals
