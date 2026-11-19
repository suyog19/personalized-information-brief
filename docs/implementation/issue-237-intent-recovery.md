# Intent Formation recovery (#237)

19 November 2026. Development/demo implementation on remote-main baseline
`0e4da363e6c71743960bc63cae30486904706318`, branch
`fix/intent-formation-recovery-237`. The owner's subsequent implementation request
supersedes the issue's earlier plan-only restriction. The initial local checkpoint
included no paid verification, deployment, historical-run continuation, PR or merge.
A subsequent
owner request authorized committing/pushing, independent engineering review and a
PR to `main` after clearance; that follow-up is recorded below.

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

## Independent engineering review and corrective follow-up

Initial published source: `801f203051ec3a8076ed0051afc308daed8133c9`, against
`0e4da363e6c71743960bc63cae30486904706318`. Two separate Codex reviewers started
with fresh contexts, read the repository contracts and inspected source/tests;
neither edited the repository. This is independent engineering evaluation, not
real-model semantic acceptance or a human GitHub approval.

| Initial finding | Correction | Regression evidence |
| --- | --- | --- |
| P1: consumer focus restoration could show the previous owner's typed edit after a missed cross-tab notification | Keep text hidden during restoration; freshly read the exact owned resource and require matching ID, ETag, run and revision before redisplay. Invalidate pending mutation responses. Unbound new-request input clears on revalidation. | Same-owner, changed owner/revision, pending mutation and identical-public-identity controls; real Chrome missed-notification case |
| P2: Save remained enabled after an error cleared its ETag, then silently did nothing | Disable Save without a current ETag and show explicit refresh/reconciliation status; same-bound refresh preserves typing | HTTP 400/409/429/503 and network-failure controls |
| P2: a failed edit with an existing canonical base lost its newer edit/clarification refs on continuation | New v0.14 admission unions authorized continuation refs with canonical provenance and enforces the combined 20-ref ceiling; expected canonical version and legacy handling remain unchanged | Revision-intake negative/legacy tests and saved-base → edit → clarification → interruption → continuation Dapr witness |
| P2: optional specialization selection could consume the budget needed for mandatory Fidelity | Include pending evaluator selection and any formation following actor selection in both Runtime and funded role ceilings | Six actual specialization-session controls at sufficient/insufficient Runtime and funded call ceilings |

Both reviewers independently rechecked the corrective working-tree diff against
`801f203` and reported **no remaining blocking findings**. Backend re-review ran
175 focused tests; consumer re-review ran 45 tests plus three independent external
regressions (delayed ownership proof, different run with identical ETag/revision,
failed ownership revalidation). The first review had run 168 backend tests,
34 web tests, 36 consumer tests and two reproductions. These counts overlap;
they are not additive coverage or semantic-quality results.

Known nonblocking limitation: pending specialization demand is a conservative
in-memory bound. A durable successful selector receipt that has not yet been
loaded into the new session can still count toward finishing headroom. Near a
limit, this can safely refuse a repair that replay would have allowed; refusal
dispatches no new operation. No allowance extension or release is implied.

Corrective verification includes 195 focused Python tests, 45 consumer tests,
TypeScript/Vite build, three consumer Chrome cases and 12 isolated PostgreSQL/Dapr
tests. Native full Python verification and its exact source attribution are
recorded in the publication checkpoint below. No paid calls or retained demo
changes were made during this review/fix cycle.

### Publication checkpoint after independent clearance

- Native Python 3.11.18: **4,667 passed, 4 Windows-only skips**, 15 existing
  serializer warnings, using the same full unit/evaluation command above. The
  Windows-only cases had already passed on their actual platform.
- Ruff lint/format and mypy pass (867 formatted files; 332 source files).
- Isolated PostgreSQL 17.6 / Dapr 1.18.4: **12 passed**, including continuation
  after a saved baseline and a failed clarified edit.
