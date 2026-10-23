# Local launcher personalization setup — 23 October 2026

Implementation was prepared on `chore/clean-local-dev-20261023`, based on
`fd63c69b7420188cec2590e5b2aadc3ee5f67e04`, in the separate
`personalized-information-brief-clean` worktree. The owner subsequently requested
PR publication targeting `main`; no merge is authorized by this record.

The new launcher previously left knowledge privacy and authority configuration
empty, without an operator service to initialize its own database. Knowledge APIs
therefore denied access before users could manage consent.

The launcher now wires the existing privacy factory and independent authority
directory into the runtime, with a read-only bind. `initialize-knowledge` and
`invalidate-knowledge` run the existing operator module against the checkout's own
database under its migrator role. Existing empty-state refusals, invalidation and
populated-restore quarantine remain intact. Initialization is explicit, never part
of startup. These commands and the configuration diagnostic share the installation
lock. Complete permitted disposable reset removes the known independent markers
only after all owned volumes have been deleted; live-history reset is still denied.

`restart-app` recreates only the runtime from the saved overlay, preserving live
mounts. Platform mode requires the operator's own fresh workload credentials.
An ordinary unchanged `up` may reuse its running container, so it is insufficient
to reload newly initialized authority. Initial Platform startup also no longer
tries to stop containers through a generated overlay that does not yet exist.

`knowledge-preflight` instantiates the policy factory using an unavailable model
and checks its wiring plus restore marker. It constructs no live provider and
does not certify authenticated-user authorization, consent, semantic quality,
provider credential validity or funded execution. Simulated execution still uses
the unavailable model. User settings remain independent and no consent is set by
operator initialization.

## Executed verification

Commands used Python 3.11 with the existing developer environment; source imports
were explicitly pointed at this worktree's `src`.

| Command | Result |
| --- | --- |
| `python -m pytest tests/unit tests/runtime -q` | 2795 passed, 132 skipped, two existing serialization warnings |
| `python -m pytest tests/integration/test_local_knowledge_initialization.py tests/integration/test_local_restore_gate.py -q` | 2 passed against a separate disposable PostgreSQL container/database/network; test resources removed |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | Passed, 1411 files |
| `python -m mypy --platform linux src` | Passed, 268 source files |
| `npm test` in the web container, local Vite flags cleared | 148 passed |
| `npm run build` in the web container | TypeScript and Vite passed |
| `git diff --check` | Passed |

Native Windows whole-source mypy reports 14 existing POSIX API attribute errors
in `provision_secrets.py` and `encrypted_file.py`; the new module also passes its
focused native Windows mypy check. The supported Linux target passes as above.
The skipped Python cases require Linux identities, optional extras or explicitly
isolated PostgreSQL/Dapr infrastructure. Full Dapr workflow and real-session browser
acceptance were not run. Fixtures do not establish semantic reliability.

## Applied to the new installation

The owner-authorized separate installation `pib-dev-f569967abeb3` was rebuilt with
Platform IAM and simulated providers. Its existing credentials were retained.
`initialize-knowledge` succeeded, followed by `restart-app` and
`knowledge-preflight`: privacy, sanitizer, knowledge configuration and restore
matching all returned true. The authority file exists, its runtime mount is
read-only, health reports all four dependencies true, and the frontend returns
HTTP 200. A read-only aggregate query found zero persisted consent records after
initialization. No user session was copied or impersonated, and no paid provider
call or ledger modification was performed. Existing owner DEV was preserved.
