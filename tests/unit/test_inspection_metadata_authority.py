"""Failed locators carry retention/rights, never an evidence identity."""

from datetime import timedelta
from types import SimpleNamespace

import httpx
import pytest

from pib.adapters.research_tools.http import ExaSearchAdapter, ResearchToolProvider, SourceDenied
from pib.application.capabilities import CapabilitySettings
from pib.tools.models import ToolRequest
from tests.presentation_support import run
from tests.unit.test_inspection_feedback import request
from tests.unit.test_public_source_acquisition import NOW, prepared
from tests.unit.test_research_source_tools import source_grant


def menu(req):
    if req.url.path == "/robots.txt":
        return httpx.Response(404)
    return httpx.Response(
        200,
        headers={"content-type": "text/html"},
        text="<h2>Methods</h2><p>Controlled material.</p><h2>Results</h2>",
    )


@pytest.mark.parametrize("change", ["fetch", "inspect", "store", "expiry", "revoke"])
def test_failed_section_authority_revalidated_after_acquisition(change):
    async def exercise():
        inspector, controls, grants, _ = prepared(handler=menu)
        req = request(url="https://unlisted.example/doc")
        if change == "revoke":
            grants.append(
                source_grant("unlisted.example").model_copy(
                    update={
                        "expires_at": NOW + timedelta(days=1),
                        "retention_until": NOW + timedelta(days=1),
                    }
                )
            )
        result = await inspector.inspect(req, "failed:menu")
        assert result.metadata_version == "v0.1" and result.observation is None
        assert result.sections == ("Methods", "Results")
        assert result.source_lineage and result.operation_permissions
        provider = ResearchToolProvider(ExaSearchAdapter(None, lambda: None), inspector)
        tool = ToolRequest(
            operation_ref="failed:menu",
            tool_name="research.inspect",
            tool_version="v0.1",
            arguments=req.model_dump(mode="json"),
        )
        response = SimpleNamespace(content=result.model_dump(mode="json"))
        await provider.revalidate(tool, response)
        if change in {"fetch", "inspect", "store"}:
            controls.current.return_value = CapabilitySettings(
                **{
                    f"allow_{operation}_all_public": operation != change
                    for operation in ("fetch", "inspect", "store")
                }
            )
        elif change == "expiry":
            inspector.clock = lambda: result.retention_until + timedelta(seconds=1)
        else:
            grants[0] = grants[0].model_copy(update={"allow_retain": False})
        with pytest.raises(SourceDenied):
            await provider.revalidate(tool, response)

    run(exercise())


@pytest.mark.parametrize("version", [None, "v0.1"])
def test_old_feedback_opt_in_cannot_retain_new_unattributed_source_menu(version):
    async def exercise():
        inspector, _, _, _ = prepared(handler=menu)
        result = await inspector.inspect(
            request(url="https://unlisted.example/doc", feedback_version=version), "old:menu"
        )
        assert result.sections == () and result.metadata_version is None
        assert result.failure_category == ("SECTION_UNAVAILABLE" if version else None)
        assert result.observation is None

    run(exercise())
