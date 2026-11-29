"""Agent-directed find-in-page: the model chooses a phrase, code only locates it (v0.1)."""

import asyncio
import json
import sys

import httpx
import pytest
from pydantic import ValidationError

from pib.agents.research.inspection_denials import DENIAL_GUARD, DENIAL_GUARD_VERSION
from pib.agents.research.inspection_find import (
    INSPECTION_FIND_SUFFIX,
    DirectoryFindGuardedResearchDecision,
    FindGuardedResearchDecision,
    decision_find,
)
from pib.agents.research.inspection_retry import FAILED_INSPECTIONS, record_inspection_outcome
from pib.agents.research.models import (
    DirectoryResearchDecision,
    GapResearchDecision,
    ResearchDecision,
    ResearchInput,
)
from pib.application.research_capabilities import component_versions
from pib.core.errors import PortError
from pib.tools.inspection_find import (
    FIND_LEAD_CHARACTERS,
    FIND_NOT_APPLIED_TO_PDF,
    INSPECTION_FIND,
    INSPECTION_FIND_ENV,
    INSPECTION_FIND_VERSION,
    find_phrase,
)
from pib.tools.research import InspectRequest, ScopedInspectRequest, SourceToolStatus
from tests.unit import test_research_inspection_denials as denials_harness
from tests.unit.test_research_access_challenge import start_with
from tests.unit.test_research_source_tools import inspector

URL = "https://source.example/backgrounder"
# Shaped like the 28 November P3 PIB backgrounder: the needed passage is far past
# the first 6,000-character window and the page has too few headings to jump to it.
FILLER = "India recorded strong growth with low inflation across sectors this year. " * 260
PASSAGE = "The Monetary Policy Committee reduced the policy Repo   Rate by 25 basis points."
LONG_PAGE = (
    "<title>Year-end review</title><h1>2025: A Defining Year</h1><p>"
    + FILLER
    + PASSAGE
    + "</p><p>"
    + FILLER
    + "Repo rate transmission continued.</p>"
)


