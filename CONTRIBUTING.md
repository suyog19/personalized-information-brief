# Contributing to PIB

PIB is a shared development application. Read [README](README.md), [current working architecture](docs/architecture/current-working-system.md), [developer setup](docs/onboarding/developer-setup.md), and [AGENTS.md](AGENTS.md).

## Local demo and development

For the managed demo, install **Git, Python 3.11 and Docker Desktop with Compose v2**,
then start Docker's Linux engine. Download `pib-local.py` as described in the
[teammate setup guide](docs/development/teammate-demo-setup.md) and run:

| Platform | Command |
| --- | --- |
| Windows PowerShell | `py -3.11 .\pib-local.py setup` |
| macOS Terminal | `python3.11 ./pib-local.py setup` |

Fresh setup selects remote `main` unless `--branch` is supplied and starts Academic
Demo Mode with its existing initial defaults. The default managed installation is
`~/pib-demo`, with its checkout in `source/`. On Apple Silicon, Docker Desktop must
provide amd64 emulation; native ARM images are not supplied. No host Node/npm,
application Python packages, PostgreSQL, Dapr, AWS tools or Platform account is
needed to start the demo. Running source checks has separate dependencies below.

Sign in with an email and add your own funded OpenAI key through Administration
for real AI use. Startup, diagnostics and key storage make no provider calls. Email
ownership is unverified and every email has Admin access, so use localhost and
throwaway data only. The internal demo allowance is neither external credit nor a
provider-account billing cap. Learning/personalization consent starts OFF; privacy,
source rights, independent review, publication and accounting remain enforced.
The [approved demo design](docs/architecture/academic-demo-mode-v0.1.md) defines
the defaults and the narrow exception to ordinary real-Platform DEV IAM requirements.

Use `start`, `stop`, `status` and `doctor` for daily managed-demo operation.
Repeated setup preserves the recorded revision and valid saved settings; `update`
explicitly advances the retained branch and rebuilds after checking stopped/idle
execution. Different branches or initial ports require a separate directory.
Preserve installation metadata, both stable lock files, launcher state and all
matching Docker volumes. A refusal is not permission to delete authority, reset
accounting, copy credentials or recreate missing stores. See the setup guide for
port conflicts, interrupted initialization/updates and protected recovery limits.

### Working on code

Keep an **editable developer checkout separate from the managed demo checkout**.
Create a feature branch from updated `main` in that developer checkout. The
bootstrap intentionally refuses a dirty or externally switched managed checkout.
Do not use it to switch to an uncommitted development branch.

For unpaid work with demo initialization and email login, run from the developer
checkout root:

```powershell
# Windows
py -3.11 dev.py up --demo --providers simulated
```

```sh
# macOS
python3.11 dev.py up --demo --providers simulated
```

Use a fresh checkout-owned installation: an existing non-demo installation cannot
be converted or adopted. If another stack occupies the default ports, add distinct
`--web-port` and `--api-port` values on first startup. Simulated providers allow
sign-in/administration and report AI execution as unavailable. They do not generate
successful intent/research outcomes; use isolated deterministic fixtures for those
control paths. Real execution/verification retains the spending requirements below.

Frontend source changes reload through the existing bind mounts. Backend or
dependency changes need `dev.py up --demo --providers simulated --build`, using
the same Python command for your platform. Use `dev.py down` to stop that developer
installation while retaining its stores. The ordinary `dev.py up` persona mode,
explicit live demo mode and real Platform path remain in the
[developer quickstart](docs/development/developer-quickstart.md).

For host source checks, use your own Python 3.11 virtual environment with the
repository development/runtime extras, plus Node/npm and the `pib-app/package-lock.json` lockfile
when testing the UI. Follow the [CI execution policy](docs/development/ci-execution-policy.md)
for exact prerequisites and commands. Test PostgreSQL/Dapr resources must be
isolated from every running demo/DEV installation; never inherit provider keys or
point test fixtures at a teammate's data. Report actual platform coverage and skips;
Windows/Linux passes do not establish real macOS or Apple Silicon startup.

## Branches and review

- Use updated `main` as the authoritative development baseline: branch new work from it and target PRs to `main`. `sj-integrated` is historical; do not base new work on it. Use `feat/<capability>-<purpose>`, `fix/<area>-<purpose>`, `chore/<purpose>`, or `docs/<purpose>`.
- One coherent change per PR. Describe scope, affected contracts, migrations, risk, verification evidence, known limitations and rollback.
- Owner-approved collaboration policy (26 October 2026): all five collaborators may create PRs, review other authors' PRs and merge PRs, including into `main`. Direct pushes to `main` are blocked for everyone, including administrators. The latest-head Foundation gate and an up-to-date branch remain required; approvals, code-owner approvals and last-push approvals are optional. Independent and cross-capability review remain recommended, especially for shared contracts/security/migrations. GitHub does not allow authors to approve their own PRs.
- Semantic changes require documented general failure classes and appropriately separated Development / Validation / sealed Holdout evidence.

## Five capability review lanes

1. Research Intelligence: `src/pib/agents/research/`, research tools and prompt/skill behavior.
2. Evidence & Independent Evaluation: `src/pib/core/research_review.py`, evaluator and evidence rules, `evals/research/`.
3. Ongoing Fulfilment & Meaningful Change: `src/pib/application/fulfilment.py`, `src/pib/application/research_history.py`, recurring contracts/persistence; future meaningful-change services.
4. Relevance & Personalization: `src/pib/agents/knowledge_learning/`, memory, consent, personalization.
5. Product & Platform: `pib-app/`, `src/pib/api/`, `src/pib/runtime/`, `infra/`, `migrations/`, `scripts/`, CI.

These lanes coordinate through shared contracts and the Application Orchestrator; they must not become separate competing architectures. `.github/CODEOWNERS` requests @suyog19, @git-shrjoshi, @ajay-ds-ai, @deshpande0477 and @Numinus1 for all changed files. Review requests are advisory; draft PRs request owners when marked ready. GitHub excludes the PR author from review requests, and each recipient controls notification delivery. Collaborators must have accepted their own repository-access invitation before access and reviewer eligibility take effect; check current access in GitHub rather than relying on a dated invitation-status note.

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
