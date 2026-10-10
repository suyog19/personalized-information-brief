"""Capture public Brave specifications/source; never call paid endpoints."""

from __future__ import annotations

import concurrent.futures
import json
import re
import urllib.request

from controls import ROOT, digest, now, save

BASE = "https://api-dashboard.search.brave.com"
REFERENCES = {
    "llm-get": "/api-reference/ai/llm_context/get",
    "llm-post": "/api-reference/ai/llm_context/post",
    "web-get": "/api-reference/web/search/get",
    "web-post": "/api-reference/web/search/post",
    "news-get": "/api-reference/news/news_search/get",
    "news-post": "/api-reference/news/news_search/post",
    "images": "/api-reference/images/image_search",
    "videos-get": "/api-reference/videos/video_search/get",
    "videos-post": "/api-reference/videos/video_search/post",
    "places": "/api-reference/web/place_search",
    "suggest": "/api-reference/other/suggestions",
    "spellcheck": "/api-reference/other/spell_check",
    "answers": "/api-reference/ai/answers",
    "local-pois": "/api-reference/web/local_pois",
    "local-descriptions": "/api-reference/web/poi_descriptions",
    "rich": "/api-reference/web/rich_search",
}
SOURCES = {
    **{k: BASE + v for k, v in REFERENCES.items()},
    "pricing": BASE + "/documentation/pricing",
    "terms": BASE + "/terms-of-service",
    "privacy": BASE + "/privacy-policy",
    "goggles": BASE + "/documentation/resources/goggles",
    "skills": BASE + "/documentation/resources/skills",
    "authentication": BASE + "/documentation/guides/authentication",
    "llm-guide": BASE + "/documentation/services/llm-context",
    "place-guide": BASE + "/documentation/services/place-search",
    "answers-guide": BASE + "/documentation/services/grounding",
    "integrations": "https://brave.com/search/api/tools/",
    "mcp-npm": "https://registry.npmjs.org/@brave/brave-search-mcp-server/2.1.4",
    "skills-tree": "https://api.github.com/repos/brave/brave-search-skills/git/trees/main?recursive=1",
    "mcp-tree": "https://api.github.com/repos/brave/brave-search-mcp-server/git/trees/v2.1.4?recursive=1",
}


def fetch(pair):
    name, url = pair
    target = ROOT / "schemas" / f"{name}-manifest.json"
    if target.exists():
        return name, None
    stamp = now()
    req = urllib.request.Request(url, headers={"User-Agent": "PII-Atlas-Brave-Verification/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read(12_000_001)
            if len(body) > 12_000_000:
                raise ValueError("public source body cap")
            manifest = {
                "source_url": url,
                "resolved_url": r.url,
                "retrieved_at": stamp,
                "http_status": r.status,
                "raw_sha256": digest(body),
                "bytes": len(body),
                "evidence_level": "DOC",
                "paid_operation": False,
            }
        local = ROOT / ".local" / "public"
        local.mkdir(parents=True, exist_ok=True)
        (local / f"{name}.txt").write_bytes(body)
        if name in REFERENCES:
            text = body.decode()
            match = re.search(r'markdownContent:("(?:[^"\\]|\\.)*")', text)
            if not match:
                raise ValueError("missing rendered reference data")
            md = json.loads(match[1])
            # Record factual specification tables, not documentation prose or examples.
            sections: dict[str, list[list[str]]] = {}
            section = ""
            for line in md.splitlines():
                if line.startswith("#"):
                    section = line.lstrip("# ")
                elif line.startswith("| `"):
                    parts = [x.strip().strip("`") for x in line.strip("|").split("|")]
                    width = 5 if len(parts) == 6 else 2
                    sections.setdefault(section, []).append(parts[:width])
            endpoint = re.search(r"`(GET|POST)` `([^`]+)`", md)
            spec = {
                "source_url": url,
                "source_sha256": manifest["raw_sha256"],
                "extraction": "factual names/types/constraints; descriptions and examples omitted",
                "method": endpoint[1] if endpoint else None,
                "path": endpoint[2] if endpoint else None,
                "tables": sections,
            }
            manifest["specification_sha256"] = save(ROOT / "schemas" / f"{name}.json", spec)
        elif name in ("mcp-npm", "skills-tree", "mcp-tree"):
            data = json.loads(body)
            if name.endswith("tree"):
                data = {
                    "sha": data["sha"],
                    "paths": [x["path"] for x in data["tree"] if x["type"] == "blob"],
                    "source_url": url,
                }
            save(ROOT / "schemas" / f"{name}.json", data)
        save(target, manifest)
        return name, manifest["http_status"]
    except (OSError, ValueError) as e:
        save(
            target,
            {
                "source_url": url,
                "retrieved_at": stamp,
                "evidence_level": "UNVERIFIED",
                "error_class": type(e).__name__,
            },
        )
        return name, type(e).__name__


def source_inventory():
    files = {}
    upstream = ROOT / ".local/upstream"
    for p in sorted(upstream.rglob("*")):
        if p.is_file():
            files[p.relative_to(upstream).as_posix()] = digest(p.read_bytes())
    save(
        ROOT / "schemas/mcp-source-audit.json",
        {
            "evidence_level": "SRC",
            "version": "2.1.4",
            "commit": "8bcb302657b0f072612c2f3e53182ff17912013c",
            "sha256": files,
            "web_call_path": ["src/tools/web/index.ts", "src/BraveAPI/index.ts"],
            "web_request_count": 1,
            "web_automatic_retries": 0,
            "summarizer_poll_attempts": 20,
            "summarizer_executed": False,
            "local_fanout": "web + localPois + localDescriptions; not authorized",
            "fetch_redirect_policy": "Node fetch default follow; upstream unchanged",
            "http_service": "not started",
            "source_license": "MIT",
        },
    )
    # MIT source types/schema definitions retained with their original license notice.
    definitions = {
        k: (upstream / k).read_text(encoding="utf-8")
        for k in files
        if k.endswith("types.ts") or "/schemas/" in k or k.endswith("params.ts")
    }
    save(
        ROOT / "schemas/mcp-source-definitions.json",
        {
            "version": "2.1.4",
            "commit": "8bcb302657b0f072612c2f3e53182ff17912013c",
            "license": "MIT",
            "copyright": "Brave Software, Inc.; see upstream LICENSE",
            "files": definitions,
        },
    )


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        print(json.dumps(dict(pool.map(fetch, SOURCES.items())), indent=2))
    if not (ROOT / "schemas/mcp-source-audit.json").exists():
        source_inventory()
