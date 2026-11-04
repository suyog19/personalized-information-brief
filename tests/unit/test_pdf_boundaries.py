"""Research, source authority and publication boundaries; controlled decisions only."""

import hashlib
import json
import sys
from datetime import timedelta
from types import SimpleNamespace

import httpx
import pytest
from pydantic import ValidationError

from pib.adapters.research_tools import http
from pib.adapters.research_tools.pdf_worker import extract_page
from pib.agents.brief_composer import BriefComposer, pdf_source_context
from pib.application.capabilities import CapabilitySettings
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap import research_execution as module
from pib.core.pdf import PdfPageProvenance
from pib.core.research import SourceObservation
from pib.tools.models import ToolPolicy, ToolResponse
from pib.tools.research import InspectRequest
from tests.pdf_support import pdf_bytes
from tests.presentation_support import run
from tests.unit.test_final_brief import ScriptedModel
from tests.unit.test_final_brief import fixture as composition_fixture
from tests.unit.test_pdf_inspection import request, source
from tests.unit.test_public_source_acquisition import NOW, prepared
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_source_tools import source_grant


def test_optional_pdf_admission_does_not_change_legacy_envelope(monkeypatch):
    _, launch, *_ = fixture(monkeypatch)
    for enabled in (False, True):
        start = launch.start.model_copy(
            update={
                "input": {
                    **launch.start.input,
                    "research_capabilities": research_capability_snapshot(pdf_inspection=enabled),
                },
                "versions": launch.start.versions.model_copy(
                    update={
                        "capability_versions": {
                            **launch.start.versions.capability_versions,
                            "pdf-inspection": "v0.1",
                        }
                    }
                ),
            }
        )
        assert (component_versions(start).get("pdf-inspection") == "v0.1") == enabled


@pytest.mark.skipif(sys.platform != "linux", reason="Linux bounded PDF worker")
def test_real_research_page_navigation_checkpoint_and_next_model_input(monkeypatch):
    async def exercise():
        execution, launch, _, _, model, sessions, observations = fixture(monkeypatch)
        versions = launch.start.versions.model_copy(
            update={
                "capability_versions": {
                    "pdf-inspection": "v0.1",
                    "research-inspection-feedback": "v0.2",
                }
            }
        )
        launch = launch.model_copy(
            update={"start": launch.start.model_copy(update={"versions": versions})}
        )
        sessions.value = launch
        requests, permits, inputs = [], [], []

        async def generate(req, output_type):
            inputs.append(json.loads(req.input_json))
            model.calls.append(req)
            return SimpleNamespace(
                output={
                    "action": "inspect",
                    "skill": "inspection",
                    "summary": "Inspect an authorized page",
                    "url": "https://source.example/report.pdf",
                    "section": "Page 1" if len(inputs) == 1 else "Page 2",
                    "offset": 100 if len(inputs) == 1 else 0,
                }
            )

        model.generate = generate
        execution.tools.policy = lambda _: ToolPolicy(max_cost_usd=0, timeout_seconds=30)

        class Tool:
            def __init__(self, **kwargs):
                pass

            async def execute(self, req):
                requests.append(req)
                result = await source(pdf_bytes()).inspect(
                    InspectRequest.model_validate(req.arguments), req.operation_ref
                )
                return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)

        monkeypatch.setattr(module, "RuntimeTool", Tool)

        async def store(*args):
            sessions.sources = (*sessions.sources, args[-2])
            permits.append(args[-1])

        sessions.store_source = store
        record = await runtime_record(execution, launch, observations)
        for _ in range(2):
            step = await execution.step(record)
            record = type(record).model_validate_json(
                record.model_copy(update={"working_state": step.working_state}).model_dump_json()
            )
        assert len(requests) == len(model.calls) == 2
        assert all(r.arguments["pdf_version"] == "v0.1" for r in requests)
        assert [p.pdf.page_number for p in permits] == [1, 2]
        assert all(
            "continuation_offset" not in w for w in record.working_state["inspection_windows"]
        )
        assert "pdf" not in inputs[1]["inspection_windows"][0]
        assert all(w["pdf"] for w in record.working_state["inspection_windows"])
        assert inputs[1]["observations"][-1]["pdf"]["text_offset"] == 100
        assert "SAME Page N" in model.calls[1].instructions
        assert "PDF inspection v0.1" not in model.calls[0].instructions

    run(exercise())


