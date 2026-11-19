"""Deterministic acceptance boundary. No semantic interpretation or model access."""

import hashlib
import json
from collections.abc import Awaitable, Callable

from pydantic import BaseModel, ValidationError

from pib.agents.intent_formation.models import (
    IntentProposal,
    Meaning,
    ValidationFinding,
    WorkingIntent,
)
from pib.core.canonicalization import (
    AcceptedIntent,
    CanonicalCommit,
    CanonicalizationCode,
    CanonicalizationResult,
    Committer,
    FormationAttribution,
)
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.core.intent import IntentSemanticPayload
from pib.core.intent_semantics import (
    INTENT_SEMANTICS_VERSION,
    Authority,
    Polarity,
    Strength,
    UncertaintyKind,
)
from pib.core.types import Contract, PositiveInt, Reference, Text
from pib.identity.models import AuthorizationDecision, AuthorizationRequest, Principal
from pib.identity.ports import AuthorizationPort
from pib.observability.models import TelemetryEvent
from pib.observability.ports import TelemetryPort
from pib.persistence.models import EvidenceKind, EvidenceMetadata
from pib.persistence.ports import (
    CanonicalIntentRepository,
    ConversationRepository,
    EvidenceMetadataPort,
)


class CanonicalizationVersions(Contract):
    agent_definition_version: Text
    agent_contract_version: Text
    prompt_version: Text
    schema_version: Text
    semantic_policy_version: Text


class CanonicalizationRequest(Contract):
    """Trusted integration envelope, never a model output schema.

    reviewed_payload is the exact snapshot supplied to Fidelity, retained by
    integration. current_user_evidence_ref identifies that run's current input.
    Neither value may be inferred from the proposed meaning.
    """

    operation_ref: Reference
    idempotency_key: Reference
    principal: Principal
    conversation_id: Reference
    proposal: IntentProposal
    reviewed_payload: WorkingIntent
    current_user_evidence_ref: Reference
    intent_semantics_version: Text
    expected_current_version: PositiveInt | None
    version_attribution: CanonicalizationVersions


def rejection(code: CanonicalizationCode, operation_ref: str) -> PortError:
    category = ErrorCategory.INVALID_OPERATION
    if code in (
        CanonicalizationCode.UNSUPPORTED_SEMANTICS_VERSION,
        CanonicalizationCode.UNSUPPORTED_SCHEMA_VERSION,
    ):
        category = ErrorCategory.VERSION_INCOMPATIBLE
    elif code in (
        CanonicalizationCode.AUTHORIZATION_DENIED,
        CanonicalizationCode.EVIDENCE_NOT_AUTHORIZED,
    ):
        category = ErrorCategory.AUTHORIZATION_DENIED
    elif code in (
        CanonicalizationCode.STALE_CANONICAL_VERSION,
        CanonicalizationCode.IDEMPOTENCY_CONFLICT,
    ):
        category = ErrorCategory.CONCURRENCY_CONFLICT
    elif code == CanonicalizationCode.PERSISTENCE_UNAVAILABLE:
        category = ErrorCategory.PERSISTENCE_UNAVAILABLE
    return PortError(ControlError(category=category, code=code, operation_ref=operation_ref))


