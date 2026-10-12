# Firecrawl v2 operation contract appendix

Captured 2026-10-10. DOC only; none of these operations was dispatched.
Base `https://api.firecrawl.dev/v2`. Structural definitions, nested fields, defaults, unions, security and response codes are preserved in [v2-structural-contracts.json](v2-structural-contracts.json). Prose/examples are omitted; absence of a constraint is not a fabricated default. The source URL and original-byte SHA-256 are in that file. Missing products are reconciled in the operational dossier.

## POST `/monitor`

Responses: 200, 400.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `name` | True | string; maxLength=256 |
| `schedule` | True | object; fields=cron, text, timezone |
| `webhook` | False | object; fields=url, headers, metadata, events |
| `notification` | False | object; fields=email |
| `targets` | True | array[oneOf(object; fields=id, type, urls, scrapeOptions, object; fields=id, type, url, crawlOptions, scrapeOptions, object; fields=id, type, queries, searchWindow, maxResults, includeDomains, excludeDomains)]; minItems=1; maxItems=50 |
| `retentionDays` | False | integer; default=30; minimum=1; maximum=365 |
| `goal` | False | string; maxLength=2000; nullable=true |
| `judgeEnabled` | False | boolean |

Response `200` / `application/json`: object; fields=success, data.

## GET `/monitor`

Responses: 200.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `limit` | query | False | integer; default=25; minimum=1; maximum=100 |
| `offset` | query | False | integer; default=0; minimum=0 |

Response `200` / `application/json`: object; fields=success, data.

## GET `/monitor/{monitorId}`

Responses: 200, 404.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `monitorId` | path | True | string; format="uuid" |

Response `200` / `application/json`: object; fields=success, data.

## PATCH `/monitor/{monitorId}`

Responses: 200, 404.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `name` | False | string; maxLength=256 |
| `schedule` | False | object; fields=cron, text, timezone |
| `webhook` | False | object; fields=url, headers, metadata, events |
| `notification` | False | object; fields=email |
| `targets` | False | array[oneOf(object; fields=id, type, urls, scrapeOptions, object; fields=id, type, url, crawlOptions, scrapeOptions, object; fields=id, type, queries, searchWindow, maxResults, includeDomains, excludeDomains)]; minItems=1; maxItems=50 |
| `retentionDays` | False | integer; minimum=1; maximum=365 |
| `goal` | False | string; maxLength=2000; nullable=true |
| `judgeEnabled` | False | boolean |
| `status` | False | string; enum=["active", "paused"] |

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `monitorId` | path | True | string; format="uuid" |

Response `200` / `application/json`: object; fields=success, data.

## DELETE `/monitor/{monitorId}`

Responses: 200, 404.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `monitorId` | path | True | string; format="uuid" |

Response `200` / `application/json`: object; fields=success.

## POST `/monitor/{monitorId}/run`

Responses: 200, 409.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `monitorId` | path | True | string; format="uuid" |

Response `200` / `application/json`: object; fields=success, id, data.

## GET `/monitor/{monitorId}/checks`

Responses: 200.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `monitorId` | path | True | string; format="uuid" |
| `limit` | query | False | integer; default=25; minimum=1; maximum=100 |
| `offset` | query | False | integer; default=0; minimum=0 |
| `status` | query | False | string; enum=["queued", "running", "completed", "failed", "partial", "skipped_overlap", "skipped_no_credits"] |

Response `200` / `application/json`: object; fields=success, data.

## GET `/monitor/{monitorId}/checks/{checkId}`

Responses: 200, 404.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `monitorId` | path | True | string; format="uuid" |
| `checkId` | path | True | string; format="uuid" |
| `limit` | query | False | integer; default=25; minimum=1; maximum=100 |
| `skip` | query | False | integer; default=0; minimum=0 |
| `status` | query | False | string; enum=["same", "new", "changed", "removed", "error"] |

Response `200` / `application/json`: object; fields=success, next, data.

## POST `/scrape`

