"""Deterministic section-13 acceptance/security/recovery contract, no model calls."""

import asyncio
import copy
import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from pydantic import ValidationError

from pib.adapters.in_memory.canonical_intents import InMemoryCanonicalIntentRepository
from pib.agents.intent_formation.canonicalization import (
    CanonicalizationRequest,
    CanonicalizationService,
    CanonicalizationValidator,
    request_fingerprint,
)
from pib.core.canonicalization import CanonicalIntent
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.persistence.models import ConversationEvidence, EvidenceKind, EvidenceMetadata


def run(awaitable):
    return asyncio.run(awaitable)


def request_data():
    payload = {
        "revision": 1,
        "goal": {
            "text": "Understand a subject",
            "authority": "CURRENT_USER",
            "evidence_refs": ["turn:current"],
        },
        "lifecycle": "ONE_SHOT",
        "lifecycle_basis": {
            "text": "One information task",
            "authority": "CURRENT_USER",
            "evidence_refs": ["turn:current"],
        },
    }
    return {
        "operation_ref": "operation:1",
        "idempotency_key": "key:1",
        "principal": {"user_id": "alice", "tenant_id": "tenant:1"},
        "conversation_id": "conversation:1",
        "intent_semantics_version": "v0.1",
        "expected_current_version": None,
        "current_user_evidence_ref": "turn:current",
        "reviewed_payload": copy.deepcopy(payload),
        "version_attribution": {
            "agent_definition_version": "semantic-v0.4",
            "agent_contract_version": "v0.1",
            "schema_version": "semantic-v0.1.2",
            "prompt_version": "v0.4",
            "semantic_policy_version": "v0.1",
        },
        "proposal": {
            "semantic_payload": payload,
            "provenance_refs": ["turn:current"],
            "fidelity_review": {"status": "PASS", "reviewed_revision": 1},
            "clarification_count": 0,
            "agent_definition_version": "semantic-v0.4",
        },
    }


class Evidence:
    def __init__(self):
        self.items = {}
        self.records = {}
        self.conceal_foreign = True
        self.add("turn:current", EvidenceKind.USER_EXPRESSION)

    def add(self, ref, kind, **updates):
        item = EvidenceMetadata(
            evidence_ref=ref,
            owner_user_id="alice",
            tenant_id="tenant:1",
            conversation_id="conversation:1",
            kind=kind,
            immutable=True,
        ).model_copy(update=updates)
        self.items[ref] = item
        if kind in (EvidenceKind.USER_EXPRESSION, EvidenceKind.STRUCTURED_USER_RESPONSE):
            self.records[ref] = ConversationEvidence(
                evidence_ref=ref,
                conversation_id=item.conversation_id,
                original_expression="Original user evidence, never emitted in telemetry",
                role="user",
                derived_from_refs=item.source_refs,
            )

    async def resolve(self, principal, evidence_ref):
        item = self.items.get(evidence_ref)
        if (
            item
            and self.conceal_foreign
            and (item.owner_user_id != principal.user_id or item.tenant_id != principal.tenant_id)
        ):
            return None
        return item

    async def get(self, principal, evidence_ref):
        return self.records.get(evidence_ref)


class Authorization:
    async def authorize(self, request):
        assert request.action == "intent.canonicalize"
        return AuthorizationDecision(
            allowed=request.principal == Principal(user_id="alice", tenant_id="tenant:1")
            and request.resource_ref == "conversation:1",
            policy_version="owner-policy-v0.1",
            reason_code="OWNER_SCOPE",
        )


class Telemetry:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


def setup(repository=None):
    evidence = Evidence()
    telemetry = Telemetry()
    repository = repository or InMemoryCanonicalIntentRepository()
    service = CanonicalizationService(
        validator=CanonicalizationValidator(conversations=evidence, evidence=evidence),
        repository=repository,
        authorization=Authorization(),
        telemetry=telemetry,
    )
    return service, repository, evidence, telemetry


def raw_ingress(data):
    # Outer identity and attribution stay typed; nested untrusted proposal is raw.
    original = CanonicalizationRequest.model_validate(request_data())
    return original.model_copy(
        update={
            **{
                key: value
                for key, value in data.items()
                if key not in ("principal", "version_attribution", "reviewed_payload")
            },
            "principal": Principal.model_validate(data["principal"]),
            "version_attribution": original.version_attribution.model_copy(
                update=data["version_attribution"]
            ),
            "reviewed_payload": original.reviewed_payload.model_copy(
                update=data["reviewed_payload"]
            ),
        }
    )


