"""Controlled acquisition/Research boundaries; no external acquisition or model calls."""

import json

import httpx
import pytest

from pib.agents.research.models import ResearchDecision, ResearchHistoryItem
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap import research_execution as module
from pib.bootstrap.research_execution import inspection_feedback
from pib.runtime.records import AgentRunRecord
from pib.tools.models import ToolPolicy, ToolResponse
from pib.tools.research import InspectionResult, InspectRequest
from tests.presentation_support import run
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_source_tools import inspector, page


def request(**changes):
    return InspectRequest.model_validate(
        {
            "url": "https://source.example/doc",
            "section": "Missing",
            "feedback_version": "v0.2",
            **changes,
        }
    )


def test_optional_admission_snapshot_preserves_legacy_envelope_and_opt_in(monkeypatch):
    _, launch, *_ = fixture(monkeypatch)
    before = launch.start.versions.model_dump(mode="json")
    for enabled in (False, True):
        snapshot = research_capability_snapshot(inspection_feedback=enabled)
        start = launch.start.model_copy(
            update={"input": {**launch.start.input, "research_capabilities": snapshot}}
        )
        assert component_versions(start).get("research-inspection-feedback") == (
            "v0.2" if enabled else None
        )
        assert start.versions.model_dump(mode="json") == before
    # A legacy optional snapshot cannot inherit an envelope flag either.
    start = launch.start.model_copy(
        update={
            "input": {
                **launch.start.input,
                "research_capabilities": research_capability_snapshot(inspection_feedback=False),
            },
            "versions": launch.start.versions.model_copy(
                update={
                    "capability_versions": {
                        **launch.start.versions.capability_versions,
                        "research-inspection-feedback": "v0.1",
                    }
                }
            ),
        }
    )
    assert "research-inspection-feedback" not in component_versions(start)


def test_missing_section_returns_safe_menu_and_legacy_receipt_shape():
    result = run(inspector(page).inspect(request(), "inspect:1"))
    assert result.status == "UNAVAILABLE" and result.observation is None
    assert result.failure_category == "SECTION_UNAVAILABLE"
    assert result.sections == ("First", "Evidence")
    legacy = run(inspector(page).inspect(request(feedback_version=None), "inspect:2"))
    assert "failure_category" not in legacy.model_dump(mode="json")
    assert "feedback_version" not in request(feedback_version=None).model_dump(mode="json")


@pytest.mark.parametrize(
    "changed",
    [
        {"offset": 100},
        {"section": "Evidence"},
        {"max_characters": 100},
        {"url": "https://source.example/other"},
    ],
)
def test_attempt_identity_distinguishes_windows(changed):
    result = InspectionResult(status="UNAVAILABLE", reason="Unavailable")
    identity, attempt = inspection_feedback(request(), result, ())
    history = (
        ResearchHistoryItem(
            action_ref="action:1",
            action="inspect",
            summary="Unavailable",
            tool_status="UNAVAILABLE",
            request_fingerprint=identity,
            inspection=attempt,
        ),
    )
    same, repeated = inspection_feedback(
        request(url="https://SOURCE.example:443/doc#anchor"), result, history
    )
    assert same == identity and repeated.duplicate_ref == "action:1"
    other, different = inspection_feedback(request(**changed), result, history)
    assert other != identity and different.duplicate_ref is None


@pytest.mark.parametrize(
    "kind,expected",
    [("pdf", "UNSUPPORTED_FORMAT"), ("timeout", "TRANSPORT_UNAVAILABLE"), ("http", "UNAVAILABLE")],
)
def test_safe_failure_categories_without_operational_details(kind, expected):
    def handler(req):
        if req.url.path == "/robots.txt":
            return page(req)
        if kind == "timeout":
            raise httpx.ReadTimeout("private upstream details and credential", request=req)
        if kind == "http":
            return httpx.Response(503, text="private upstream details")
        return httpx.Response(200, headers={"content-type": "application/pdf"}, content=b"%PDF")

    result = run(inspector(handler).inspect(request(), "inspect:1"))
    assert result.failure_category == expected and result.observation is None
    assert "private upstream" not in result.model_dump_json()


def test_denied_metadata_and_sensitive_locators_are_not_projected():
    denied = InspectionResult(
        status="DENIED",
        reason="Denied",
        sections=("private heading",),
        failure_category="SECTION_UNAVAILABLE",
    )
    _, feedback = inspection_feedback(request(url="https://127.0.0.1/private"), denied, ())
    assert feedback.request is None and feedback.sections == ()
    assert feedback.failure_category == "DENIED"
    missing = denied.model_copy(
        update={
            "status": "UNAVAILABLE",
            "sections": ("Evidence", "api_key=sk-secret-value-for-test", " ", "x" * 201),
        }
    )
    _, feedback = inspection_feedback(request(), missing, ())
    assert feedback.sections == ()  # Source-derived menus live only in admitted receipts.
    _, feedback = inspection_feedback(
        request(url="https://source.example/?api_key=secret"), missing, ()
    )
    assert feedback.request is None and feedback.sections == ()


