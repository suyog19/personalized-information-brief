"""Owner-visible Research progress: allow-listed steps, no payloads, redacted wording."""

from types import SimpleNamespace

import pytest

from pib.application.capabilities import CapabilitySettings
from pib.application.services.research import progress_projection, review_report_projection
from pib.memory.source_passages import WITHHELD_PASSAGE
from pib.persistence.research_execution import SourcePermit
from tests.presentation_support import OWNER, run
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_research_review import proposal_fixture, review_fixture

RUN = "res_0123456789abcdef0123456789abcdef"


def model_completion(operation: str, latency: object = 812) -> dict[str, object]:
    return {
        "kind": "operation.completed",
        "actor": "model",
        "summary": "Durable operation succeeded.",
        "occurred_at": "2026-11-21T07:10:21Z",
        "data": {
            "operation_ref": f"{RUN}:research-action:2:{operation}",
            "prompt_version": "private-prompt-version",
            "usage": {"latency_ms": latency, "cost_usd": 0.01},
        },
    }


def test_projection_keeps_allow_listed_steps_and_display_fields_only() -> None:
    events = [
        {"kind": "action.started", "actor": "runtime", "summary": "admitted"},
        {"kind": "execution.allowance", "actor": "runtime", "summary": "allowance"},
        {
            "kind": "research.search",
            "actor": "tool",
            "summary": "received 7, kept 7",
            "occurred_at": "2026-11-21T07:09:03Z",
            "event_ref": "private-ref",
            "data": {"query": "private query", "cost_usd": 0.007},
        },
        {"kind": "operation.completed", "actor": "tool", "data": {"operation_ref": "tool:x"}},
        model_completion("decide"),
        model_completion("propose"),
        model_completion("review"),
        model_completion("brief:compose:0"),
        model_completion("brief:fidelity:12", latency=True),
        model_completion("brief:compose:x"),
        {"kind": "brief.publication.completed", "actor": "publication", "summary": "published"},
        {"kind": "future.internal.step", "summary": "not exposed"},
        "not-an-event",
    ]
    assert progress_projection(events) == [
        {
            "kind": "research.search",
            "actor": "tool",
            "summary": "received 7, kept 7",
            "occurred_at": "2026-11-21T07:09:03Z",
        },
        {
            "kind": "operation.completed",
            "operation": "propose",
            "occurred_at": "2026-11-21T07:10:21Z",
            "latency_ms": 812,
        },
        {
            "kind": "operation.completed",
            "operation": "review",
            "occurred_at": "2026-11-21T07:10:21Z",
            "latency_ms": 812,
        },
        {
            "kind": "operation.completed",
            "operation": "brief:compose:0",
            "occurred_at": "2026-11-21T07:10:21Z",
            "latency_ms": 812,
        },
        {
            "kind": "operation.completed",
            "operation": "brief:fidelity:12",
            "occurred_at": "2026-11-21T07:10:21Z",
        },
        {"kind": "brief.publication.completed", "actor": "publication", "summary": "published"},
    ]
    assert progress_projection(None) == []


def test_owner_read_includes_progress_and_redacts_restricted_source_wording() -> None:
    async def exercise() -> None:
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
        review = review_fixture(intent, proposal, observations)
        sessions.result = SimpleNamespace(proposal=proposal, review=review, disposition="SUPPORTED")
        copied = observations[0].excerpt

        async def events(principal: object, run_ref: str) -> tuple[dict[str, object], ...]:
            return (
                {"kind": "research.decision", "actor": "researcher", "summary": copied},
                {"kind": "research.inspect", "actor": "tool", "summary": "Page read"},
            )

        sessions.events = events
        run_ref = sessions.value.admission.run_ref
        ordinary = await service.read(OWNER, record.id, run_ref)
        assert ordinary["events"] == []
        assert ordinary["progress"] == [
            {"kind": "research.decision", "actor": "researcher", "summary": WITHHELD_PASSAGE},
            {"kind": "research.inspect", "actor": "tool", "summary": "Page read"},
        ]
        diagnostic = await service.read(OWNER, record.id, run_ref, diagnostics=True)
        assert "progress" not in diagnostic and diagnostic["events"]

    run(exercise())


@pytest.mark.parametrize(("demo", "admitted"), [(False, True), (True, False), (True, True)])
def test_review_report_uses_the_demo_mode_pinned_at_admission(tmp_path, demo, admitted) -> None:
    async def exercise() -> None:
        service, record, _, _, sessions, _, _, rights = service_fixture()
        service.demo_source_root = tmp_path if demo else None
        settings = admitted

        async def current():
            return CapabilitySettings(continue_after_review_rejection=settings)

        async def events(principal, run_ref):
            return (
                {
                    "kind": "evaluation.completed",
                    "data": {
                        "verdict": "REJECT",
                        "disposition": "WITHHELD",
                        "issues": [{"severity": "MATERIAL", "summary": "private objection"}],
                    },
                },
                {"kind": "research.correction.admission", "data": {"reason": "PROGRAMME_HEADROOM"}},
            )

        service.capabilities = SimpleNamespace(current=current)
        sessions.events = events
        view = await service.start(OWNER, record.id, record.edit_token)
        pinned = sessions.value.start.input["admin_capabilities"]
        assert bool(pinned.get("continue_after_review_rejection")) == (demo and admitted)
        assert "review_report" not in view
        settings = not settings
        sessions.runtime.snapshot.status = "COMPLETED"
        view = await service.read(OWNER, record.id, view["run_id"])
        if demo and admitted:
            assert view["review_report"][0] == {
                "checkpoint": "Research Review",
                "verdict": "REJECT",
                "withheld": True,
                "findings": ["MATERIAL"],
                "correction": "UNAVAILABLE",
            }
        else:
            assert "review_report" not in view
        rights.denied = True
        assert "review_report" not in await service.read(OWNER, record.id, view["run_id"])

    run(exercise())


