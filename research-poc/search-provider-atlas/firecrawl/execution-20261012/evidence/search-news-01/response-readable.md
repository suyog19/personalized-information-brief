# search-news-01

Actual single-attempt REST observation.

```json
{
  "ledger_request_seq": 20,
  "started_at_utc": "2026-10-12T07:18:27.488594+00:00",
  "rights": "factual-metadata-only",
  "http_status": 200,
  "wire_sha256": "13e7500c11372dfdac4398bb9c5444168e5daac9bbc3f052ff784313acc611e7",
  "wire_bytes": 666,
  "content_type": "application/json; charset=utf-8",
  "response": {
    "success": true,
    "data": {
      "news": [
        {
          "url": "https://gigazine.net/gsc_news/en/20261007-example-com/"
        }
      ]
    },
    "creditsUsed": 2,
    "id": "01a12efa-25fe-729e-b831-a5bcdf16662e"
  },
  "provider_success": true,
  "finished_at_utc": "2026-10-12T07:18:29.269312+00:00",
  "duration_seconds": 1.779
}
```

HTTP success and provider success are distinct from extraction quality. Third-party excerpts/images are omitted; owned CC0 content may be retained.
