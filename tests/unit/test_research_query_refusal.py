"""A refused search query is declined, never sent, and no longer fails the run (v0.1)."""

import asyncio
import json

import pytest

from pib.application.research_capabilities import component_versions
from pib.core.errors import PortError
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.tools.query_refusal import (
    QUERY_REFUSAL,
    QUERY_REFUSAL_CODE,
    QUERY_REFUSAL_ENV,
    QUERY_REFUSAL_VERSION,
    QUERY_REFUSED_SUMMARY,
)
from tests.unit import test_research_inspection_denials as harness
from tests.unit.test_research_access_challenge import start_with

# The query the agent actually wrote in the 29 November P4 rerun. The four years form a
# 16-digit, Luhn-valid number, so the conservative payment-card guard refuses it.
P4_QUERY = (
    "intermittent fasting versus daily continuous calorie restriction weight loss randomized "
    "trial 2023 2024 2025 2026 full text results open access institutional journal"
)
REFUSED = {**harness.SEARCH, "query": P4_QUERY, "summary": "Seek open-access sources"}
REPHRASED = {**harness.SEARCH, "query": "intermittent fasting calorie restriction trials"}


def test_the_guard_itself_is_unchanged():
    # This version changes what happens after a refusal, not what is refused.
    assert contains_research_secret_or_payment_data({"query": P4_QUERY})


def with_refusal(original):
    def snapshot(**kwargs):
        value = original(**kwargs)
        value["versions"][QUERY_REFUSAL] = QUERY_REFUSAL_VERSION
        return value

    return snapshot


def enable(monkeypatch):
    monkeypatch.setattr(
        harness,
        "research_capability_snapshot",
        with_refusal(harness.research_capability_snapshot),
    )


def test_without_the_version_a_refused_query_still_fails_the_run(monkeypatch):
    async def exercise():
        record, step, state, _ = await harness.investigation(monkeypatch, [REFUSED])
        with pytest.raises(PortError, match=QUERY_REFUSAL_CODE):
            await step(record)
        assert state.requests == []

    asyncio.run(exercise())


def test_refused_query_is_declined_unsent_and_the_agent_can_rephrase(monkeypatch):
    enable(monkeypatch)

    async def exercise():
        record, step, state, sessions = await harness.investigation(
            monkeypatch, [REFUSED, REPHRASED]
        )
        record = await step(record)
        # Nothing reached any tool, and the run continues.
        assert state.requests == []
        decline = sessions.events[-1]
        assert decline.kind == "research.search.declined"
        assert decline.data == {
            "version": QUERY_REFUSAL_VERSION,
            "code": QUERY_REFUSAL_CODE,
            "finishes_investigation": False,
        }
        history = record.working_state["history"]
        assert history[-1]["summary"] == QUERY_REFUSED_SUMMARY
        assert history[-1]["action"] == "search"
        # The refused text never enters retained state or events.
        retained = json.dumps(record.working_state) + json.dumps(
            [e.model_dump(mode="json") for e in sessions.events]
        )
        assert "2023 2024 2025 2026" not in retained
        assert record.working_state["search_previous_refusal"] is True

        record = await step(record)
        assert [r.tool_name for r in state.requests] == ["research.search"]
        assert state.requests[0].arguments["query"] == REPHRASED["query"]
        assert "search_previous_refusal" not in record.working_state
        # The agent saw its declined search in the next decision's history.
        decision = list(state.model_inputs.values())[-1]
        assert QUERY_REFUSED_SUMMARY in decision.input_json

    asyncio.run(exercise())


def test_two_refusals_in_a_row_finish_the_investigation_instead_of_failing(monkeypatch):
    enable(monkeypatch)

    async def exercise():
        record, step, state, sessions = await harness.investigation(monkeypatch, [REFUSED, REFUSED])
        record = await step(record)
        with pytest.raises(harness.ReachedSynthesis):
            await step(record)
        assert state.requests == []
        assert state.synthesis is not None
        assert (
            sessions.events[-1].kind != "research.search.declined"
            or sessions.events[-1].data["finishes_investigation"]
        )
        declines = [e for e in sessions.events if e.kind == "research.search.declined"]
        assert [d.data["finishes_investigation"] for d in declines] == [False, True]

    asyncio.run(exercise())


def test_pin_is_admitted_only_in_the_snapshot_with_the_exact_version():
    pin = {QUERY_REFUSAL: QUERY_REFUSAL_VERSION}
    assert component_versions(start_with(pin))[QUERY_REFUSAL] == QUERY_REFUSAL_VERSION
    assert QUERY_REFUSAL not in component_versions(start_with({}))
    for start in (start_with({QUERY_REFUSAL: "v0.2"}), start_with({}, pin)):
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(start)


def test_flag_pins_the_version_only_in_the_localhost_academic_demo(monkeypatch):
    from datetime import UTC, datetime

    from pib.bootstrap.demo_setup import DemoSettings
    from pib.bootstrap.research import configured_research_capabilities
    from pib.persistence.research_execution import ACADEMIC_DEMO_CORRECTION_PROFILE
    from tests.unit.test_research_inspection_retry import demo_environment

    demo_environment(monkeypatch)
    config = DemoSettings(
        installation="a" * 32,
        created_at=datetime.now(UTC),
        capacity_profile=ACADEMIC_DEMO_CORRECTION_PROFILE,
    ).configuration()
    monkeypatch.delenv(QUERY_REFUSAL_ENV, raising=False)
    baseline = configured_research_capabilities(config)["versions"]
    assert isinstance(baseline, dict) and QUERY_REFUSAL not in baseline
    monkeypatch.setenv(QUERY_REFUSAL_ENV, "1")
    pinned = configured_research_capabilities(config)["versions"]
    assert pinned == {**baseline, QUERY_REFUSAL: QUERY_REFUSAL_VERSION}
    monkeypatch.delenv("PIB_ACADEMIC_DEMO")
    with pytest.raises(ValueError, match="localhost Academic Demo"):
        configured_research_capabilities(config)
