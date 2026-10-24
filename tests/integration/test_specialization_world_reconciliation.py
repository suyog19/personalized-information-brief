"""Scripted domain judgments through real owned PostgreSQL World publication boundaries."""

import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.world import PostgresWorldRepository
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchDecision, ResearchInput, WorldResearchSynthesis
from pib.application.world import WorldKnowledge
from pib.core.research import ResearchPublication, SourceObservation
from pib.core.research_review import review_history_fingerprint
from pib.core.world import WorldProposal, WorldQuery, allocated_world_refs
from pib.identity.models import AuthorizationDecision
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.models import ConversationEvidence
from pib.persistence.research_execution import ResearchCompletion
from pib.runtime.models import RunStatus
from pib.specialization import TrustedSpecialization
from pib.specialization.consumption import SkillSelection, SpecializationSession
from pib.specialization.domains import domain_skill_catalog
from tests.integration.test_integrated_research_storage import integrated_fixture, program
from tests.integration.test_research_storage import run
from tests.integration.test_world_knowledge import update
from tests.presentation_support import canonical, meaning

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)

OLD = "Model Vale accuracy was reported as 80% for adults in the 2025 held-out test."
NEW = "Model Vale correction: adult held-out test accuracy was 60%; the earlier 80% was a typo."
COPIED = "An earlier copied summary still reports Model Vale accuracy as 80% for adults."


class DomainModel:
    """Explicit synthetic decisions, never a claim of real-model semantic reliability."""

    def __init__(self, identity=None, wire=None):
        self.identity, self.wire, self.calls = identity, wire, []

    async def generate(self, request, output_type):
        self.calls.append((request, output_type))
        if output_type is SkillSelection:
            definition = next(
                d
                for d in request.specialization["catalog"]["definitions"]
                if d["domain_id"] == "ai-ml"
            )
            output = {
                "references": [
                    TrustedSpecialization.model_validate(definition).reference.model_dump()
                ],
                "rationale": "Scripted AI/ML benchmark applicability judgment.",
            }
        elif output_type is ResearchDecision:
            output = {
                "action": "retrieve_knowledge",
                "skill": "knowledge",
                "summary": "Compare exact retained benchmark account with current correction.",
                "knowledge_query": {"identity_refs": [self.identity], "include_history": True},
            }
        elif output_type is WorldResearchSynthesis:
            output = self.wire
        else:
            output = {"verdict": "ACCEPT", "summary": "Scripted bounded correction review."}
        return ModelResponse(
            output=output, provider="scripted", model="fixture", usage=ModelUsage()
        )


async def admitted_run(owner=None, *, fresh=False):
    intent_template = canonical(goal=meaning("Follow Model Vale adult benchmark corrections."))
    approved = program().model_copy(update={"world_knowledge_approval_ref": "fixture-unpaid-only"})
    values, sessions, launch, intent, permit = await integrated_fixture(
        approved, owner, intent_template.semantic_payload.model_dump(mode="json")
    )
    now = datetime.now(UTC)
    texts = (
        (("source:current", NEW), ("source:counter", COPIED)) if fresh else (("source:old", OLD),)
    )
    sources = []
    for ref, text in texts:
        source = values[7].model_copy(
            update={
                "observation_ref": ref,
                "excerpt": text,
                "source_url": "https://example.org/" + ref.replace(":", "/"),
                "retrieved_at": now,
                "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
            }
        )
        source = SourceObservation.model_validate(source.model_dump(warnings=False))
        source_permit = permit.model_copy(
            update={
                "observation_ref": ref,
                "source_lineage": (str(source.source_url),),
                "expires_at": now + timedelta(days=1),
            }
        )
        await sessions.store_source(values[1], values[5].run_ref, source, source_permit)
        sources.append(source)
    body = values[8].model_dump(mode="json")
    claim = NEW if fresh else OLD
    body["outcome"]["evaluated_at"] = now
    body["outcome"]["findings"][0]["claim"] = claim
    body["briefing"].update(summary=claim, observed_through=now)
    body["briefing"]["findings"][0].update(
        text=claim, citation_observation_refs=[sources[0].observation_ref]
    )
    body["assessments"][0].update(
        claim=claim,
        observation_ref=sources[0].observation_ref,
        supporting_excerpt=claim,
        competing_observation_refs=[sources[1].observation_ref] if fresh else [],
    )
    publication = ResearchPublication.model_validate(body)
    persisted = await sessions.observations(values[1], values[5].run_ref)
    assert {s.observation_ref: s for s in persisted} == {s.observation_ref: s for s in sources}
    return values, sessions, launch, intent, persisted, publication


