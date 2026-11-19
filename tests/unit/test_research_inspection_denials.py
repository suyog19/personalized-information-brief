"""Scripted investigation and real inspector with a simulated HTTPS transport."""

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.adapters.research_tools.http import ExaSearchAdapter, ResearchToolProvider
from pib.agents.research.inspection_denials import DENIAL_GUARD, DENIAL_GUARD_SUFFIX
from pib.agents.research.models import ResearchDecision
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap import research_execution as module
from pib.core.errors import PortError
from pib.runtime.records import AgentRunRecord
from pib.tools.models import ToolPolicy, ToolResponse
from pib.tools.research import DiscoveryCandidate, SearchResult
from pib.tools.source_policy import SourceAccessObservation
from tests.presentation_support import run
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_source_tools import inspector, page, source_grant

ROOT = "https://source.example"
TARGET, ALTERNATIVE, OTHER = (f"{ROOT}/{name}" for name in ("first", "second", "third"))


def inspect(url=TARGET, **changes):
    return {
        "action": "inspect",
        "skill": "inspection",
        "summary": "Read an original page",
        "url": url,
        **changes,
    }


SEARCH = {
    "action": "search",
    "skill": "discovery",
    "summary": "Find alternatives",
    "query": "original public measurement",
}


class ReachedSynthesis(BaseException):
    """Stop at the requested synthesis operation to inspect its actual input."""


async def investigation(monkeypatch, decisions, *, enabled=True, slots=8):
    execution, launch, _, _, model, sessions, _ = fixture(monkeypatch)
    limits = launch.start.limits.model_copy(update={"max_steps": slots + 2})
    start = launch.start.model_copy(
        update={
            "limits": limits,
            "input": {
                **launch.start.input,
                "research_capabilities": research_capability_snapshot(
                    inspection_denial_guard=enabled
                ),
            },
        }
    )
    launch = launch.model_copy(
        update={
            "start": start,
            "program": launch.program.model_copy(update={"limits": limits}),
        }
    )
    sessions.value = launch
    state = SimpleNamespace(
        requests=[],
        response_statuses=[],
        fetches=[],
        model_inputs={},
        synthesis=None,
        codes=iter(()),
        revision=1,
        settings_version=0,
        allow=True,
        loading=False,
        headers={},
    )

    async def source_access(settings):
        state.settings_version += 1
        return SourceAccessObservation(
            settings_version=state.settings_version,
            observed_at=datetime.now(UTC),
            policy_id="source-policy-fixture",
            policy_revision=state.revision,
            activation_epoch=1,
            policy_digest="a" * 64,
            public_fetch=False,
            public_inspect=False,
            public_store=False,
            readiness="CURRENT",
            catalogue="BOUNDED_LOCATORS",
        )

    execution.tools.source_access = source_access
    execution.tools.policy = lambda _: ToolPolicy(max_cost_usd=0, timeout_seconds=30)
    execution.tools.revalidate = AsyncMock()

    async def generate(req, output_type):
        if not issubclass(output_type, ResearchDecision):
            state.synthesis = req
            raise ReachedSynthesis
        seen = state.model_inputs.setdefault(req.operation_ref, req)
        assert seen == req, "replayed decision must reconstruct the same request"
        index = int(req.operation_ref.split(":")[-2])
        return SimpleNamespace(output=decisions[index])

    model.generate = generate

    def transport(req):
        state.fetches.append(req.url.path)
        if req.url.path == "/robots.txt":
            return httpx.Response(next(state.codes, 404), headers=state.headers)
        if state.loading:
            return httpx.Response(
                200,
                headers={"content-type": "text/html"},
                text="<main><h1>Page loading error</h1>Try again later.</main>",
            )
        return page(req)

    provider = ResearchToolProvider(
        ExaSearchAdapter(None, lambda: None),
        inspector(transport, lambda: (source_grant(),) if state.allow else ()),
    )

    class Tool:
        def __init__(self, **kwargs):
            self.gate = kwargs["gate"]

        async def execute(self, req):
            await self.gate.check()
            state.requests.append(req)
            if req.tool_name == "research.search":
                result = SearchResult(
                    status="OK",
                    reason="Simulated discovery",
                    candidates=tuple(
                        DiscoveryCandidate(url=url, source_rights_eligible=True, title="A lead")
                        for url in (TARGET, ALTERNATIVE, OTHER)
                    ),
                )
                return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)
            response = await provider.execute(req)
            state.response_statuses.append(response.content["status"])
            return response

    monkeypatch.setattr(module, "RuntimeTool", Tool)

    async def store_source(*args):
        sessions.sources = (*sessions.sources, args[-2])

    sessions.store_source = store_source
    record = await runtime_record(execution, launch, ())

    original_event = sessions.event

    async def event(principal, run_ref, received):
        retained = await sessions.recorded_event(principal, run_ref, received.event_ref)
        if retained is not None:
            assert received.model_dump(exclude={"occurred_at"}) == retained.model_dump(
                exclude={"occurred_at"}
            )
            return retained
        return await original_event(principal, run_ref, received)

    sessions.event = event

    async def step(before):
        result = await execution.step(before)
        return AgentRunRecord.model_validate_json(
            before.model_copy(update={"working_state": result.working_state}).model_dump_json()
        )

    return record, step, state, sessions