Responses: 200, 400, 402, 403, 404, 409, 429, 500, 503.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `url` | True | string; format="uri" |
| `formats` | False | array[oneOf(object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, fullPage, quality, viewport, object; fields=type, schema, prompt, checkPromptInjection, object; fields=type, modes, schema, prompt, tag, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, question, object; fields=type, query)]; default=["markdown"] |
| `onlyMainContent` | False | boolean; default=true |
| `onlyCleanContent` | False | boolean; default=false |
| `includeTags` | False | array[string] |
| `excludeTags` | False | array[string] |
| `maxAge` | False | integer; default=172800000 |
| `minAge` | False | integer |
| `headers` | False | object |
| `waitFor` | False | integer; default=0 |
| `mobile` | False | boolean; default=false |
| `skipTlsVerification` | False | boolean; default=true |
| `timeout` | False | integer; default=60000; minimum=1000; maximum=300000 |
| `parsers` | False | array[oneOf(object; fields=type, mode, maxPages, pages, blocks, pageMarkers)]; default=["pdf"] |
| `actions` | False | array[oneOf(oneOf(object; fields=type, milliseconds, object; fields=type, selector), object; fields=type, fullPage, quality, viewport, object; fields=type, selector, all, object; fields=type, text, object; fields=type, key, object; fields=type, direction, selector, object; fields=type, object; fields=type, script, object; fields=type, format, landscape, scale)] |
| `location` | False | object; fields=country, languages |
| `removeBase64Images` | False | boolean; default=true |
| `blockAds` | False | boolean; default=true |
| `proxy` | False | string; enum=["basic", "enhanced", "auto"]; default="auto" |
| `storeInCache` | False | boolean; default=true |
| `lockdown` | False | boolean; default=false |
| `checkPromptInjection` | False | boolean; default=false |
| `redactPII` | False | oneOf(boolean, object; fields=mode, entities, replaceStyle) |
| `profile` | False | object; fields=name, saveChanges |
| `threatProtection` | False | object; fields=mode, riskScoreThreshold, blacklist, whitelist, blockedTlds, failurePolicy |
| `auditMetadata` | False | object; fields=username |
| `zeroDataRetention` | False | boolean; default=false |
| `alexandria` | False | oneOf(object; fields=provider, capability, options, array[object; fields=provider, capability, options]; minItems=1; maxItems=10) |
| `domainTools` | False | boolean; default=false |

Response `200` / `application/json`: oneOf(object; fields=success, data, object; fields=success, scrape_id, data).

## POST `/scrape/{jobId}/interact`

Responses: 200, 400, 402, 403, 404, 409, 410, 429, 502.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `code` | True | string; minLength=1; maxLength=100000 |
| `language` | False | string; enum=["python", "node", "bash"]; default="node" |
| `timeout` | False | integer; default=30; minimum=1; maximum=300 |
| `origin` | False | string |

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `jobId` | path | True | string; format="uuid" |

Response `200` / `application/json`: object; fields=success, cdpUrl, liveViewUrl, interactiveLiveViewUrl, output, stdout, result, stderr, exitCode, killed, error.

## DELETE `/scrape/{jobId}/interact`

Responses: 200, 403, 404.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `jobId` | path | True | string; format="uuid" |

Response `200` / `application/json`: object; fields=success.

## POST `/parse`

Responses: 200, 400, 402, 429, 500.

Request content: `multipart/form-data`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `file` | True | string; format="binary" |
| `options` | False | object; fields=formats, onlyMainContent, includeTags, excludeTags, headers, timeout, parsers, skipTlsVerification, removeBase64Images, blockAds, checkPromptInjection, redactPII, proxy, origin, integration, auditMetadata, zeroDataRetention |

Response `200` / `application/json`: object; fields=success, data.

## GET `/parse/formats`

Responses: 200, 401.

Response `200` / `application/json`: object; fields=success, data.

## POST `/batch/scrape`

