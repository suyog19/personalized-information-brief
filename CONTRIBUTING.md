# Contributing to PIB

PIB is a shared development application. Read [README](README.md), [current working architecture](docs/architecture/current-working-system.md), [developer setup](docs/onboarding/developer-setup.md), and [AGENTS.md](AGENTS.md).

## Branches and review

- Use updated `main` as the authoritative development baseline: branch new work from it and target PRs to `main`. `sj-integrated` is historical; do not base new capstone work on it. The current stabilization integration still requires its own PR/checks and owner merge approval. Use `feat/<capability>-<purpose>`, `fix/<area>-<purpose>`, `chore/<purpose>`, or `docs/<purpose>`.
- One coherent change per PR. Describe scope, affected contracts, migrations, risk, verification evidence, known limitations and rollback.
- Owner-approved collaboration policy (26 October 2026): all five collaborators may create PRs, review other authors' PRs and merge PRs, including into `main`. Direct pushes to `main` are blocked for everyone, including administrators. The latest-head Foundation gate and an up-to-date branch remain required; approvals, code-owner approvals and last-push approvals are optional. Independent and cross-capability review remain recommended, especially for shared contracts/security/migrations. GitHub does not allow authors to approve their own PRs.
- Semantic changes require documented general failure classes and appropriately separated Development / Validation / sealed Holdout evidence.

## Five capability review lanes

1. Research Intelligence: `src/pib/agents/research/`, research tools and prompt/skill behavior.
2. Evidence & Independent Evaluation: `src/pib/core/research_review.py`, evaluator and evidence rules, `evals/research/`.
3. Ongoing Fulfilment & Meaningful Change: `src/pib/application/fulfilment.py`, `src/pib/application/research_history.py`, recurring contracts/persistence; future meaningful-change services.
4. Relevance & Personalization: `src/pib/agents/knowledge_learning/`, memory, consent, personalization.
5. Product & Platform: `web/`, `src/pib/api/`, `src/pib/runtime/`, `infra/`, `migrations/`, `scripts/`, CI.

These lanes coordinate through shared contracts and the Application Orchestrator; they must not become separate competing architectures. `.github/CODEOWNERS` requests @suyog19, @git-shrjoshi, @ajay-ds-ai, @deshpande0477 and @Numinus1 for all changed files. Review requests are advisory; draft PRs request owners when marked ready. GitHub excludes the PR author from review requests, and each recipient controls notification delivery. @Numinus1 must accept the existing write-access invitation before access and automatic reviewer eligibility take effect.

## Tests and usage boundaries

Use the [Capability Development & QA Standard](docs/development/capability-development-qa-standard.md)
for scenario readiness, implementation, evaluator calibration and governed acceptance
of new capabilities or material changes. Its evidence gates supplement the rules
below and preserve the five review lanes; they do not grant spending or merge authority.

Run deterministic lint, unit, type and frontend checks for every code change. Run isolated PostgreSQL/Dapr tests for runtime/storage changes; browser checks for UI behavior. Record skipped or externally blocked suites.

Python 3.11 is the sole supported version. Use `python scripts/verify.py fast`,
`integration`, or `full` with the prerequisites in the
[CI execution policy](docs/development/ci-execution-policy.md). Hosted FAST and
risk-based INTEGRATION run on ready PRs; FULL is explicitly dispatched with an
approved cost ceiling. Require the latest-head Foundation gate; independent and
cross-boundary reviews are recommended. No automatic post-merge Foundation run.

Unpaid deterministic fixtures are not semantic reliability evidence. Model calls, source-provider calls, paid semantic evaluations and UAT reserve releases require explicit scope and budget authorization. Never tune HOLDOUT or reset operation ledgers to retry a charge.

Never commit secret material, user data, AWS caches, research-private exports or access tokens. Follow data-retention and immutable-evidence rules; do not erase historical failures. Stop and raise changes to canonical semantics, IAM/security, publication policy, Runtime/Agent boundaries, major dependencies, destructive migrations or financial controls.

Keep the README, architecture map, status, relevant contracts and setup guide in sync when behavior changes.
