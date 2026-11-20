# Issue #145 — Increment A implementation and acceptance record

This is a development implementation candidate. Increment A provides an independent
consumer shell, the existing Platform DEV IAM OTP transport, and capture/review over
the existing Product API. Research, publication and persistent sign-in are excluded.
No deployment, IAM policy, backend semantic, migration or persistent DEV data change
is part of this PR.

## Read-only impact assessment

Baseline: current `origin/main`, `137a302642fbdaa46518010b4f8c26eed14524c0`.
Implementation branch: `feat/consumer-increment-a`. Design reference only: draft
PR #142, `b937365c13cdaf05d6d72344193996fb8f8c0384`. No design-branch ancestry,
cherry-pick or prototype source is needed. The selected Option A supplies the
two-mode headline, eight stationary pastel topic cards, editorial type and contained
explanation band. The compact landing has an explanatory anchor, not a fabricated
guest research journey; cards are explicitly ideas. Fuller tours remain deferred.

Read: AGENTS.md, CONTRIBUTING.md, current architecture, core invariants, canonical
intent semantics, Product API v0.1 and developer setup. Inspection of
`src/pib/api/product_api.py`, `application/models.py` and
`application/services/tracking.py` confirms the actual question fields and admission
behavior; contract examples omit some fields supported by the implementation.

The old `web/src/App.tsx` statically imports both consumer and admin features.
`web/src/api.ts` already uses Platform OTP → `/me` → in-memory bearer, while Vite
routes `/auth` and `/me` to Platform DEV and `/api` to local PIB. This transport is
reused without a new session issuer. Authorization remains server-side.

| Browser operation | Existing endpoint | Authority/recovery |
| --- | --- | --- |
| Request email code | `POST /auth/otp/request` `{emailId}` | Platform IAM |
| Verify code | `POST /auth/otp/verify` `{emailId, otp}` | Platform IAM; token in memory only |
| Validate active user | `GET /me` | Require ACTIVE and USER; no invented principal |
| Sign out | `POST /auth/logout` | Platform IAM; consumer immediately clears protected state |
| Home | `GET /api/v1/tracking` | Owned backend projection |
| Create | `POST /api/v1/tracking` `{message}` | One explicit POST; server allocates identity |
| Resume/review | `GET /api/v1/tracking/{id}` | Exact resource URL; modest polling |
| Clarify | `POST /api/v1/tracking/{id}/responses` | Exact `question_id` plus backend-permitted answer |

There is no browser create idempotency key. The server creates the persisted
admission before dispatch, but losing the entire create response loses its ID.
The UI prevents duplicate in-flight submissions and never automatically repeats
POST. An unacknowledged create blocks another until the user checks Home and
explicitly elects to create a separate request. A tab-local, content-free Boolean
marker survives refresh; it contains no token, identity, wording or resource data.
This is safe recovery, not a claim of distributed exactly-once delivery or
cross-tab deduplication. Browser storage denial limits the marker to mounted memory.
An acknowledged ID goes immediately into `/following/{id}`. Refresh then requires
OTP again and reads that exact resource without another create.

Clarification preserves all options, multiple selection, free text and optional
skip. Questions are keyed by backend identity. Responses reuse the same resource;
stale/error responses clear the old view and offer an explicit refresh. Saved
title, description, details and unresolved information render directly from the
Product API. No local interpretation or semantic repair is performed.

## Independent source, build and hosting boundaries

| Application | Source/entry | Build | Artifact | Local server |
| --- | --- | --- | --- | --- |
| Consumer | `consumer/src/main.tsx` | `npm --prefix consumer run build` | `consumer/dist/` | `npm --prefix consumer run dev`, port 5174 |
| Admin | `web/src/admin-main.tsx` | `npm --prefix web run build:admin` | `web/dist-admin/` | `npm --prefix web run dev:admin -- --port 5175` |
| Legacy compatibility | `web/src/main.tsx` | existing `npm --prefix web run build` | `web/dist/` | existing port 5173 |

No existing source file is moved. The legacy integrated entry and its tests remain
available for compatibility and rollback; it is not the independent admin release
artifact. AdminApp composes the existing Admin/screens/transport/styles, preserving
capability gating, legacy bookmarks, query navigation and unsaved/saving guards.
The consumer owns all of its UI, CSS, navigation, transport projection and lockfile.
Neither independent application imports the other's source, router or CSS. Each
artifact contains its own React runtime. No shared UI/design-system package or new
dependency is introduced. Build hooks reject cross-boundary source imports and
consumer screens in the independent admin graph.

`node scripts/check_frontend_builds.mjs` builds consumer, freezes its artifact
hashes, builds admin and checks consumer unchanged, then rebuilds consumer and
checks admin unchanged and consumer reproducible. This witnesses build/artifact
version skew against the existing Product API, not compatibility with arbitrary
future backend schema changes. The lockfiles currently pin the same dependency
versions but are installed independently with `npm ci` in each app.