Responses: 200, 402, 429, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `urls` | True | array[string; format="uri"] |
| `webhook` | False | object; fields=url, headers, metadata, events |
| `maxConcurrency` | False | integer |
| `ignoreInvalidURLs` | False | boolean; default=true |
| `formats` | False | array[oneOf(object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, fullPage, quality, viewport, object; fields=type, schema, prompt, checkPromptInjection, object; fields=type, modes, schema, prompt, tag, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, object; fields=type, question, object; fields=type, query)]; default=["markdown"] |
| `onlyMainContent` | False | boolean; default=true |
| `onlyCleanContent` | False | boolean; default=false |
| `includeTags` | False | array[string] |
| `excludeTags` | False | array[string] |
| `maxAge` | False | integer; default=172800000 |
| `minAge` | False | integer |
| `headers` | False | object |
| `waitFor` | False | integer; default=0 |
| `mobile` | False | boolean; default=false |
| `skipTlsVerification` | False | boolean; default=true |
| `timeout` | False | integer; default=60000; minimum=1000; maximum=300000 |
| `parsers` | False | array[oneOf(object; fields=type, mode, maxPages, pages, blocks, pageMarkers)]; default=["pdf"] |
| `actions` | False | array[oneOf(oneOf(object; fields=type, milliseconds, object; fields=type, selector), object; fields=type, fullPage, quality, viewport, object; fields=type, selector, all, object; fields=type, text, object; fields=type, key, object; fields=type, direction, selector, object; fields=type, object; fields=type, script, object; fields=type, format, landscape, scale)] |
| `location` | False | object; fields=country, languages |
| `removeBase64Images` | False | boolean; default=true |
| `blockAds` | False | boolean; default=true |
| `proxy` | False | string; enum=["basic", "enhanced", "auto"]; default="auto" |
| `storeInCache` | False | boolean; default=true |
| `lockdown` | False | boolean; default=false |
| `checkPromptInjection` | False | boolean; default=false |
| `redactPII` | False | oneOf(boolean, object; fields=mode, entities, replaceStyle) |
| `profile` | False | object; fields=name, saveChanges |
| `threatProtection` | False | object; fields=mode, riskScoreThreshold, blacklist, whitelist, blockedTlds, failurePolicy |
| `auditMetadata` | False | object; fields=username |
| `zeroDataRetention` | False | boolean; default=false |

Response `200` / `application/json`: object; fields=success, id, url, invalidURLs.

## GET `/batch/scrape/{id}`

Responses: 200, 402, 429, 500.

Response `200` / `application/json`: object; fields=status, total, completed, creditsUsed, expiresAt, createdAt, completedAt, duration, next, data.

## DELETE `/batch/scrape/{id}`

Responses: 200, 404, 500.

Response `200` / `application/json`: object; fields=status.

## GET `/batch/scrape/{id}/errors`

Responses: 200, 402, 429, 500.

Response `200` / `application/json`: object; fields=errors, robotsBlocked.

## GET `/crawl/{id}`

Responses: 200, 402, 429, 500.

Response `200` / `application/json`: object; fields=status, total, completed, creditsUsed, expiresAt, createdAt, completedAt, duration, next, data.

## DELETE `/crawl/{id}`

Responses: 200, 404, 500.

Response `200` / `application/json`: object; fields=status.

## GET `/crawl/{id}/errors`

Responses: 200, 402, 429, 500.

Response `200` / `application/json`: object; fields=errors, robotsBlocked.

## POST `/crawl`

Responses: 200, 402, 429, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `url` | True | string; format="uri" |
| `prompt` | False | string |
| `excludePaths` | False | array[string; maxLength=2000]; maxItems=1000 |
| `includePaths` | False | array[string; maxLength=2000]; maxItems=1000 |
| `maxDiscoveryDepth` | False | integer |
| `sitemap` | False | string; enum=["skip", "include", "only"]; default="include" |
| `ignoreQueryParameters` | False | boolean; default=false |
| `regexOnFullURL` | False | boolean; default=false |
| `limit` | False | integer; default=10000 |
| `crawlEntireDomain` | False | boolean; default=false |
| `allowExternalLinks` | False | boolean; default=false |
| `allowSubdomains` | False | boolean; default=false |
| `ignoreRobotsTxt` | False | boolean; default=false |
| `robotsUserAgent` | False | string |
| `delay` | False | number |
| `maxConcurrency` | False | integer |
| `webhook` | False | object; fields=url, headers, metadata, events |
| `scrapeOptions` | False | object; fields=formats, onlyMainContent, onlyCleanContent, includeTags, excludeTags, maxAge, minAge, headers, waitFor, mobile, skipTlsVerification, timeout, parsers, actions, location, removeBase64Images, blockAds, proxy, storeInCache, lockdown, checkPromptInjection, redactPII, profile, threatProtection, auditMetadata |
| `zeroDataRetention` | False | boolean; default=false |

