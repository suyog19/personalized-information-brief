"""Public metadata capture only. No SDK/CLI installation or execution."""

import ast
import io
import json
import re
import tarfile
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

from workbench import ROOT, digest, now, save

SOURCES = {
    "latest-openapi": "https://docs.parallel.ai/docs-latest-openapi.json",
    "public-openapi": "https://docs.parallel.ai/public-openapi.json",
    "legacy-openapi": "https://docs.parallel.ai/docs-legacy-openapi.json",
    "account-openapi": "https://api.parallel.ai/account/service/openapi.json",
    "index": "https://docs.parallel.ai/llms.txt",
    "pricing": "https://docs.parallel.ai/getting-started/pricing.md",
    "search-settings": "https://docs.parallel.ai/search/advanced-search-settings.md",
    "extract-settings": "https://docs.parallel.ai/extract/advanced-extract-settings.md",
    "search-mcp": "https://docs.parallel.ai/integrations/mcp/search-mcp.md",
    "task-mcp": "https://docs.parallel.ai/integrations/mcp/task-mcp.md",
    "developer-tools": "https://docs.parallel.ai/integrations/developer-quickstart.md",
    "skills": "https://docs.parallel.ai/integrations/agent-skills.md",
    "cli": "https://docs.parallel.ai/integrations/cli.md",
    "terms": "https://parallel.ai/terms",
    "privacy": "https://parallel.ai/privacy",
    "python-release": "https://pypi.org/pypi/parallel-web/json",
    "typescript-release": "https://registry.npmjs.org/parallel-web/latest",
    "cli-release": "https://registry.npmjs.org/parallel-web-tools/latest",
    "skill-tree": "https://api.github.com/repos/parallel-web/parallel-agent-skills/git/trees/main?recursive=1",
}


def fetch(pair):
    name, url = pair
    if (ROOT / "schemas" / f"{name}-manifest.json").exists():
        return name, None
    started = now()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PII-Atlas-Verification"})
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read(12000000)
            status = r.status
            headers = dict(r.headers)
            resolved = r.url
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        manifest = {
            "evidence_level": "DOC",
            "source_url": url,
            "resolved_url": resolved,
            "retrieved_at": started,
            "http_status": status,
            "raw_sha256": digest(body),
            "bytes": len(body),
            "headers": {
                k: v
                for k, v in headers.items()
                if k.lower() in ("etag", "last-modified", "content-type")
            },
            "installed_or_executed": False,
        }
        if isinstance(data, dict) and "openapi" in data:
            save(ROOT / "schemas" / f"{name}.json", data)
            manifest["version"] = data.get("info")
            manifest["openapi"] = data["openapi"]
        elif name.endswith("release") and data:
            manifest["release"] = data["info"]["version"] if "info" in data else data.get("version")
            manifest["license"] = data.get("license", data.get("info", {}).get("license"))
            manifest["repository"] = data.get(
                "repository", data.get("info", {}).get("project_urls")
            )
        elif name == "skill-tree" and data:
            save(
                ROOT / "schemas/skills-inventory.json",
                {
                    "sha": data.get("sha"),
                    "paths": [
                        x["path"] for x in data.get("tree", []) if x["path"].endswith("SKILL.md")
                    ],
                },
            )
        else:
            text = body.decode("utf-8", errors="replace")
            manifest["headings"] = [
                re.sub("<[^>]+>", "", x) for x in text.splitlines() if x.startswith("#")
            ]
            # Public docs are read locally but not reproduced wholesale in Git.
            (ROOT / ".local").mkdir(exist_ok=True)
            (ROOT / ".local" / f"{name}.txt").write_text(text, encoding="utf-8")
        save(ROOT / "schemas" / f"{name}-manifest.json", manifest)
        return name, data
    except Exception as e:
        save(
            ROOT / "schemas" / f"{name}-manifest.json",
            {
                "source_url": url,
                "retrieved_at": started,
                "capture_error": type(e).__name__,
                "evidence_level": "UNVERIFIED",
            },
        )
        return name, None


def sdk_python(meta):
    wheel = next(x for x in meta["urls"] if x["filename"].endswith(".whl"))
    b = urllib.request.urlopen(wheel["url"], timeout=30).read()
    if digest(b) != wheel["digests"]["sha256"]:
        raise ValueError("wheel checksum")
    out = {
        "version": meta["info"]["version"],
        "wheel_sha256": digest(b),
        "source_url": wheel["url"],
        "retrieved_at": now(),
        "installed_or_executed": False,
        "files": {},
    }
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for f in z.namelist():
            if not f.endswith(".py") or not ("/types/" in f or "/resources/" in f):
                continue
            source = z.read(f)
            tree = ast.parse(source)
            definitions = []
            for n in tree.body:
                if isinstance(n, ast.ClassDef):
                    fields = {}
                    methods = {}
                    for entry in n.body:
                        if isinstance(entry, ast.AnnAssign) and isinstance(entry.target, ast.Name):
                            fields[entry.target.id] = ast.unparse(entry.annotation)
                        if isinstance(
                            entry, (ast.FunctionDef, ast.AsyncFunctionDef)
                        ) and not entry.name.startswith("_"):
                            methods[entry.name] = ast.unparse(entry.args)
                    definitions.append({"class": n.name, "fields": fields, "methods": methods})
            out["files"][f] = {"sha256": digest(source), "definitions": definitions}
    save(ROOT / "schemas/python-sdk-definitions.json", out)


def sdk_ts(meta):
    url = meta["dist"]["tarball"]
    b = urllib.request.urlopen(url, timeout=30).read()
    import hashlib

    if hashlib.sha1(b).hexdigest() != meta["dist"]["shasum"]:
        raise ValueError("npm checksum")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(b), mode="r:gz") as tar:
        for entry in tar:
            if entry.name.endswith(".d.ts") and "/resources/" in entry.name:
                f = tar.extractfile(entry)
                if f:
                    source = f.read()
                    files[entry.name] = {"sha256": digest(source), "declarations": source.decode()}
    save(
        ROOT / "schemas/typescript-sdk-definitions.json",
        {
            "version": meta["version"],
            "source_url": url,
            "archive_sha256": digest(b),
            "npm_sha1_verified": True,
            "retrieved_at": now(),
            "installed_or_executed": False,
            "files": files,
        },
    )


def inventory():
    s = json.loads((ROOT / "schemas/latest-openapi.json").read_text())
    rows = []
    for path, ops in s["paths"].items():
        for method, v in ops.items():
            if method not in ("get", "post", "delete", "patch", "put"):
                continue
            rows.append(
                {
                    "path": path,
                    "method": method,
                    "operation_id": v.get("operationId"),
                    "summary": v.get("summary"),
                    "parameters": v.get("parameters", []),
                    "request": v.get("requestBody"),
                    "responses": v.get("responses"),
                }
            )
    save(
        ROOT / "schemas/operation-inventory.json",
        {
            "version": s["info"]["version"],
            "source": "latest-openapi.json",
            "operations": rows,
            "schemas": s["components"]["schemas"],
        },
    )


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = dict(pool.map(fetch, SOURCES.items()))
    if results.get("python-release"):
        sdk_python(results["python-release"])
    if results.get("typescript-release"):
        sdk_ts(results["typescript-release"])
    if not (ROOT / "schemas/operation-inventory.json").exists():
        inventory()
    print("Public schema/source capture complete; no provider operations or SDK execution.")