def reject_raw(service, data, code):
    with pytest.raises(PortError) as exc:
        run(service.canonicalize(raw_ingress(data)))
    assert exc.value.error.code == code


def test_acceptance_revision_history_and_canonical_shape():
    service, repo, _, telemetry = setup()
    first = CanonicalizationRequest.model_validate(request_data())
    receipt1 = run(service.canonicalize(first)).receipt
    data = request_data()
    data.update(operation_ref="operation:2", idempotency_key="key:2", expected_current_version=1)
    data["proposal"]["semantic_payload"]["revision"] = 2
    data["proposal"]["fidelity_review"]["reviewed_revision"] = 2
    data["reviewed_payload"]["revision"] = 2
    receipt2 = run(service.canonicalize(CanonicalizationRequest.model_validate(data))).receipt
    assert (receipt1.version, receipt2.version) == (1, 2)
    assert receipt1.canonical_ref == receipt2.canonical_ref
    v1 = run(repo.get_version(first.principal, first.conversation_id, 1))
    v2 = run(repo.current(first.principal, first.conversation_id))
    assert v1.version == 1 and v2.version == 2
    assert v2.intent_semantics_version == "v0.1"
    assert v2.formation_attribution.proposal_revision == 2
    assert v2.committed_by.user_id == "alice"
    assert v2.authorization_policy_version == "owner-policy-v0.1"
    assert "revision" not in v2.semantic_payload.model_dump()
    assert CanonicalIntent.model_validate_json(v2.model_dump_json()) == v2
    with pytest.raises(ValidationError):
        v1.version = 3
    assert run(repo.current(Principal(user_id="bob"), first.conversation_id)) is None
    assert [event.name.split(".")[-1] for event in telemetry.events] == [
        "requested",
        "validated",
        "committed",
        "requested",
        "validated",
        "committed",
    ]
    assert "Original user evidence" not in json.dumps([e.model_dump() for e in telemetry.events])


@pytest.mark.parametrize("classification", ["MATERIAL_BUT_OPTIONAL", "SAFE_TO_PRESERVE"])
def test_preservable_uncertainty(classification):
    service, repo, _, _ = setup()
    data = request_data()
    data["proposal"]["semantic_payload"]["unresolved_items"] = [
        {
            "item_ref": "gap:1",
            "target": "open scope",
            "classification": classification,
            "reason": "Preserve uncertainty",
            "evidence_refs": ["turn:current"],
        }
    ]
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    request = CanonicalizationRequest.model_validate(data)
    run(service.canonicalize(request))
    assert (
        run(repo.current(request.principal, request.conversation_id))
        .semantic_payload.unresolved_items[0]
        .classification
        == classification
    )


@pytest.mark.parametrize("status", ["REVISE", "CLARIFY"])
def test_nonpass(status):
    service, _, _, _ = setup()
    data = request_data()
    data["proposal"]["fidelity_review"]["status"] = status
    reject_raw(service, data, "FIDELITY_REVIEW_NOT_PASS")


def test_review_revision_and_exact_payload():
    service, _, _, _ = setup()
    data = request_data()
    data["proposal"]["fidelity_review"]["reviewed_revision"] = 2
    reject_raw(service, data, "FIDELITY_REVISION_MISMATCH")
    data = request_data()
    data["reviewed_payload"]["goal"]["text"] = "Different reviewed meaning"
    reject_raw(service, data, "INVALID_PROPOSAL")


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("intent_semantics_version", None, "UNSUPPORTED_SEMANTICS_VERSION"),
        ("intent_semantics_version", "v999", "UNSUPPORTED_SEMANTICS_VERSION"),
        ("expected_current_version", 0, "INVALID_PROPOSAL"),
    ],
)
def test_invalid_envelope(field, value, code):
    service, _, _, _ = setup()
    data = request_data()
    data[field] = value
    reject_raw(service, data, code)


@pytest.mark.parametrize(
    "field", ["schema_version", "agent_contract_version", "semantic_policy_version"]
)
def test_unsupported_versions(field):
    service, _, _, _ = setup()
    data = request_data()
    data["version_attribution"][field] = "v999"
    reject_raw(service, data, "UNSUPPORTED_SCHEMA_VERSION")


