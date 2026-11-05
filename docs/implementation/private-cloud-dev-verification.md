Historical verification of candidate `3ab2c53`. See [review corrections and newer verification](private-cloud-dev-review-fixes.md) for the current design; the original $8/$2 split is no longer required.

# Private cloud-dev candidate verification

Base: `3a6a9c952140c9e0ff95644523fdc006954bb6bc`, main with #145 increment A
merged through #146. Candidate branch: `feat/private-cloud-dev-live`.
The original running checkout remains at `137a302642fbdaa46518010b4f8c26eed14524c0`.
No frontend sources were changed, no remote branch was pushed, and no deployment
or merge was performed. Independent reviewer sign-off remains pending.

## Deterministic checks

Python 3.11.17, isolated local virtual environment:

```
python -m pytest -q tests/unit/test_private_cloud.py tests/unit/test_developer_auth.py tests/unit/test_developer_launcher.py tests/unit/test_local_acceptance_budget.py tests/unit/test_conversation_budget.py tests/unit/test_research_configuration.py tests/unit/test_product_tracking.py
# 149 passed
python -m pytest -q tests/unit/test_developer_launcher_concurrency.py tests/unit/test_developer_knowledge.py tests/unit/test_local_budget_bootstrap.py
# 15 passed
```

Ruff lint and format checks passed for all nine changed Python files. Mypy passed
for six affected source files, including the private-cloud composition and model
budget callback. `git diff --check` passed. Full repository Foundation/CI and
full integration suites were not run.

A separate disposable PostgreSQL 17.6 container on host loopback port 15433
executed real schema/storage checks using synthetic inputs only:

```
python -m pytest -q tests/integration/test_integrated_research_storage.py -k 'global_concurrent_budget or cross_owner'
# 3 passed, 16 deselected
```

This witnesses existing PostgreSQL global programme reservation serialization and
cross-owner/tenant denial. It does not establish live provider pricing, licence
rights or semantic quality. The disposable container and its anonymous test data
volume were removed after the checks; the cloud-dev database was untouched.

## Browser journeys in existing cloud-dev

Real Chromium / Playwright at `http://127.0.0.1:5174`:

- Local Admin: sign in, decline the optional personalization prompt, open
  Administration and the LLM Providers screen, then sign out.
- Local User: sign in, confirm Administration is absent, observe that Continue is
  disabled in simulated-provider mode, open What I know about you, then sign out.
- Both journeys return to the signed-out UI. No provider enablement, credentials,
  funding, user consent or knowledge records were changed.

These are basic journeys against the earlier **simulated** deployed build. They
are not evidence of deploying the candidate or completing an actual information
request. No paid calls were made; total paid verification exposure is $0.

## Separate review pass and remaining gates

The implementation was inspected again after testing: production/default denial,
loopback inheritance, mode-change worker revocation, programme fingerprint pins,
model pre-dispatch checks under the existing lock, and existing global PostgreSQL
programme admission were checked. This self-review is not independent sign-off.
The fixed disjoint allocation intentionally counts research model fees twice;
it may exhaust early instead of using the full $10. No money transfer/refill is
implemented. Local Admin configuration remains available, but Local User alone
may start funded activities under this exception.

The worker still reports no configured secrets/runtime variables/outbound identity;
OpenAI/Exa/IAM destinations are not in its package-manager network policy. A saved
configuration change may require a new instance through supported provisioning.
No supported configuration/provisioning control is exposed to this worker.
Action-time credential/network authorization and owner deployment approval remain
required. Real governed campaign files, programme installation, current source
rights and tariff inputs must be verified before dispatch. The legacy signed
research-preflight CLI remains Platform-IAM-specific; it is not a dependency of
the private-cloud runtime and is not claimed as verified here.

All services in the existing simulated cloud-dev instance remained healthy after
verification. There is no dependency on a process on the owner's computer.
Instance teardown persistence remains unverified.