@pytest.mark.parametrize("change", ["disable", "expiry", "revoke"])
def test_permission_changes_during_parsing_release_no_pdf_content(monkeypatch, change):
    async def exercise():
        body = pdf_bytes()

        def page(req):
            return (
                httpx.Response(404)
                if req.url.path == "/robots.txt"
                else httpx.Response(200, headers={"content-type": "application/pdf"}, content=body)
            )

        provider, controls, grants, _ = prepared(handler=page)
        if change == "revoke":
            grants.append(
                source_grant("unlisted.example").model_copy(
                    update={
                        "expires_at": NOW + timedelta(days=1),
                        "retention_until": NOW + timedelta(days=1),
                    }
                )
            )

        async def parsed(*args):
            result = extract_page(body, 1, 0, 6000)
            if change == "disable":
                controls.current.return_value = CapabilitySettings()
            elif change == "expiry":
                provider.clock = lambda: NOW + timedelta(days=3)
            else:
                grants[0] = grants[0].model_copy(update={"allow_retain": False})
            return result["text"], PdfPageProvenance(
                document_sha256=hashlib.sha256(body).hexdigest(),
                **{k: v for k, v in result.items() if k != "text"},
            )

        monkeypatch.setattr(http, "inspect_pdf", parsed)
        result = await provider.inspect(
            request().model_copy(update={"url": "https://unlisted.example/report.pdf"}),
            "pdf:revoked",
        )
        assert result.status == "DENIED" and result.pdf is None and result.observation is None
        assert not result.sections and not result.source_lineage

    run(exercise())


def pdf_brief_input():
    input, content = composition_fixture()
    observation = input.observations[0]
    body = pdf_bytes(pages=[(observation.excerpt,)])
    parsed = extract_page(body, 1, 0, 6000)
    assert parsed["text"] == observation.excerpt
    metadata = PdfPageProvenance(
        document_sha256=hashlib.sha256(body).hexdigest(),
        **{k: v for k, v in parsed.items() if k != "text"},
    )
    pdf_observation = SourceObservation.model_validate(
        {
            **observation.model_dump(mode="json"),
            "pdf": metadata.model_dump(mode="json"),
            "content_sha256": hashlib.sha256(observation.excerpt.encode()).hexdigest(),
        }
    )
    return input.model_copy(
        update={"observations": (pdf_observation, *input.observations[1:])}
    ), content


@pytest.mark.parametrize("reject", [False, True])
def test_pdf_limits_reach_composer_fidelity_and_veto_remains_binding(reject):
    input, content = pdf_brief_input()
    review = {
        "verdict": "REJECT" if reject else "ACCEPT",
        "summary": "Controlled fidelity",
        "objections": (
            [
                {
                    "severity": "MATERIAL",
                    "category": "CITATION",
                    "message": "Page support does not establish table relationships",
                    "context_refs": [input.observations[0].observation_ref],
                }
            ]
            if reject
            else []
        ),
    }
    model = ScriptedModel([content.model_dump(mode="json"), review])
    result = run(
        BriefComposer(model, max_attempts=1).compose(
            input, operation_ref="pdf:compose", now=lambda: input.outcome.evaluated_at
        )
    )
    assert result.disposition == ("WITHHELD" if reject else "PUBLISHED")
    assert len(model.requests) == 2
    for req in model.requests:
        assert "PDF evidence v0.1" in req.instructions
        assert req.prompt_version.endswith("-pdf-evidence-v0.1")
        context = json.loads(req.input_json)
        assert context["approved_research"]["observations"][0]["pdf"]["limitations"]


def test_unavailable_observation_cannot_have_pdf_provenance_and_context_is_scoped():
    input, _ = pdf_brief_input()
    pdf_observation = input.observations[0]
    with pytest.raises(ValidationError):
        SourceObservation.model_validate(
            {
                **pdf_observation.model_dump(mode="json"),
                "retrieval_status": "UNAVAILABLE",
                "excerpt": None,
                "content_sha256": None,
            }
        )
    selection = SimpleNamespace(selected_refs=())
    assert not pdf_source_context(input, selection)
    assert pdf_source_context(input)["pdf_source_extraction"]


