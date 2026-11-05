# Consumer Frontend Boundary & Session Design (Draft v0.1)

Current correction candidate: **DESIGN CANDIDATE — PENDING INDEPENDENT RE-REVIEW AND OWNER APPROVAL.** See [R02/R08/R09 corrections](correction-cycle-v0.4.md). Product direction, backend and IAM boundaries are unchanged.

Prepared 2026-11-05; proposal only — do not implement or promote without architecture/security review. Read with [design brief](./design-brief.md) and [journey inventory](./journey-inventory.md).

Candidate v0.4 uses topic-scoped brief history and omits global Updates from default navigation. Aggregation below remains a proposal. See the [actual interface audit](api-journey-audit.md); #143 remains the session-reuse assignment. No runtime, ingress or authentication change is made here.

## 1. Observed current state (not a proposed architecture)

- React/TypeScript/Vite UI lives in `web/`, with App.tsx handling both consumer and /admin navigation. The User, Admin and privileged Workbench code are in the same frontend project/bundle.
- Browser API helper `web/src/api.ts` uses same-origin relative paths to IAM `/auth/*`, `/me`, and Product API `/api/v1/*`; it passes a bearer token.
- App.tsx sets session in memory only. Refresh requires OTP sign-in again (explicitly documented in `docs/implementation/local-web-experience-v0.1.md`).
- Vite locally proxies authentication and API requests to their own upstreams. This is useful in local DEV, **not** evidence that production cross-origin session/security is solved.
- Backend API `src/pib/api/product_api.py` already mediates ownership/auth, tracking/research/brief/monitoring/knowledge data. Browser must not bypass it.
- Current owner/DEV diagnostics, admin configuration and traces require separate role/capability checks. Consumer frontend must not import these modules.

## 2. Target repository and deploy boundaries

```text
repo root
  apps/
    user-web/          # Own package.json, lockfile, tsconfig, src, tests, build
    admin-web/         # Own package.json, lockfile, tsconfig, src, tests, build
  packages/
    api-contracts/     # Optional, versioned transport schemas and pure types ONLY
  src/pib/             # Existing modular-monolith backend unchanged by extraction
  docs/product/consumer-ux-redesign-v1/
```

Use this as a *target*; migration of the current `web/` can be incremental. Avoid duplicated sources as an ungoverned permanent state.

The two UI applications must be independently installable, buildable, testable, deployed, rolled back and versioned. Updating User UI styling/components/routes must not rebuild or ship Admin UI; vice versa. No imports from `admin-web` into `user-web` or reverse. No shared session-in-memory singleton, router, global CSS, theming, business controls, domain runtime types or feature components. Only optional **pure, semantically versioned Product API contracts/types** may be shared. Copying a simple helper may be cheaper/safer than a broad shared UI library.

Security separation is **server-side**, not just code separation: admin APIs stay role/capability gated; a user deploy cannot authorize or access admin data even if a URL is typed manually.

## 3. Hosting topology

```text
User device/browser
   |
   | HTTPS, user.example (public UI)
   v
Static hosting / CDN (user-web)  ----------------------------
   |                  /api and /auth same-origin gateway    |
   |                         HTTPS                          |
   v                                                        v
API reverse proxy / ingress --------------------------> PIB monolith Product API
   |                                                    (separate host/network)
   +--> Platform IAM auth endpoints (existing authority)

Admin browser
   |
   | HTTPS, admin.example (separate access policy)
   v
Independent static host / CDN (admin-web)
   |
   | HTTPS authenticated admin API gateway
   v
PIB monolith admin routes (same backend, independently gated)
```

The diagram is logical, not a mandate for new physical services. An existing gateway/ingress can serve both API façades while preserving origin/cookie policy and network separation. User/web and backend may deploy independently on different computers, clouds, ports and regions as long as TLS, routing and authentication policy are correct.

**Prefer same-origin API forwarding** (`https://user.example/api/...`) to arbitrary credentialed cross-origin requests. Browser cookies across truly cross-site origins are increasingly constrained; avoid reliance on third-party cookies. Cross-origin direct API calls are an alternative only with explicit IAM/CORS/CSRF/browser compatibility proof. Never bake one backend hostname into application code; configure `API_BASE_URL` at build/runtime through a validated non-secret config.

Compatibility: version the Product API; define change policy and contract tests. No frontend change may require Admin UI redeployment. No new LLM calls to shape display content; existing approved user-facing projections should be reused.

## 4. 30-day persistent session — requirement and design

**User outcome:** After a successful OTP sign-in, the same browser profile on the same device ordinarily stays authenticated across refreshes, tabs and browser restarts for **30 consecutive days**, unless the person explicitly signs out. This is not a cross-device login promise.

