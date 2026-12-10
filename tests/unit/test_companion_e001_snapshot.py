"""Offline proofs with the real snapshot provider and the original admitted bytes."""

import asyncio
import socket
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest

from pib.adapters.research_tools.http import PublicSourceInspector, SourceDenied
from pib.adapters.research_tools.snapshots import (
    SNAPSHOT_TOOL,
    SnapshotInspector,
    SnapshotToolProvider,
)
from pib.application.fulfilment import FulfilmentService
from pib.application.models import ProductError
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.demo_snapshots import (
    COMPLETE_T0_RELEASE,
    E001_CHOICE,
    E001_RELEASE,
    approved_library,
    local_discovery_grant,
    replay_rules,
)
from pib.bootstrap.research import AuthorizedResearchTools
from pib.bootstrap.research_execution import ResearchExecution
from pib.core.errors import PortError
from pib.core.snapshots import ResearchSourceBinding
from pib.tools.research import InspectionResult, SearchResult
from tests.unit.test_snapshot_tools import request


def test_companion_release_search_alias_navigation_and_replay(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Snapshot ran a network operation")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)
    baseline = approved_library("t0-v2")
    library = approved_library(E001_CHOICE)
    version_ids = {f"py-{index:02d}-t0-v1" for index in range(1, 7)}
    assert library.release.documents == tuple(
        document for document in baseline.release.documents if document.version_id in version_ids
    )
    assert {document.version_id for document in library.release.documents} == version_ids
    outside = [
        document
        for document in baseline.release.documents
        if document.version_id not in version_ids
    ]
    assert len(outside) == 12
    deadline = datetime.now(UTC) + timedelta(days=1)
    grants = [rule.version.grant for rule in replay_rules(library, deadline)]
    inspector = SnapshotInspector(library, PublicSourceInspector(lambda: tuple(grants)))
    scoped = SnapshotToolProvider(
        inspector, lambda: local_discovery_grant(deadline), environment="TEST"
    )

    async def exercise():
        for document in library.release.documents:
            local_url = document.provenance(E001_RELEASE).locator
            for url in (local_url, str(document.original_url)):
                for offset in (0, 512):
                    command = request("research.inspect", {"url": url, "offset": offset})
                    receipt = await scoped.execute(command)
                    result = InspectionResult.model_validate(receipt.content)
                    assert result.status == "OK" and result.snapshot == document.provenance(
                        E001_RELEASE
                    )
                    assert result.acquisition_origin == "CONTROLLED_FIXTURE"
                    assert result.retention_until <= min(deadline, document.expires_at)
                    assert result.display_excerpt == document.allow_display
                    assert (
                        result.attribution_notice
                        and document.attribution in result.attribution_notice
                    )
                    assert result.observation is not None
                    await scoped.revalidate(command, receipt)
                    await scoped.revalidate_observation(
                        result.observation.model_copy(update={"excerpt": None}),
                        permissions=result.operation_permissions,
                    )
            canonical_source = request("research.inspect", {"url": local_url})
            retained = await scoped.execute(canonical_source)

        for document in outside:
            query = request(SNAPSHOT_TOOL, {"query": document.title})
            response = await scoped.execute(query)
            result = SearchResult.model_validate(response.content)
            assert result.status == "OK"
            assert all(
                library.resolve(str(candidate.url)).version_id in version_ids
                for candidate in result.candidates
            )
            await scoped.revalidate(query, response)
            for url in (
                str(document.original_url),
                document.provenance(COMPLETE_T0_RELEASE).locator,
                document.provenance(E001_RELEASE).locator,
            ):
                command = request("research.inspect", {"url": url, "offset": 512})
                assert (await scoped.execute(command)).content["status"] == "DENIED"
                with pytest.raises(SourceDenied):
                    await scoped.revalidate(command, retained)

        allowed_query = request(SNAPSHOT_TOOL, {"query": "numpy thread safety"})
        receipt = await scoped.execute(allowed_query)
        assert any(
            library.resolve(str(item["url"])).document_id == "py-06"
            for item in receipt.content["candidates"]
        )
        assert (await scoped.execute(request("research.search", {"query": "live Python"}))).content[
            "status"
        ] == "DENIED"
        grants.clear()
        with pytest.raises(SourceDenied):
            await scoped.revalidate(canonical_source, retained)

    asyncio.run(exercise())


def test_companion_admission_and_replay_reject_unpinned_source_commands():
    # These guards run before state lookup or provider work.
    tools = SimpleNamespace(snapshot_release=E001_RELEASE, snapshot_locator_metadata=False)
    service = SimpleNamespace(external_activity_only=False, required_snapshot_release=E001_RELEASE)
    for binding in (None, ResearchSourceBinding(mode="LIVE")):
        launch = SimpleNamespace(admission=SimpleNamespace(source_binding=binding))
        with pytest.raises(PortError, match="SNAPSHOT_RELEASE_UNAVAILABLE"):
            AuthorizedResearchTools.for_run(tools, launch)
        with pytest.raises(ProductError, match="SNAPSHOT_UNAVAILABLE"):
            asyncio.run(
                ResearchApplicationService.start(
                    service, None, "", "", source_mode=binding.mode if binding else None
                )
            )
    for digest in (COMPLETE_T0_RELEASE, E001_RELEASE):
        launch = SimpleNamespace(
            start=SimpleNamespace(input={}, versions=SimpleNamespace(capability_versions={})),
            admission=SimpleNamespace(
                source_binding=ResearchSourceBinding(mode="SNAPSHOT", release_sha256=digest)
            ),
        )
        if digest == E001_RELEASE:
            assert AuthorizedResearchTools.for_run(tools, launch) is tools
        else:
            with pytest.raises(PortError, match="SNAPSHOT_RELEASE_UNAVAILABLE"):
                AuthorizedResearchTools.for_run(tools, launch)


@pytest.mark.parametrize(
    "checkpoint", ["correction_feedback", "review_remedy", "gap_recovery_original"]
)
def test_companion_declines_rescheduled_paid_research_before_model(checkpoint):
    execution = SimpleNamespace(allow_paid_repair=False)
    record = SimpleNamespace(working_state={checkpoint: {"ref": "fixture"}})
    with pytest.raises(PortError, match="E001_PAID_REPAIR_NOT_ADMITTED"):
        asyncio.run(ResearchExecution._research_step(execution, record))


def test_companion_assessment_mode_does_not_dispatch_occurrences():
    service = SimpleNamespace(research=object(), assessment_only=True)
    assert asyncio.run(FulfilmentService.dispatch(service, None, None, None, None)) is None