Response `200` / `application/json`: object; fields=success, id, url.

## POST `/crawl/params-preview`

Responses: 200, 400, 401, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `url` | True | string; format="uri" |
| `prompt` | True | string; maxLength=10000 |

Response `200` / `application/json`: object; fields=success, data.

## POST `/map`

Responses: 200, 402, 429, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `url` | True | string; format="uri" |
| `search` | False | string |
| `sitemap` | False | string; enum=["skip", "include", "only"]; default="include" |
| `includeSubdomains` | False | boolean; default=true |
| `ignoreQueryParameters` | False | boolean; default=true |
| `ignoreCache` | False | boolean; default=false |
| `limit` | False | integer; default=5000; maximum=100000 |
| `timeout` | False | integer |
| `location` | False | object; fields=country, languages |
| `auditMetadata` | False | object; fields=username |
| `threatProtection` | False | object; fields=mode, riskScoreThreshold, blacklist, whitelist, blockedTlds, failurePolicy |

Response `200` / `application/json`: object; fields=success, links.

## POST `/extract`

Responses: 200, 400, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `urls` | True | array[string; format="uri"] |
| `prompt` | False | string |
| `schema` | False | object |
| `enableWebSearch` | False | boolean; default=false |
| `ignoreSitemap` | False | boolean; default=false |
| `includeSubdomains` | False | boolean; default=true |
| `showSources` | False | boolean; default=false |
| `scrapeOptions` | False | object; fields=formats, onlyMainContent, onlyCleanContent, includeTags, excludeTags, maxAge, minAge, headers, waitFor, mobile, skipTlsVerification, timeout, parsers, actions, location, removeBase64Images, blockAds, proxy, storeInCache, lockdown, checkPromptInjection, redactPII, profile, threatProtection, auditMetadata |
| `ignoreInvalidURLs` | False | boolean; default=true |
| `threatProtection` | False | object; fields=mode, riskScoreThreshold, blacklist, whitelist, blockedTlds, failurePolicy |

Response `200` / `application/json`: object; fields=success, id, invalidURLs.

## GET `/extract/{id}`

Responses: 200.

Response `200` / `application/json`: object; fields=success, data, status, expiresAt, tokensUsed.

## GET `/agent`

Responses: 200, 400.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `before` | query | False | integer; minimum=0 |

Response `200` / `application/json`: object; fields=success, agents, next.

## POST `/agent`

Responses: 200, 400, 402, 403, 429, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `urls` | False | array[string; format="uri"] |
| `prompt` | True | string; maxLength=10000 |
| `schema` | False | object |
| `maxCredits` | False | number |
| `strictConstrainToURLs` | False | boolean |
| `model` | False | string; enum=["spark-2", "spark-1-mini", "spark-1-pro"]; default="spark-2" |
| `effort` | False | string; enum=["low", "medium", "high"] |
| `webhook` | False | object; fields=url, headers, metadata, events |
| `auditMetadata` | False | object; fields=username |
| `threatProtection` | False | object; fields=mode, riskScoreThreshold, blacklist, whitelist, blockedTlds, failurePolicy |
| `threadId` | False | string; format="uuid" |
| `mode` | False | string; enum=["extract", "chat"]; default="extract" |
| `exchange` | False | object; fields=enabled, toolkits, maxCalls, requireApproval, approve, decline, onTermsRequired |

