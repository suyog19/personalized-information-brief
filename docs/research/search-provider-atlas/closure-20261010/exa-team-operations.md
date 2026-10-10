# exa-team operation contract index

DOC: functional projection; prose/examples excluded. Resolve nested definitions in [`exa-team-openapi.json`](exa-team-openapi.json). No execution implied.

| Method/path | Parameters | Request schema / required | Responses |
| --- | --- | --- | --- |
| `POST /api-keys` |  | name, rateLimit, budgetCents; required:  | 200, 401, 400 |
| `GET /api-keys` | api_key_id (query) | —; required:  | 200, 400, 401, 403, 404 |
| `GET /api-keys/{id}` | id (path) | —; required:  | 200, 400, 401, 404 |
| `PUT /api-keys/{id}` | id (path) | name, rateLimit, budgetCents; required:  | 200, 401, 403, 404, 400 |
| `DELETE /api-keys/{id}` | id (path) | —; required:  | 200, 401, 403, 404, 400 |
| `GET /api-keys/{id}/usage` | id (path), start_date (query), end_date (query), group_by (query) | —; required:  | 200, 400, 401, 404, 500 |