@pytest.mark.parametrize("strength", ["ALLOWED", "EXCLUSIVE"])
@pytest.mark.parametrize("field", ["requirements", "source_requirements"])
def test_undefined_combinations(strength, field):
    service, _, _, _ = setup()
    data = request_data()
    data["proposal"]["semantic_payload"][field] = [
        {
            "meaning": copy.deepcopy(data["proposal"]["semantic_payload"]["goal"]),
            "strength": strength,
            "polarity": "EXCLUDE",
        }
    ]
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    reject_raw(service, data, "INVALID_SEMANTIC_COMBINATION")


def test_blocking_and_invalid_lifecycle():
    service, _, _, _ = setup()
    data = request_data()
    data["proposal"]["semantic_payload"]["unresolved_items"] = [
        {
            "item_ref": "gap:1",
            "target": "scope",
            "classification": "BLOCKING",
            "reason": "Need user response",
        }
    ]
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    reject_raw(service, data, "BLOCKING_UNRESOLVED_ITEM")
    data = request_data()
    data["proposal"]["semantic_payload"]["lifecycle_basis"] = None
    reject_raw(service, data, "INVALID_PROPOSAL")


@pytest.mark.parametrize("field", ["receipt", "canonical_ref", "principal", "committed_by"])
def test_proposal_cannot_create_canonical_or_identity_fields(field):
    service, _, _, _ = setup()
    data = request_data()
    data["proposal"][field] = {"user_id": "bob"}
    reject_raw(service, data, "INVALID_PROPOSAL")


def test_missing_attribution_and_provenance_coverage():
    service, _, _, _ = setup()
    data = request_data()
    del data["proposal"]["agent_definition_version"]
    reject_raw(service, data, "INVALID_PROPOSAL")
    data = request_data()
    data["proposal"]["provenance_refs"] = ["context:1"]
    reject_raw(service, data, "INVALID_PROPOSAL")


@pytest.mark.parametrize(
    "change,code",
    [
        ({"owner_user_id": "bob"}, "EVIDENCE_NOT_FOUND"),
        ({"tenant_id": "foreign"}, "EVIDENCE_NOT_FOUND"),
        ({"conversation_id": "conversation:other"}, "EVIDENCE_SCOPE_MISMATCH"),
        ({"immutable": False}, "SEMANTIC_AUTHORITY_INVALID"),
        ({"kind": EvidenceKind.CAPABILITY_FEEDBACK}, "SEMANTIC_AUTHORITY_INVALID"),
        ({"kind": EvidenceKind.ASSISTANT}, "SEMANTIC_AUTHORITY_INVALID"),
        ({"kind": EvidenceKind.EXPLICIT_CONTEXT}, "SEMANTIC_AUTHORITY_INVALID"),
    ],
)
def test_evidence_boundaries(change, code):
    service, _, evidence, _ = setup()
    evidence.items["turn:current"] = evidence.items["turn:current"].model_copy(update=change)
    reject_raw(service, request_data(), code)


def test_missing_and_foreign_even_if_adapter_exposes_metadata():
    service, _, evidence, _ = setup()
    evidence.items.clear()
    reject_raw(service, request_data(), "EVIDENCE_NOT_FOUND")
    evidence.add("turn:current", EvidenceKind.USER_EXPRESSION, owner_user_id="bob")
    evidence.conceal_foreign = False
    reject_raw(service, request_data(), "EVIDENCE_NOT_AUTHORIZED")
    evidence.add("turn:current", EvidenceKind.USER_EXPRESSION)
    evidence.records.clear()
    reject_raw(service, request_data(), "EVIDENCE_NOT_FOUND")


def test_feedback_extra_provenance_and_source_closure():
    service, _, evidence, _ = setup()
    data = request_data()
    data["proposal"]["provenance_refs"].append("feedback:1")
    evidence.add("feedback:1", EvidenceKind.CAPABILITY_FEEDBACK)
    reject_raw(service, data, "SEMANTIC_AUTHORITY_INVALID")
    evidence.items["feedback:1"] = evidence.items["feedback:1"].model_copy(
        update={
            "kind": EvidenceKind.EXPLICIT_CONTEXT,
            "source_refs": ("missing:source",),
        }
    )
    reject_raw(service, data, "INVALID_PROPOSAL")
    data["proposal"]["provenance_refs"].append("missing:source")
    reject_raw(service, data, "EVIDENCE_NOT_FOUND")


