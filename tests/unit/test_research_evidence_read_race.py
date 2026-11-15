"""Concurrent evidence append must not turn ordinary polling into HTTP 503."""

import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.adapters.postgres.research_content import inspection_permit
from pib.api.product_api import ProductAPI
from pib.bootstrap.research import AuthorizedResearchTools
from pib.identity.models import Principal
from pib.tools.research import InspectionResult
from tests.presentation_support import OWNER
from tests.unit.test_research_configuration import configuration
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_snapshot_tools import ROOT, request, tools


@pytest.mark.parametrize("via_api", [False, True])
@pytest.mark.parametrize("permit_disappears", [False, True])
def test_observation_committed_between_separate_evidence_reads(
    tmp_path, via_api, permit_disappears
):
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        service.demo_source_root = ROOT
        await service.start(OWNER, record.id, record.edit_token, source_mode="SNAPSHOT")
        provider, library, _ = tools()
        locator = library.release.documents[0].provenance(library.digest).locator
        result = InspectionResult.model_validate(
            (await provider.execute(request("research.inspect", {"url": locator}))).content
        )
        permit = inspection_permit(result)
        config = configuration()
        path = tmp_path / "research.json"
        path.write_text(config.model_dump_json(), encoding="utf-8")
        service.rights = AuthorizedResearchTools(
            provider,
            sessions,
            path,
            config,
            snapshot_root=ROOT,
            snapshot_release=library.digest,
        )
        sessions.inspection_metadata = AsyncMock(return_value=())
        original = sessions.permits
        interleaved = False

        async def permits(principal, run_ref):
            nonlocal interleaved
            captured = await original(principal, run_ref)
            if not interleaved:
                interleaved = True
                # A source + permit commit is atomic, but occurs after this
                # independent transaction's result was captured.
                sessions.sources = (result.observation,)
                sessions.source_permits = () if permit_disappears else (permit,)
            return captured

        sessions.permits = permits
        if via_api:

            class Authentication:
                async def authenticate(self, token: str) -> Principal:
                    return OWNER

            api = ProductAPI(None, Authentication(), research=service)
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=api), base_url="http://test"
            ) as client:
                response = await client.get(
                    f"/api/v1/tracking/{record.id}/research",
                    headers={"Authorization": "Bearer synthetic"},
                )
                assert response.status_code == 200, response.text
                view = response.json()
        else:
            view = await service.current(OWNER, record.id)
        assert interleaved
        if permit_disappears:
            assert view["run"]["status"] == "REVOKED" and not view["run"]["observations"]
            assert not view["run"]["publication"]["eligible"]
        else:
            assert view["run"]["observations"]

    asyncio.run(exercise())
