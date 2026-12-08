"""Bot-challenge interstitials are failed acquisitions, never evidence (opt-in v0.1)."""

import asyncio

import httpx
import pytest

from pib.agents.research.inspection_denials import DENIAL_GUARD, DENIAL_GUARD_VERSION
from pib.agents.research.inspection_retry import FAILED_INSPECTIONS, record_inspection_outcome
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.core.errors import PortError
from pib.tools.access_challenge import (
    ACCESS_CHALLENGE,
    ACCESS_CHALLENGE_ENV,
    ACCESS_CHALLENGE_REASON,
    ACCESS_CHALLENGE_VERSION,
    looks_like_access_challenge,
)
from pib.tools.research import InspectRequest, ScopedInspectRequest, SourceToolStatus
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_research_source_tools import inspector

# The page an official PDF link actually returned in the 28 November pilot rerun.
GOVERNMENT_CAPTCHA = (
    "This question is for testing whether you are a human visitor and to prevent automated "
    "spam submission. Audio is not supported in your browser. What code is in the image? "
    "submit Your support ID is: 1128561305194284752 ."
)


@pytest.mark.parametrize(
    "text,title",
    [
        (GOVERNMENT_CAPTCHA, None),
        ("Checking your browser before accessing the site. This process is automatic.", None),
        ("Please enable JavaScript and cookies to continue", "Just a moment..."),
        ("Sorry, you have been blocked. Ray ID: 8f2", "Attention Required! | Cloudflare"),
        ("Our systems have detected unusual traffic from your computer network.", None),
        ("Verify you are human by completing the action below.", None),
        ("Please solve this CAPTCHA to request unblock to the website", None),
    ],
)
def test_short_challenge_pages_are_recognised(text, title):
    assert looks_like_access_challenge(text, title)


@pytest.mark.parametrize(
    "text",
    [
        # A real article that discusses CAPTCHAs is long and is evidence about CAPTCHAs.
        "CAPTCHA systems ask users to verify they are human. " + "Research finds accuracy " * 200,
        "The Monetary Policy Committee decided to keep the policy repo rate unchanged at 5.50%.",
        "",
    ],
)
def test_ordinary_pages_are_not_challenges(text):
    assert not looks_like_access_challenge(text, "Monetary Policy Statement")


def captcha_site(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nAllow: /\n")
    # Served as HTML with HTTP 200 although the link ends in .PDF, as observed.
    return httpx.Response(
        200,
        headers={"content-type": "text/html"},
        text=f"<html><body><form><p>{GOVERNMENT_CAPTCHA}</p></form></body></html>",
    )


def test_challenge_page_is_unavailable_only_under_the_pinned_version():
    url = "https://source.example/rdocs/PressRelease/PDFs/PR1633.PDF"
    legacy = asyncio.run(inspector(captcha_site).inspect(InspectRequest(url=url), "op-1"))
    # Without the version, today's behaviour is retained: the challenge text is "OK".
    assert legacy.status == SourceToolStatus.OK and legacy.observation is not None

    pinned = asyncio.run(
        inspector(captcha_site).inspect(
            ScopedInspectRequest(
                url=url,
                denial_scope_version="v0.1",
                challenge_version="v0.1",
                feedback_version="v0.2",
            ),
            "op-2",
        )
    )
    assert pinned.status == SourceToolStatus.UNAVAILABLE
    assert pinned.observation is None
    assert pinned.reason == ACCESS_CHALLENGE_REASON
    assert pinned.failure_category == "UNAVAILABLE"
    # It is a failed read for the retry allowance as well.
    state: dict[str, object] = {}
    record_inspection_outcome(state, pinned.status)
    assert state[FAILED_INSPECTIONS] == 1


def test_a_real_page_is_still_read_under_the_pinned_version():
    def site(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nAllow: /\n")
        return httpx.Response(
            200,
            headers={"content-type": "text/html"},
            text="<title>Policy</title><p>The committee kept the repo rate at 5.50%.</p>",
        )

    result = asyncio.run(
        inspector(site).inspect(
            ScopedInspectRequest(
                url="https://source.example/policy",
                denial_scope_version="v0.1",
                challenge_version="v0.1",
            ),
            "op",
        )
    )
    assert result.status == SourceToolStatus.OK and result.observation is not None


def test_agent_schema_is_untouched_and_absent_version_keeps_receipts_unchanged():
    # The research agent sees InspectRequest; the version lives only on tool arguments.
    assert "challenge_version" not in InspectRequest.model_json_schema()["properties"]
    scoped = ScopedInspectRequest(url="https://source.example/p", denial_scope_version="v0.1")
    assert "challenge_version" not in scoped.model_dump(mode="json")
    pinned = scoped.model_copy(update={"challenge_version": "v0.1"})
    assert pinned.model_dump(mode="json")["challenge_version"] == "v0.1"


def start_with(versions_update, root_update=None):
    _, stored, *_ = service_fixture()
    snapshot = research_capability_snapshot()
    snapshot["versions"][DENIAL_GUARD] = DENIAL_GUARD_VERSION
    snapshot["versions"].update(versions_update)
    root = stored.start.versions
    if root_update:
        root = root.model_copy(
            update={"capability_versions": {**root.capability_versions, **root_update}}
        )
    return stored.start.model_copy(
        update={"versions": root, "input": {"research_capabilities": snapshot}}
    )


def test_pin_is_admitted_only_in_the_snapshot_with_the_exact_version():
    effective = component_versions(start_with({ACCESS_CHALLENGE: ACCESS_CHALLENGE_VERSION}))
    assert effective[ACCESS_CHALLENGE] == ACCESS_CHALLENGE_VERSION
    assert ACCESS_CHALLENGE not in component_versions(start_with({}))
    for start in (
        start_with({ACCESS_CHALLENGE: "v0.2"}),
        start_with({}, {ACCESS_CHALLENGE: ACCESS_CHALLENGE_VERSION}),
        start_with({ACCESS_CHALLENGE: ACCESS_CHALLENGE_VERSION, DENIAL_GUARD: None}),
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
    monkeypatch.delenv(ACCESS_CHALLENGE_ENV, raising=False)
    baseline = configured_research_capabilities(config)["versions"]
    assert isinstance(baseline, dict) and ACCESS_CHALLENGE not in baseline
    monkeypatch.setenv(ACCESS_CHALLENGE_ENV, "1")
    pinned = configured_research_capabilities(config)["versions"]
    assert pinned == {**baseline, ACCESS_CHALLENGE: ACCESS_CHALLENGE_VERSION}
    monkeypatch.delenv("PIB_ACADEMIC_DEMO")
    with pytest.raises(ValueError, match="localhost Academic Demo"):
        configured_research_capabilities(config)
