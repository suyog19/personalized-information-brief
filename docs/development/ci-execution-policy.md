# CI execution policy

The Foundation checks workflow provides two stages:

- **Fast PR feedback:** Python 3.11 Ruff, format, mypy, unit tests, corpus inspection and build; Web unit tests and build.
- **Full verification:** Browser (Playwright), full Python tests on 3.11 and 3.14, and real PostgreSQL/Dapr runtime integration on both versions. These jobs require successful fast checks.

**Draft PRs:** Only fast checks run. Mark the PR *Ready for review* to run full verification on that commit. Every subsequent synchronize event on a ready PR runs full verification after fast checks. Main branch pushes and manual workflow_dispatch also run full verification.

**Merge policy:** Never merge a PR solely because the fast jobs passed. Full browser, Python and durable-runtime jobs must pass for the **latest PR head**. If branch protection requires status checks, update those check names after this workflow change; avoid configuring skipped full jobs as merge authorization for draft PRs. Prevent direct merges of draft PRs by review policy.

**Trigger discipline:** PR branches have no separate push run. Push events are restricted to main; per-ref concurrency still cancels obsolete runs on rapid consecutive commits. Prefer cohesive commits to avoid unnecessary cancellations.

**Trade-off:** Full checks continue for every update to a *ready* PR, so review-ready branches retain rigorous verification; draft mode and gated execution deliver fast iteration without dropping high-risk integration suites. No paid LLM calls are part of CI.
