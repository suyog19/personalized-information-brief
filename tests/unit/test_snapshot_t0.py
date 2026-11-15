"""Real curated bytes with deterministic tools; no model/semantic quality claim."""

import asyncio
import hashlib
import json
import shutil
import socket
from datetime import datetime

import httpx
import pytest
from pydantic import ValidationError

import dev
from pib.bootstrap.demo_snapshots import T0_RELEASE, approved_library
from pib.snapshots import SnapshotLibrary, SnapshotRelease
from scripts.snapshot_t0_content import cricket_text
from scripts.verify_snapshot_t0 import ROOT, rebuild, verify
from tests.unit.test_snapshot_tools import request, tools


def test_all_selected_records_accounted_for_and_extracts_reproduce():
    result = verify()
    assert result["admitted"] == 11 and not result["complete"]
    assert result["blocked"] == ["AI-04", *(f"CR-{i:02}" for i in range(1, 7))]
    assert approved_library("t0-v1").digest == T0_RELEASE


def test_original_component_tamper_prevents_reproduction(tmp_path):
    root = tmp_path / "t0"
    shutil.copytree(ROOT, root)
    (root / "originals/PY-02.txt").write_text("changed", encoding="utf-8")
    with pytest.raises(ValueError, match="original component"):
        verify(root)


def test_reproduction_uses_manifest_pin_even_if_curator_active_pointer_changes(tmp_path):
    root = tmp_path / "source"
    shutil.copytree(ROOT, root)
    (root / "active.json").write_text(json.dumps({"release_sha256": "0" * 64}))
    assert rebuild(tmp_path / "reproduced", root) == T0_RELEASE
    with pytest.raises(ValueError, match="destination must be new"):
        rebuild(tmp_path / "reproduced", root)


def test_thirty_documents_roundtrip_and_seven_result_bound(tmp_path):
    original = approved_library("pilot-v1")
    template = original.release.documents[0]
    documents = tuple(
        template.model_copy(
            update={
                "document_id": f"test-{i:02}",
                "version_id": f"test-{i:02}-v1",
                "original_url": None,
            }
        )
        for i in range(31)
    )
    release = SnapshotRelease(documents=documents[:30])
    with pytest.raises(ValidationError):
        SnapshotRelease(documents=documents)
    (tmp_path / "releases").mkdir()
    (tmp_path / "assets").mkdir()
    (tmp_path / "releases" / f"{release.digest}.json").write_text(release.model_dump_json())
    (tmp_path / "active.json").write_text(json.dumps({"release_sha256": release.digest}))
    (tmp_path / "assets" / f"{template.asset_sha256}.txt").write_bytes(
        original.text(template).encode()
    )
    library = SnapshotLibrary.active(tmp_path)
    library.validate()
    assert len(library.search("Cedar")) == 30

    async def exercise():
        provider, _, rights = tools(tmp_path)
        query = request("research.snapshot_search", {"query": "Cedar", "max_results": 10})
        response = await provider.execute(query)
        assert len(response.content["candidates"]) == 7
        rights["rights"] = ()
        denied = await provider.execute(query)
        assert denied.content["candidates"] == []

    asyncio.run(exercise())


def test_real_release_every_alias_inspection_provenance_truncation_and_no_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Snapshot source network escape")

    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)

    async def exercise():
        provider, library, rights = tools(ROOT)
        for document in library.release.documents:
            response = await provider.execute(
                request(
                    "research.inspect",
                    {
                        "url": str(document.original_url),
                        "max_characters": 1000,
                    },
                    document.version_id,
                )
            )
            result = response.content
            assert result["status"] == "OK" and result["truncated"]
            assert result["snapshot"]["release_sha256"] == T0_RELEASE
            assert result["snapshot"]["asset_sha256"] == document.asset_sha256
            observation = result["observation"]
            assert (
                hashlib.sha256(observation["excerpt"].encode()).hexdigest()
                == observation["content_sha256"]
            )
            assert (
                datetime.fromisoformat(observation["retrieved_at"].replace("Z", "+00:00")).year
                == 2026
            )
            assert document.published_at.year <= 2025 and document.captured_at.year == 2026
            await provider.revalidate(
                request("research.inspect", {"url": str(document.original_url)}), response
            )
        for url in (
            "https://docs.python.org/3.15/whatsnew/3.15.html",
            "https://metr.org/blog/2026-02-24-uplift-update/",
            "https://docs.github.com/en/copilot/responsible-use/agents",
            "https://cricsheet.org/downloads/2025_female_json.zip",
            str(library.release.documents[0].original_url) + "?latest=1",
            library.release.documents[0].provenance("0" * 64).locator,
        ):
            result = await provider.execute(request("research.inspect", {"url": url}))
            assert result.content["status"] == "DENIED"
        rights["rights"] = ()
        response = await provider.execute(
            request(
                "research.inspect",
                {
                    "url": str(library.release.documents[0].original_url),
                },
            )
        )
        assert response.content["status"] == "DENIED"

    asyncio.run(exercise())


