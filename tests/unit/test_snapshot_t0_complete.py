"""Actual licensed baseline bytes; deterministic engineering, not model quality."""

import asyncio
import hashlib
import json
import shutil
import socket
from datetime import UTC, datetime

import httpx
import pytest

from pib.bootstrap.demo_snapshots import COMPLETE_T0_RELEASE, T0_RELEASE, approved_library
from pib.snapshots import SnapshotLibrary
from scripts.verify_snapshot_t0 import ROOT, rebuild, verify
from tests.unit.test_snapshot_tools import request, tools

MANIFEST = "ingestion-v2-manifest.json"


def test_eighteen_records_reproduce_with_all_previous_members_exact(tmp_path):
    result = verify(manifest=MANIFEST)
    assert result["admitted"] == 18 and result["complete"] and not result["blocked"]
    library = approved_library("t0-v2")
    previous = SnapshotLibrary(ROOT, T0_RELEASE)
    by_version = {d.version_id: d for d in library.release.documents}
    assert all(by_version[d.version_id] == d for d in previous.release.documents)
    assert {
        prefix: sum(d.document_id.startswith(prefix) for d in library.release.documents)
        for prefix in ("py-", "ai-", "cr-")
    } == {"py-": 6, "ai-": 6, "cr-": 6}
    assert rebuild(tmp_path / "reproduced", manifest=MANIFEST) == COMPLETE_T0_RELEASE


def test_current_revisions_are_not_backdated_to_events():
    library = approved_library("t0-v2")
    records = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))["records"]
    for record in records:
        if record["id"].startswith("CR-"):
            document = library.resolve(record["source_url"])
            assert document.published_at is None
            assert record["source_revision_at"] is None
            assert "not claimed to be the exact match-day record" in document.date_note
            assert document.captured_at.year == 2026 and record["meta"]["revision"] == 2
    assert (
        library.resolve(
            "https://docs.github.com/en/copilot/responsible-use/agents"
        ).published_at.year
        == 2026
    )


def test_every_alias_inspects_offline_and_revocation_is_current(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Snapshot network escape")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)

    async def exercise():
        provider, library, rights = tools(ROOT, COMPLETE_T0_RELEASE)
        for document in library.release.documents:
            command = request(
                "research.inspect",
                {"url": str(document.original_url), "max_characters": 1000},
                document.version_id,
            )
            response = await provider.execute(command)
            result = response.content
            assert result["status"] == "OK", document.document_id
            assert result["snapshot"]["release_sha256"] == COMPLETE_T0_RELEASE
            assert result["snapshot"]["asset_sha256"] == document.asset_sha256
            assert result["truncated"]
            observation = result["observation"]
            assert (
                hashlib.sha256(observation["excerpt"].encode()).hexdigest()
                == observation["content_sha256"]
            )
            assert datetime.fromisoformat(
                observation["retrieved_at"].replace("Z", "+00:00")
            ) <= datetime.now(UTC)
            await provider.revalidate(command, response)
        for url in (
            "https://docs.python.org/3.15/whatsnew/3.15.html",
            "https://metr.org/blog/2026-02-24-uplift-update/",
            library.release.documents[0].provenance(T0_RELEASE).locator,
            "https://cricsheet.org/downloads/2025_female_json.zip",
        ):
            response = await provider.execute(request("research.inspect", {"url": url}))
            assert response.content["status"] == "DENIED"
        rights["rights"] = ()
        response = await provider.execute(request("research.snapshot_search", {"query": "cricket"}))
        assert response.content["candidates"] == []

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "query,first",
    [
        ("coding agent command execution permissions security mitigations", "ai-04"),
        ("NumPy object array data races", "py-06"),
        ("India South Africa cricket final 2024", "cr-01"),
        ("Rodrigues India Australia women semifinal player of match", "cr-05"),
        ("South Africa England women 2025 semifinal Wolvaardt", "cr-06"),
    ],
)
def test_ordinary_queries_retrieve_relevant_first_candidates(query, first):
    assert approved_library("t0-v2").search(query)[0].document_id == first


def test_broad_cricket_queries_rank_cricket_before_unrelated_documents():
    library = approved_library("t0-v2")
    for query in (
        "Who won the India South Africa cricket final in 2024?",
        "Compare the India Australia ODI final with the India England T20 semifinal.",
        "What were the innings totals and legal-ball counts in the women’s World Cup semifinals?",
    ):
        assert all(d.document_id.startswith("cr-") for d in library.search(query)[:6])
    assert not library.search("glaciovolcanic volcanology")


def test_corruption_and_expiry_fail_closed(tmp_path):
    root = tmp_path / "library"
    shutil.copytree(ROOT, root)
    provider, library, _ = tools(root, COMPLETE_T0_RELEASE)
    doc = next(d for d in library.release.documents if d.document_id == "cr-01")
    (root / "assets" / f"{doc.asset_sha256}.txt").write_text("tampered")
    response = asyncio.run(
        provider.execute(request("research.inspect", {"url": str(doc.original_url)}))
    )
    assert response.content["status"] == "DENIED"
    provider.snapshot_inspector.clock = lambda: datetime(2028, 1, 1, tzinfo=UTC)
    response = asyncio.run(
        provider.execute(request("research.inspect", {"url": str(doc.original_url)}))
    )
    assert response.content["status"] == "DENIED"
