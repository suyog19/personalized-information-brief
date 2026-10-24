"""World capability control paths. Scripted models are not semantic quality evidence."""

import asyncio
import hashlib
import json
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchDecision, ResearchInput
from pib.application.world import WorldKnowledge, WorldResearchTool
from pib.core.errors import PortError
from pib.core.research_review import (
    review_fingerprint,
    review_history_fingerprint,
    validate_publication_review,
    validate_research_proposal,
)
from pib.core.world import (
    WorldProposal,
    WorldQuery,
    WorldRevision,
    WorldTime,
    WorldUpdate,
    validate_world_proposal,
)
from pib.identity.models import AuthorizationDecision, Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.tools.models import ToolRequest
from tests.capability_support import StaticCapabilities
from tests.unit.test_research_review import proposal_fixture, review_fixture

NOW = datetime(2026, 10, 15, tzinfo=UTC)


def world_identity(label):
    return (
        label
        if label.startswith("wld_")
        else "wld_" + hashlib.sha256(label.encode()).hexdigest()[:32]
    )


def update(**changes):
    changes["identity_ref"] = world_identity(changes.get("identity_ref", "knowledge:study"))
    if "links" in changes:
        changes["links"] = [
            {**x, "target_ref": world_identity(x["target_ref"])} for x in changes["links"]
        ]
    return WorldUpdate.model_validate(
        {
            "identity_ref": "knowledge:study",
            "expected_version": 0,
            "kind": "KNOWLEDGE",
            "title": "Qualified study finding",
            "understanding": "Only adults in the pilot improved.",
            "uncertainty": "Small sample; causality unestablished.",
            "applicability": "Pilot adults only.",
            "reason": "Reusable population-qualified understanding.",
            "evolution": "ESTABLISH",
            "temporal": {"qualification": "Study dates not supplied."},
            "evidence_refs": ["source:1"],
            "revalidate_after": NOW + timedelta(days=1),
            **changes,
        }
    )


def revision(**changes):
    return WorldRevision.model_validate(
        {
            "update": update(),
            "revision": 1,
            "run_ref": "research:earlier",
            "source_run_refs": ["research:earlier"],
            "recorded_at": NOW,
            "observed_at": NOW,
            "expires_at": NOW + timedelta(days=2),
            "review_ref": "review:independent",
            "sources": [
                {
                    "observation_ref": "source:1",
                    "source_url": "https://example.org/study",
                    "observed_at": NOW,
                    "origin_ref": "original:study",
                    "attribution": "Fixture",
                }
            ],
            **changes,
        }
    )


def test_consolidation_needs_exact_prior_revision_and_preserves_qualification():
    prior = revision()
    corrected = update(
        expected_version=1,
        evolution="CORRECT",
        change_kinds=["KNOWLEDGE_CHANGE"],
        previous_understanding=prior.update.understanding,
    )
    batch = WorldProposal(updates=(corrected,), context=(prior,))
    validate_world_proposal(batch, {"source:1"}, (prior,))
    for context in [(), (revision(revision=2, update=corrected),)]:
        with pytest.raises(ValueError, match="prior"):
            validate_world_proposal(batch, {"source:1"}, context)
    with pytest.raises(ValueError, match="previous understanding"):
        validate_world_proposal(
            WorldProposal(
                updates=(
                    corrected.model_copy(
                        update={"previous_understanding": "A different population"}
                    ),
                )
            ),
            {"source:1"},
            (prior,),
        )
    with pytest.raises(ValueError, match="current inspected"):
        validate_world_proposal(batch, {"search:snippet"}, (prior,))


def test_temporal_dispositions_do_not_turn_cancelled_plans_into_effective_history():
    for state in ["CANCELLED", "PLANNED", "UNKNOWN"]:
        with pytest.raises(ValidationError, match="historical validity"):
            WorldTime(state=state, effective_from=NOW, qualification="Uncertain")
    with pytest.raises(ValidationError, match="effective temporal"):
        update(kind="CHANGE", change_kinds=["WORLD_CHANGE"])
    for labels in [["NO_CHANGE", "WORLD_CHANGE"], ["NO_CHANGE", "INDETERMINATE"]]:
        with pytest.raises(ValidationError):
            update(
                kind="CHANGE",
                change_kinds=labels,
                temporal={"state": "EFFECTIVE", "qualification": "Coverage bounded."},
            )
    corrected = update(kind="CHANGE", change_kinds=["KNOWLEDGE_CHANGE", "SOURCE_CORRECTION"])
    assert "WORLD_CHANGE" not in corrected.change_kinds


