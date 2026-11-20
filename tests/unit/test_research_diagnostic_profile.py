"""Unpaid diagnostic envelope and enabled finishing-path admission witnesses."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from pib.application.research_capabilities import research_capability_snapshot
from pib.bootstrap.research import ResearchConfiguration
from pib.bootstrap.research_execution import finishing_model_calls, research_versions
from pib.runtime.models import ResourceLimits
from tests.unit.test_research_configuration import configuration

PROFILE = Path("config/research-e2e-diagnostic-v0.1.limits.json")


def diagnostic_limits():
    return ResourceLimits.model_validate_json(PROFILE.read_text(encoding="utf-8"))


def test_profile_uses_existing_configuration_without_issuing_authority():
    original = configuration()
    body = original.model_dump(mode="json")
    body["program"]["limits"] = json.loads(PROFILE.read_text(encoding="utf-8"))
    candidate = ResearchConfiguration.model_validate(body)
    assert candidate.program.limits == diagnostic_limits()
    assert candidate.program.approval_ref == original.program.approval_ref
    assert candidate.program.approved_budget_usd == original.program.approved_budget_usd
    assert candidate.program.limits.max_attempts == 1
    assert candidate.program.limits.max_cost_usd == 2
    assert candidate.valid() and candidate.discovery_admitted()
    assert (
        research_versions(candidate.program).runtime_configuration
        != research_versions(original.program).runtime_configuration
    )
    assert (
        research_versions(candidate.program).capability_versions["research-finishing-capacity"]
        == "v0.1"
    )

    assert research_capability_snapshot()["versions"]["research-finishing-capacity"] == "v0.2"


@pytest.mark.parametrize("attempts", [1, 2])
@pytest.mark.parametrize("attention", [False, True])
def test_diagnostic_can_investigate_then_complete_every_enabled_stage(attempts, attention):
    limits = diagnostic_limits()
    # Independent witness: explicitly enumerate stages, including rejected first composition.
    tail = ["synthesis", "research-review"]
    if attention:
        tail += ["attention-proposal", "attention-review"]
    for attempt in range(attempts):
        tail += [f"composition-{attempt}", f"fidelity-{attempt}"]
    reserve = finishing_model_calls(
        composition=True, attention=attention, composition_attempts=attempts
    )
    investigation = min(limits.max_model_calls - reserve, limits.max_tool_calls)
    assert investigation >= 12
    assert investigation + len(tail) <= limits.max_model_calls
    assert investigation + 2 <= limits.max_steps
    assert (3 + len(tail) > 8) == (attention or attempts == 2)


def test_disabled_composition_does_not_reserve_unused_attention_or_fidelity():
    assert finishing_model_calls(composition=False, attention=True) == 2


def test_retained_review_failure_arithmetic_and_finite_money_headroom():
    limits = diagnostic_limits()
    used = 38259 + 2422
    # Retained request input bound inferred from its $0.155866 reservation and 4k output.
    input_bound = 57933
    historical_reservation = input_bound + 4000
    assert used + historical_reservation == 102614 > 100000
    # Reviewer retains its existing 5k stage cap, within the diagnostic 20k ceiling.
    diagnostic_reservation = input_bound + min(5000, limits.max_output_tokens)
    assert used + diagnostic_reservation < limits.max_total_tokens
    assert 0.107738 + input_bound * 0.000002 + 5000 * 0.000010 < limits.max_cost_usd
    # Money can bind before tokens; the token increase does not grant extra spending.
    assert limits.max_total_tokens * 0.000010 > limits.max_cost_usd


def test_october25_investigation_reservation_fits_500k_without_extra_money():
    limits = diagnostic_limits()
    used = 107805 + 2185
    reservation = 84311 + 20000
    assert used + reservation == 214301 > 200000
    assert used + reservation < limits.max_total_tokens == 500000
    assert 0.258460 + 0.368622 < limits.max_cost_usd == 2


def test_research_provider_uses_programme_timeout_without_dispatch(monkeypatch, tmp_path):
    from pib.bootstrap import research

    original = configuration()
    candidate = original.model_copy(
        update={"program": original.program.model_copy(update={"limits": diagnostic_limits()})}
    )
    path = tmp_path / "research.json"
    path.write_text(candidate.model_dump_json(), encoding="utf-8")
    monkeypatch.setenv("PIB_RESEARCH_CONFIGURATION", str(path))
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    monkeypatch.delenv("PIB_DEV_LAUNCHER", raising=False)
    app = SimpleNamespace(
        repository=SimpleNamespace(deployed_versions=research_versions(candidate.program)),
        database=object(),
    )
    captured = {}

    class StopBeforeComposition(Exception):
        pass

    def provider(*args, **kwargs):
        captured.update(kwargs)
        raise StopBeforeComposition

    monkeypatch.setattr(research, "DatabaseControlledModel", provider)
    with pytest.raises(StopBeforeComposition):
        research.compose_research(app)
    assert captured["timeout_seconds"] == 300
    assert captured["standard_pricing"] and captured["disable_cache_writes"]
