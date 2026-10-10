# exa operation contract index

DOC: functional projection; prose/examples excluded. Resolve nested definitions in [`exa-openapi.json`](exa-openapi.json). No execution implied.

| Method/path | Parameters | Request schema / required | Responses |
| --- | --- | --- | --- |
| `POST /search` |  | includeDomains, excludeDomains, startPublishedDate, endPublishedDate, numResults, moderation, contents, query, additionalQueries, type, category, userLocation, compliance, outputSchema, objective, userIdentifier, systemPrompt, stream, startCrawlDate, endCrawlDate, includeText, excludeText, context; required: query | 200, 400, 401, 402, 403, 429, 500, 503 |
| `POST /contents` |  | ids, urls, compliance, userIdentifier, text, highlights, extras, livecrawlTimeout, maxAgeHours, snapshotAsOf, subpages, subpageTarget, context, livecrawl, crawledBeforeDate; required:  | 200, 400, 401, 402, 403, 429, 500, 503 |
| `POST /answer` |  | query, stream, text, model, systemPrompt, userLocation, outputSchema, userIdentifier; required: query | 200, 400, 401, 402, 403, 429, 500, 503 |
| `POST /findSimilar` |  | includeDomains, excludeDomains, startPublishedDate, endPublishedDate, numResults, contents, url, category, excludeSourceDomain, startCrawlDate, endCrawlDate, includeText, excludeText; required: url | 200, 400, 401, 402, 403, 429, 500, 503 |
| `POST /monitors` |  | name, search, trigger, outputSchema, metadata, webhook; required: search, webhook | 201, 400, 401, 403, 500 |
| `GET /monitors` | status (query), cursor (query), limit (query), name (query), metadata (query) | —; required:  | 200, 400, 401, 403, 500 |
| `POST /monitors/batch` |  | action, filter, dry_run, limit; required: action, filter | 200, 400, 401, 403, 500 |
| `GET /monitors/{id}` | id (path) | —; required:  | 200, 400, 401, 403, 404, 500 |
| `PATCH /monitors/{id}` | id (path) | name, status, search, trigger, outputSchema, metadata, webhook; required:  | 200, 400, 401, 403, 404, 500 |
| `DELETE /monitors/{id}` | id (path) | —; required:  | 200, 400, 401, 403, 404, 500 |
| `POST /monitors/{id}/trigger` | id (path) | —; required:  | 200, 400, 401, 403, 404, 500 |
| `GET /monitors/{id}/runs` | id (path), cursor (query), limit (query) | —; required:  | 200, 400, 401, 403, 404, 500 |
| `GET /monitors/{id}/runs/{runId}` | id (path), runId (path) | —; required:  | 200, 400, 401, 403, 404, 500 |
| `POST /agent/runs` | Accept (header), Exa-Beta (header) | query, systemPrompt, effort, input, outputSchema, previousRunId, metadata, dataSources, budget, userIdentifier; required: query | 200, 400, 401, 403, 429, 500 |
| `GET /agent/runs` | limit (query), cursor (query) | —; required:  | 200, 400, 401, 403, 500 |
| `GET /agent/runs/{id}` | id (path) | —; required:  | 200, 400, 401, 403, 404, 429, 500 |
| `DELETE /agent/runs/{id}` | id (path) | —; required:  | 200, 400, 401, 403, 404, 429, 500 |
| `POST /agent/runs/{id}/cancel` | id (path) | —; required:  | 200, 400, 401, 403, 404, 429, 500 |
| `POST /agent/runs/{id}/stop` | id (path) | —; required:  | 200, 400, 401, 403, 404, 429, 500 |
| `GET /agent/runs/{id}/events` | id (path), limit (query), cursor (query), Accept (header), Last-Event-ID (header) | —; required:  | 200, 400, 401, 403, 404, 429, 500 |
| `POST /batches` | Exa-Beta (header) | requests, metadata; required: requests | 200, 400, 401, 403, 500 |
| `GET /batches` | cursor (query), limit (query), status (query), Exa-Beta (header) | —; required:  | 200, 400, 401, 403, 500 |
| `GET /batches/{id}` | id (path), Exa-Beta (header) | —; required:  | 200, 400, 401, 403, 404, 500 |
| `DELETE /batches/{id}` | id (path), Exa-Beta (header) | —; required:  | 200, 400, 401, 403, 404, 409, 500 |
| `POST /batches/{id}/cancel` | id (path), Exa-Beta (header) | —; required:  | 200, 400, 401, 403, 404, 409, 500 |
| `GET /v0/teams/me` |  | —; required:  | 200 |
| `POST /v0/websets` |  | title, search, import, enrichments, exclude, externalId, metadata; required:  | 201, 409 |
| `GET /v0/websets` | cursor (query), limit (query), search (query) | —; required:  | 200 |
| `GET /v0/websets/{id}` | id (path), expand (query) | —; required:  | 200, 404 |
| `POST /v0/websets/{id}` | id (path) | metadata, title; required:  | 200, 404 |
| `DELETE /v0/websets/{id}` | id (path) | —; required:  | 200, 404 |
| `POST /v0/websets/{id}/cancel` | id (path) | —; required:  | 200 |
| `POST /v0/websets/{webset}/searches` | webset (path) | count, query, entity, criteria, maxPeoplePerCompany, exclude, scope, recall, behavior, metadata; required: count, query | 200 |
| `GET /v0/websets/{webset}/searches/{id}` | webset (path), id (path) | —; required:  | 200 |
| `POST /v0/websets/{webset}/searches/{id}/cancel` | webset (path), id (path) | —; required:  | 200 |
| `POST /v0/websets/{webset}/enrichments` | webset (path) | format, options, metadata; required: description | 200 |
| `PATCH /v0/websets/{webset}/enrichments/{id}` | webset (path), id (path) | format, options, metadata; required:  | 200 |
| `GET /v0/websets/{webset}/enrichments/{id}` | webset (path), id (path) | —; required:  | 200 |
| `DELETE /v0/websets/{webset}/enrichments/{id}` | webset (path), id (path) | —; required:  | 200 |
| `POST /v0/websets/{webset}/enrichments/{id}/cancel` | webset (path), id (path) | —; required:  | 200 |
| `GET /v0/websets/{webset}/items/{id}` | webset (path), id (path) | —; required:  | 200 |
| `DELETE /v0/websets/{webset}/items/{id}` | webset (path), id (path) | —; required:  | 200 |
| `GET /v0/websets/{webset}/items` | webset (path), cursor (query), limit (query), sourceId (query) | —; required:  | 200 |
| `POST /v0/websets/preview` | search (query) | search; required: search | 200, 422 |
| `POST /v0/monitors` |  | websetId, cadence, behavior, metadata; required: websetId, cadence, behavior | 201 |
| `GET /v0/monitors` | cursor (query), limit (query), websetId (query) | —; required:  | 200 |
| `GET /v0/monitors/{id}` | id (path) | —; required:  | 200 |
| `PATCH /v0/monitors/{id}` | id (path) | metadata, status, cadence, behavior; required:  | 200 |
| `DELETE /v0/monitors/{id}` | id (path) | —; required:  | 200 |
| `GET /v0/monitors/{monitor}/runs` | monitor (path) | —; required:  | 200 |
| `GET /v0/monitors/{monitor}/runs/{id}` | monitor (path), id (path) | —; required:  | 200 |
| `POST /v0/imports` |  | —; required:  | 201 |
| `GET /v0/imports` | cursor (query), limit (query) | —; required:  | 200 |
| `GET /v0/imports/{id}` | id (path) | —; required:  | 200 |
| `PATCH /v0/imports/{id}` | id (path) | metadata, title; required:  | 200 |
| `DELETE /v0/imports/{id}` | id (path) | —; required:  | 200 |
| `POST /v0/webhooks` |  | events, url, metadata; required: events, url | 200 |
| `GET /v0/webhooks` | cursor (query), limit (query) | —; required:  | 200 |
| `GET /v0/webhooks/{id}` | id (path) | —; required:  | 200, 404 |
| `PATCH /v0/webhooks/{id}` | id (path) | events, url, metadata; required:  | 200, 404 |
| `DELETE /v0/webhooks/{id}` | id (path) | —; required:  | 200, 404 |
| `GET /v0/webhooks/{id}/attempts` | id (path), cursor (query), limit (query), eventType (query), successful (query) | —; required:  | 200 |
| `GET /v0/events` | cursor (query), limit (query), types (query), createdBefore (query), createdAfter (query) | —; required:  | 200 |
| `GET /v0/events/{id}` | id (path) | —; required:  | 200, 404 |