- Consumer: **45 Vitest tests**, TypeScript/Vite build and **3 Chrome browser
  cases** passed. Web source is unchanged by the corrective commit; independent
  App/FormationDraft recheck: **34 passed**, alongside the earlier full/build/
  browser evidence.
- Source bundle SHA256:
  `820d1f0a55106321c37344357ef5f861d36aee001be6d1ddaab9e23be26b8109`;
  isolated test snapshot commit: `b51790a6942d7703e5bbeaec55a5120e368a3fca`.
  This is private test-snapshot attribution, not a repository branch commit.
- A first corrective snapshot stopped at the formatter gate before running tests;
  the fixture-signature comment was formatted and the final full run passed.
- Broader real Dapr Runtime verification: **23 passed, 2 explicit environment
  skips**. Database-stop injection requires the disposable-container control
  interface; sidecar kill/restart requires the owned-process interface. Neither
  was enabled in this container runner. The actual worker-kill/replay cases ran.
  Their fixture now targets the trusted owning invocation while checking the
  persisted canonical operation ID, version 1 and exactly two provider calls.
  This preserves crash injection after canonical identities gained a proposal
  fingerprint; the backend reviewer independently checked the fixture adjustment.

Both engineering reviews clear PR creation, with the conservative cached-selector
limitation above. Real-model semantic reliability and the hosted latest-head
Foundation gate remain separate evidence; no human review or merge is inferred.


### Hosted CI checkpoint and personalization fixture correction

Foundation run `44480960443` on `0f27266` passed FAST, Runtime, recurring,
cohort, browser and four PostgreSQL shards. PostgreSQL shards 2 and 5 failed
`test_task_bound_agent_consumption_and_revocation[False]` and `[crash]`: the
fixture expected completion after one advance, before the new reviewed-proposal
checkpoint had its separate canonical commit. The Foundation gate blocked merge.

The fixture now requires RUNNING, exactly two provider calls and zero canonical
versions at that checkpoint, then advances to completion and retains the existing
revocation, lost-checkpoint replay, canonical uniqueness and private-prose checks.
Its existing CRLF lines were normalized to LF. No application behavior changed.
All four parameter cases pass on isolated PostgreSQL 17.6 / Python 3.11.18;
Ruff lint/format and whitespace checks pass. A read-only mount prevented pytest
cache writes (one warning); it did not affect the database or assertions.
Latest-head hosted CI remains required before merge.


### Independent staged-acceptance revocation finding and correction

After fixture correction commit `407e8fb`, independent backend evaluation found
that the separate pending-proposal stage could commit after its admitted
personalization snapshot was revoked. The original cases revoked during provider
work, so they did not cover this new interval. Merge was held for this P1 finding.

The final Fidelity input now supplies a hash-only dependency bound to the trusted
task reference. Retrieved prose is not checkpointed. Before a new canonical effect,
the binding resolves the current task, checks the exact current snapshot hash and
revalidates its authority. Missing older staged dependency records fail closed.
The existing authorized canonical receipt lookup precedes this additional guard:
an acceptance already committed before an acknowledgement loss remains reconcilable
without recreating a version. Explicit legacy runs retain their original behavior.
The guard does not authorize semantic repair, model redispatch or a paid refresh.

Verification: **170 focused Python tests passed**, including seven new controls
for unchanged/current authority, same-hash restore invalidation, changed snapshot,
removed task binding, removed capability wiring, missing dependency and existing
commit replay. **Nine isolated PostgreSQL cases passed**, including deletion,
consent revocation, narrative correction and task removal between stages, plus
committed-receipt replay after deletion. Exactly two model calls and at most one
canonical version remain required. An initial new correction fixture used an
unsupported narrative basis; it was corrected to the existing EXPLICIT basis
before the passing run. Ruff lint/format, mypy and whitespace checks pass.
No real-provider calls or retained-installation changes were made.

Independent backend re-review reported no blocking findings, passed 181 focused
tests and reproduced the original staged-revocation probe with a controlled stale
outcome and no canonical row. This is engineering review, not human approval.
