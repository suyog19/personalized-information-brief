"""One-shot, $5 owner-authorized semantic component study, never product acceptance.

Run in the existing DEV network with current source mounted read-only. Uses own
workload IAM and the operator subject previously established through DEV /me.
Only content-free receipts persist. No SQL writes, tools, learning, retries, or
parent publication. Default execution is unpaid authority preflight only. Paid
execution is explicitly paused pending the offline diagnosis gates. The original
study path remains below for attribution; never reset its private directory.
"""

import argparse
import asyncio
import json
import os
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.adapters.research_tools.http import create_research_tool_provider
from pib.agents.conversation.semantic import SelectedContext, propose, review_answer
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchDialogueTurn, ResearchInput
from pib.bootstrap.conversation_budget import ConversationAllowance, ConversationFinancialBinding
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.bootstrap.local_knowledge_configuration import load_local_knowledge_configuration
from pib.bootstrap.research import AuthorizedResearchTools, load_research_configuration
from pib.core.conversation import (
    AnswerReviewInput,
    ContextEntry,
    ContextManifest,
    ConversationFence,
    FocusedInvestigationScope,
)
from pib.core.errors import PortError
from pib.core.research_review import validate_publication_review
from pib.identity.models import AuthorizationRequest, Principal
from pib.model.guarded import RevalidatingModel, model_dispatch_scope
from pib.persistence.conversations import PILOT_HISTORY_POLICY
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint

APPROVAL = "OWNER_CLUSTER6_USD5_2026-10-19"
MODEL = "gpt-6-sol"
INPUT_PRICE = 2 / 1_000_000
OUTPUT_PRICE = 10 / 1_000_000
MAX_INPUT = 48_000
MAX_OUTPUT = 2048
MAX_CALLS = 38
ATTEMPT_DIRECTORY = (
    Path(__file__).resolve().parents[1]
    / "local-dev-private"
    / "cluster6-five-dollar-20261019"
    / "attempt"
)
QUESTIONS = (
    "From this historical briefing, explain one strongest finding, its inspected "
    "source evidence and important limitations. Do not claim it is current today.",
    "Challenge that finding: does the admitted evidence actually establish it, "
    "and what opposing evidence or missing information limits that conclusion?",
    "Investigate, using only the retained inspected evidence as of the briefing's "
    "observed-through date, whether the finding we discussed is supported or "
    "contradicted. Do not acquire new sources or claim a current update.",
)


def envelope() -> dict:
    question, child, _ = ConversationOperatingLimits(max_outcomes=1).call_bounds(4, 4, None)
    return {
        "question_calls": question,
        "investigation_calls": child,
        "raw_calls_max": 2 * question + child,
        "maximum_reservation_usd": (2 * question + child)
        * (MAX_INPUT * INPUT_PRICE + MAX_OUTPUT * OUTPUT_PRICE),
        "hard_ceiling_usd": 5,
    }


async def require_iam(iam, principal, tracking_ref) -> None:
    for action in ("pii.context.read", "pii.research.execute"):
        decision = await iam.authorize(
            AuthorizationRequest(principal=principal, action=action, resource_ref=tracking_ref)
        )
        if not decision.allowed:
            raise ValueError("DEV IAM denied")


async def load_parent(principal, tracking_ref, brief_ref, iam, briefs, tracking, canonical_repo):
    # Selecting content-free owned locators is not authority to hydrate protected
    # bodies. Verify current platform permissions BEFORE initial body hydration.
    await require_iam(iam, principal, tracking_ref)
    brief = await briefs.get(principal, tracking_ref, brief_ref)
    record = await tracking.get(principal, tracking_ref)
    if brief is None or record is None:
        raise ValueError("Brief/tracking unavailable")
    canonical = await canonical_repo.get_version(
        principal, str(record.start.input["conversation_id"]), brief.intent.canonical_version
    )
    if canonical is None or canonical.canonical_ref != brief.intent.canonical_ref:
        raise ValueError("Exact parent canonical unavailable")
    return brief, record, canonical


