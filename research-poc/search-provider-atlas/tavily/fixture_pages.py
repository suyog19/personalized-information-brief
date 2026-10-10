"""Offline Pages package verification and explicitly requested public fixture reads."""

from __future__ import annotations

import argparse
import copy
import http.client
import json
import re
import ssl
import zipfile
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

from controls import amount, digest, encode

ROOT = Path(__file__).resolve().parent
PREPARATION = ROOT / "hosting/cloudflare-pages-v1"
ASSETS = PREPARATION / "assets"
PROJECT = "tavily-atlas-fixture-20261010"
ORIGIN = f"https://{PROJECT}.pages.dev"
CANONICAL = {
    "atlas/index.html": "/atlas/",
    "atlas/a.html": "/atlas/a",
    "atlas/b.html": "/atlas/b",
    "atlas/table.html": "/atlas/table",
}


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in {"href", "src", "action"} and value is not None:
                self.urls.append(value)
        if tag in {"script", "iframe", "form", "object", "embed"}:
            raise ValueError("active/external resource prohibited")


def bind_cases(origin: str) -> list[dict[str, Any]]:
    if origin != ORIGIN:
        raise ValueError("unapproved fixture hostname; review a new proposal")
    original: list[dict[str, Any]] = json.loads((ROOT / "plan.json").read_bytes())["cases"]
    cases = copy.deepcopy(original[8:15] + original[16:17])

    def bind(value: Any) -> Any:
        if isinstance(value, dict):
            return {k: bind(v) for k, v in value.items()}
        if isinstance(value, list):
            return [bind(v) for v in value]
        if isinstance(value, str) and value.startswith("https://tavily-fixture.invalid/"):
            return value.replace("https://tavily-fixture.invalid", origin).removesuffix(".html")
        return value

    for case in cases:
        case["body"] = bind(case["body"])
        if "select_domains" in case["body"]:
            case["body"]["select_domains"] = [
                "^" + re.escape(urlsplit(origin).hostname or "") + "$"
            ]
    if len(cases) != 8 or sum(amount(c["reserve_credits"]) for c in cases) != 18:
        raise ValueError("remaining Core partition exceeded")
    return cases


def verify_local() -> dict[str, Any]:
    plan = json.loads((PREPARATION / "plan.json").read_bytes())
    if digest((ROOT / "plan.json").read_bytes()) != plan["original_plan_sha256"]:
        raise ValueError("original approved request plan changed")
    actual = {p.relative_to(ASSETS).as_posix() for p in ASSETS.rglob("*") if p.is_file()}
    expected = set(plan["assets"])
    if actual != expected or expected != {*CANONICAL, "robots.txt", "LICENSE", "404.html"}:
        raise ValueError("upload allowlist mismatch")
    total = 0
    for name, expected_hash in plan["assets"].items():
        path = ASSETS / name
        raw = path.read_bytes()
        total += len(raw)
        if (
            not path.resolve().is_relative_to(ASSETS.resolve())
            or path.is_symlink()
            or digest(raw) != expected_hash
            or len(raw) > 65536
        ):
            raise ValueError("asset integrity/size failure")
        original = ROOT / "fixtures" / name
        if name != "404.html" and raw != original.read_bytes():
            raise ValueError("reviewed original asset changed")
    graph: dict[str, list[str]] = {}
    for filename, canonical in CANONICAL.items():
        links = Links()
        links.feed((ASSETS / filename).read_text())
        graph[canonical] = []
        for link in links.urls:
            resolved = urlsplit(urljoin(ORIGIN + canonical, link))
            if resolved.scheme != "https" or resolved.netloc != urlsplit(ORIGIN).netloc:
                raise ValueError("fixture graph leaves isolated origin")
            path = resolved.path.removesuffix(".html")
            if (
                path not in {*CANONICAL.values(), "/atlas/missing"}
                or resolved.query
                or resolved.fragment
            ):
                raise ValueError("unreviewed fixture graph edge")
            graph[canonical].append(path)
    robots = RobotFileParser()
    robots.parse((ASSETS / "robots.txt").read_text().splitlines())
    if not all(
        robots.can_fetch(agent, ORIGIN + path)
        for agent in ("*", "TavilyBot")
        for path in CANONICAL.values()
    ):
        raise ValueError("fixture robots excludes required pages")
    cases = json.loads((PREPARATION / "core18-cases.json").read_bytes())
    if cases != bind_cases(ORIGIN):
        raise ValueError("prepared case differs beyond reviewed hostname/canonical paths")
    history = ROOT / "campaign/consolidated-20261010-v1"
    snapshot = (history / "ledger-snapshot.jsonl").read_bytes()
    closure = json.loads((history / "closure.json").read_bytes())
    if (
        digest(snapshot) != plan["historical_ledger_sha256"]
        or closure["retained_exposure_credits"] != "11"
    ):
        raise ValueError("historical debit/ledger changed")
    if (PREPARATION / "ledger-floor.jsonl").read_bytes() != b"" or plan["authority"] != {
        "publication": False,
        "dispatch": False,
    }:
        raise ValueError("preparation acquired authority or mutable ledger state")
    if plan["budget"] != {
        "historical": "11",
        "core_remaining": "18",
        "research_remaining": "220",
        "aggregate": "249",
        "usd": "0",
    }:
        raise ValueError("consolidated budget partition changed")
    return {
        "asset_count": 7,
        "asset_bytes": total,
        "graph": graph,
        "core_cases": len(cases),
        "core_reservation": "18",
        "historical_exposure": "11",
        "aggregate_ceiling": "249",
        "dispatch": False,
        "hosting_created": False,
    }


