# crawl-complete-06

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 44,
  "started_at_utc": "2026-10-12T07:19:13.882605+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "a94bb04fc1198c67065084e7100a895ddf9c40e1cecec505c5d4f5f2dfab230f",
  "wire_bytes": 1385,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "status": "completed",
    "completed": 2,
    "total": 2,
    "creditsUsed": 2,
    "expiresAt": "2026-10-13T07:19:14.000Z",
    "data": [
      {
        "markdown": "# Atlas fixture alpha\n\nfixture: alpha; revision: 1; synthetic-price: 12\n\n [Second fixture](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html) Test button\n\nidle",
        "metadata": {
          "title": "Atlas synthetic fixture",
          "language": "en",
          "scrapeId": "01a12efa-92ba-7522-97e9-275055aa327d",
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
        "markdown": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.htmlhttps://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html",
        "metadata": {
          "scrapeId": "01a12efa-92e8-7450-a83e-c701026a3e95",
          "sourceURL": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/sitemap.xml",
          "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/sitemap.xml",
          "statusCode": 200,
          "contentType": "application/xml",
          "proxyUsed": "basic",
          "cacheState": "hit",
          "cachedAt": "2026-10-12T07:18:38.410Z",
          "creditsUsed": 1
        }
      }
    ],
    "createdAt": "2026-10-12T07:18:55.692Z",
    "completedAt": "2026-10-12T07:18:56.849Z",
    "duration": 1.157
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:19:14.576846+00:00",
  "duration_seconds": 0.692
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
