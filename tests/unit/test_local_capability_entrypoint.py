"""CLI selects normal local capability composition without production rollout."""

import sys
from types import SimpleNamespace

import pytest

from pib.bootstrap import local_dev, local_runtime, runtime_server


def test_container_runtime_selects_local_mode(monkeypatch):
    called = []
    monkeypatch.setattr(sys, "argv", ["local-dev", "runtime"])
    monkeypatch.setattr(runtime_server, "main", lambda: called.append(sys.argv.copy()))
    local_dev.main()
    assert called == [["pib-runtime", "--local", "--host", "0.0.0.0", "--port", "8000"]]


@pytest.mark.parametrize("local,missing_module", [(True, False), (True, True), (False, False)])
def test_cli_assembly_keeps_local_and_production_policy_boundaries(
    monkeypatch, local, missing_module
):
    import uvicorn

    for key, value in {
        "PIB_MODEL": "test",
        "PIB_IAM_BASE_URL": "https://example.invalid",
        "AWS_REGION": "test",
        "PIB_POSTGRES_DSN": "postgresql://fixture",
        "OPENAI_API_KEY": "not-a-key",
        "PIB_INPUT_TOKEN_PRICE_USD": "0.000002",
        "PIB_OUTPUT_TOKEN_PRICE_USD": "0.000010",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", raising=False)
    if missing_module:
        monkeypatch.setenv("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", "missing_uup_deployment_policy")
    monkeypatch.delenv("PIB_KNOWLEDGE_RESTORE_EPOCH", raising=False)
    monkeypatch.setattr(sys, "argv", ["runtime", *(["--local"] if local else [])])
    monkeypatch.setattr(runtime_server, "DatabaseControlledModel", lambda *args, **kwargs: object())

    async def active(self):
        return {"provider": "openai", "model_id": "gpt-6-sol"}

    monkeypatch.setattr(runtime_server.PostgresOperatorProviderControls, "active", active)
    calls = []
    monkeypatch.setattr(
        local_runtime, "compose_local_runtime", lambda **kwargs: calls.append(kwargs) or object()
    )
    app = SimpleNamespace(database=SimpleNamespace(), runtime=object(), telemetry=object())
    monkeypatch.setattr(
        runtime_server, "production_application", lambda **kwargs: calls.append(kwargs) or app
    )
    monkeypatch.setattr(runtime_server, "product_api", lambda *args: None)
    monkeypatch.setattr(runtime_server, "PostgresEvidenceLifecycle", lambda *args: None)
    monkeypatch.setattr(runtime_server, "RetentionHousekeeper", lambda *args: None)

    class Server:
        def __init__(self, config):
            pass

        async def serve(self):
            pass

    monkeypatch.setattr(uvicorn, "Server", Server)
    runtime_server.main()
    assert len(calls) == 1
    if local:
        assert calls[0]["privacy"] is None
        assert calls[0]["sanitizer"] is None
        assert calls[0]["restore_fence"] is None
    else:
        assert "privacy" not in calls[0]
