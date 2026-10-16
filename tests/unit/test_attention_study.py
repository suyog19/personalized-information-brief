"""Unpaid accounting/admission negatives; no real authority or provider dispatch."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.core.attention import AttentionReview
from pib.core.errors import PortError
from pib.evaluation import attention_study as study
from pib.identity.models import Principal
from pib.model.models import ModelRequest, ModelResponse, ModelUsage


def request(ref="unpaid"):
    return ModelRequest(
        operation_ref=ref,
        instructions="Synthetic",
        input_json="{}",
        prompt_version="test",
        output_schema_version="test",
        max_output_tokens=100,
    )


def configured(tmp_path, monkeypatch, failure=False):
    monkeypatch.setattr(study, "OUTPUT", tmp_path)
    provider = SimpleNamespace(last_response_metadata={}, calls=0)

    async def generate(request, output_type):
        provider.calls += 1
        if failure:
            raise RuntimeError("Synthetic uncertain transport")
        provider.last_response_metadata = {
            "service_tier": "default",
            "usage": {
                "input_tokens": 100,
                "output_tokens": 20,
                "input_tokens_details": {"cached_tokens": 10},
            },
        }
        return ModelResponse(
            output={
                "verdict": "ACCEPT",
                "summary": "Unpaid fixture",
                "checked_refs": [],
                "objections": [],
            },
            provider="openai",
            model="gpt-6-sol",
            usage=ModelUsage(input_tokens=100, output_tokens=20),
        )

    provider.generate = generate
    manifest = {"approval_ref": "unpaid-test-only", "model": "gpt-6-sol"}
    model = study.StudyModel(provider, Principal(user_id="synthetic-test"), None, manifest)
    model.check = AsyncMock()  # This test does not dispatch or claim DEV IAM evidence.
    return model, provider, manifest


def test_cached_usage_is_charged_and_unchanged_operation_cannot_repeat(tmp_path, monkeypatch):
    model, provider, _ = configured(tmp_path, monkeypatch)
    asyncio.run(model.generate(request(), AttentionReview))
    ledger = json.loads(model.path.read_text())
    assert ledger["calls"][0]["charged_usd"] == pytest.approx(0.000382)
    with pytest.raises(FileExistsError):
        asyncio.run(model.generate(request(), AttentionReview))
    assert provider.calls == 1


def test_uncertain_charge_is_retained_and_further_dispatch_is_blocked(tmp_path, monkeypatch):
    model, provider, _ = configured(tmp_path, monkeypatch, failure=True)
    with pytest.raises(RuntimeError):
        asyncio.run(model.generate(request(), AttentionReview))
    before = json.loads(model.path.read_text())
    assert before["calls"][0]["status"] == "AMBIGUOUS_OR_FAILED"
    assert before["calls"][0]["charged_usd"] > 0
    with pytest.raises(PortError):
        asyncio.run(model.generate(request("next"), AttentionReview))
    assert provider.calls == 1 and json.loads(model.path.read_text()) == before


def test_lost_ledger_cannot_be_reinitialized(tmp_path, monkeypatch):
    model, provider, manifest = configured(tmp_path, monkeypatch)
    model.path.unlink()
    with pytest.raises(ValueError, match="no reset"):
        study.StudyModel(provider, model.principal, None, manifest)
    assert provider.calls == 0


def test_total_token_bound_denies_before_provider(tmp_path, monkeypatch):
    model, provider, _ = configured(tmp_path, monkeypatch)
    ledger = json.loads(model.path.read_text())
    ledger["calls"] = [{"output_tokens": 59_950, "input_tokens": 0}]
    model.path.write_text(json.dumps(ledger))
    with pytest.raises(ValueError, match="token allowance"):
        asyncio.run(model.generate(request(), AttentionReview))
    assert provider.calls == 0
