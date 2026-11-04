# Developer onboarding verification checklist

**Not yet signed off on a fresh clone.** Run on an isolated checkout/machine; record exact OS/versions, commit, date, tester and the command results without exposing credentials.

- [ ] Clone using own GitHub access.
- [ ] `npm ci`, Python install, Ruff, format, mypy and unpaid unit/Vitest/build succeed.
- [ ] Own IAM SSO assignment/profile is valid; no copied caches/credentials.
- [ ] Docker `build`, `up`, migration completion, Dapr/worker health and API `healthz` pass.
- [ ] UI at http://127.0.0.1:5173 loads and personal DEV OTP login works.
- [ ] Saved need / view / edit / remove basic path works with disposable personal test data.
- [ ] Run isolated PostgreSQL/Dapr tests: `./scripts/test-local-dev.ps1 -FullRuntime` and `./scripts/test-local-dev.ps1 -IntegratedResearch` when permitted; record exact pass/skip counts.
- [ ] Browser tests: install Playwright browsers using `npx playwright install` in `web` and run relevant suites with their required fixtures configured.
- [ ] `down` then `up` preserves data; `restart-app` refreshes workload creds without data loss.
- [ ] Archive/contract links and Mermaid display verified on GitHub.
- [ ] No paid research performed without explicit owner-authorized limits and personal ledger.
- [ ] Store findings in the PR using redacted, reproducible evidence.

**Do not claim complete onboarding until all required checks are evidenced.** Not every developer requires live research rights just to run unit tests.

RES-05 final Validation evidence is recorded [separately](../quality/reports/res05-final-validation.md).
Its exhausted private campaign must not be replayed; ordinary unpaid checks do not
require model credentials. A new real-model run requires its own owner allowance.

For the F03/F07 correction-context increment, run the focused
`tests/unit/test_research_correction_context.py` and isolated PostgreSQL
`tests/integration/test_correction_context_checkpoint.py` plus the
`correction-context` Dapr final-brief case. [Scope and limits](../implementation/research-correction-context-v0.1.md).
Use fresh test storage; preserve historical root-v0.2 stores/readers. No paid model
calls are needed for these mechanism checks.