@pytest.mark.parametrize("changes", [{}, {"offset": 100, "section": "Evidence"}])
def test_pre_window_denial_stops_repeat_and_alternative_still_dispatches(monkeypatch, changes):
    async def exercise():
        record, step, state, sessions = await investigation(
            monkeypatch,
            [
                SEARCH,
                inspect(),
                inspect(TARGET + "#bookmark", summary="Inspect a different page", **changes),
                inspect(ALTERNATIVE),
            ],
        )
        state.codes = iter((301, 404))
        record = await step(await step(record))
        record = await step(record)
        decision = list(state.model_inputs.values())[-1]
        projected = json.loads(decision.input_json)
        assert projected["inspection_denials"] == [
            {"candidate_index": 0, "scope": "PRE_WINDOW", "recheck_available": False}
        ]
        assert projected["history"][-1]["tool_status"] == "DENIED"
        assert "request" not in projected["history"][-1]["inspection"]
        assert DENIAL_GUARD_SUFFIX in decision.prompt_version
        assert decision.output_schema_version.endswith(DENIAL_GUARD_SUFFIX)
        assert len(state.requests) == 2
        decline = sessions.events[-1]
        assert decline.kind == "research.inspection.declined"
        assert decline.data["same_request"] is (not changes)
        assert decline.data["prior_action_ref"] == projected["history"][-1]["action_ref"]
        assert record.working_state["iteration"] == 3
        assert "tool_status" not in record.working_state["history"][-1]
        assert len(record.working_state["investigation_action_keys"]) == 2
        record = await step(record)
        assert state.response_statuses == ["DENIED", "OK"]
        assert [r.arguments["url"] for r in state.requests[1:]] == [TARGET, ALTERNATIVE]
        assert state.fetches == ["/robots.txt", "/robots.txt", "/second"]
        assert len(record.working_state["observation_refs"]) == 1

    run(exercise())


@pytest.mark.parametrize("slots", [2, 4])
def test_decline_resumes_reproducibly_and_finishes_within_allowance(monkeypatch, slots):
    async def exercise():
        initial, step, state, sessions = await investigation(
            monkeypatch, [inspect(), inspect(), inspect(offset=5)], slots=slots
        )
        state.codes = iter((403,))
        before_decline = await step(initial)
        if slots == 4:
            after_decline = await step(before_decline)
            assert await step(before_decline) == after_decline
        else:
            after_decline = before_decline
        with pytest.raises(ReachedSynthesis):
            await step(after_decline)
        with pytest.raises(ReachedSynthesis):
            await step(after_decline)
        assert len(state.requests) == 1
        assert len(state.model_inputs) == (2 if slots == 2 else 3)
        assert sessions.events[-1].data["finishes_investigation"] is True
        assert json.loads(state.synthesis.input_json)["observations"] == []

    run(exercise())


@pytest.mark.parametrize("enabled", [False, True])
def test_selector_failure_preserves_legitimate_window_and_legacy_wire(monkeypatch, enabled):
    async def exercise():
        record, step, state, sessions = await investigation(
            monkeypatch, [inspect(section="Missing"), inspect(section="Evidence")], enabled=enabled
        )
        record = await step(await step(record))
        assert state.response_statuses == ["UNAVAILABLE", "OK"]
        assert len(record.working_state["observation_refs"]) == 1
        assert (DENIAL_GUARD in component_versions(sessions.value.start)) is enabled
        assert all(("denial_scope_version" in r.arguments) is enabled for r in state.requests)
        inputs = list(state.model_inputs.values())
        assert all(("inspection_denials" in json.loads(r.input_json)) is enabled for r in inputs)

    run(exercise())


