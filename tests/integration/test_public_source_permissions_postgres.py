"""Actual Admin API/DB/current-reader and controlled source acquisition; no paid calls."""

import asyncio
import itertools
import os
from datetime import UTC, datetime, timedelta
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
from tests.unit.test_public_source_acquisition import page, public_dns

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
        deadline = datetime.now(UTC) + timedelta(hours=1)
        provider = create_research_tool_provider(
            capabilities=controls, retention_until=lambda: deadline
        )
        provider.inspection.transport = httpx.MockTransport(page)
        provider.inspection.resolver = public_dns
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
                for topic in ("agentic-ai", "marine-ecology"):
                    result = await provider.inspection.inspect(
                        InspectRequest(url=f"https://unlisted.example/{topic}"),
                        f"source:{topic}:{changed.json()['version']}",
                    )
                    if all(values):
                        assert result.status == "OK" and result.observation.excerpt
                        assert result.license_url is None and result.display_excerpt is False
                        assert result.retention_until == deadline
                        assert all(
                            p.admin_settings_version == changed.json()["version"]
                            for p in result.operation_permissions
                        )
                    else:
                        assert result.status == "DENIED" and result.observation is None

    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(scenario())
