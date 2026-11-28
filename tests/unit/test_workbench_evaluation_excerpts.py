"""Owner-only evaluation excerpts in the Research Workbench (control paths only)."""

from types import SimpleNamespace

import pytest

import dev
from pib.application.models import ProductError
from pib.application.services.research import EVALUATION_EXCERPTS_VERSION
from pib.memory.source_passages import WITHHELD_PASSAGE
from pib.persistence.research_execution import SourcePermit
from tests.presentation_support import OWNER, run
from tests.unit.test_developer_launcher import installation  # noqa: F401 - pytest fixture
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_research_review import proposal_fixture, review_fixture
from tests.unit.test_research_workbench import setup as workbench_setup


async def restricted_service():
    """A completed run whose sources carry no display grant, with copied wording in events."""
    service, record, _, _, sessions, _, _, _ = service_fixture()
    await service.start(OWNER, record.id, record.edit_token)
    intent, proposal, observations = proposal_fixture()
    sessions.sources = observations
    sessions.source_permits = tuple(
        SourcePermit(
            observation_ref=o.observation_ref,
            rights_ref=o.source_origin_ref or "fixture",
            expires_at=sessions.value.program.expires_at,
            display_excerpt=False,
            offset=0,
            source_type="text",
            truncated=False,
        )
        for o in observations
    )
    sessions.result = SimpleNamespace(
        proposal=proposal,
        review=review_fixture(intent, proposal, observations),
        disposition="SUPPORTED",
    )
    copied = observations[0].excerpt

    async def events(principal: object, run_ref: str) -> tuple[dict[str, object], ...]:
        return ({"kind": "research.decision", "actor": "researcher", "summary": copied},)

    sessions.events = events
    return service, record, sessions, observations


def test_default_diagnostic_read_still_withholds_restricted_excerpts() -> None:
    async def exercise() -> None:
        service, record, sessions, _ = await restricted_service()
        view = await service.read(
            OWNER, record.id, sessions.value.admission.run_ref, diagnostics=True
        )
        assert {o["excerpt"] for o in view["observations"]} == {WITHHELD_PASSAGE}
        assert "evaluation_excerpts" not in view

    run(exercise())


def test_opt_in_restores_only_retained_excerpts_and_marks_the_view() -> None:
    async def exercise() -> None:
        service, record, sessions, observations = await restricted_service()
        view = await service.read(
            OWNER,
            record.id,
            sessions.value.admission.run_ref,
            diagnostics=True,
            evaluation_excerpts=True,
        )
        assert [o["excerpt"] for o in view["observations"]] == [o.excerpt for o in observations]
        assert view["evaluation_excerpts"]["version"] == EVALUATION_EXCERPTS_VERSION
        assert view["evaluation_excerpts"]["released_restricted_excerpts"] == len(observations)
        # Copied source wording elsewhere in the view stays redacted.
        assert view["events"][0]["summary"] == WITHHELD_PASSAGE

    run(exercise())


def test_opt_in_requires_a_diagnostic_read() -> None:
    async def exercise() -> None:
        service, record, sessions, _ = await restricted_service()
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await service.read(
                OWNER, record.id, sessions.value.admission.run_ref, evaluation_excerpts=True
            )

    run(exercise())


@pytest.mark.parametrize("enabled", [False, True])
def test_workbench_requests_excerpts_only_when_enabled(enabled: bool) -> None:
    workbench, tracking, _, _, _ = workbench_setup()
    workbench.evaluation_excerpts = enabled
    calls: list[dict] = []
    ref = "res_" + "7" * 32

    class Research:
        async def read(self, principal, identity, run_ref, **kwargs):
            calls.append(kwargs)
            return {
                "run_id": ref,
                "canonical_ref": tracking.record.canonical_ref,
                "canonical_version": 3,
                "status": "COMPLETED",
            }

    workbench.research = Research()
    run(workbench.read(OWNER, tracking.record.id, tracking.record.edit_token, run_ref=ref))
    expected = {"diagnostics": True, **({"evaluation_excerpts": True} if enabled else {})}
    assert calls == [expected]


def test_launcher_forwards_the_switch_only_with_the_demo_workbench(
    monkeypatch: pytest.MonkeyPatch,
    installation: dict,  # noqa: F811 - pytest fixture
) -> None:
    owners, switch = (
        "PIB_RESEARCH_WORKBENCH_DEV_OWNERS",
        "PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS",
    )
    demo = {**installation, "demo": True, "iam": "simulated_email"}
    monkeypatch.setenv(switch, "1")
    monkeypatch.delenv(owners, raising=False)
    assert switch not in dev.environment(demo)  # No Workbench owner, no excerpts.
    monkeypatch.setenv(owners, "local-demo:" + demo["owner"] + ":" + "a" * 64)
    assert dev.environment(demo)[switch] == "1"
    assert switch not in dev.environment(installation)
    assert switch not in dev.environment({**installation, "iam": "platform"})
    monkeypatch.setenv(switch, "yes")
    assert switch not in dev.environment(demo)