Response `200` / `application/json`: object; fields=success, id, threadId, threadTurn.

## GET `/agent/{jobId}`

Responses: 200, 400, 404.

Response `200` / `application/json`: object; fields=success, status, data, partial, partialSchemaValid, stopReason, message, model, effort, error, expiresAt, creditsUsed, threadId, threadTurn, mode, suggestions, pendingApproval, exchange.

## DELETE `/agent/{jobId}`

Responses: 200, 400, 404, 409.

Response `200` / `application/json`: object; fields=success.

## GET `/agent/{jobId}/trace`

Responses: 200, 400, 404.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `liveView` | query | False | string; enum=["true", "false"] |

Response `200` / `application/json`: object; fields=success, id, events, creditsUsed, activeBrowserSessions.

## GET `/agent/{jobId}/snapshots/{snapshotId}`

Responses: 200, 400, 404.

Response `200` / `application/json`: object; fields=success, id, snapshotId, snapshot.

## GET `/crawl/active`

Responses: 200, 402, 429, 500.

Response `200` / `application/json`: object; fields=success, crawls.

## GET `/team/credit-usage`

Responses: 200, 404, 500.

Response `200` / `application/json`: object; fields=success, data.

## GET `/team/credit-usage/historical`

Responses: 200, 500.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `byApiKey` | query | False | boolean; default=false |

Response `200` / `application/json`: object; fields=success, periods.

## GET `/team/token-usage`

Responses: 200, 404, 500.

Response `200` / `application/json`: object; fields=success, data.

## GET `/team/token-usage/historical`

Responses: 200, 500.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `byApiKey` | query | False | boolean; default=false |

Response `200` / `application/json`: object; fields=success, periods.

## GET `/team/queue-status`

Responses: 200.

Response `200` / `application/json`: object; fields=success, jobsInQueue, activeJobsInQueue, waitingJobsInQueue, maxConcurrency, mostRecentSuccess.

## GET `/team/activity`

Responses: 200.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `endpoint` | query | False | string; enum=["scrape", "crawl", "batch_scrape", "search", "extract", "llmstxt", "deep_research", "map", "agent", "browser", "interact"] |
| `limit` | query | False | integer; default=50; minimum=1; maximum=100 |
| `cursor` | query | False | string |

Response `200` / `application/json`: object; fields=success, data, cursor, has_more.

## POST `/search`

Responses: 200, 408, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `query` | True | string; maxLength=500 |
| `limit` | False | integer; default=10; minimum=1; maximum=100 |
| `sources` | False | array[oneOf(object; fields=type, tbs, location, object; fields=type, object; fields=type, object; fields=type)]; default=["web"] |
| `domainTools` | False | boolean |
| `toolDetail` | False | string; enum=["compact", "summary", "full"]; default="compact" |
| `categories` | False | array[oneOf(object; fields=type, object; fields=type, object; fields=type, object; fields=type)] |
| `includeDomains` | False | array[string; format="hostname"] |
| `excludeDomains` | False | array[string; format="hostname"] |
| `tbs` | False | string |
| `location` | False | string |
| `country` | False | string; default="US" |
| `safe` | False | boolean |
| `timeout` | False | integer; default=60000 |
| `ignoreInvalidURLs` | False | boolean; default=false |
| `highlights` | False | boolean; default=true |
| `enterprise` | False | array[string; enum=["anon", "zdr"]] |
| `scrapeOptions` | False | object; default={}; fields=formats, onlyMainContent, onlyCleanContent, includeTags, excludeTags, maxAge, minAge, headers, waitFor, mobile, skipTlsVerification, timeout, parsers, actions, location, removeBase64Images, blockAds, proxy, storeInCache, lockdown, checkPromptInjection, redactPII, profile, threatProtection, auditMetadata |
| `threatProtection` | False | object; fields=mode, riskScoreThreshold, blacklist, whitelist, blockedTlds, failurePolicy |

Response `200` / `application/json`: object; fields=success, data, warning, id, creditsUsed.

## POST `/interact`