def package(output: Path) -> dict[str, Any]:
    """Reproduce the exact static archive offline; refuse to overwrite a file."""
    verify_local()
    plan = json.loads((PREPARATION / "plan.json").read_bytes())
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(plan["assets"]):
            info = zipfile.ZipInfo(name, (2026, 10, 10, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (ASSETS / name).read_bytes())
    checksum = digest(output.read_bytes())
    manifest = json.loads((PREPARATION / "package-manifest.json").read_bytes())
    if checksum != manifest["zip_sha256"]:
        raise ValueError("archive does not reproduce approved package")
    return {"zip_sha256": checksum, "zip_bytes": output.stat().st_size, "network": False}


def public_read(path: str, *, secure: bool = True) -> dict[str, Any]:
    """Fixed approved hostname only; no credentials, automatic redirects or retries."""
    if not path.startswith("/") or "//" in path or ".." in path or "?" in path:
        raise ValueError("unapproved fixture path")
    hostname = urlsplit(ORIGIN).hostname
    assert hostname is not None
    connection: http.client.HTTPConnection
    connection = (
        http.client.HTTPSConnection(hostname, timeout=15, context=ssl.create_default_context())
        if secure
        else http.client.HTTPConnection(hostname, timeout=15)
    )
    try:
        connection.request(
            "GET",
            path,
            headers={
                "Accept-Encoding": "identity",
                "User-Agent": "TavilyAtlasFixtureReadiness/1.0",
            },
        )
        response = connection.getresponse()
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError("fixture response exceeds cap")
        return {
            "path": path,
            "https": secure,
            "status": response.status,
            "location": response.getheader("Location"),
            "content_type": response.getheader("Content-Type"),
            "sha256": digest(raw),
            "bytes": len(raw),
            "redirect_followed": False,
        }
    finally:
        connection.close()


def verify_public() -> dict[str, Any]:
    verify_local()
    # Preparation carries no publication authority. A separate post-approval
    # receipt must identify the approved plan and the actual isolated deployment.
    receipt = json.loads((PREPARATION / "deployment-receipt.json").read_bytes())
    if receipt != {
        "plan_sha256": digest((PREPARATION / "plan.json").read_bytes()),
        "explicit_publication_approval": True,
        "origin": ORIGIN,
        "new_isolated_project": True,
        "custom_domains": [],
        "functions": False,
        "existing_infrastructure_changed": False,
        "incremental_cash_usd": "0",
    }:
        raise ValueError("publication/deployment receipt does not satisfy approved isolation")
    records = []
    for filename, path in {**CANONICAL, "robots.txt": "/robots.txt"}.items():
        record = public_read(path)
        if (
            record["status"] != 200
            or record["location"]
            or record["sha256"] != digest((ASSETS / filename).read_bytes())
        ):
            raise ValueError("canonical HTTPS/content failure; do not dispatch Tavily")
        records.append(record)
    for path in ("/atlas/missing", "/atlas/missing.html", "/missing", "/atlas/private/probe"):
        record = public_read(path)
        if (
            record["status"] != 404
            or record["location"]
            or record["sha256"] != digest((ASSETS / "404.html").read_bytes())
        ):
            raise ValueError("missing-page failure; do not dispatch Tavily")
        records.append(record)
    for filename, canonical in CANONICAL.items():
        if filename.endswith("index.html"):
            continue
        record = public_read("/" + filename)
        location = urljoin(ORIGIN + record["path"], record["location"] or "")
        if record["status"] not in {301, 302, 307, 308} or location != ORIGIN + canonical:
            raise ValueError("HTML alias leaves approved origin or canonical graph")
        records.append(record)
    http = public_read("/atlas/", secure=False)
    if (
        http["status"] not in {301, 302, 307, 308}
        or urljoin("http://" + urlsplit(ORIGIN).netloc + "/atlas/", http["location"] or "")
        != ORIGIN + "/atlas/"
    ):
        raise ValueError("HTTP is not upgraded to approved HTTPS")
    records.append(http)
    return {
        "origin": ORIGIN,
        "verified_at": datetime.now(UTC).isoformat(),
        "strict_tls": True,
        "canonical_graph_verified": True,
        "records": records,
        "provider_dispatches": 0,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["offline", "package", "verify-public"])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.action == "package":
        if args.output is None:
            parser.error("package requires --output pointing to a new archive")
        result = package(args.output)
    else:
        result = verify_local() if args.action == "offline" else verify_public()
    if args.output and args.action != "package":
        with args.output.open("xb") as stream:
            stream.write(encode(result) + b"\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