Serve either static artifact independently with SPA fallback to its own index.html.
The frontend requires a configurable ingress; no backend architecture is added.
Default browser transport is same-origin. In local development, consumer Vite
proxies `/auth` and `/me` to `https://api-dev.suyogjoshi.com` and `/api` to
`PIB_API_TARGET` (default `http://127.0.0.1:8123`). Consumer has no local identity
bypass. The legacy/admin simulated-login mode remains isolated to its existing
explicit development configuration.

For separate hosts, an existing/reviewed HTTPS ingress should route `/auth`, `/me`
and `/api` behind each frontend origin. Alternatively consumer
`VITE_PIB_API_ORIGIN=https://reviewed-ingress.example` is a build-time HTTPS origin
only (no embedded credentials, path, query or fragment). Requests omit ambient
cookies, reject redirects, use no-store and send only the established bearer.
The consumer transport permits only Increment A Product and IAM routes.

**Topology gap:** repository ProductAPI has no browser CORS middleware or OPTIONS
route. Vite proxy success does not prove cross-origin suitability. A direct
cross-origin ingress must already provide reviewed origin-specific preflight,
GET/POST, Content-Type and Authorization support for all three route groups. No
such ingress was installed or tested here. Separate-host live acceptance, TLS,
Platform IAM origin/session behavior and any future cookie/CSRF transport remain
owner/security review gates. No policy has been changed to make a fixture pass.

## Verification and limitations

See the PR for the exact tested implementation SHA and latest-head Foundation
status. Safe browser captures are generated under `consumer/test-results/`;
selected synthetic captures and hashes are retained beside this report. Existing
admin historical evidence is preserved: the independent admin test config redirects
new screenshots to `web/test-results/admin-independent/`.

Commands, counts, artifact hashes and exact source SHA are recorded in
[results.json](evidence/consumer-increment-a/results.json). The existing web suite
passes 187 Vitest tests; consumer passes 15. Consumer browser passes 20 scenarios;
independent admin browser passes 10 with four isolated-service prerequisite skips.
Python 3.11 deterministic unit/evaluation suites pass 3,467 with 83 Linux-only skips
and two existing Pydantic warnings. Focused Product/privacy contracts pass 47.
Ruff lint/format passes. Native Windows mypy reports 24 existing POSIX API errors
in three unchanged files; `mypy --platform linux` passes all 302 source files.
Fresh `git archive` exports with only consumer or only web source each pass their
own `npm ci` and build; artifact hashes match the workspace builds. This is
fresh-source build evidence, not fresh-machine or live-service readiness.

Synthetic walkthrough captures: [landing at 360px](evidence/consumer-increment-a/landing-360.png)
and [saved review at 360px](evidence/consumer-increment-a/saved-360.png).
The focused backend contract tests exercise actual ProductAPI/TrackingService
with deterministic ports; browser tests exercise real frontend rendering with
intercepted synthetic HTTP responses. These prove control paths, not live IAM,
real-model semantics, a published brief or production readiness.

Known limits and gates:

- Real Platform OTP/`/me`/logout and real capture were not exercised with a supplied
  authorized account. Capture may incur model costs; no approved budget was
  supplied, so no real capture/provider/source call was attempted.
- OTP is required after refresh. Session persistence and multi-tab/restart/revocation
  acceptance belong to Increment C/#143 and remain release gates.
- Independent source/build artifacts are available; the existing DEV launcher still
  launches the legacy entry. No running service/config/data was altered.
- Research start/status/cancel, published brief reading and monitoring are absent
  by design in A. No synthetic brief or publication acceptance is claimed.
- No browser storage contains credentials or protected content. Anonymous ideas
  load without API requests. Sign-out clears consumer state immediately; if the
  Platform logout request fails, revocation is explicitly unconfirmed. Read
  authorization is rechecked on focus/visibility and periodically; this is not
  instantaneous server-push permission revocation.
- Keyboard skip/focus, native controls and 320/360/1440px reflow are covered.
  Independent accessibility/assistive technology, zoom, locale and usability review
  remain unperformed.
- PostgreSQL/Dapr integration and real separate-host auth require isolated service
  prerequisites and are not established by route interception.

Recommended review: Product & Platform plus cross-boundary IAM/Product API review;
the five existing capability review lanes and latest-head Foundation gate apply.
No merge, deployment or Increment B/C follows automatically.

## Rollback

Consumer and admin artifacts can each retain their previous static version while
the other changes. A source rollback reverts this PR; there is no database rollback
or migration. Existing `web` default build/dev and integrated application remain
available. Do not route an independent admin host to the legacy artifact by
accident. Remove a consumer hosting route only through a separately approved
deployment; no deployment operation is authorized by this implementation.
