# Product Track integration candidate - 3 November 2026

## Reconciliation and scope

Source: `fix/capability-admin-strictmode` at
`60b8729952dac69211d08d76c072df44600cfc55`. Target fetched from `origin/main`:
`04fdd2ca5db28129c0d7d2eebb72b7b45bc30a76`, also the exact merge base.
Candidate: `integration/product-reliability-20261103`, in a separate worktree.
An ancestry-preserving local fast-forward incorporated all thirteen original
commits; no conflict, rewritten commit, wholesale replacement or shared-branch
merge was needed. Source worktree and live installation were not changed.

| Commit | Actual change |
| --- | --- |
| a012ed7 | Renew capability request controllers after Strict Mode effect replay |
| 7f31227 | Typed provider diagnostics and explicitly funded bounded local continuation |
| 9c3507d | Separate failed source revalidation from explicit revocation |
| 252a6aa | One independent audit correction without weakening retained judgments |
| 0d61103 | Catalog-bound qualification rendering with independent Fidelity |
| f2bce35 | Bounded producer reference correction and durable material-gap follow-up |
| 63bc112 | Preserve campaign-note line endings |
| b7a812d | Normal reviewed knowledge entry and pre-write privacy-denial feedback |
| 965bbc6 | Fixed privacy diagnostics without changing admission authority |
| b7057b8 | Record knowledge admission and retained IAM-blocked outcome |
| 94374fd | Preserve bounded IAM waits, checkpoints and undispatched operations |
| ffe17e4 | Share one producer repair between reference and quote-provenance defects |
| 60b8729 | Record live publication/readback and limits of prior A/B evidence |

Original diff: 27 backend files, 18 test files, 9 frontend/test files, 2 domain
contract documents and 11 other documentation/README files (67 total).
Runtime contract documentation is included in architecture. No migrations, frozen
corpus, dependency, infrastructure, IAM-policy or CI-workflow changes. All thirteen
commits belong to the product recovery lineage; no unrelated historical changes
were selected. This consolidation adds the canonical follow-up register and links,
plus this evidence record; subsequent narrow test-attribution, legacy-fixture
and aggregate CI-step corrections are documented below. No credentials, personal profiles, private ledgers,
execution databases or restricted source exports are included.

## Candidate-local verification

Commands ran against candidate source, not the checkout installed in an older
editable environment. Host Python is the existing Python 3.11 virtualenv with
`PYTHONPATH` set to the candidate's `src`. Disposable Linux runners bind-mount this
same candidate read-only and do not inherit provider or DEV credentials.

| Check | Actual result |
| --- | --- |
| `python -m ruff check .` | PASS |
| `python -m ruff format --check .` | 1,509 files already formatted |
| `python -m mypy --platform linux` | PASS, 290 source files |
| Focused unit command below | 441 passed; two deliberate invalid-fixture serializer warnings |
| Focused PostgreSQL/Dapr command below | 54 passed, 104.35 seconds; no skips |
| Four final-brief Dapr scenarios below | 4 passed, 94.37 seconds; no skips |
| `npm ci`; `npm test` | 168 tests / 14 files passed |
| `npm run build` | TypeScript and Vite production build PASS |
| Focused browser command below | 12 passed, 23.2 seconds; no skips |

Focused unit command:

```text
python -m pytest tests/unit/test_canonicalization.py tests/unit/test_evaluator_ownership.py tests/unit/test_criterion_ownership.py tests/unit/test_user_knowledge_foundation.py tests/unit/test_user_knowledge_technical_privacy.py tests/unit/test_local_budget_continuation.py tests/unit/test_local_knowledge_configuration.py tests/unit/test_research_product_service.py tests/unit/test_brief_approved_qualifications.py tests/unit/test_qualification_coverage.py tests/unit/test_final_brief.py tests/unit/test_qualification_rendering.py tests/unit/test_research_reference_repair.py tests/unit/test_research_audit_repair.py tests/unit/test_evidence_gap_recovery.py tests/unit/test_narrative_privacy_diagnostics.py tests/unit/test_knowledge_product.py tests/unit/test_platform_iam_recovery.py tests/unit/test_openai_http_failure.py tests/unit/test_local_budget_bootstrap.py tests/unit/test_research_tool_charge.py -q
```

