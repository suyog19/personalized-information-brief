import asyncio

import pytest
from pydantic import ValidationError

from pib.bootstrap.composition import AgentDependencies, compose
from pib.bootstrap.settings import Settings
from pib.model.models import ModelRequest, ModelResponse, ModelUsage


def test_settings_only_read_explicit_application_environment():
    settings = Settings.from_environment(
        {"PIB_MODEL": "configured-model", "OPENAI_API_KEY": "secret"}
    )
    assert settings.model == "configured-model"
    assert "secret" not in settings.model_dump_json()
    assert Settings.from_environment({}).model is None
    with pytest.raises(ValidationError):
        Settings.from_environment({"PIB_MODEL": ""})


def test_composition_and_typed_model_boundary_are_executable():
    # This is deterministic plumbing evidence, never semantic-quality evidence.
    class StructuredFixtureModel:
        async def generate(self, request, output_type):
            assert request.output_schema_version == "fixture-v1"
            value = output_type.model_validate({"model": "fixture"})
            return ModelResponse(
                output=value.model_dump(mode="json"),
                provider="fixture",
                model="fixture",
                usage=ModelUsage(),
            )

    model = StructuredFixtureModel()
    response = asyncio.run(
        model.generate(
            ModelRequest(
                operation_ref="operation:1",
                instructions="fixture",
                input_json="{}",
                prompt_version="fixture-v1",
                output_schema_version="fixture-v1",
                max_output_tokens=20,
            ),
            Settings,
        )
    )
    assert response.output["model"] == "fixture"
    sentinel = object()
    dependencies = AgentDependencies(model=model, memory=sentinel, telemetry=sentinel)
    observed = []

    def factory(settings, deps):
        observed.append((settings, deps))
        return sentinel

    settings = Settings()
    application = compose(
        settings,
        dependencies=dependencies,
        agent_factory=factory,
        runtime=sentinel,
        authorization=sentinel,
        conversations=sentinel,
    )
    assert application.agent is sentinel
    assert observed == [(settings, dependencies)]
