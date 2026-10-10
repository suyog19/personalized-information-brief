# parallel-account operation contract index

DOC: functional projection; prose/examples excluded. Resolve nested definitions in [`parallel-account-openapi.json`](parallel-account-openapi.json). No execution implied.

| Method/path | Parameters | Request schema / required | Responses |
| --- | --- | --- | --- |
| `GET /service/v1/balance` |  | —; required:  | 200 |
| `POST /service/v1/balance/add` |  | amount_cents, idempotency_key; required: amount_cents, idempotency_key | 200, 422 |
| `GET /service/v1/apps` |  | —; required:  | 200 |
| `POST /service/v1/apps` |  | app_name; required: app_name | 200, 422 |
| `DELETE /service/v1/apps/{app_id}` | app_id (path) | —; required:  | 200, 422 |
| `POST /service/v1/apps/{app_id}/keys` | app_id (path) | api_key_name; required: api_key_name | 200, 422 |
| `DELETE /service/v1/apps/{app_id}/keys/{api_key_id}` | app_id (path), api_key_id (path) | —; required:  | 200, 422 |