Responses: 200, 402.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `ttl` | False | integer; default=300; minimum=30; maximum=3600 |
| `activityTtl` | False | integer; minimum=10; maximum=3600 |
| `streamWebView` | False | boolean; default=true |
| `blockAds` | False | boolean; default=true |
| `profile` | False | object; fields=name, saveChanges |
| `location` | False | object; fields=country |

Response `200` / `application/json`: object; fields=success, id, cdpUrl, liveViewUrl, interactiveLiveViewUrl, expiresAt.

## GET `/interact`

Responses: 200, 402.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `status` | query | False | string; enum=["active", "destroyed"] |

Response `200` / `application/json`: object; fields=success, sessions.

## POST `/interact/{sessionId}/execute`

Responses: 200, 402.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `code` | True | string; minLength=1; maxLength=100000 |
| `language` | False | string; enum=["python", "node", "bash"]; default="node" |
| `timeout` | False | integer; minimum=1; maximum=300 |

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `sessionId` | path | True | string |

Response `200` / `application/json`: object; fields=success, stdout, result, stderr, exitCode, killed, error.

## DELETE `/interact/{sessionId}`

Responses: 200, 402.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `sessionId` | path | True | string |

Response `200` / `application/json`: object; fields=success, sessionDurationMs, creditsBilled.

## GET `/scrape/{jobId}`

Responses: 200, 402, 429, 500.

Response `200` / `application/json`: object; fields=success, data.

## POST `/search/{jobId}/feedback`

Responses: 200, 400, 403, 404, 409, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `rating` | True | string; enum=["good", "partial", "bad"] |
| `valuableSources` | False | array[object; fields=url, reason]; maxItems=50 |
| `missingContent` | False | array[object; fields=topic]; maxItems=20 |
| `querySuggestions` | False | string; maxLength=2000 |
| `origin` | False | string; default="api" |
| `integration` | False | string; nullable=true |

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `jobId` | path | True | string; format="uuid" |

Response `200` / `application/json`: object; fields=success, feedbackId, creditsRefunded, alreadySubmitted, dailyCapReached, creditsRefundedToday, dailyRefundCap, warning.

## POST `/support/ask`

Responses: 200, 400, 401, 503, 504.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `question` | True | string |
| `rationale` | False | string |

Response `200` / `application/json`: object; fields=answer, confidence, fixParameters, validation, feedback, durationMs.

## POST `/support/docs-search`

Responses: 200, 400, 401, 503, 504.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `question` | True | string |

Response `200` / `application/json`: object; fields=requestId, answer, evidence, usage, durationMs.

## GET `/search/research/papers`

Responses: 200, 400, 401, 429, 500.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `query` | query | True | string; minLength=1 |
| `k` | query | False | integer; default=40; minimum=1; maximum=500 |
| `authors` | query | False | string |
| `categories` | query | False | string |
| `from` | query | False | string; format="date" |
| `to` | query | False | string; format="date" |

Response `200` / `application/json`: object; fields=success, results.

## GET `/search/research/papers/{id}`

Responses: 200, 400, 401, 404, 429, 500.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `id` | path | True | string |
| `query` | query | False | string; minLength=1 |
| `k` | query | False | integer; default=4; minimum=1; maximum=50 |

Response `200` / `application/json`: oneOf(object; fields=success, paper, object; fields=success, paper, paperId, query, passages).

## GET `/search/research/papers/{id}/similar`

Responses: 200, 400, 401, 429, 500.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `id` | path | True | string |
| `intent` | query | True | string; minLength=1 |
| `mode` | query | False | string; enum=["similar", "citers", "references"]; default="similar" |
| `k` | query | False | integer; default=40; minimum=1; maximum=500 |
| `rerank` | query | False | boolean |
| `anchor` | query | False | string |

Response `200` / `application/json`: object; fields=success, results, poolSize, truncated, note.

## GET `/search/developer`