**Verified reuse opportunity (5 November 2026):** `suyog19/suyogjoshi-platform` already implements opaque high-entropy 30-day **default** bearer sessions in its Identity service (not a short-lived access token requiring a new refresh-token authority). `services/identity/src/auth.py` sets `SESSION_TTL_SECONDS = int(os.environ.get("IDENTITY_SESSION_TTL_SECONDS", str(30 * 24 * 60 * 60)))`, persists session identity and salted token hash in DynamoDB, validates expiry and current user status/roles, and revokes the exact session on logout. The default is confirmed in code; the effective deployed environment TTL has **not** been independently inspected. PIB's `PlatformIAM.authenticate` already calls the existing `/me` with that bearer, so backend identity verification is reused today.

**Actual browser gap:** PIB currently holds bearer only in React memory and loses it on refresh. The website's `suyog19.github.io/js/learner-auth.js` and `js/admin.js` instead persist the platform bearer in `sessionStorage`, restoring it through `/me` — this works for tab refresh but does **not** guarantee browser/device persistence for 30 days (session storage is tab-scoped and can disappear on close). Do **not** copy that storage pattern just to meet PIB's month-long persistence requirement. Reuse the **Platform IAM session validation and lifecycle**, not the website's sessionStorage mechanism.

**Recommended minimal implementation (reuse, not reinvention):**
1. Retain the existing Platform IAM OTP identity flow, session ID, DynamoDB hashed-token record, fixed default 30-day absolute expiry, `/me` validation, current-role checks and `/auth/logout` revocation. **No new session table, session token format, second login backend, user store or automatic refresh-token issuer.**
2. Add a **thin, security-reviewed browser cookie bridge** at PIB's own HTTPS origin or gateway. After OTP verification, the trusted server adapter receives the existing Platform IAM bearer and issues a Secure, HttpOnly, host-only, appropriately SameSite cookie carrying the existing platform session secret (or a narrowly scoped protected reference if required by policy). The frontend never receives or persists the raw token. Do not expose it through localStorage, sessionStorage, URLs or client logs.
3. On protected user-origin `/api/v1/` requests, the trusted adapter validates anti-CSRF/origin policy and forwards the existing Platform IAM bearer to the existing PIB Product API, whose `PlatformIAM.authenticate` already validates it by `/me`. Fail closed on denied, unavailable, revoked or expired sessions; **do not** cache authorization grants.
4. Route user `/auth/*`, `/me` and `/api/v1/*` through a consistent same-origin proxy, even when UI and backend run on different hosts. Preserve platform IAM boundaries; do not let arbitrary user input supply a backend origin.
5. An effective 30-day lifetime must be **confirmed from deployed Platform IAM configuration**, not inferred solely from source defaults. Existing server expiry is authoritative. Do not silently extend or reset expiry on UI activity.
6. Sign out calls existing `/auth/logout` through the trusted bridge (same session), clears the cookie even on recoverable failure, and clears protected UI state across tabs; if revocation cannot be confirmed, show an honest message rather than claiming server-side revocation. A legitimate server-side disable/revocation must override the remaining 30-day window.
7. Prevent CSRF and credential forwarding from unintended origins; enforce strict cookie path/domain, TLS, `no-store`, host/origin validation, rate limits and state-changing request protections. Do **not** assume setting `SameSite` alone makes CSRF safe.
8. Reuse existing API/client contract and authentication infrastructure; implement only the necessary adapter/proxy and cookie transport. If a separate gateway is unavoidable, prefer augmenting existing ingress over adding a stateful service. Any security-sensitive change needs a dedicated review and tests.

**Do not claim the cookie bridge exists today**: it is a design proposal, not an inspected deployment feature. PIB's current frontend API helper explicitly sends an Authorization Bearer token; its transport must be adjusted, not simply assigned a longer retention interval.

**Absolute vs rolling:** user asked “one month.” Default **30-day absolute** expiry unless they explicitly prefer a different semantics later. If date-specific calendar month is required, confirm it in product decisions before implementation; avoid presenting an unverified exact behavior as already live.

**Session acceptance matrix:**
- A1 login succeeds, open user home and privileged resource with current rights.
- A2 refresh tab after 1 minute/1 day/29 days — remain authenticated.
- A3 close/reopen same browser after 1/29 days — remain authenticated.
- A4 new browser profile/incognito/other machine — authentication required.
- A5 day 30 expiry — clear and require OTP; no phantom background session.
- A6 explicit sign-out with multiple tabs — all tabs become unauthenticated; Back cannot reveal old protected content.
- A7 account disabled, permissions revoked or credential compromised — server invalidates earlier than day 30.
- A8 API host independent of UI host — real HTTPS integration confirms cookies, CSRF, CORS/ingress and recovery with deployment topology.
- A9 replayed/stolen/expired session — rejected; no identity data in URLs/logs.
- A10 offline, partial logout failure, gateway failover and server restart — no false success claims or insecure fallback.

