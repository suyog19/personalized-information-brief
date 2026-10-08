import asyncio
from types import SimpleNamespace

import pytest

from pib.adapters.postgres.database import Database
from pib.bootstrap import local_knowledge_configuration as config


@pytest.mark.parametrize("module", [None, "absent_local_policy"])
def test_missing_policy_does_not_certify_restore_or_readiness(monkeypatch, module):
    monkeypatch.delenv("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", raising=False)
    monkeypatch.delenv("PIB_KNOWLEDGE_RESTORE_EPOCH", raising=False)
    if module:
        monkeypatch.setenv("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", module)
    result = config.load_local_knowledge_configuration(Database("postgresql://unused"))
    assert asyncio.run(result.readiness()) == {
        "privacy_configured": False,
        "sanitizer_configured": False,
        "knowledge_configured": False,
        "restore_reconciled": False,
    }


@pytest.mark.parametrize("matching", [True, False])
def test_existing_injected_ports_and_external_fence_are_required(monkeypatch, matching):
    # Test port identity, not semantic privacy quality or a real restore procedure.
    policy = SimpleNamespace(
        privacy=SimpleNamespace(permit_narrative=lambda: None),
        sanitizer=SimpleNamespace(sanitize=lambda: None),
    )
    monkeypatch.setenv("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", "trusted_deployment")
    monkeypatch.setenv("PIB_KNOWLEDGE_RESTORE_EPOCH", "operator-managed")
    monkeypatch.setattr(config, "import_module", lambda name: policy)
    inspected = []

    async def verify(self):
        inspected.append(self.expected_epoch)
        return matching

    monkeypatch.setattr(config.PostgresRestoreFence, "verify", verify)
    result = config.load_local_knowledge_configuration(Database("postgresql://unused"))
    assert result.privacy is policy.privacy and result.sanitizer is policy.sanitizer
    readiness = asyncio.run(result.readiness())
    assert readiness["knowledge_configured"]
    assert readiness["restore_reconciled"] == matching
    assert inspected == ["operator-managed"]


def test_invalid_module_exports_fail_closed(monkeypatch):
    monkeypatch.setenv("PIB_LOCAL_KNOWLEDGE_POLICY_MODULE", "trusted_deployment")
    monkeypatch.delenv("PIB_KNOWLEDGE_RESTORE_EPOCH", raising=False)
    monkeypatch.setattr(
        config, "import_module", lambda name: SimpleNamespace(privacy=True, sanitizer=True)
    )
    result = config.load_local_knowledge_configuration(Database("postgresql://unused"))
    assert not result.configured
    assert result.privacy is None and result.sanitizer is None