Responses: 200, 400, 401, 429, 500.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `query` | query | True | string; minLength=1 |
| `k` | query | False | integer; default=10; minimum=1; maximum=100 |
| `types` | query | False | array[string; enum=["doc", "issue", "pull_request", "readme"]] |
| `repos` | query | False | array[string] |
| `sources` | query | False | array[string; minLength=1; maxLength=512]; maxItems=20 |
| `skills` | query | False | string; enum=["only"] |
| `passages` | query | False | integer; default=1; minimum=1; maximum=5 |
| `language` | query | False | string |
| `topic` | query | False | string |
| `license` | query | False | string |
| `min_stars` | query | False | integer; minimum=0 |
| `max_stars` | query | False | integer; minimum=0 |
| `archived` | query | False | boolean |
| `fork` | query | False | boolean |

Response `200` / `application/json`: object; fields=success, results, coverage, reranked, repos, sources.

## POST `/search/developer`

Responses: 200, 400, 401, 429, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `query` | True | string; minLength=1 |
| `k` | False | integer; default=10; minimum=1; maximum=100 |
| `types` | False | array[string; enum=["doc", "issue", "pull_request", "readme"]] |
| `repos` | False | array[string] |
| `sources` | False | array[string; minLength=1; maxLength=512]; maxItems=20 |
| `skills` | False | string; enum=["only"] |
| `passages` | False | integer; default=1; minimum=1; maximum=5 |
| `language` | False | string |
| `topic` | False | string |
| `license` | False | string |
| `min_stars` | False | integer; minimum=0 |
| `max_stars` | False | integer; minimum=0 |
| `archived` | False | boolean |
| `fork` | False | boolean |

Response `200` / `application/json`: object; fields=success, results, coverage, reranked, repos, sources.

## GET `/search/gov`

Responses: 200, 400, 401, 429, 502, 504.

| Parameter | Location | Required | Contract |
| --- | --- | --- | --- |
| `query` | query | True | string; minLength=1 |
| `k` | query | False | integer; default=10; minimum=1; maximum=100 |

Response `200` / `application/json`: object; fields=success, data.

## POST `/search/gov`

Responses: 200, 400, 401, 429, 502, 504.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `query` | True | string; minLength=1 |
| `k` | False | integer; default=10; minimum=1; maximum=100 |

Response `200` / `application/json`: object; fields=success, data.

## POST `/feedback`

Responses: 200, 400, 403, 404, 409, 500.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `rating` | True | string; enum=["good", "partial", "bad"] |
| `valuableSources` | False | array[object; fields=url, reason]; maxItems=50 |
| `missingContent` | False | array[object; fields=topic]; maxItems=50 |
| `querySuggestions` | False | string; maxLength=2000 |
| `origin` | False | string; default="api" |
| `integration` | False | string; nullable=true |
| `endpoint` | True | string; enum=["search", "scrape", "parse", "map"] |
| `jobId` | True | string; format="uuid" |
| `issues` | False | array[string; maxLength=80]; maxItems=20 |
| `tags` | False | array[string; maxLength=80]; maxItems=20 |
| `note` | False | string; maxLength=4000 |
| `url` | False | string; format="uri" |
| `pageNumbers` | False | array[integer; minimum=1]; maxItems=100 |
| `metadata` | False | object |

Response `200` / `application/json`: object; fields=success, feedbackId, creditsRefunded, alreadySubmitted, dailyCapReached, creditsRefundedToday, dailyRefundCap, warning.

## GET `/team/threat-protection`

Responses: 200, 403.

Response `200` / `application/json`: object; fields=success, data.

## PUT `/team/threat-protection`

Responses: 200, 400, 403.

Request content: `application/json`.

| Field | Required | Structural contract |
| --- | --- | --- |
| `mode` | True | string; enum=["off", "normal"] |
| `riskScoreThreshold` | False | integer; minimum=0; maximum=100 |
| `blacklist` | False | array[string] |
| `whitelist` | False | array[string] |
| `blockedTlds` | False | array[string] |
| `failurePolicy` | False | string; enum=["open", "closed"] |
| `allowRequestOverrides` | False | boolean |

Response `200` / `application/json`: object; fields=success, data.

