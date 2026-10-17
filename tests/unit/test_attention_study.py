"""Unpaid accounting/admission negatives; no real authority or provider dispatch."""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.core.attention import AttentionReview
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from scripts import cluster4_attention_study as study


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


def test_short_context_tariff_bound_denies_without_reserving_or_dispatching(tmp_path, monkeypatch):
    model, provider, _ = configured(tmp_path, monkeypatch)
    before = model.path.read_bytes()
    oversized = request().model_copy(update={"input_json": json.dumps({"text": "x" * 272_000})})
    with pytest.raises(ValueError, match="tariff bound"):
        asyncio.run(model.generate(oversized, AttentionReview))
    assert provider.calls == 0
    assert model.path.read_bytes() == before


@pytest.mark.parametrize(
    "bad_url", ["https://elsewhere.example/", "https://cedar.example/study/other"]
)
def test_longitudinal_fixture_denies_any_unadmitted_source(bad_url):
    from datetime import UTC, datetime, timedelta

    from pib.tools.models import ToolRequest
    from scripts.cluster4_attention_longitudinal import ControlledStudySource

    source = ControlledStudySource(
        None,
        Principal(user_id="synthetic"),
        {"source_url": "https://cedar.example/study/c1"},
        datetime.now(UTC) + timedelta(hours=1),
    )
    with pytest.raises(ValueError, match="not authorized"):
        asyncio.run(
            source.execute(
                ToolRequest(
                    operation_ref="unpaid",
                    tool_name="research.inspect",
                    tool_version="v0.1",
                    arguments={"url": bad_url},
                )
            )
        )


def test_longitudinal_fixture_expiry_blocks_post_call_evidence_reuse():
    from datetime import UTC, datetime, timedelta

    from scripts.cluster4_attention_longitudinal import ControlledStudySource

    sessions = SimpleNamespace(live_record=AsyncMock(), permits=AsyncMock(return_value=[]))
    principal = Principal(user_id="synthetic")
    source = ControlledStudySource(
        sessions, principal, {}, datetime.now(UTC) - timedelta(seconds=1)
    )
    with pytest.raises(ValueError, match="authority unavailable"):
        asyncio.run(source.revalidate_evidence(principal, "unpaid"))
    sessions.live_record.assert_not_called()
