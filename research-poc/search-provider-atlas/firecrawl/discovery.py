"""Public documentation only. No API/MCP origins or account credentials."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import re
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".local" / "docs"


def capture(url: str) -> dict[str, object]:
    if urlparse(url).hostname != "docs.firecrawl.dev":
        raise ValueError("public documentation host only")
    name = hashlib.sha256(url.encode()).hexdigest()
    file = LOCAL / name
    LOCAL.mkdir(parents=True, exist_ok=True)
    try:
        if file.exists():
            data = file.read_bytes()
        else:
            # Public GET only. Never receives an API key or payment header.
            with urllib.request.urlopen(url, timeout=40) as response:
                data = response.read(5_000_001)
            if len(data) > 5_000_000:
                raise ValueError("documentation too large")
            file.write_bytes(data)
        return {
            "url": url,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "status": "captured",
            "local": name,
        }
    except Exception as error:
        return {"url": url, "status": "unavailable", "error_type": type(error).__name__}


def main() -> None:
    root = capture("https://docs.firecrawl.dev/llms.txt")
    index = capture("https://docs.firecrawl.dev/_llms/en/v2.md")
    entries = [root, index]
    todo: set[str] = set()
    for row in entries:
        if row["status"] == "captured":
            text = (LOCAL / str(row["local"])).read_text(encoding="utf-8")
            todo.update(re.findall(r"https://docs\.firecrawl\.dev/[^\s)]+", text))
    todo.update(
        {
            "https://docs.firecrawl.dev/api-reference/v2-openapi.json",
            "https://docs.firecrawl.dev/api-reference/webhooks-openapi.json",
            "https://docs.firecrawl.dev/api-reference/v1-openapi.json",
        }
    )
    seen = {str(row["url"]) for row in entries}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        while todo - seen:
            batch = sorted(todo - seen)
            seen.update(batch)
            for row in pool.map(capture, batch):
                entries.append(row)
                if "/_llms/" in str(row["url"]) and row["status"] == "captured":
                    text = (LOCAL / str(row["local"])).read_text(encoding="utf-8")
                    todo.update(re.findall(r"https://docs\.firecrawl\.dev/[^\s)]+", text))
    output = {
        "retrieved_at": datetime.now(UTC).isoformat(),
        "evidence_level": "DOC",
        "scope": "English public documentation; other languages are translations",
        "entries": sorted(entries, key=lambda row: str(row["url"])),
    }
    (ROOT / "sources").mkdir(exist_ok=True)
    (ROOT / "sources/doc-register.json").write_text(json.dumps(output, indent=2) + "\n")
    print(
        json.dumps(
            {
                "captured": sum(e["status"] == "captured" for e in entries),
                "unavailable": [e["url"] for e in entries if e["status"] != "captured"],
            }
        )
    )


if __name__ == "__main__":
    main()