Real disposable PostgreSQL/Dapr command, with `PIB_TEST_POSTGRES_DSN` pointing only
to the existing labeled TEST stack and `PIB_TEST_DAPR=1`:

```text
python -m pytest tests/integration/test_iam_checkpoint_continuation.py tests/integration/test_guarded_model_accounting.py tests/integration/test_narrative_privacy_audit.py tests/integration/test_product_knowledge_journey.py tests/integration/test_final_briefs.py tests/integration/test_research_budget_freeze.py -q -p no:cacheprovider
```

This includes an actual Dapr timer -> preserved operation -> single dispatch
witness, duplicate/crash/cancellation/version guards, funded no-replay controls,
knowledge privacy admission and transactional publication/owner/rights vetoes.
Final-brief Runtime selections use
`tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding`
with `[supported]`, `[partial]`, `[gap-baseline]` and `[research-veto]`.

```text
npm run test:browser -- capability-strictmode.spec.ts knowledge.spec.ts research.spec.ts briefs.spec.ts consent.spec.ts
```

These browser regressions use synthetic HTTP boundaries, not real IAM acceptance.
Expected unavailable-capability proxy logging occurred; all assertions passed.
The already accepted real DEV browser pair used identical production code (the
subsequent source commits are documentation), normal IAM and actual source/model
execution. Both saved briefs were inspected again after refresh/owner
reauthentication. No new paid execution was launched for integration. See the
[canonical product evidence and F01-F07](../../product/product-reliability-and-personalization-followups-2026-11-03.md).

These are focused candidate results, not a fresh-clone, full-suite, sealed-Holdout
or production-readiness claim. Hosted normal checks remain a separate exact-head
witness. No FULL profile is requested.

## Independent review and deferred findings

Two independent Codex engineering reviewers examined the actual code diff at
`60b8729` against `04fdd2c`: Runtime/IAM/accounting and semantic/evidence/privacy/UI
lanes. Neither identified a demonstrated Critical/Major blocker. Independent
focused witnesses were 67 Runtime-related and 75 semantic/privacy unit tests;
these overlap the 441-test group and must not be added as unique tests.
Final documentation-only delta is submitted for exact-head recheck before push;
its result and the actual candidate SHA belong in the PR evidence.

Review confirmed independent evaluation/publication authority, fixed privacy
categories, consent/ownership, source provenance, shared one-repair bound, durable
one-pass gap allowance, ambiguous-charge no-replay and existing terminal-run fences.
F01-F07 are post-merge follow-ups, not artificially waived correctness/security
findings. Any demonstrated material regression remains a merge blocker.

## Upgrade, rollback and financial preservation

No SQL migration is introduced. Additive defaults preserve forward reads of older
records. New `DEFERRED` operation status and strict-model recovery fields are not
promised to be readable by pre-campaign binaries. Stop new admissions before any
rollback; preserve all rows, checkpoints, volumes and ledgers; use a compatible
reader or a verified forward correction. Never delete/reset records or replay an
uncertain paid operation to make an older image work. Existing terminal runs are
not reopened. New versioned mechanisms apply only where admitted.

Read-only DEV verification confirmed health, zero active runs/outbox and unchanged
historical unresolved records. Cumulative exposure remains USD 15.708586, with
historical USD 0.524488 reservations separate; zero new paid calls for integration.
Only labeled disposable TEST services were restarted. No DEV images, credentials,
configuration, database or financial records were replaced.

## PR and CI procedure

Push only the reviewed clean candidate without force; open a draft against `main`.
The repository deliberately rejects draft PRs at Foundation gate and skips their
FAST/INTEGRATION jobs. Preserve that policy. After the automatic draft run ends,
explicitly dispatch the existing `checks.yml` INTEGRATION profile on the exact
candidate; it includes FAST, all integration partitions and the cohort. Do not run
concurrent duplicate profiles or FULL. A successful dispatch is engineering CI
evidence, not a waiver of draft/merge protections. Owner transition to ready and
latest-head PR checks remain required before merge. No merge or shared deployment
is authorized by this record.

## Hosted FAST integration correction

Initial INTEGRATION dispatch on `1cae2f4` passed web but found 35 Python failures.
Thirty-four cascaded from the current QE mapping's stale whole-file digest for
`tests/unit/test_research_tool_charge.py`; one fulfilment test expected the later
foreign-citation error instead of the new earlier reference-closure rejection.

