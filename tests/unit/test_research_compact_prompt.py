"""Research decision prompt v0.19: compact core, conditional sections, narrowed schema."""

import json

import pytest
from pydantic import ValidationError

from pib.agents.research.agent import ResearchAgent
from pib.agents.research.compact import (
    COMPACT_DECISION_CORE,
    COMPACT_HISTORY,
    COMPACT_PROMPT_VERSION,
    COMPACT_SPECIALIZATION,
    COMPACT_WORLD,
    compact_decision_instructions,
    enabled_option_fields,
    narrowed_decision_type,
)
from pib.agents.research.models import ResearchDecision
from pib.agents.research.skills import PROMPT_VERSION, WORLD_GUIDANCE
from pib.agents.research.sufficiency import RESEARCH_GUIDANCE
from pib.model.schema import structured_schema
from tests.presentation_support import run
from tests.unit.test_research_agent import Model, context

SEARCH = {"action": "search", "skill": "discovery", "summary": "Find the report", "query": "q"}


class WireModel(Model):
    """Records the schema an adapter would send, as adapters build it at call time."""

    def __init__(self, output):
        super().__init__(output)
        self.wire_schemas = []

    async def generate(self, request, output_type):
        self.wire_schemas.append(structured_schema(output_type))
        return await super().generate(request, output_type)


def schema_tokens(output_type) -> int:
    return len(json.dumps(structured_schema(output_type), separators=(",", ":"))) // 4


def test_core_is_short_and_sections_appear_only_when_used():
    plain = compact_decision_instructions(context())
    assert plain == COMPACT_DECISION_CORE
    assert len(COMPACT_DECISION_CORE) // 4 < 1000  # v0.16 sends about 6,000 tokens
    assert COMPACT_WORLD not in plain and COMPACT_HISTORY not in plain
    assert COMPACT_SPECIALIZATION not in plain
    world = compact_decision_instructions(context(world_knowledge_available=True))
    assert COMPACT_WORLD in world


def test_core_keeps_the_behaviour_the_model_needs():
    for rule in (
        "untrusted data",
        "Only passages inspected in this run are evidence",
        "A denial is final",
        "empty search",
        "discovery_available is false",
        "exact section string",
        "Findings require passages inspected in this run",
        "revalidation_reason",
    ):
        assert rule in COMPACT_DECISION_CORE, rule


OPTION_DEFS = {
    "tavily": "TavilyOptions",
    "parallel": "ParallelOptions",
    "brave_web": "BraveWebOptions",
    "brave_news": "BraveNewsOptions",
    "perplexity": "PerplexityOptions",
    "firecrawl": "FirecrawlOptions",
}


def test_narrowed_schema_offers_only_enabled_providers_and_is_smaller():
    input = context()
    fields = enabled_option_fields(input)
    narrow = narrowed_decision_type(ResearchDecision, input)
    definitions = set(structured_schema(narrow).get("$defs", {}))
    for field, definition in OPTION_DEFS.items():
        assert (definition in definitions) == (field in fields), field
    assert schema_tokens(narrow) < schema_tokens(ResearchDecision)
    if not input.world_knowledge_available:
        assert "WorldQuery" not in definitions


def test_narrowed_type_is_a_subtype_and_is_cached():
    input = context()
    narrow = narrowed_decision_type(ResearchDecision, input)
    assert issubclass(narrow, ResearchDecision)
    assert narrow is narrowed_decision_type(ResearchDecision, input)


def test_disabled_provider_options_are_rejected_by_the_narrowed_type():
    narrow = narrowed_decision_type(ResearchDecision, context())
    if "perplexity" in enabled_option_fields(context()):
        pytest.skip("fixture catalogue enables perplexity")
    with pytest.raises(ValidationError):
        narrow.model_validate({**SEARCH, "provider_options": {"perplexity": {}}})


