# batch-partial-03

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 60,
  "started_at_utc": "2026-10-12T07:20:14.156987+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "5705b3e52037c7072db88265edbf7f1062a1eb9d6f149db733371a03e05de4c1",
  "wire_bytes": 908,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "status": "scraping",
    "completed": 1,
    "total": 2,
    "creditsUsed": 1,
    "expiresAt": "2026-10-13T07:20:14.000Z",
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
      }
    ],
    "createdAt": "2026-10-12T07:20:13.288Z",
    "duration": 1.442
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:20:14.886503+00:00",
  "duration_seconds": 0.727
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