def test_real_release_missing_asset_fails_closed(tmp_path):
    shutil.copytree(ROOT, tmp_path / "library")
    provider, library, _ = tools(tmp_path / "library")
    document = library.release.documents[0]
    (library.root / "assets" / f"{document.asset_sha256}.txt").unlink()
    response = asyncio.run(
        provider.execute(request("research.snapshot_search", {"query": "Python"}))
    )
    assert response.content["status"] == "DENIED"


@pytest.mark.parametrize(
    "query,first",
    [
        ("review AI-generated code security vulnerabilities", "ai-03"),
        ("experienced developer productivity randomized trial", "ai-05"),
        ("NumPy object array data races", "py-06"),
    ],
)
def test_ordinary_queries_retrieve_eligible_relevant_sources(query, first):
    assert approved_library("t0-v1").search(query)[0].document_id == first


def test_genuine_zero_hits_and_no_future_or_blocked_members():
    library = approved_library("t0-v1")
    assert not library.search("glaciovolcanic volcanology")
    assert not library.search("Cricsheet cricket Wolvaardt Rodrigues")
    assert all(
        not d.document_id.startswith("cr-") and d.document_id != "ai-04"
        for d in library.release.documents
    )


def test_retained_demo_bundle_switch_refused_before_resources(monkeypatch, tmp_path):
    monkeypatch.setattr(dev, "STATE", tmp_path)
    monkeypatch.setattr(
        dev, "check_resources", lambda *a, **kw: pytest.fail("No resource mutation")
    )
    state = dict(
        provision="ready",
        demo=True,
        demo_budget_usd=100,
        providers="live",
        web_port=5174,
        api_port=8124,
    )
    before = dict(state)
    with pytest.raises(dev.Rejected, match="Retained snapshot selection"):
        dev.up(state, dev.parser().parse_args(["up", "--demo-snapshot-library", "t0-v1"]))
    assert state == before


def test_cricket_projection_counts_extras_penalties_and_retired_hurt():
    match = {
        "info": {
            "team_type": "international",
            "match_type": "ODI",
            "balls_per_over": 6,
            "teams": ["A", "B"],
            "dates": ["2025-01-01"],
            "gender": "female",
            "overs": 50,
            "event": {"name": "Fixture cup"},
            "venue": "Fixture",
            "outcome": {"winner": "A"},
        },
        "innings": [
            {
                "team": "A",
                "penalty_runs": {"pre": 5},
                "overs": [
                    {
                        "over": 0,
                        "deliveries": [
                            {"runs": {"total": 1}, "extras": {"wides": 1}},
                            {"runs": {"total": 3}, "extras": {"noballs": 1}},
                            {"runs": {"total": 4}},
                            {"runs": {"total": 0}, "wickets": [{"kind": "retired hurt"}]},
                            {"runs": {"total": 0}, "wickets": [{"kind": "bowled"}]},
                        ],
                    }
                ],
            }
        ],
    }
    body = json.dumps(match).encode()
    text = cricket_text(body, "fixture")
    assert "A 13/1, 0.3 overs (3 legal balls)" in text
    assert cricket_text(body, "fixture") == text
    match["innings"][0]["super_over"] = True
    with pytest.raises(ValueError, match="Special innings"):
        cricket_text(json.dumps(match).encode(), "fixture")