@pytest.mark.parametrize("after_recheck", [502, 404])
def test_explicit_robots_recheck_is_bounded_and_rechecks_current_source(monkeypatch, after_recheck):
    async def exercise():
        record, step, state, sessions = await investigation(
            monkeypatch,
            [
                inspect(),
                inspect(recheck_denial="ROBOTS_UNAVAILABLE"),
                inspect(recheck_denial="ROBOTS_UNAVAILABLE"),
            ],
        )
        state.codes = iter((503, after_recheck))
        record = await step(await step(record))
        assert state.fetches[:2] == ["/robots.txt", "/robots.txt"]
        assert any(e.kind == "research.inspection.recheck" for e in sessions.events)
        if after_recheck == 502:
            await step(record)
            assert len(state.requests) == 2
            assert sessions.events[-1].kind == "research.inspection.declined"
        else:
            assert state.response_statuses == ["DENIED", "OK"]
            assert record.working_state["inspection_denials"] == []

    run(exercise())


@pytest.mark.parametrize("new_policy", [False, True])
def test_policy_revision_can_reopen_but_new_clock_and_unrelated_settings_cannot(
    monkeypatch, new_policy
):
    async def exercise():
        record, step, state, _ = await investigation(monkeypatch, [inspect(), inspect()])
        state.codes = iter((301, 404))
        record = await step(record)
        if new_policy:
            state.revision += 1
        await step(record)
        assert state.response_statuses == (["DENIED", "OK"] if new_policy else ["DENIED"])

    run(exercise())


def test_recheck_rechecks_revoked_permission_before_network(monkeypatch):
    async def exercise():
        record, step, state, _ = await investigation(
            monkeypatch, [inspect(), inspect(recheck_denial="ROBOTS_UNAVAILABLE")]
        )
        state.codes = iter((502,))
        record = await step(record)
        state.allow = False
        await step(record)
        assert state.response_statuses == ["DENIED", "DENIED"]
        assert state.fetches == ["/robots.txt"]

    run(exercise())


@pytest.mark.parametrize(
    ("status", "headers", "changes"),
    [
        (502, {}, {}),
        (502, {}, {"offset": 12, "recheck_denial": "ROBOTS_UNAVAILABLE"}),
        (502, {"Retry-After": "60"}, {"recheck_denial": "ROBOTS_UNAVAILABLE"}),
        (403, {}, {"recheck_denial": "ROBOTS_UNAVAILABLE"}),
    ],
)
def test_recheck_requires_exact_request_and_explicitly_permitted_outcome(
    monkeypatch, status, headers, changes
):
    async def exercise():
        record, step, state, sessions = await investigation(
            monkeypatch, [inspect(), inspect(**changes)]
        )
        state.codes = iter((status,))
        state.headers = headers
        await step(await step(record))
        assert len(state.requests) == 1
        assert state.response_statuses == ["DENIED"]
        assert sessions.events[-1].kind == "research.inspection.declined"

    run(exercise())


@pytest.mark.parametrize(
    "snapshot",
    [
        {"research-inspection-denial-guard": "v9"},
        {"research-source-access": "v9"},
        {"research-inspection-feedback": "v0.1"},
    ],
)
def test_invalid_guard_pins_fail_closed(monkeypatch, snapshot):
    _, launch, *_ = fixture(monkeypatch)
    pinned = research_capability_snapshot(inspection_denial_guard=True)
    pinned["versions"].update(snapshot)
    start = launch.start.model_copy(
        update={"input": {**launch.start.input, "research_capabilities": pinned}}
    )
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(start)


def test_loading_body_is_retained_and_synthesis_gets_evidence_guidance(monkeypatch):
    async def exercise():
        record, step, state, _ = await investigation(monkeypatch, [inspect()], slots=1)
        state.loading = True
        record = await step(record)
        assert state.response_statuses == ["OK"]
        with pytest.raises(ReachedSynthesis):
            await step(record)
        payload = json.loads(state.synthesis.input_json)
        assert "Page loading error" in payload["observations"][0]["excerpt"]
        assert "loading, sign-in, or error page" in state.synthesis.instructions
        assert DENIAL_GUARD_SUFFIX in state.synthesis.prompt_version

    run(exercise())
