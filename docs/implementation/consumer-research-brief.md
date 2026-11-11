# Issue #145 — real integration and Research/Brief vertical slice

This stacked implementation follows owner comment
[6658011047](https://github.com/suyog19/personalized-information-brief/issues/145#issuecomment-6658011047).
It starts from PR #146's exact head,
`53d589fab0dcfb6b092ca1b25b2257ff6cec093a`, on
`feat/consumer-research-brief`. PR #146 remains unchanged and independently
reviewable. The stacked PR targets `feat/consumer-increment-a`; merge/retarget and
deployment remain owner-controlled. This change does not implement #143 sessions.

## Actual live status, separated from automated fixtures

**Live end-to-end acceptance: BLOCKED.** No published outcome or paid capture was
claimed. No HTTP interception, mock identity, copied session, provider call,
financial release or DEV data creation was used for these live checks.

| Step | Evidence | Result |
| --- | --- | --- |
| Existing PIB service | Direct unauthenticated `GET :8123/healthz` | HTTP 200 |
| Product ingress requires authentication | Direct `GET :8123/api/v1/tracking` | HTTP 401, private/no-store |
| Real consumer dev server | `http://127.0.0.1:5174/`, normal Vite proxy | HTTP 200 |
| Real IAM ingress | Platform `/me` directly and through consumer proxy | HTTP 401 without bearer, no interception |
| Real Product routes through consumer | tracking list, research and briefs GET without bearer | HTTP 401, private/no-store, no interception |
| Normal email OTP sign-in and Home | Owner signed in directly, then reported **Home is empty** in this conversation | User-observed live result; not an agent-captured authenticated network trace |
| Owned capture, polling, clarification and saved projection | No saved topics in the signed-in account; creation can incur model charges | Not attempted without approved spending ceiling |
| Retained Research / exact published brief | No topic or retained brief supplied for this account | Blocked; no fabricated content |
| Deliberate live research → published/withheld outcome | No authorized paid journey or cap | Not attempted |
| Live refresh/relogin and sign-out | No completed agent observation | Untested |

The browser access host was unavailable. Native Chrome automation was then stopped
by the computer-use safety mechanism because it could not determine the current
browser URL confidently enough to enforce policy. The restriction was not bypassed.
The owner completed login manually; no token or OTP was copied out of that browser.
The email and private content are intentionally absent from committed evidence.

`npm --prefix consumer run check:dev` reproduces the live **unauthenticated**
reachability/auth-boundary checks and emits only timestamp, origins, paths, HTTP
status and cache-control. It uses real fetch with no interception and does not read
response bodies or accept credentials. It cannot establish authenticated browser
acceptance. See [live endpoint metadata](evidence/consumer-research-brief/live-http.json).

Next live step: separately authorize one synthetic capture → Research → published
or honestly withheld attempt with an explicit finite USD ceiling, approved
execution/funding scope and current source/evidence controls. A successful funded
attempt is not guaranteed to publish. Alternatively provide an authorized retained
topic/brief URL for a read-only journey. No spending is requested or inferred by
this report, and no allocation/ledger/session/security change was made.

## Existing backend contracts used

The implementation reads `product_api.py`, `services/research.py`,
`services/briefs.py`, Product API and final-briefing contracts, using legacy
ResearchResult/BriefInbox as behavioral references. No legacy UI or admin screen
is imported into the consumer.

| User operation | Existing Product endpoint | Browser behavior |
| --- | --- | --- |
| Research availability/status | `GET /api/v1/tracking/{id}/research` | Poll active run at 5s, other states at 15s; no auto-start |
| Start | `POST .../{id}/research` `{}` | Require current backend availability and exact saved ETag/If-Match |
| Eligible retry | same POST, `{rerun_of: res_...}` | Only explicit backend rerun eligibility; bind predecessor/version |
| Cancel | `POST .../{id}/research/{run}/cancel` `{}` | Current queued/running run only; no invented concurrency header |
| Brief collection | `GET .../{id}/briefs[?before=brf_...]` | Server cursor retained, including empty filtered pages; single-flight load-more |
| Published brief | `GET .../{id}/briefs/{brief}` | Exact owned publication read; never use a research draft/list preview as content |

The frontend does not construct Runtime identities, fund work or infer publication
authority. A failed/uncertain command is never retried automatically. Refresh
checks the retained run; server-owned admission/idempotency remains authoritative.
409 requires refreshing the saved resource. 401/403 clear the protected session;
404/429/5xx show bounded failures rather than success placeholders. No provider or
search call is made just to render a view.

The UI distinguishes queued/running, dependency authorization waits, failed,
cancelled, superseded/revoked, partial/inconclusive, final withholding and not-composed
states. A research publication flag alone does not render a final brief. Retained
briefs remain readable independently of current execution availability when the
backend permits them.

Exact brief URLs are `/following/{tracking}/briefs/{brief}`. They survive browser
history and refresh through the existing memory-only OTP reauthentication flow.
Brief content includes summary, findings, explanation, citations, uncertainties,
limitations, unresolved requirements, cutoff, source attribution/licence and an
earlier-request-version notice. External links admit only HTTP(S) without embedded
credentials; React renders narrative as text. No passage or inline URL parser
promotes unbound model text into a source link.

Exact reads revalidate on focus/visibility and every 15s, bounded by the reported
retention deadline; expired/malformed deadlines and inaccessible publications clear
the content. Collection refresh is 30s or explicit. This is not instantaneous
push-based revocation or persistent browser-session acceptance. Backend owner,
current-version, licence/rights, retention, independent evaluation/publication and
financial gates are unchanged.

## Deterministic verification and build isolation

Automated tests use intercepted synthetic HTTP **only in test code**. They do not
prove live semantic quality or genuine publication. No simulation mode exists in
consumer DEV. Tests use port 5176 locally (`PIB_CONSUMER_TEST_PORT=5176`) so the
owner's real consumer on 5174 remains separate and untouched.

- Consumer Playwright: 37 passing scenarios, including all 20 capture regressions
  and Research/Brief admission, uncertain acknowledgement, cancellation, eligible
  rerun, missing ETag, unavailable execution, stale/429/5xx, partial withholding,
  exact brief reauthentication/history, empty-page pagination and rights loss.
- Backend Python 3.11 deterministic Product/Research/Brief contracts: 133 passing.
- Frontend Vitest, TypeScript/Vite, Ruff and build-isolation results are recorded
  with exact source revisions in the PR and [verification metadata](evidence/consumer-research-brief/verification.json).
- Isolated PostgreSQL/Dapr suites, live funded semantics and public/pilot security
  acceptance are not established by fixture tests.

The consumer owns its source and transport types. Independent admin and legacy
entries are unchanged. The existing `check_frontend_builds.mjs` guards source and
artifact boundaries. Same-origin DEV proxy routes real IAM and PIB; configured
HTTPS ingress and remote-host CORS/CSRF/TLS/session release gates from the
[Increment A report](consumer-increment-a.md) still apply.

Rollback: revert this stacked PR or retain the previous consumer artifact.
No backend, migration, data or admin rollback is required. Keep the five capability
review lanes, recommend Product & Platform/IAM/publication cross-boundary review,
and require latest-head Foundation before any merge. No merge or deployment is
performed or authorized by this change.
