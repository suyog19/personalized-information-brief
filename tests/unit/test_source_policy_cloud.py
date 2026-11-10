"""Empty active source policy remains independent of protected cloud funding."""

import asyncio
import hashlib
import json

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


def test_empty_committed_policy_does_not_replace_funding_authority(files, tmp_path):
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
        cfg = cfg.model_copy(update={"source_policy": authority})
        configuration_path.write_text(cfg.model_dump_json())
        funding = json.loads(authority_path.read_text())
        funding["research_sha256"] = hashlib.sha256(configuration_path.read_bytes()).hexdigest()
        authority_path.write_text(json.dumps(funding))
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
        with pytest.raises(ValueError):
            validate_live_files(*files, source_policy_witness=control)
        await enroll(service, policy)
        await service.change(
            ADMIN,
            approval_ref="synthetic-source-policy-approval",
            kind="ACTIVATE",
            expected_epoch=1,
            idempotency_key="retire",
            reason="Remove active positive grant",
            policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
        )
        before = [p.read_bytes() for p in files]
        assert validate_live_files(*files, source_policy_witness=control)
        assert [p.read_bytes() for p in files] == before
        with pytest.raises(ValueError):
            validate_live_files(*files)
        (control / "head.json").unlink()
        with pytest.raises(ValueError):
            validate_live_files(*files, source_policy_witness=control)

    asyncio.run(scenario())