@pytest.mark.parametrize(
    "authority,kind",
    [
        ("CURRENT_STRUCTURED_RESPONSE", EvidenceKind.USER_EXPRESSION),
        ("EXPLICIT_CONTEXT", EvidenceKind.INFERRED_CONTEXT),
        ("EARLIER_USER", EvidenceKind.EXPLICIT_CONTEXT),
    ],
)
def test_incompatible_authority(authority, kind):
    service, _, evidence, _ = setup()
    data = request_data()
    evidence.add("support:1", kind)
    data["proposal"]["semantic_payload"]["goal"].update(
        authority=authority, evidence_refs=["support:1"]
    )
    data["proposal"]["provenance_refs"].append("support:1")
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    reject_raw(service, data, "SEMANTIC_AUTHORITY_INVALID")


def test_structured_current_and_mixed_source_authority():
    service, _, evidence, _ = setup()
    evidence.add("turn:current", EvidenceKind.STRUCTURED_USER_RESPONSE)
    evidence.add("context:1", EvidenceKind.EXPLICIT_CONTEXT, conversation_id=None)
    data = request_data()
    for field in ("goal", "lifecycle_basis"):
        data["proposal"]["semantic_payload"][field]["authority"] = "CURRENT_STRUCTURED_RESPONSE"
    data["proposal"]["semantic_payload"]["goal"]["evidence_refs"].append("context:1")
    data["proposal"]["provenance_refs"].append("context:1")
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    assert (
        run(service.canonicalize(CanonicalizationRequest.model_validate(data))).receipt.version == 1
    )


def test_current_user_composite_not_all_sources_need_be_current():
    service, _, evidence, _ = setup()
    evidence.add("context:1", EvidenceKind.EXPLICIT_CONTEXT, conversation_id=None)
    data = request_data()
    data["proposal"]["semantic_payload"]["goal"]["evidence_refs"].append("context:1")
    data["proposal"]["provenance_refs"].append("context:1")
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    assert (
        run(service.canonicalize(CanonicalizationRequest.model_validate(data))).receipt.version == 1
    )


@pytest.mark.parametrize(
    "principal",
    [
        {"user_id": "bob", "tenant_id": "tenant:1"},
        {"user_id": "alice", "tenant_id": "other-tenant"},
    ],
)
def test_foreign_principal(principal):
    service, repo, _, _ = setup()
    data = request_data()
    data["principal"] = principal
    reject_raw(service, data, "AUTHORIZATION_DENIED")
    assert (
        run(repo.current(Principal(user_id="alice", tenant_id="tenant:1"), "conversation:1"))
        is None
    )


def test_idempotent_replay_lost_ack_and_stale_version():
    service, repo, _, telemetry = setup()
    request = CanonicalizationRequest.model_validate(request_data())
    lost_ack = run(service.canonicalize(request))
    replay = run(
        service.canonicalize(CanonicalizationRequest.model_validate_json(request.model_dump_json()))
    )
    assert replay.replayed and replay.receipt == lost_ack.receipt
    assert run(repo.get_version(request.principal, request.conversation_id, 2)) is None
    data = request_data()
    data["operation_ref"] = "changed"
    reject_raw(service, data, "IDEMPOTENCY_CONFLICT")
    data["idempotency_key"] = "new:key"
    reject_raw(service, data, "STALE_CANONICAL_VERSION")
    assert any(event.name.endswith("idempotent_replay") for event in telemetry.events)
    assert any(event.name.endswith("version_conflict") for event in telemetry.events)


def test_v2_cannot_be_overwritten_by_expected_v1():
    service, _, _, _ = setup()
    request = CanonicalizationRequest.model_validate(request_data())
    run(service.canonicalize(request))
    run(
        service.canonicalize(
            request.model_copy(
                update={
                    "expected_current_version": 1,
                    "operation_ref": "op:2",
                    "idempotency_key": "key:2",
                }
            )
        )
    )
    reject_raw(
        service,
        {
            **request_data(),
            "expected_current_version": 1,
            "operation_ref": "op:3",
            "idempotency_key": "key:3",
        },
        "STALE_CANONICAL_VERSION",
    )


