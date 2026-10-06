"""Candidate model-facing formation output; no identity or canonical receipt."""

from typing import Annotated

from pydantic import Field

from pib.agents.intent_formation.models import (
    ClarifyDecision,
    ContextDecision,
    ContinueDecision,
    StopDecision,
    WorkingIntent,
)
from pib.core.types import Contract


class FormationResponse(Contract):
    working_intent: WorkingIntent
    decision: Annotated[
        ContinueDecision | ContextDecision | ClarifyDecision | StopDecision,
        Field(discriminator="action"),
    ]