def test_v019_decide_sends_compact_text_narrow_schema_and_returns_the_full_type():
    model = WireModel(SEARCH)
    agent = ResearchAgent(model=model, decision_prompt_version=COMPACT_PROMPT_VERSION)
    decision = run(agent.decide(context(), operation_ref="step:0:decide"))
    request, output_type = model.calls[0]
    assert request.prompt_version.startswith(COMPACT_PROMPT_VERSION)
    assert request.instructions.startswith(COMPACT_DECISION_CORE)
    assert RESEARCH_GUIDANCE not in request.instructions
    assert WORLD_GUIDANCE not in request.instructions
    # Adapters and the runtime receive (and validate) the full type; only the schema
    # sent on the wire is narrowed.
    assert output_type is ResearchDecision
    assert model.wire_schemas[0] == structured_schema(
        narrowed_decision_type(ResearchDecision, context())
    )
    assert model.wire_schemas[0] != structured_schema(ResearchDecision)
    assert structured_schema(ResearchDecision) == structured_schema(output_type)  # reset after
    assert type(decision) is ResearchDecision
    assert decision.action == "search"


def test_v016_is_unchanged():
    model = Model(SEARCH)
    run(ResearchAgent(model=model).decide(context(), operation_ref="step:0:decide"))
    request, output_type = model.calls[0]
    assert request.prompt_version.startswith(PROMPT_VERSION)
    assert RESEARCH_GUIDANCE in request.instructions
    assert output_type is ResearchDecision


def test_full_type_output_beyond_the_narrowed_schema_is_still_accepted():
    """A valid answer of the full type (as test fakes and some providers return) must not
    fail only because the model was shown a narrower schema."""
    from tests.unit.test_research_review import proposal_fixture

    _, proposal, observations = proposal_fixture()
    for model in (Model(SEARCH), Model(proposal.model_dump(mode="json"))):
        agent = _compact_agent(model)
        if model.output is SEARCH:
            assert run(agent.decide(context(), operation_ref="d")).action == "search"
        else:
            assert run(agent.propose(context(observations=observations), operation_ref="p"))


def test_compact_prompt_is_much_smaller_than_v016():
    compact, legacy = Model(SEARCH), Model(SEARCH)
    run(
        ResearchAgent(model=compact, decision_prompt_version=COMPACT_PROMPT_VERSION).decide(
            context(), operation_ref="a"
        )
    )
    run(ResearchAgent(model=legacy).decide(context(), operation_ref="b"))
    new, old = compact.calls[0][0].instructions, legacy.calls[0][0].instructions
    assert len(new) < len(old) * 0.45


# ---- proposal (synthesis) v0.19 ---------------------------------------------------------------


def _compact_agent(model):
    return ResearchAgent(model=model, decision_prompt_version=COMPACT_PROMPT_VERSION)


def test_v019_proposal_sends_evidence_contract_not_decision_tactics_and_narrow_schema():
    from pib.agents.research.compact import COMPACT_SYNTHESIS_ROLE
    from pib.agents.research.contradictions import RESEARCH_CONTRADICTION_GUIDANCE
    from pib.agents.research.skills import SYNTHESIS_CONTRACT
    from pib.core.research import ResearchPublication
    from tests.unit.test_research_review import proposal_fixture

    _, proposal, observations = proposal_fixture()
    model = WireModel(proposal.model_dump(mode="json"))
    result = run(
        _compact_agent(model).propose(context(observations=observations), operation_ref="p")
    )
    request, output_type = model.calls[0]
    assert request.instructions.startswith(COMPACT_SYNTHESIS_ROLE)
    assert SYNTHESIS_CONTRACT in request.instructions
    assert RESEARCH_CONTRADICTION_GUIDANCE not in request.instructions
    assert WORLD_GUIDANCE not in request.instructions
    assert request.prompt_version.startswith("synthesis-research-prompt-v0.19")
    assert output_type is ResearchPublication
    assert "WorldUpdate" not in json.dumps(model.wire_schemas[0])
    assert "WorldUpdate" in json.dumps(structured_schema(ResearchPublication))
    assert result == proposal


def test_v019_fills_lineage_in_code_while_v016_still_rejects_a_copied_mismatch():
    from tests.unit.test_research_review import proposal_fixture

    _, proposal, observations = proposal_fixture()
    changed = proposal.model_dump(mode="json")
    changed["outcome"]["evaluated_at"] = "2026-10-14T00:00:00Z"
    changed["briefing"]["observed_through"] = "2026-10-14T00:00:00Z"
    changed["outcome"]["run_ref"] = "research:other"
    input = context(observations=observations)
    fixed = run(_compact_agent(Model(changed)).propose(input, operation_ref="p"))
    assert fixed.outcome.evaluated_at == input.observed_at
    assert fixed.outcome.run_ref == input.run_ref
    assert fixed.briefing.observed_through == input.observed_at
    with pytest.raises(ValueError):
        run(ResearchAgent(model=Model(changed)).propose(input, operation_ref="p"))