def test_concurrent_commit_compare_and_set():
    service, repo, _, _ = setup()
    barrier = Barrier(2)
    original = CanonicalizationRequest.model_validate(request_data())

    def attempt(number):
        request = original.model_copy(
            update={"operation_ref": f"op:{number}", "idempotency_key": f"key:{number}"}
        )
        barrier.wait(timeout=5)
        try:
            return run(service.canonicalize(request)).receipt.version
        except PortError as exc:
            return exc.error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, (1, 2)))
    assert sorted(map(str, results)) == ["1", "STALE_CANONICAL_VERSION"]
    assert run(repo.get_version(original.principal, original.conversation_id, 2)) is None


@pytest.mark.parametrize("stage", ["version_staged", "idempotency_staged", "before_publish"])
@pytest.mark.parametrize("existing", [False, True])
def test_failure_has_no_partial_publication(stage, existing):
    class FailingRepository(InMemoryCanonicalIntentRepository):
        fail_stage = None

        def _before_publish(self, current_stage):
            if current_stage == self.fail_stage:
                raise OSError("simulated commit failure")

    repo = FailingRepository()
    service, _, _, _ = setup(repo)
    request = CanonicalizationRequest.model_validate(request_data())
    if existing:
        run(service.canonicalize(request))
        request = request.model_copy(
            update={
                "expected_current_version": 1,
                "operation_ref": "op:2",
                "idempotency_key": "key:2",
            }
        )
    repo.fail_stage = stage
    with pytest.raises(PortError) as exc:
        run(service.canonicalize(request))
    assert exc.value.error.code == "PERSISTENCE_UNAVAILABLE"
    current = run(repo.current(request.principal, request.conversation_id))
    assert (current.version if current else None) == (1 if existing else None)
    repo.fail_stage = None
    result = run(service.canonicalize(request))
    assert not result.replayed
    assert result.receipt.version == (2 if existing else 1)
    assert run(service.canonicalize(request)).receipt == result.receipt


def test_fingerprint_deterministic_complete_and_order_independent_for_json_keys():
    data = request_data()
    a = CanonicalizationRequest.model_validate(data)
    b = CanonicalizationRequest.model_validate(dict(reversed(list(data.items()))))
    assert request_fingerprint(a) == request_fingerprint(b)
    for field, value in [
        ("expected_current_version", 1),
        ("operation_ref", "op:other"),
        ("idempotency_key", "key:other"),
        ("conversation_id", "conv:other"),
    ]:
        assert request_fingerprint(a.model_copy(update={field: value})) != request_fingerprint(a)


def test_missing_semantics_has_no_default():
    service, _, _, _ = setup()
    data = request_data()
    del data["intent_semantics_version"]
    with pytest.raises(ValidationError):
        CanonicalizationRequest.model_validate(data)
    request = CanonicalizationRequest.model_validate(request_data())
    raw = request.model_dump()
    del raw["intent_semantics_version"]
    with pytest.raises(PortError) as exc:
        run(service.canonicalize(CanonicalizationRequest.model_construct(**raw)))
    assert exc.value.error.code == "UNSUPPORTED_SEMANTICS_VERSION"


def test_attribution_consistency():
    service, _, _, _ = setup()
    data = request_data()
    data["proposal"]["agent_definition_version"] = "unattributed-agent"
    reject_raw(service, data, "INVALID_PROPOSAL")


def test_same_key_changed_meaning_conflicts():
    service, _, _, _ = setup()
    run(service.canonicalize(CanonicalizationRequest.model_validate(request_data())))
    data = request_data()
    data["proposal"]["semantic_payload"]["goal"]["text"] = "A different goal"
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    reject_raw(service, data, "IDEMPOTENCY_CONFLICT")


def test_actual_lost_ack_after_commit():
    service, repo, _, _ = setup()
    request = CanonicalizationRequest.model_validate(request_data())

    async def transport():
        await service.canonicalize(request)
        raise ConnectionError("acknowledgement lost")

    with pytest.raises(ConnectionError):
        run(transport())
    retry = run(service.canonicalize(request))
    assert retry.replayed and retry.receipt.version == 1
    assert run(repo.get_version(request.principal, request.conversation_id, 2)) is None


