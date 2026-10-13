# Archive movement manifest

Baseline: `fb6997d05934fbc5e693792931da6e60ecf40a44` (merged PR #73).

These historical handoffs have been copied to archive and their original paths replaced by stable pointers, so existing inbound links do not break. The archived bodies retain their historical claims and references are adjusted for their new locations. No evaluations, ledgers, runtime code, migrations or tests were moved.

| Former location (now redirect) | Preserved copy | Classification | Reason |
|---|---|---|---|
| `docs/implementation/integrated-research-workbench-iteration0.md` | `archive/implementation-handoffs/integrated-research-workbench-iteration0.md` | SUPERSEDED | Iteration 0 implementation specification; integrated feature now on main |
| `docs/implementation/iteration0-complete-build-codex-handoff-v1.md` | `archive/implementation-handoffs/iteration0-complete-build-codex-handoff-v1.md` | HISTORICAL | Completed Codex implementation charter for PR #73 |
| `docs/implementation/research-workbench-checkpoint1.md` | `archive/implementation-handoffs/research-workbench-checkpoint1.md` | HISTORICAL | Intermediate read-only workbench milestone |

## Exclusions

`docs/implementation/first-briefing-delivery-plan-and-progress-v1.md` and `docs/implementation/pib-team-demo-2026-10-13.md` remain at their original locations, pending the authoritative project-status rewrite. All `evals/`, `research-poc/`, `migrations/` and source/test trees remain untouched.

## Verification outstanding

- Full-tree inbound reference scan and GitHub-rendered relative link check.
- Exact-head CI and any corresponding test execution.
- Historical evidence integrity verification.

The original paths continue to resolve even before these checks. No claim of complete fresh-clone or full repository verification is made.
