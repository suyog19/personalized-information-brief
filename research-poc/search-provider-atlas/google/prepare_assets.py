"""Derive isolated contract subsets from the separately preserved DOC PR snapshot.

Explicit filesystem-only regeneration; takes a source directory, performs no fetch.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent
SELECTIONS = {
    "generativelanguage-v1beta-public-discovery.json": [
        "GenerateContentRequest",
        "GenerateContentResponse",
        "FileSearchStore",
        "ImportFileRequest",
        "Document",
    ],
    "discovery--discoveries--discoveryengine.v1.json": [
        "GoogleCloudDiscoveryengineV1SearchRequest",
        "GoogleCloudDiscoveryengineV1SearchResponse",
        "GoogleCloudDiscoveryengineV1AnswerQueryRequest",
        "GoogleCloudDiscoveryengineV1AnswerQueryResponse",
        "GoogleCloudDiscoveryengineV1DataStore",
        "GoogleCloudDiscoveryengineV1Document",
        "GoogleCloudDiscoveryengineV1Engine",
    ],
    "discovery--discoveries--cloudsearch.v1.json": ["SearchRequest", "SearchResponse"],
    "discovery--discoveries--drive.v3.json": ["FileList"],
    "discovery--discoveries--aiplatform.v1.json": [
        "GoogleCloudAiplatformV1GenerateContentRequest",
        "GoogleCloudAiplatformV1RetrieveContextsRequest",
        "GoogleCloudAiplatformV1RagCorpus",
    ],
    "discovery--discoveries--places.v1.json": ["GoogleMapsPlacesV1SearchTextRequest"],
    "discovery--discoveries--documentai.v1.json": ["GoogleCloudDocumentaiV1ProcessRequest"],
    "discovery--discoveries--bigquery.v2.json": ["Job"],
}


def references(value: Any) -> set[str]:
    if isinstance(value, dict):
        return ({value["$ref"]} if "$ref" in value else set()).union(
            *(references(v) for v in value.values())
        )
    if isinstance(value, list):
        return set().union(*(references(v) for v in value))
    return set()


def main(source: Path) -> None:
    contracts = ROOT / "contracts"
    contracts.mkdir(exist_ok=True)
    records = json.loads((source / "source-files.json").read_bytes())
    provenance = []
    for name, seeds in SELECTIONS.items():
        raw = (source / name).read_bytes()
        spec = json.loads(raw)
        schemas = spec["schemas"]
        pending = set(seeds)
        selected: dict[str, Any] = {}
        while pending:
            key = pending.pop()
            selected[key] = schemas[key]
            pending |= references(schemas[key]) - selected.keys()
        output = {
            "name": spec["name"],
            "version": spec["version"],
            "revision": spec.get("revision"),
            "schemas": selected,
        }
        path = contracts / name
        path.write_text(
            json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
        )
        record = next(r for r in records if r["path"] == name and r["level"] == "SRC")
        provenance.append(
            {
                "path": "contracts/" + name,
                "source_url": record["url"],
                "source_sha256": hashlib.sha256(raw).hexdigest(),
                "transformation": "transitive schema subset; original descriptions retained",
                "seeds": seeds,
                "level": "SRC",
            }
        )
    (ROOT / "provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    main(parser.parse_args().source)
