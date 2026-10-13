"""Bounded durable diagnostics cannot reject valid long semantic output."""

from datetime import UTC, datetime

import pytest

from pib.bootstrap.research_execution import timeline_data, timeline_summary
from pib.core.errors import PortError
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.persistence.research_execution import ResearchEvent
from tests.unit.test_research_privacy import HASH


@pytest.mark.parametrize("summary", ["short", "x" * 8000])
@pytest.mark.parametrize("data", [{"gaps": ["gap"]}, {"gaps": ["🧭" * 8000] * 20}])
def test_schema_valid_large_summaries_and_details_have_explicit_bounded_projection(summary, data):
    event = ResearchEvent(
        event_ref="event:1",
        actor="researcher",
        kind="decision",
        occurred_at=datetime.now(UTC),
        summary=timeline_summary(summary),
        data=timeline_data(data),
    )
    assert len(event.model_dump_json().encode()) <= 16384
    if len(summary) > 2000:
        assert event.summary.endswith("[truncated]")
    if len(data["gaps"]) > 1:
        assert event.data["projection_truncated"] is True
        assert len(event.data["record_fingerprint"]) == 64
    else:
        assert event.data == data


def test_private_content_cannot_hide_beyond_projection_boundary():
    with pytest.raises(PortError, match="RESEARCH_EVENT_PRIVACY_DENIED"):
        timeline_data({"gaps": ["x" * 20000, "api_key=secret"]})


def test_reduced_projection_preserves_typed_hash_context_in_text_preview():
    data = timeline_data({"operation_ref": "tool:" + HASH, "z_details": "x" * 15000})
    assert data["projection_truncated"] and data["preview_identities_abbreviated"]
    assert HASH not in data["preview"]
    assert not contains_research_secret_or_payment_data(data)
