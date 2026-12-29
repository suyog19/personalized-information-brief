# AGENTS.md — PIB collaborative engineering policy

## Mission and scope

Maintain the existing **integrated development application** described in [current system architecture](docs/architecture/current-working-system.md). PII's six conceptual responsibilities are semantic goals, not a mandated six-step deterministic workflow or six independent services. PIB is not a production deployment.

**Cloud Dev** is the canonical name of the hosted PIB environment retired on 29 December 2026 at
`https://pib-dev.suyogjoshi.com`. In historical requests and records, “cloud demo”
and “Academic Cloud Demo” refer to this same installation. Use **Cloud Dev** in new
work and consult its [retirement record and historical runbook](docs/deployment/pib-dev-academic-cloud-demo.md).
**Academic Demo Mode** remains the feature and localhost setup name.

## Authority and precedence

Preserve established contracts. When guidance conflicts, resolve in this order:
1. Security, authorization, privacy, retention and immutable-evidence constraints.
2. [Core invariants](docs/architecture/core-invariants.md), [canonical intent semantics](docs/contracts/canonical-intent-semantics-v0.1.md) and applicable accepted domain contracts.
3. [Intent Formation Agent contract](docs/contracts/intent-formation-agent-v0.1.md), charter and flow; [Runtime capability contract](docs/architecture/pii-agent-runtime-capability-contract-v0.1.md).
4. Accepted architecture ADRs, including [Runtime selection](docs/architecture/adr-pii-agent-runtime-framework-selection-v1.md) and [Application orchestration boundary](docs/architecture/application-orchestration-product-boundary-v0.1.md).
5. Evaluation partition rules, frozen rubric/corpus and publication gates.
6. Versioned implementation and tests; this document guides development but does not silently amend a higher contract.

Escalate ambiguities; do not pick a lower-precedence rule because it is easier to implement.

## Architecture boundaries

- **Agentic-first:** models interpret meaning and choose semantic investigation actions; reusable skills/tools are capabilities, not obligatory procedural stages. Prefer evidence over fashionable decomposition. Do not force six separate agents.
- **Intent Formation Agent #1:** owns understanding, WorkingIntent, clarification decisions, Fidelity Review and IntentProposal. Preserve established semantic behavior unless separately approved.
- **Application services/orchestration:** admission, owner/version checks, canonical commitment, product projection and sequencing. Agent output alone has no authority to mutate canonical truth.
- **Shared Runtime:** domain-neutral execution, Dapr workflow, durable operation identities, idempotency, bounded retry/recovery, tracing and accounting.
- **Research Agent:** bounded adaptive action selection, licensed source discovery/inspection, supported findings and proposal. Search candidates are not evidence.
- **Independent Evaluator:** separate semantic judgment, cited objections and review version. Deterministic code enforces schema, authority, provenance, eligibility, budget and publication veto.
- **Adapters:** OpenAI, Dapr, PostgreSQL, platform IAM and OpenTelemetry must remain behind PII-owned contracts; no vendor SDK types in production domain contracts.
- **State:** canonical intent, working conversation, user knowledge, research observations, evidence, Dapr workflow state and financial ledgers are separate.

## Quality discipline

- Fix generic failure classes; never special-case identifiers, frozen scenarios, provider errors or evaluator answers to earn a pass.
- Development, Validation and sealed Holdout are strictly separated. Do not inspect or tune against Holdout during ordinary development.
- Tests with fixtures establish control-path behavior, **not real-model semantic quality**. Evaluate end-to-end outcomes and important intermediate checkpoints; record failures and unknown charged operations.
- Researcher, evaluator, prompts, skills, models, contracts, JSON schemas, rights and evaluation criteria must retain explicit versions and reproducible attribution.
- Preserve original user expression, supported quotes/observations, study scope, uncertainty, provenance, license/rights limitations and retained execution history. Do not fabricate an acceptance.
- Preserve Agent #1 behavior; don't retune it to make research easier.

## Security, data and cost

