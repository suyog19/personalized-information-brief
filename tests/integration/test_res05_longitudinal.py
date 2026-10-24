"""TC-RES05-007/008: one PostgreSQL witness; all semantic outputs are synthetic.

No external transport/model, DEV records or financial operations are used. Assertions
exercise production provenance, history assembly, runtime and commit fences. The
authored temporal judgments are not evidence of real-model semantic reliability.
"""

import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.application.models import TrackingView
from pib.application.research_history import ResearchHistory
from pib.application.services.briefs import BriefApplicationService
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.research_execution import ResearchExecution
from pib.core.canonicalization import AcceptedIntent, CanonicalCommit
from pib.core.errors import PortError
from pib.core.final_brief import FinalBriefContent, composition_input
from pib.core.intent import IntentSemanticPayload
from pib.core.research import CanonicalIntentLink, ResearchPublication
from pib.core.research_review import (
    ResearchCompletion,
    review_history_fingerprint,
    validate_publication_review,
)
from pib.persistence.models import ConversationEvidence
from pib.runtime.policy import fingerprint
from tests.integration.test_integrated_research_storage import integrated_fixture
from tests.integration.test_research_history_context import Rights
from tests.integration.test_research_storage import DSN, RetentionPolicy, run
from tests.presentation_support import canonical as synthetic_intent
from tests.presentation_support import meaning
from tests.unit.test_final_brief import accepted
from tests.unit.test_research_agent import Model
from tests.unit.test_research_sufficiency import audit_fixture

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL TEST required")


def publication(template, admission, time, source, *, missing=False):
    """Author a scoped measurement oracle, not a replacement semantic engine."""
    data = template.model_dump()
    claim = source.excerpt
    data["outcome"].update(
        run_ref=admission.run_ref,
        intent=admission.intent.model_dump(),
        evaluated_at=time,
    )
    data["briefing"].update(
        run_ref=admission.run_ref,
        intent=admission.intent.model_dump(),
        observed_through=time,
        summary=claim,
    )
    data["outcome"]["findings"][0]["claim"] = claim
    data["assessments"][0].update(
        observation_ref=source.observation_ref, claim=claim, supporting_excerpt=source.excerpt
    )
    data["briefing"]["findings"][0].update(
        text=claim, citation_observation_refs=[source.observation_ref]
    )
    if missing:
        gap = "The current T1 count is unverified; no T1 measurement was inspected."
        data["outcome"].update(
            assessment="INCONCLUSIVE",
            stop_reason="SOURCES_UNAVAILABLE",
            findings=[],
            unmet_requirements=[gap],
        )
        data["assessments"] = []
        data["briefing"].update(summary=gap, findings=[], limitations=[gap])
    return ResearchPublication.model_validate(data)


async def adjudicate(intent, proposal, observations, history, *, adverse=False):
    context = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        observations=observations,
        historical_context=history,
        remaining_actions=0,
        observed_at=proposal.outcome.evaluated_at,
    )
    oracle = Model(proposal.model_dump(mode="json"))
    actual = await ResearchAgent(model=oracle).propose(context, operation_ref="synthetic:synthesis")
    audit = audit_fixture(actual, observations)
    audit["target"] = intent.semantic_payload.goal.text
    if not observations:
        audit["requirements"][0].update(status="UNANSWERED", observation_refs=[])
        audit["stopping"] = "LIMITED"
    response = {
        "verdict": "ACCEPT",
        "summary": "Authored synthetic temporal judgment; no model quality claim.",
        "sufficiency": audit,
    }
    if adverse:
        response["issues"] = [
            {
                "severity": "MATERIAL",
                "category": "Temporal scope",
                "summary": "T0 reporting does not establish a current T1 count.",
            }
        ]
    model = Model(response)
    review = await ResearchReviewer(model=model, sufficiency_review=True).review(
        intent,
        actual,
        observations,
        operation_ref="synthetic:independent-review",
        assessed_at=actual.outcome.evaluated_at,
        historical_context=history,
        investigation=context,
    )
    payload = json.loads(model.calls[0][0].input_json)
    assert payload["historical_context"] == [h.model_dump(mode="json") for h in history]
    assert payload["observations"] == [o.model_dump(mode="json") for o in observations]
    return ResearchCompletion(
        proposal=actual, review=review, disposition=review.publication_disposition
    )


