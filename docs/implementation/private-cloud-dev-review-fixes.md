# Private cloud-dev independent-review corrections

This supersedes the fixed-allocation design in `3ab2c53`. Candidate is still
undeployed and unmerged. No credentials, provider enablement, live funding,
managed network policy or user database were changed. Paid spend remains $0.

## Changes

- Environment-only private opt-in cannot admit direct product/research factory
  calls. The dedicated bootstrap opens a validated context carrying its exact
  funded model and LocalIdentity. Lower factories check model, authentication and
  authorization identity, and reject missing/replaced models or dispatch guards.
- Any positive immutable model/research allocations totaling at most $10 are
  permitted; no mandatory $8/$2 split remains. Research model fees still count in
  both allocations conservatively. This is not a dynamically transferable pool.
  New pins use `private-cloud-campaign-v0.2`; existing history is never rewritten.
- Published Exa `auto` metadata pricing is $0.007 for at most ten results; the exact
  adapter request has no additional paid features. An underbounded or non-finite
  advertised tariff now prevents dispatch. Known overruns and ambiguous usage
  retain the existing reconciliation/hold paths rather than silently retrying.
- Private OpenAI requests pin `gpt-6-sol`, global endpoint and Standard/no-cache
  provider settings. Approved input/output ceilings must cover conservative
  published premiums; binding/programme/ledger pricing must agree.

Authoritative pricing sources, retrieved 5 November 2026:
[Exa pricing](https://exa.ai/docs/admin/pricing),
[Exa search request](https://exa.ai/docs/reference/search), and
[OpenAI GPT-6 Sol](https://developers.openai.com/api/docs/models/gpt-6-sol).
The [implementation contract](private-cloud-dev-live.md) gives exact scope and
ceilings. Published schedules are not proof of a particular account's tariff.
Actual account applicability, current prices, credentials and permitted network
access must be established separately before any paid call. If this cannot be
proven, live execution stays blocked.

## Verification

Python 3.11.17, isolated venv. The focused run passed **211 tests**:

```
python -m pytest -q tests/unit/test_private_cloud_review.py tests/unit/test_private_cloud.py tests/unit/test_developer_auth.py tests/unit/test_developer_launcher.py tests/unit/test_local_acceptance_budget.py tests/unit/test_conversation_budget.py tests/unit/test_research_configuration.py tests/unit/test_discovery_metadata_recovery.py tests/unit/test_discovery_reuse.py tests/unit/test_research_source_tools.py
```

Ruff lint and formatting passed for changed Python files. Mypy passed for the
five changed source modules. Tests include direct-factory denial, exact-context
identity, cleared context, alternate allocations, combined-cap rejection,
OpenAI under-ceiling/custom-endpoint denial, Exa under-reservation before any
transport attempt, exact metadata request shape, known overrun and ambiguous
usage. Existing model hold/conversation tests remain passing. The earlier
isolated PostgreSQL global programme/owner tests were not rerun: no SQL or
programme accounting code changed in these corrections.

Disposable Docker API and Vite containers used candidate source read-only, actual
PrivateCloudIdentity/LocalLogin/ProductAPI, fixture administration/tracking storage,
and disabled providers. Real Chromium against host loopback port 15174 verified:

- Local Admin sign-in, provider administration screen and sign-out.
- Local User sign-in, no Administration link, empty following screen and sign-out.

Evidence: `/workspace/cloud-dev-support/review-docker/journeys-result.txt`.
No successful capture, research or publication was fabricated. This is a Docker/UI
auth smoke test with stubs, not full funded Runtime/Dapr bootstrap or semantic
acceptance. An internal rootless Docker bridge could not publish the loopback
port; the test used an ordinary disposable Docker bridge with only the UI port
published to 127.0.0.1. Managed outbound policy and allowlist were not changed.
Containers used test-only root for read-only source access; production UID 10001
mount permissions are not established by this smoke test.

Targeted independent re-review is requested on this correction commit before
release. Existing cloud-dev continues to serve the earlier healthy simulated build.
No dependency on the owner's computer is introduced.
