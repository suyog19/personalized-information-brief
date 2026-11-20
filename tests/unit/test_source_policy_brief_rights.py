"""Retirement/outage/revocation exercise the actual brief read-side effect boundary."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.adapters.postgres.research_content import inspection_permit
from pib.adapters.research_tools.http import (
    ExaSearchAdapter,
    PublicSourceInspector,
    ResearchToolProvider,
)
from pib.application.services.briefs import BriefApplicationService
from pib.application.source_policy import SourcePolicyAccess
from pib.bootstrap.research import AuthorizedResearchTools
from pib.core.errors import ErrorCategory, PortError
from pib.tools.research import InspectRequest
from pib.tools.source_policy import SourcePolicy
from tests.source_policy_support import ADMIN, enroll, policy_fixture
from tests.unit.test_research_configuration import configuration
from tests.unit.test_research_source_tools import page, public_dns


@pytest.mark.parametrize("change", ["retire", "revoke", "outage"])
def test_existing_brief_only_records_definitive_revocation(tmp_path, change):
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)
        access = SourcePolicyAccess(service)
        inspector = PublicSourceInspector(
            lambda: (),
            source_policy=access,
            transport=httpx.MockTransport(page),
            resolver=public_dns,
        )
        result = await inspector.inspect(
            InspectRequest(url="https://source.example/doc"), "fixture:inspect"
        )
        assert result.status == "OK"
        permit = inspection_permit(result)
        provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector)
        config = configuration()
        path = tmp_path / "configuration.json"
        path.write_text(config.model_dump_json())
        tools = AuthorizedResearchTools(provider, None, path, config, source_policy=access)
        brief = SimpleNamespace(
            brief_ref="fixture:brief",
            composition=SimpleNamespace(attempts=(SimpleNamespace(quotations=()),)),
            expires_at=permit.expires_at,
            permits=(permit,),
            observations=(result.observation,),
        )
        repository = SimpleNamespace(revoke=AsyncMock())
        application = BriefApplicationService(None, repository, None, tools)
        if change == "outage":
            witness.unavailable = True
            with pytest.raises(PortError) as error:
                await application._live(ADMIN, brief)
            assert error.value.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE
            repository.revoke.assert_not_awaited()
            witness.unavailable = False
            assert await application._live(ADMIN, brief)
        else:
            if change == "retire":
                await service.stage(ADMIN, SourcePolicy(policy_id=policy.policy_id, revision=2))
                await service.change(
                    ADMIN,
                    approval_ref="synthetic-source-policy-approval",
                    kind="ACTIVATE",
                    expected_epoch=1,
                    idempotency_key="retire",
                    reason="Future-only retirement",
                    policy=SourcePolicy(policy_id=policy.policy_id, revision=2),
                )
            else:
                await service.change(
                    ADMIN,
                    approval_ref="synthetic-source-policy-approval",
                    kind="REVOKE",
                    expected_epoch=1,
                    idempotency_key="revoke",
                    reason="Definitive revocation",
                    revoke=(permit.rights_ref,),
                )
            assert await application._live(ADMIN, brief) == (change == "retire")
            if change == "revoke":
                repository.revoke.assert_awaited_once_with(ADMIN, "fixture:brief")
            else:
                repository.revoke.assert_not_awaited()

    asyncio.run(scenario())