def test_successful_inspection_is_unchanged():
    legacy = run(
        inspector(page).inspect(request(section="Evidence", feedback_version=None), "same")
    )
    current = run(inspector(page).inspect(request(section="Evidence"), "same"))
    assert legacy.model_dump(mode="json") == current.model_dump(mode="json")
    assert (
        current.observation
        and current.observation.excerpt.strip() == "Evidence \nMeasured result 42."
    )


def test_transport_reinspection_can_succeed_without_automatic_retry():
    calls = []

    def handler(req):
        if req.url.path != "/robots.txt":
            calls.append(req.url.path)
            if len(calls) == 1:
                raise httpx.ReadTimeout("controlled interruption", request=req)
        return page(req)

    provider = inspector(handler)
    first = run(provider.inspect(request(section="Evidence"), "attempt:1"))
    assert calls == ["/doc"] and first.failure_category == "TRANSPORT_UNAVAILABLE"
    second = run(provider.inspect(request(section="Evidence"), "attempt:2"))
    assert calls == ["/doc", "/doc"] and second.observation is not None


def test_actual_denial_does_not_release_menu_or_request_details():
    calls = []

    def never_called(req):
        calls.append(req)
        raise AssertionError("denied URL must not reach transport")

    req = request(url="https://127.0.0.1/private")
    result = run(inspector(never_called).inspect(req, "denied:1"))
    _, feedback = inspection_feedback(req, result, ())
    assert not calls
    assert feedback.failure_category == "DENIED"
    assert "127.0.0.1" not in feedback.model_dump_json()
    assert not feedback.sections and feedback.request is None


@pytest.mark.parametrize("enabled", [False, True])
def test_next_decision_receives_failed_attempt_after_checkpoint_and_can_reinspect(
    monkeypatch, enabled
):
    async def exercise():
        execution, launch, _, _, model, sessions, sources = fixture(monkeypatch)
        caps = {"research-inspection-feedback": "v0.2"} if enabled else {}
        versions = launch.start.versions.model_copy(update={"capability_versions": caps})
        launch = launch.model_copy(
            update={"start": launch.start.model_copy(update={"versions": versions})}
        )
        sessions.value = launch
        inputs, requests = [], []
        retained_metadata = {}

        async def inspection_metadata(*args):
            return retained_metadata

        sessions.inspection_metadata = inspection_metadata

        async def generate(req, output_type):
            assert issubclass(output_type, ResearchDecision)
            inputs.append(json.loads(req.input_json))
            # Two identical failures, then a corrected section. No additional decision loop.
            return type(
                "Response",
                (),
                {
                    "output": {
                        "action": "inspect",
                        "skill": "inspection",
                        "summary": "Inspect an authorized source",
                        "url": "https://source.example/doc",
                        "section": "Missing" if len(inputs) < 3 else "Evidence",
                    }
                },
            )()

        model.generate = generate
        execution.tools.policy = lambda name: ToolPolicy(max_cost_usd=0, timeout_seconds=30)

        class ControlledTool:
            def __init__(self, **kwargs):
                self.gate = kwargs["gate"]

            async def execute(self, req):
                await self.gate.check()
                requests.append(req)
                result = await inspector(page).inspect(
                    InspectRequest.model_validate(req.arguments), req.operation_ref
                )
                if result.metadata_version:
                    retained_metadata[req.operation_ref] = result
                return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)

        monkeypatch.setattr(module, "RuntimeTool", ControlledTool)

        async def store_source(*args):
            sessions.sources = (*sessions.sources, args[-2])

        sessions.store_source = store_source
        record = await runtime_record(execution, launch, sources)
        for _ in range(3):
            result = await execution.step(record)
            record = AgentRunRecord.model_validate_json(
                record.model_copy(update={"working_state": result.working_state}).model_dump_json()
            )
        assert len(requests) == 3  # Advisory duplicate tracking never suppresses a valid dispatch.
        assert len({r.operation_ref for r in requests}) == 3
        assert len(sessions.sources) == len(sources) + 1
        if enabled:
            first = inputs[1]["history"][-1]
            assert first["inspection"]["sections"] == ["First", "Evidence"]
            assert first["observation_refs"] == []
            assert first["inspection"]["request"]["section"] == "Missing"
            assert inputs[2]["history"][-1]["inspection"]["duplicate_ref"] == first["action_ref"]
            assert inputs[1]["observations"] == inputs[0]["observations"]
        else:
            assert all("inspection" not in h for p in inputs for h in p["history"])
            assert all("feedback_version" not in r.arguments for r in requests)

    run(exercise())
