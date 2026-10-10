"""Derive structural contracts from public specifications; never execute API operations."""

from __future__ import annotations

import hashlib
import json
import subprocess
from typing import Any

from discovery import LOCAL, ROOT


def structural(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: structural(v)
            for k, v in value.items()
            if k not in {"description", "summary", "example", "examples", "externalDocs"}
        }
    if isinstance(value, list):
        return [structural(v) for v in value]
    return value


def main() -> None:
    directory = ROOT / "schemas"
    directory.mkdir(exist_ok=True)
    for version in ("v2", "v1", "webhooks"):
        url = f"https://docs.firecrawl.dev/api-reference/{version}-openapi.json"
        raw = (LOCAL / hashlib.sha256(url.encode()).hexdigest()).read_bytes()
        spec = json.loads(raw)
        output = {
            "evidence_level": "DOC",
            "source_url": url,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "transformation": "Descriptions/examples omitted; structural declarations retained",
            "specification": structural(spec),
        }
        (directory / f"{version}-contracts.json").write_text(
            json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    repos = []
    for name in ("core", "docs", "mcp", "cli", "skills", "workflows"):
        repo = ROOT / ".local" / f"{name}-source"
        sha = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
        ).strip()
        files = subprocess.check_output(
            ["git", "-C", str(repo), "ls-files"], text=True
        ).splitlines()
        records = [
            {"path": f, "sha256": hashlib.sha256((repo / f).read_bytes()).hexdigest()}
            for f in files
            if (repo / f).is_file()
        ]
        repos.append({"name": name, "commit": sha, "files": records})
    (ROOT / "sources/repositories.json").write_text(json.dumps(repos, indent=2) + "\n")
    rows = []
    spec = json.loads((directory / "v2-contracts.json").read_text(encoding="utf-8"))[
        "specification"
    ]
    for path, item in spec["paths"].items():
        for method, op in item.items():
            if method in {"get", "post", "put", "patch", "delete"}:
                rows.append(
                    {
                        "method": method.upper(),
                        "path": path,
                        "operation_id": op.get("operationId"),
                        "schema_pointer": (
                            f"/paths/{path.replace('~', '~0').replace('/', '~1')}/{method}"
                        ),
                        "status_codes": list(op.get("responses", {})),
                        "evidence_level": "DOC",
                        "live_status": "UNVERIFIED",
                    }
                )
    (directory / "operations.json").write_text(json.dumps(rows, indent=2) + "\n")
    print(
        json.dumps(
            {"operations": len(rows), "repositories": [(r["name"], r["commit"]) for r in repos]}
        )
    )


if __name__ == "__main__":
    main()
