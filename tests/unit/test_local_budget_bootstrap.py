"""DEV uses the existing frozen-prefix continuation; no new financial authority."""

import json

import pytest

from pib.bootstrap.local_budget import load_budget_continuation
from pib.core.errors import PortError
from tests.unit.test_local_budget_continuation import Provider, run, setup


def test_loaded_continuation_progresses_new_work_after_restart_without_replaying_failed_call(
    tmp_path,
):
    original, ledger, approval = setup(tmp_path)
    manifest = tmp_path / "continuation.json"
    manifest.write_text(approval.model_dump_json())
    provider = Provider()
    for operation in ("first-new-operation", "second-new-operation"):
        loaded = load_budget_continuation(str(manifest), str(ledger))
        run(ledger, loaded, provider, operation)
    assert provider.calls == 2
    assert json.loads(ledger.read_text())["calls"][:1] == original["calls"]
    assert json.loads(ledger.read_text())["max_usd"] == original["max_usd"]
    with pytest.raises(PortError, match="LOCAL_CONTINUATION_EXHAUSTED"):
        load_budget_continuation(str(manifest), str(ledger))


def test_loaded_continuation_still_denies_uncertain_operation_identity(tmp_path):
    _, ledger, approval = setup(tmp_path)
    manifest = tmp_path / "continuation.json"
    manifest.write_text(approval.model_dump_json())
    loaded = load_budget_continuation(str(manifest), str(ledger))
    provider = Provider()
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_RETRY_DENIED"):
        run(ledger, loaded, provider, "old")
    assert provider.calls == 0


def test_no_manifest_preserves_fail_closed_default_and_missing_ledger_is_rejected(tmp_path):
    assert load_budget_continuation(None, None) is None
    with pytest.raises(ValueError, match="existing ledger"):
        load_budget_continuation(str(tmp_path / "missing"), None)


def test_loader_rejects_changed_history_without_rewriting_it(tmp_path):
    original, ledger, approval = setup(tmp_path)
    manifest = tmp_path / "continuation.json"
    manifest.write_text(approval.model_dump_json())
    original["calls"][0]["charged_usd"] = 0
    ledger.write_text(json.dumps(original))
    before = ledger.read_bytes()
    with pytest.raises(PortError, match="LOCAL_CONTINUATION_INVALID"):
        load_budget_continuation(str(manifest), str(ledger))
    assert ledger.read_bytes() == before
