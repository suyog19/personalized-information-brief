# Issue #143 persistent browser session candidate

**Historical implementation checkpoint.** The not-deployed statement below
describes this original checkpoint. Real DEV login, browser restart restoration
and logout were subsequently accepted; natural expiry and other unproven gates
remain unproven. See the [8 November source/deployment reconciliation and
Platform dependency disposition](pr160-owner-merge-readiness-20261108.md).

This candidate implements the owner's expanded implementation/testing scope for
[#143](https://github.com/suyog19/personalized-information-brief/issues/143).
It is not deployed or accepted in real DEV.

## Transport and authority

The independent consumer calls only same-origin `/browser/...` routes. The
opt-in `BrowserSession` ASGI adapter wraps the existing RuntimeAPI when
`PIB_BROWSER_ORIGIN` is a fixed HTTPS consumer origin and authentication uses
real PlatformIAM. The existing Platform base URL remains authoritative. No
session database, issuer, refresh token, sliding lifetime or dependency is added.

OTP verification terminates server-side. The adapter returns only user details
and absolute expiry; the bearer is stored in a `__Host-pib_session` cookie with
Secure, HttpOnly, SameSite=Strict, Path=/, no Domain, and Max-Age/Expires bounded
by Platform expiry and 30 days. Restoration never renews the cookie. Browser
JavaScript never receives the bearer. Only consumer tracking/research/brief
routes accept the cookie; admin and runtime routes keep explicit bearer auth.
ProductAPI still validates the session and resource ownership on every request.

Host/scheme must match the configured HTTPS origin. Every browser POST,
including OTP and logout, requires exact Origin and JSON. Cross-site fetch
metadata, duplicate sensitive headers, malformed cookies and conflicting bearer
headers are denied. Upstream destinations are fixed, redirects disabled,
requests and responses bounded, errors sanitized and responses private/no-store.

## Consumer behavior

Mount, focus and pageshow restore through `/browser/me`, retaining saved resource
URLs. Authority failures hide protected content. Absolute expiry also clears the
visible session. Cross-tab messages contain no identity, private content or token.
Web Locks serialize browser-profile OTP verification and logout so late
Set-Cookie responses cannot undo sign-out. Supported browsers need Web Locks and
working site storage; unsupported environments fail closed with guidance.

Logout immediately hides private content and notifies other tabs. Upstream
revocation must be confirmed before clearing a valid cookie. A timeout or other
unconfirmed result leaves the credential available for retry while a persistent,
nonsecret logout-pending marker prevents automatic restoration or a new login.
Retry survives reload and process restart. The only storage values are control
markers; there are no bearer tokens in localStorage/sessionStorage.

## Required platform dependency

The companion platform candidate makes SESSION, PROFILE and ROLE authority
reads strongly consistent and adds no-store Identity responses. Logout validates
token possession separately from user eligibility, permitting revocation of a
disabled, expired or deleted-user session without granting access. Normal `/me`
continues to deny those sessions. This prevents re-enabling a user from reviving
a session they explicitly signed out of. Both changes require independent
review and platform integration before real acceptance.

## Deployment and acceptance gates

No live infrastructure was changed. Existing repository topology establishes a
local HTTP Vite proxy, not a deployed trusted HTTPS consumer ingress. Deployment
must route `/browser` to this bridge and serve the consumer SPA with HTTPS and
private/no-store policy. It must not forward consumer auth directly to Platform
or expose the upstream OTP JSON. Configure trusted proxy forwarding explicitly;
never derive the allowed origin from request headers. Do not disable Secure or
Origin checks to run the consumer over HTTP. Admin remains independently built.

Read-only DEV configuration inspection found no session-TTL override, but the
deployed artifact default could not be established with available permissions.
Verify a newly created real session's absolute expiry or approved deployed
artifact binding before claiming 30-day DEV acceptance. Detailed environment
diagnostics are retained locally, outside this repository.

Per-request IAM validation intentionally remains uncached. Existing active-work
polling and concurrent tabs consume gateway capacity; validate real DEV throttle
and latency at representative concurrency before release. Do not cache an allow
decision to improve throughput. Valid stolen opaque bearers remain replayable
until revoked/expired; this work reduces browser credential exposure, not that
inherent bearer property. Requests authorized before a revocation completes and
bytes already displayed cannot be retrospectively withdrawn.

Real DEV OTP, trusted certificate/origins, browser restart, multi-tab logout,
revocation/disable and TTL acceptance remain gates requiring separately approved
deployment. Synthetic TLS/browser tests establish local control paths only.
Keep #143 open until required checks, reviews, merges and real DEV acceptance
are recorded.

## Verification

The PR records exact revisions and final results. Focused bridge tests exercise
day 1/29/30 with a controlled clock, cookie flags, fixation/rotation, malformed
authority responses, revocation/disabled denials, CSRF, logout retries and bearer
compatibility. Consumer unit/browser fixtures cover restoration, saved links,
late replies, profile coordination and storage failures. Local HTTPS harness
instructions and its synthetic boundary are in `tests/browser_session_https/`.

Rollback: deploy the prior consumer/backend artifacts together; disabling
`PIB_BROWSER_ORIGIN` removes cookie transport but preserves existing bearer API
behavior. It does not revoke sessions or change IAM infrastructure.
