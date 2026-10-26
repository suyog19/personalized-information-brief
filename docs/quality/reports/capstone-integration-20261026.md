# Capstone baseline integration — 26 October 2026

**Local integration candidate; not pushed, PR-created or merged.** The owner has
not accepted a live end-to-end research-to-brief journey. A reported delivered brief,
deterministic success and code review do not establish that acceptance.

This consolidation targets the IIT Bombay ePGD AI & DS capstone: reliable existing
brief generation, subsequent AI/ML evaluations and submission deliverables. Broader
productization and Intelligent Fulfilment Recovery/supervisory work are deferred.
No new application agent, capability, framework or orchestration architecture is added.

## A. Repository state

Fetched current origin references before integration and rechecked them after testing.
Fetch pruned only the already-deleted origin/pr-126 tracking alias; no actual local
or remote branch was deleted. Exact observed revisions:

| Reference | SHA |
| --- | --- |
| `origin/main`, target | `a601bca27e0b8fe2573677897dff7ee8c74dd007` |
| Local `main` | `945e18f429731919d0380eadcd7d21c28cc1e37f` |
| `origin/sj-integrated` | `fd63c69b7420188cec2590e5b2aadc3ee5f67e04` |
| Local `sj-integrated` | `7c2476017ef3a3825a82e15541b3c6b0d8e8b11c` |
| `fix/e2e-boundary-resilience`, source checkout | `242edae617d7a942e250fe8fb537f633bf7e0b3f` |
| `feat/research-e2e-diagnostic-profile` | `58b09f1b5658c19df47fb88d3a8f5064df6dea6e` |
| Latest Composer rights correction | `09003c014fede1dde7b38e6f309324e9fb943321` |
| Existing DEV runtime image revision | `09003c014fede1dde7b38e6f309324e9fb943321` |
| Existing DEV web image revision | `b962f8bf9d75bf40dff8f06e51206b769280cc82` |
| Existing DEV checkout | `f8efc92260912edc593b463b9c69b5391a7855c2` |

`git rev-list --left-right --count origin/main...origin/sj-integrated` returned
**20 / 0**. Source checkout had no staged, unstaged or untracked changes. Its five
stabilization commits were local/unpushed and absent from remote main. Local main
and sj-integrated remain untouched; neither was assumed to match its remote.

Relevant already-integrated feature heads include platform/model diagnostics
`299109b9d5708e8e7265ad8c02b964e5348545d2`, Provider Administration
`7d34afe291eb1ac6a713b7a94fe8616bf09be86a`, and Epic #117
`31f4ca03dbfa0b68025109d8f64cf4fb3cb1a2e2`; each is an ancestor of origin/main.

All registered worktrees were inspected read-only. The four uncommitted QA files
in `pib-pr116-qa` (dev.py, developer_knowledge.py, App.tsx and App.test.tsx) match
current main's functionality/content and are superseded. Several old worktrees
have only the inherited Atlas line-ending dirty marker; an old temporary checkout
has widespread missing files. None was staged, repaired or imported. Complete
local branch/worktree inventory is retained privately, not exported as user data.

Open PRs observed: #126 native Apple Silicon containers (git-shrjoshi,
`2e01ac9c270d001736ee9e3a97cc8be188e0f7b4`, conflicted); draft #71/#72 provider
studies; draft #67 Atlas closure; legacy #48 adaptive research. None targets
sj-integrated. Their work is excluded and untouched. Old consent/local-readiness
branches contain already-integrated or later-superseded implementations; the old
RES-05 longitudinal test has since been hardened on main. Do not regress these by
blind historical merges. Unfinished Phase 4 semantic studies and pooling/provider
experiments remain separate.

## B. Reconciliation matrix