def test_concurrent_identical_requests_replay_once():
    service, repo, _, _ = setup()
    request = CanonicalizationRequest.model_validate(request_data())
    barrier = Barrier(2)

    def attempt(_):
        barrier.wait(timeout=5)
        return run(service.canonicalize(request))

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, (1, 2)))
    assert results[0].receipt == results[1].receipt
    assert sorted(result.replayed for result in results) == [False, True]
    assert run(repo.get_version(request.principal, request.conversation_id, 2)) is None


def test_source_cycles_and_transitive_foreign_evidence():
    service, _, evidence, _ = setup()
    evidence.add("context:a", EvidenceKind.EXPLICIT_CONTEXT, source_refs=("context:b",))
    evidence.add("context:b", EvidenceKind.EXPLICIT_CONTEXT, source_refs=("context:a",))
    data = request_data()
    data["proposal"]["provenance_refs"].extend(("context:a", "context:b"))
    reject_raw(service, data, "INVALID_PROPOSAL")
    evidence.items["context:b"] = evidence.items["context:b"].model_copy(
        update={"source_refs": (), "owner_user_id": "bob"}
    )
    reject_raw(service, data, "EVIDENCE_NOT_FOUND")


@pytest.mark.parametrize(
    "authority,kind",
    [
        ("EARLIER_USER", EvidenceKind.USER_EXPRESSION),
        ("EXPLICIT_CONTEXT", EvidenceKind.EXPLICIT_CONTEXT),
        ("INFERRED", EvidenceKind.INFERRED_CONTEXT),
    ],
)
def test_valid_noncurrent_authorities(authority, kind):
    service, _, evidence, _ = setup()
    evidence.add("support:1", kind)
    data = request_data()
    data["proposal"]["semantic_payload"]["goal"].update(
        authority=authority, evidence_refs=["support:1"]
    )
    data["proposal"]["provenance_refs"].append("support:1")
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    result = run(service.canonicalize(CanonicalizationRequest.model_validate(data)))
    assert result.receipt.version == 1


def test_infrastructure_failure_uses_control_error_and_rejected_event():
    class UnavailableRepository(InMemoryCanonicalIntentRepository):
        async def commit_next(self, command):
            raise PortError(
                ControlError(
                    category=ErrorCategory.PERSISTENCE_UNAVAILABLE,
                    code="adapter_storage_unavailable",
                )
            )

    service, _, _, telemetry = setup(UnavailableRepository())
    reject_raw(service, request_data(), "PERSISTENCE_UNAVAILABLE")
    assert telemetry.events[-1].name == "intent.canonicalization.rejected"
    assert telemetry.events[-1].attributes["reason_code"] == "PERSISTENCE_UNAVAILABLE"


def test_port_access_denial_maps_to_evidence_reason():
    class DeniedEvidence(Evidence):
        async def resolve(self, principal, evidence_ref):
            raise PortError(
                ControlError(
                    category=ErrorCategory.AUTHORIZATION_DENIED, code="evidence_access_denied"
                )
            )

    service = CanonicalizationService(
        validator=CanonicalizationValidator(conversations=Evidence(), evidence=DeniedEvidence()),
        repository=InMemoryCanonicalIntentRepository(),
        authorization=Authorization(),
        telemetry=Telemetry(),
    )
    reject_raw(service, request_data(), "EVIDENCE_NOT_AUTHORIZED")


class ReplayEvidence(Evidence):
    def __init__(self):
        super().__init__()
        self.metadata_calls = 0
        self.conversation_calls = 0
        self.unavailable = None

    def check_available(self, dependency):
        if self.unavailable == dependency:
            raise PortError(
                ControlError(
                    category=ErrorCategory.PERSISTENCE_UNAVAILABLE,
                    code="evidence_dependency_unavailable",
                )
            )

    async def resolve(self, principal, evidence_ref):
        self.metadata_calls += 1
        self.check_available("metadata")
        return await super().resolve(principal, evidence_ref)

    async def get(self, principal, evidence_ref):
        self.conversation_calls += 1
        self.check_available("conversation")
        return await super().get(principal, evidence_ref)


class ReplayValidator(CanonicalizationValidator):
    calls = 0

    async def validate(self, request):
        self.calls += 1
        return await super().validate(request)


class ReplayAuthorization(Authorization):
    allowed = True
    calls = 0

    async def authorize(self, request):
        self.calls += 1
        decision = await super().authorize(request)
        return decision.model_copy(update={"allowed": decision.allowed and self.allowed})


