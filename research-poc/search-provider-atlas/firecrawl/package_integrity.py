"""Public npm archive verification; never contact a Firecrawl service."""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import tarfile
import urllib.request

from discovery import ROOT


def verify_installed(download: bool = False) -> None:
    rows = json.loads((ROOT / "sources/package-and-legal-register.json").read_bytes())
    for name in ("firecrawl-mcp", "firecrawl"):
        row = next(r for r in rows if f"/{name}/-/" in r["url"])
        archive = ROOT / ".local" / (name + ".tgz")
        if download:
            if not row["url"].startswith("https://registry.npmjs.org/"):
                raise ValueError("registry allowlist violation")
            with urllib.request.urlopen(row["url"], timeout=40) as response:
                archive.write_bytes(response.read())
        raw = archive.read_bytes()
        integrity = "sha512-" + base64.b64encode(hashlib.sha512(raw).digest()).decode()
        if hashlib.sha256(raw).hexdigest() != row["sha256"] or integrity != row["integrity"]:
            raise ValueError("archive pin mismatch")
        installed = ROOT / ".local/mcp/node_modules" / name
        with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tar:
            for member in tar.getmembers():
                if not member.isfile() or not member.name.startswith("package/dist/"):
                    continue
                relative = member.name.removeprefix("package/")
                target = installed / relative
                if not target.resolve().is_relative_to(installed.resolve()):
                    raise ValueError("archive path escape")
                stream = tar.extractfile(member)
                if stream is None or stream.read() != target.read_bytes():
                    raise ValueError("installed code does not match pinned archive")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download-public", action="store_true")
    verify_installed(parser.parse_args().download_public)
    print("Published MCP/SDK code verified byte-for-byte")
