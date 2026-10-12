"""Verify frozen live projections without importing or dispatching any transport."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path


def verify(root: Path | None = None) -> None:
    root = root or Path(__file__).parent / "executed-20261012-v3"
    manifest = json.loads((root / "manifest.json").read_bytes())
    original = subprocess.check_output(
        [
            "git",
            "show",
            "718e0521b72e26a21e2641d3ac095e304eae293a:"
            "research-poc/search-provider-atlas/google/executed-20261012-v3/manifest.json",
        ],
        cwd=Path(__file__).parent,
    )
    if (root / "manifest.json").read_bytes() != original:
        raise ValueError("sealed historical execution manifest changed")
    files = {p.name for p in root.iterdir() if p.is_file()} - {"manifest.json"}
    if files != set(manifest["files"]) or manifest["level"] != "EXECUTED":
        raise ValueError("execution evidence membership/level")
    for name, digest in manifest["files"].items():
        raw = (root / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("execution evidence integrity")
        if re.search(rb"AIza[\w-]{20,}|AQ\.[A-Za-z0-9._-]{20,}", raw):
            raise ValueError("credential pattern in execution projection")
    pairs = json.loads((root / "request-response.json").read_bytes())
    summary = json.loads((root / "reconciliation.json").read_bytes())
    if len(pairs) != summary["requests"] or len({p["id"] for p in pairs}) != len(pairs):
        raise ValueError("operation identity/count drift")
    if summary["source_ledger_head"] != manifest["source_ledger_head"]:
        raise ValueError("source ledger linkage")
    if summary["retained_reservations_micro_usd"] > summary["gross_ceiling_micro_usd"]:
        raise ValueError("aggregate exposure breach")
    observed = {"prompt": 0, "tool_use_prompt": 0, "candidates": 0, "total": 0}
    for pair in pairs:
        usage = pair["response"].get("usageMetadata", {})
        for meter, field in [
            ("prompt", "promptTokenCount"),
            ("tool_use_prompt", "toolUsePromptTokenCount"),
            ("candidates", "candidatesTokenCount"),
            ("total", "totalTokenCount"),
        ]:
            observed[meter] += usage.get(field, 0)
    if observed != summary["token_totals_reported"]:
        raise ValueError("provider usage reconciliation drift")
    by_id = {p["id"]: p for p in pairs}
    url = by_id["owned-url-generation"]["response"]["candidates"][0]
    if (
        url["urlContextMetadata"]["urlMetadata"][0]["urlRetrievalStatus"]
        != "URL_RETRIEVAL_STATUS_SUCCESS"
    ):
        raise ValueError("URL execution claim mismatch")
    for index in range(4):
        if by_id[f"cleanup-delete-{index}"]["http_status"] != 200:
            raise ValueError("delete claim mismatch")
        expected = 404 if index == 0 else 403
        for observation in range(2):
            if by_id[f"cleanup-absence-{index}-{observation}"]["http_status"] != expected:
                raise ValueError("absence observation drift; do not hide 403")
    for index in range(2):
        listing = by_id[f"cleanup-list-files-{index}"]
        if listing["http_status"] != 200 or listing["response"].get("files"):
            raise ValueError("complete empty listing claim mismatch")
    print(f"{len(pairs)} real attempts, aggregate usage and cleanup projection integrity verified")


if __name__ == "__main__":
    verify()
