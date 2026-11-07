"""Deployment admission plumbing; simulated IAM is not signed live evidence."""

import asyncio
from datetime import timedelta
from types import SimpleNamespace

import pytest

from pib.adapters.research_tools.http import ExaSearchAdapter
from pib.bootstrap import research, research_preflight
from pib.core.errors import PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.persistence.research_execution import ResearchTokenCapacity, utc_now
from pib.runtime.policy import fingerprint
from pib.tools.research import DiscoveryRightsGrant, SourceRightsGrant
from tests.integration.test_integrated_research_storage import program


def configuration():
    value = program()
    sources = (
        SourceRightsGrant(
            rights_ref="fixture-source-license",
            host="source.example",
            expires_at=value.expires_at,
            retention_until=value.expires_at,
            allow_fetch=True,
            allow_retain=True,
            allow_display=True,
            attribution_notice="Synthetic fixture copyright notice",
            acquisition_origin="CONTROLLED_FIXTURE",
        ),
    )
    return research.ResearchConfiguration(
        program=value.model_copy(
            update={
                "provider_rights_ref": "fixture-provider-permission",
                "source_policy_ref": fingerprint(
                    [source.model_dump(mode="json") for source in sources]
                ),
            }
        ),
        discovery_rights=DiscoveryRightsGrant(
            rights_ref="fixture-provider-permission",
            expires_at=value.expires_at,
            retention_until=value.expires_at,
            allow_query_submission=True,
            allow_metadata_retention=True,
            allow_metadata_display=True,
        ),
        source_rights=sources,
    )


def test_token_capacity_is_explicit_trusted_configuration_and_expiry_closes_admission():
    original = configuration()
    capacity = ResearchTokenCapacity(
        program_ref=original.program.program_ref,
        program_fingerprint=fingerprint(original.program.model_dump(mode="json")),
        approval_ref="fixture-owner-token-capacity",
        expires_at=original.program.expires_at,
        max_total_tokens=500_000,
    )
    value = research.ResearchConfiguration.model_validate(
        {**original.model_dump(), "token_capacity": capacity}
    )
    assert value.valid() and not value.same_core(original)
    assert value.program == original.program
    expired = value.model_copy(
        update={"token_capacity": capacity.model_copy(update={"expires_at": utc_now()})}
    )
    assert not expired.valid()
    # Historic decoding remains possible after the admission amendment expires.
    assert research.ResearchConfiguration.model_validate_json(expired.model_dump_json()) == expired


@pytest.mark.parametrize(
    "field",
    [
        "allow_query_submission",
        "allow_metadata_retention",
        "allow_metadata_display",
    ],
)
def test_provider_permissions_are_independent_admission_gates(field):
    value = configuration()
    assert value.valid()
    changed = value.model_copy(
        update={"discovery_rights": value.discovery_rights.model_copy(update={field: False})}
    )
    assert not changed.discovery_admitted()
    assert changed.valid()  # Other source/provider rights remain independent.


def test_policy_fingerprint_and_on_disk_revocation_fail_closed(tmp_path):
    value = configuration()
    path = tmp_path / "program.json"
    path.write_text(value.model_dump_json(), encoding="utf-8")
    tools = research.AuthorizedResearchTools(None, None, path, value)
    assert tools.ready()
    changed = value.model_copy(update={"source_rights": ()})
    path.write_text(changed.model_dump_json(), encoding="utf-8")
    assert not tools.ready()
    path.unlink()
    assert not tools.ready()


@pytest.mark.parametrize("field", ["expires_at", "retention_until"])
def test_program_cannot_outlive_provider_metadata_permission(field):
    value = configuration()
    changed = value.model_copy(
        update={
            "discovery_rights": value.discovery_rights.model_copy(
                update={
                    field: value.program.expires_at - timedelta(seconds=1),
                }
            ),
        }
    )
    assert not changed.discovery_admitted()
    assert changed.valid()


def test_unconfigured_or_non_dev_composition_never_constructs_provider(monkeypatch):
    monkeypatch.delenv("PIB_RESEARCH_CONFIGURATION", raising=False)
    assert research.compose_research(None) is None
    monkeypatch.setenv("PIB_RESEARCH_CONFIGURATION", "irrelevant.json")
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "PRODUCTION")
    assert research.compose_research(None) is None


