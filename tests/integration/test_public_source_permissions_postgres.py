"""Actual Admin API/DB/current-reader checks; no acquisition or publication acceptance."""

import asyncio
import itertools
import os
from pathlib import Path

import httpx
import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
from pib.adapters.research_tools.http import SourceDenied, create_research_tool_provider
from pib.api.product_api import ProductAPI
from pib.tools.research import InspectRequest
from tests.provider_admin_server import SyntheticAuthentication

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="explicit disposable PostgreSQL required")


def test_api_changes_immediately_drive_all_eight_operation_admission_combinations():
    async def scenario():
        db = Database(DSN)
        await db.migrate_all(Path("migrations"))
        controls = PostgresCapabilities(db)
        api = ProductAPI(
            None,
            SyntheticAuthentication(),
            administration=PostgresOperatorProviderControls(db),
            capabilities=controls,
        )
        # One long-lived provider must observe every committed update without restart.
        provider = create_research_tool_provider(capabilities=controls)
        flags = ("allow_fetch_all_public", "allow_inspect_all_public", "allow_store_all_public")
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            for values in itertools.product((False, True), repeat=3):
                before = await controls.current()
                changed = await client.patch(
                    "/api/v1/admin/capabilities",
                    headers={"Authorization": "Bearer synthetic-admin"},
                    json={
                        "expected_version": before.version,
                        **dict(zip(flags, values, strict=True)),
                    },
                )
                assert changed.status_code == 200
                for operation, allowed in zip(("fetch", "inspect", "store"), values, strict=True):
                    url = "https://unlisted.example/topic-independent-source"
                    if allowed:
                        permission = await provider.inspection.operation_permission(url, operation)
                        assert permission.basis == "ADMIN_PUBLIC"
                        assert permission.admin_settings_version == changed.json()["version"]
                    else:
                        with pytest.raises(SourceDenied):
                            await provider.inspection.operation_permission(url, operation)
            # Passing operation admission must not fabricate rights to return a
            # durable source passage while the separate display decision is pending.
            result = await provider.inspection.inspect(
                InspectRequest(url="https://unlisted.example/source"), "inspection:pending-display"
            )
            assert result.status == "DENIED" and result.observation is None
            assert result.license_url is None and result.retention_until is None

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())
