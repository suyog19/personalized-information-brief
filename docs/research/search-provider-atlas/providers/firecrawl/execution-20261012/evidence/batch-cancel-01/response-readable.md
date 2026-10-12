# batch-cancel-01

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 66,
  "started_at_utc": "2026-10-12T07:20:46.638849+00:00",
  "rights": "owned-synthetic",
  "http_status": 200,
  "wire_sha256": "fd73061626b5ac7e122f77b5692f654bf1e61ffd602ee8b067f1b371d1e7b7af",
  "wire_bytes": 164,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "id": "01a12e[KEY REDACTED]",
    "url": "https://api.firecrawl.dev/v2/batch/scrape/01a12e[KEY REDACTED]",
    "invalidURLs": []
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:20:47.498347+00:00",
  "duration_seconds": 0.857
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
