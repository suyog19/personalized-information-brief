from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
Reference = Text
AgentRunId = Text
NonNegativeInt = Annotated[int, Field(strict=True, ge=0)]
PositiveInt = Annotated[int, Field(strict=True, gt=0)]


class Contract(BaseModel):
    """Closed, assignment-immutable value envelope; validate again at ingress.

    JSON-compatible collections are not deeply immutable. Do not use model_construct
    or unvalidated model_copy updates at a trust or durable-state boundary.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, validate_default=True)


class VersionEnvelope(Contract):
    agent_definition: Text
    agent_contract: Text
    prompt: Text
    schema_version: Text
    semantic_policy: Text
    model_provider: Text
    model: Text
    runtime: Text
    runtime_configuration: Text
    capability_versions: dict[str, Text] = Field(default_factory=dict)