def test_developments_require_a_situation_and_relationships_keep_hypotheses_explicit():
    with pytest.raises(ValidationError, match="situation"):
        update(kind="EVENT")
    signal = update(identity_ref="signal:advisory", kind="SIGNAL")
    event = update(
        identity_ref="event:patch",
        kind="EVENT",
        links=[
            {
                "target_ref": signal.identity_ref,
                "target_version": 1,
                "relation": "PART_OF",
                "status": "EVIDENCED",
                "rationale": "Vendor describes remediation of this advisory.",
            }
        ],
    )
    validate_world_proposal(WorldProposal(updates=(signal, event)), {"source:1"}, ())
    with pytest.raises(ValueError, match="endpoint"):
        validate_world_proposal(WorldProposal(updates=(event,)), {"source:1"}, ())
    hypothesis = update(
        kind="RELATIONSHIP",
        links=[
            {
                "target_ref": signal.identity_ref,
                "target_version": 1,
                "relation": "INVESTIGATE",
                "status": "HYPOTHESIS",
                "rationale": "Connection worth investigating; no causal claim.",
            }
        ],
    )
    assert hypothesis.links[0].status == "HYPOTHESIS"


def test_knowledge_changes_invalidate_review_fingerprint_and_old_criteria_cannot_commit():
    intent, proposal, sources = proposal_fixture()
    batch = WorldProposal(updates=(update(),))
    proposal = proposal.model_copy(update={"world_knowledge": batch})
    validate_research_proposal(intent, proposal, sources)
    review = review_fixture(intent, proposal, sources)
    with pytest.raises(ValueError, match="knowledge criteria"):
        validate_publication_review(intent, proposal, sources, review)
    history = review_history_fingerprint(())
    review = review.model_copy(
        update={
            "assessment_version": "independent-research-review-v0.3",
            "historical_context_fingerprint": history,
            "input_fingerprint": review_fingerprint(
                intent, proposal, sources, historical_context_fingerprint=history
            ),
        }
    )
    validate_publication_review(intent, proposal, sources, review)
    changed = proposal.model_copy(
        update={
            "world_knowledge": WorldProposal(
                updates=(update(understanding="Unqualified all-population claim"),)
            )
        }
    )
    with pytest.raises(ValueError, match="stale or mismatched"):
        validate_publication_review(intent, changed, sources, review)


class Model:
    def __init__(self, output):
        self.output, self.requests = output, []

    async def generate(self, request, output_type):
        self.requests.append(request)
        return ModelResponse(
            output=self.output,
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=1, output_tokens=1, cost_usd=0),
        )


def test_adaptive_retrieval_is_optional_bounded_and_independently_reviewed():
    async def exercise():
        intent, proposal, sources = proposal_fixture()
        model = Model(
            {
                "action": "retrieve_knowledge",
                "skill": "knowledge",
                "summary": "Compare prior qualified evidence",
                "knowledge_query": {"text": "pilot"},
            }
        )
        context = ResearchInput(
            intent=intent,
            run_ref=proposal.outcome.run_ref,
            remaining_actions=3,
            observed_at=NOW,
            world_knowledge_available=True,
        )
        assert (
            await ResearchAgent(model=model).decide(context, operation_ref="op:choose")
        ).action == "retrieve_knowledge"
        with pytest.raises(ValueError, match="admitted"):
            await ResearchAgent(model=model).decide(
                context.model_copy(update={"world_knowledge_available": False}),
                operation_ref="op:denied",
            )
        proposal = proposal.model_copy(
            update={"world_knowledge": WorldProposal(updates=(update(),))}
        )
        evaluator = Model(
            {
                "verdict": "REJECT",
                "summary": "Population overclaim",
                "issues": [
                    {
                        "severity": "MATERIAL",
                        "category": "world_fidelity",
                        "summary": "Unsupported generalization",
                        "observation_refs": ["source:1"],
                    }
                ],
            }
        )
        review = await ResearchReviewer(model=evaluator).review(
            intent, proposal, sources, operation_ref="op:independent", assessed_at=NOW
        )
        assert review.publication_disposition == "WITHHELD"
        assert review.assessment_version == "independent-research-review-v0.3"
        assert json.loads(evaluator.requests[0].input_json)["proposal"]["world_knowledge"]

    asyncio.run(exercise())


class Repository:
    def __init__(self):
        self.bound = []

    async def find(self, principal, query, *, candidate_limit=None):
        return (revision(),)

    async def validate_context(self, principal, context):
        pass

    async def tracking_ref(self, principal, ref):
        return "tracking:original"

    async def bind(self, principal, ref, context):
        self.bound.append(context)


