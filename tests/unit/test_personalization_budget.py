"""No real provider calls: C5 normal composition shares policy/model accounting."""

import asyncio
import json
from types import SimpleNamespace

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy, PrivacyDecision
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.bootstrap.personalization_budget import require_personalization_budget
from pib.bootstrap.research import compose_research
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeDenied
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from tests.integration.test_integrated_research_storage import program


def funded(tmp_path, amount=1):
    path = tmp_path / "allowance.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture-only",
                "max_usd": amount,
                "max_calls": 20,
                "single_attempt_per_operation": True,
                "calls": [],
                "input_token_price_ceiling_usd": 0.000001,
                "output_token_price_ceiling_usd": 0.000001,
            }
        )
    )
    provider = ScopedOpenAIModel(
        api_key="unpaid-fixture", model="test", standard_pricing=True, disable_cache_writes=True
    )
    model = LocalAcceptanceBudget(provider, path, 0.000001, 0.000001)
    return model, LocalKnowledgePrivacy(model)


@pytest.mark.parametrize(
    "defect",
    [
        "missing-model-budget",
        "other-policy-model",
        "other-sanitizer",
        "wrong-approval",
        "excess-ceiling",
        "nonfinite-rate",
        "unknown-exposure",
        "auto-tier",
    ],
)
def test_normal_composition_refuses_unfunded_or_mismatched_c5(tmp_path, defect):
    model, privacy = funded(tmp_path)
    sanitizer = privacy
    if defect == "missing-model-budget":
        candidate = model.provider
    else:
        candidate = model
    if defect == "other-policy-model":
        privacy = LocalKnowledgePrivacy(model.provider)
    if defect == "other-sanitizer":
        sanitizer = LocalKnowledgePrivacy(model)
    if defect in {"wrong-approval", "excess-ceiling", "nonfinite-rate", "unknown-exposure"}:
        ledger = json.loads(model.path.read_text())
        if defect == "wrong-approval":
            ledger["approval_ref"] = "other-allowance"
        elif defect == "excess-ceiling":
            ledger["max_usd"] = 2
        elif defect == "nonfinite-rate":
            ledger["input_token_price_ceiling_usd"] = float("inf")
        else:
            ledger["calls"] = [{"status": "AMBIGUOUS_OR_FAILED", "charged_usd": 0.01}]
        model.path.write_text(json.dumps(ledger))
    if defect == "auto-tier":
        model.provider.standard_pricing = False
    with pytest.raises(ValueError, match="C5"):
        require_personalization_budget(
            candidate, privacy, "fixture-only", 1, 0.000001, 0.000001, sanitizer
        )


def test_policy_and_primary_model_cannot_spend_separate_allowances(tmp_path, monkeypatch):
    async def exercise():
        model, privacy = funded(tmp_path, 0.006)
        require_personalization_budget(
            model, privacy, "fixture-only", 0.006, 0.000001, 0.000001, privacy
        )
        calls = []

        async def fixture(request, output_type):
            calls.append(request.operation_ref)
            return ModelResponse(
                output={"decision": "PERMIT", "minimized_excerpt": ""},
                provider="fixture",
                model="test",
                usage=ModelUsage(input_tokens=1, output_tokens=1, cost_usd=0.003),
            )

        monkeypatch.setattr(model.provider, "generate", fixture)
        await model.generate(
            ModelRequest(
                operation_ref="primary",
                instructions="Fixture",
                input_json="{}",
                prompt_version="fixture",
                output_schema_version="fixture",
                max_output_tokens=100,
            ),
            PrivacyDecision,
        )
        with pytest.raises(KnowledgeDenied):
            await privacy.permit_task_output(Principal(user_id="fixture"), "Public task output")
        assert calls == ["primary"]
        ledger = json.loads(model.path.read_text())
        assert len(ledger["calls"]) == 1 and ledger["calls"][0]["charged_usd"] == 0.003

    asyncio.run(exercise())


