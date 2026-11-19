# Intent Formation recovery (#237)

19 November 2026. Development/demo implementation on remote-main baseline
`0e4da363e6c71743960bc63cae30486904706318`, branch
`fix/intent-formation-recovery-237`. The owner's subsequent implementation request
supersedes the issue's earlier plan-only restriction. No paid verification,
deployment, historical-run continuation, PR or merge was performed.

## Boundaries and versions

Agent `semantic-v0.14` selects formation/Fidelity `v0.13` and the common
`clarification-attribution-v0.2` instruction projection. Canonical semantics remain
`v0.1`; provider output schemas remain `semantic-v0.1.2`. The original common
projection, manifest and v0.12 role assets remain unchanged. Explicit
`semantic-v0.13`/prompt `v0.12` execution retains its old instructions, operation
identities and flow. Runtime's existing complete-envelope compatibility check is
unchanged: upgrading a deployment does not silently migrate an old run or revive
a terminal failure.

Agent #1 still interprets meaning, chooses clarifications and performs fresh
Fidelity. Application integration supplies controlled rejection feedback and
commits proposals; the canonical validator never rewrites a field. No additional
agent, service, ledger, dependency or migration is introduced. Model and canonical
operations continue through the existing Runtime and owner/version fences.

## Durable recovery

The existing canonical evidence/authority validator is shared by the advisory
candidate check and final acceptance. Early checks run before Fidelity and grant
no acceptance. Final commitment freshly checks evidence and authority. Exact
authority/support mismatches can emit `intent-validation-v0.1` feedback only after
all referenced records passed owner, conversation, immutable and source-class
checks. Foreign, absent, mutable and assistant evidence never receive this route.
Existing representation checks are shared as well; genuine blocking uncertainty
returns to Agent #1's existing question/stop policy.

Local representation checks and a gateway schema rejection with a durably known,
settled response can also return bounded feedback. A provider exception, error
code alone, missing receipt or uncertain charge cannot authorize that route.
Feedback contains bounded field paths, reasons, candidate revision and permitted
references/classes, without provider prose. Feedback is control information and
cannot be cited as user/world evidence.

New runs checkpoint working candidates and exact review snapshots through the
existing Runtime repository. A proposal is checkpointed before commitment;
rejection/history and selected repair round are checkpointed before further work.
Canonical keys bind the complete materially distinct proposal fingerprint. Lost
commit acknowledgements replay that same key before another proposal is admitted.
Original model operations, failed attempts and unknown exposure remain retained.

At most two automatic repair rounds are available per run. An identical field /
reason / support failure stops earlier. Every amendment needs a new revision and
fresh Fidelity. Existing call, token, step, timeout, funding and clarification
limits remain in force; a repair is not a user clarification. New product
admissions pin the existing funded operation profile when configured, otherwise
the standard finite profile. They do not amend allowances or retained profiles.
Each repair formation admission
includes the mandatory review's existing role ceilings through Runtime sequence
capacity and the existing funded prospective-tail mechanism. Missing ceilings or
unsettled work refuse further dispatch. Future funds are not held or replenished.

Timeouts, unknown charges, conflicting state, cancellation, version mismatch,
denied evidence and unclassified errors interrupt safely. Existing technical
recovery remains authoritative. A diagnostic reference and permitted next step
are displayed; status reads never create a new repair admission. Historical
failures remain historical.

## Shared product behavior and both clients

The existing `working`, `needs_input`, `saved`, `error` states receive additive
`formation-recovery-v0.1` detail, including phase, run/revision, permitted actions,
optional draft and diagnostic reference. List cards also receive the message.
Absent/unknown recovery versions reveal no draft and grant no mutation action;
read-only refresh remains available. Both clients render the same semantics.

Only exact owner-authorized retained **user wording** is displayed as draft input.
Rejected/schema-valid model prose and a prior PASS alone are not display authority.
The draft explicitly says it is not a saved interpretation. No model call is
needed to render it. Unavailable evidence yields an unavailable-understanding
message. Research components remain restricted to saved current requests,
including during edits with an earlier accepted version.

Semantic inability or exhausted semantic repair may offer an explicit edit.
The existing `/changes` command rechecks terminal eligibility, outstanding Runtime
reservations, owner, ETag and run fences. It admits a new attempt linked by
`previous_run_id`, carrying reauthorized prior conversation evidence. It does not
resume or relabel the old failure. Cancellation, access/version/control failures
and uncertain accounting offer no paid retry/edit action. Identical changes reuse
the existing transactional command receipt; conflicting submissions fail.

The consumer's browser and server ingress allowlists add only the existing exact
`/changes` route. Cookie confinement, origin checks and the web bearer transport
remain intact. Both clients preserve request identity across refresh, hide
protected draft/edit content on sign-out, expiry/removal or owner changes, reject
late responses and disable duplicate actions. Drafts have no new browser storage.
Keyboard forms, focused headings, live status and mobile layouts are covered by
deterministic component and real-browser tests.

## Capability–requirement–scenario–test–result–evidence matrix

All scenarios are synthetic Development controls across general information needs.
No private run expressions, identities or payloads were used; no Holdout tuning.

