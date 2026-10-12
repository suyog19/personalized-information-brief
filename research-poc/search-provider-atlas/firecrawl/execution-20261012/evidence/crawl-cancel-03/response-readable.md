# crawl-cancel-03

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 52,
  "started_at_utc": "2026-10-12T07:19:32.145597+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "49d17ab371d702b808b556e56f1c62f0039124b56f712b335954a8a6bd0c2f1b",
  "wire_bytes": 795,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "errors": [
      {
        "id": "01a12efb-1d9a-7662-8f8b-fd3d7a433581",
        "timestamp": "2026-10-12T07:19:32.307Z",
        "url": "https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/sitemap.xml",
        "code": "UNKNOWN_ERROR",
        "error": "An unexpected internal error occurred while processing your request. Error details: \"This scrape was not completed because the parent crawl or batch scrape was cancelled. This happens when you call the cancel endpoint on a crawl or batch scrape, or when the operation is stopped for another reason. Any URLs that were already scraped before cancellation are still available in the results.\". This is typically a temporary issue. Please try your request again. If the problem persists, contact support with your request ID and this error message for investigation."
      }
    ],
    "robotsBlocked": []
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:19:32.827802+00:00",
  "duration_seconds": 0.68
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
