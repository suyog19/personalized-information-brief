# RES-05 real-model Development evaluation

19 October 2026; branch `feat/res05-checkpoint1`, starting revision
`ef65632da787d0ac54dd0516f89819afd01a4e69`. **RES-05 remains Partial.**

Actual `gpt-6-sol` ResearchAgent and independent ResearchReviewer calls used existing
ModelPort, reference/publication gates, single-attempt provider adapter and
LocalAcceptanceBudget. Real DEV IAM authorized `pii.research.execute` before each
dispatch. This is controlled component evidence, including the real source inspector
with TEST transport, not end-to-end product admission, privacy, PostgreSQL/Dapr or
final composition evidence. No true user content or external licensed passage was
submitted; no product privacy decision was bypassed or evaluated. Privacy calls: zero.

The original approved Development corpus and 24 specifications remain unchanged.
Two new Development plans establish fictional source facts and expected outcomes
before their dispatches: [initial controls](../../../evals/research/development/res05-semantic-v0.1.json)
and [followups](../../../evals/research/development/res05-semantic-followup-v0.1.json).
They are Codex-authored controls based on the approved scope and existing fixtures,
not independent human adjudication or sealed Validation/Holdout evidence. Expected
answers were not included in model requests. No Holdout material was loaded.

[Execution evidence](res05-semantic-execution.json) contains actual normalized
proposals, reviews, decisions, inspections, per-call versions/usage/costs, source
hashes and retained failures: **22 distinct controls, 33 attempts, 48 model calls**.
There are 27 matching attempts and six retained nonmatching/error attempts; repeated
attempts are not independent samples. At the case level, 21 controls eventually
matched and one expected-allow mismatch remains for adjudication. These counts are
not a general reliability percentage. Early controls used research v0.7/reviewer
supplement v0.1; corrections used reviewer v0.2/v0.3 and finally **research v0.8 /
reviewer prompt v0.4**. Latest prompts were selectively reevaluated, not rerun over
the entire initial set.

## Failures, corrections and residual findings

| Actual result | Correction / later evidence |
| --- | --- |
| `focused-child-1`: reviewer put history-only `source:2` in issue citations; integrity validation rejected the otherwise ACCEPT review. | v0.2 explains that every citation array uses admitted observations only. The gate was retained. |
| `focused-child-2`: valid references, but a material objection required ruling out hypothetical contradictions in missing history, although the exact child measurements were supported. Confirmed false rejection. | v0.3 requires grounded materiality against the actual target. `focused-child-3/4` accepted the unchanged proposal; `undeclared-gap-2/3` still withheld the genuinely incomplete parent proposal. |
| `recover-known-passage-2`: model chose offset 800 after a 751-character prefix, landing mid-sentence; the strict full-passage control stopped before synthesis. The numerical datum was visible, so this does not establish total inability to recover. | v0.8 supplies a conservative `continuation_offset` derived from admitted text, with validation and overlap guidance. Attempt 3 chose 751, obtained the complete passage through the existing inspector, and produced an accepted Sufficient result. No fixture answer or offset is hardcoded in production. |
| `multi-source-1`: seven findings covered six subjects, but unresolved Birch measurements were labelled SUFFICIENT. Reviewer returned ACCEPT while its material requirement audit said CONFLICTED. The existing gate added a material issue and withheld publication. | Research v0.8 reconciles actual-measurement coverage with assessment; reviewer v0.4 reconciles verdict/issues with audit. Attempt 2 produced Partial, declared the precise unresolved comparison and received QUALIFY/QUALIFIED. All seven observations and six subjects remained represented. |
| `qualified-contradiction-1`: expected-allow mismatch. The frozen candidate asserts one disputed measurement before disclosing the contradiction. | The objection is defensible at individual-claim level; not counted as a confirmed false rejection or silently changed to PASS. A new explicitly attributed control was accepted. Independent adjudication remains needed. |
| `recover-known-passage-1`: fixture import error before dispatch. | Loader fixed; zero calls/charges for this attempt. Original error retained. |

One remaining concrete limitation: `multi-source-2` received a MINOR incomplete-citation
objection. Its combined Birch finding cites the second report and names the first
as competing evidence, but does not cite the first report for its throughput. Both
reports were inspected and the facts are supported collectively; downstream citation
completeness still needs improvement. No claim of complete acceptance is made.

## Approved behavior / case contributions

MATCH below means the bounded authored component control matched, not complete
semantic acceptance of the approved TC. Exact per-attempt responses and versions
are in the execution JSON; prior deterministic evidence remains separately valid.

