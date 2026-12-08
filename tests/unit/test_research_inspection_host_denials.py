"""Host-wide robots refusals mark the host's other candidates as blocked (opt-in v0.1)."""

import asyncio
import json

import httpx
import pytest

from pib.agents.research.inspection_denials import (
    DENIAL_GUARD,
    DENIAL_GUARD_VERSION,
    INSPECTION_HOST_DENIALS_SUFFIX,
    InspectionDenial,
    candidate_denials,
)
from pib.agents.research.models import ResearchCandidate
from pib.application.research_capabilities import component_versions
from pib.core.errors import PortError
from pib.runtime.policy import fingerprint
from pib.tools.host_denials import (
    INSPECTION_HOST_DENIALS,
    INSPECTION_HOST_DENIALS_ENV,
    INSPECTION_HOST_DENIALS_VERSION,
    url_host,
)
from pib.tools.research import InspectRequest, ScopedInspectRequest, SourceToolStatus
from tests.unit import test_research_inspection_denials as harness
from tests.unit.test_research_access_challenge import start_with
from tests.unit.test_research_source_tools import inspector

URL = "https://source.example/article"


def site(robots_status: int, robots_text: str = "", headers: dict[str, str] | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(robots_status, text=robots_text, headers=headers or {})
        return httpx.Response(200, headers={"content-type": "text/html"}, text="<p>Body</p>")

    return handler


def read(handler, *, pinned=True):
    request = ScopedInspectRequest(
        url=URL,
        denial_scope_version="v0.1",
        host_denial_version="v0.1" if pinned else None,
    )
    return asyncio.run(inspector(handler).inspect(request, "op-host"))


@pytest.mark.parametrize(
    "handler",
    [
        site(403),  # bmj.com in the P4 rerun
        site(301, headers={"location": "https://www.source.example/robots.txt"}),  # doi.org
        site(200, "User-agent: *\nCrawl-delay: 1\n"),  # pubmed.ncbi.nlm.nih.gov
    ],
)
def test_whole_host_robots_refusals_report_the_host(handler):
    result = read(handler)
    assert result.status == SourceToolStatus.DENIED
    assert result.denial_scope == "PRE_WINDOW"
    assert result.denied_host == "source.example"
    # Without the version the result is exactly today's.
    assert "denied_host" not in read(handler, pinned=False).model_dump(mode="json")


@pytest.mark.parametrize(
    "handler",
    [
        site(200, "User-agent: *\nDisallow: /article\n"),  # path-specific refusal
        site(503),  # transient: keeps its own bounded recheck
    ],
)
def test_path_specific_and_transient_refusals_stay_specific(handler):
    result = read(handler)
    assert result.status == SourceToolStatus.DENIED
    assert result.denied_host is None


def test_host_matching_is_exact_and_scoped_by_policy():
    assert url_host("https://WWW.BMJ.com/content/1#x") == "www.bmj.com"
    candidates = tuple(
        ResearchCandidate(url=url, title="A lead", eligibility="ELIGIBLE")
        for url in (
            "https://doi.org/10.1/a",
            "https://doi.org/10.1/b",
            "https://www.doi.org/10.1/c",
            "https://pubmed.ncbi.nlm.nih.gov/1/",
        )
    )
    denial = InspectionDenial(
        action_ref="act",
        url_key=fingerprint("https://doi.org/10.1/a"),
        request_key="r",
        policy_key="p",
        scope="PRE_WINDOW",
        host_key=fingerprint("doi.org"),
    )
    projected = candidate_denials(candidates, (denial,), "p", set(), host_denials=True)
    assert [(d.candidate_index, d.scope) for d in projected] == [
        (0, "PRE_WINDOW"),
        (1, "HOST_PRE_WINDOW"),
    ]
    # Without the version, or under another source policy, only the exact URL is denied.
    assert len(candidate_denials(candidates, (denial,), "p", set())) == 1
    assert candidate_denials(candidates, (denial,), "other", set(), host_denials=True) == ()
    # Retained denials without a host key keep their previous shape.
    legacy = denial.model_copy(update={"host_key": None})
    assert "host_key" not in legacy.model_dump(mode="json")


def test_pin_requires_the_denial_guard_and_the_exact_version():
    pin = {INSPECTION_HOST_DENIALS: INSPECTION_HOST_DENIALS_VERSION}
    assert component_versions(start_with(pin))[INSPECTION_HOST_DENIALS] == "v0.1"
    assert INSPECTION_HOST_DENIALS not in component_versions(start_with({}))
    for start in (
        start_with({INSPECTION_HOST_DENIALS: "v0.2"}),
        start_with({}, pin),
        start_with({**pin, DENIAL_GUARD: None}),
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
    monkeypatch.delenv(INSPECTION_HOST_DENIALS_ENV, raising=False)
    baseline = configured_research_capabilities(config)["versions"]
    assert isinstance(baseline, dict) and INSPECTION_HOST_DENIALS not in baseline
    monkeypatch.setenv(INSPECTION_HOST_DENIALS_ENV, "1")
    pinned = configured_research_capabilities(config)["versions"]
    assert pinned == {**baseline, INSPECTION_HOST_DENIALS: INSPECTION_HOST_DENIALS_VERSION}
    assert pinned[DENIAL_GUARD] == DENIAL_GUARD_VERSION
    monkeypatch.delenv("PIB_ACADEMIC_DEMO")
    with pytest.raises(ValueError, match="localhost Academic Demo"):
        configured_research_capabilities(config)


def with_host_denials(original):
    def snapshot(**kwargs):
        value = original(**kwargs)
        value["versions"][INSPECTION_HOST_DENIALS] = INSPECTION_HOST_DENIALS_VERSION
        return value

    return snapshot


@pytest.mark.parametrize("enabled", [True, False])
def test_runtime_declines_other_pages_on_a_refused_host_without_a_call(monkeypatch, enabled):
    if enabled:
        monkeypatch.setattr(
            harness,
            "research_capability_snapshot",
            with_host_denials(harness.research_capability_snapshot),
        )

    async def exercise():
        record, step, state, sessions = await harness.investigation(
            monkeypatch,
            [harness.SEARCH, harness.inspect(), harness.inspect(harness.ALTERNATIVE)],
        )
        # The host's robots.txt redirects on the first read; it would be readable later.
        state.codes = iter((301, 404))
        for _ in range(3):
            record = await step(record)
        decision = list(state.model_inputs.values())[-1]
        projected = json.loads(decision.input_json)["inspection_denials"]
        reads = [r for r in state.requests if r.tool_name == "research.inspect"]
        if enabled:
            # TARGET, ALTERNATIVE and OTHER share one host: all are known blocked.
            assert projected == [
                {"candidate_index": 0, "scope": "PRE_WINDOW", "recheck_available": False},
                {"candidate_index": 1, "scope": "HOST_PRE_WINDOW", "recheck_available": False},
                {"candidate_index": 2, "scope": "HOST_PRE_WINDOW", "recheck_available": False},
            ]
            assert INSPECTION_HOST_DENIALS_SUFFIX in decision.prompt_version
            assert "Inspection host denials v0.1" in decision.instructions
            # The output schema is unchanged by this version.
            assert INSPECTION_HOST_DENIALS_SUFFIX not in decision.output_schema_version
            assert len(reads) == 1
            assert reads[0].arguments["host_denial_version"] == "v0.1"
            decline = sessions.events[-1]
            assert decline.kind == "research.inspection.declined"
            assert decline.data["host_wide"] is True
            assert record.working_state["inspection_denials"][0]["host_key"] == fingerprint(
                "source.example"
            )
        else:
            assert len(projected) == 1
            assert INSPECTION_HOST_DENIALS_SUFFIX not in decision.prompt_version
            assert len(reads) == 2 and "host_denial_version" not in reads[0].arguments
            assert state.response_statuses == ["DENIED", "OK"]

    asyncio.run(exercise())


def test_agent_schema_is_untouched():
    assert "host_denial_version" not in InspectRequest.model_json_schema()["properties"]
