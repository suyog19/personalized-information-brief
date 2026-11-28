# Persisted recovery browser witness

This unpaid synthetic control-path test uses the built consumer, production
`BrowserSession`, RuntimeAPI/ProductAPI, and an owned disposable PostgreSQL/Dapr
worker. It is not evidence of live IAM compatibility or model/source quality.

Build `pib-app/dist-browser` with `npm ci` and `npm run build:browser` in `pib-app`. Prepare the
isolated runtime test schema and Dapr configuration using the normal runtime
integration setup. Start the fixture from the repository root with Python 3.11:

```sh
PIB_BROWSER_FIXTURE_ORIGIN=https://pib143-integration-runner:18766 \
PIB_TEST_RESEARCH_CASE=quote-partial \
python tests/runtime/quote_browser_fixture.py
```

Set `PYTHONPATH=src`, `PIB_TEST_POSTGRES_DSN` to the owned disposable test database,
and the existing runtime/Dapr environment needed by `integrated_research_support`.
The only accepted origins are `https://localhost:18766` and
`https://pib143-integration-runner:18766`; the latter is a DNS alias assigned only
to the owned fixture runner on the isolated browser network. No live IAM URL or
provider credentials are needed. IAM exists only as an injected MockTransport.

Run from `consumer` in the browser container/on the browser host:

```sh
PIB_BROWSER_FIXTURE_ORIGIN=https://pib143-integration-runner:18766 \
PIB_BROWSER_SCENARIO=quote-partial \
npx playwright test --config playwright.recovery.config.ts
```

Repeat with both scenario variables set to `isolation-partial`. The config starts
no Vite server. TLS keys/certificates are ephemeral and include both allowed host
SANs; only this dedicated test browser ignores their self-signed trust error.
Production Secure/HttpOnly/SameSite, Host/Origin and no-store enforcement stays in
the actual bridge. Browser traces, screenshots, video and fixture access logs are
disabled to avoid recording credentials.

The witness submits OTP once, creates one root request, explicitly starts research
once, observes PARTIAL and the persisted run ID, then reloads the saved deep link.
It checks restoration without a sign-in prompt, repeated OTP/create/research,
credential JSON/storage/URL exposure, or a different terminal run. The isolation
case additionally preserves the exact quote-verification limitation. Existing
focused session/TLS tests retain expiry, logout, CSRF and multi-tab coverage.