@pytest.mark.parametrize("denied_subject_allowed", [False, True])
@pytest.mark.parametrize(
    "enabled,selected",
    [(True, "gpt-6-sol"), (False, "gpt-6-sol"), (True, None), (True, "unsupported")],
)
def test_preflight_requires_all_allow_and_deny_checks_without_provider_dispatch(
    monkeypatch,
    tmp_path,
    denied_subject_allowed,
    enabled,
    selected,
):
    owner = Principal(user_id="fixture-owner")
    calls = []

    class IAM:
        def __init__(self, *_):
            pass

        async def authenticate(self, token):
            assert token == "synthetic-session"
            return owner

        async def authorize(self, request):
            calls.append(request)
            return AuthorizationDecision(
                allowed=request.principal == owner or denied_subject_allowed,
                policy_version="synthetic-no-live-proof",
                reason_code="fixture",
            )

    class Sessions:
        def __init__(self, *_):
            pass

        async def program_ready(self, value):
            return True

    class Controls:
        def __init__(self, *_):
            pass

        async def active(self):
            return {"provider": "openai", "model_id": selected, "enabled": enabled}

        async def eligible(self):
            return [{"provider": "openai", "model_id": selected}] if enabled else []

    monkeypatch.setattr(research_preflight, "PlatformIAM", IAM)
    monkeypatch.setattr(research_preflight, "PostgresResearchSessions", Sessions)
    monkeypatch.setattr(research_preflight, "PostgresOperatorProviderControls", Controls)
    monkeypatch.setattr(research_preflight, "Database", lambda _: SimpleNamespace())
    for key, value in {
        "PIB_IAM_BASE_URL": "https://iam.example",
        "AWS_REGION": "fixture-region",
        "PIB_POSTGRES_DSN": "fixture-not-a-credential",
        "OPENAI_API_KEY": "fixture",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_RESEARCH_WORKBENCH_DEV_OWNERS": owner.user_id,
        "PIB_MODEL": "obsolete-environment-value-must-not-select-model",
    }.items():
        monkeypatch.setenv(key, value)
    path = tmp_path / "program.json"
    value = configuration()
    value = value.model_copy(
        update={
            "program": value.program.model_copy(
                update={"model": "gpt-6-sol", "model_provider": "openai"}
            )
        }
    )
    monkeypatch.delenv("EXA_API_KEY", raising=False)
    path.write_text(value.model_dump_json(), encoding="utf-8")
    proof = asyncio.run(research_preflight.preflight("synthetic-session", path))
    assert proof["passed"] is (not denied_subject_allowed and enabled and selected == "gpt-6-sol")
    assert proof["model_provider_dispatches"] == 0
    assert len(calls) == 4
    assert {request.action for request in calls} == {"pii.research.execute", "pii.context.read"}
    assert owner.user_id not in str(proof)


def test_configuration_file_size_is_bounded(tmp_path):
    path = tmp_path / "program.json"
    path.write_bytes(b" " * 131073)
    with pytest.raises(ValueError, match="deployment bound"):
        research.load_research_configuration(path)


def test_source_only_mode_remains_usable_without_discovery_permission_or_key(tmp_path):
    value = configuration().model_copy(
        update={"discovery_mode": "DISABLED", "discovery_rights": None}
    )
    assert value.valid() and not value.discovery_admitted()
    path = tmp_path / "program.json"
    path.write_text(value.model_dump_json(), encoding="utf-8")
    tools = research.AuthorizedResearchTools(None, None, path, value)
    discovery, scopes = tools.catalog()
    assert discovery is False and len(scopes) == 1
    assert str(scopes[0].url_prefix) == "https://source.example/"
    with pytest.raises(PortError, match="DISCOVERY_NOT_ADMITTED"):
        tools.policy("research.search")


def test_enabled_discovery_and_source_scopes_are_explicit_policy_metadata(tmp_path):
    value = configuration()
    path = tmp_path / "program.json"
    path.write_text(value.model_dump_json(), encoding="utf-8")
    adapter = ExaSearchAdapter("fixture", lambda: value.discovery_rights)
    provider = SimpleNamespace(discovery_catalog=lambda: (adapter.capability(),))
    tools = research.AuthorizedResearchTools(provider, None, path, value)
    discovery, scopes = tools.catalog()
    assert discovery and scopes[0].rights_ref == value.source_rights[0].rights_ref
    assert tools.policy("research.search").max_cost_usd == 0.007


def test_preflight_formation_allowance_proof_contains_only_selected_budget_metadata(
    tmp_path, monkeypatch
):
    import json

    path = tmp_path / "fresh-formation-budget.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "new-owner-approval",
                "max_usd": 2,
                "max_calls": 60,
                "calls": [{"charged_usd": 0.1, "private_provider_payload": "must-not-be-exported"}],
            }
        )
    )
    monkeypatch.setenv("PIB_LOCAL_ACCEPTANCE_LEDGER", str(path))
    proof = research_preflight.formation_budget_evidence("new-owner-approval")
    assert proof["max_usd"] == 2 and proof["charged_or_reserved_usd"] == 0.1
    assert proof["used_calls"] == 1
    assert str(path) not in str(proof) and "must-not-be-exported" not in str(proof)
    assert research_preflight.formation_budget_evidence("old-approval") is None
    path.write_text("{}")
    assert research_preflight.formation_budget_evidence("new-owner-approval") is None