@pytest.mark.parametrize("paid_discovery", [False, True])
def test_research_only_personalization_cannot_bypass_shared_accounting(monkeypatch, paid_discovery):
    from pib.bootstrap import research

    approved = program().model_copy(update={"personalization_approval_ref": "fixture-only"})
    configuration = SimpleNamespace(
        program=approved,
        academic_correction=False,
        quotation_policy=None,
        token_capacity=None,
        dev_recovery=None,
        discovery_mode="EXA_METADATA" if paid_discovery else "DISABLED",
        shared_discovery=None,
        valid=lambda: True,
        discovery_admitted=lambda: False,
    )
    monkeypatch.setenv("PIB_RESEARCH_CONFIGURATION", "fixture-config-not-read")
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    monkeypatch.setattr(research, "load_research_configuration", lambda path: configuration)
    application = SimpleNamespace(
        repository=SimpleNamespace(
            deployed_versions=SimpleNamespace(
                model_provider=approved.model_provider,
                model=approved.model,
            )
        ),
        model=object(),
    )
    with pytest.raises(ValueError, match="accounting|allowance"):
        compose_research(application)


def test_research_and_task_policy_use_identical_funded_model(tmp_path, monkeypatch):
    from pib.adapters.postgres.database import Database
    from pib.bootstrap import research

    model, privacy = funded(tmp_path)
    approved = program().model_copy(
        update={
            "personalization_approval_ref": "fixture-only",
            "approved_budget_usd": 1,
            "input_token_price_usd": 0.000001,
            "output_token_price_usd": 0.000001,
        }
    )
    configuration = SimpleNamespace(
        program=approved,
        academic_correction=False,
        quotation_policy=None,
        token_capacity=None,
        dev_recovery=None,
        discovery_mode="DISABLED",
        shared_discovery=None,
        valid=lambda: True,
        discovery_admitted=lambda: False,
    )
    monkeypatch.setenv("PIB_RESEARCH_CONFIGURATION", "fixture-config-not-read")
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    monkeypatch.setattr(research, "load_research_configuration", lambda path: configuration)
    registered = {}
    application = SimpleNamespace(
        repository=SimpleNamespace(
            deployed_versions=SimpleNamespace(
                model_provider=approved.model_provider,
                model=approved.model,
            )
        ),
        model=model,
        database=Database("unpaid-not-connected"),
        telemetry=object(),
        service=SimpleNamespace(authorization=object()),
        runtime=SimpleNamespace(
            register_execution_service=lambda key, value: registered.update(
                {key: value},
            )
        ),
    )
    service = compose_research(application, privacy=privacy)
    assert service is not None
    execution = registered[service.versions.agent_definition].execution
    assert execution.model is model and execution.privacy.model is model


def test_restarted_policy_fails_closed_without_recharging_settled_context(tmp_path, monkeypatch):
    """Records a recovery limitation, not successful post-restart continuation."""

    async def exercise():
        model, privacy = funded(tmp_path)
        calls = []

        async def fixture(request, output_type):
            calls.append(request.operation_ref)
            return ModelResponse(
                output={"decision": "PERMIT", "minimized_excerpt": ""},
                provider="fixture",
                model="test",
                usage=ModelUsage(input_tokens=1, output_tokens=1, cost_usd=0.003),
            )

        monkeypatch.setattr(model.provider, "generate", fixture)
        principal = Principal(user_id="fixture")
        assert await privacy.permit_task_output(principal, "Public task context")
        assert await privacy.permit_task_output(principal, "Public task context")
        settled = model.path.read_bytes()
        restarted_model = LocalAcceptanceBudget(model.provider, model.path, 0.000001, 0.000001)
        restarted_privacy = LocalKnowledgePrivacy(restarted_model)
        with pytest.raises(KnowledgeDenied, match="unavailable"):
            await restarted_privacy.permit_task_output(principal, "Public task context")
        assert len(calls) == 1 and model.path.read_bytes() == settled

    asyncio.run(exercise())
