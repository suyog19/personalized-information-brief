"""DB enablement/model selection only; provider calls use a synthetic method."""

import asyncio

import pytest
from pydantic import BaseModel

from pib.adapters.model.provider_control import DatabaseControlledOpenAI
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.core.errors import ErrorCategory, PortError
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.policy import fail


class Output(BaseModel):
    answer: str


def request():
    return ModelRequest(
        operation_ref="synthetic-operation",
        instructions="fixture",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=100,
    )


class Controls:
    def __init__(self, enabled=True, model="gpt-6-sol"):
        self.row = {"enabled": enabled, "model_id": model, "budget_usd": 0}
        self.checks = []

    async def current(self, provider):
        return dict(self.row)

    async def active(self):
        return {**self.row, "provider": "openai", "version": 0, "selection_version": 0}

    async def require_active(self, row):
        await self.require_enabled(row["provider"], model_id=row["model_id"])

    async def require_enabled(self, provider, *, model_id):
        self.checks.append((provider, model_id))
        if not self.row["enabled"] or self.row["model_id"] != model_id:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "PROVIDER_REVOKED")


@pytest.mark.parametrize(
    "enabled,model", [(False, "gpt-6-sol"), (True, None), (True, "unsupported")]
)
def test_disabled_or_unselected_provider_cannot_dispatch(monkeypatch, enabled, model):
    async def unexpected(*args):
        raise AssertionError("No provider dispatch permitted")

    monkeypatch.setattr(ScopedOpenAIModel, "generate", unexpected)
    with pytest.raises(PortError):
        asyncio.run(DatabaseControlledOpenAI(Controls(enabled, model)).generate(request(), Output))


def test_enabled_provider_uses_selected_model_and_does_not_enforce_stored_budget(monkeypatch):
    calls = []

    async def generate(self, request, output_type):
        calls.append((self.model, self.api_key))
        return ModelResponse(
            output={"answer": "fixture"},
            provider="openai",
            model=self.model,
            usage=ModelUsage(input_tokens=1, output_tokens=1),
        )

    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-not-a-real-credential")
    monkeypatch.setattr(ScopedOpenAIModel, "generate", generate)
    controls = Controls()
    response = asyncio.run(DatabaseControlledOpenAI(controls).generate(request(), Output))
    assert response.model == "gpt-6-sol"
    assert len(calls) == 1 and controls.checks == [("openai", "gpt-6-sol")]
    # Controls deliberately expose no reserve/settle API; existing finances own those.
    assert not hasattr(controls, "reserve") and not hasattr(controls, "settle")


def test_missing_key_allows_construction_but_prevents_execution(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    provider = DatabaseControlledOpenAI(Controls())
    with pytest.raises(PortError, match="CREDENTIAL_UNAVAILABLE"):
        asyncio.run(provider.generate(request(), Output))


def test_current_change_blocks_next_operation_without_switching_inflight_model(monkeypatch):
    controls = Controls()
    calls = []

    async def generate(self, request, output_type):
        calls.append(self.model)
        controls.row["model_id"] = None
        return ModelResponse(
            output={"answer": "fixture"}, provider="openai", model=self.model, usage=ModelUsage()
        )

    monkeypatch.setenv("OPENAI_API_KEY", "synthetic")
    monkeypatch.setattr(ScopedOpenAIModel, "generate", generate)

    async def scenario():
        provider = DatabaseControlledOpenAI(controls)
        assert (await provider.generate(request(), Output)).model == "gpt-6-sol"
        with pytest.raises(PortError):
            await provider.generate(request(), Output)

    asyncio.run(scenario())
    assert calls == ["gpt-6-sol"]


def test_research_model_pin_does_not_silently_change(monkeypatch):
    with pytest.raises(PortError, match="PINNED_MODEL"):
        asyncio.run(
            DatabaseControlledOpenAI(Controls(), expected_model="retained-model").generate(
                request(),
                Output,
            )
        )