def revalidate_request(request: CanonicalizationRequest) -> CanonicalizationRequest:
    """Local schema/version gate before fingerprint lookup; no evidence or semantic checks."""

    def fail(code: CanonicalizationCode) -> None:
        raise rejection(code, request.operation_ref)

    def check_fields(value: object) -> None:
        # model_copy can put undeclared fields in __dict__ that serialization
        # silently drops. Reject them rather than fingerprinting a sanitized replay.
        if isinstance(value, BaseModel):
            if value.__dict__.keys() - type(value).model_fields.keys():
                fail(CanonicalizationCode.INVALID_PROPOSAL)
            for child in value.__dict__.values():
                check_fields(child)
        elif isinstance(value, dict):
            for child in value.values():
                check_fields(child)
        elif isinstance(value, list | tuple):
            for child in value:
                check_fields(child)

    # Read compatibility and Fidelity facts before schema validation so callers
    # get the controlled, specific reason even for unvalidated nested objects.
    try:
        raw = request.model_dump(mode="json", warnings=False, serialize_as_any=True)
    except (ValueError, TypeError):
        raise rejection(CanonicalizationCode.INVALID_PROPOSAL, request.operation_ref) from None
    check_fields(request)
    if raw.get("intent_semantics_version") != INTENT_SEMANTICS_VERSION:
        fail(CanonicalizationCode.UNSUPPORTED_SEMANTICS_VERSION)
    versions = raw.get("version_attribution", {})
    if not isinstance(versions, dict) or (
        versions.get("schema_version") != "semantic-v0.1.2"
        or versions.get("agent_contract_version") != "v0.1"
        or versions.get("semantic_policy_version") != "v0.1"
    ):
        fail(CanonicalizationCode.UNSUPPORTED_SCHEMA_VERSION)
    proposal = raw.get("proposal", {})
    if isinstance(proposal, dict):
        review = proposal.get("fidelity_review", {})
        payload = proposal.get("semantic_payload", {})
        if isinstance(review, dict) and isinstance(payload, dict):
            if review.get("status") != "PASS":
                fail(CanonicalizationCode.FIDELITY_REVIEW_NOT_PASS)
            if review.get("reviewed_revision") != payload.get("revision"):
                fail(CanonicalizationCode.FIDELITY_REVISION_MISMATCH)
    try:
        request = CanonicalizationRequest.model_validate_json(json.dumps(raw))
    except ValidationError:
        raise rejection(CanonicalizationCode.INVALID_PROPOSAL, request.operation_ref) from None
    return request


