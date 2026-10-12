# batch-cancel-04

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 71,
  "started_at_utc": "2026-10-12T07:20:49.950923+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "6f47ec24bd4ecd0b1a915d79212ebd9d04c6f50a5308dfdb8c0a0a29dacde6f1",
  "wire_bytes": 1376,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "status": "cancelled",
    "completed": 2,
    "total": 2,
    "creditsUsed": 2,
    "expiresAt": "2026-10-13T07:20:50.000Z",
    "data": [
      {
        "markdown": "# Atlas fixture alpha\n\nfixture: alpha; revision: 1; synthetic-price: 12\n\n [Second fixture](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html) Test button\n\nidle",
        "metadata": {
          "title": "Atlas synthetic fixture",
          "language": "en",
          "scrapeId": "01a12e[KEY REDACTED]",
          "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
          "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
          "statusCode": 200,
          "contentType": "text/html; charset=utf-8",
          "proxyUsed": "basic",
          "cacheState": "hit",
          "cachedAt": "2026-10-12T07:17:57.196Z",
          "creditsUsed": 1
        }
      },
      {
        "markdown": "# 404\n\nfixture: missing; synthetic-error: not-found",
        "metadata": {
          "language": "en",
          "title": "Atlas fixture not found",
          "scrapeId": "01a12e[KEY REDACTED]",
          "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/missing.html",
          "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/missing.html",
          "statusCode": 404,
          "error": "Not Found",
          "contentType": "text/html; charset=utf-8",
          "proxyUsed": "basic",
          "cacheState": "hit",
          "cachedAt": "2026-10-12T07:20:15.112Z",
          "creditsUsed": 1
        }
      }
    ],
    "createdAt": "2026-10-12T07:20:47.317Z",
    "completedAt": "2026-10-12T07:20:47.815Z",
    "duration": 0.498
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:20:50.700057+00:00",
  "duration_seconds": 0.747
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