async def finalize_runtime(values, launch, context):
    runtime = PostgresRuntimeRepository(values[0], launch.start.versions)
    conversation = values[4].start.input["conversation_id"]
    await runtime.create(
        launch.start,
        conversation,
        ConversationEvidence(
            evidence_ref="world:domain:" + uuid4().hex,
            conversation_id=conversation,
            role="user",
            original_expression="Synthetic benchmark correction need",
        ),
        {
            "historical_fingerprint": review_history_fingerprint(()),
            "world_context": [r.model_dump(mode="json") for r in context],
        },
    )
    created = await runtime.get(values[1], launch.start.agent_run_id)
    await runtime.checkpoint(
        created.model_copy(
            update={
                "updated_at": datetime.now(UTC),
                "snapshot": created.snapshot.model_copy(
                    update={"status": RunStatus.COMPLETED, "revision": 1}
                ),
            }
        ),
        0,
    )


def test_domain_scoped_research_reconciles_authorized_retained_world_atomically():
    async def exercise():
        first, seed_sessions, seed_launch, seed_intent, old_sources, seed = await admitted_run()
        identity = allocated_world_refs(first[5].run_ref)[0]
        established = update(
            identity_ref=identity,
            title="Model Vale adult benchmark account",
            understanding=OLD,
            applicability="Model Vale adult 2025 held-out population only.",
            uncertainty="Reported benchmark account; no general model superiority established.",
            reason="Retain original benchmark account and provenance.",
            evidence_refs=[old_sources[0].observation_ref],
        )
        seed = seed.model_copy(update={"world_knowledge": WorldProposal(updates=(established,))})
        seed_review = await ResearchReviewer(model=DomainModel()).review(
            seed_intent,
            seed,
            old_sources,
            operation_ref="review:seed",
            assessed_at=seed.outcome.evaluated_at,
        )
        await finalize_runtime(first, seed_launch, ())
        await seed_sessions.finish(
            first[1],
            first[5].run_ref,
            seed_intent,
            ResearchCompletion(
                proposal=seed,
                review=seed_review,
                disposition=seed_review.publication_disposition,
            ),
        )
        repo = PostgresWorldRepository(first[0])
        before = await repo.find(
            first[1], WorldQuery(identity_refs=(identity,), include_history=True)
        )
        assert len(before) == 1 and before[0].update.understanding == OLD

        current, sessions, launch, intent, sources, proposal = await admitted_run(
            first[1], fresh=True
        )
        owner, run_ref = current[1], current[5].run_ref
        primary = next(s for s in sources if s.observation_ref == "source:current")
        counter = next(s for s in sources if s.observation_ref == "source:counter")
        catalog = domain_skill_catalog()

        async def check():
            await sessions.retained_record(owner, run_ref)

        grants = tuple(
            sorted(
                {
                    skill_id
                    for responsibility, task in (
                        ("understand-world", "investigation"),
                        ("understand-world", "world-interpretation"),
                        ("recognize-meaningful-change", "change-interpretation"),
                        ("understand-world", "research-evaluation"),
                    )
                    for skill_id in catalog.registered_skill_ids(
                        responsibility=responsibility, task_scope=task
                    )
                }
            )
        )
        session = SpecializationSession(catalog, grants, context_ref=run_ref, check=check)
        model = DomainModel(identity)
        agent = ResearchAgent(model=model, specialization=session)
        context = ResearchInput(
            intent=intent,
            run_ref=run_ref,
            remaining_actions=3,
            observed_at=proposal.outcome.evaluated_at,
            observations=sources,
            world_knowledge_available=True,
        )
        decision = await agent.decide(context, operation_ref="domain:world-query")

        class Access:
            calls = []

            async def authorize(self, request):
                self.calls.append(request)
                return AuthorizationDecision(
                    allowed=(
                        request.principal == owner
                        and request.action == "pii.context.read"
                        and request.resource_ref == first[4].id
                    ),
                    policy_version="synthetic-owned-world",
                    reason_code="EXACT_FIXTURE_RESOURCE",
                )

        class Rights:
            async def revalidate_evidence(self, principal, ref):
                assert principal == owner and ref == first[5].run_ref
                await seed_sessions.retained_record(principal, ref)

        access = Access()
        retained = await WorldKnowledge(
            repo, access, Rights(), capabilities=PostgresCapabilities(repo.database)
        ).retrieve(owner, run_ref, decision.knowledge_query)
        assert retained == before and access.calls
        corrected = established.model_copy(
            update={
                "expected_version": 1,
                "evolution": "CORRECT",
                "understanding": NEW,
                "previous_understanding": OLD,
                "evidence_refs": (primary.observation_ref,),
                "change_kinds": ("KNOWLEDGE_CHANGE",),
                "reason": "Correction outweighs copied old report; preserve both accounts.",
            }
        )
        proposal = proposal.model_copy(
            update={"world_knowledge": WorldProposal(updates=(corrected,), context=retained)}
        )
        wire = proposal.model_dump(mode="json")
        wire["world_knowledge"] = {"updates": wire["world_knowledge"]["updates"]}
        model.wire = wire
        context = context.model_copy(update={"world_context": retained})
        actual = await agent.propose(context, operation_ref="domain:world-correction")
        review = await ResearchReviewer(model=model, specialization=session).review(
            intent,
            actual,
            sources,
            operation_ref="domain:independent-review",
            assessed_at=actual.outcome.evaluated_at,
        )
        assert review.publication_disposition == "SUPPORTED"
        await finalize_runtime(current, launch, retained)
        completion = ResearchCompletion(
            proposal=actual, review=review, disposition=review.publication_disposition
        )
        await sessions.finish(owner, run_ref, intent, completion)
        await sessions.finish(owner, run_ref, intent, completion)
        assert await sessions.world_commit_status(owner, run_ref) == "COMMITTED"
        after = await repo.find(owner, WorldQuery(identity_refs=(identity,), include_history=True))
        assert before[0] in after and sorted(r.revision for r in after) == [1, 2]
        latest = next(r for r in after if r.revision == 2)
        assert latest.update.previous_understanding == OLD and latest.update.understanding == NEW
        assert set(latest.source_run_refs) == {first[5].run_ref, run_ref}
        assert actual.assessments[0].competing_observation_refs == (counter.observation_ref,)
        assert old_sources[0].observation_ref not in {a.observation_ref for a in actual.assessments}
        assert sorted(
            await sessions.observations(owner, run_ref), key=lambda s: s.observation_ref
        ) == sorted(sources, key=lambda s: s.observation_ref)
        for task in (
            "investigation",
            "world-interpretation",
            "change-interpretation",
            "research-evaluation",
        ):
            binding = next(b for b in session.bindings if b.task_scope == task)
            selected = next(
                d for d in binding.catalog.definitions if d.reference in binding.references
            )
            assert selected.domain_id == "ai-ml"
            materials = [
                r
                for r, schema in model.calls
                if schema is not SkillSelection and selected.instructions in r.instructions
            ]
            assert materials
        synthesis = next(r for r, schema in model.calls if schema is WorldResearchSynthesis)
        assert json.loads(synthesis.input_json)["world_context"] == [
            r.model_dump(mode="json") for r in retained
        ]

    run(exercise())