class ReplayRepository(InMemoryCanonicalIntentRepository):
    lookups = 0
    publications = 0
    commit_calls = 0

    async def lookup_operation(self, *args):
        self.lookups += 1
        return await super().lookup_operation(*args)

    async def commit_next(self, command):
        self.commit_calls += 1
        return await super().commit_next(command)

    def _before_publish(self, stage):
        if stage == "before_publish":
            self.publications += 1


def replay_setup(repo=None):
    evidence = ReplayEvidence()
    validator = ReplayValidator(conversations=evidence, evidence=evidence)
    authorization = ReplayAuthorization()
    telemetry = Telemetry()
    repo = repo or ReplayRepository()
    service = CanonicalizationService(
        validator=validator, repository=repo, authorization=authorization, telemetry=telemetry
    )
    return service, repo, evidence, validator, authorization, telemetry


@pytest.mark.parametrize("dependency", ["metadata", "conversation"])
def test_lost_ack_replay_survives_unavailable_evidence_without_full_validation(dependency):
    service, repo, evidence, validator, authorization, telemetry = replay_setup()
    request = CanonicalizationRequest.model_validate(request_data())
    initial = run(service.canonicalize(request))
    assert not initial.replayed
    assert (validator.calls, evidence.metadata_calls, evidence.conversation_calls) == (1, 1, 1)
    evidence.unavailable = dependency
    retry = run(service.canonicalize(request))
    assert retry.replayed and retry.receipt == initial.receipt
    assert (validator.calls, evidence.metadata_calls, evidence.conversation_calls) == (1, 1, 1)
    assert (authorization.calls, repo.lookups, repo.commit_calls, repo.publications) == (2, 2, 1, 1)
    assert run(repo.get_version(request.principal, request.conversation_id, 2)) is None
    assert [event.name.split(".")[-1] for event in telemetry.events] == [
        "requested",
        "validated",
        "committed",
        "requested",
        "idempotent_replay",
    ]
    assert telemetry.events[-1].attributes["authorization_policy_version"] == "owner-policy-v0.1"


def test_authorization_revoked_before_replay_lookup():
    service, repo, evidence, validator, authorization, telemetry = replay_setup()
    request = CanonicalizationRequest.model_validate(request_data())
    run(service.canonicalize(request))
    authorization.allowed = False
    evidence.unavailable = "metadata"
    with pytest.raises(PortError) as exc:
        run(service.canonicalize(request))
    assert exc.value.error.code == "AUTHORIZATION_DENIED"
    assert (repo.lookups, validator.calls, repo.commit_calls) == (1, 1, 1)
    assert authorization.calls == 2
    assert [event.name.split(".")[-1] for event in telemetry.events[-2:]] == [
        "requested",
        "rejected",
    ]
    assert telemetry.events[-1].attributes["canonical_ref"] is None


def test_replay_conflict_without_evidence_resolution():
    service, repo, evidence, validator, _, telemetry = replay_setup()
    request = CanonicalizationRequest.model_validate(request_data())
    run(service.canonicalize(request))
    evidence.unavailable = "metadata"
    data = request_data()
    data["proposal"]["semantic_payload"]["goal"]["text"] = "A changed goal"
    data["reviewed_payload"] = copy.deepcopy(data["proposal"]["semantic_payload"])
    reject_raw(service, data, "IDEMPOTENCY_CONFLICT")
    assert (repo.lookups, validator.calls, evidence.metadata_calls, repo.publications) == (
        2,
        1,
        1,
        1,
    )
    assert telemetry.events[-1].attributes["reason_code"] == "IDEMPOTENCY_CONFLICT"
    assert telemetry.events[-1].attributes["canonical_ref"] is None


def test_unknown_operation_executes_full_validation_and_checks_availability():
    service, repo, evidence, validator, _, _ = replay_setup()
    request = CanonicalizationRequest.model_validate(request_data())
    assert (
        run(
            repo.lookup_operation(
                request.principal,
                request.conversation_id,
                request.idempotency_key,
                request_fingerprint(request),
            )
        )
        is None
    )
    result = run(service.canonicalize(request))
    assert result.receipt.version == 1 and not result.replayed
    assert (validator.calls, evidence.metadata_calls, evidence.conversation_calls) == (1, 1, 1)
    evidence.unavailable = "metadata"
    reject_raw(
        service,
        {
            **request_data(),
            "idempotency_key": "new:key",
            "operation_ref": "op:new",
            "expected_current_version": 1,
        },
        "PERSISTENCE_UNAVAILABLE",
    )
    assert validator.calls == 2 and evidence.metadata_calls == 2
    assert repo.publications == 1


