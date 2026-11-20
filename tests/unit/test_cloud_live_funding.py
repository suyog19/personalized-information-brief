"""Unpaid funding admission tests; never live IAM/provider acceptance."""

import hashlib
import json
import os
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.application.model_catalog import TARIFF_VERSION
from pib.bootstrap.cloud_live import validate_live_files
from pib.runtime.policy import fingerprint
from tests.unit.test_research_configuration import configuration

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux cloud file protection")


@pytest.fixture(autouse=True)
def independent_catalogue_for_funding_only(monkeypatch):
    # These cases exercise the real financial/file guards. The independent POSIX
    # catalogue is tested with actual root/serving identities in source_policy_cloud/witness.
    control = SimpleNamespace(guard=nullcontext, state=lambda: None)
    monkeypatch.setattr("pib.bootstrap.cloud_live.source_policy_control", lambda *a, **k: control)


@pytest.fixture
def files(tmp_path):
    value = configuration()
    source = value.source_rights[0].model_copy(
        update={"acquisition_origin": "INDEPENDENT_ORIGINAL"}
    )
    value = value.model_copy(
        update={
            "source_rights": (source,),
            "program": value.program.model_copy(
                update={
                    "approval_ref": "unpaid-test-approval",
                    "approved_budget_usd": 40,
                    "uat_reserve_usd": 0,
                    "model_provider": "openai",
                    "model": "gpt-6-sol",
                    "input_token_price_usd": 0.000002,
                    "output_token_price_usd": 0.000010,
                    "tariff_ref": TARIFF_VERSION,
                    "brief_composition_approval_ref": "unpaid-test-composition",
                    "source_policy_ref": fingerprint([source.model_dump(mode="json")]),
                }
            ),
        }
    )
    config = tmp_path / "research.json"
    config.write_text(value.model_dump_json())
    authority = tmp_path / "cloud-live-authority.json"
    authority.write_text(
        json.dumps(
            {
                "version": "cloud-live-partition-v0.1",
                "approval_ref": "unpaid-test-approval",
                "programme_ref": value.program.program_ref,
                "research_sha256": hashlib.sha256(config.read_bytes()).hexdigest(),
                "model_usd": 10,
                "research_usd": 40,
            }
        )
    )
    ledger = tmp_path / "model-ledger.json"
    ledger.write_text(
        json.dumps(
            {
                "approval_ref": "unpaid-test-approval",
                "max_usd": 10,
                "max_calls": 100,
                "single_attempt_per_operation": True,
                "calls": [],
                "input_token_price_ceiling_usd": 0.000002,
                "output_token_price_ceiling_usd": 0.000010,
            }
        )
    )
    for path in (authority, config, ledger):
        path.chmod(0o600)
    return authority, config, ledger


def mutate(path, **fields):
    data = json.loads(path.read_text())
    path.write_text(json.dumps({**data, **fields}))


def test_retained_funding_is_not_reset_and_holds_remain_exposure(files):
    digest = validate_live_files(*files, fresh=True)
    mutate(
        files[2],
        calls=[
            {"operation_hash": "uncertain", "status": "AMBIGUOUS_OR_FAILED", "charged_usd": 9.5}
        ],
    )
    before = files[2].read_bytes()
    assert validate_live_files(*files) == digest
    assert files[2].read_bytes() == before
    with pytest.raises(ValueError, match="exposure"):
        validate_live_files(*files, fresh=True)
    mutate(files[2], calls=[{"charged_usd": 10.01}])
    with pytest.raises(ValueError, match="exposure"):
        validate_live_files(*files)


def test_real_ledger_writer_preserves_cloud_protection_and_restart_admission(files):
    ledger = files[2]
    data = json.loads(ledger.read_text())
    data["calls"] = [{"operation_hash": "held", "status": "STARTED", "charged_usd": 0.1}]
    previous_umask = os.umask(0o022)
    try:
        LocalAcceptanceBudget(None, ledger, 0.000002, 0.000010)._save(data)
    finally:
        os.umask(previous_umask)
    assert ledger.stat().st_mode & 0o777 == 0o600
    validate_live_files(*files)
    assert json.loads(ledger.read_text())["calls"] == data["calls"]