The mapped tariff test's AST was independently compared with `04fdd2c` and is
unchanged; appended source-revalidation regressions changed its file digest.
Only that current COMPONENT_ONLY mapping digest and the existing derived coverage
report's registry-input hash are reconciled. Meaning, authority, roles, acceptance
and all historical execution/cohort/pilot receipts remain unchanged. The fulfilment
test still requires rejection of historical evidence as current evidence; its
message assertion now names the earlier precise validator. No production code or
publication/evaluation rule changes. Independent review found no blocker in this
narrow correction; 134 affected tests pass. Final hosted result belongs in the PR.

An attempted complete local Linux run using the integration image stopped at
collection because that image lacks jsonschema; no tests executed in that attempt.
The existing fully provisioned FAST image is used for the corrected full check.

The fully provisioned Linux image collected/runs the broader suite, but its
read-only Windows worktree bind has an absolute Windows `.git` pointer, which
Linux Git cannot resolve. A direct `git -C /workspace rev-parse HEAD` reproduced
the failure; Git-provenance tests consequently fail. This isolated attempt was
stopped and is not a full-suite PASS. The 134 affected tests passed in the native
worktree with valid Git provenance. Hosted CI uses a real checkout and remains
the complete-suite witness; no production/CI policy change is justified by the
local mount limitation.

## Runtime fixture-version reconciliation

Hosted dispatch on `bd0d3f6` passed FAST (3,314 Python tests; 10 environment-gated
skips), web, PostgreSQL (504 passed; one explicit launcher-smoke skip), recurring
(5 passed), and the cohort (8 journeys, 64 sessions, 1 restart, 2 browser checks;
zero skips). Runtime passed 164 cases but failed the existing
`attention-correction-resource` fixture before its intended Attention boundary.
The fixture allowed 12 model calls, while newly admitted audit/reference repair
capabilities conservatively reserve 14 finishing calls before source acquisition.
The current production resource check correctly prevented that investigation.

The fixture is now explicitly a legacy capability-envelope witness: only this
12-call mode omits the two optional audit/reference-repair versions. The test
reads the persisted launch and asserts its limit and absent repair flags. All
original Research REJECT-to-fresh-ACCEPT, exact Attention headroom refusal, empty
briefs, stop-at-Attention, resource error and no-Composer assertions remain.
Current-version Attention acceptance/rejection fixtures remain unchanged. This
is not evidence that a current 14-call finishing envelope fits in a 12-call run.
No production bound, usage counter, authority or publication gate changes.

Independent semantic and Runtime reviews cleared the actual two-file fixture
delta. Three real disposable Dapr/PostgreSQL cases passed in 74.82 seconds:
`test_durable_final_composition_history_and_withholding` modes
`attention-correction-resource` (explicit legacy), `attention-correction-world`
and `attention-correction-reject` (current versions). Ruff and diff formatting
pass. Final exact-head hosted CI remains required and will be linked in the PR.

## Cohort aggregate-step timing correction

On exact head `564eb27`, all FAST, PostgreSQL, Runtime/browser and recurring jobs
passed. Cohort attempt 1 reached all 64 initial sessions and restart initialization
but hit the 7-minute aggregate step deadline; one unchanged-head targeted retry
also hit that deadline, after 63 sessions and seven completed journeys. Neither
artifact records a failed functional assertion; neither proves restart/browser
completion. Both are retained as incomplete failures, never counted as passes.

The actual workflow already caps the cohort job at 15 minutes (the policy's
eight-minute description was stale). Only the aggregate cohort step changes
from 7 to 10 minutes within that unchanged job ceiling. Its work includes stack
startup, initial journeys, restart and browser verification. Existing child test
420-second limits, readiness/browser bounds, exact 8/64/1/2 counts, zero-skip checks
and Foundation dependencies are unchanged. This is a measured CI configuration
correction, not a production optimization or new financial grant. Focused wiring
assertions bind both outer caps; independent reviews require exact-head full
cohort and Foundation success before readiness. No further unchanged retries.

Focused timing/gate wiring verification: 56 native Linux tests passed (7.47
seconds), including ACL and Foundation Bash cases. Native Windows ran 39 passes
with 17 explicit POSIX-only skips; these overlap the Linux group. No test is
skipped to admit this candidate. Ruff, formatting and diff checks pass.
