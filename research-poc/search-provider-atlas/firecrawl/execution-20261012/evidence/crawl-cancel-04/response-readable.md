# crawl-cancel-04

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 53,
  "started_at_utc": "2026-10-12T07:19:32.842438+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "73a8c2b026f71d89a6055348334bd2ae8208d563a7b39ed292b8a594e2b74c19",
  "wire_bytes": 1036,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "status": "cancelled",
    "completed": 1,
    "total": 1,
    "creditsUsed": 1,
    "expiresAt": "2026-10-13T07:19:33.000Z",
    "data": [
      {
        "markdown": "# Atlas fixture alpha\n\nfixture: alpha; revision: 1; synthetic-price: 12\n\n [Second fixture](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html) Test button\n\nidle",
        "metadata": {
          "title": "Atlas synthetic fixture",
          "language": "en",
          "scrapeId": "01a12efb-1d84-71e4-b4e3-c50256a85f48",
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
    "createdAt": "2026-10-12T07:19:31.180Z",
    "completedAt": "2026-10-12T07:19:32.309Z",
    "duration": 1.129,
    "warning": "Only 1 result(s) found. For broader coverage, try crawling with crawlEntireDomain=true or start from a higher-level path like firecrawl-atlas-fixture-20261012.pages.dev"
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:19:33.582419+00:00",
  "duration_seconds": 0.736
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
