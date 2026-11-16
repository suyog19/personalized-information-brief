# PIB 189 final engineering integration

16 November 2026. **READY FOR PR/CI.** Both conditions from the independent review are resolved locally. Hosted Foundation remains required after a separately authorized push/PR; it was not triggered here. Genuine R0 execution still needs its separate authorization and the review's preflight checklist.

## Exact verified revision

Application and CI merge commit: **`617d4c394e940073b4025f7c749e12e0d9e3cc18`**.

Its parents are the reviewed implementation `4068f1887873d1c3ab3d871ac6191c7e94d64fcc` and freshly fetched `origin/main` `2d76a9610e941b6b0821b3e0f48cb8b48b2000b8`, including Fidelity PR #207. The merge was automatic and conflict-free. Before the CI correction, its tracked tree exactly matched the independently tested integration tree `3974eeee3e2c44be5da905f858687b09d5f4a5b9`.

The subsequent documentation commit adds only this verification note. Its exact branch-head SHA is supplied with delivery; all application and CI bytes remain those of the verified merge commit above.

## Review findings and correction

The [independent report](issue-189-independent-review-2026-11-16.md) is preserved byte-for-byte, SHA-256 `eda9582c361c06b4e307d225e94e17eb986a8566cfe0e2255a2b3dddcdb77e9b`. It records Engineering PASS, acceptable complexity, and two then-open PR/CI conditions: current-main integration and missing privileged execution of the new dual initializer test. This note closes those conditions without rewriting that historical assessment.

`.github/workflows/checks.yml` now includes `tests/integration/test_dual_snapshot_initialization.py` in the existing shard-0 `sudo env ... pytest` command alongside the original initializer/source-policy tests. No new job, weaker check, test exclusion, authorization rule or timeout adjustment was introduced by this correction. The Runtime timeout change in the merge is inherited unchanged from main.

## Focused verification

| Check | Result |
| --- | --- |
| Snapshot, source-policy, demo/launcher, both reader pins and CI partition/scope unit tests | 271 passed |
| Existing privileged source-policy/initializer/witness/cloud selection, including dual initialization | 33 passed, zero skipped; three restore cases locally deselected |
| Reader composition and Snapshot PostgreSQL storage | 24 passed |
| Snapshot UI Vitest | 6 passed |
| Ruff lint / formatting | Passed / 1,781 files formatted correctly |
| Mypy, Python 3.11 Linux target | Passed, 328 source files |
| TypeScript | `tsc -b` passed |
| Git whitespace, original source/evaluation/migration bytes | Passed; retained source and original engineering receipt unchanged |

The privileged JUnit record contains an executed, successful call to `test_dual_initialization_switch_restart_authority_and_preservation` (20.628 seconds), with no skip/failure/error element. It verifies fresh exact admission, 37 witnessed grants, R0/RΔ isolation, controlled selection, restart preservation, revocation and active/unresolved-work refusal. Local restore deselection does not change the hosted command, which retains all its existing checks.

`test_snapshot_live_snapshot_new_runs_keep_default_live_and_original_bindings` passed: omitted mode remains Live, Snapshot → Live → Snapshot uses the same service/authority, release selection affects future Snapshot admissions, and earlier bindings remain immutable. The dual bundle tests also passed network/direct-URL denial and rights-expiry/revocation cases. Reader tests passed v0.2 / Composer v0.14 / Fidelity v0.16 dispatch and preserved legacy v0.1 request/composition hashes.

Runtime execution tests used cached Python 3.11 Linux images, deterministic providers, one fresh isolated PostgreSQL server, an internal network and no published database port. No image rebuild was needed. Mypy ran in Python 3.11 with task-local type-checker dependencies after incomplete host tooling failed dependency discovery; those environmental attempts are retained in the logs. The previously reviewed Dapr/browser evidence applies to identical application bytes; no full application stack or browser campaign was restarted for this one-line CI correction.

Commands, JUnit files and diagnostic logs remain under `local-dev-private/issue-189-final-integration/`. The privileged command selected the same five modules as the workflow, with both test DSNs pointing only at this new server, root UID, and the explicit local `-k 'not real_restore'` restriction. Reader/storage fixtures used a separate database on that server. The server is stopped; its volume and diagnostics are retained. No existing installation, financial ledger or historical campaign was operated or amended.

## Scope and remaining gates

Research, World, Attention, Fidelity, core and Runtime semantics match merged main exactly. The only production-module differences from main remain the already reviewed dual-release implementation. No source release, prompt, migration, feature or evaluation framework was added. The independent report and original engineering receipt remain intact.

There is no remaining demonstrated local blocker to opening a PR and running CI. Full repository suites, hosted Foundation, restore tests, fresh-clone/build and macOS acceptance were not run here. The independent review's original 90-second browser timeout remains a recorded failure, alongside its successful follow-up readback; this task does not relabel it as a passed browser spec.

#206 remains an inherited recovery risk and was not fixed. Ordinary first R0 execution was demonstrated by the independent review using simulated transports; that is control-path evidence, not real semantic change detection. The next product milestone is one separately authorized authentic R0 brief with the review's source, version, capture and financial preflight, rather than further evaluation infrastructure.

No paid calls, real-model research, push, PR, hosted CI, deployment or merge into main occurred.
