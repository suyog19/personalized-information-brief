"""Product research commands and views; no Runtime controls accepted from clients."""

from typing import Literal

from pydantic import Field

from pib.core.research import Briefing, CanonicalIntentLink
from pib.core.types import Contract, Text


class StartResearch(Contract):
    idempotency_key: Text = Field(max_length=128)
    expected_edit_token: Text = Field(max_length=256)


class ResearchView(Contract):
    id: str
    tracking_id: str
    intent: CanonicalIntentLink
    state: Literal[
        "queued",
        "researching",
        "completed",
        "partial",
        "inconclusive",
        "failed",
        "cancelled",
        "superseded",
        "expired",
    ]
    briefing: Briefing | None = None
    message: str | None = None
    sources: tuple["ResearchSource", ...] = ()


class ResearchSource(Contract):
    id: str
    url: str
    title: str | None = None
