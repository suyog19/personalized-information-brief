from collections.abc import Callable
from dataclasses import dataclass

from pib.agents.intent_formation.ports import IntentFormationPort
from pib.bootstrap.settings import Settings
from pib.identity.ports import AuthorizationPort
from pib.memory.ports import MemoryPort
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.persistence.ports import ConversationRepository
from pib.runtime.ports import AgentRuntimePort


@dataclass(frozen=True)
class AgentDependencies:
    """Model must be Runtime-controlled in durable composition, not a raw SDK client."""

    model: ModelPort
    memory: MemoryPort
    telemetry: TelemetryPort


@dataclass(frozen=True)
class Application:
    agent: IntentFormationPort
    runtime: AgentRuntimePort
    authorization: AuthorizationPort
    conversations: ConversationRepository


def compose(
    settings: Settings,
    *,
    dependencies: AgentDependencies,
    agent_factory: Callable[[Settings, AgentDependencies], IntentFormationPort],
    runtime: AgentRuntimePort,
    authorization: AuthorizationPort,
    conversations: ConversationRepository,
) -> Application:
    """No auto-selected fake adapters; concrete selection is explicit at this root."""
    return Application(
        agent=agent_factory(settings, dependencies),
        runtime=runtime,
        authorization=authorization,
        conversations=conversations,
    )
