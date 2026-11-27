# Local HTTPS browser-session control-path verification

This harness runs the actual `pib.api.browser_session.BrowserSession` ASGI
implementation behind Uvicorn TLS and serves the built consumer artifact.
Chromium uses a temporary persistent profile, closes its process, then reopens
that same profile. No Playwright route interception is used.

The Platform IAM HTTP adapter uses a synthetic `httpx.MockTransport`; the
Product API is a small synthetic authority-enforcing projection. The ephemeral
self-signed certificate is accepted by this test browser context. These tests
prove local TLS/cookie/browser control paths, **not deployed IAM, trusted public
certificate chains, real DEV ownership, capacity, or real DEV acceptance**.
The test-only control routes must never be installed in a deployed application.

## Run

From the repository root, install the existing Python runtime/test and consumer
dependencies, then build the consumer:

```powershell
npm.cmd --prefix pib-app run build:browser
.\.venv\Scripts\python.exe tests/browser_session_https/server.py
```

In a second terminal:

```powershell
node tests/browser_session_https/verify.mjs
```

Playwright's matching Chromium must be installed. An existing Chromium can be
selected with `PIB_TEST_CHROMIUM` (absolute executable path). The server and
browser must run in the same loopback execution environment. The server binds
only `127.0.0.1:18443`; it neither reuses nor stops another service. Stop the
server after the suite. Private keys and browser profiles use temporary folders;
the browser profile is removed by the suite and the key disappears on shutdown.

## Recorded result

2026-11-06: all **8 scenarios passed**; see `pib-app/test-results/browser-session-https.json`.

- OTP termination strips the upstream token; cookie is persistent, Secure,
  HttpOnly, SameSite=Strict, host-only and Path=/; JavaScript and browser storage
  contain no bearer.
- Page reload restores the session.
- Chromium process close/reopen with the same profile restores a protected deep
  link without another OTP.
- A second tab restores the shared profile; logout removes the cookie and
  clears private content in the other tab.
- Missing and hostile Origin values are rejected on an HTTPS OTP POST.
- Revoked and disabled synthetic authority deny the next protected request.
- Failed logout retains the cookie for revocation retry; reload continues to
  block session restoration; successful retry removes the cookie.

The initial deep-link run exposed an incorrect synthetic briefs response schema,
which was corrected before the complete successful run. No application change
was needed for that fixture correction. Python Ruff lint/format passed.
