"""Preservation classification never grants deployment or financial authority."""

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "infra/cloud/pib-dev/handoff_assessment.py"
SPEC = importlib.util.spec_from_file_location("handoff_assessment", SCRIPT)
assert SPEC and SPEC.loader
assessment = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(assessment)


@pytest.fixture
def observation():
    return {
        "version": assessment.VERSION,
        "same_schema": True,
        "financial_runtime_unchanged": True,
        "retained_rollback_verified": True,
        "counts": dict.fromkeys(assessment.COUNTS, 0),
        "witnesses": dict.fromkeys(assessment.WITNESSES, "a" * 64),
        "local_calls": [
            {"status": "COMPLETED", "charged_usd": "0.01", "input_tokens": 5, "output_tokens": 2}
        ],
        "unresolved_operations": [
            {
                "run_id": "synthetic-run",
                "record_run_id": "synthetic-run",
                "operation_ref": "synthetic-operation",
                "receipt_operation_ref": "synthetic-operation",
                "status": "FAILED",
                "run_status": "FAILED",
                "kind": "MODEL",
                "financial_outcome": "UNRESOLVED",
                "phase": "DISPATCH",
                "request_fingerprint": "b" * 64,
                "stored_fingerprint": "b" * 64,
                "reserved_usd": "0.25",
                "reserved_tokens": 100,
                "run_reserved_usd": "0.25",
                "run_reserved_tokens": 100,
                "research_linked": True,
                "research_match_count": 1,
                "research_reserved_usd": "0.25",
                "research_actual_usd": None,
                "research_fingerprint": "b" * 64,
            }
        ],
    }


def test_terminal_obligation_is_preserved_but_snapshot_never_authorizes_handoff(observation):
    before = copy.deepcopy(observation)
    result = assessment.assess(observation)
    assert result["snapshot_preservation_compatible"]
    assert result["deployment_recommendation"] == "HOLD"
    assert result["retained_obligations"][0]["held_usd"] == "0.25"
    assert "synthetic-operation" not in json.dumps(result)
    assert observation == before
    assessment.require_unchanged(before, copy.deepcopy(before))


@pytest.mark.parametrize("key", assessment.COUNTS)
@pytest.mark.parametrize("value", [1, -1, None, False, "0"])
def test_active_pending_or_unproven_work_blocks(observation, key, value):
    observation["counts"][key] = value
    assert key in assessment.assess(observation)["blockers"]
    with pytest.raises(ValueError, match="Unsafe"):
        assessment.require_unchanged(observation, observation)


@pytest.mark.parametrize(
    "key,value",
    [
        ("status", "STARTED"),
        ("status", "DEFERRED"),
        ("status", "UNKNOWN"),
        ("run_status", "RUNNING"),
        ("run_status", "WAITING_FOR_USER"),
        ("run_status", "COMPLETED"),
        ("record_run_id", "another-run"),
        ("receipt_operation_ref", "another-operation"),
        ("stored_fingerprint", "wrong"),
        ("research_fingerprint", "wrong"),
        ("research_actual_usd", "0.01"),
        ("research_reserved_usd", "0.24"),
        ("research_match_count", 0),
        ("research_match_count", 2),
        ("research_match_count", True),
        ("request_fingerprint", 7),
        ("research_linked", False),
        ("reserved_usd", "NaN"),
        ("reserved_usd", "Infinity"),
        ("reserved_usd", "-0.1"),
        ("reserved_usd", None),
        ("reserved_usd", True),
        ("reserved_usd", "0"),
        ("run_reserved_usd", "0.24"),
        ("reserved_tokens", 0),
        ("reserved_tokens", True),
        ("run_reserved_tokens", 99),
        ("phase", "BEFORE_DISPATCH"),
        ("financial_outcome", "RECORDED"),
        ("kind", "TOOL"),
    ],
)
def test_incoherent_or_active_operation_is_not_preservation_eligible(observation, key, value):
    observation["unresolved_operations"][0][key] = value
    assert not assessment.assess(observation)["snapshot_preservation_compatible"]


def test_multiple_obligations_cannot_share_insufficient_parent_reservation(observation):
    second = copy.deepcopy(observation["unresolved_operations"][0])
    second.update(operation_ref="second", receipt_operation_ref="second")
    observation["unresolved_operations"].append(second)
    assert "parent_reservation_insufficient" in assessment.assess(observation)["blockers"]


def test_duplicate_obligation_identity_blocks(observation):
    observation["unresolved_operations"] *= 2
    assert "unresolved_operation_invalid" in assessment.assess(observation)["blockers"]


@pytest.mark.parametrize("key", assessment.WITNESSES)
def test_every_financial_history_key_or_configuration_witness_is_required(observation, key):
    del observation["witnesses"][key]
    assert "witness:" + key in assessment.assess(observation)["blockers"]


@pytest.mark.parametrize("key", assessment.WITNESSES)
def test_frozen_witness_change_blocks_restart_handoff(observation, key):
    changed = copy.deepcopy(observation)
    changed["witnesses"][key] = "c" * 64
    with pytest.raises(ValueError, match="changed"):
        assessment.require_unchanged(observation, changed)


@pytest.mark.parametrize("status", ["RESERVED", "AMBIGUOUS_OR_FAILED", "UNKNOWN"])
def test_uncertain_file_ledger_blocks_even_with_terminal_runtime(observation, status):
    observation["local_calls"][0]["status"] = status
    assert "local_call_unsettled_or_invalid" in assessment.assess(observation)["blockers"]


@pytest.mark.parametrize("key", ["input_tokens", "output_tokens", "charged_usd"])
def test_incomplete_file_receipt_blocks(observation, key):
    observation["local_calls"][0][key] = None
    assert "local_call_unsettled_or_invalid" in assessment.assess(observation)["blockers"]


@pytest.mark.parametrize(
    "key", ["same_schema", "financial_runtime_unchanged", "retained_rollback_verified"]
)
def test_incompatible_or_unproven_release_blocks(observation, key):
    observation[key] = False
    assert key in assessment.assess(observation)["blockers"]


def test_cli_is_read_only_and_always_reports_hold(observation, tmp_path):
    path = tmp_path / "private-observation.json"
    path.write_text(json.dumps(observation), encoding="utf-8")
    original = path.read_bytes()
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(path), "--compare", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout)["deployment_recommendation"] == "HOLD"
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