def test_tc_res05_007_008_persisted_t0_t1_and_changed_history(tmp_path):
    async def exercise():
        t0 = datetime(2026, 10, 1, tzinfo=UTC)
        t1 = t0 + timedelta(days=7)
        values, sessions, initial, intent0, permit = await integrated_fixture(
            semantic_payload=synthetic_intent(
                goal=meaning("Report the synthetic gauge R count at T0."),
                subjects=[meaning("Synthetic gauge R")],
                temporal_scope=meaning(t0.isoformat()),
            ).semantic_payload.model_dump(mode="json")
        )
        db, owner, tracking, orchestrator, record, admission0, _, base_source, template = values

        def source_at(time, count):
            text = f"Synthetic gauge R count at {time.isoformat()} was {count} units."
            return type(base_source).model_validate(
                {
                    **base_source.model_dump(),
                    "observation_ref": "source:" + time.strftime("%Y%m%d"),
                    "source_url": f"https://example.org/gauge/{time:%Y%m%d}",
                    "retrieved_at": time,
                    "excerpt": text,
                    "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
                }
            )

        source0, source1 = source_at(t0, 7), source_at(t1, 11)

        def permit_for(source):
            return permit.model_copy(
                update={
                    "observation_ref": source.observation_ref,
                    "source_lineage": (str(source.source_url),),
                }
            )

        async def pin(launch, history, question):
            versions = launch.start.versions.model_copy(
                update={"semantic_policy": "independent-research-review-v0.2"}
            )
            start = launch.start.model_copy(update={"versions": versions})
            operations = PostgresRuntimeRepository(db, versions)
            await operations.create(
                start,
                "b04:" + launch.admission.run_ref,
                ConversationEvidence(
                    evidence_ref="b04:" + launch.admission.run_ref,
                    conversation_id="b04:" + launch.admission.run_ref,
                    original_expression=question,
                    role="research_command",
                ),
                {
                    "run_ref": launch.admission.run_ref,
                    "historical_refs": [h.run_ref for h in history],
                    "historical_fingerprint": review_history_fingerprint(history),
                    "dialogue_fingerprint": fingerprint([]),
                },
            )
            return operations

        await pin(initial, (), "Report the synthetic gauge R count at T0.")
        await sessions.store_source(
            owner,
            admission0.run_ref,
            source0,
            permit_for(source0),
        )
        proposal0 = publication(template, admission0, t0, source0)
        completion0 = await adjudicate(intent0, proposal0, (source0,), ())
        content = FinalBriefContent(
            title="Synthetic T0 gauge report",
            summary={"text": proposal0.briefing.summary, "finding_refs": ["finding:1"]},
            findings=proposal0.briefing.findings,
        )
        composition = accepted(composition_input(intent0, completion0, (source0,)), content)
        await sessions.finish(owner, admission0.run_ref, intent0, completion0, composition)
        original_brief = (await PostgresFinalBriefs(db).list(owner, record.id))[0]

        rights, policy = Rights(), RetentionPolicy()

        def history_service(database, repo):
            briefs = BriefApplicationService(
                tracking, PostgresFinalBriefs(database), policy, rights
            )
            research = ResearchApplicationService(
                tracking=tracking,
                canonical=None,
                sessions=repo,
                orchestrator=orchestrator,
                authorization=policy,
                rights=rights,
                program=initial.program,
                versions=record.start.versions,
                briefs=briefs,
            )
            return ResearchHistory(research, repo)

        refs = (admission0.run_ref,)
        history0 = await history_service(db, sessions).assemble(owner, record.id, refs)
        assert len(history0) == 1
        assert history0[0].authority == "HISTORICAL_CONTEXT_ONLY"
        assert history0[0].observation_times == (t0,)
        assert history0[0].findings[0].claim == source0.excerpt
        original_history = history0[0].model_dump(mode="json")

        # Synthetic accepted-intent precondition; append through the actual CAS
        # repository and tracking projection. No Agent #1 semantic-quality claim.
        canonical = PostgresCanonicalIntentRepository(db)
        candidate = AcceptedIntent.model_validate(
            intent0.model_dump(exclude={"canonical_schema_version", "canonical_ref", "version"})
        )
        question = f"What is the current gauge R count at {t1.isoformat()}?"
        candidate = candidate.model_copy(
            update={
                "semantic_payload": IntentSemanticPayload.model_validate(
                    {
                        **candidate.semantic_payload.model_dump(),
                        "goal": meaning(question),
                        "temporal_scope": meaning(t1.isoformat()),
                    }
                ),
                "operation_ref": "synthetic:b04-t1-accept",
            }
        )
        await canonical.commit_next(
            CanonicalCommit(
                accepted=candidate,
                expected_current_version=1,
                idempotency_key="b04-t1",
                request_fingerprint=fingerprint(candidate.model_dump(mode="json")),
            )
        )
        intent1 = await canonical.get_version(owner, intent0.conversation_id, 2)
        assert intent1 is not None
        assert await canonical.get_version(owner, intent0.conversation_id, 1) == intent0
        await tracking.project(
            owner,
            record.id,
            TrackingView(id=record.id, state="saved"),
            intent1.canonical_ref,
            2,
            1,
            run_id=record.start.agent_run_id,
        )

        async def admit(history):
            run_id = uuid4().hex
            admission = admission0.model_copy(
                update={
                    "run_ref": "research:" + run_id,
                    "runtime_run_ref": "runtime:" + run_id,
                    "idempotency_key": "b04:" + run_id,
                    "intent": CanonicalIntentLink(
                        canonical_ref=intent1.canonical_ref, canonical_version=2
                    ),
                }
            )
            start = initial.start.model_copy(
                update={
                    "agent_run_id": admission.runtime_run_ref,
                    "idempotency_key": admission.idempotency_key,
                    "input": {"run_ref": admission.run_ref},
                }
            )
            launch = initial.model_copy(update={"admission": admission, "start": start})
            await sessions.admit(owner, launch)
            operations = await pin(launch, history, question)
            return launch, operations

        missing_launch, _ = await admit(history0)
        missing_proposal = publication(
            template, missing_launch.admission, t1, source1, missing=True
        )
        missing = await adjudicate(intent1, missing_proposal, (), history0)
        assert missing.disposition == "QUALIFIED"
        await sessions.finish(owner, missing_launch.admission.run_ref, intent1, missing)
        fresh = PostgresResearchSessions(Database(DSN))
        persisted_missing = await fresh.completion(owner, missing_launch.admission.run_ref)
        assert persisted_missing == missing
        assert not persisted_missing.proposal.outcome.findings
        assert persisted_missing.proposal.outcome.unmet_requirements
        assert "unverified" in persisted_missing.proposal.briefing.summary
        assert not persisted_missing.proposal.assessments  # Neither zero nor factual absence.

        supported_launch, operations = await admit(history0)
        current_run = supported_launch.admission.run_ref
        # A historical citation cannot resolve into the current run's source set.
        stale = publication(template, supported_launch.admission, t1, source0)
        promoted = stale.model_dump()
        false_current = f"Synthetic gauge R count at {t1.isoformat()} was 7 units."
        promoted["outcome"]["findings"][0]["claim"] = false_current
        promoted["assessments"][0]["claim"] = false_current
        promoted["briefing"]["findings"][0]["text"] = false_current
        promoted["briefing"]["summary"] = false_current
        stale = ResearchPublication.model_validate(promoted)
        no_dispatch = Model({})
        with pytest.raises(ValueError, match="evidence assessment has missing source"):
            await ResearchReviewer(model=no_dispatch).review(
                intent1,
                stale,
                (),
                operation_ref="synthetic:historical-only",
                assessed_at=t1,
                historical_context=history0,
            )
        assert no_dispatch.calls == []
        await sessions.store_source(
            owner,
            current_run,
            source1,
            permit_for(source1),
        )
        current_sources = await fresh.observations(owner, current_run)
        assert current_sources == (source1,)
        supported_proposal = publication(template, supported_launch.admission, t1, source1)
        supported = await adjudicate(intent1, supported_proposal, current_sources, history0)
        assert supported.disposition == "SUPPORTED"
        await sessions.finish(owner, current_run, intent1, supported)
        old_review = (await fresh.completion(owner, current_run)).review
        assert old_review == supported.review

        # Even when old text is supplied as an observation, an independent
        # MATERIAL temporal objection vetoes ACCEPT (the judgment is scripted).
        adverse = await adjudicate(intent1, stale, (source0,), history0, adverse=True)
        assert (
            validate_publication_review(
                intent1, stale, (source0,), adverse.review, historical_context=history0
            )
            == "WITHHELD"
        )

        # Keep a separate unfinished launch for the pre-dispatch history fence.
        # The already committed launch above exercises historical recovery instead.
        pending_launch, pending_operations = await admit(history0)
        assert await sessions.completion(owner, pending_launch.admission.run_ref) is None

        # Supported rights-withdrawal operation appends a revocation. It does not
        # rewrite either the source or the independently reviewed historical body.
        rights.denied = True
        assert await history_service(db, sessions).assemble(owner, record.id, refs) == ()
        rights.denied = False
        fresh_db = Database(DSN)
        fresh = PostgresResearchSessions(fresh_db)
        history1 = await history_service(fresh_db, fresh).assemble(owner, record.id, refs)
        assert history1 == ()
        assert review_history_fingerprint(history1) != review_history_fingerprint(history0)
        persisted = await fresh.completion(owner, current_run)
        with pytest.raises(ValueError, match="historical review context is stale"):
            validate_publication_review(
                intent1,
                persisted.proposal,
                await fresh.observations(owner, current_run),
                persisted.review,
                historical_context=history1,
            )

        # Exercise the actual pre-dispatch guard with persisted runtime state.
        never_called = Model({})
        execution = ResearchExecution(
            model=never_called,
            operations=pending_operations,
            sessions=fresh,
            artifacts=None,
            canonical=canonical,
            authorization=policy,
            tools=None,
            telemetry=None,
        )
        execution.research_history = history_service(fresh_db, fresh)
        runtime = await PostgresRuntimeRepository(
            fresh_db, pending_operations.deployed_versions
        ).get(owner, pending_launch.admission.runtime_run_ref)
        with pytest.raises(PortError, match="RESEARCH_HISTORY_EXPIRED_OR_CHANGED"):
            await execution.step(runtime)
        assert never_called.calls == []

        revised_launch, _ = await admit(history1)
        revised_run = revised_launch.admission.run_ref
        await sessions.store_source(
            owner,
            revised_run,
            source1,
            permit_for(source1),
        )
        revised_proposal = publication(template, revised_launch.admission, t1, source1)
        # A coherent same-proposal review of old history still fails the persisted
        # history gate; rejection is not merely a changed run/proposal fingerprint.
        rebound_old = await adjudicate(intent1, revised_proposal, (source1,), history0)
        with pytest.raises(PortError, match="RESEARCH_REVIEW_HISTORY_MISMATCH"):
            await fresh.finish(owner, revised_run, intent1, rebound_old)
        assert await PostgresResearchSessions(Database(DSN)).completion(owner, revised_run) is None
        revised = await adjudicate(intent1, revised_proposal, (source1,), history1)
        await fresh.finish(owner, revised_run, intent1, revised)
        assert (
            await PostgresResearchSessions(Database(DSN)).completion(owner, revised_run) == revised
        )

        async with fresh_db.transaction() as cx:
            old_source = await (
                await cx.execute(
                    "SELECT body FROM pii.research_observations "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission0.run_ref),
                )
            ).fetchone()
            old_completion = await (
                await cx.execute(
                    "SELECT body FROM pii.research_completions WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission0.run_ref),
                )
            ).fetchone()
            revocations = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.final_brief_revocations WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchone()
            old_brief = await (
                await cx.execute(
                    "SELECT body FROM pii.final_briefs WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), admission0.run_ref),
                )
            ).fetchone()
        assert old_source["body"] == source0.model_dump(mode="json")
        assert old_completion["body"] == completion0.model_dump(mode="json")
        assert old_brief["body"] == original_brief.model_dump(mode="json")
        assert revocations["n"] == 1
        assert history0[0].model_dump(mode="json") == original_history
        finances = []
        for launch in (initial, missing_launch, supported_launch, revised_launch):
            financial = await fresh.financial_status(owner, launch.admission.run_ref)
            assert financial.operation_count == 0
            assert financial.unsettled_operation_count == 0
            assert financial.actual_cost_usd == financial.unresolved_cost_usd == 0
            finances.append(financial.model_dump(mode="json"))

        witness = {
            "cases": {"TC-RES05-007": "PASS", "TC-RES05-008": "PASS"},
            "paid_calls": 0,
            "semantic_outputs": "scripted synthetic; not real-model reliability evidence",
            "tracking_ref": record.id,
            "t0": {
                "source": source0.model_dump(mode="json"),
                "run_ref": admission0.run_ref,
                "history": original_history,
                "review": completion0.review.model_dump(mode="json"),
            },
            "t1": {
                "question": question,
                "canonical_version": intent1.version,
                "source": source1.model_dump(mode="json"),
                "missing_run": missing_launch.admission.run_ref,
                "missing_result": missing.model_dump(mode="json"),
                "supported_run": current_run,
                "review": old_review.model_dump(mode="json"),
            },
            "history_before": review_history_fingerprint(history0),
            "history_after": review_history_fingerprint(history1),
            "change": "Production rights revocation; one append-only final_brief_revocations row",
            "immutable_t0_source_and_completion": True,
            "rejections": [
                "evidence assessment has missing source",
                "WITHHELD: temporal objection",
                "independent historical review context is stale or mismatched",
                "RESEARCH_HISTORY_EXPIRED_OR_CHANGED",
                "RESEARCH_REVIEW_HISTORY_MISMATCH",
            ],
            "revised_run": revised_run,
            "same_proposal_old_context_review": rebound_old.review.model_dump(mode="json"),
            "revised_review": revised.review.model_dump(mode="json"),
            "test_financial_records": finances,
            "fresh_repository_reload": True,
        }
        output = Path(os.environ.get("PIB_TEST_B04_WITNESS", str(tmp_path / "b04-witness.json")))
        output.write_text(json.dumps(witness, indent=2) + "\n", encoding="utf-8")

    run(exercise())
