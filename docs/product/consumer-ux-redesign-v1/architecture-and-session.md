# Consumer Frontend Boundary & Session Design (Draft v0.1)

Prepared 2026-11-05; proposal only — do not implement or promote without architecture/security review. Read with [design brief](./design-brief.md) and [journey inventory](./journey-inventory.md).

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

**Current gap:** Access token is held only in React state; reload loses it. Extending `localStorage` token lifetime is not acceptable.

**Recommended implementation:**
1. Keep the established Platform IAM as identity authority; do **not** invent a new password store or duplicate user database.
2. On successful verification, issue an **opaque, high-entropy, server-managed application session** using a Secure + HttpOnly + appropriate SameSite cookie; use a host-only cookie where possible. Browser JavaScript never reads the session credential.
3. Persist session authority on a server-side store with subject, tenant, current IAM membership/role status, issue time, expiry, revocation, rotation and audit metadata. Store hashed selectors/tokens as appropriate; never log raw cookies.
4. Set absolute expiry to 30 days from login; require new authentication on expiry. This is simpler and more predictable than silently extending beyond the requested month. Revisit idle timeout only with explicit owner/security decision and revised UX promise.
5. If the upstream IAM token expires earlier, renew/validate upstream authority server-side using an approved credential/refresh mechanism. If the Platform IAM cannot support this securely, treat the month-long persistence requirement as **blocked** rather than pretending the SPA can fix it.
6. Protected Product API calls authenticate through a server-validated session, enforce current principal/tenant/authorization and respect existing privacy/deletion/programme gates. Reads and mutations may have stricter freshness/re-auth rules for sensitive actions after risk assessment.
7. Use CSRF protection for cookie-authenticated mutations, strict origin checks and modern browser protections. Disable cross-origin leakage, enforce TLS, appropriate cache-control, and resource-access checks. Avoid wildcard credentialed CORS.
8. Sign out must revoke server session, clear cookie and broadcast a local logout state to open same-origin tabs. It must remain effective after page reload and server restarts. Privilege revocation/compromise/account disablement may terminate earlier than day 30; explain in UI rather than promising impossible unconditional persistence.
9. Browser history may hold routes but must not retain protected cached views after sign-out; private API responses are `no-store` and client query cache is cleared. Offline storage of sensitive briefs is not authorized by this proposal.
10. An in-progress pre-login example draft is **not a session credential**; preserving it briefly in client memory or session-only draft storage should follow privacy minimization and explicit UX behavior.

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

- What session refresh/validated-login mechanics are supported by Platform IAM today?
- Where will existing HTTPS ingress implement same-origin proxying and cookie issuance (without unnecessarily adding a standalone BFF service)?
- Do user and admin surfaces require separate cookie scopes/session audiences and conditional re-auth for admin-sensitive actions?
- Are there existing backend collection reads that can support Home/Updates efficiently without new endpoints?
- Does a consumer-facing status projection need to be tightened to prevent UI-visible internals or misleading status conflation?
- How will session compatibility be handled across independent UI/API deploys and canary rollbacks?

## 8. Scope and safeguards

This is a design-only document. No API/schema, IAM changes, new persistent session, deployment, branch promotion, user data access or spending is performed by writing it.

Source baseline: `web/src/App.tsx`, `web/src/api.ts`, `web/package.json`, `docs/implementation/local-web-experience-v0.1.md`, `docs/contracts/product-api-v0.1.md`, `docs/contracts/recurring-fulfilment-v0.1.md`.