**Important:** this requires investigation of actual Platform IAM session/refresh support and repository auth gateway. Do not implement a second auth authority casually or create an unreviewed long-lived token.

## 5. Screen-facing Product API contract boundaries

Current observed contracts principally expose:
- Tracking creation/list/item/changes/responses/removal.
- Conditional Research request/status/cancellation/rerun.
- Briefs under a specific tracking item, plus source/finding/assessment fields.
- Brief conversation and feedback.
- Monitoring status and controls.
- Personal knowledge/controls/correction/clear.
- Capabilities and privileged Workbench/Admin access.

Design new consumer UI around these stable, authorized projections. Candidate additional contract:
- `GET /api/v1/updates`: **proposal, not existing route.** Authorized, cursor-paged, newest-first brief summaries across the caller's active eligible tracking items; deterministic source-item titles, publication/evidence timestamps, availability and pagination. Enforce owner/tenant, retention, revocation and historical version policy at backend. No raw research events, technical traces or privileged fields. Do not implement without product decision and privacy/security review.
- Potential `GET /api/v1/home` projection: **proposal only, not necessary by default.** Prefer reusing list plus permitted summary reads if efficient; measure whether an aggregation is really needed before adding another endpoint.

The user web cannot directly call Runtime, agent, administrative configuration, internal research traces or secret management. It should not interpret private semantic payloads; frontend only renders approved human-facing fields.

## 6. Independent engineering gates

Before merging consumer UI code:
- Demonstrate separate build/test/deploy and a **one-sided user UI change that leaves the admin artifact byte-identical**, and the reverse. Disallow cross-imports through lint/build boundaries.
- Run contract tests against API versions and version-skew (old frontend/new backend, new frontend/old backend). Preserve safe fallback on unavailable new fields.
- Run real HTTPS/remote-host integration without DEV shortcuts, actual 30-day simulated clock/session renewal tests, CSRF/role/revocation/logout/browser-resume tests.
- Run mobile, accessibility, localization, offline/reconnect and all journey acceptance tests using synthetic fixture data.
- Independent security and senior UX approval; no paid model/provider execution needed for routine UI CI.

## 7. Architecture open decisions (must be resolved before implementation)

- **Reuse confirmed:** Platform IAM issues long-lived (30-day default) opaque bearer sessions, with `/me` validation and `/auth/logout` revocation; confirm actual PROD/DEV deployment TTL and whether a narrowly scoped same-origin HttpOnly cookie bridge is permitted. No refresh-token subsystem is needed to extend an already-valid platform session.
- Where can existing HTTPS ingress or PIB's Product API safely implement same-origin cookie issuance, cookie-to-bearer forwarding and CSRF checks (without unnecessarily adding a standalone BFF service)?
- Do user and admin surfaces require separate cookie scopes/session audiences and conditional re-auth for admin-sensitive actions?
- Are there existing backend collection reads that can support Home/Updates efficiently without new endpoints?
- Does a consumer-facing status projection need to be tightened to prevent UI-visible internals or misleading status conflation?
- How will session compatibility be handled across independent UI/API deploys and canary rollbacks?

## 8. Scope and safeguards

This is a design-only document. No API/schema, IAM changes, new persistent session, deployment, branch promotion, user data access or spending is performed by writing it.

Source baseline: `web/src/App.tsx`, `web/src/api.ts`, `web/package.json`, `docs/implementation/local-web-experience-v0.1.md`, `docs/contracts/product-api-v0.1.md`, `docs/contracts/recurring-fulfilment-v0.1.md`.

## 9. Evidence of existing session reuse (5 November 2026)

- [Platform IAM session service](https://github.com/suyog19/suyogjoshi-platform/blob/main/services/identity/src/auth.py) — default `SESSION_TTL_SECONDS` 30 days, salted token hash, expiry/status checks, revocation.
- [Platform IAM public contract](https://github.com/suyog19/suyogjoshi-platform/blob/main/docs/api-contracts/platform-iam.md) — bearer token from OTP, `/me`, `/auth/logout`.
- [Website learner auth](https://github.com/suyog19/suyog19.github.io/blob/main/js/learner-auth.js) and [admin auth](https://github.com/suyog19/suyog19.github.io/blob/main/js/admin.js) — browser `sessionStorage` persistence, not an HttpOnly month-long cookie.
- [PIB PlatformIAM adapter](../../../src/pib/adapters/platform_iam/authorization.py) and [current React App](../../../web/src/App.tsx) — `/me` bearer validation and memory-only session respectively.

Security/architecture validation is still required: deployment config, cookie domain/proxy, CSRF, secure logout and cross-host integration are unverified.
