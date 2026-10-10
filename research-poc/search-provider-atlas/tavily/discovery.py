"""Reproduce public source hashes into ignored storage; no service execution."""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
ALLOWED = {
    "docs.tavily.com",
    "www.tavily.com",
    "trust.tavily.com",
    "api.github.com",
    "registry.npmjs.org",
    "files.pythonhosted.org",
    "pypi.org",
}


def fetch_public(url: str) -> bytes:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED or parts.username or parts.password:
        raise ValueError("public source allowlist violation")
    if parts.hostname == "api.github.com" and not parts.path.startswith("/orgs/tavily-ai/"):
        raise ValueError("GitHub metadata scope violation")

    # Redirect destination must also be an allowed public documentation/registry host.
    class PublicRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(
            self,
            req: urllib.request.Request,
            fp: Any,
            code: int,
            msg: str,
            headers: Any,
            newurl: str,
        ) -> urllib.request.Request | None:
            if urlsplit(newurl).hostname not in ALLOWED:
                raise ValueError("unapproved redirect")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), PublicRedirect())
    with opener.open(url, timeout=30) as response:
        return bytes(response.read())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reproduce-public", action="store_true", required=True)
    parser.parse_args()
    target = ROOT / ".local/reproduced-public"
    target.mkdir(parents=True, exist_ok=False)
    rows = json.loads((ROOT / "sources/public-register.json").read_bytes())
    results = []
    for row in rows:
        url = row["url"]
        try:
            raw = fetch_public(url)
            checksum = hashlib.sha256(raw).hexdigest()
            (target / hashlib.sha256(url.encode()).hexdigest()).write_bytes(raw)
            results.append(
                {"url": url, "sha256": checksum, "matches": checksum == row.get("sha256")}
            )
        except (urllib.error.URLError, TimeoutError) as exc:
            results.append({"url": url, "error_type": type(exc).__name__})
    (target / "comparison.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"captures": len(results), "output": str(target)}))


if __name__ == "__main__":
    main()