def test_independent_research_review_receives_page_provenance_and_limits():
    from pib.agents.research.agent import ResearchReviewer
    from tests.unit.test_research_review import proposal_fixture

    input, _ = pdf_brief_input()
    intent, proposal, _ = proposal_fixture()
    model = ScriptedModel([{"verdict": "ACCEPT", "summary": "Controlled boundary check"}])
    run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            input.observations,
            operation_ref="pdf:independent-review",
            assessed_at=proposal.outcome.evaluated_at,
        )
    )
    assert len(model.requests) == 1
    request = model.requests[0]
    assert "PDF evidence v0.1" in request.instructions
    assert json.loads(request.input_json)["observations"][0]["pdf"]["page_number"] == 1


@pytest.mark.parametrize("mime", ["text/plain", "text/markdown", "text/html"])
def test_pdf_opt_in_preserves_existing_successful_formats(mime):
    def page(req):
        return (
            httpx.Response(404)
            if req.url.path == "/robots.txt"
            else httpx.Response(
                200,
                headers={"content-type": mime},
                text="<main><h1>Results</h1><p>Rate 7 Hz; only measured at one site.</p></main>"
                if mime == "text/html"
                else "Rate 7 Hz; only measured at one site.",
            )
        )

    from tests.unit.test_research_source_tools import inspector

    old = request(extraction_version="v0.2").model_copy(update={"pdf_version": None})
    before = run(inspector(page).inspect(old, "source:unchanged"))
    after = run(
        inspector(page).inspect(old.model_copy(update={"pdf_version": "v0.1"}), "source:unchanged")
    )
    assert before.model_dump_json() == after.model_dump_json()


def test_pdf_provenance_projection_is_lossless_bounded_and_checks_reference_match():
    from pib.agents.research.agent import research_input_json, research_investigation_binding
    from pib.agents.research.models import ResearchInspectionWindow
    from pib.bootstrap.research_execution import model_inspection_windows
    from pib.core.errors import PortError
    from tests.unit.test_research_agent import context

    input, _ = pdf_brief_input()
    original = input.observations[0]
    observations = tuple(
        original.model_copy(update={"observation_ref": f"pdf:observation:{i}"}) for i in range(40)
    )
    windows = tuple(
        ResearchInspectionWindow(
            observation_ref=o.observation_ref,
            pdf=o.pdf,
            extraction_version="pdf-text-v0.1",
            offset=0,
            total_characters=o.pdf.page_characters,
            sections=("Page 1",),
            source_type="application/pdf",
            truncated=False,
        )
        for o in observations
    )
    compact = model_inspection_windows(windows, observations)
    assert all(w.pdf is None for w in compact) and all(w.pdf is not None for w in windows)
    assert model_inspection_windows(windows, ()) == windows
    with pytest.raises(PortError, match="RESEARCH_PDF_CONTEXT_MISMATCH"):
        model_inspection_windows(
            windows,
            (
                original.model_copy(
                    update={"observation_ref": observations[0].observation_ref, "pdf": None}
                ),
            ),
        )
    raw = context(
        observations=observations, inspection_windows=windows, pdf_inspection_version="v0.1"
    )
    projected = raw.model_copy(update={"inspection_windows": compact})
    baseline = projected.model_copy(
        update={
            "pdf_inspection_version": None,
            "observations": tuple(o.model_copy(update={"pdf": None}) for o in observations),
            "inspection_windows": tuple(
                w.model_copy(update={"extraction_version": None}) for w in compact
            ),
        }
    )
    before = len(research_input_json(raw).encode())
    after = len(research_input_json(projected).encode())
    base = len(research_input_json(baseline).encode())
    assert after < before and after - base < 20_000
    assert all(o.pdf == original.pdf for o in projected.observations)
    review_body, _ = research_investigation_binding(projected)
    assert (
        review_body["inspection_windows"]
        == json.loads(research_input_json(projected))["inspection_windows"]
    )
    print(
        {
            "pdf_pages": 40,
            "baseline_input_bytes": base,
            "raw_input_bytes": before,
            "model_input_bytes": after,
            "pdf_metadata_delta": after - base,
            "duplicate_bytes_avoided": before - after,
        }
    )