def request_fingerprint(request: CanonicalizationRequest) -> str:
    """v1: sorted-key UTF-8 JSON of the complete revalidated logical envelope.

    Tuple order is meaningful and preserved. No timestamp, generated canonical
    reference, object identity, telemetry or Runtime execution state participates.
    """
    encoded = json.dumps(
        request.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return "sha256-v1:" + hashlib.sha256(encoded).hexdigest()


def meanings(payload: IntentSemanticPayload) -> tuple[Meaning, ...]:
    items = [
        payload.goal,
        *payload.subjects,
        payload.geography,
        payload.temporal_scope,
        payload.lifecycle_basis,
        payload.cadence,
        payload.delivery,
    ]
    for requirement in (*payload.requirements, *payload.source_requirements):
        items.extend((requirement.meaning, requirement.condition))
    return tuple(item for item in items if item is not None)


def meaning_path(payload: IntentSemanticPayload, meaning: Meaning) -> str:
    for name in ("goal", "geography", "temporal_scope", "lifecycle_basis", "cadence", "delivery"):
        if getattr(payload, name) is meaning:
            return name
    for index, item in enumerate(payload.subjects):
        if item is meaning:
            return f"subjects[{index}]"
    for name in ("requirements", "source_requirements"):
        for index, item in enumerate(getattr(payload, name)):
            for field in ("meaning", "condition"):
                if getattr(item, field) is meaning:
                    return f"{name}[{index}].{field}"
    raise ValueError("meaning is not part of candidate")


class RepairableValidationError(PortError):
    """Only emitted after all referenced evidence passed ownership/source checks."""

    def __init__(
        self,
        operation_ref: str,
        finding: ValidationFinding,
        code: CanonicalizationCode = CanonicalizationCode.SEMANTIC_AUTHORITY_INVALID,
    ) -> None:
        super().__init__(rejection(code, operation_ref).error)
        self.finding = finding


def representation_finding(payload: WorkingIntent) -> ValidationFinding | None:
    for name in ("requirements", "source_requirements"):
        for index, item in enumerate(getattr(payload, name)):
            if item.polarity == Polarity.EXCLUDE and item.strength in (
                Strength.ALLOWED,
                Strength.EXCLUSIVE,
            ):
                return ValidationFinding(
                    field_path=f"{name}[{index}]",
                    reason="INVALID_SEMANTIC_COMBINATION",
                    candidate_revision=payload.revision,
                    support_refs=(),
                    source_classes=(),
                )
    for index, item in enumerate(payload.unresolved_items):
        if item.classification == UncertaintyKind.BLOCKING:
            return ValidationFinding(
                field_path=f"unresolved_items[{index}]",
                reason="BLOCKING_UNRESOLVED_ITEM",
                candidate_revision=payload.revision,
                support_refs=(),
                source_classes=(),
            )
    return None


class CanonicalizationValidator:
    def __init__(
        self, *, conversations: ConversationRepository, evidence: EvidenceMetadataPort
    ) -> None:
        self._conversations = conversations
        self._evidence = evidence

    async def validate(self, request: CanonicalizationRequest) -> CanonicalizationRequest:
        def fail(code: CanonicalizationCode) -> None:
            raise rejection(code, request.operation_ref)

        request = revalidate_request(request)
        if request.proposal.semantic_payload != request.reviewed_payload:
            fail(CanonicalizationCode.INVALID_PROPOSAL)
        if (
            request.proposal.agent_definition_version
            != request.version_attribution.agent_definition_version
        ):
            fail(CanonicalizationCode.INVALID_PROPOSAL)
        payload = request.proposal.semantic_payload
        finding = representation_finding(payload)
        if finding is not None:
            fail(CanonicalizationCode(finding.reason))
        await self.validate_candidate(
            principal=request.principal,
            conversation_id=request.conversation_id,
            payload=payload,
            provenance_refs=request.proposal.provenance_refs,
            current_user_evidence_ref=request.current_user_evidence_ref,
            operation_ref=request.operation_ref,
        )
        return request

    async def validate_candidate(
        self,
        *,
        principal: Principal,
        conversation_id: str,
        payload: WorkingIntent,
        provenance_refs: tuple[str, ...],
        current_user_evidence_ref: str,
        operation_ref: str,
    ) -> None:
        """Advisory provenance gate; never a Fidelity certificate or commitment."""

        def fail(code: CanonicalizationCode) -> None:
            raise rejection(code, operation_ref)

        refs = set(provenance_refs)
        material = {ref for meaning in meanings(payload) for ref in meaning.evidence_refs}
        material.update(ref for item in payload.unresolved_items for ref in item.evidence_refs)
        if not material.issubset(refs):
            fail(CanonicalizationCode.INVALID_PROPOSAL)
        metadata: dict[str, EvidenceMetadata] = {}
        visiting: set[str] = set()

        async def resolve(ref: str) -> None:
            if ref in metadata:
                return
            if ref in visiting:
                fail(CanonicalizationCode.INVALID_PROPOSAL)
            visiting.add(ref)
            try:
                item = await self._evidence.resolve(principal, ref)
            except PortError as error:
                if error.error.category == ErrorCategory.AUTHORIZATION_DENIED:
                    fail(CanonicalizationCode.EVIDENCE_NOT_AUTHORIZED)
                raise
            if item is None:
                fail(CanonicalizationCode.EVIDENCE_NOT_FOUND)
                return
            try:
                item = EvidenceMetadata.model_validate_json(item.model_dump_json(warnings=False))
            except ValidationError:
                raise rejection(CanonicalizationCode.INVALID_PROPOSAL, operation_ref) from None
            if (item.owner_user_id, item.tenant_id) != (
                principal.user_id,
                principal.tenant_id,
            ):
                fail(CanonicalizationCode.EVIDENCE_NOT_AUTHORIZED)
            if item.evidence_ref != ref or (
                item.conversation_id is not None and item.conversation_id != conversation_id
            ):
                fail(CanonicalizationCode.EVIDENCE_SCOPE_MISMATCH)
            if not item.immutable or item.kind in (
                EvidenceKind.CAPABILITY_FEEDBACK,
                EvidenceKind.ASSISTANT,
            ):
                fail(CanonicalizationCode.SEMANTIC_AUTHORITY_INVALID)
            if item.kind in (EvidenceKind.USER_EXPRESSION, EvidenceKind.STRUCTURED_USER_RESPONSE):
                if item.conversation_id != conversation_id:
                    fail(CanonicalizationCode.EVIDENCE_SCOPE_MISMATCH)
                try:
                    record = await self._conversations.get(principal, ref)
                except PortError as error:
                    if error.error.category == ErrorCategory.AUTHORIZATION_DENIED:
                        fail(CanonicalizationCode.EVIDENCE_NOT_AUTHORIZED)
                    raise
                if record is None:
                    fail(CanonicalizationCode.EVIDENCE_NOT_FOUND)
                elif (
                    record.evidence_ref != ref
                    or record.conversation_id != conversation_id
                    or record.role != "user"
                    or record.derived_from_refs != item.source_refs
                ):
                    fail(CanonicalizationCode.EVIDENCE_SCOPE_MISMATCH)
            if not set(item.source_refs).issubset(refs):
                fail(CanonicalizationCode.INVALID_PROPOSAL)
            for source in item.source_refs:
                await resolve(source)
            visiting.remove(ref)
            metadata[ref] = item

        for ref in sorted(refs | {current_user_evidence_ref}):
            await resolve(ref)
        if metadata[current_user_evidence_ref].kind not in (
            EvidenceKind.USER_EXPRESSION,
            EvidenceKind.STRUCTURED_USER_RESPONSE,
        ):
            fail(CanonicalizationCode.SEMANTIC_AUTHORITY_INVALID)
        for meaning in meanings(payload):
            support = [metadata[ref] for ref in meaning.evidence_refs]
            # Existential source-class checks permit complete mixed-source
            # composites; they do not assert authority for individual clauses.
            compatible = True
            if meaning.authority == Authority.CURRENT_USER:
                compatible = any(
                    item.evidence_ref == current_user_evidence_ref
                    and item.kind == EvidenceKind.USER_EXPRESSION
                    for item in support
                )
            elif meaning.authority == Authority.CURRENT_STRUCTURED_RESPONSE:
                compatible = any(
                    item.evidence_ref == current_user_evidence_ref
                    and item.kind == EvidenceKind.STRUCTURED_USER_RESPONSE
                    for item in support
                )
            elif meaning.authority == Authority.EARLIER_USER:
                compatible = any(
                    item.evidence_ref != current_user_evidence_ref
                    and item.kind
                    in (EvidenceKind.USER_EXPRESSION, EvidenceKind.STRUCTURED_USER_RESPONSE)
                    for item in support
                )
            elif meaning.authority == Authority.EXPLICIT_CONTEXT:
                compatible = any(item.kind == EvidenceKind.EXPLICIT_CONTEXT for item in support)
            if not compatible:
                # Missing/foreign/mutable/assistant evidence was rejected above.
                # Only this precise compatibility defect permits reassessment.
                if len(meaning.evidence_refs) > 64:
                    fail(CanonicalizationCode.SEMANTIC_AUTHORITY_INVALID)
                raise RepairableValidationError(
                    operation_ref,
                    ValidationFinding(
                        field_path=meaning_path(payload, meaning),
                        candidate_revision=payload.revision,
                        support_refs=meaning.evidence_refs,
                        source_classes=tuple(item.kind.value for item in support),
                    ),
                )
        finding = representation_finding(payload)
        if finding is not None:
            # An early advisory route only after evidence eligibility is established.
            # Agent #1 decides whether to revise, ask a real question or stop.
            raise RepairableValidationError(
                operation_ref, finding, CanonicalizationCode(finding.reason)
            )


class CanonicalizationService:
    def __init__(
        self,
        *,
        validator: CanonicalizationValidator,
        repository: CanonicalIntentRepository,
        authorization: AuthorizationPort,
        telemetry: TelemetryPort,
    ) -> None:
        self._validator = validator
        self._repository = repository
        self._authorization = authorization
        self._telemetry = telemetry

    async def check_candidate(
        self,
        *,
        principal: Principal,
        conversation_id: str,
        payload: WorkingIntent,
        provenance_refs: tuple[str, ...],
        current_user_evidence_ref: str,
        operation_ref: str,
    ) -> None:
        decision = await self._authorization.authorize(
            AuthorizationRequest(
                principal=principal,
                action="intent.canonicalize",
                resource_ref=conversation_id,
            )
        )
        decision = AuthorizationDecision.model_validate_json(decision.model_dump_json())
        if not decision.allowed:
            raise rejection(CanonicalizationCode.AUTHORIZATION_DENIED, operation_ref)
        await self._validator.validate_candidate(
            principal=principal,
            conversation_id=conversation_id,
            payload=payload,
            provenance_refs=provenance_refs,
            current_user_evidence_ref=current_user_evidence_ref,
            operation_ref=operation_ref,
        )

    async def canonicalize(
        self,
        request: CanonicalizationRequest,
        *,
        before_accept: Callable[[], Awaitable[None]] | None = None,
    ) -> CanonicalizationResult:
        authorization_policy_version: str | None = None

        def event(
            name: str, *, code: str | None = None, result: CanonicalizationResult | None = None
        ) -> None:
            self._telemetry.emit(
                TelemetryEvent(
                    name=f"intent.canonicalization.{name}",
                    agent_run_id=request.operation_ref,
                    trace_ref=request.operation_ref,
                    attributes={
                        "operation_ref": request.operation_ref,
                        "expected_current_version": request.expected_current_version,
                        "reason_code": code,
                        "canonical_ref": result.receipt.canonical_ref if result else None,
                        "version": result.receipt.version if result else None,
                        "intent_semantics_version": (
                            INTENT_SEMANTICS_VERSION
                            if getattr(request, "intent_semantics_version", None)
                            == INTENT_SEMANTICS_VERSION
                            else None
                        ),
                        "authorization_policy_version": authorization_policy_version,
                    },
                )
            )

        event("requested")
        try:
            decision = await self._authorization.authorize(
                AuthorizationRequest(
                    principal=request.principal,
                    action="intent.canonicalize",
                    resource_ref=request.conversation_id,
                )
            )
            try:
                decision = AuthorizationDecision.model_validate_json(decision.model_dump_json())
            except ValidationError:
                raise rejection(
                    CanonicalizationCode.AUTHORIZATION_DENIED, request.operation_ref
                ) from None
            authorization_policy_version = decision.policy_version
            if not decision.allowed:
                raise rejection(CanonicalizationCode.AUTHORIZATION_DENIED, request.operation_ref)
            request = revalidate_request(request)
            fingerprint = request_fingerprint(request)
            replay = await self._repository.lookup_operation(
                request.principal, request.conversation_id, request.idempotency_key, fingerprint
            )
            if replay is not None:
                event("idempotent_replay", result=replay)
                return replay
            request = await self._validator.validate(request)
            event("validated")
            proposal = request.proposal
            accepted = AcceptedIntent(
                conversation_id=request.conversation_id,
                intent_semantics_version="v0.1",
                semantic_payload=IntentSemanticPayload.model_validate(
                    proposal.semantic_payload.model_dump(exclude={"revision"})
                ),
                provenance_refs=proposal.provenance_refs,
                formation_attribution=FormationAttribution(
                    **request.version_attribution.model_dump(),
                    proposal_revision=proposal.semantic_payload.revision,
                    fidelity_reviewed_revision=proposal.fidelity_review.reviewed_revision,
                ),
                committed_by=Committer(**request.principal.model_dump()),
                operation_ref=request.operation_ref,
                authorization_policy_version=decision.policy_version,
            )
            # Reconcile an existing acceptance above even if an advisory dependency
            # has since changed. New effects still require its current authority.
            if before_accept is not None:
                await before_accept()
            result = await self._repository.commit_next(
                CanonicalCommit(
                    accepted=accepted,
                    expected_current_version=request.expected_current_version,
                    idempotency_key=request.idempotency_key,
                    request_fingerprint=fingerprint,
                )
            )
        except PortError as error:
            if error.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE:
                error = rejection(
                    CanonicalizationCode.PERSISTENCE_UNAVAILABLE, request.operation_ref
                )
            elif (
                error.error.category == ErrorCategory.AUTHORIZATION_DENIED
                and error.error.code
                not in (
                    CanonicalizationCode.AUTHORIZATION_DENIED,
                    CanonicalizationCode.EVIDENCE_NOT_AUTHORIZED,
                )
            ):
                error = rejection(CanonicalizationCode.AUTHORIZATION_DENIED, request.operation_ref)
            if error.error.code == CanonicalizationCode.STALE_CANONICAL_VERSION:
                event("version_conflict", code=error.error.code)
            event("rejected", code=error.error.code)
            raise error from None
        event("idempotent_replay" if result.replayed else "committed", result=result)
        return result