@pytest.mark.parametrize(
    ("case", "visible"),
    [
        ("rejected", True),
        ("flag off", False),
        ("outside demo", False),
        ("restricted passage", False),
        ("sensitive data", False),
        ("source veto", False),
        ("published after correction", False),
        ("no final candidate", False),
    ],
)
def test_owner_read_releases_only_the_eligible_withheld_draft(tmp_path, case, visible) -> None:
    async def exercise() -> None:
        service, record, _, _, sessions, _, _, rights = service_fixture()
        service.demo_source_root = None if case == "outside demo" else tmp_path

        async def current():
            return CapabilitySettings(continue_after_review_rejection=case != "flag off")

        service.capabilities = SimpleNamespace(current=current)
        await service.start(OWNER, record.id, record.edit_token)
        intent, proposal, observations = proposal_fixture()
        sessions.runtime.snapshot.status = "COMPLETED"
        sessions.sources = observations
        sessions.result = SimpleNamespace(
            proposal=proposal,
            review=review_fixture(intent, proposal, observations),
            disposition="SUPPORTED",
        )
        text = {
            "restricted passage": observations[0].excerpt,
            "sensitive data": "The card number is 4111 1111 1111 1111.",
        }.get(case, "Candidate summary.")
        rejected = {
            "content": {
                "title": "Candidate title",
                "summary": {"text": text, "finding_refs": []},
                "findings": [],
            },
            "fidelity": {
                "verdict": "REJECT",
                "objections": [{"severity": "MATERIAL", "category": "PRESENTATION"}],
            },
            "withholding_reason": "Internal review prose",
        }
        published = case == "published after correction"
        disposition = "PUBLISHED" if published else "WITHHELD"
        attempts = [rejected]
        if published:
            attempts.append({"fidelity": {"verdict": "ACCEPT", "objections": []}})
        if case == "no final candidate":
            attempts.append({"content": None, "fidelity": None})

        async def composition(principal, run_ref):
            return {
                "disposition": disposition,
                "attempts": attempts,
                "application_veto": (
                    "source-passage-release-v0.1" if case == "source veto" else None
                ),
            }

        async def events(principal, run_ref):
            return (
                {
                    "kind": "brief.publication.completed",
                    "data": {"disposition": disposition, "reason": "Fixture decision."},
                },
            )

        service.final_briefs = SimpleNamespace(composition=composition)
        sessions.events = events
        run_ref = sessions.value.admission.run_ref
        view = await service.read(OWNER, record.id, run_ref)
        assert view["publication"]["disposition"] == disposition
        assert ("withheld_draft" in view) is visible
        if visible:
            assert view["withheld_draft"] == {
                "title": "Candidate title",
                "summary": "Candidate summary.",
                "findings": [],
                "explanation": [],
                "uncertainties": [],
                "limitations": [],
                "unresolved_requirements": [],
            }
            assert "composition" not in view
            assert "Internal review prose" not in str(view)
            rights.denied = True
            assert "withheld_draft" not in await service.read(OWNER, record.id, run_ref)

    run(exercise())


def test_review_report_preserves_corrections_and_the_separate_release_decision() -> None:
    events = (
        {"kind": "evaluation.completed", "data": {"verdict": "REJECT", "disposition": "WITHHELD"}},
        {"kind": "evaluation.completed", "data": {"verdict": "QUALIFY"}},
        {"kind": "attention.correction.requested", "data": {"categories": ["OMISSION"]}},
        {"kind": "brief.publication.completed", "data": {"disposition": "WITHHELD"}},
    )
    report = review_report_projection(
        {"publication": {"disposition": "WITHHELD"}},
        events,
        {
            "attempts": [
                {"fidelity": {"verdict": "REJECT", "objections": []}},
                {"fidelity": {"verdict": "ACCEPT", "objections": []}},
            ]
        },
        attention_enabled=True,
        composition_enabled=True,
        attention_findings=[],
    )
    assert [row["verdict"] for row in report] == [
        "REJECT",
        "QUALIFY",
        "WITHHELD",
        "ACCEPT",
        "REJECT",
        "ACCEPT",
        "WITHHELD",
    ]
    assert report[2]["findings"] == ["OMISSION"]
    assert report[2]["correction"] == "REQUESTED"
