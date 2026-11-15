"""Offline contract proof; no model quality claims or network permission."""

import asyncio
import socket
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from pib.adapters.research_tools.http import PublicSourceInspector, SourceDenied
from pib.adapters.research_tools.snapshots import (
    SNAPSHOT_TOOL,
    SnapshotInspector,
    SnapshotToolProvider,
)
from pib.core.snapshots import ResearchSourceBinding
from pib.snapshots import SnapshotLibrary
from pib.tools.models import ToolRequest
from pib.tools.research import (
    DiscoveryRightsGrant,
    InspectionResult,
    SearchResult,
    SourceRightsGrant,
)

ROOT = Path(__file__).resolve().parents[2] / "evals/capstone-demo"


def tools(root=ROOT, release_sha256=None):
    library = (
        SnapshotLibrary(root, release_sha256) if release_sha256 else SnapshotLibrary.active(root)
    )
    deadline = datetime.now(UTC) + timedelta(days=1)
    rights = tuple(
        SourceRightsGrant(
            rights_ref=f"snapshot-test:{d.version_id}",
            host="pib-snapshot.invalid",
            path_prefix=f"/releases/{library.digest}/documents/{d.version_id}",
            path_exact=True,
            expires_at=deadline,
            retention_until=deadline,
            allow_fetch=True,
            allow_retain=True,
            allow_display=True,
            acquisition_origin="CONTROLLED_FIXTURE",
            attribution_notice=d.attribution,
        )
        for d in library.release.documents
    )
    current = {"rights": rights}
    inspector = SnapshotInspector(library, PublicSourceInspector(lambda: current["rights"]))
    grant = DiscoveryRightsGrant(
        rights_ref="local-discovery-test",
        expires_at=deadline,
        retention_until=deadline,
        allow_query_submission=True,
        allow_metadata_retention=True,
        allow_metadata_display=True,
    )
    return SnapshotToolProvider(inspector, lambda: grant, environment="TEST"), library, current


def request(name, arguments, ref="proof"):
    return ToolRequest(tool_name=name, tool_version="v0.1", operation_ref=ref, arguments=arguments)


def test_search_inspect_replay_has_no_source_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Snapshot source network escape")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)

    async def exercise():
        provider, library, _ = tools()
        query = request(SNAPSHOT_TOOL, {"query": "Cedar concurrent interpreter compatibility"})
        response = await provider.execute(query)
        result = SearchResult.model_validate(response.content)
        assert result.status == "OK" and len(result.candidates) == 3
        assert all(not c.evidence_eligible for c in result.candidates)
        await provider.revalidate(query, response)
        inspection = request(
            "research.inspect",
            {
                "url": str(result.candidates[0].url),
                "pdf_version": "v0.1",
                "extraction_version": "v0.2",
                "feedback_version": "v0.2",
            },
        )
        response = await provider.execute(inspection)
        inspected = InspectionResult.model_validate(response.content)
        assert inspected.status == "OK" and inspected.acquisition_origin == "CONTROLLED_FIXTURE"
        assert inspected.snapshot.release_sha256 == library.digest
        assert inspected.observation.snapshot == inspected.snapshot
        from pib.memory.research_privacy import contains_research_secret_or_payment_data

        assert not contains_research_secret_or_payment_data(response.model_dump(mode="json"))
        assert inspected.snapshot.captured_at is None  # Never fabricate original capture.
        assert inspected.observation.retrieved_at >= datetime.now(UTC) - timedelta(seconds=5)
        await provider.revalidate(inspection, response)
        metadata_only = inspected.observation.model_copy(update={"excerpt": None})
        await provider.revalidate_observation(
            metadata_only, permissions=inspected.operation_permissions
        )
        assert metadata_only.excerpt is None  # Keep the final-brief retention contract.
        for url in [
            "https://example.com/",
            "https://127.0.0.1/",
            "file:///tmp/a",
            str(result.candidates[0].url).replace(library.digest, "0" * 64),
        ]:
            response = await provider.execute(request("research.inspect", {"url": url}))
            assert response.content["status"] in {"DENIED", "INVALID"}
        assert (await provider.execute(request("research.search", {"query": "Cedar"}))).content[
            "status"
        ] == "DENIED"

    asyncio.run(exercise())


