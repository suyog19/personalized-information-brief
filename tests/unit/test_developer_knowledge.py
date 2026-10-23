"""Knowledge wiring checks never construct a provider or perform semantic screening."""

import asyncio

import pytest

from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority
from pib.bootstrap import developer_knowledge


@pytest.mark.parametrize("valid", [True, False])
def test_factory_policy_is_checked_without_provider_calls(monkeypatch, tmp_path, valid):
    import json

    path = tmp_path / "authority.json"
    path.write_text(json.dumps({"status": "INITIALIZED", "epoch": "test-epoch"}))
    monkeypatch.setenv("PIB_POSTGRES_DSN", "postgresql://unused")
    monkeypatch.setenv("PIB_LOCAL_KNOWLEDGE_AUTHORITY", str(path))
    monkeypatch.setenv(
        "PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", "pib.adapters.model.local_knowledge_privacy"
    )

    async def verify(self):
        return valid

    async def no_dispatch(*args, **kwargs):
        pytest.fail("Diagnostics must not call a model")

    monkeypatch.setattr(LocalRestoreAuthority, "verify", verify)
    monkeypatch.setattr(developer_knowledge.UnavailableLocalModel, "generate", no_dispatch)
    result = asyncio.run(developer_knowledge.readiness())
    assert result == {
        "privacy_configured": True,
        "sanitizer_configured": True,
        "knowledge_configured": True,
        "restore_reconciled": valid,
    }


def test_missing_authority_fails_readiness(monkeypatch, tmp_path):
    monkeypatch.setenv("PIB_POSTGRES_DSN", "postgresql://unused")
    monkeypatch.setenv("PIB_LOCAL_KNOWLEDGE_AUTHORITY", str(tmp_path / "missing.json"))
    monkeypatch.setenv(
        "PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", "pib.adapters.model.local_knowledge_privacy"
    )
    result = asyncio.run(developer_knowledge.readiness())
    assert result["privacy_configured"] and not result["restore_reconciled"]