def test_lookup_preserves_owner_tenant_conversation_isolation():
    service, repo, _, _, _, _ = replay_setup()
    request = CanonicalizationRequest.model_validate(request_data())
    receipt = run(service.canonicalize(request)).receipt
    fingerprint = request_fingerprint(request)
    for principal, conversation in [
        (Principal(user_id="bob", tenant_id="tenant:1"), request.conversation_id),
        (Principal(user_id="alice", tenant_id="tenant:other"), request.conversation_id),
        (request.principal, "conversation:other"),
    ]:
        for supplied in (fingerprint, "different-fingerprint"):
            assert (
                run(
                    repo.lookup_operation(
                        principal, conversation, request.idempotency_key, supplied
                    )
                )
                is None
            )
    result = run(
        repo.lookup_operation(
            request.principal, request.conversation_id, request.idempotency_key, fingerprint
        )
    )
    assert result.replayed and result.receipt == receipt
    with pytest.raises(PortError) as exc:
        run(
            repo.lookup_operation(
                request.principal,
                request.conversation_id,
                request.idempotency_key,
                "different-fingerprint",
            )
        )
    assert exc.value.error.code == "IDEMPOTENCY_CONFLICT"


@pytest.mark.parametrize("malformation", ["schema", "semantics", "extra_proposal", "hidden_field"])
def test_malformed_replay_never_reaches_lookup(malformation):
    service, repo, _, validator, _, _ = replay_setup()
    request = CanonicalizationRequest.model_validate(request_data())
    run(service.canonicalize(request))
    data = request_data()
    code = "INVALID_PROPOSAL"
    if malformation == "schema":
        data["version_attribution"]["schema_version"] = "unknown"
        code = "UNSUPPORTED_SCHEMA_VERSION"
    elif malformation == "semantics":
        data["intent_semantics_version"] = "unknown"
        code = "UNSUPPORTED_SEMANTICS_VERSION"
    elif malformation == "extra_proposal":
        data["proposal"]["receipt"] = {"canonical_ref": "forged"}
    if malformation == "hidden_field":
        # Normal model_dump drops this field, otherwise producing the committed fingerprint.
        malformed = request.model_copy(update={"receipt": "forged"})
        assert request_fingerprint(malformed) == request_fingerprint(request)
        with pytest.raises(PortError) as exc:
            run(service.canonicalize(malformed))
        assert exc.value.error.code == code
    else:
        reject_raw(service, data, code)
    assert (repo.lookups, validator.calls, repo.publications) == (1, 1, 1)


def test_exact_replay_wins_over_stale_version_after_newer_commit():
    service, repo, _, validator, _, _ = replay_setup()
    original = CanonicalizationRequest.model_validate(request_data())
    first = run(service.canonicalize(original))
    revision = original.model_copy(
        update={"idempotency_key": "key:2", "operation_ref": "op:2", "expected_current_version": 1}
    )
    assert run(service.canonicalize(revision)).receipt.version == 2
    replay = run(service.canonicalize(original))
    assert replay.replayed and replay.receipt == first.receipt
    assert validator.calls == 2
    reject_raw(
        service,
        {
            **request_data(),
            "idempotency_key": "key:3",
            "operation_ref": "op:3",
            "expected_current_version": 1,
        },
        "STALE_CANONICAL_VERSION",
    )
    assert repo.publications == 2


def test_concurrent_lookup_misses_still_publish_once():
    barrier = Barrier(2)

    class RacingRepository(ReplayRepository):
        async def lookup_operation(self, *args):
            result = await super().lookup_operation(*args)
            assert result is None
            barrier.wait(timeout=5)
            return result

    service, repo, _, validator, _, _ = replay_setup(RacingRepository())
    request = CanonicalizationRequest.model_validate(request_data())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: run(service.canonicalize(request)), (1, 2)))
    assert results[0].receipt == results[1].receipt
    assert sorted(result.replayed for result in results) == [False, True]
    assert (repo.lookups, validator.calls, repo.commit_calls, repo.publications) == (2, 2, 2, 1)
    assert run(repo.get_version(request.principal, request.conversation_id, 2)) is None