@pytest.mark.parametrize("query", ["unrelated tropical elephants", "the and of"])
def test_unrelated_queries_are_truthful_zero(query):
    provider, _, _ = tools()
    result = asyncio.run(provider.execute(request(SNAPSHOT_TOOL, {"query": query})))
    assert result.content["status"] == "OK" and not result.content["candidates"]


def test_rights_denial_and_retained_revocation():
    async def exercise():
        provider, library, state = tools()
        locator = library.release.documents[0].provenance(library.digest).locator
        req = request("research.inspect", {"url": locator})
        response = await provider.execute(req)
        assert response.content["status"] == "OK"
        state["rights"] = ()
        assert (await provider.execute(req)).content["status"] == "DENIED"
        with pytest.raises(SourceDenied):
            await provider.revalidate(req, response)

    asyncio.run(exercise())


def test_denied_documents_are_not_read_or_used_in_search_ranking(monkeypatch):
    provider, library, state = tools()
    state["rights"] = ()

    def forbidden(document):
        pytest.fail("Denied snapshot text was read for retrieval")

    monkeypatch.setattr(library, "text", forbidden)
    response = asyncio.run(provider.execute(request(SNAPSHOT_TOOL, {"query": "Cedar"})))
    assert response.content["status"] == "OK" and response.content["candidates"] == []


@pytest.mark.parametrize("damage", ["changed", "missing"])
def test_tampered_asset_and_manifest_fail_closed(tmp_path, damage):
    import shutil

    shutil.copytree(ROOT, tmp_path / "library")
    root = tmp_path / "library"
    provider, library, _ = tools(root)
    document = library.release.documents[0]
    inspection = request("research.inspect", {"url": document.provenance(library.digest).locator})
    receipt = asyncio.run(provider.execute(inspection))
    asset = root / "assets" / f"{document.asset_sha256}.txt"
    if damage == "changed":
        asset.write_text("changed")
    else:
        asset.unlink()
    with pytest.raises((ValueError, OSError)):
        library.validate()
    for operation in (inspection, request(SNAPSHOT_TOOL, {"query": "Cedar"})):
        denied = asyncio.run(provider.execute(operation))
        assert denied.content["status"] == "DENIED" and denied.cost_usd == 0
    with pytest.raises(SourceDenied, match="missing or changed"):
        asyncio.run(provider.revalidate(inspection, receipt))
    manifest = root / "releases" / f"{library.digest}.json"
    manifest.write_text(manifest.read_text().replace(document.title, "Tampered title"))
    with pytest.raises(ValueError, match="differs"):
        SnapshotLibrary(root, library.digest)


def test_source_binding_does_not_allow_ambiguous_modes():
    with pytest.raises(ValueError):
        ResearchSourceBinding(mode="SNAPSHOT")
    with pytest.raises(ValueError):
        ResearchSourceBinding(mode="LIVE", release_sha256="a" * 64)


def test_only_complete_typed_snapshot_hashes_are_structural_not_narrative():
    from pib.memory.research_privacy import contains_research_secret_or_payment_data as denied

    digest = "a" * 24 + "4111111111111111" + "b" * 24
    for field in ("asset_sha256", "release_sha256"):
        assert not denied({field: digest})
        assert denied({field: "4111111111111111"})
        assert denied({field: digest, "excerpt": "Card 4111111111111111"})
    assert denied({"attribution_notice": digest})


def test_lexical_retrieval_shared_vocabulary_conflicts_and_stable_ties():
    library = SnapshotLibrary.active(ROOT)
    for query in (
        "interpreter concurrency",
        "shared mutable extension state",
        "concurrent compatibility",
    ):
        assert library.search(query)
    # All matching sources survive, including the commentary that disputes guaranteed speed.
    result = library.search("Cedar concurrent proposal")
    assert len(result) == 3
    assert any("not supported" in library.text(d) for d in result)
    assert [d.version_id for d in library.search("SYNTHETIC DEMO SOURCE")] == [
        "cedar-compatibility-v1",
        "cedar-concurrency-v1",
        "cedar-review-v1",
    ]
    assert library.search("tropical elephants") == ()
