"""Deterministic adversarial controls only; fixtures do not establish semantic quality."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from pib.agents.conversation.semantic import SelectedContext, propose
from pib.application.services.conversation_assurance import (
    assure_generated_response,
    fixed_response,
)
from pib.core.conversation import (
    AnswerReview,
    AnswerReviewInput,
    ContextManifest,
    ConversationOutcome,
    ConversationProposal,
    FocusedInvestigationScope,
)
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint


def context_fixture():
    now = datetime(2026, 10, 19, tzinfo=UTC)
    until = now + timedelta(days=1)
    content = {
        "support": "The inspected result is 5, measured in 2025.",
        "opposing": "A competing inspected result is 8, measured in 2025.",
    }
    manifest = ContextManifest(
        thread_ref="thread:fixture",
        turn_ref="turn:fixture",
        fence={
            "owner_scope": "owner:fixture",
            "tracking_ref": "tracking:fixture",
            "brief_ref": "brief:fixture",
            "edit_token": "edit:current",
            "parent_intent": {"canonical_ref": "intent:fixture", "canonical_version": 1},
            "current_intent": {"canonical_ref": "intent:fixture", "canonical_version": 2},
        },
        purpose="UNDERSTANDING",
        question_time_scope="HISTORICAL",
        assembled_at=now,
        thread_policy_ref="approved-pilot-policy",
        thread_deadline=until,
        brief_deadline=until,
        completeness="PARTIAL",
        omissions=("No current measurements",),
        entries=tuple(
            {
                "entry_ref": ref,
                "information_class": "RESEARCH_EVIDENCE",
                "source_ref": "source:" + ref,
                "source_version": "version:1",
                "origin_refs": ["observation:" + ref],
                "dependency_refs": ["permit:" + ref],
                "authorization_resource": "tracking:fixture",
                "policy_ref": "source-policy:1",
                "rights_ref": "rights:" + ref,
                "attribution_ref": "attribution:" + ref,
                "use_restriction": "Historical task-local evidence only",
                "effective_at": None,
                "observed_at": now,
                "retention_until": until,
                "consent_generation": None,
                "content_sha256": fingerprint(text),
            }
            for ref, text in content.items()
        ),
    )
    return now, SelectedContext(manifest=manifest, content=content)


def outcome_fixture():
    return ConversationOutcome(
        outcome_ref="answer:fixture",
        kind="ANSWER",
        origin_refs=("turn:fixture",),
        text="The 2025 results disagree: 5 versus 8. Current measurements are unavailable.",
        claims=(
            {
                "claim": "The 2025 results disagree",
                "evidence_refs": ["support"],
                "counterevidence_refs": ["opposing"],
                "qualifications": ["Historical only"],
            },
        ),
        handoff_refs=(),
        depends_on=(),
        limitations=("Historical only",),
        unresolved=(),
    )


def changed(value, **updates):
    return type(value).model_validate({**value.model_dump(), **updates})


class FixtureModel:
    def __init__(self, output):
        self.output = output
        self.requests = []

    async def generate(self, request, output_type):
        self.requests.append(request)
        return ModelResponse(
            output=self.output, provider="fixture", model="fixture", usage=ModelUsage()
        )


def test_context_fingerprint_binds_counterevidence_and_transitive_dependencies():
    _, context = context_fixture()
    manifest = context.manifest
    assert {
        "opposing",
        "source:opposing",
        "permit:opposing",
        "rights:opposing",
        "observation:opposing",
        "source-policy:1",
        "tracking:fixture",
    } <= manifest.dependencies
    narrowed = changed(manifest, entries=manifest.entries[:1])
    assert narrowed.digest != manifest.digest
    with pytest.raises(ValidationError):
        SelectedContext(manifest=narrowed, content=context.content)
    with pytest.raises(ValidationError):
        SelectedContext(manifest=manifest, content={**context.content, "support": "Altered"})


@pytest.mark.parametrize("field", ["thread_deadline", "brief_deadline"])
def test_expired_context_is_not_admitted(field):
    now, context = context_fixture()
    with pytest.raises(ValidationError):
        changed(context.manifest, **{field: now})


@pytest.mark.parametrize(
    "information_class",
    ["CONVERSATION", "PUBLISHED_BRIEF", "USER_EXPRESSION", "FEEDBACK", "OWNER_RECEIPT"],
)
def test_ai_answers_user_assertions_and_published_summaries_are_not_evidence(information_class):
    _, context = context_fixture()
    entry = changed(context.manifest.entries[0], information_class=information_class)
    manifest = changed(context.manifest, entries=(entry, *context.manifest.entries[1:]))
    proposal = ConversationProposal(
        context_fingerprint=manifest.digest, outcomes=(outcome_fixture(),), handoffs=()
    )
    with pytest.raises(ValueError, match="non-evidence"):
        proposal.validate_context(manifest)


def test_zero_plural_outcomes_and_original_turn_binding():
    _, context = context_fixture()
    ConversationProposal(context_fingerprint=context.manifest.digest, outcomes=(), handoffs=())
    handoff = {
        "proposal_ref": "child:proposal",
        "capability": "FOCUSED_INVESTIGATION",
        "original_turn_ref": "turn:fixture",
        "objective": "Inspect the disagreement",
        "uncertainty": None,
        "depends_on": [],
    }
    proposal = ConversationProposal(
        context_fingerprint=context.manifest.digest,
        outcomes=(outcome_fixture(),),
        handoffs=(handoff,),
    )
    proposal.validate_context(context.manifest)
    with pytest.raises(ValueError, match="origin"):
        changed(
            proposal, handoffs=[{**handoff, "original_turn_ref": "another-turn"}]
        ).validate_context(context.manifest)
    for dependencies in (["child:proposal"], ["unknown"], ["unknown", "unknown"]):
        with pytest.raises(ValidationError):
            changed(proposal, handoffs=[{**handoff, "depends_on": dependencies}])


@pytest.mark.parametrize("mutation", ["question", "text", "counterevidence", "scope", "receipt"])
def test_review_does_not_authorize_changed_final_answer_or_question(mutation):
    _, context = context_fixture()
    target = AnswerReviewInput(
        original_question="Why do these disagree?",
        manifest=context.manifest,
        outcome=outcome_fixture(),
        receipt_fingerprints=(),
    )
    review = AnswerReview(
        input_fingerprint=target.digest, verdict="ACCEPT", objections=(), required_qualifications=()
    )
    assert target.accepted(review)
    if mutation == "question":
        altered = changed(target, original_question="What is true today?")
    elif mutation == "text":
        altered = changed(target, outcome=changed(target.outcome, text="The result is 5."))
    elif mutation == "counterevidence":
        altered = changed(
            target, manifest=changed(context.manifest, entries=context.manifest.entries[:1])
        )
    elif mutation == "scope":
        altered = changed(target, manifest=changed(context.manifest, question_time_scope="CURRENT"))
    else:
        with pytest.raises(ValidationError, match="actual admitted owner receipt"):
            changed(target, receipt_fingerprints=(fingerprint("receipt"),))
        return
    assert not altered.accepted(review)


@pytest.mark.parametrize(
    "verdict,severity,basis,qualification,accepted",
    [
        ("ACCEPT", "MINOR", "support", None, True),
        ("QUALIFY", "MINOR", "support", "Current measurements are unavailable.", True),
        ("QUALIFY", "MINOR", "support", "Missing qualification", False),
        ("ACCEPT", "MATERIAL", "support", None, False),
        ("ACCEPT", "CRITICAL", "opposing", None, False),
        ("ACCEPT", "MINOR", "fabricated", None, False),
        ("REJECT", "MINOR", "support", None, False),
    ],
)
def test_material_veto_and_qualifications(verdict, severity, basis, qualification, accepted):
    _, context = context_fixture()
    target = AnswerReviewInput(
        original_question="Explain",
        manifest=context.manifest,
        outcome=outcome_fixture(),
        receipt_fingerprints=(),
    )
    review = AnswerReview(
        input_fingerprint=target.digest,
        verdict=verdict,
        objections=({"severity": severity, "explanation": "Concern", "basis_refs": [basis]},),
        required_qualifications=(qualification,) if qualification else (),
    )
    assert target.accepted(review) == accepted


def test_historical_child_has_distinct_question_target_and_both_version_fences():
    now, context = context_fixture()
    child = FocusedInvestigationScope(
        child_ref="child:fixture",
        thread_ref=context.manifest.thread_ref,
        turn_ref=context.manifest.turn_ref,
        fence=context.manifest.fence,
        original_expression="Investigate this earlier briefing's disagreement",
        exact_question="Why did the 2025 measurements disagree?",
        objective="Investigate cause",
        time_scope="HISTORICAL",
        as_of=now,
        inherited_constraints=("Use licensed observations",),
        permitted_differences=("Only investigate the measurement disagreement",),
        interpretation_basis_refs=("turn:fixture",),
        authorization_mode="EXPLICIT_HISTORICAL_BRIEF",
        context_fingerprint=context.manifest.digest,
    )
    assert child.fence.parent_intent.canonical_version == 1
    assert child.fence.current_intent.canonical_version == 2
    assert changed(child, exact_question="A different question").evaluator_fingerprint != (
        child.evaluator_fingerprint
    )
    with pytest.raises(ValidationError):
        changed(child, authorization_mode="CURRENT_BRIEF")
    with pytest.raises(ValidationError):
        changed(child, as_of=None)


def test_semantic_proposal_is_not_dispatched_and_lifecycle_checks_surround_call():
    _, context = context_fixture()
    proposal = ConversationProposal(
        context_fingerprint=context.manifest.digest, outcomes=(outcome_fixture(),), handoffs=()
    )
    model = FixtureModel(proposal.model_dump(mode="json"))
    checks = []

    async def check():
        checks.append("checked")

    result = asyncio.run(
        propose(
            model,
            "Explain the disagreement",
            context,
            operation_ref="turn:fixture",
            revalidate=check,
        )
    )
    assert result == proposal and len(checks) == 2 and len(model.requests) == 1
    assert model.requests[0].operation_ref == "turn:fixture:understand"


def test_no_generated_response_is_released_before_independent_actual_text_review():
    now, context = context_fixture()
    outcome = outcome_fixture()
    target = AnswerReviewInput(
        original_question="Explain",
        manifest=context.manifest,
        outcome=outcome,
        receipt_fingerprints=(),
    )
    model = FixtureModel(
        AnswerReview(
            input_fingerprint=target.digest,
            verdict="ACCEPT",
            objections=(),
            required_qualifications=(),
        ).model_dump(mode="json")
    )
    checks = []

    async def check():
        checks.append("check")

    result = asyncio.run(
        assure_generated_response(
            model,
            "Explain",
            outcome,
            context,
            receipt_fingerprints=(),
            operation_ref="turn:fixture",
            revalidate=check,
            now=lambda: now,
        )
    )
    assert result.state == "ASSURED" and result.text == outcome.text
    assert len(model.requests) == 1 and len(checks) == 3
    assert "actual" in model.requests[0].instructions.lower()
    assert "permit:opposing" in result.dependencies

    model.output["verdict"] = "REJECT"
    withheld = asyncio.run(
        assure_generated_response(
            model,
            "Explain",
            outcome,
            context,
            receipt_fingerprints=(),
            operation_ref="turn:fixture",
            revalidate=check,
            now=lambda: now,
        )
    )
    assert withheld.text is None and withheld.state == "WITHHELD"


def test_rights_denial_after_review_yields_no_response_and_no_fallback():
    now, context = context_fixture()
    target = AnswerReviewInput(
        original_question="Explain",
        manifest=context.manifest,
        outcome=outcome_fixture(),
        receipt_fingerprints=(),
    )
    model = FixtureModel(
        AnswerReview(
            input_fingerprint=target.digest,
            verdict="ACCEPT",
            objections=(),
            required_qualifications=(),
        ).model_dump(mode="json")
    )
    checks = []

    async def revoked():
        checks.append(1)
        if len(checks) == 2:
            raise PermissionError("rights unavailable")

    with pytest.raises(PermissionError):
        asyncio.run(
            assure_generated_response(
                model,
                "Explain",
                target.outcome,
                context,
                receipt_fingerprints=(),
                operation_ref="turn:fixture",
                revalidate=revoked,
                now=lambda: now,
            )
        )
    assert len(model.requests) == 1


def test_application_fixed_response_avoids_models_but_not_authorization():
    now, context = context_fixture()
    checks = []

    async def check():
        checks.append(1)

    result = asyncio.run(
        fixed_response("ACKNOWLEDGED", context.manifest, revalidate=check, now=lambda: now)
    )
    assert result == "Thank you. I have received your message." and checks == [1]
    with pytest.raises(ValueError):
        asyncio.run(
            fixed_response(
                "generator says no review needed",
                context.manifest,
                revalidate=check,
                now=lambda: now,
            )
        )


def test_secret_ingress_denied_before_model_dispatch():
    _, context = context_fixture()
    model = FixtureModel({})

    async def check():
        raise AssertionError("must reject before dispatch")

    with pytest.raises(ValueError, match="privacy"):
        asyncio.run(
            propose(
                model,
                "password=SuperSecretPass123",
                context,
                operation_ref="turn:fixture",
                revalidate=check,
            )
        )
    assert not model.requests


def test_dependent_answers_are_reviewable_with_distinct_durable_operation_identities():
    from pib.agents.conversation.semantic import review_answer

    _, context = context_fixture()
    first = outcome_fixture()
    second = changed(first, outcome_ref="answer:second", depends_on=(first.outcome_ref,))
    proposal = ConversationProposal(
        context_fingerprint=context.manifest.digest,
        outcomes=(first, second),
        handoffs=(),
    )
    proposal.validate_context(context.manifest)
    operations = []

    async def check():
        pass

    async def exercise():
        for outcome in proposal.outcomes:
            target = AnswerReviewInput(
                original_question="Explain",
                manifest=context.manifest,
                outcome=outcome,
                receipt_fingerprints=(),
            )
            model = FixtureModel(
                AnswerReview(
                    input_fingerprint=target.digest,
                    verdict="ACCEPT",
                    objections=(),
                    required_qualifications=(),
                ).model_dump(mode="json")
            )
            reviewed = await review_answer(
                model, target, context, operation_ref="same-turn", revalidate=check
            )
            assert target.accepted(reviewed)
            operations.append(model.requests[0].operation_ref)

    asyncio.run(exercise())
    assert len(set(operations)) == 2


def test_owner_receipt_hash_requires_actual_content_in_review_context():
    _, context = context_fixture()
    receipt_text = '{"effect_status":"FAILED","reason_code":"SOURCE_UNAVAILABLE"}'
    receipt = changed(
        context.manifest.entries[0],
        entry_ref="receipt:fixture",
        information_class="OWNER_RECEIPT",
        content_sha256=fingerprint(receipt_text),
    )
    manifest = changed(context.manifest, entries=(*context.manifest.entries, receipt))
    selected = SelectedContext(
        manifest=manifest, content={**context.content, receipt.entry_ref: receipt_text}
    )
    target = AnswerReviewInput(
        original_question="What happened?",
        manifest=selected.manifest,
        outcome=outcome_fixture(),
        receipt_fingerprints=(fingerprint(receipt_text),),
    )
    assert target.receipt_fingerprints
    with pytest.raises(ValidationError):
        changed(target, receipt_fingerprints=())


@pytest.mark.parametrize("status", ["PENDING", "FAILED", "DENIED", "COMMITTED"])
def test_release_vetoes_dependent_outcomes_but_preserves_independent_siblings(status):
    from pib.core.conversation import (
        CapabilityProposal,
        ConversationCompletion,
        ConversationEffectReceipt,
    )

    _, context = context_fixture()
    independent = outcome_fixture()
    dependent = changed(
        independent, outcome_ref="answer:dependent", depends_on=("handoff:fixture",)
    )
    handoff = CapabilityProposal(
        proposal_ref="handoff:fixture",
        capability="FEEDBACK",
        original_turn_ref=context.manifest.turn_ref,
        objective="Original feedback",
        uncertainty=None,
        depends_on=(),
    )
    proposal = ConversationProposal(
        context_fingerprint=context.manifest.digest,
        outcomes=(independent, dependent),
        handoffs=(handoff,),
    )
    review_manifest = changed(context.manifest, purpose="ANSWER_REVIEW")
    reviews = {}
    for outcome in proposal.outcomes:
        target = AnswerReviewInput(
            original_question="Explain",
            manifest=review_manifest,
            outcome=outcome,
            receipt_fingerprints=(),
        )
        reviews[outcome.outcome_ref] = AnswerReview(
            input_fingerprint=target.digest,
            verdict="ACCEPT",
            objections=(),
            required_qualifications=(),
        )
    result = ConversationCompletion(
        original_question="Explain",
        manifest=context.manifest,
        proposal=proposal,
        review_manifest=review_manifest,
        reviews=reviews,
        fixed_codes={},
        effects=(
            ConversationEffectReceipt(
                proposal_ref=handoff.proposal_ref,
                capability="FEEDBACK",
                status=status,
                owner_operation_ref=None,
                result_ref=None,
                reason_code="FIXTURE_RECEIPT",
            ),
        ),
    )
    assert len(result.visible_outcomes()) == (2 if status == "COMMITTED" else 1)