- Except for the bounded Academic Demo Mode exception below, real platform DEV IAM is mandatory for real execution; no local allow-all bypass, fake principals, copied sessions, SSO cache or shared credentials.
- Owner-approved exception (#184, 14 November 2026): the explicit isolated localhost Academic Demo Mode may use versioned simulated-email identity and its narrow local authorization policy for real PIB execution. Its launcher may initialize existing policy and internal funding stores once for a new/empty demo installation, without manual approval ceremonies. Preserve owner/tenant, consent, privacy, source/witness, independent review, publication, accounting and retained-state guards. Developers supply their own funded provider accounts. This exception does not apply to public pib-dev/production, existing synthetic personas, paid agent verification, deployment or financial reserve release. See [approved demo design](docs/architecture/academic-demo-mode-v0.1.md).
- Each developer uses own authorized accounts, credential sources, local Docker volumes, research configuration and governed usage.
- Never commit credentials, bearer/OTP material, private user records, exports, local ledgers or model responses containing secrets. Keep tracked historic evidence intact until a privacy-safe remediation is approved; deleting a file does not remove Git history.
- Model/provider calls, live semantic evaluation, provider reconnaissance and budget reserve release require explicit approval and cost ceiling. Record spend, unresolved exposure, run IDs, prices and errors. Never discard ledgers to retry an uncertain charge.
- Destructive migrations, changes to owner/retention/consent boundaries, IAM permissions, or production deployment require explicit owner and relevant security review.

## Local demo setup and development

- Follow the [teammate setup guide](docs/development/teammate-demo-setup.md) and [approved demo design](docs/architecture/academic-demo-mode-v0.1.md). `pib-local.py setup` selects remote `main` unless `--branch` is explicit, creates an isolated managed checkout and delegates defaults to the existing demo initializer. Keep one authoritative implementation of those defaults; do not duplicate policy or funding logic in bootstrap scripts.
- Windows and macOS require Git, Python 3.11 and a running Docker Linux engine with Compose v2. Startup dependencies run in containers; host development/test dependencies are separate. Apple Silicon uses the existing amd64 emulation. Report actual Windows, Linux and macOS evidence separately; POSIX fixture results do not establish Mac hardware acceptance.
- Keep the managed demo checkout clean. Make code changes on a feature branch in a separate developer checkout and use its `dev.py` launcher; see [CONTRIBUTING.md](CONTRIBUTING.md). Do not edit, reset, stash or switch the managed checkout to work around bootstrap guards. Ordinary persona/Platform modes and other installations retain their existing behavior and resources.
- Apply initial defaults only to a genuinely new/empty demo installation. Retained startup verifies authority and preserves Admin/provider settings, user consent, programme identity, expiry and accounting. Learning and personalization consent remain OFF until the owner explicitly enables them. Demo identity is unverified and grants Admin access: localhost and throwaway data only, without public hosting or tunnels.
- Setup, key storage, readiness and diagnostics must make no model/provider calls. Internal allowance initialization under #184 is not provider credit or authorization for agent-initiated paid verification. Use simulated providers or deterministic transports for unpaid development; simulation must show unavailable AI capabilities rather than fabricated success. Real-provider checks retain explicit scope/cost approval requirements.
- Preserve the managed installation metadata, stable lock files, launcher state and matching Docker volumes together, including the independent source witness and credential/key stores. Missing, orphaned, partial, pending, expired or uncertain authority must fail clearly. Never delete/recreate ledgers, markers, keys or stores to make setup pass, refill allowances, extend expiry, certify a restore or release unknown charges.
- `start` reuses the recorded revision; `update` is explicit, requires clean fast-forward source history, and checks stopped/idle execution before replacement. Do not automatically repair interrupted updates, roll back protected data, amend retained limits or stop unrelated processes to free ports. Preserve failures for diagnosis and follow the existing operator procedure for protected amendments/recovery.

## Tests and working practices

- Focused feature branches and reviewable PRs; report exact revisions, test commands/results, unrun suites and known risks.
- Run relevant Ruff/format/mypy/pytest/Vitest/TypeScript checks; isolated PostgreSQL/Dapr integration and browser tests when relevant. Fresh-clone readiness is its own evidence requirement.
- Maintain migrations append-only and backward compatible; do not rewrite historic SQL or frozen evaluation corpora. Preserve source/evidence digests.
- Update README, [current status](docs/status/current-project-status.md), [architecture](docs/architecture/current-working-system.md), onboarding and relevant contracts when behavior changes.
- Follow [CONTRIBUTING.md](CONTRIBUTING.md), preserve the five review lanes and recommend cross-boundary review for shared contracts. Owner-approved policy (26 October 2026) permits all collaborators to create, review and merge PRs without mandatory approval; direct pushes to `main` are blocked for everyone, including administrators, and the latest-head Foundation gate remains required. No silent merge.

## Stop / escalation

Pause and seek a decision for changes to canonical semantics, Agent/Runtime boundaries, IAM/consent/retention, independent publication authority, frozen evaluation policy, major dependencies, paid budget, deployment or destructive data operations. Otherwise proceed with bounded unpaid development and honestly documented verification.
