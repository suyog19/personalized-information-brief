"""Locator advice is versioned, source-neutral and does not dispatch extra calls."""

import json

import pytest

from pib.agents.research.agent import ResearchAgent
from tests.presentation_support import run
from tests.unit.test_research_agent import Model, context


@pytest.mark.parametrize("action", ["inspect", "search", "finish"])
def test_locator_guidance_preserves_model_choice_and_exact_failure_context(action):
    output = {"action": action, "skill": "inspection", "summary": "Choose useful investigation"}
    if action == "inspect":
        output["url"] = "https://manual.example/user-guide"
    if action == "search":
        output["query"] = "Original manual user guide"
    base = context()
    legacy, current = Model(output), Model(output)
    run(ResearchAgent(model=legacy).decide(base, operation_ref="fixture:decision"))
    selected = run(
        ResearchAgent(model=current).decide(
            base.model_copy(update={"locator_judgment_version": "v0.1"}),
            operation_ref="fixture:decision",
        )
    )
    assert selected.action == action and len(current.calls) == len(legacy.calls) == 1
    old, new = legacy.calls[0][0], current.calls[0][0]
    assert "Source locator judgment" not in old.instructions
    assert "locator_judgment_version" not in json.loads(old.input_json)
    assert new.prompt_version == old.prompt_version + "-locator-judgment-v0.1"
    assert "hypothetical URLs" in new.instructions
    assert "that exact URL/request only" in new.instructions
    assert "no search or source count is mandatory" in new.instructions
    assert "Python" not in new.instructions and "docs.python.org" not in new.instructions


def test_exhausted_allowance_never_adds_verification_call():
    value = context().model_copy(
        update={"remaining_actions": 0, "locator_judgment_version": "v0.1"}
    )
    model = Model({})
    assert (
        run(ResearchAgent(model=model).decide(value, operation_ref="fixture:finish")).action
        == "finish"
    )
    assert model.calls == []


def test_failed_guessed_locator_does_not_deny_a_distinct_authorized_navigation_url():
    import asyncio

    import httpx

    from pib.agents.research.models import ResearchCandidate, ResearchHistoryItem
    from pib.bootstrap.research_execution import inspection_feedback
    from pib.tools.research import InspectRequest
    from tests.unit.test_research_source_tools import inspector

    async def exercise():
        attempted = "https://source.example/uncertain-guide"
        observed = "https://source.example/manual"

        def source(request):
            if request.url.path == "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nAllow: /\n")
            if request.url.path == "/uncertain-guide":
                return httpx.Response(404)
            return httpx.Response(
                200, headers={"content-type": "text/plain"}, text="Original statement."
            )

        tool = inspector(source)
        request = InspectRequest(url=attempted, feedback_version="v0.2")
        failed = await tool.inspect(request, "fixture:attempted-locator")
        assert failed.status == "UNAVAILABLE" and failed.observation is None
        identity, attempt = inspection_feedback(request, failed, ())
        history = ResearchHistoryItem(
            action_ref="fixture:attempt",
            action="inspect",
            summary="Exact URL unavailable",
            tool_status=failed.status,
            request_fingerprint=identity,
            inspection=attempt,
        )
        model = Model(
            {
                "action": "inspect",
                "skill": "inspection",
                "summary": "Use observed navigation",
                "url": observed,
            }
        )
        value = context().model_copy(
            update={
                "locator_judgment_version": "v0.1",
                "history": (history,),
                "candidates": (
                    ResearchCandidate(
                        url=observed,
                        navigation_locator=True,
                        eligibility="ELIGIBLE",
                        reason="Observed navigation locator; not evidence",
                    ),
                ),
            }
        )
        decision = await ResearchAgent(model=model).decide(value, operation_ref="fixture:replan")
        payload = json.loads(model.calls[0][0].input_json)
        assert payload["history"][0]["inspection"]["request"]["url"] == attempted
        assert payload["candidates"][0]["url"] == observed
        result = await tool.inspect(InspectRequest(url=decision.url), "fixture:observed-locator")
        assert result.status == "OK" and str(result.observation.source_url) == observed
        assert len(model.calls) == 1  # No automatic retry or verification model stage.

    asyncio.run(exercise())
