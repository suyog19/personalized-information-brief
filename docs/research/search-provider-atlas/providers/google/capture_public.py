"""Explicit public-document/source capture only; never imports credentials or SDKs."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import urllib.request
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parent / "evidence-20261012"
DOCS = {
    "grounding": "https://ai.google.dev/gemini-api/docs/google-search",
    "pricing": "https://ai.google.dev/gemini-api/docs/pricing",
    "billing": "https://ai.google.dev/gemini-api/docs/billing",
    "url-context": "https://ai.google.dev/gemini-api/docs/url-context",
    "file-search": "https://ai.google.dev/gemini-api/docs/file-search",
    "terms": "https://ai.google.dev/gemini-api/terms",
    "abuse": "https://ai.google.dev/gemini-api/docs/usage-policies",
    "zdr": "https://ai.google.dev/gemini-api/docs/zdr",
    "models": "https://ai.google.dev/gemini-api/docs/models",
    "rate-limits": "https://ai.google.dev/gemini-api/docs/rate-limits",
    "deep-research": "https://ai.google.dev/gemini-api/docs/deep-research",
    "interactions": "https://ai.google.dev/api/interactions-api",
    "maps-grounding": "https://ai.google.dev/gemini-api/docs/maps-grounding",
    "custom-search": "https://developers.google.com/custom-search/v1/overview",
    "agent-search-pricing": "https://cloud.google.com/generative-ai-app-builder/pricing",
    "advanced-features": "https://docs.cloud.google.com/generative-ai-app-builder/docs/about-advanced-features",
    "datastores": "https://docs.cloud.google.com/generative-ai-app-builder/docs/create-datastore-ingest",
    "acl": "https://docs.cloud.google.com/generative-ai-app-builder/docs/data-source-access-control",
    "search": "https://docs.cloud.google.com/generative-ai-app-builder/docs/search",
    "answer": "https://docs.cloud.google.com/generative-ai-app-builder/docs/answer",
    "enterprise": "https://cloud.google.com/gemini-enterprise",
    "enterprise-pricing": "https://cloud.google.com/gemini-enterprise/pricing",
    "connectors": "https://docs.cloud.google.com/gemini/enterprise/docs/connectors-overview",
    "vertex-search": "https://docs.cloud.google.com/vertex-ai/generative-ai/docs/grounding/grounding-with-google-search",
    "vertex-custom": "https://docs.cloud.google.com/vertex-ai/generative-ai/docs/grounding/grounding-with-your-search-api",
    "vertex-pricing": "https://cloud.google.com/vertex-ai/generative-ai/pricing",
    "vertex-governance": "https://docs.cloud.google.com/vertex-ai/generative-ai/docs/data-governance",
    "cloud-terms": "https://cloud.google.com/terms/service-terms",
    "rag": "https://docs.cloud.google.com/vertex-ai/generative-ai/docs/rag-engine/rag-overview",
    "agent-engine": "https://docs.cloud.google.com/agent-builder/agent-engine/overview",
    "adk": "https://google.github.io/adk-docs/tools/built-in-tools/",
    "adk-skills": "https://google.github.io/adk-docs/tutorials/coding-with-ai/",
    "genkit": "https://genkit.dev/docs/plugins/google-genai/",
    "mcp": "https://docs.cloud.google.com/mcp/supported-products",
    "developer-knowledge": "https://developers.google.com/knowledge/api",
    "cloud-search": "https://developers.google.com/workspace/cloud-search/docs/reference/rest",
    "drive": "https://developers.google.com/workspace/drive/api/guides/search-files",
    "places": "https://developers.google.com/maps/documentation/places/web-service/text-search",
    "maps-pricing": "https://developers.google.com/maps/billing-and-pricing/pricing",
    "maps-policies": "https://developers.google.com/maps/documentation/places/web-service/policies",
    "bigquery": "https://docs.cloud.google.com/bigquery/docs/search-intro",
    "bigquery-vector": "https://docs.cloud.google.com/bigquery/docs/vector-search-intro",
    "bigquery-pricing": "https://cloud.google.com/bigquery/pricing",
    "document-ai": "https://cloud.google.com/document-ai/pricing",
    "knowledge-graph": "https://developers.google.com/knowledge-graph",
}
REPOS = {
    "discovery": "googleapis/discovery-artifact-manager",
    "protobuf": "googleapis/googleapis",
    "python-genai": "googleapis/python-genai",
    "js-genai": "googleapis/js-genai",
    "python-discoveryengine": "googleapis/google-cloud-python",
    "adk": "google/adk-python",
    "genkit": "firebase/genkit",
    "gemini-cli": "google-gemini/gemini-cli",
    "mcp-toolbox": "googleapis/genai-toolbox",
}


class Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.words: list[str] = []
        self.links: set[str] = set()
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.skip += 1
        if tag == "a":
            for key, value in attrs:
                if key == "href" and value:
                    self.links.add(value)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self.skip = max(0, self.skip - 1)

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.words.extend(data.split())


def fetch(url: str) -> tuple[bytes, str]:
    request = urllib.request.Request(url, headers={"User-Agent": "Atlas-public-research/0.1"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read(), response.url


def write(name: str, value: object) -> None:
    (ROOT / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def doc(item: tuple[str, str]) -> dict[str, object]:
    name, url = item
    try:
        raw, final = fetch(url)
        parser = Text()
        parser.feed(raw.decode("utf-8", errors="replace"))
        # Full HTML is transient, not redistributed. Links/byte hashes establish capture.
        return {
            "id": name,
            "level": "DOC",
            "url": url,
            "final_url": final,
            "accessed_at": datetime.now(UTC).isoformat(),
            "received_sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw),
            "links": sorted(parser.links),
            "coverage": "public capture; claim mapping and scope classification in dossier",
            "raw_retained": False,
        }
    except Exception as error:
        return {"id": name, "url": url, "level": "INCONCLUSIVE", "error": str(error)}


def main() -> None:
    ROOT.mkdir(exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        write("sources.json", list(pool.map(doc, DOCS.items())))
    revisions = {}
    for name, repo in REPOS.items():
        head, _ = fetch(f"https://api.github.com/repos/{repo}/commits/HEAD")
        commit = json.loads(head)["sha"]
        try:
            release, _ = fetch(f"https://api.github.com/repos/{repo}/releases/latest")
            tag = json.loads(release)["tag_name"]
        except Exception:
            tag = None
        revisions[name] = {
            "repository": repo,
            "commit": commit,
            "latest_release": tag,
            "level": "SRC",
            "accessed_at": datetime.now(UTC).isoformat(),
        }
    write("revisions.json", revisions)
    files = []
    paths = {
        "discovery": [
            f"discoveries/{api}.{version}.json"
            for api, version in [
                ("generativelanguage", "v1beta"),
                ("discoveryengine", "v1"),
                ("discoveryengine", "v1alpha"),
                ("aiplatform", "v1"),
                ("cloudsearch", "v1"),
                ("drive", "v3"),
                ("customsearch", "v1"),
                ("places", "v1"),
                ("bigquery", "v2"),
                ("documentai", "v1"),
            ]
        ],
        "protobuf": [
            "google/cloud/discoveryengine/v1/search_service.proto",
            "google/cloud/discoveryengine/v1/answer_service.proto",
            "google/cloud/aiplatform/v1/tool.proto",
            "google/cloud/aiplatform/v1/vertex_rag_service.proto",
        ],
        "python-genai": ["google/genai/types.py", "google/genai/_api_client.py", "LICENSE"],
        "adk": ["src/google/adk/tools/google_search_tool.py", "LICENSE"],
        "genkit": ["LICENSE"],
    }
    for name, selections in paths.items():
        revision = revisions[name]
        for path in selections:
            url = f"https://raw.githubusercontent.com/{revision['repository']}/{revision['commit']}/{path}"
            filename = name + "--" + path.replace("/", "--")
            try:
                raw, _ = fetch(url)
                (ROOT / filename).write_bytes(raw)
                files.append(
                    {
                        "path": filename,
                        "url": url,
                        "level": "SRC",
                        "sha256": hashlib.sha256(raw).hexdigest(),
                    }
                )
            except Exception as error:
                files.append(
                    {"path": filename, "url": url, "level": "INCONCLUSIVE", "error": str(error)}
                )
    write("source-files.json", files)
    print(json.dumps({"docs": len(DOCS), "repositories": len(revisions), "files": len(files)}))


if __name__ == "__main__":
    main()
