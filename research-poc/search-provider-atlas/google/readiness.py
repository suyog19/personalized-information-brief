"""Finite first-tranche proposals and owned fixtures. Offline only; never dispatch."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
MODEL = "gemini-3.5-flash-lite"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def generation_bound(
    input_tokens: int,
    output_tokens: int,
    *,
    grounded_prompts: int = 0,
    internal_queries: int | None = None,
    per_query: bool = False,
) -> int:
    """Integer micro-USD at the selected $0.30/$2.50 per-million token tariff.

    Output budget here uses the full 65,536 model output ceiling as extra reserve,
    even though dispatch would request only 1,024 including thoughts. Zero quota
    discounts; legacy grounding is $0.035/prompt. New grounding needs a query cap.
    """
    for n in [input_tokens, output_tokens, grounded_prompts]:
        if type(n) is not int or n < 0:
            raise ValueError("finite nonnegative integers required")
    if per_query and (type(internal_queries) is not int or internal_queries < 0):
        raise ValueError("per-query grounding excluded without finite internal query maximum")
    token_cost = (3 * input_tokens + 25 * output_tokens + 9) // 10
    return token_cost + (
        14_000 * (internal_queries or 0) if per_query else 35_000 * grounded_prompts
    )


def validate_owned_origin(origin: str) -> None:
    parsed = urlsplit(origin)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.port not in {None, 443}
        or parsed.path not in {"", "/"}
    ):
        raise ValueError("exact public owned HTTPS origin required")
    if (
        parsed.hostname.endswith((".invalid", ".localhost", ".local"))
        or parsed.hostname == "localhost"
    ):
        raise ValueError("public fixture host not bound")
    # This validates shape only, not ownership, DNS, public reachability or robots.


def write(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def prepare() -> None:
    folder = ROOT / "fixtures-v0.2"
    folder.mkdir(exist_ok=True)
    html = (
        b'<!doctype html><html lang="en"><meta charset="utf-8">'
        b'<meta name="robots" content="index,follow"><title>Owned Atlas fixture</title>'
        b"<h1>Owned synthetic Atlas policy</h1><p>Fixture version: ATLAS-URL-20261012-V2.</p>"
        b"<p>The violet policy marker is VIOLET-17. The copper policy marker is COPPER-23.</p>"
        b"<p>This is investigator-owned synthetic content for a bounded retrieval test.</p>"
        b"</html>\n"
    )
    web_file = folder / f"atlas-{digest(html)[:16]}.html"
    web_file.write_bytes(html)
    records = [
        ("violet.txt", "Violet policy\nCategory: policy\nMarker: VIOLET-17\n"),
        ("copper.txt", "Copper policy\nCategory: policy\nMarker: COPPER-23\n"),
        ("noise.txt", "Unrelated synthetic record\nCategory: noise\nMarker: BLUE-99\n"),
    ]
    for name, text in records:
        (folder / name).write_bytes(text.encode())
    files = {
        p.name: {"sha256": digest(p.read_bytes()), "bytes": len(p.read_bytes())}
        for p in folder.iterdir()
        if p.is_file() and p.name != "manifest.json"
    }
    write(
        folder / "manifest.json",
        {
            "rights": "investigator-owned synthetic; permission to publish",
            "published": False,
            "public_https_origin": None,
            "files": files,
        },
    )
    config = {
        "candidateCount": 1,
        "maxOutputTokens": 1024,
        "thinkingConfig": {"thinkingLevel": "MINIMAL", "includeThoughts": False},
    }
    url_body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": "Read https://OWNED_HOST/"
                        + web_file.name
                        + ". Report the fixture version and violet marker using only that page."
                    }
                ],
            }
        ],
        "tools": [{"urlContext": {}}],
        "generationConfig": config,
    }
    retrieval_body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": "What is the marker in the Violet policy? Cite the owned document."}
                ],
            }
        ],
        "tools": [
            {
                "fileSearch": {
                    "fileSearchStoreNames": ["fileSearchStores/RETURNED_OWNED_STORE"],
                    "metadataFilter": 'category="policy"',
                    "topK": 2,
                }
            }
        ],
        "generationConfig": config,
    }
    basket: list[dict[str, Any]] = [
        {
            "id": "owned-url-v2",
            "method": "POST",
            "path": f"v1beta/models/{MODEL}:generateContent",
            "schema": "GenerateContentRequest",
            "body": url_body,
            "attempts": 1,
            "hold_micro_usd": 500_000,
            "binding_required": "actual owned HTTPS origin",
        },
        {
            "id": "owned-store-v2",
            "method": "POST",
            "path": "v1beta/fileSearchStores",
            "schema": "FileSearchStore",
            "body": {
                "displayName": "atlas-owned-v2",
                "embeddingModel": "models/gemini-embedding-001",
            },
            "attempts": 1,
        },
        {
            "id": "owned-retrieve-v2",
            "method": "POST",
            "path": f"v1beta/models/{MODEL}:generateContent",
            "schema": "GenerateContentRequest",
            "body": retrieval_body,
            "attempts": 1,
            "hold_micro_usd": 500_000,
            "binding_required": "exact owned returned store, successful three imports",
        },
    ]
    for name, _ in records:
        basket.append(
            {
                "id": "import-" + name[:-4],
                "method": "POST",
                "path": "v1beta/{RETURNED_OWNED_STORE}:importFile",
                "schema": "ImportFileRequest",
                "body": {
                    "fileName": "files/RETURNED_OWNED_" + name[:-4].upper(),
                    "customMetadata": [
                        {
                            "key": "category",
                            "stringValue": "noise" if name == "noise.txt" else "policy",
                        }
                    ],
                    "chunkingConfig": {
                        "whiteSpaceConfig": {"maxTokensPerChunk": 200, "maxOverlapTokens": 0}
                    },
                },
                "attempts": 1,
                "fixture": "fixtures-v0.2/" + name,
            }
        )
    write(ROOT / "first-tranche-basket-v0.2.json", basket)
    maximum = generation_bound(1_048_576, 65_536)
    plan = {
        "version": "0.2",
        "level": "PROPOSED",
        "admission": "BLOCKED",
        "authorized_micro_usd": 0,
        "proposed_micro_usd": 5_000_000,
        "credit_assumption_micro_usd": 0,
        "model": MODEL,
        "legacy_2_5": {
            "eligibility": (
                "Public docs restrict prior active users; dedicated UI advertises 5 RPM/20 RPD. "
                "Actual legacy acceptance unexecuted; rights gate unresolved."
            ),
            "per_prompt_grounding_cost_is_finite": True,
            "internal_query_count_capped": False,
            "included": False,
        },
        "selected_cases": [r["id"] for r in basket],
        "holds_micro_usd": {
            "owned_url": 500_000,
            "owned_file_retrieval": 500_000,
            "owned_indexing": 10_000,
            "cleanup_and_contingency": 3_990_000,
        },
        "generation_bound_each_micro_usd": maximum,
        "indexing_bound": {
            "maximum_ascii_bytes": 2048,
            "embedding_model": "gemini-embedding-001",
            "tariff_usd_per_million_tokens": "0.15",
            "overlap_tokens": 0,
            "upper_embedding_tokens": 4096,
            "upper_cost_micro_usd": 615,
            "note": "includes 2x raw-byte allowance; no multimodal or optional enrichment",
        },
        "limits": {
            "generation_calls": 2,
            "candidate_count": 1,
            "max_output_tokens": 1024,
            "reservation_input_tokens_each": 1_048_576,
            "reservation_output_tokens_each": 65_536,
            "file_count": 3,
            "store_count": 1,
            "file_ascii_bytes_total": sum(len(t.encode()) for _, t in records),
            "url_bytes": len(html),
            "url_count": 1,
            "lease_seconds": 1800,
            "lro_polls_total": 12,
            "file_upload_requests": 3,
            "imports": 3,
            "cleanup_calls_reserved": 16,
            "automatic_retries": 0,
            "internal_search_queries": 0,
            "provider_request_ceiling": 42,
        },
        "excluded": [
            "Google Search grounding on per-query models",
            "Gemini 2.5 without verified legacy entitlement",
            "Maps",
            "Deep Research",
            "Interactions/background/store",
            "other projects",
            "billing activation",
        ],
        "blockers": [
            "No workload approval",
            "Exact endpoint/tool acceptance unexecuted; sandbox/key/Free tier verified through UI",
            "Owned HTTPS origin publication/binding",
            "Independent cleanup process not activated",
            "File Search indexing entitlement and tokenizer/embedding bound acceptance",
        ],
        "rights_policy": {
            "input": "owned synthetic only",
            "owned_output": "reviewed sanitized/private evidence",
            "search_grounding": "excluded; no grounded text/URL/excerpt collection or analysis",
            "private_raw_retention_days": 7,
            "private_raw_is_optional": True,
        },
        "financial_status": "list-price envelope; no provider hard cash cap; prefer Free tier",
        "transport": "offline only; dispatcher remains disabled",
    }
    write(ROOT / "first-tranche-plan-v0.2.json", plan)


def verify() -> None:
    manifest = json.loads((ROOT / "readiness-integrity.json").read_bytes())
    for name, checksum in manifest.items():
        if digest((ROOT / name).read_bytes()) != checksum:
            raise ValueError(f"readiness integrity: {name}")
    plan = json.loads((ROOT / "first-tranche-plan-v0.2.json").read_bytes())
    if (
        plan["authorized_micro_usd"] != 0
        or sum(plan["holds_micro_usd"].values()) != 5_000_000
        or plan["limits"]["internal_search_queries"] != 0
    ):
        raise ValueError("authority, finance or excluded grounding drift")
    print("First-tranche v0.2 proposal verified; no executable workload authority")


if __name__ == "__main__":
    import sys

    if "--prepare" in sys.argv:
        prepare()
    else:
        verify()
