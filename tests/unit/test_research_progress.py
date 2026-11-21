"""Owner-visible Research progress: allow-listed steps, no payloads, redacted wording."""

from types import SimpleNamespace

from pib.application.services.research import progress_projection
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