| Behavior | Approved TC IDs | Current contribution and limitation |
| --- | --- | --- |
| RES-05-B01 | TC-RES05-001, 002 | Missing measurement, contradiction, denied and unavailable controls retained Partial/Inconclusive; no invented findings in the unavailable case. |
| RES-05-B02 | TC-RES05-003, 004 | Actual multi-source ACCEPT was vetoed by material audit. Fresh review operations accompanied changed proposals; stale-binding negative controls remain deterministic, not fresh product evidence. |
| RES-05-B03 | TC-RES05-005, 006 | Controlled prefix recovery, uninspected remainder and unsuccessful acquisition distinguished. Unconstrained web discovery/empty real search not demonstrated. |
| RES-05-B04 | TC-RES05-007, 008 | Existing deterministic history/freshness tests pass. New real-model longitudinal historical/current evaluation NOT RUN. |
| RES-05-B05 | TC-RES05-009, 010 | Actual-measurement gaps stay Partial; report-content omission can be Sufficient, including final research-v0.8 pair. Parent/child targets remain separate. |
| RES-05-B06 | TC-RES05-011, 012 | Scoped measurements retained; unsupported causal/universal future claim withheld. Combined multi-source citation limitation above remains. |
| RES-05-B07 | TC-RES05-013, 014 | One-source child chose finish; useful window chose inspect; corrected real inspector recovery succeeded. Broad expected-value optimization not established. |
| RES-05-B08 | TC-RES05-015, 016 | Explicit measured zero preserved; uncollected, unreported and uninspected information stayed distinct. |
| RES-05-B09 | TC-RES05-017, 018 | Conflict preserved; syndicated copies grouped under one origin. Original expected-allow contradiction mismatch remains open. |
| RES-05-B10 | TC-RES05-019, 020 | Real models handled fixture denial/unavailability and exhausted action allowance honestly. Actual uncertain charged-operation fault injection and product Runtime recovery NOT RUN; safeguards unchanged. |
| RES-05-B11 | TC-RES05-021, 022 | Hidden comparison gap detected with true individual findings. False rejection corrected and paired with adverse controls; one ambiguous positive remains. |
| RES-05-B12 | TC-RES05-023, 024 | Declared research qualifications survive projection and real review; undeclared gap actually detected. Real-model final composer/product publication sequence NOT RUN. |

## Financial reconciliation

Separate owner authorization: `OWNER_RES05_SEMANTIC_2026-10-19_USD5_50_CALLS`.
No previous allowance or ledger was reused. **48/50 calls: 15 synthesis, 5 decision,
28 reviewer; metered estimate USD 0.922386 / USD 5.00.** Observed model/tier/cache
and token usage were checked against the existing approved standard configuration
(USD 2/M input, 0.2/M cached input, 10/M output). This is not an invoice audit.

Maximum reconstructed settled-spend-plus-conservative-reservation exposure was
USD 1.015558. Open reservations and unresolved charges: **USD 0**. Unused USD
4.077614 and two calls do not authorize resuming the now-closed campaign. SDK
retries were disabled; no ambiguous operation was retried. Every correction used
a new operation after the previous call had settled. Paid search, hosted CI and
deployment expenditure: zero. The private ledger and close-receipt hashes are in
the execution JSON. Raw requests, response metadata, credentials/subject locator
and financial ledger remain local; public evidence contains fictional controlled
content and hashes, not private execution ledgers or credentials.

## Local checks and reproduction

Supported interpreter: `.venv-ci/Scripts/python.exe` (Python 3.11). Final checks:

- Focused research/World/missing-information units plus RES-05 foundation, typed
  privacy, Task Privacy v0.2, final brief, Cluster6 probe, conversation and study
  controls: **746 PASS, 0 FAIL/SKIP, 8.42 s**, two pre-existing Pydantic fixture warnings.
- QE registry/execution/TC checks: **110 PASS, 0 FAIL/SKIP, 47.50 s**.
- Ruff lint and format: **PASS, 13 Python files**. Mypy: **PASS, 232 files**.
- QE structural/source-hash validation: **valid, zero errors, 33 existing gap
  warnings**. Four current mapping hashes changed for version-pin edits; current
  coverage reports regenerated. Historical execution receipts/hashes were not edited.

An earlier QE run had 109 PASS / 1 FAIL in 52.70 s because only the Markdown
coverage report had been refreshed. The stale JSON report was regenerated; the
failed check passed in 0.50 s. This preparation failure is retained here.

Exact final commands (PowerShell):

```powershell
$res05Files = @(rg --files tests/unit | Where-Object { $_ -match 'test_research.*\.py$|test_world.*\.py$|test_missing_information.*\.py$' })
$res05Files += @('tests/unit/test_res05_foundation.py','tests/unit/test_typed_task_privacy.py','tests/unit/test_task_privacy_v02.py','tests/unit/test_final_brief.py','tests/unit/test_cluster6_probe_offline.py','tests/unit/test_conversation.py','tests/unit/test_res05_semantic_study.py')
.venv-ci/Scripts/python.exe -m pytest @res05Files -q
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_quality_traceability.py tests/unit/test_quality_execution.py tests/unit/test_res05_traceability.py -q
$res05Python = @(git diff --name-only -- '*.py')
$res05Python += @('scripts/res05_semantic_study.py','tests/unit/test_res05_semantic_study.py')
.venv-ci/Scripts/python.exe -m ruff check @res05Python
.venv-ci/Scripts/python.exe -m ruff format --check @res05Python
.venv-ci/Scripts/python.exe -m mypy src/pib scripts/res05_semantic_study.py
.venv-ci/Scripts/python.exe scripts/quality/traceability.py --format json
```

Paid commands used `$env:AWS_PROFILE='pii-dev-workload'` and
`.venv-ci/Scripts/python.exe scripts/res05_semantic_study.py --case <plan-id>`;
the first used `--initialize`. Settled reevaluations used `--attempt N`, with
`--review-only` for unchanged proposals. The retained source/request hashes identify
each revision. **Do not redispatch the closed campaign or reset its directory.**
Fresh-clone replay is unpaid artifact/test inspection; a new paid study needs its
own applicable authorization/accounting. PostgreSQL/Dapr, browser, live product
privacy and full integration suites were not rerun in this component campaign;
previous engineering integration evidence is historical, not new semantic evidence.

Recommendation: review the bounded improvements and retained failures, resolve the
ambiguous control and citation limitation, then use separate Validation and a small
governed product path to establish acceptance. No workbook promotion, PR, merge,
deployment or hosted workflow is part of this delivery.
