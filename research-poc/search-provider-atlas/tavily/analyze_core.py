"""Read-only functional reconciliation of historical Core artifacts; no network."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from controls import digest
from fixture_pages import ASSETS, CANONICAL, ORIGIN, ROOT, Links


def classify(response: dict[str, Any]) -> str:
    if response.get("http_status") != 200:
        return "HTTP_FAILURE"
    structure = response["response_structure"]
    count = structure["results"]["count"]
    failures = structure.get("failed_results", {}).get("count", 0)
    if count == 0:
        return "EXTRACTION_FAILED" if failures else "INCONCLUSIVE_EMPTY"
    return "PARTIAL_SUCCESS" if failures else "RESULTS_RETURNED"


def read(path: Path) -> dict[str, Any]:
    value: dict[str, Any] = json.loads(path.read_bytes())
    return value


def analyze() -> dict[str, Any]:
    campaign = ROOT / "campaign/core18-pages-20261010-v1"
    evidence = campaign / "evidence"
    closure = read(campaign / "closure.json")
    operations = []
    for operation in closure["operations"]:
        name = operation["operation"]
        directory = evidence / name
        manifest = read(directory / "manifest.json")
        for relative, checksum in manifest["artifacts"].items():
            target = directory / relative
            if not target.resolve().is_relative_to(directory.resolve()):
                raise ValueError("evidence path escape")
            if digest(target.read_bytes()) != checksum:
                raise ValueError("historical evidence integrity")
        response = read(directory / "response.json")
        request = read(directory / "request.json")
        operations.append(
            {
                "id": name,
                "request_id": response["request_id"],
                "classification": classify(response),
                "usage": response.get("usage"),
                "provider_response_time": response.get("response_time"),
                "latency_seconds": manifest["latency_seconds"],
                "request_sha256": digest((directory / "request.json").read_bytes()),
                "body": request["body"],
                "owned_observations": read(directory / "owned-fixture-observations.json"),
            }
        )
    robots = RobotFileParser()
    robots.parse((ASSETS / "robots.txt").read_text(encoding="utf-8").splitlines())
    mapping = read(evidence / "map-basic/request.json")["body"]
    graph = []
    for relative, canonical in CANONICAL.items():
        parser = Links()
        parser.feed((ASSETS / relative).read_text(encoding="utf-8"))
        for link in parser.urls:
            url = urljoin(ORIGIN + canonical, link)
            parts = urlsplit(url)
            graph.append(
                {
                    "from": canonical,
                    "to": parts.path,
                    "same_origin": parts.hostname == urlsplit(ORIGIN).hostname,
                    "robots_allowed": robots.can_fetch("TavilyBot", url),
                    "selected_domain": any(
                        re.search(pattern, parts.hostname or "")
                        for pattern in mapping["select_domains"]
                    ),
                    "selected_path": any(
                        re.search(pattern, parts.path) for pattern in mapping["select_paths"]
                    ),
                    "excluded_path": any(
                        re.search(pattern, parts.path) for pattern in mapping["exclude_paths"]
                    ),
                }
            )
    direct = read(evidence / "extract-basic/request.json")["body"]
    mcp = read(evidence / "mcp-extract/request.json")["body"]
    differences = {
        key: {
            "rest_present": key in direct,
            "rest": direct.get(key),
            "mcp_present": key in mcp,
            "mcp": mcp.get(key),
        }
        for key in sorted(direct.keys() | mcp.keys())
        if direct.get(key) != mcp.get(key) or (key in direct) != (key in mcp)
    }
    return {
        "evidence_level": "OFFLINE_ANALYSIS_OF_EXECUTED_ARTIFACTS",
        "provider_dispatches": 0,
        "operations": operations,
        "fixture_graph": graph,
        "graph_limitations": (
            "Local regex/robots checks use documented host/path semantics; "
            "not provider fetch traces. HTML aliases redirect on the same origin."
        ),
        "rest_mcp_body_differences": differences,
        "billing": {
            "displayed_account_delta": closure["displayed_account_delta"],
            "reported_rest_total": closure["reported_rest_usage_total"],
            "mcp_usage": closure["mcp_usage"],
            "individual_debits_verified": False,
            "reserved_credits": closure["aggregate_retained_exposure"],
            "released_credits": 0,
        },
    }


if __name__ == "__main__":
    print(json.dumps(analyze(), sort_keys=True, indent=2))
