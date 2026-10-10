"""Public source capture only. No API credential or billable operation."""

from __future__ import annotations

import ast
import base64
import hashlib
import io
import json
import re
import tarfile
import urllib.request
import zipfile
from typing import Any

import yaml
from controls import ROOT, digest, now, save

MCP_SHA = "c58e4ad254608952606f09a40934ab6cca65bfad"
SKILLS_SHA = "1f1594c4250bb5cc97e69db78af3757cf2c8bc32"
DOCS = {
    "pricing": "docs/getting-started/pricing",
    "search-quickstart": "docs/search/quickstart",
    "fast-search": "docs/search/fast-search",
    "date-filters": "docs/search/filters/date-time-filters",
    "language-filter": "docs/search/filters/language-filter",
    "domain-filter": "docs/search/filters/domain-filter",
    "agent-web-search": "docs/agent-api/tools/web-search",
    "agent-fetch": "docs/agent-api/tools/fetch-url",
    "hosted-mcp": "docs/getting-started/integrations/mcp-server",
    "search-sdk": "docs/search-sdk/overview",
    "sdk-configuration": "docs/sdk/configuration",
    "sdk-overview": "docs/sdk/overview",
    "privacy": "docs/resources/privacy-security",
    "rate-limits": "docs/admin/rate-limits-usage-tiers",
}
SPECS = {
    "search": "search-post",
    "agent": "agent-post",
    "embeddings": "embeddings-post",
    "contextualized-embeddings": "contextualized-embeddings-post",
    "decisions": "decisions-post",
    "orchestrator-chat": "gateway-chat-completions-post",
    "orchestrator-responses": "gateway-responses-post",
    "orchestrator-messages": "gateway-messages-post",
    "orchestrator-models": "gateway-models-get",
}


def fetch(name, url, level="DOC"):
    stamp = now()
    req = urllib.request.Request(url, headers={"User-Agent": "PII-Atlas-Public-Discovery/0.1"})
    with urllib.request.urlopen(req, timeout=30) as response:
        body = response.read(12_000_001)
        if len(body) > 12_000_000:
            raise ValueError("source size bound")
        manifest = {
            "source_url": url,
            "retrieved_at": stamp,
            "http_status": response.status,
            "evidence_level": level,
            "wire_sha256": digest(body),
            "wire_bytes": len(body),
            "raw_storage": ".local only; public source, not Search results",
        }
    local = ROOT / ".local" / (name + ".source")
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_bytes(body)
    return body, manifest


def functional(value):
    if isinstance(value, dict):
        return {
            k: functional(v)
            for k, v in value.items()
            if k not in ("description", "summary", "example", "examples", "externalDocs")
        }
    if isinstance(value, list):
        return [functional(v) for v in value]
    return value


def capture_docs():
    if not (ROOT / "schemas/documentation-index.json").exists():
        body, manifest = fetch("documentation-index", "https://docs.perplexity.ai/llms.txt")
        urls = re.findall(r"https://docs\.perplexity\.ai/[^)\s]+", body.decode())
        manifest["definitions_sha256"] = save(
            ROOT / "schemas/documentation-index.json", {"urls": urls}
        )
        save(ROOT / "schemas/documentation-index-manifest.json", manifest)
    for name, path in DOCS.items():
        if (ROOT / "schemas" / (name + "-manifest.json")).exists():
            continue
        url = "https://docs.perplexity.ai/" + path + ".md"
        try:
            body, manifest = fetch(name, url)
        except Exception as e:
            save(
                ROOT / "schemas" / (name + "-manifest.json"),
                {
                    "source_url": url,
                    "retrieved_at": now(),
                    "evidence_level": "UNVERIFIED",
                    "error_class": type(e).__name__,
                },
            )
            continue
        if name == "pricing":
            text = body.decode()
            required = ["$5.00", "$1.00", "not for each query", "no additional token-based charges"]
            if not all(x in text for x in required):
                raise ValueError("pricing no longer supports fixed bound; stop")
            rates = {
                "standard_usd": "0.005",
                "fast_usd": "0.001",
                "unit": "successful_request",
                "multi_query_same_unit": True,
                "token_charges": False,
            }
            manifest["admission_sha256"] = save(ROOT / "schemas/pricing-admission.json", rates)
            manifest["review"] = "Search pricing section; rates apply to POST /search only"
        save(ROOT / "schemas" / (name + "-manifest.json"), manifest)
    for name, route in SPECS.items():
        if (ROOT / "schemas" / (name + "-manifest.json")).exists():
            continue
        body, manifest = fetch(name, "https://docs.perplexity.ai/api-reference/" + route + ".md")
        match = re.search(r"````yaml[^\n]*\n(.*?)\n````", body.decode(), re.S)
        if not match:
            raise ValueError("missing machine-readable OpenAPI")
        spec = functional(yaml.safe_load(match[1]))
        manifest["definitions_sha256"] = save(ROOT / "schemas" / (name + "-openapi.json"), spec)
        manifest["transformation"] = "Functional OpenAPI; prose and examples omitted"
        save(ROOT / "schemas" / (name + "-manifest.json"), manifest)
    for name, url in {
        "search-addendum": "https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service-search",
        "api-terms": "https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service",
    }.items():
        if (ROOT / "schemas" / (name + "-manifest.json")).exists():
            continue
        try:
            _, manifest = fetch(name, url)
        except Exception as e:
            manifest = {
                "source_url": url,
                "retrieved_at": now(),
                "evidence_level": "UNVERIFIED",
                "error_class": type(e).__name__,
                "note": "Direct capture blocked; browser review noted in source-reference.md",
            }
        save(ROOT / "schemas" / (name + "-manifest.json"), manifest)


