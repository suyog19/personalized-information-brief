# scrape-cache-01

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 11,
  "started_at_utc": "2026-10-12T07:18:11.312117+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "fd586170ac65549e6645f146f3031abb0bfeabb19102886cf53a08156ddd2111",
  "wire_bytes": 683,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "data": {
      "markdown": "# Atlas fixture alpha\n\nfixture: alpha; revision: 1; synthetic-price: 12\n\n [Second fixture](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html) Test button\n\nidle",
      "metadata": {
        "title": "Atlas synthetic fixture",
        "language": "en",
        "scrapeId": "01a12ef9-e6d1-730b-9d96-fb870fac802f",
        "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "statusCode": 200,
        "contentType": "text/html; charset=utf-8",
        "proxyUsed": "basic",
        "cacheState": "hit",
        "cachedAt": "2026-10-12T07:17:57.196Z",
        "creditsUsed": 1,
        "concurrencyLimited": false
      }
    }
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:18:12.154406+00:00",
  "duration_seconds": 0.84
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
