"""Exact canonical reads and bounded, independently persisted presentation."""

import asyncio
import time

from pib.application.models import ProductError
from pib.application.presentation.models import (
    PresentationCandidate,
    PresentationContext,
    PresentationDetail,
    PresentationKey,
    StoredPresentation,
    UserFacingIntentRepresentation,
)
from pib.application.presentation.ports import (
    IntentPresentationFidelityPort,
    IntentPresentationRendererPort,
    IntentPresentationRepository,
)
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.execution_trace import (
    ExecutionTraceService,
    Invocation,
    current_invocation,
    flush_trace,
    invocation_context,
    prepare_trace,
)
from pib.model.models import ModelUsage
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.persistence.ports import CanonicalIntentRepository

DEFAULT_CONTEXT = PresentationContext()


def fallback(canonical: CanonicalIntent, key: PresentationKey) -> UserFacingIntentRepresentation:
    """Select accepted text and direct labels; no cleanup, inference or paraphrase."""
    payload = canonical.semantic_payload
    title = "; ".join(s.text for s in payload.subjects) or (
        payload.goal.text if payload.goal else "What you'd like to follow"
    )
    details = []
    for kind, requirements in (
        ("requirement", payload.requirements),
        ("source", payload.source_requirements),
    ):
        for index, requirement in enumerate(requirements):
            label = {
                "REQUIRED": "Required",
                "PREFERRED": "Preferred",
                "ALLOWED": "Allowed",
                "EXCLUSIVE": "Only",
            }[requirement.strength]
            if kind == "source":
                label = "Sources: " + label
            value = "Exclude: " if requirement.polarity == "EXCLUDE" else ""
            value += requirement.meaning.text
            if requirement.condition:
                value += " (when: " + requirement.condition.text + ")"
            details.append(PresentationDetail(key=f"{kind}_{index}", label=label, value=value))
    for name, label, meaning in (
        ("geography", "Where", payload.geography),
        ("temporal_scope", "When", payload.temporal_scope),
        ("cadence", "How often", payload.cadence),
        ("delivery", "Delivery", payload.delivery),
        ("lifecycle", "Duration", payload.lifecycle_basis),
    ):
        if meaning:
            details.append(PresentationDetail(key=name, label=label, value=meaning.text))
    return UserFacingIntentRepresentation(
        canonical_ref=canonical.canonical_ref,
        canonical_version=canonical.version,
        presentation_version=key.fingerprint,
        title=title,
        summary=payload.goal.text if payload.goal else title,
        details=tuple(details),
        unresolved_information=tuple(item.target for item in payload.unresolved_items),
    )


