# scrape-basic-01

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 2,
  "started_at_utc": "2026-10-12T07:17:55.541304+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "51eccd8555dc09b0694ec8d1e18cd70baa84fa7b2bd379514fb7f1c1221b611d",
  "wire_bytes": 725,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "data": {
      "markdown": "# Atlas fixture alpha\n\nfixture: alpha; revision: 1; synthetic-price: 12\n\n [Second fixture](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html) Test button\n\nidle",
      "metadata": {
        "language": "en",
        "title": "Atlas synthetic fixture",
        "scrapeId": "01a12ef9-aa25-742e-8368-c23d7decb3c7",
        "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "statusCode": 200,
        "contentType": "text/html; charset=utf-8",
        "timezone": "America/New_York",
        "proxyUsed": "basic",
        "cacheState": "miss",
        "indexId": "9eba00f6-8ed7-475f-b193-6c1fad12bb47",
        "creditsUsed": 1,
        "concurrencyLimited": false
      }
    }
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:17:57.206823+00:00",
  "duration_seconds": 1.663
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