def long_site(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nAllow: /\n")
    return httpx.Response(200, headers={"content-type": "text/html"}, text=LONG_PAGE)


def scoped(**changes) -> ScopedInspectRequest:
    return ScopedInspectRequest(url=URL, denial_scope_version="v0.1", **changes)


def read(request: InspectRequest):
    return asyncio.run(inspector(long_site).inspect(request, "op-find"))


def test_matcher_is_literal_case_insensitive_and_whitespace_tolerant():
    text = "alpha Repo\n  rate beta repo rate gamma corporate"
    assert find_phrase(text, "repo rate", 0, 10) == (6, 23)
    assert find_phrase(text, "REPO RATE", 7, 10) == (23,)
    assert find_phrase(text, "repo rate", 0, 1) == (6,)
    assert find_phrase(text, "missing", 0, 10) == ()
    # Literal, like Ctrl-F: no stemming, no ranking, regex metacharacters are plain text.
    assert find_phrase("rate (bps) 25", "(bps)", 0, 10) == (5,)


def test_default_window_misses_the_passage_and_find_reaches_it():
    baseline = read(scoped())
    assert baseline.status == SourceToolStatus.OK
    assert baseline.observation is not None
    assert "Repo" not in baseline.observation.excerpt

    found = read(scoped(find_version="v0.1", find="repo rate"))
    assert found.status == SourceToolStatus.OK and found.observation is not None
    excerpt = found.observation.excerpt
    # Extraction collapses whitespace; the match itself tolerated "Repo   Rate".
    assert " ".join(PASSAGE.split()) in excerpt
    assert found.total_characters is not None and found.text_offset is not None
    assert found.text_offset > 6000
    # The window starts a bounded lead before the match, and stays the ordinary size.
    assert excerpt.index("Repo Rate") == FIND_LEAD_CHARACTERS
    assert len(excerpt) <= 6000
    assert found.reason.startswith('Phrase "repo rate" found at character ')
    # The later match beyond this window is reported as a plain offset to continue from.
    later = int(found.reason.split("further matches start at characters ")[1].split(".")[0])
    next_read = read(scoped(find_version="v0.1", find="repo rate", offset=later))
    assert next_read.observation is not None
    assert "Repo rate transmission continued." in next_read.observation.excerpt


def test_missing_phrase_admits_no_evidence_and_earns_no_retry_credit():
    missing = read(scoped(find_version="v0.1", find="cash reserve ratio", feedback_version="v0.2"))
    assert missing.status == SourceToolStatus.UNAVAILABLE
    assert missing.observation is None
    assert missing.failure_category == "SECTION_UNAVAILABLE"
    assert missing.reason.startswith('Phrase "cash reserve ratio" not found from character 0 of ')
    state: dict[str, object] = {}
    record_inspection_outcome(state, missing.status, missing.failure_category)
    assert FAILED_INSPECTIONS not in state
    # A source failure still earns credit.
    record_inspection_outcome(state, SourceToolStatus.UNAVAILABLE, "TRANSPORT_UNAVAILABLE")
    assert state[FAILED_INSPECTIONS] == 1


def test_secret_like_phrase_is_not_echoed():
    result = read(scoped(find_version="v0.1", find="card 4111 1111 1111 1111"))
    assert result.status == SourceToolStatus.UNAVAILABLE
    assert "4111" not in result.reason
    assert result.reason.startswith("Requested phrase not found")


@pytest.mark.skipif(sys.platform != "linux", reason="Linux resource-contained PDF worker")
def test_find_is_not_applied_to_pdf_pages():
    from tests.pdf_support import pdf_bytes
    from tests.unit.test_pdf_inspection import source

    request = ScopedInspectRequest(
        url="https://source.example/report.pdf",
        pdf_version="v0.1",
        feedback_version="v0.2",
        denial_scope_version="v0.1",
    )
    body = pdf_bytes()
    plain = asyncio.run(source(body).inspect(request, "pdf:find"))
    found = asyncio.run(
        source(body).inspect(
            request.model_copy(update={"find_version": "v0.1", "find": "absent phrase"}),
            "pdf:find",
        )
    )
    # The ordinary page window is read, and the reason tells the agent find was not used.
    assert found.status == SourceToolStatus.OK and found.observation is not None
    assert plain.observation is not None
    assert found.observation.excerpt == plain.observation.excerpt
    assert found.reason == FIND_NOT_APPLIED_TO_PDF


def test_tool_arguments_require_phrase_and_version_together():
    with pytest.raises(ValidationError):
        scoped(find="repo rate")
    with pytest.raises(ValidationError):
        scoped(find_version="v0.1")
    with pytest.raises(ValidationError):
        scoped(find_version="v0.1", find="x")
    plain = scoped().model_dump(mode="json")
    assert "find" not in plain and "find_version" not in plain


def test_locked_agent_schemas_are_untouched():
    for model in (InspectRequest, ResearchDecision, DirectoryResearchDecision, GapResearchDecision):
        assert "find" not in model.model_json_schema()["properties"]
    assert '"find"' not in json.dumps(ResearchInput.model_json_schema())
    assert "find" in FindGuardedResearchDecision.model_json_schema()["properties"]
    assert "find" in DirectoryFindGuardedResearchDecision.model_json_schema()["properties"]


def test_find_is_only_valid_on_inspection():
    base = {"skill": "inspection", "summary": "Read"}
    decision = FindGuardedResearchDecision(action="inspect", url=URL, find="repo rate", **base)
    assert decision_find(decision) == "repo rate"
    assert decision_find(ResearchDecision(action="inspect", url=URL, **base)) is None
    with pytest.raises(ValidationError, match="Only inspection may request find"):
        FindGuardedResearchDecision(action="search", query="q", find="repo rate", **base)


def test_pin_requires_the_denial_guard_and_the_exact_version():
    effective = component_versions(start_with({INSPECTION_FIND: INSPECTION_FIND_VERSION}))
    assert effective[INSPECTION_FIND] == INSPECTION_FIND_VERSION
    assert INSPECTION_FIND not in component_versions(start_with({}))
    for start in (
        start_with({INSPECTION_FIND: "v0.2"}),
        start_with({}, {INSPECTION_FIND: INSPECTION_FIND_VERSION}),
        start_with({INSPECTION_FIND: INSPECTION_FIND_VERSION, DENIAL_GUARD: None}),
    ):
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
    monkeypatch.delenv(INSPECTION_FIND_ENV, raising=False)
    baseline = configured_research_capabilities(config)["versions"]
    assert isinstance(baseline, dict) and INSPECTION_FIND not in baseline
    monkeypatch.setenv(INSPECTION_FIND_ENV, "1")
    pinned = configured_research_capabilities(config)["versions"]
    assert pinned == {**baseline, INSPECTION_FIND: INSPECTION_FIND_VERSION}
    assert pinned[DENIAL_GUARD] == DENIAL_GUARD_VERSION
    monkeypatch.delenv("PIB_ACADEMIC_DEMO")
    with pytest.raises(ValueError, match="localhost Academic Demo"):
        configured_research_capabilities(config)


def with_find(original):
    def snapshot(**kwargs):
        value = original(**kwargs)
        value["versions"][INSPECTION_FIND] = INSPECTION_FIND_VERSION
        return value

    return snapshot


def test_runtime_carries_the_phrase_and_a_miss_does_not_block_a_plain_read(monkeypatch):
    monkeypatch.setattr(
        denials_harness,
        "research_capability_snapshot",
        with_find(denials_harness.research_capability_snapshot),
    )
    inspect = denials_harness.inspect
    target = denials_harness.TARGET

    async def exercise():
        record, step, state, _ = await denials_harness.investigation(
            monkeypatch,
            [
                denials_harness.SEARCH,
                inspect(find="repo rate"),
                inspect(),
                inspect(find="measured result"),
            ],
        )
        for _ in range(4):
            record = await step(record)
        decisions = list(state.model_inputs.values())
        assert all(INSPECTION_FIND_SUFFIX in d.prompt_version for d in decisions)
        assert all(d.output_schema_version.endswith(INSPECTION_FIND_SUFFIX) for d in decisions)
        assert "Inspection find v0.1" in decisions[0].instructions
        reads = [r for r in state.requests if r.tool_name == "research.inspect"]
        assert [r.arguments.get("find") for r in reads] == [
            "repo rate",
            None,
            "measured result",
        ]
        assert all(str(r.arguments["url"]) == target for r in reads)
        assert reads[0].arguments["find_version"] == "v0.1"
        assert "find_version" not in reads[1].arguments
        # The miss was its own request: the plain read of the same URL still dispatched.
        assert state.response_statuses == ["UNAVAILABLE", "OK", "OK"]
        history = record.working_state["history"]
        assert "not found" in history[1]["summary"]
        assert 'Phrase "measured result" found at character' in history[3]["summary"]
        # Locked agent-visible request feedback never carries the tool-only phrase.
        assert "find" not in json.dumps(history[1].get("inspection", {}).get("request", {}))

    asyncio.run(exercise())