class IntentPresentationService:
    def __init__(
        self,
        canonical: CanonicalIntentRepository,
        repository: IntentPresentationRepository,
        renderer: IntentPresentationRendererPort,
        fidelity: IntentPresentationFidelityPort,
        telemetry: TelemetryPort,
        trace_service: ExecutionTraceService | None = None,
        allow_revision: bool = True,
    ) -> None:
        self.canonical = canonical
        self.repository = repository
        self.renderer = renderer
        self.fidelity = fidelity
        self.telemetry = telemetry
        self.trace_service = trace_service
        self.allow_revision = allow_revision

    def key(self, ref: str, version: int, context: PresentationContext) -> PresentationKey:
        return PresentationKey(
            canonical_ref=ref,
            canonical_version=version,
            presentation_context_fingerprint=context.fingerprint,
            renderer_version=self.renderer.version,
            fidelity_version=self.fidelity.version,
        )

    async def resolve(
        self,
        principal: Principal,
        conversation: str,
        ref: str,
        version: int,
    ) -> CanonicalIntent:
        canonical = await self.canonical.get_version(principal, conversation, version)
        if canonical is None or canonical.canonical_ref != ref or canonical.version != version:
            raise ProductError("UNAVAILABLE")
        return canonical

    def event(
        self,
        name: str,
        key: PresentationKey,
        started: float,
        *,
        usage: ModelUsage | None = None,
        fallback_used: bool = False,
        failure_code: str | None = None,
    ) -> None:
        try:
            self.telemetry.emit(
                TelemetryEvent(
                    name="intent.presentation." + name,
                    agent_run_id="presentation:" + key.fingerprint,
                    trace_ref=key.canonical_ref,
                    attributes={
                        **key.model_dump(mode="json"),
                        "presentation_version": key.fingerprint,
                        "latency_ms": round((time.monotonic() - started) * 1000),
                        "fallback_used": fallback_used,
                        "failure_code": failure_code,
                        **(usage.model_dump(mode="json", exclude={"latency_ms"}) if usage else {}),
                        "model_latency_ms": usage.latency_ms if usage else None,
                    },
                )
            )
        except Exception:
            # Observability failure cannot invalidate accepted canonical meaning.
            pass

    async def read(
        self,
        principal: Principal,
        conversation: str,
        ref: str,
        version: int,
        context: PresentationContext = DEFAULT_CONTEXT,
    ) -> UserFacingIntentRepresentation:
        """Strictly no generation. Historical/pending entries use direct-text fallback."""
        canonical = await self.resolve(principal, conversation, ref, version)
        key = self.key(ref, version, context)
        try:
            stored = await self.repository.get(principal, key)
            if stored is None:
                await self.repository.request(principal, key)
        except PortError:
            stored = None
        if stored:
            return stored.representation
        self.event("fallback_used", key, time.monotonic(), fallback_used=True)
        return fallback(canonical, key)

    async def ready(
        self,
        principal: Principal,
        ref: str,
        version: int,
        context: PresentationContext = DEFAULT_CONTEXT,
    ) -> bool:
        """Keep the product in its existing working view until generation finishes.

        Persistence outages use the deterministic fallback for availability.
        """
        try:
            return (
                await self.repository.get(
                    principal,
                    self.key(ref, version, context),
                )
                is not None
            )
        except PortError:
            return True

    async def ensure(
        self,
        principal: Principal,
        conversation: str,
        ref: str,
        version: int,
        context: PresentationContext = DEFAULT_CONTEXT,
        *,
        tracking_ref: str | None = None,
    ) -> UserFacingIntentRepresentation:
        parent = current_invocation()
        owns_buffer = parent is None or not parent.defer_io
        with invocation_context(
            Invocation(
                principal=principal,
                run_id="presentation:" + ref,
                conversation_id=conversation,
                operation_ref="presentation:" + ref,
                prompt_version="presentation",
                schema_version="intent-presentation-v0.1",
                recorder=self.trace_service,
                execution_kind="APPLICATION",
                tracking_ref=tracking_ref,
                defer_io=True,
                pending=parent.pending if parent is not None and parent.defer_io else [],
            )
        ):
            if owns_buffer:
                await prepare_trace()
            try:
                return await self._ensure(principal, conversation, ref, version, context)
            finally:
                if owns_buffer:
                    await flush_trace()

    async def _ensure(
        self,
        principal: Principal,
        conversation: str,
        ref: str,
        version: int,
        context: PresentationContext,
    ) -> UserFacingIntentRepresentation:
        """Background/application generation only. Never called by GET/list."""
        canonical = await self.resolve(principal, conversation, ref, version)
        key = self.key(ref, version, context)
        started = time.monotonic()
        stored = await self.repository.get(principal, key)
        if stored:
            return stored.representation
        lease = await self.repository.claim(principal, key)
        if lease is None:
            return await self.read(principal, conversation, ref, version, context)
        self.event("requested", key, started)
        usage = []
        candidate: PresentationCandidate | None = None
        review = None
        approved = False
        try:
            async with asyncio.timeout(180):
                for attempt in range(2 if self.allow_revision else 1):
                    rendered = await self.renderer.render(
                        canonical,
                        context,
                        key,
                        candidate=candidate,
                        review=review,
                    )
                    candidate = rendered.candidate
                    usage.append(rendered.usage)
                    self.event(
                        "rendered" if attempt == 0 else "revised",
                        key,
                        started,
                        usage=rendered.usage,
                    )
                    checked = await self.fidelity.review(canonical, context, candidate)
                    review = checked.review
                    usage.append(checked.usage)
                    if any(f.code == "CANONICAL_DEFECT" for f in review.findings):
                        self.event("failed", key, started, failure_code="CANONICAL_DEFECT")
                        break
                    if review.status == "PASS":
                        approved = True
                        self.event("fidelity_passed", key, started, usage=checked.usage)
                        break
                    self.event("fidelity_rejected", key, started, usage=checked.usage)
                    if review.status != "REVISE":
                        break
        except ProductError:
            raise
        except Exception:
            # A renderer/reviewer failure must not undo canonical acceptance.
            # Persist fallback even for unexpected adapter faults; never echo errors.
            self.event("failed", key, started, failure_code="GENERATION_FAILURE")
        if approved and candidate is not None:
            representation = UserFacingIntentRepresentation(
                **candidate.model_dump(),
                canonical_ref=ref,
                canonical_version=version,
                presentation_version=key.fingerprint,
            )
        else:
            representation = fallback(canonical, key)
            self.event("fallback_used", key, started, fallback_used=True)
        value = StoredPresentation(
            key=key,
            representation=representation,
            fallback_used=not approved,
            review=review,
            usage=tuple(usage),
        )
        # A stale worker's lease cannot publish over a newer attempt. No canonical writes.
        if not await self.repository.put(principal, value, lease):
            return await self.read(principal, conversation, ref, version, context)
        return representation