| Stabilization concern | Main before integration | Candidate disposition / evidence |
| --- | --- | --- |
| Independent publication vetoes, retained-text release policy, ownership/privacy/rights enforcement, base World/Attention/Inbox | Present | Preserve; no threshold relaxation or new authority |
| Platform capacity diagnostics, governed financial operations, Admin controls | Present | Preserve existing implementations, ceilings and immutable records |
| Research correction and fresh independent re-review | Missing current bounded v0.2 handoff | Include source `58b09f1`; `test_bounded_research_correction.py`, resource integration cases, native correction modes |
| Attention correction and independent re-review | Missing one bounded actionable-review route | Include source `b962f8b`; `test_attention_correction.py`, native correction success/reject/resource cases |
| Composer date / approved qualification context | Missing corrected selected-message handoff | Include source `58b09f1`; `test_brief_approved_qualifications.py`, native Attention/date case |
| Optional source titles / malformed discovery candidates | Missing graceful candidate isolation | Include source `58b09f1`; `test_discovery_metadata_recovery.py`, native missing-title case |
| Application-allocated World ID authority context | Missing explicit shared researcher/reviewer authority | Include source `58b09f1`; `test_world_review_authority.py`, native World cases; foreign IDs still reject |
| Supporting quotation whitespace | Missing narrow v0.2 matching | Include source `b962f8b`; `test_supporting_quote_whitespace.py`; CRLF/excess blank-line tolerance only, originals preserved and substantive edits rejected |
| Finishing-call coordination, configured timeout, explicit correction admission | Missing refinements | Include source `58b09f1`; diagnostic/profile and bounded-resource tests; no private programme/ledger copied |
| Composer rights correction, fresh Fidelity and final source-rights validation | Missing recovery before authoritative storage veto | Include source `09003c0`; `test_composer_rights_recovery.py`, transactional PostgreSQL and native inbox cases |
| Actual durable PUBLISHED/WITHHELD outcome; downstream failure UX | Missing final transactional event and refined projection | Include source `09003c0`/b962f8b; event atomicity, rollback, product and browser assertions |
| Existing QE/NFR traceability | Present framework; missing stabilization evidence | Include contextual evidence only; all 11 formal NFR states remain PROPOSED / NOT_RUN |
| Attention past `reconsider_at` rejection, latest known failed live run | Not corrected in source | Explicit remaining limitation; do not invent recovery or functional acceptance |
| Microsoft Atlas manifest CRLF-to-LF conversion inside58b09f1 | Unrelated | Exclude; preserve original blob/raw bytes instead |
| Teammate Apple Silicon work, old provider/pooling experiments, future supervisory design | Outside this integration | Exclude; no branch/worktree changes |

The five 25 October historical failure classes have current deterministic regressions.
The original detailed Attention review is unavailable; its six-finding/shared-caveat
fixture is representative, not an exact historical replay. Rights-restricted expired
original evidence is not restored or exported for tests.

## C. Integration result

Branch **`chore/capstone-main-integration-20261026`**, separate worktree
`C:/Users/ADMIN/repositories/pib-capstone-integration-20261026`, starts at the exact
origin/main above. Completed source changes were reconciled as follows:

| Source commit | Candidate commit |
| --- | --- |
| `58b09f1b5658c19df47fb88d3a8f5064df6dea6e` | `1140a62d9be27613fddd0537c281b69934fbaf95` (excludes unrelated line-ending conversion) |
| `b962f8bf9d75bf40dff8f06e51206b769280cc82` | `42a5752145a7ec5c7439a50c25339787cd42448a` |
| `a14e4c5a36db1f60de861387abcf8bd62f2b55a4` | `e10336231e91e9701664d13ae98de4df139af88e` |
| `09003c014fede1dde7b38e6f309324e9fb943321` | `7a36b5eb9f9761b870fb38ae53c946471bcbbfe0` |
| `242edae617d7a942e250fe8fb537f633bf7e0b3f` | `a65aaf11f9bab68410ebebb99b96dee56787690a` |

Only README/status prefaces conflicted. Resolution retained main's newer PR policy
and the source's stabilization records. `.github` workflows, CODEOWNERS, AGENTS and
optional review policy were not reverted. Current branch-selection guidance now
uses main; historical recipes are labelled as such.

Production/test/frontend/configuration/migration trees exactly equal source `242edae`.
The [source manifest](capstone-integration-20261026-source.json) records those tree
identities, reviewed code hashes and actual test receipts. The manifest also lists every changed path. Subsequent documentation
commits do not change those trees. No SQL migration or application dependency changes
are introduced by reconciliation.

Two narrow integration-integrity adjustments were necessary:

