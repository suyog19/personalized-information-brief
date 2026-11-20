"""Empty active source policy remains independent of protected cloud funding."""

import asyncio

import pytest

from pib.adapters.source_policy_witness import FileSourcePolicyWitness
from pib.application.source_policy import SourcePolicyService
from pib.bootstrap.cloud_live import validate_live_files
from pib.bootstrap.research import load_research_configuration
from pib.runtime.policy import fingerprint
from pib.tools.source_policy import GrantVersion, SourcePolicy, SourceRule
from tests.source_policy_support import ADMIN, enroll, policy_fixture
from tests.unit.test_cloud_live_funding import files as files
from tests.unit.test_source_policy_witness import pytestmark as pytestmark


def test_empty_committed_policy_does_not_replace_funding_authority(files, tmp_path, monkeypatch):
    async def scenario():
        authority_path, configuration_path, ledger_path = files
        cfg = load_research_configuration(configuration_path)
        service, repo, memory, policy = policy_fixture()
        authority = service.authority.model_copy(
            update={
                "programme_ref": cfg.program.program_ref,
                "programme_fingerprint": fingerprint(cfg.program.model_dump(mode="json")),
                "baseline_digest": cfg.program.source_policy_ref,
            }
        )
        # The original protected configuration has no new policy field. Never
        # interpret that absence as legacy without consulting the independent catalogue.
        assert cfg.source_policy is None
        before = [p.read_bytes() for p in files]
        control = tmp_path / "independent-control"
        control.mkdir(mode=0o750)
        witness = FileSourcePolicyWitness(control, authority)
        witness.initialize()
        service = SourcePolicyService(repo, witness, authority)
        policy = SourcePolicy(
            policy_id="synthetic-policy",
            revision=1,
            rules=(
                SourceRule(
                    positive=True,
                    restrictions=True,
                    version=GrantVersion(
                        grant_id="synthetic-original", revision=1, grant=cfg.source_rights[0]
                    ),
                ),
            ),
        )
        # An explicit independent legacy genesis is valid; absence is never inferred.
        assert validate_live_files(*files, source_policy_witness=control)
        await enroll(service, policy)
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="retire",
            reason="Remove active positive grant",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        assert validate_live_files(*files, source_policy_witness=control)
        assert [p.read_bytes() for p in files] == before
        # Dynamic policy must preserve the original live-mode ban on fixture authority.
        original = cfg.source_rights[0]
        invalid = SourcePolicy(
            policy_id=policy.policy_id,
            revision=3,
            rules=(
                SourceRule(
                    positive=True,
                    restrictions=True,
                    version=GrantVersion(
                        grant_id="synthetic-original",
                        revision=2,
                        grant=original.model_copy(
                            update={
                                "rights_ref": "synthetic-fixture-only",
                                "acquisition_origin": "CONTROLLED_FIXTURE",
                            }
                        ),
                    ),
                ),
            ),
        )
        await service.stage(ADMIN, invalid)
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=2,
            idempotency_key="invalid-live",
            approval_ref="synthetic-source-policy-approval",
            reason="Unpaid negative origin case",
            policy=invalid,
        )
        with pytest.raises(ValueError):
            validate_live_files(*files, source_policy_witness=control)
        from pib.application.capabilities import CapabilitySettings
        from pib.application.source_policy import SourcePolicyAccess
        from pib.bootstrap.research import AuthorizedResearchTools
        from pib.core.errors import ErrorCategory, PortError

        monkeypatch.setenv("PIB_CLOUD_LIVE", "1")
        tools = AuthorizedResearchTools(
            None, None, configuration_path, cfg, source_policy=SourcePolicyAccess(service)
        )
        with pytest.raises(PortError) as error:
            await tools.source_access(CapabilitySettings())
        assert error.value.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE
        await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=4))
        await service.change(
            ADMIN,
            kind="ACTIVATE",
            expected_epoch=3,
            idempotency_key="repair-live",
            approval_ref="synthetic-source-policy-approval",
            reason="Recover without deleting history",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=4),
        )
        assert validate_live_files(*files, source_policy_witness=control)
        assert [p.read_bytes() for p in files] == before
        with pytest.raises(ValueError):
            validate_live_files(*files)
        (control / "head.json").unlink()
        with pytest.raises(ValueError):
            validate_live_files(*files, source_policy_witness=control)

    asyncio.run(scenario())


def test_cloud_serving_mount_is_opt_in_read_only_and_outside_application_restore(
    tmp_path, monkeypatch
):
    import importlib.util
    import sys
    from pathlib import Path

    cloud = Path(__file__).resolve().parents[2] / "infra/cloud/pib-dev"
    spec = importlib.util.spec_from_file_location("source_policy_cloudctl", cloud / "cloudctl.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(cloud))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    root = tmp_path / "application"
    root.mkdir()
    outside = tmp_path / "independent-control"
    outside.mkdir(mode=0o750)
    deployment = root / "deployment.env"
    deployment.write_text(
        "\n".join(
            f"PIB_DEV_{name}_PASSWORD={str(index) * 64}"
            for index, name in enumerate(("POSTGRES", "APP", "DAPR"), 1)
        )
    )
    deployment.chmod(0o600)
    monkeypatch.setenv("PIB_SOURCE_POLICY_WITNESS_HOST", str(outside))
    env = module.environment(root, "synthetic-installation", "f" * 40)
    assert env["PIB_SOURCE_POLICY_WITNESS_HOST"] == str(outside)
    env["PIB_DEV_LIVE"] = "1"
    calls = []
    monkeypatch.setattr(module, "execute", lambda command, **kw: calls.append(command) or "")
    module.compose("config", env=env)
    assert str(cloud / "compose.source-policy.yaml") in calls[0]
    overlay = (cloud / "compose.source-policy.yaml").read_text()
    assert "read_only: true" in overlay and "create_host_path: false" in overlay
    monkeypatch.setenv("PIB_SOURCE_POLICY_WITNESS_HOST", str(root))
    with pytest.raises(ValueError, match="outside restored application"):
        module.environment(root, "synthetic-installation", "f" * 40)
