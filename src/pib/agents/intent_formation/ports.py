from typing import Protocol

from pib.agents.intent_formation.models import AgentStep, IntentFormationInput


class IntentFormationPort(Protocol):
    """One semantic step; no persistence, retries, authentication or commit."""

    async def step(self, input: IntentFormationInput) -> AgentStep: ...