1. `ed63df2991f2ead85b77c5c82bee8de37991224a` adds a provider-local Git attribute
   exception. Main's nested JSON normalization rule otherwise makes its inherited
   CRLF manifest appear dirty immediately after checkout. The original manifest
   SHA256 remains `156b2a299e2de523e47e724e285b8e2a133c950b6bfa620e99de9ca01f4f5e20`,
   including all 17 CRLF sequences; no artifact bytes change.
2. `e4fca666e84364a2eabc8054f5322e22f863c6fd` fixes a pre-existing Atlas guard failure
   newly exposed by the check. The frozen capture hashes the old root .gitattributes,
   while legitimate later main changes extended that active file. The wrapper now
   verifies the exact immutable capture in a snapshot, following its existing archived
   workflow pattern. The frozen manifest, original verifier and captured bytes remain
   unchanged. New tests reject changed/missing attribute snapshots and manifest rehash
   attempts. This is integrity maintenance, not a relaxed evidence check.

## D. Independent cross-boundary review

A separate Codex reviewer assessed ed63df2 against source `242edae` and target `a601bca`:
**no Critical/Major introduced integration findings**. It independently ran 217
focused correction/provenance/rights/resource tests and 45 quality traceability tests.
It confirmed fresh Fidelity fingerprints after revision, binding independent vetoes,
atomic final storage/outcome/exposure, idempotent replay and main policy preservation.
Final supplemental review of the bounded Atlas archive adjustment is recorded in
[the independent review record](capstone-integration-20261026-review.md).

This is engineering review, not owner browser acceptance or a GitHub approval.
The known Attention timestamp failure is pre-existing and not resolved by this merge.

## E. Verification

All model/source/IAM inputs in execution tests are synthetic. PostgreSQL/Dapr uses
only labelled disposable TEST containers/volumes on a private internal network.
Source snapshots are identified by commit/tree hashes. No live provider credentials,
paid semantic evaluation or hosted CI were supplied or invoked.

| Check | Actual outcome |
| --- | --- |
| Linux unit/evaluation suite | 3,136 PASS; three Windows-only PowerShell skips; 75.15 seconds |
| Those three Windows verifier contracts on Windows | 3 PASS; 2.00 seconds |
| Relevant PostgreSQL: Attention, final briefs, source release, Composer recovery, bounded/diagnostic resources, World Knowledge | 73 PASS; 162.84 seconds |
| Native Dapr final-brief workflow: Attention/corrections/rights, partial/inconclusive and Research veto | 16 PASS; five deselected; 563.20 seconds |
| Frontend | 162 PASS across 14 modules; TypeScript/Vite build PASS |
| Chrome research browser plumbing, 360/1440px and rejection wording | 3 PASS; 12.0 seconds |
| Ruff / format / Linux-target mypy | PASS; 1,471 formatted files checked; mypy: 278 source files |
| Development corpus inspection | PASS; 34 synthetic Development scenarios; no Holdout inspection/tuning |
| Onboarding integrity | PASS at code checkpoint; 4,859 tracked paths / 1,866 relative links |
| Frozen Atlas integrity / original scope replay | PASS; all 46 original artifacts and original add-only baseline check |
| Atlas wrapper tamper/escape/missing/capture unit checks | 12 PASS; mypy/Ruff PASS |
| Independent focused / traceability checks | 217 PASS / 45 PASS |

Initial harness results are retained: missing jsonschema caused 12 collection errors;
the existing dev dependency was added only to the disposable TEST image. An initial
Windows-mounted-temp Linux attempt produced 10 ACL/filesystem failures, 1,971 passes
and three skips before interruption. The corrected complete run used real Linux
source/temp storage and passed above. No product expectations or permission checks
were weakened. The pre-existing root-attribute Atlas failure was reproduced on
origin/main and fixed separately with the bounded archive treatment above.

The earlier 67 Windows platform skips are exercised within the Linux run. Only the
three reciprocal Windows-specific tests skip on Linux, and all three pass on Windows.
Unexecuted: the entire 626-case historical integration/runtime sweep, all browser
modules outside research, hosted Foundation/cohort/matrix jobs and live semantic/
manual acceptance. Existing broader evidence is retained; focused integration does
not stand in for required latest-head hosted checks.