def capture_sources():
    for repo, sha, name in [
        ("modelcontextprotocol", MCP_SHA, "mcp"),
        ("api-platform-developers", SKILLS_SHA, "skills"),
    ]:
        url = f"https://api.github.com/repos/perplexityai/{repo}/git/trees/{sha}?recursive=1"
        body, manifest = fetch(name + "-tree", url, "SRC")
        tree = json.loads(body)
        paths = [item["path"] for item in tree["tree"] if item["type"] == "blob"]
        manifest["definitions_sha256"] = save(
            ROOT / "schemas" / (name + "-tree.json"), {"commit": sha, "paths": paths}
        )
        save(ROOT / "schemas" / (name + "-tree-manifest.json"), manifest)
        selected = (
            [
                "src/server.ts",
                "src/types.ts",
                "src/validation.ts",
                "src/index.ts",
                "src/http.ts",
                "package.json",
                "LICENSE",
            ]
            if name == "mcp"
            else [p for p in paths if p.endswith("SKILL.md")] + ["mcp.json", "LICENSE"]
        )
        definitions = {}
        sources = {}
        for path in selected:
            url = f"https://raw.githubusercontent.com/perplexityai/{repo}/{sha}/{path}"
            body, sources[path] = fetch(name + "-" + path.replace("/", "-"), url, "SRC")
            # Licensed source definitions retained; skills are inventoried, not activated.
            definitions[path] = (
                body.decode()
                if name == "mcp" or path in ("LICENSE", "mcp.json")
                else {
                    "sha256": digest(body),
                    "frontmatter": body.decode().split("---")[1],
                    "headings": re.findall(r"^#+ (.*)$", body.decode(), re.M),
                }
            )
        save(
            ROOT / "schemas" / (name + "-source-definitions.json"),
            {"commit": sha, "definitions": definitions, "sources": sources},
        )
    body, manifest = fetch(
        "mcp-npm", "https://registry.npmjs.org/@perplexity-ai/mcp-server/1.3.0", "SRC"
    )
    package = json.loads(body)
    archive, archive_manifest = fetch("mcp-package", package["dist"]["tarball"], "SRC")
    expected = package["dist"]["integrity"].split("sha512-")[1]
    if base64.b64encode(hashlib.sha512(archive).digest()).decode() != expected:
        raise ValueError("npm integrity mismatch")
    manifest["package_wire"] = archive_manifest
    manifest["definitions_sha256"] = save(ROOT / "schemas/mcp-npm.json", package)
    save(ROOT / "schemas/mcp-npm-manifest.json", manifest)