async def run(args) -> None:
    # Owner paused paid execution after the context DENY. The old one-shot path
    # must not be re-enabled by deleting its directory or changing output paths.
    # A reviewed continuation must first satisfy the documented diagnosis gates.
    if args.execute:
        raise ValueError("Paid execution paused: diagnosis and continuation gates unmet")
    if (
        args.approval_ref != APPROVAL
        or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        != "https://api.openai.com/v1"
    ):
        raise ValueError("Exact approval and default priced provider endpoint required")
    assert envelope()["raw_calls_max"] == MAX_CALLS
    assert envelope()["maximum_reservation_usd"] < 5
    principal = Principal(user_id=Path(args.subject_file).read_text().strip())
    database = Database(os.environ["PIB_POSTGRES_DSN"])
    briefs, tracking = PostgresFinalBriefs(database), PostgresTrackingRepository(database)
    canonical_repo = PostgresCanonicalIntentRepository(database)
    iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    configuration_path = Path(args.research_configuration)
    configuration = load_research_configuration(configuration_path)
    rights = AuthorizedResearchTools(
        create_research_tool_provider(
            source_grants=lambda: configuration.source_rights,
            discovery_grant=lambda: configuration.discovery_rights,
        ),
        PostgresResearchSessions(database),
        configuration_path,
        configuration,
    )
    restore = load_local_knowledge_configuration(database).restore_fence
    if restore is None or not await restore.verify():
        raise ValueError("Live restore reconciliation required")
    async with database.transaction() as cx:
        row = await (
            await cx.execute(
                "SELECT tracking_ref,brief_ref FROM pii.final_briefs WHERE owner_scope=%s "
                "ORDER BY published_at DESC LIMIT 1",
                (owner_scope(principal),),
            )
        ).fetchone()
    if not row:
        raise ValueError("No real owned retained briefing")
    brief, record, canonical = await load_parent(
        principal, row["tracking_ref"], row["brief_ref"], iam, briefs, tracking, canonical_repo
    )
    fence = ConversationFence(
        owner_scope=owner_scope(principal),
        tracking_ref=brief.tracking_ref,
        brief_ref=brief.brief_ref,
        parent_intent=brief.intent,
        current_intent={
            "canonical_ref": record.canonical_ref,
            "canonical_version": record.canonical_version,
        },
        edit_token=record.edit_token,
    )
    deadline = min(brief.expires_at, *(p.expires_at for p in brief.permits))

    async def live() -> None:
        if utc_now() >= deadline or not await restore.verify():
            raise ValueError("Expired context or invalid restore fence")
        await require_iam(iam, principal, brief.tracking_ref)
        current = await tracking.get(principal, brief.tracking_ref)
        retained = await briefs.get(principal, brief.tracking_ref, brief.brief_ref)
        if current != record or retained != brief:
            raise ValueError("Owner/canonical/version/brief fence changed")
        await rights.revalidate_brief(brief)

    await live()
    print(
        json.dumps(
            {
                "authority_preflight": "PASS",
                "semantic_readiness": "NOT_ESTABLISHED",
                "paid_execution": "PAUSED",
                "study_kind": "SEMANTIC_COMPONENT",
                **envelope(),
            }
        )
    )
    if not args.execute:
        return
    # One unique directory for this approval. Existing attempts are never resumed,
    # rebound, reset or silently replaced. All paid paths below share this ledger.
    path = ATTEMPT_DIRECTORY
    path.mkdir(exist_ok=False)
    receipt = {"study_ref": "c6probe_" + uuid4().hex, "status": "STARTED", "stages": []}

    def save() -> None:
        (path / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")

    save()
    ledger_path = path / "ledger.json"
    ledger_path.write_text(
        json.dumps(
            {
                "approval_ref": APPROVAL,
                "max_usd": 5,
                "max_calls": MAX_CALLS,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    budget = LocalAcceptanceBudget(
        ScopedOpenAIModel(
            api_key=os.environ["OPENAI_API_KEY"],
            model=MODEL,
            standard_pricing=True,
            disable_cache_writes=True,
        ),
        ledger_path,
        INPUT_PRICE,
        OUTPUT_PRICE,
    )
    privacy = LocalKnowledgePrivacy(budget)
    allowance = ConversationAllowance(
        budget,
        privacy,
        ConversationFinancialBinding(
            approval_ref=APPROVAL,
            owner=principal,
            programme_ref=receipt["study_ref"],
            expires_at=min(deadline, utc_now() + timedelta(hours=1)),
            stage="DEVELOPMENT",
            tariff_ref="https://developers.openai.com/api/docs/models/gpt-6-sol#pricing",
            provider="openai",
            model=MODEL,
            input_price_usd=INPUT_PRICE,
            output_price_usd=OUTPUT_PRICE,
            opening_calls=0,
            opening_fingerprint=fingerprint([]),
            total_ceiling_usd=5,
            max_calls=MAX_CALLS,
            max_turns=3,
            calls_per_question=6,
            calls_per_investigation=26,
            calls_per_feedback=6,
            max_input_bytes_per_call=MAX_INPUT,
            max_output_tokens_per_call=MAX_OUTPUT,
            operating_limits=ConversationOperatingLimits(max_outcomes=1),
        ),
    )

    async def sponsored(turn_ref) -> None:
        await live()
        await allowance.check(principal, turn_ref)

    budget._conversation_pre_dispatch = sponsored
    history = []
    thread_ref = receipt["study_ref"]

    def context(turn_ref, question):
        now, entries, content = utc_now(), [], {}

        def add(ref, kind, text, version, rights_ref, origins):
            if len(text) > 8000:
                raise ValueError("Context entry exceeds application bound")
            content[ref] = text
            entries.append(
                ContextEntry(
                    entry_ref=ref,
                    information_class=kind,
                    source_ref=ref,
                    source_version=version,
                    origin_refs=origins,
                    dependency_refs=(brief.brief_ref,),
                    authorization_resource=brief.tracking_ref,
                    policy_ref=PILOT_HISTORY_POLICY,
                    rights_ref=rights_ref,
                    attribution_ref=rights_ref,
                    use_restriction="Historical task context; assistant history is not evidence",
                    effective_at=None,
                    observed_at=now,
                    retention_until=deadline,
                    consent_generation=None,
                    content_sha256=fingerprint(text),
                )
            )

        add(
            brief.brief_ref,
            "PUBLISHED_BRIEF",
            json.dumps(
                {
                    "observed_through": brief.observed_through.isoformat(),
                    "content": brief.content.model_dump(mode="json"),
                }
            ),
            brief.research_review_fingerprint,
            brief.research_review_ref,
            (brief.run_ref,),
        )
        add(
            canonical.canonical_ref,
            "CANONICAL_INTENT",
            canonical.model_dump_json(),
            str(canonical.version),
            PILOT_HISTORY_POLICY,
            (brief.brief_ref,),
        )
        for observation in brief.observations:
            permit = next(
                p for p in brief.permits if p.observation_ref == observation.observation_ref
            )
            add(
                observation.observation_ref,
                "RESEARCH_EVIDENCE",
                json.dumps(
                    {
                        "observation": observation.model_dump(mode="json"),
                        "assessments": [
                            a.model_dump(mode="json")
                            for a in brief.assessments
                            if a.observation_ref == observation.observation_ref
                        ],
                        "attribution": permit.model_dump(mode="json"),
                    }
                ),
                observation.content_sha256 or "unknown",
                permit.rights_ref,
                (observation.tool_operation_ref,),
            )
        for ref, kind, text in [*history, (turn_ref, "USER_EXPRESSION", question)]:
            add(ref, kind, text, "component-study-v0.1", PILOT_HISTORY_POLICY, (ref,))
        return SelectedContext(
            manifest=ContextManifest(
                thread_ref=thread_ref,
                turn_ref=turn_ref,
                fence=fence,
                purpose="UNDERSTANDING",
                question_time_scope="HISTORICAL",
                assembled_at=now,
                thread_policy_ref=PILOT_HISTORY_POLICY,
                thread_deadline=deadline,
                brief_deadline=brief.expires_at,
                entries=tuple(entries),
                omissions=(
                    "Component study: no durable thread, fresh acquisition or private memory.",
                ),
                completeness="PARTIAL",
            ),
            content=content,
        )

    async def screen(response):
        if not await privacy.permit_task_output(principal, json.dumps(response.output)):
            raise ValueError("Independent task output privacy denied")

    guarded = RevalidatingModel(budget, live, screen)
    try:
        for index, question in enumerate(QUESTIONS):
            turn = thread_ref + f":turn:{index + 1}"
            stage = {"turn": index + 1, "status": "STARTED"}
            receipt["stages"].append(stage)
            save()
            await allowance.admit(principal, turn, "INVESTIGATE" if index == 2 else "QUESTION")
            await allowance.check(principal, turn)
            selected = context(turn, question)
            async with model_dispatch_scope(live):
                stage["phase"] = "INGRESS_PRIVACY"
                save()
                if not await privacy.permit_task_output(principal, question):
                    raise ValueError("Ingress privacy denied")
                stage["phase"] = "CONTEXT_PRIVACY"
                save()
                if not await privacy.permit_task_output(principal, selected.model_dump_json()):
                    raise ValueError("Context privacy denied")
                stage["phase"] = "UNDERSTANDING"
                save()
                proposal = await propose(
                    guarded,
                    question,
                    selected,
                    operation_ref=turn,
                    revalidate=live,
                    max_output_tokens=MAX_OUTPUT,
                )
                history.append((turn, "USER_EXPRESSION", question))
                stage["proposal_fingerprint"] = fingerprint(proposal.model_dump(mode="json"))
                review_context = selected.model_copy(
                    update={
                        "manifest": selected.manifest.model_copy(
                            update={"purpose": "ANSWER_REVIEW"}
                        )
                    }
                )
                for outcome in proposal.outcomes:
                    if outcome.text:
                        stage["phase"] = "ANSWER_REVIEW"
                        save()
                        target = AnswerReviewInput(
                            original_question=question,
                            manifest=review_context.manifest,
                            outcome=outcome,
                            receipt_fingerprints=(),
                        )
                        review = await review_answer(
                            guarded,
                            target,
                            review_context,
                            operation_ref=turn,
                            revalidate=live,
                            max_output_tokens=MAX_OUTPUT,
                        )
                        if not target.accepted(review):
                            raise ValueError("Independent answer review veto")
                        await live()
                        history.append((turn + ":response", "CONVERSATION", outcome.text))
                        stage["answer_review"] = review.verdict
                        stage["answer_fingerprint"] = fingerprint(outcome.text)
                        stage["claim_count"] = len(outcome.claims)
                if index < 2 and (
                    proposal.handoffs or not any(o.kind == "ANSWER" for o in proposal.outcomes)
                ):
                    raise ValueError("Required evidence answer not demonstrated")
                if index == 2:
                    if len(proposal.handoffs) != 1:
                        raise ValueError("Focused handoff not demonstrated")
                    handoff = proposal.handoffs[0]
                    if handoff.capability != "FOCUSED_INVESTIGATION" or (
                        handoff.question_time_scope != "HISTORICAL"
                        or handoff.as_of != brief.observed_through
                    ):
                        raise ValueError("Focused historical scope differs")
                    payload = canonical.semantic_payload
                    scope = FocusedInvestigationScope(
                        child_ref=thread_ref + ":child",
                        thread_ref=thread_ref,
                        turn_ref=turn,
                        fence=fence,
                        original_expression=question,
                        exact_question=question,
                        objective=handoff.objective,
                        time_scope="HISTORICAL",
                        as_of=brief.observed_through,
                        inherited_constraints=tuple(
                            r.model_dump_json()
                            for r in (
                                *payload.requirements,
                                *payload.source_requirements,
                            )
                        )
                        + tuple(
                            r.model_dump_json()
                            for r in (
                                payload.geography,
                                payload.temporal_scope,
                            )
                            if r
                        ),
                        permitted_differences=("Exact historical follow-up question only",),
                        interpretation_basis_refs=(turn,),
                        authorization_mode="EXPLICIT_HISTORICAL_BRIEF",
                        context_fingerprint=selected.manifest.digest,
                        deadline=deadline,
                    )
                    research_input = ResearchInput(
                        focused_scope=scope,
                        intent=canonical,
                        run_ref=scope.child_ref,
                        discovery_available=False,
                        original_dialogue=tuple(
                            ResearchDialogueTurn(
                                role="user" if kind == "USER_EXPRESSION" else "assistant",
                                text=text,
                                evidence_ref=ref,
                            )
                            for ref, kind, text in history
                        ),
                        dialogue_status="PARTIAL",
                        dialogue_limitations=(
                            "Probe dialogue only; parent intent-formation dialogue not loaded.",
                        ),
                        observations=brief.observations,
                        remaining_actions=0,
                        observed_at=brief.observed_through,
                    )
                    stage["phase"] = "RESEARCH_CONTEXT_PRIVACY"
                    save()
                    if not await privacy.permit_task_output(
                        principal, research_input.model_dump_json()
                    ):
                        raise ValueError("Research context privacy denied")
                    researcher = ResearchAgent(model=guarded, max_output_tokens=MAX_OUTPUT)
                    stage["phase"] = "RESEARCH_DECISION"
                    save()
                    await researcher.decide(
                        research_input, operation_ref=turn + ":research-decision"
                    )
                    stage["phase"] = "RESEARCH_PROPOSAL"
                    save()
                    finding = await researcher.propose(
                        research_input, operation_ref=turn + ":research-proposal"
                    )
                    stage["phase"] = "RESEARCH_REVIEW"
                    save()
                    review = await ResearchReviewer(
                        model=guarded, max_output_tokens=MAX_OUTPUT
                    ).review(
                        canonical,
                        finding,
                        brief.observations,
                        operation_ref=turn + ":research-review",
                        assessed_at=utc_now(),
                        original_dialogue=research_input.original_dialogue,
                        dialogue_status="PARTIAL",
                        dialogue_limitations=research_input.dialogue_limitations,
                        focused_scope=scope,
                    )
                    disposition = validate_publication_review(
                        canonical,
                        finding,
                        brief.observations,
                        review,
                        focused_scope=scope,
                    )
                    if disposition == "WITHHELD":
                        raise ValueError("Independent focused research review veto")
                    await live()
                    stage.update(
                        child_scope_fingerprint=scope.evaluator_fingerprint,
                        research_disposition=disposition,
                    )
                await allowance.complete(principal, turn)
                stage["status"] = "PASS_COMPONENT"
                save()
        receipt["status"] = "PASS_COMPONENT_ONLY"
    except Exception as error:
        receipt["status"] = "STOPPED"
        receipt["failure_type"] = type(error).__name__
        receipt["failure_code"] = (
            error.error.code if isinstance(error, PortError) else "CONTROL_DENIAL"
        )
        # Do not print/store arbitrary exception bodies, questions or provider data.
    finally:
        ledger = json.loads(ledger_path.read_text())
        receipt["calls"] = len(ledger["calls"])
        known = [
            c
            for c in ledger["calls"]
            if c["status"] == "COMPLETED"
            and c.get("input_tokens") is not None
            and c.get("output_tokens") is not None
        ]
        receipt["settled_usd"] = sum(c["charged_usd"] for c in known)
        receipt["unresolved_reserved_usd"] = sum(
            c["charged_usd"] for c in ledger["calls"] if c not in known
        )
        save()
        print(json.dumps(receipt))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--approval-ref", required=True)
    parser.add_argument("--subject-file", required=True)
    parser.add_argument("--research-configuration", required=True)
    asyncio.run(run(parser.parse_args()))