@pytest.mark.parametrize(
    "mutation",
    ["refill", "new-programme", "price", "retry", "missing", "world-readable", "symlink"],
)
def test_unapproved_funding_and_unsafe_files_refuse(files, mutation):
    authority, config, ledger = files
    if mutation == "refill":
        mutate(ledger, max_usd=11)
    elif mutation == "new-programme":
        mutate(authority, programme_ref="replacement-programme")
    elif mutation == "price":
        mutate(ledger, input_token_price_ceiling_usd=0.000001)
    elif mutation == "retry":
        mutate(ledger, single_attempt_per_operation=False)
    elif mutation == "missing":
        ledger.unlink()
    elif mutation == "world-readable":
        config.chmod(0o644)
    else:
        saved = ledger.with_suffix(".saved")
        ledger.rename(saved)
        ledger.symlink_to(saved)
    with pytest.raises((ValueError, OSError)):
        validate_live_files(*files)


def test_configuration_digest_prevents_implicit_programme_replacement(files):
    mutate(files[1], discovery_mode="DISABLED")
    with pytest.raises(ValueError, match="authority"):
        validate_live_files(*files)


def test_v2_smaller_partitions_bind_the_existing_ledgers_without_refill(files):
    authority, config, ledger = files
    data = json.loads(config.read_text())
    data["program"]["approved_budget_usd"] = 14
    config.write_text(json.dumps(data))
    mutate(
        authority,
        version="cloud-live-partition-v0.2",
        model_usd=1,
        research_usd=14,
        research_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),
    )
    mutate(ledger, max_usd=1)
    validate_live_files(*files, fresh=True)
    mutate(ledger, calls=[{"charged_usd": 1.01}])
    with pytest.raises(ValueError, match="exposure"):
        validate_live_files(*files)


@pytest.mark.parametrize("value", [True, 0, -1, 11, float("nan"), float("inf")])
def test_v2_invalid_model_partition_refuses_before_reading_programme(files, value):
    mutate(files[0], version="cloud-live-partition-v0.2", model_usd=value)
    with pytest.raises(ValueError, match="authority"):
        validate_live_files(*files)


def test_legacy_partition_cannot_be_silently_reinterpreted(files):
    mutate(files[0], model_usd=1)
    with pytest.raises(ValueError, match="authority"):
        validate_live_files(*files)


@pytest.mark.parametrize(
    "version,ceiling,accepted",
    [
        ("v0.1", 4, False),
        ("v0.2", 4, False),
        ("v0.3", 4, True),
        ("v0.3", 4.000001, False),
    ],
)
def test_v3_only_permits_the_explicit_four_dollar_run_ceiling(files, version, ceiling, accepted):
    authority, config, _ = files
    body = json.loads(config.read_text())
    body["program"]["limits"]["max_cost_usd"] = ceiling
    config.write_text(json.dumps(body))
    mutate(
        authority,
        version="cloud-live-partition-" + version,
        research_sha256=hashlib.sha256(config.read_bytes()).hexdigest(),
    )
    if accepted:
        validate_live_files(*files)
    else:
        with pytest.raises(ValueError, match="programme"):
            validate_live_files(*files)


@pytest.mark.parametrize(
    "field,value",
    [
        ("approved_budget_usd", 41),
        ("tariff_ref", "unreviewed-pricing"),
        ("recurring_approval_ref", "unapproved-recurrence"),
        ("personalization_approval_ref", "unapproved-personalization"),
        ("model_provider", "anthropic"),
    ],
)
def test_matching_digest_cannot_expand_financial_or_provider_authority(files, field, value):
    authority, config, _ = files
    data = json.loads(config.read_text())
    data["program"][field] = value
    config.write_text(json.dumps(data))
    mutate(authority, research_sha256=hashlib.sha256(config.read_bytes()).hexdigest())
    with pytest.raises(ValueError, match="programme"):
        validate_live_files(*files)
