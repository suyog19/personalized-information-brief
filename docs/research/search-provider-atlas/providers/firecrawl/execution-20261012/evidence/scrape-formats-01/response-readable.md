# scrape-formats-01

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 8,
  "started_at_utc": "2026-10-12T07:18:09.512761+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "f027b9fc0f1d45630ec6cd1816f76baca5ffb9f917314109691e374fbcbeb1ad",
  "wire_bytes": 1092,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "data": {
      "markdown": "# Atlas fixture alpha\n\nfixture: alpha; revision: 1; synthetic-price: 12\n\n [Second fixture](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html) Test button\n\nidle",
      "metadata": {
        "title": "Atlas synthetic fixture",
        "language": "en",
        "scrapeId": "01a12ef9-e2fe-74c6-9cb2-03bb4c9a8605",
        "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html",
        "statusCode": 200,
        "contentType": "text/html; charset=utf-8",
        "proxyUsed": "basic",
        "cacheState": "hit",
        "cachedAt": "2026-10-12T07:17:57.196Z",
        "creditsUsed": 1,
        "concurrencyLimited": false
      },
      "html": "<!DOCTYPE html><html lang=\"en\">\n<body><main><h1>Atlas fixture alpha</h1><p>fixture: alpha; revision: 1; synthetic-price: 12</p>\n<a href=\"https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html\">Second fixture</a><button>Test button</button>\n<p id=\"state\">idle</p></main>\n</body></html>",
      "links": [
        "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html"
      ]
    }
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:18:11.175214+00:00",
  "duration_seconds": 1.66
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
