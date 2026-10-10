"""Offline verification of the dated add-only research closure; never calls providers."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
BASE = "b6a4988d31821b912ac6c7cd05baaf9696bb2d20"
LABELS = {"DOC", "SRC", "INDEPENDENT", "UNVERIFIED"}


def read(name: str) -> object:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def refs(value: object, document: dict[str, object]) -> int:
    count = 0
    if isinstance(value, dict):
        ref = value.get("$ref")
        if isinstance(ref, str):
            if not ref.startswith("#/"):
                raise ValueError(f"Unresolved external schema reference: {ref}")
            node: object = document
            for part in ref[2:].split("/"):
                node = node[part.replace("~1", "/").replace("~0", "~")]  # type: ignore[index]
            count += 1
        count += sum(refs(child, document) for child in value.values())
    elif isinstance(value, list):
        count += sum(refs(child, document) for child in value)
    return count


def verify() -> None:
    manifest = read("integrity.json")
    assert isinstance(manifest, dict)
    for name, expected in manifest.items():
        path = ROOT / name
        assert path.is_relative_to(ROOT) and path.is_file(), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, name

    sources = read("sources.json")
    assert isinstance(sources, dict)
    rows = sources["sources"]
    urls: set[str] = set()
    for row in rows:
        assert row["url"] not in urls, row["url"]
        urls.add(row["url"])
        assert row["label"] in LABELS and (row.get("retrieved_at") or row.get("retrieved_on")), row
        if row.get("status") == 200:
            assert re.fullmatch(r"[0-9a-f]{64}", row["sha256"]), row
            assert row["bytes"] > 0, row
        else:
            assert row.get("error"), row

    coverage = read("index-coverage.json")
    assert isinstance(coverage, dict)
    assert sorted(map(len, coverage.values())) == [48, 167, 173]
    for entries in coverage.values():
        for entry in entries:
            assert entry["url"].startswith("https://"), entry
            assert entry.get("covered") or entry.get("review_gap"), entry
            if entry["covered"] and entry["scope"] == "documentation":
                assert any(
                    row["url"] == entry["url"] and row.get("status") == 200 for row in rows
                ), entry

    revisions = read("source-revisions.json")
    assert isinstance(revisions, list) and len(revisions) == 13
    for revision in revisions:
        assert revision["label"] == "SRC" and not revision["installed_or_executed"]
        assert re.fullmatch(r"[0-9a-f]{40}", revision["commit"])
    source_files = read("source-files.json")
    assert isinstance(source_files, list) and source_files
    for source in source_files:
        assert source["label"] == "SRC"
        assert re.fullmatch(r"[0-9a-f]{64}", source["sha256"])
        assert any(
            revision["repo"] == source["repo"] and revision["commit"] == source["commit"]
            for revision in revisions
        )

    history = read("pr-history.json")
    assert isinstance(history, list) and [pr["number"] for pr in history] == list(range(50, 58))
    for pr in history:
        assert pr["state"] == "MERGED" and pr["mergedAt"]
        assert re.fullmatch(r"[0-9a-f]{40}", pr["mergeCommit"]["oid"])
    provenance = read("artifact-provenance.json")
    assert isinstance(provenance, list) and len(provenance) == 5
    for artifact in provenance:
        assert (HERE / artifact["artifact"]).is_file() and artifact["label"] == "DOC"
        assert any(
            row["url"] == artifact["source_url"] and row.get("sha256") == artifact["source_sha256"]
            for row in rows
        )

    reference_count = 0
    for path in HERE.glob("*openapi*.json"):
        document = json.loads(path.read_text(encoding="utf-8"))
        assert document["paths"] and document["openapi"].startswith("3.")
        reference_count += refs(document, document)
    tables = [path for path in HERE.glob("brave-*.json") if "openapi" not in path.name]
    assert len(tables) == 16
    for path in tables:
        table = json.loads(path.read_text(encoding="utf-8"))
        assert table["method"] in {"GET", "POST"} and table["tables"]
        assert any(
            row["url"] == table["source_url"] and row["sha256"] == table["source_sha256"]
            for row in rows
        )

    documents = [ROOT / name for name in manifest if name.endswith(".md")]
    link_count = 0
    for path in documents:
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#", "mailto:")):
                continue
            target_path = (path.parent / target.split("#", 1)[0].strip("<>")).resolve()
            assert target_path.is_relative_to(ROOT) and target_path.exists(), (path, target)
            link_count += 1

    diff = subprocess.run(
        ["git", "diff", "--name-status", BASE, "--"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    for line in diff.splitlines():
        status, name = line.split("\t", 1)
        assert status == "A", f"Historical/production modification: {line}"
        assert name.startswith("docs/research/search-provider-atlas/") or name in {
            ".github/workflows/atlas-closure-checks.yml",
            ".gitattributes",
        }, f"Out-of-scope change: {line}"
    print(
        f"PASS: {len(manifest)} artifact hashes; {len(rows)} source records; "
        f"388 index entries; {len(revisions)} source pins; {reference_count} schema refs; "
        f"{link_count} internal links; add-only baseline check"
    )


if __name__ == "__main__":
    verify()