| Capability / requirement | Scenario and prohibited outcome | Test / evidence | Result |
| --- | --- | --- | --- |
| Attribution / A | Resumed field retains original support; no blanket reaffirmation | `test_intent_recovery.py` prompt parity; existing canonical/semantic tests | Passed focused checks |
| Repair / B | Early and late mismatch; fresh revision/review; no deterministic relabelling | `test_intent_recovery.py` early/late replay witnesses | Passed |
| Authority / B | Mutable source uses same broad error code; never repair it | Precise-feedback negative test; existing canonical authorization suite | Passed |
| Bounded continuation / B | Repeated defect, two distinct rounds, insufficient review capacity; no extra question or dispatch | Recovery limit and sequence tests | Passed |
| Funding / B | Existing nondefault profile; two-call repair/review must fit the actual funded ledger; no allowance reset | Two synthetic `LocalAcceptanceBudget` integration controls | Passed |
| Schema recovery / B | Known settled schema rejection can repair; unknown charge cannot | Known/unknown receipt parameterization | Passed |
| Compatibility / C | Explicit legacy instructions and canonical operation identity; no automatic upgrade | Legacy execution witness | Passed |
| Durability / C | Lost repair checkpoint and commit acknowledgement; one logical effect | Unit replay witnesses and real Dapr/PostgreSQL recovery workflow | Passed |
| Clarification / C | Duplicate resume, retained prior evidence and fresh Fidelity | `test_intent_recovery_workflow.py` | Passed |
| Control failures / B–D | Access, timeout, limits, version, concurrency, unavailable AI, unknown failure; no paid retry | Recovery routing parameterization and product/canonical suites | Passed focused checks |
| Product / D | Deep link and explicit ETag edit preserve input; no research before save | Both `App.test.tsx`, transport and bridge tests | Passed |
| Privacy / D | Unknown version, stale revision, other run; no draft disclosure | Both `FormationDraft.test.tsx`, existing session-isolation suites | Passed |
| Browser / D | Keyboard edit, refresh, mobile, reload; one write only | Both `browser-tests/intent-recovery.spec.ts` at 390/1280px | 4 passed |

## Verification and limits

Final checks:

| Environment | Command | Result |
| --- | --- | --- |
| Native Linux filesystem, Python 3.11.18 | `ruff check --no-cache src tests scripts` | Passed |
| Same | `ruff format --check --no-cache src tests scripts` | 867 files formatted |
| Same | `mypy --cache-dir /tmp/mypy-cache src` | 332 source files passed |
| Same | `python -m pytest tests/unit tests/evaluation -q --tb=short -p no:cacheprovider` | 4,660 passed; 4 Windows-only skips; 15 existing serializer warnings |
| Windows, Python 3.11.9 | `python -m pytest tests/unit/test_intent_recovery.py -q` | 22 recovery controls; final recovery/product/revision-intake selection: 71 passed |
| Same | `python -m pytest tests/unit/test_local_dev_verifier.py -q` and the native Windows DACL case in `test_external_research_evaluator.py` | All 4 Linux-skipped cases passed natively |
| Isolated Linux, PostgreSQL 17.6 / Dapr 1.18.4 | `python -m pytest tests/runtime/test_intent_recovery_workflow.py tests/runtime/test_product_workflow.py tests/integration/test_postgres_tracking.py -xq -p no:cacheprovider` | 11 passed |
| Windows, web | `npm test -- --reporter=dot --maxWorkers=1` | 219 passed; affected App suite rechecked with final navigation/busy-state controls: 30 passed |
| Windows, consumer | `npm test -- --reporter=dot` | 36 passed |
| Both apps | `npm run build` | TypeScript/Vite builds passed |
| Windows Chrome, both apps | `npx playwright test browser-tests/intent-recovery.spec.ts --workers=1` | 2 passed per app, 390/1280px |
| Windows | `python scripts/check_onboarding_readiness.py` and `git diff --check` | Passed |

Python verification used a private native-Linux source bundle to avoid slow
Windows bind-mounted Git enumeration. Bundle SHA256:
`d9b56b546d3b90f61fba63e913a2d1e236ec99dc74aeddf9e29b07b2067c4318`;
the isolated fixture snapshot commit is
`d325f300ec75de81f85d1365c29d3bf1bf7b53cb`. This is test attribution, not a commit
to the developer branch. Final frontend checks used the developer working tree.
The final additive link-field serialization and simulated-capability message were
rechecked in the 71-case Windows recovery/product/intake selection with Ruff/mypy;
the recovery workflow and PostgreSQL tracking subset also passed all 4 cases
after the serialization change. Simulated execution explicitly reports unavailable
AI and offers no paid retry action.

The first integration attempt lacked migrated test tables (8 failures/2 passes);
after test setup migration, all 10 passed. The first collection command also named
a nonexistent test module; no tests executed in that attempt. These were test
setup failures, not provider incidents. The disposable resources are separate
from the retained running demo.

The first broad Linux run used an image missing Git/ACL tools: 4,621 passed,
26 failed, 7 setup errors and 4 skips. A bind-mounted recheck was stopped when
Git enumeration stalled. An isolated image with the prerequisites and a native
filesystem source snapshot then passed the full collection above. An early
frontend run caught stale generic-copy assertions and a Windows encoding mistake;
both were corrected. The first web browser fixture needed the existing explicit
sign-in step; both widths then passed. A new funded-wrapper test initially had a
misplaced test setup block; it was corrected before the passing final runs.

Fixtures establish control behavior, not real-model attribution or Fidelity
quality. No PIB model/source-provider calls or new charged operations were made.
No real-provider evaluation, macOS/Apple Silicon acceptance, fresh-clone
demonstration, full INTEGRATION/FULL profile, deployment or hosted Foundation gate
is claimed. Retained demo data, configuration, accounts and financial history
were not changed.

Architecture self-challenge: no second authority implementation; no source-veto
repair permission from a broad code; no changed candidate reusing a PASS/key;
no new charge from a read; no draft from unreviewed model text. Cross-boundary
review remains recommended in Intent Formation, Product/Platform and Runtime/
accounting lanes. This is author self-review, not independent owner acceptance.

Rollback requires a reader compatible with any newly written recovery/link fields
and the run's pinned version envelope. Preserve the stores and receipts; do not
delete new records, rewrite history or reset accounting to make an older reader
accept them. No running installation was upgraded as part of this change.