class Policy:
    def __init__(self, allowed):
        self.allowed, self.calls = allowed, []

    async def authorize(self, request):
        self.calls.append(request)
        return AuthorizationDecision(
            allowed=self.allowed, policy_version="fixture", reason_code="TEST"
        )


class Rights:
    def __init__(self):
        self.checked = []

    async def revalidate_evidence(self, principal, ref):
        self.checked.append(ref)


def test_context_authorization_and_rights_precede_release_and_bind():
    async def exercise():
        repo, policy, rights = Repository(), Policy(False), Rights()
        service = WorldKnowledge(
            repo, policy, rights, capabilities=StaticCapabilities(enable_world_knowledge=True)
        )
        principal = Principal(user_id="fixture")
        assert await service.retrieve(principal, "new:run", WorldQuery()) == ()
        assert rights.checked == [] and repo.bound == [()]
        with pytest.raises(PortError, match="WORLD_CONTEXT_DENIED"):
            await service.revalidate(principal, (revision(),))
        policy.allowed = True
        tool = WorldResearchTool(service, principal, "new:run")
        request = ToolRequest(
            operation_ref="op:world",
            tool_name="research.retrieve_knowledge",
            tool_version="v0.1",
            information_boundary="OWNER",
            arguments={},
        )
        response = await tool.execute(request)
        assert response.cost_usd == 0 and response.content["revisions"]
        assert rights.checked == ["research:earlier", "research:earlier"]
        policy.allowed = False
        with pytest.raises(PortError):
            await tool.revalidate(request, response)

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "arguments",
    [
        {"action": "retrieve_knowledge", "query": "external query", "knowledge_query": {}},
        {"action": "search", "query": "external query", "knowledge_query": {}},
        {"action": "finish", "knowledge_query": {}},
    ],
)
def test_tool_arguments_cannot_mix_capabilities(arguments):
    with pytest.raises(ValidationError):
        ResearchDecision(skill="knowledge", summary="Fixture", **arguments)


def test_consumed_knowledge_is_review_bound_even_without_promoting_any_finding():
    async def exercise():
        intent, proposal, sources = proposal_fixture()
        proposal = proposal.model_copy(
            update={
                "outcome": proposal.outcome.model_copy(update={"evaluated_at": NOW}),
                "briefing": proposal.briefing.model_copy(update={"observed_through": NOW}),
            }
        )
        prior = revision()
        context = ResearchInput(
            intent=intent,
            run_ref=proposal.outcome.run_ref,
            remaining_actions=1,
            observed_at=NOW,
            observations=sources,
            world_knowledge_available=True,
            world_context=(prior,),
        )
        result = await ResearchAgent(model=Model(proposal.model_dump(mode="json"))).propose(
            context, operation_ref="op:no-promotion"
        )
        assert result.world_knowledge.context == (prior,)
        assert result.world_knowledge.updates == ()

    asyncio.run(exercise())


def test_permanent_identity_fields_cannot_retain_semantic_names_or_model_allocated_content():
    from pib.core.world import allocated_world_refs

    identities = allocated_world_refs("opaque:run")
    assert len(set(identities)) == 12 and identities == allocated_world_refs("opaque:run")
    assert set(identities).isdisjoint(allocated_world_refs("opaque:other"))
    with pytest.raises(ValidationError):
        WorldUpdate.model_validate({**update().model_dump(), "identity_ref": "private-person-name"})


def test_change_composition_preserves_qualifiers_and_requires_its_active_independent_criteria():
    from pib.core.final_brief import required_qualifications, validate_composition
    from tests.unit.test_final_brief import accepted, fixture

    input, content = fixture()
    change = update(kind="CHANGE", change_kinds=["KNOWLEDGE_CHANGE", "SOURCE_CORRECTION"])
    input = input.model_copy(update={"change_context": (change,)})
    uncertainty, limitations, _ = required_qualifications(input)
    content = content.model_copy(
        update={
            "uncertainties": tuple(sorted(uncertainty)),
            "limitations": tuple(sorted(limitations)),
        }
    )
    old = accepted(input, content)
    with pytest.raises(ValueError, match="prompt version"):
        validate_composition(input, old)
    fidelity = old.attempts[0].fidelity.model_copy(update={"version": "brief-fidelity-v0.4"})
    new = old.model_copy(
        update={
            "prompt_version": "brief-composition-v0.2",
            "fidelity_version": "brief-fidelity-v0.4",
            "attempts": (old.attempts[0].model_copy(update={"fidelity": fidelity}),),
        }
    )
    assert validate_composition(input, new) == content
