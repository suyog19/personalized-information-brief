# Issue #143 independent security and architecture design review

Review date: 2026-11-06. PIB baseline: `2f3c78df`. This is an independent
pre-implementation design review, not final implementation acceptance.

## Verified architecture

- The independent consumer lives in `consumer/`; independent admin is built from
  `web/src/admin-main.tsx`. Preserve their import/build boundaries.
- Consumer currently receives the Platform OTP bearer response, retains it in
  React memory and sends explicit Authorization. It omits cookies. Vite sends
  `/auth` and `/me` directly to Platform DEV; `/api` goes to local PIB.
- ProductAPI authenticates every request through its Authentication port and
  retains existing application ownership and authorization checks. RuntimeAPI
  routes `/api/` to ProductAPI and has separate bearer-authenticated runtime
  routes. A cookie bridge must not grant ambient access to runtime or admin paths.
- `docs/implementation/consumer-increment-a.md` explicitly records a topology gap:
  no reviewed HTTPS ingress was installed or tested. `compose.yaml` publishes the
  runtime on loopback only. Repository configuration is not deployed topology proof.
- Platform main `services/identity/src/auth.py`, blob
  `4f805da0d474842aca99559eca99ce3f09f98586`, implements fresh opaque sessions,
  salted token hashes, absolute expiry, revocation, user status and role checks.
  Its source TTL default is 2,592,000 seconds. `/me` exposes the existing absolute
  expiry; cookie lifetime must follow it without renewing expiry on reads.

## Minimal recommended implementation

Place a small ASGI browser-session adapter in front of the existing runtime,
configured explicitly with the trusted HTTPS consumer origin and fixed Platform
IAM base URL. Route consumer `/auth`, `/me` and allowed consumer `/api/v1/tracking`
paths through it. Keep existing bearer requests compatible and preserve ProductAPI
authentication. Do not install a second session store or issuer.

The adapter exchanges OTP server-to-server, validates response shape and current
ACTIVE USER eligibility, sets the existing bearer only in a
`__Host-` Secure, HttpOnly, SameSite cookie with Path=/ and no Domain, and returns
an allowlisted user/session projection. It must never relay the raw OTP verify
response or upstream errors. Bound cookie expiration to Platform expiry and at
most 30 days; never reset it on restoration. Reject malformed/duplicate cookies
and conflicting authentication credentials. A server-issued fresh token after
successful OTP prevents fixation; never accept client-supplied session material
as a login result.

Require exact configured Origin, JSON content type, and a non-simple custom
request header for browser mutations, including OTP request/verify and logout.
Reject missing, null, duplicate and untrusted Origin values. Do not construct the
trusted origin from Host, forwarded headers, or request input. SameSite alone
does not protect against malicious sibling origins. Do not add wildcard CORS or
fallback to bearer exposure when cookie transport is unavailable. Restrict cookie
authentication to the consumer route allowlist; independent admin/legacy clients
retain their existing explicit bearer flow.

Forward only necessary headers server-to-server; never forward browser Cookie,
Origin, Host or authorization to arbitrary destinations. Reject redirects, bound
body sizes/timeouts, redact all failures, avoid debug logging and do not cache
authority decisions. Apply private/no-store, nosniff and restrictive referrer
policy to auth and private responses. The browser calls same-origin paths with
credentials enabled and no token field in its Session model. Protected HTML and
API responses need no-store policy at the real ingress as well.

Logout must revoke the underlying Platform session before reporting success. A
timeout is an unconfirmed revocation, not successful logout. Clear visible private
state and notify sibling tabs immediately, preserve a safe retry path when
revocation is unconfirmed, and never restore a visibly signed-out session merely
because the cookie remains. Do not emit tokens, identity or private content on the
cross-tab channel. Request generation guards must discard stale read/login replies
after logout. Revalidate on restored pages, focus and browser history restoration;
server authentication remains authoritative for every request.

## Blocking findings and acceptance gates

1. **Platform freshness:** `authenticate_token` session `get_item`,
   `AuthRepository.get_user` and `list_roles` omit `ConsistentRead=True`.
   Consequently a completed revoke/disable can be followed by an eventually
   consistent read of prior state. A bridge cannot repair that without creating
   forbidden competing authority. Correct authority reads and test the contract
   in a separately reviewed Platform change. This is necessary for immediate
   next-request denial. Requests already authorized before revocation and already
   displayed bytes cannot be retrospectively withdrawn; record that boundary.
2. **Deployed TTL only partially established:** read-only configuration inspection
   found no session-TTL override. The default embedded in the deployed artifact
   remains unverified because artifact inspection is not permitted by the current
   read-only role. Bind deployed source or observe a newly created real session's
   absolute lifetime before claiming deployed 30-day TTL. Detailed environment
   diagnostics remain local and are excluded from this repository.
3. **Trusted HTTPS topology unverified:** local HTTP Vite is not proof of Secure
   cookie retention, TLS termination, proxy header trust or deployment safety.
   Obtain approved real DEV HTTPS ingress/origin configuration, ensure `/auth`
   cannot bypass the bridge, and test real IAM there. Do not disable Secure or
   relax Origin enforcement for local browser tests.
4. **Final review required:** review exact implementation head independently,
   including response allowlisting, failure logging, legacy bearer compatibility,
   session fixation, expiry at day 1/29/30, malformed cookies, CSRF, restart,
   multi-tab logout, revoke/disable and protected deep links. Mocked/intercepted
   browser responses establish frontend control paths only.

Verdict: the constrained same-origin bridge is an appropriate minimal design;
implementation may proceed within the owner's authorization. Integration/closure
must remain blocked until the authority-read finding is resolved, final security
review/checks pass, and real HTTPS DEV acceptance is recorded. This review grants
no deployment, live IAM mutation or new infrastructure authority.

## Platform patch preliminary review

The proposed `platform-143` diff adds `ConsistentRead=True` to the three
authentication authority reads (session, user profile, roles), and adds
private/no-store headers to the shared Identity response helper. These are the
appropriate minimal corrections, preserve the bearer contract and require no new
IAM permissions or storage. Regression tests must assert the consistency flags
and private-response headers. This is a preliminary diff review, not an exact-head
final verdict or deployment approval.

## Preliminary browser bridge review

Reviewed `src/pib/api/browser_session.py` and its opt-in runtime wrapper while
implementation was in progress. The `/browser` route namespace isolates cookie
authentication from existing bearer API, runtime and administration routes.
Configured HTTPS Host/Origin checks, duplicate credential-header rejection,
SameSite=Strict host cookie, response projection and no-store handling follow the
design. Exact Origin plus JSON content type is sufficient CSRF enforcement here;
a separate custom header is optional defense rather than a release requirement.

The initial draft accepted upstream logout 403 as confirmed sign-out and had only
per-I/O upstream timeouts. Both were corrected after review: 403 now fails closed,
and upstream calls have a total asynchronous timeout. One existing Platform
semantic gap remains: logout authenticates active user eligibility before
revoking, so a disabled-user session can return 401 without being revoked. It can
become valid again after re-enable. To claim authoritative logout in that case,
the Platform must validate token proof separately from eligibility and revoke the
proved session without granting access. Expired/revoked/malformed proof should
retain safe, non-disclosing behavior. This needs tests and final review.