def capture_sdks():
    body, manifest = fetch("python-release", "https://pypi.org/pypi/perplexityai/json", "SRC")
    release = json.loads(body)
    wheel = next(x for x in release["urls"] if x["filename"].endswith(".whl"))
    archive, wire = fetch("python-wheel", wheel["url"], "SRC")
    if digest(archive) != wheel["digests"]["sha256"]:
        raise ValueError("wheel integrity")
    definitions: dict[str, Any] = {}
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        for path in z.namelist():
            if path.endswith(".py") and any(
                s in path for s in ("/search", "web_search", "fetch_url", "_constants")
            ):
                source = z.read(path).decode()
                tree = ast.parse(source)
                definitions[path] = {
                    "source_sha256": digest(source.encode()),
                    "signatures": [
                        ast.unparse(n).split("\n")[0]
                        for n in ast.walk(tree)
                        if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
                    ],
                    "types_and_assignments": [
                        ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.AnnAssign)
                    ],
                    "retry_constants": re.findall(r"^.*(?:DEFAULT_MAX_RETRIES).*$", source, re.M),
                }
            if "license" in path.lower():
                definitions[path] = z.read(path).decode()
    manifest.update(version=release["info"]["version"], wheel=wire)
    manifest["definitions_sha256"] = save(ROOT / "schemas/python-sdk-definitions.json", definitions)
    save(ROOT / "schemas/python-sdk-manifest.json", manifest)
    body, manifest = fetch(
        "typescript-release",
        "https://registry.npmjs.org/@perplexity-ai/perplexity_ai/latest",
        "SRC",
    )
    release = json.loads(body)
    archive, wire = fetch("typescript-package", release["dist"]["tarball"], "SRC")
    integrity = base64.b64encode(hashlib.sha512(archive).digest()).decode()
    if release["dist"]["integrity"] != "sha512-" + integrity:
        raise ValueError("typescript package integrity")
    definitions = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for member in tar.getmembers():
            if member.isfile() and (
                member.name.endswith("search.d.ts")
                or member.name.endswith("LICENSE")
                or member.name.endswith("internal/constants.mjs")
            ):
                stream = tar.extractfile(member)
                if stream:
                    definitions[member.name] = stream.read().decode()
    manifest.update(version=release["version"], package=wire)
    manifest["definitions_sha256"] = save(
        ROOT / "schemas/typescript-sdk-definitions.json", definitions
    )
    save(ROOT / "schemas/typescript-sdk-manifest.json", manifest)


def capture_supplemental_sdks():
    if not (ROOT / "schemas/search-sdk-release-manifest.json").exists():
        body, manifest = fetch(
            "search-sdk-release", "https://pypi.org/pypi/pplx-srch-sdk/json", "SRC"
        )
        release = json.loads(body)
        wheel = next(x for x in release["urls"] if x["filename"].endswith(".whl"))
        archive, wire = fetch("search-sdk-wheel", wheel["url"], "SRC")
        if digest(archive) != wheel["digests"]["sha256"]:
            raise ValueError("Search SDK wheel integrity")
        definitions = {}
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            for path in z.namelist():
                if path.endswith(".py"):
                    source = z.read(path).decode()
                    tree = ast.parse(source)
                    definitions[path] = {
                        "source_sha256": digest(source.encode()),
                        "classes": [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)],
                        "signatures": [
                            ast.unparse(n).split("\n")[0]
                            for n in ast.walk(tree)
                            if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)
                        ],
                    }
        manifest.update(version=release["info"]["version"], wheel=wire)
        manifest["definitions_sha256"] = save(
            ROOT / "schemas/search-sdk-definitions.json", definitions
        )
        save(ROOT / "schemas/search-sdk-release-manifest.json", manifest)
    if not (ROOT / "schemas/typescript-interface-audit.json").exists():
        with tarfile.open(ROOT / ".local/typescript-package.source", mode="r:gz") as tar:
            member = tar.extractfile("package/dist/generated/api.d.ts")
            client_member = tar.extractfile("package/src/client.ts")
            if member is None or client_member is None:
                raise ValueError("missing TypeScript source")
            text, client = member.read().decode(), client_member.read().decode()
        declarations = {}
        for name in [
            "ApiSearchRequestInput",
            "ApiSearchRequestOutput",
            "ApiSearchResponseInput",
            "ApiSearchResponseOutput",
            "ApiSearchPageInput",
            "ApiSearchPageOutput",
        ]:
            match = re.search(r"export type " + name + r" = \{.*?^\};", text, re.S | re.M)
            if not match:
                raise ValueError("missing Search type alias")
            declarations[name] = match.group()
        save(
            ROOT / "schemas/typescript-interface-audit.json",
            {
                "retrieved_at": now(),
                "package_sha256": digest((ROOT / ".local/typescript-package.source").read_bytes()),
                "generated_source_sha256": digest(text.encode()),
                "declarations": declarations,
                "retry_source_sha256": digest(client.encode()),
                "retry_default": "this.maxRetries = options.maxRetries ?? 2;",
                "source_path": "package/src/client.ts",
                "license_reference": "typescript-sdk-definitions.json package/LICENSE",
            },
        )


def main():
    capture_docs()
    if not (ROOT / "schemas/mcp-npm-manifest.json").exists():
        capture_sources()
    if not (ROOT / "schemas/typescript-sdk-manifest.json").exists():
        capture_sdks()
    capture_supplemental_sdks()
    if not (ROOT / "plan.json").exists():
        save(ROOT / "plan.json", __import__("workbench").plan())
    print("Public REST/SDK/MCP definitions captured; no API credential used.")


if __name__ == "__main__":
    main()
