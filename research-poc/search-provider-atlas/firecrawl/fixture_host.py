"""Allowlisted static Pages bundle; independent strict HTTPS fixture verification."""

from __future__ import annotations

import argparse
import hashlib
import json
import socket
import ssl
import urllib.error
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
PROJECT = "firecrawl-atlas-fixture-20261012"
ORIGIN = "https://" + PROJECT + ".pages.dev"
HISTORICAL = {
    "atlas-v1/index.html": "511b9fbd725be7cff269d08288fdc904e21758bce8ff1b63628ba9d5ad8c9581",
    "atlas-v1/page-two.html": "758ab159789516d9738db9c09db6d5b6cae971d5e7ef389c3f85cd80d61c52df",
    "404.html": "759a553fac81dde808fcbf9fa400b2778b9cd1151d691a5b5c036946e24a8ca4",
    "LICENSE": "95c33c377b11ef4652702414eeaaf19866bd16518cacc2df317dd014151685f7",
}


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def assets() -> dict[str, bytes]:
    files = {
        "atlas-v1/" + name: (ROOT / "fixtures" / name).read_bytes()
        for name in ("index.html", "page-two.html")
    }
    for name in ("404.html", "LICENSE"):
        files[name] = (ROOT / "fixtures" / name).read_bytes()
    for name, expected in HISTORICAL.items():
        if sha(files[name]) != expected:
            raise ValueError("historical fixture byte mismatch: " + name)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(
            "  <url><loc>" + ORIGIN + "/atlas-v1/" + name + "</loc></url>\n"
            for name in ("index.html", "page-two.html")
        )
        + "</urlset>\n"
    ).encode()
    files["sitemap.xml"] = files["atlas-v1/sitemap.xml"] = xml
    # Same-project static proxies suppress Pages' default .html canonical redirects.
    files["_redirects"] = (
        b"/atlas-v1/index.html /atlas-v1/ 200\n"
        b"/atlas-v1/page-two.html /atlas-v1/page-two 200\n"
        b"/atlas-v1 /atlas-v1/ 200\n"
    )
    return files


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


def verify() -> dict[str, Any]:
    host = PROJECT + ".pages.dev"
    context = ssl.create_default_context()
    addresses = sorted({a[4][0] for a in socket.getaddrinfo(host, 443)})
    with socket.create_connection((host, 443), timeout=20) as sock:
        with context.wrap_socket(sock, server_hostname=host) as tls:
            cert = tls.getpeercert()
            tls_record = {"version": tls.version(), "certificate": cert}
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        NoRedirect(),
        urllib.request.HTTPSHandler(context=context),
    )
    checks = []
    expected_files = assets()
    targets = {
        "/atlas-v1/index.html": (200, "atlas-v1/index.html"),
        "/atlas-v1/page-two.html": (200, "atlas-v1/page-two.html"),
        "/atlas-v1/": (200, "atlas-v1/index.html"),
        "/atlas-v1": (200, "atlas-v1/index.html"),
        "/sitemap.xml": (200, "sitemap.xml"),
        "/atlas-v1/sitemap.xml": (200, "atlas-v1/sitemap.xml"),
        "/atlas-v1/missing.html": (404, "404.html"),
        "/.git/config": (404, "404.html"),
        "/.env": (404, "404.html"),
        "/CNAME": (404, "404.html"),
    }
    for path, (status, file) in targets.items():
        try:
            response = opener.open(
                urllib.request.Request(
                    ORIGIN + path, headers={"User-Agent": "PII-Atlas-Fixture-Verification/1.0"}
                ),
                timeout=25,
            )
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read(100_000)
            observed = {
                "url": ORIGIN + path,
                "status": response.code,
                "final_url": response.geturl(),
                "location": response.headers.get("Location"),
                "content_type": response.headers.get("Content-Type"),
                "sha256": sha(raw),
                "bytes": len(raw),
                "expected_sha256": sha(expected_files[file]),
            }
            observed["passed"] = (
                response.code == status
                and observed["sha256"] == observed["expected_sha256"]
                and not observed["location"]
                and observed["final_url"] == ORIGIN + path
                and ("xml" if path.endswith("sitemap.xml") else "text/html")
                in str(observed["content_type"])
            )
            checks.append(observed)
    return {
        "observed_at_utc": datetime.now(UTC).isoformat(),
        "origin": ORIGIN,
        "dns_addresses": addresses,
        "strict_tls": tls_record,
        "checks": checks,
        "passed": all(c["passed"] for c in checks),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "verify"))
    args = parser.parse_args()
    if args.command == "build":
        files = assets()
        archive = ROOT / ".local/cloudflare-fixture-20261012.zip"
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as bundle:
            for name, raw in sorted(files.items()):
                bundle.writestr(name, raw)
        record = {
            "project": PROJECT,
            "origin": ORIGIN,
            "mode": "new Direct Upload project",
            "custom_domains": [],
            "git_connection": None,
            "functions": False,
            "files": {name: sha(raw) for name, raw in sorted(files.items())},
            "zip_sha256": sha(archive.read_bytes()),
            "changes": ["sitemap origin binding", "same-project static URL proxies"],
            "historical_content_bytes_preserved": True,
            "protected_sites_modified": False,
        }
        (ROOT / "sources/cloudflare-fixture-manifest-20261012.json").write_text(
            json.dumps(record, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps(record, indent=2))
    else:
        record = verify()
        path = ROOT / "sources/cloudflare-fixture-https-20261012.json"
        with path.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
