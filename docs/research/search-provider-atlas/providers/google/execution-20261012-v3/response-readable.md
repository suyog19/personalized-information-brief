# Actual Google campaign results

EXECUTED; owned synthetic content only.

| Attempt | HTTP | UTC dispatch |
| --- | --- | --- |
| baseline-generation | 200 | 2026-10-12T05:29:32+00:00 |

## baseline-generation

```json
{
  "violet marker": "VIOLET-17",
  "copper marker": "COPPER-23"
}
```

Reported usage: {"candidatesTokenCount": 35, "promptTokenCount": 32, "promptTokensDetails": "[REDACTED]", "serviceTier": "standard", "totalTokenCount": 67}

| store-create | 200 | 2026-10-12T05:30:30+00:00 |
| upload-start-violet | 200 | 2026-10-12T05:30:30+00:00 |
| upload-final-violet | 200 | 2026-10-12T05:30:31+00:00 |
| import-violet | 200 | 2026-10-12T05:30:34+00:00 |
| poll-violet-0 | 200 | 2026-10-12T05:30:41+00:00 |
| upload-start-copper | 200 | 2026-10-12T05:30:42+00:00 |
| upload-final-copper | 200 | 2026-10-12T05:30:43+00:00 |
| import-copper | 200 | 2026-10-12T05:30:46+00:00 |
| poll-copper-0 | 200 | 2026-10-12T05:30:54+00:00 |
| upload-start-noise | 200 | 2026-10-12T05:30:55+00:00 |
| upload-final-noise | 200 | 2026-10-12T05:30:56+00:00 |
| import-noise | 200 | 2026-10-12T05:30:59+00:00 |
| poll-noise-0 | 200 | 2026-10-12T05:31:06+00:00 |
| file-retrieval | 200 | 2026-10-12T05:31:07+00:00 |

## file-retrieval

The marker in the Violet policy is **VIOLET-17**.

Reported usage: {"candidatesTokenCount": 38, "promptTokenCount": 16, "promptTokensDetails": "[REDACTED]", "serviceTier": "standard", "toolUsePromptTokenCount": 446, "toolUsePromptTokensDetails": "[REDACTED]", "totalTokenCount": 500}

| cleanup-delete-0 | 200 | 2026-10-12T05:31:26+00:00 |
| cleanup-absence-0-0 | 404 | 2026-10-12T05:31:28+00:00 |
| cleanup-absence-0-1 | 404 | 2026-10-12T05:31:29+00:00 |
| cleanup-delete-1 | 200 | 2026-10-12T05:31:31+00:00 |
| cleanup-absence-1-0 | 403 | 2026-10-12T05:31:33+00:00 |
| cleanup-absence-1-1 | 403 | 2026-10-12T05:31:35+00:00 |
| cleanup-delete-2 | 200 | 2026-10-12T05:31:36+00:00 |
| cleanup-absence-2-0 | 403 | 2026-10-12T05:31:38+00:00 |
| cleanup-absence-2-1 | 403 | 2026-10-12T05:31:39+00:00 |
| cleanup-delete-3 | 200 | 2026-10-12T05:31:41+00:00 |
| cleanup-absence-3-0 | 403 | 2026-10-12T05:31:43+00:00 |
| cleanup-absence-3-1 | 403 | 2026-10-12T05:31:44+00:00 |
| cleanup-list-files-0 | 200 | 2026-10-12T05:32:36+00:00 |
| cleanup-list-files-1 | 200 | 2026-10-12T05:32:37+00:00 |
| catalog-gemini-2.5-flash | 200 | 2026-10-12T05:32:43+00:00 |
| catalog-gemini-embedding-001 | 200 | 2026-10-12T05:32:44+00:00 |
| owned-url-generation | 200 | 2026-10-12T05:34:04+00:00 |

## owned-url-generation

Fixture version: ATLAS-URL-20261012-V2
Violet marker: VIOLET-17

Reported usage: {"candidatesTokenCount": 132, "promptTokenCount": 98, "promptTokensDetails": "[REDACTED]", "serviceTier": "standard", "toolUsePromptTokenCount": 452, "toolUsePromptTokensDetails": "[REDACTED]", "totalTokenCount": 682}


## Limits

These tests establish three owned-data generation results and one small File Search lifecycle, not broad retrieval quality or Search grounding.
Store: DELETE 200 and two exact GET 404. Files: DELETE 200; exact GET 403 remains inconclusive; two complete LIST 200 responses omit all three owned handles.
Initial wire-response hashes and exact executed adapter snapshots were not captured. Sanitized machine projections and the private append-only ledger are preserved; no evidence was reconstructed.
Embedding token usage and an invoice are unavailable. The generation tariff equivalent is not an actual charge. Source handles are aliased; thought signatures/response IDs/upload sessions are omitted.