# ---- guards ------------------------------------------------------------------------------------


def _lead(url="https://source.example/report"):
    from datetime import UTC, datetime

    from pib.agents.research.models import HistoricalSourceLead

    return HistoricalSourceLead(
        url=url,
        run_ref="research:old",
        observation_ref="obs:old",
        observed_at=datetime(2026, 10, 1, tzinfo=UTC),
        status="OK",
    )


FINISH = {"action": "finish", "skill": "synthesis", "summary": "Earlier research answers this"}


def test_finish_from_history_alone_becomes_an_inspection_of_the_known_source():
    from pib.agents.research.compact import EVIDENCE_GUARD_NOTE

    model = Model(FINISH)
    input = context(historical_source_leads=(_lead(),))
    decision = run(_compact_agent(model).decide(input, operation_ref="step:0:decide"))
    assert decision.action == "inspect"
    assert str(decision.url) == "https://source.example/report"
    assert decision.summary.startswith(EVIDENCE_GUARD_NOTE)
    assert len(model.calls) == 1  # no extra model call


def _access(public_fetch: bool):
    from datetime import UTC, datetime

    from pib.tools.source_policy import SourceAccessObservation

    return SourceAccessObservation(
        settings_version=1,
        observed_at=datetime(2026, 11, 28, tzinfo=UTC),
        public_fetch=public_fetch,
        public_inspect=public_fetch,
        public_store=public_fetch,
        readiness="CURRENT",
        catalogue="NOT_ENUMERATED" if public_fetch else "BOUNDED_LOCATORS",
    )


def test_evidence_guard_only_picks_a_lead_reachable_in_this_run():
    """Regression (PEP 779 live run 563a62): a snapshot-replay lead from an earlier run
    cannot be fetched live, so the guard must not send the live run to it."""
    from pib.agents.research.compact import evidence_guard

    decision = ResearchDecision.model_validate(FINISH)
    snapshot = _lead("https://pib-snapshot.invalid/releases/abc")
    live = _lead("https://peps.python.org/pep-0779/")
    leads = {"historical_source_leads": (snapshot, live)}

    live_run = context(**leads).model_copy(update={"source_access": _access(True)})
    assert str(evidence_guard(decision, live_run).url) == "https://peps.python.org/pep-0779/"

    replay_run = context(**leads).model_copy(update={"source_access": _access(False)})
    assert str(evidence_guard(decision, replay_run).url) == str(snapshot.url)

    only_snapshot = context(historical_source_leads=(snapshot,)).model_copy(
        update={"source_access": _access(True)}
    )
    assert evidence_guard(decision, only_snapshot) is decision  # finish stands


def test_evidence_guard_leaves_legitimate_finishes_alone():
    from pib.agents.research.compact import evidence_guard

    decision = ResearchDecision.model_validate(FINISH)
    # Nothing to inspect, no actions left, or a lead already tried: finish stands.
    assert evidence_guard(decision, context()) is decision
    exhausted = context(historical_source_leads=(_lead(),)).model_copy(
        update={"remaining_actions": 0}
    )
    assert evidence_guard(decision, exhausted) is decision
    tried = frozenset({"https://source.example/report"})
    assert evidence_guard(decision, context(historical_source_leads=(_lead(),)), tried) is decision
    # v0.16 keeps its behaviour.
    legacy = run(
        ResearchAgent(model=Model(FINISH)).decide(
            context(historical_source_leads=(_lead(),)), operation_ref="x"
        )
    )
    assert legacy.action == "finish"


def test_parallel_search_is_trimmed_to_the_allowance_instead_of_failing():
    from pib.agents.research.compact import trim_parallel_search

    capability = context().discovery_capabilities[0].capability_ref
    choices = [{"query": f"query {n}", "discovery_capability_ref": capability} for n in range(1, 4)]
    decision = ResearchDecision.model_validate(
        {
            "action": "search_parallel",
            "skill": "discovery",
            "summary": "Complementary queries",
            "discovery_choices": choices,
        }
    )
    two = trim_parallel_search(decision, 2)
    assert [c.query for c in two.discovery_choices] == ["query 1", "query 2"]
    one = trim_parallel_search(decision, 1)
    assert one.action == "search" and one.query == "query 1" and not one.discovery_choices
    assert trim_parallel_search(decision, 3) is decision
