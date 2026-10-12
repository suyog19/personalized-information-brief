# batch-partial-04

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 61,
  "started_at_utc": "2026-10-12T07:20:19.979606+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "f582fd4c3d3852858cdad8e13460ab520ab51aca7db42ee4fe17a611833bab90",
  "wire_bytes": 1471,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "status": "scraping",
    "completed": 2,
    "total": 2,
    "creditsUsed": 2,
    "expiresAt": "2026-10-13T07:20:20.000Z",
    "next": "https://api.firecrawl.dev/v2/batch/scrape/01a12efb-c0c1-77b2-8351-6331f0f74953",
    "data": [
      {
        "markdown": "# Atlas fixture alpha\n\nfixture: alpha; revision: 1; synthetic-price: 12\n\n [Second fixture](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html) Test button\n\nidle",
        "metadata": {
          "language": "en",
          "title": "Atlas synthetic fixture",
          "scrapeId": "01a12efb-c0ec-7109-ad1f-efa0279db03e",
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
          "title": "Atlas fixture not found",
          "language": "en",
          "scrapeId": "01a12efb-c0ec-7109-ad1f-f11b5fb32f0b",
          "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/missing.html",
          "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/missing.html",
          "statusCode": 404,
          "error": "Not Found",
          "contentType": "text/html; charset=utf-8",
          "timezone": "America/New_York",
          "proxyUsed": "basic",
          "cacheState": "miss",
          "indexId": "7a926df9-0d8d-4990-8b03-16ad8d4f9f66",
          "creditsUsed": 1
        }
      }
    ],
    "createdAt": "2026-10-12T07:20:13.288Z",
    "duration": 7.279
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:20:20.706701+00:00",
  "duration_seconds": 0.704
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
