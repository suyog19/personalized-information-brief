"""Write exact synthetic proposed bodies, never request.json execution artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).parent


def main() -> None:
    cases: list[dict[str, Any]] = []

    def add(
        name: str,
        endpoint: str,
        body: dict[str, Any],
        contract: str | None,
        schema: str | None,
        blocked: str,
        observation: str,
    ) -> None:
        case: dict[str, Any] = {
            "id": name,
            "level": "PROPOSED",
            "admission": "BLOCKED",
            "method": "POST",
            "endpoint_template": endpoint,
            "body": body,
            "blocker": blocked,
            "expected_observation": observation,
            "attempts": 1,
            "automatic_retry": False,
        }
        if contract:
            case.update(contract="contracts/" + contract, schema=schema)
        cases.append(case)

    gemini = "generativelanguage-v1beta-public-discovery.json"
    cloud = "discovery--discoveries--aiplatform.v1.json"
    search = "discovery--discoveries--discoveryengine.v1.json"
    base = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": "Find the official public definition of a leap year. Cite sources."}
                ],
            }
        ],
        "generationConfig": {
            "candidateCount": 1,
            "maxOutputTokens": 1024,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    add(
        "gemini-grounding",
        "v1beta/models/gemini-2.5-flash:generateContent",
        {**base, "tools": [{"googleSearch": {}}]},
        gemini,
        "GenerateContentRequest",
        "approval, paid sandbox entitlement, attribution/publication rights, internal query bound",
        "finish reason, spans, support indices, suggestions, model usage and observed queries",
    )
    add(
        "gemini-grounding-utc",
        "v1beta/models/gemini-2.5-flash:generateContent",
        {
            **base,
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": (
                                "Find the official public definition of "
                                "Coordinated Universal Time. "
                                "Cite sources."
                            )
                        }
                    ],
                }
            ],
            "tools": [{"googleSearch": {}}],
        },
        gemini,
        "GenerateContentRequest",
        "approval, account/model support, query bound and display/publication rights",
        "distinct prompt; grounding support/suggestions/queries/usage",
    )
    add(
        "url-context",
        "v1beta/models/gemini-2.5-flash:generateContent",
        {
            **base,
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Read https://owned-synthetic.example.invalid/atlas.html "
                                "and report its fixture marker."
                            )
                        }
                    ]
                }
            ],
            "tools": [{"urlContext": {}}],
        },
        gemini,
        "GenerateContentRequest",
        "owned real public HTTPS URL binding + authority + input-token bound",
        "retrievedUrl/status; correct synthetic marker; usage; no unsupported nested crawl claim",
    )
    add(
        "file-store",
        "v1beta/fileSearchStores",
        {"displayName": "atlas-owned-synthetic"},
        gemini,
        "FileSearchStore",
        "approval + exact project/store identity/cleanup plan",
        "returned immutable store name; ownership and pre-creation absence",
    )
    add(
        "file-import",
        "v1beta/{STORE}:importFile",
        {
            "fileName": "files/offline-synthetic",
            "customMetadata": [{"key": "fixture", "stringValue": "atlas"}],
        },
        gemini,
        "ImportFileRequest",
        "owned 2-KiB upload, exact returned file/store names, finite LRO polls",
        "done/error + document identity and indexing accounting",
    )
    add(
        "file-retrieve",
        "v1beta/models/gemini-2.5-flash:generateContent",
        {
            **base,
            "contents": [{"parts": [{"text": "What is the violet fixture marker?"}]}],
            "tools": [
                {
                    "fileSearch": {
                        "fileSearchStoreNames": ["fileSearchStores/offline-synthetic"],
                        "metadataFilter": 'fixture="atlas"',
                        "topK": 2,
                    }
                }
            ],
        },
        gemini,
        "GenerateContentRequest",
        "approval + complete owned store + retrieval/usage cap",
        "owned document citations; usage; content fidelity independently checked",
    )
    add(
        "vertex-grounding",
        "v1/projects/{PROJECT}/locations/{LOCATION}/publishers/google/models/{MODEL}:generateContent",
        {**base, "tools": [{"googleSearch": {}}]},
        cloud,
        "GoogleCloudAiplatformV1GenerateContentRequest",
        "IAM sandbox + model/region/tariff/rights",
        "Cloud grounding/usage; do not equate Developer entitlement",
    )
    add(
        "vertex-custom-search",
        "v1/projects/{PROJECT}/locations/{LOCATION}/publishers/google/models/{MODEL}:generateContent",
        {
            **base,
            "tools": [
                {
                    "retrieval": {
                        "externalApi": {
                            "apiSpec": "SIMPLE_SEARCH",
                            "endpoint": "https://owned-synthetic.example.invalid/v0/search",
                        }
                    }
                }
            ],
        },
        cloud,
        "GoogleCloudAiplatformV1GenerateContentRequest",
        "owned secure endpoint/IAM/key binding + bounded calls",
        "exact delegated query and returned source URIs; endpoint metering distinct",
    )
    add(
        "rag-retrieve",
        "v1/projects/{PROJECT}/locations/{LOCATION}:retrieveContexts",
        {
            "query": {"text": "violet fixture marker", "ragRetrievalConfig": {"topK": 2}},
            "vertexRagStore": {
                "ragResources": [
                    {"ragCorpus": "projects/offline/locations/offline/ragCorpora/offline"}
                ]
            },
        },
        cloud,
        "GoogleCloudAiplatformV1RetrieveContextsRequest",
        "RAG backend quote + corpus/import/delete controls",
        "contexts/source URI/score and backend accounting",
    )
    add(
        "datastore-create",
        "v1/projects/{PROJECT}/locations/global/collections/default_collection/dataStores?dataStoreId={OWNED_ID}",
        {
            "displayName": "atlas-owned-synthetic",
            "industryVertical": "GENERIC",
            "contentConfig": "CONTENT_REQUIRED",
            "solutionTypes": ["SOLUTION_TYPE_SEARCH"],
        },
        search,
        "GoogleCloudDiscoveryengineV1DataStore",
        "General pricing + 30-minute independent cleanup lease",
        "owned resource name/LRO; no subscription",
    )
    add(
        "document-create",
        "v1/{OWNED_BRANCH}/documents?documentId=atlas-violet",
        {
            "id": "atlas-violet",
            "structData": {"title": "Violet policy", "category": "policy", "marker": "VIOLET-17"},
        },
        search,
        "GoogleCloudDiscoveryengineV1Document",
        "schema/import ownership and byte limits",
        "indexed synthetic document identifier",
    )
    add(
        "indexed-search",
        "v1/{OWNED_SERVING_CONFIG}:search",
        {
            "query": "violet policy",
            "pageSize": 2,
            "filter": 'category: ANY("policy")',
            "contentSearchSpec": {"snippetSpec": {"returnSnippet": True}},
        },
        search,
        "GoogleCloudDiscoveryengineV1SearchRequest",
        "approved tiny indexed corpus + schema category indexable",
        "ordered fields, filter correctness, nextPageToken; second page separately held",
    )
    add(
        "extractive-search",
        "v1/{OWNED_SERVING_CONFIG}:search",
        {
            "query": "What is the violet marker?",
            "pageSize": 2,
            "contentSearchSpec": {
                "extractiveContentSpec": {
                    "maxExtractiveAnswerCount": 1,
                    "maxExtractiveSegmentCount": 1,
                }
            },
        },
        search,
        "GoogleCloudDiscoveryengineV1SearchRequest",
        "Enterprise edition + unstructured owned content",
        "extractive answer/segment versus generated content and document attribution",
    )
    add(
        "answer",
        "v1/{OWNED_SERVING_CONFIG}:answer",
        {
            "query": {"text": "What is the violet marker?"},
            "answerGenerationSpec": {"includeCitations": True},
        },
        search,
        "GoogleCloudDiscoveryengineV1AnswerQueryRequest",
        "model/edition/query amplification and storage quote",
        "answer state/text/citations/references/steps",
    )
    add(
        "stream-answer",
        "v1/{OWNED_SERVING_CONFIG}:streamAnswer",
        {
            "query": {"text": "What is the violet marker?"},
            "answerGenerationSpec": {"includeCitations": True},
        },
        search,
        "GoogleCloudDiscoveryengineV1AnswerQueryRequest",
        "finite stream/read budget; disconnect is not cancellation",
        "ordered deltas/final state and citations",
    )
    add(
        "acl-document",
        "v1/{OWNED_ACL_BRANCH}/documents?documentId=atlas-restricted",
        {
            "id": "atlas-restricted",
            "structData": {"title": "Restricted synthetic marker"},
            "aclInfo": {"readers": [{"principals": [{"userId": "sandbox-user-a"}]}]},
        },
        search,
        "GoogleCloudDiscoveryengineV1Document",
        "separate identity sandbox + aclEnabled store",
        "A allow, B deny, revoke A then deny after sync; NOT a local ACL simulation success",
    )
    add(
        "cloudsearch-query",
        "v1/query/search",
        {
            "query": "atlas marker",
            "pageSize": 2,
            "start": 0,
            "requestOptions": {"searchApplicationId": "searchapplications/offline"},
        },
        "discovery--discoveries--cloudsearch.v1.json",
        "SearchRequest",
        "Workspace licensed test tenant + authorized user/scopes",
        "permission-filtered results and hasMoreResults",
    )
    add(
        "places-text",
        "v1/places:searchText",
        {"textQuery": "public library", "pageSize": 1, "languageCode": "en", "regionCode": "US"},
        "discovery--discoveries--places.v1.json",
        "GoogleMapsPlacesV1SearchTextRequest",
        "separate Maps tariff/rights/field-mask approval",
        "ID-only field mask first; no higher SKU expansion; attribution and nextPageToken",
    )
    add(
        "document-ai",
        "v1/projects/{PROJECT}/locations/{LOCATION}/processors/{PROCESSOR}:process",
        {"rawDocument": {"mimeType": "application/pdf", "content": "U1lOVEhFVElDLUZJWFRVUkU="}},
        "discovery--discoveries--documentai.v1.json",
        "GoogleCloudDocumentaiV1ProcessRequest",
        "replace sample base64 with exact owned one-page PDF + processor/version quote",
        "page count/text anchors and usage; sample body is shape-only, not valid PDF",
    )
    add(
        "bigquery",
        "bigquery/v2/projects/{PROJECT}/jobs",
        {
            "jobReference": {"projectId": "offline", "jobId": "atlas-offline", "location": "US"},
            "configuration": {
                "query": {
                    "query": "SELECT 17 AS marker",
                    "useLegacySql": False,
                    "maximumBytesBilled": "10485760",
                }
            },
        },
        "discovery--discoveries--bigquery.v2.json",
        "Job",
        "dedicated dataset/index/vector fixtures and all remote-model meters quoted",
        "job identity/status/statistics; constant SELECT is plumbing, not index/vector quality",
    )
    add(
        "deep-research",
        "v1beta/interactions",
        {
            "agent": "deep-research-preview-04-2026",
            "input": "Research the public calendar definition of leap years.",
            "background": True,
        },
        None,
        None,
        "aggregate model/tool bound, storage/publication rights + Interactions contract",
        "interaction ID/status/steps/citations, bounded polling/cancel/delete; never submit here",
    )
    for name, advanced in [("website-basic", False), ("website-advanced", True)]:
        add(
            name,
            "v1/{OWNED_COLLECTION}/dataStores?dataStoreId={OWNED_ID}"
            "&createAdvancedSiteSearch=" + str(advanced).lower(),
            {
                "displayName": "atlas-owned-website",
                "industryVertical": "GENERIC",
                "contentConfig": "PUBLIC_WEBSITE",
                "solutionTypes": ["SOLUTION_TYPE_SEARCH"],
            },
            search,
            "GoogleCloudDiscoveryengineV1DataStore",
            "owned domain/patterns; Enterprise tariff; advanced verification/page cap",
            "basic Google-index coverage versus advanced indexing LRO",
        )
    add(
        "maps-grounding",
        "v1beta/models/gemini-2.5-flash:generateContent",
        {**base, "tools": [{"googleMaps": {}}]},
        gemini,
        "GenerateContentRequest",
        "separate Maps tariff, geographic scope and rights",
        "Maps links/IDs and usage",
    )
    add(
        "drive-query",
        "drive/v3/files?q=name%3D%27atlas-owned-fixture%27&pageSize=2"
        "&fields=files(id,name),nextPageToken,incompleteSearch&spaces=drive",
        {},
        None,
        None,
        "authorized A/B sandbox identities; owned fixture; no personal Drive",
        "A allow/B deny/revoke A; pagination; metadata only",
    )
    cases[-1]["method"] = "GET"
    add(
        "agentic-stream-answer",
        "v1/{OWNED_SERVING_CONFIG}:streamAnswer",
        {"query": {"text": "What is the violet marker?"}, "enableAgentInvocation": True},
        None,
        None,
        "allowlist; incomplete schema; sessions/IAM and amplification quote",
        "multi-pass traces/source references; finite cleanup",
    )
    add(
        "mcp-catalog",
        "https://developerknowledge.googleapis.com/mcp",
        {"jsonrpc": "2.0", "id": "offline-catalog", "method": "tools/list", "params": {}},
        None,
        None,
        "hosted discovery authority; endpoint/nonbilling/auth/initialization",
        "actual names/schema/protocol; DOC is not DISCOVERED",
    )
    add(
        "bigquery-owned-search",
        "bigquery/v2/projects/{PROJECT}/jobs",
        {
            "jobReference": {
                "projectId": "offline",
                "jobId": "atlas-owned-search",
                "location": "US",
            },
            "configuration": {
                "query": {
                    "query": (
                        "SELECT id FROM `offline.atlas.documents` WHERE SEARCH(text, 'VIOLET')"
                    ),
                    "useLegacySql": False,
                    "maximumBytesBilled": "10485760",
                }
            },
        },
        "discovery--discoveries--bigquery.v2.json",
        "Job",
        "owned table/index lifecycle and scan quote; vector test separately bound",
        "synthetic IDs, index usage statistics and bytes",
    )
    (ROOT / "proposed-cases.json").write_text(
        json.dumps(cases, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    plan = {
        "level": "PROPOSED",
        "admission": "BLOCKED",
        "authorized_micro_usd": 0,
        "proposed_micro_usd": 5_000_000,
        "credit_assumption_micro_usd": 0,
        "holds_micro_usd": {
            "grounded_prompt_one": 500_000,
            "grounded_prompt_two": 500_000,
            "url_context": 500_000,
            "file_retrieval": 500_000,
            "file_index": 10_000,
            "cleanup_and_contingency": 2_990_000,
        },
        "model": "gemini-2.5-flash",
        "pricing_date": "2026-10-12",
        "price_urls": [
            "https://ai.google.dev/gemini-api/docs/pricing",
            "https://ai.google.dev/gemini-api/docs/google-search",
        ],
        "selected_cases": [
            "gemini-grounding",
            "gemini-grounding-utc",
            "url-context",
            "file-store",
            "file-import",
            "file-retrieve",
        ],
        "limits": {
            "generation_calls": 4,
            "max_input_tokens_each": 1_048_576,
            "max_output_tokens_each": 1024,
            "candidate_count": 1,
            "thinking_budget": 0,
            "file_bytes": 2048,
            "file_count": 1,
            "store_count": 1,
            "url_bytes": 4096,
            "url_count": 1,
            "lease_seconds": 1800,
            "lro_poll_count": 10,
            "cleanup_and_absence_calls": 10,
            "internal_search_queries": None,
        },
        "blockers": [
            "No workload authorization",
            "Actual sandbox/model/paid tariff entitlement unknown",
            "Internal search-query maximum not established",
            "Publication/storage rights unresolved",
            "Exact URL/file/project/resource binding and independent cleanup not established",
        ],
        "excluded": [
            "Vertex",
            "Agent Search stores",
            "Workspace",
            "Maps",
            "RAG backend",
            "Deep Research",
            "managed agents",
            "MCP execution",
            "billing activation",
        ],
        "estimate_note": (
            "0.30*1.048576+2.50*0.001024+0.035 = $0.3521328 per grounded prompt "
            "at worst input context; $0.50 hold each. Financial envelope only, "
            "not proven technical fan-out control."
        ),
    }
    (ROOT / "first-plan.json").write_text(
        json.dumps(plan, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (ROOT / "synthetic-corpus.json").write_text(
        json.dumps(
            [
                {
                    "id": "atlas-violet",
                    "title": "Violet policy",
                    "category": "policy",
                    "text": "Violet marker is VIOLET-17.",
                },
                {
                    "id": "atlas-copper",
                    "title": "Copper policy",
                    "category": "policy",
                    "text": "Copper marker is COPPER-23.",
                },
                {
                    "id": "atlas-noise",
                    "title": "Synthetic unrelated",
                    "category": "noise",
                    "text": "An unrelated blue record.",
                },
            ],
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
