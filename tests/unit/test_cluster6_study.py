"""Offline plan and paid-driver barriers; no network/provider dispatch."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from pib.bootstrap.conversation_budget import ConversationFinancialBinding
from scripts.cluster6_study import execute, plan

ROOT = Path(__file__).resolve().parents[2]


def binding(version="v0.2"):
    return ConversationFinancialBinding.model_validate_json(
        (ROOT / f"docs/implementation/cluster6-study-proposal-{version}.json").read_text()
    )


def test_staged_plan_preserves_aggregate_inclusive_headroom_and_old_proposal_is_not_usable():
    p = plan(binding())
    assert p["maximum_calls"] == 170 and p["maximum_reserved_usd"] == pytest.approx(39.6032)
    assert p["inclusive_ceiling_usd"] == 45 and p["fits_binding"]
    stages = [
        plan(binding(), stage)
        for stage in ("answers", "investigation", "feedback-off", "feedback-on")
    ]
    assert [p["maximum_calls"] for p in stages] == [32, 52, 43, 43]
    assert sum(p["maximum_reserved_usd"] for p in stages) == pytest.approx(39.6032)
    assert not plan(binding("v0.1"))["fits_binding"]


def test_execute_requires_explicit_stage_before_reading_any_credentials_or_network():
    with pytest.raises(ValueError, match="one explicit stage"):
        execute(SimpleNamespace(stage="all"), binding())
    with pytest.raises(ValueError, match="original authorized thread"):
        execute(SimpleNamespace(stage="feedback-off", thread_ref=None), binding())


def test_legacy_financial_binding_omits_unconfigured_new_limits():
    value = binding("v0.1")
    assert "operating_limits" not in value.model_dump(mode="json")
    assert ConversationFinancialBinding.model_validate(value.model_dump()) == value
