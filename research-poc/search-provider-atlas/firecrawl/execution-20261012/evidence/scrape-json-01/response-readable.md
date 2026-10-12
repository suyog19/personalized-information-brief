# scrape-json-01

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 5,
  "started_at_utc": "2026-10-12T07:18:07.800673+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "c245678e20217699ff2d17381f0d8091002b804854e7f21eabd6e3853f66444f",
  "wire_bytes": 507,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "data": {
      "metadata": {
        "title": "Atlas synthetic fixture",
        "language": "en",
        "scrapeId": "01a12ef9-d905-76fa-9d1e-a91f2ad7a653",
        "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "statusCode": 200,
        "contentType": "text/html; charset=utf-8",
        "proxyUsed": "basic",
        "cacheState": "hit",
        "cachedAt": "2026-10-12T07:17:57.196Z",
        "creditsUsed": 5,
        "concurrencyLimited": false
      },
      "json": {
        "fixture": "alpha"
      }
    }
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:18:09.371449+00:00",
  "duration_seconds": 1.569
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