Private logs/JUnit/source snapshot: `local-dev-private/capstone-integration-20261026/`
under the original source checkout. No raw DEV records, credentials, ledgers or
restricted research passages are committed. All NFR/scenario/capability acceptance
classifications remain unchanged; evidence is context under QE #102/#104/Project #4.

## F. PR readiness and hosted expenditure

Prepared target: **main**, base `a601bca`; one cohesive PR title/body is retained in
`local-dev-private/capstone-integration-20261026/pr-body.md` under the original
source checkout, with its exact final local head. Candidate is based on main;
GitHub mergeability/check status
cannot be claimed before a remote PR exists. No branch push, PR, hosted run or merge
has occurred. Main protection requires an up-to-date branch and latest-head
**Foundation gate**; required approving review count is 0, code-owner/last-push
approvals optional, protections apply to administrators. Owner merge approval is
still explicitly required for this task.

The repository is private. Feature-branch push alone has no matching push workflow;
opening this PR would run Foundation, onboarding, Atlas integrity and Microsoft
offline checks. The latter two have Ubuntu/Windows matrices and also run for draft
PRs. Draft publication is not free. Following a later merge, their main-push hooks
can run again; that later cycle must be covered at merge approval.

At GitHub's listed Linux USD0.006/minute and Windows USD0.010/minute, rounded per
job, a recent comparable Foundation run `40106912349` used42 rounded runner minutes
(USD0.252 gross compute equivalent). Current Foundation plus onboarding job timeout
allowances total 122 Linux minutes (USD0.732); four legacy matrix jobs have no explicit
timeout and default to 360 minutes, adding up to USD11.52 at their configured timeout
envelopes. Thus one cycle's configured compute envelope is about **USD12.252**,
before storage/post-job overhead and any included minutes. Actual ordinary execution
should be substantially lower; billing API zeros are not proof it is free.
[GitHub runner rates](https://docs.github.com/en/billing/reference/actions-runner-pricing),
[default job timeout](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_idtimeout-minutes).

Propose **up to USD15 for one PR publication/check cycle**, with monitoring and no
automatic reruns, FULL dispatch, merge or paid research. This is a conservative
authorization request, not a new SLO or a workflow-enforced dollar cap. The owner's
earlier research USD5 authority does not authorize hosted CI. Publication waits for
separate explicit approval as requested; no CI controls are bypassed or rewritten.

## G. DEV and functional acceptance

Existing DEV was not redeployed; its database, users, saved intents, source evidence,
World Knowledge, financial programmes/reservations, credentials and configuration
were not changed. The running runtime09003c0 already contains the same functional
code as this candidate. Container revision, checkout revision and GitHub main remain
distinct. This task makes no new readiness claim about expired credentials or funding.

After merge and separate deployment authorization: fetch exact mergedmain SHA,
build labelled runtime/web images from it, verify schema remains49/no migration,
confirm idle execution/outbox, retain all existing volumes/configuration/funding,
and refresh only the developer's own authorized IAM if necessary. Use the current
runtime/funding override chain rather than the original old launcher defaults.
Compare before/after data and financial records and health without launching paid
research. Then the owner can separately verify a genuine browser journey under
current rights and explicit financial authority. No automatic paid retries.

Remaining demonstrated functional limits: Attention can propose an already-past
commitment reconsideration time and fail deterministically despite semantic ACCEPT;
the new Composer correction cannot help a run that stops before Composer. Repeated
source overlap, actual forbidden disclosure, missing rights and fresh Fidelity vetoes
still correctly withhold. The quarantined semantic-meaning path remains separate.
None of these is silently relabelled as no news, owner acceptance or production readiness.

## H. sj-integrated retirement assessment

Its complete remote history is already in main (20/0); its local head is older still.
No open PR targets it and no active registered worktree checks out that branch.
No application script requires its branch name. Current onboarding/branch guidance
now points to main. Historical receipts/recipes retain their original references;
the Foundation workflow still accepts sj-integrated as an additional PR-base filter,
which is harmless if the branch is absent. This filter may be removed in later
owner-approved housekeeping, without rewriting historical evidence.

**Ancestry-safe to retire; no unique code needs rescue.** Reconfirm open PRs/worktrees
at deletion time and preserve the common main baseline. Neither local nor remote
sj-integrated, nor any historical feature branch, was deleted in this task.
