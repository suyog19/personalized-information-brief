"""Offline Microsoft dossier integrity; no network or provider dependencies."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence-20261011"


def references(value: Any, document: dict[str, Any], examples: Path) -> int:
    count = 0
    if isinstance(value, dict):
        if "$ref" in value:
            ref = value["$ref"]
            if isinstance(ref, str) and ref.startswith("./examples/"):
                if not (examples / ref.removeprefix("./examples/")).is_file():
                    raise ValueError(f"missing example: {ref}")
            elif not isinstance(ref, str) or not ref.startswith("#/"):
                raise ValueError(f"unsupported reference: {ref}")
            else:
                target: Any = document
                for part in ref[2:].split("/"):
                    target = target[part.replace("~1", "/").replace("~0", "~")]
            count += 1
        for item in value.values():
            count += references(item, document, examples)
    elif isinstance(value, list):
        for item in value:
            count += references(item, document, examples)
    return count


def verify() -> dict[str, int]:
    manifest = json.loads((EVIDENCE / "source-manifest.json").read_text(encoding="utf-8"))
    paths = set()
    for item in manifest:
        path = (EVIDENCE / item["path"]).resolve()
        if not path.is_relative_to(EVIDENCE.resolve()) or path in paths:
            raise ValueError("unsafe or duplicate artifact path")
        paths.add(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"hash mismatch: {path.name}")
        if item["level"] != "SRC" or not re.fullmatch(r"[0-9a-f]{40}", item["revision"]):
            raise ValueError("source provenance")
    expected = []
    refs = 0
    for version in ("2026-04-01", "2026-08-01-preview"):
        document = json.loads(
            (EVIDENCE / f"contracts/search-{version}.json").read_text(encoding="utf-8")
        )
        refs += references(document, document, EVIDENCE / "contracts" / version / "examples")
        for route, methods in document["paths"].items():
            for method, operation in methods.items():
                if method in {"get", "post", "put", "patch", "delete"}:
                    expected.append(
                        {
                            "version": version,
                            "method": method.upper(),
                            "route": route,
                            "operation_id": operation.get("operationId"),
                            "parameters": operation.get("parameters", []),
                            "responses": operation.get("responses", {}),
                            "security": operation.get("security", document.get("security", [])),
                        }
                    )
    actual = json.loads((EVIDENCE / "contracts/operations.json").read_text(encoding="utf-8"))
    if actual != expected:
        raise ValueError("operation index diverges from source")
    docs = json.loads((EVIDENCE / "docs-register.json").read_text(encoding="utf-8"))
    if len({row["id"] for row in docs}) != len(docs):
        raise ValueError("duplicate documentation IDs")
    for row in docs:
        if row["auth"] != "none" or row["level"] not in {"DOC", "INCONCLUSIVE"}:
            raise ValueError("incorrect documentation evidence")
        if row["level"] == "DOC" and row.get("status") != 200:
            raise ValueError("DOC must have a successful public capture")
    links = 0
    for page in [*ROOT.glob("*.md"), EVIDENCE / "README.md"]:
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://", "#")):
                continue
            path = (page.parent / target.split("#")[0]).resolve()
            if not path.exists():
                raise ValueError(f"broken local link in {page.name}: {target}")
            links += 1
    return {"source_artifacts": len(paths), "operations": len(actual), "refs": refs, "links": links}


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
