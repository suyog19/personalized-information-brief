# Issue #169 implementation and verification

11 November 2026. Implements the [approved design](https://github.com/suyog19/personalized-information-brief/issues/169#issuecomment-6790993197)
on merged main `6e5c2e845e08474360cd97d17df1d017c9546ae4`.
The containing implementation revision and final verification are reported with
the local review handoff. Source contract: [sequence feasibility v0.1](../contracts/research-sequence-feasibility-v0.1.md).
No live/default pin, financial ceiling, provider prompt, migration or dependency changes.

## Result and trade-off

One pure gateway quote supports application lookahead and existing atomic programme/
Runtime checks. Future demand uses existing finite role profiles, not historical
average answer lengths. Only current operations are reserved. Paid work cannot be
hidden by returning to the original veto after a later refusal. Acquisition remains
inactive; #168 Phase 2B is not implemented or authorized here.

The new pin deliberately returns UNKNOWN for absent profiles and opaque wrappers.
**All unprofiled opt-in cases are UNKNOWN**, so this source alone cannot improve
an unprofiled live programme. Do not roll it out as a blanket success. A separately
approved practical profile/configuration or estimation refinement is needed there.
No private report, original record, Validation or sealed Holdout was inspected in
this increment. The historical arithmetic comes from #169's public-to-collaborators
summary, with its missing historical global-headroom checkpoint limitation.

The deterministic 12-case size sweep uses four synthetic current input sizes and
three remaining capacities, with a separately constructed concrete future request
as its reference affordability quote (not measured settled provider usage).
Results: **5 admitted, 4 false refusals; 9 reference-affordable cases**.
All 3 reference-unaffordable cases were refused, but legacy admission already
refused 2 of them: **only 1 incremental avoidable start was prevented**. The
earlier label of 3 avoided starts overstated incremental benefit. Thus 4/9
reference-affordable cases were conservatively refused. These constructed
denominators are not an empirical population rate. A distinct tighter **pre-existing**
profile admits the counterexample while retaining all context; the implementation
does not choose a smaller policy to earn a pass. No semantic-quality gain is claimed.

Expected resource effect: no extra provider call/token stage; successful paths
retain their provider call structure. Refused starts save that optional work;
false refusals sacrifice potentially useful recovery. Added application work is
bounded quote/envelope arithmetic plus actual repository/uncertainty reads and a
private event per new operation. There is no lock across provider I/O. Competing
programme spend remains a source of residual paid waste because no tail is held.

## Requirementâ€“scenarioâ€“evidence matrix

| Requirement / scenario | Deterministic evidence | Limit |
| --- | --- | --- |
| Affordable pair and mandatory fresh review | `test_research_sequence_execution`: real ResearchExecution, real programme and Runtime repositories; fresh review and final Fidelity | Scripted model/source/TEST authority |
| First request fits but sequence does not | Unit equality/shortfall cases; full application predispatch decline preserves exact original; direct atomic Runtime negative | Synthetic consumed-token setup, no private request capture |
| USD and pending exposure | Real programme tail refusal after intervening spend; run cost/call/pending-token unit negatives | No tail escrow or completion guarantee |
| Later refusal after paid correction | Other-run programme spend between correction and review; no fresh review dispatch, paid synthesis receipt and original review retained, FAILED outcome | Conditional-design limitation is intentional |
| Unknown charge and crash after claim | Real FAILED-UNRESOLVED and STARTED receipts; exact reservations retained, no second provider dispatch | No operator reconciliation/release executed |
| Crash after receipt, before settlement | Real settlement failure and exact replay repairs accounting without dispatch | Does not erase initial crash |
| Crash after synthesis, before review | Cold Runtime repository reconstructs exact correction receipt; provider call count remains one | Local PostgreSQL continuation, separately complemented by Dapr journey |
| Unknown future size / wire bytes | Prepared quote equivalence, UTF-8/escaping/wire-schema test, profile overflow/unknown and size sweep | An admissible cap is not proof future input fits |
| Enabled finishing and acquisition boundary | Repair/selector/composition/Fidelity/Attention count matrix; generic future tool/step negatives; inactive route regression | Positive #168 acquisition remains separate Phase 2B |
| Compatibility and scope | Old-pin suites; explicit optional dependency/root-injection negatives; foreign owner/operation rejects | No live admission/configuration change |
| Runtime workflow | Real Dapr new sequence and existing correction-last-step controls | No hosted CI or real IAM/provider acceptance |

## Findings preserved during verification

- Initial unit setup omitted required RunSnapshot status/revision; corrected the
  synthetic setup, not production limits.
- Disposable PostgreSQL initially used SQL_ASCII, causing psycopg text reads to
  return bytes. Retained that database and used a distinct UTF-8 TEST database.
  Initial socket-path/psql setup failures were environmental; no DEV stack was used.
- Both reservation and settlement replay could falsely conflict after PostgreSQL
  normalized an arithmetic float to numeric. Equality now uses that same database
  conversion. Original monetary rows/fingerprints remain unchanged.
- Real programme events exposed a crash-replay gap hidden by earlier fake-session
  tests: appending the new allowance usage conflicted with the immutable original
  before reconstruction could occur. The new pin first reads and validates that
  original event; live financial/source gates remain separate. Legacy pins were
  not retuned.
- Windows full-application positive initially failed RESEARCH_OUTPUT_INVALID.
  The same new-pin journey passed in Linux with application/PostgreSQL on the same
  clock. Earlier #172 records a Windows/WSL temporal discrepancy; do not conflate
  that record with a root-cause proof for this new adverse run. No temporal,
  Fidelity or publication guard was weakened. Linux is the validated full-journey
  environment here; Windows publication behavior remains a disclosed limitation.

## Verification record

Python 3.11; Windows `.venv-ci` for deterministic checks and Ubuntu WSL Python
3.11.18 for full application/Dapr. PostgreSQL 16.15 is a new owned loopback-only
cluster on 55469 with synthetic TEST roles/data, separate from earlier tests and
DEV. Dapr 1.18.4 archives were checksum verified against their official checksum
files before starting owned placement/scheduler/sidecar processes. These tests
use real financial repositories with synthetic usage; they incur no external charge.

- `python -m pytest tests/unit/test_research_sequence.py -q -s --tb=short`:
  **22 passed**, including the measured size sweep.
- `python -m pytest tests/integration/test_research_sequence_finance.py -q --tb=short`:
  **8 passed** against the actual programme/Runtime stores.
- `python -m pytest tests/integration/test_research_sequence_execution.py -q --tb=short`
  in Linux: **4 passed**, including cold-repository crash replay and intervening spend.
- Real Dapr `test_durable_final_composition_history_and_withholding` selectors
  `[correction-sequence]` and `[correction-last-step]`: **2 passed** at the initial
  workflow checkpoint. Final source checks are recorded in the review handoff.
- Existing focused correction/gap/remedy partitions: **110 passed** after initial
  production edits. Broad Windows unit/evaluation/cloud run: **3,998 passed,
  165 skipped, 15 warnings, 27 subtests** at its checkpoint; later new focused
  scenarios and source refinements are verified separately, not attributed to it.
- `python scripts/verify.py fast --part web`: **194 web + 30 consumer tests**,
  TypeScript and public/Admin/consumer builds passed.

Final source verification after restoration:

- Combined PostgreSQL command over `test_research_sequence_execution.py`,
  `test_research_sequence_finance.py`, `test_research_financial_status.py`,
  `test_research_budget_freeze.py`, `test_bounded_correction_resources.py` and
  `test_review_remedy_checkpoint.py`: **41 passed in 42.09s**.
- On a separate fresh UTF-8 TEST database, final new-pin Dapr workflow plus legacy
  last-step control: **2 passed in 24.74s**. The new-pin fixture uses the inclusive
  four-step limit, including its correction/finishing step.
- Final Windows broad command above: **4,001 passed, 165 skipped, 15 warnings,
  27 subtests in 105.30s**. Focused estimator alone: **22 passed**.
- Ruff check and format: PASS. Linux-target mypy: PASS, **319 source files**.
  Native Windows FAST reaches mypy and fails with **43 errors in six files**.
  A source-only archive of exact main `6e5c2e8`, checked with the same Python/mypy
  using `--no-incremental --platform win32 src`, has the **exact same 43 diagnostic
  lines**, across 316 baseline source files. This proves parity, not green FAST.
- Repository readiness: **5,171 tracked paths, 2,145 relative Markdown links**
  checked; no privacy/Git-history clearance is inferred. Diff checks pass.
- Fixture-only timing: **1,000 pure quote/envelope/run checks in 0.2950s**
  (0.2950ms/check), excluding database/provider I/O; not a production SLA.

Additional adverse evidence: an extended audit event initially used new scalar
metric names; the existing privacy guard correctly refused a calculated fractional
number. The event now uses existing typed `cost_usd` metrics and opaque integrity
reference fields in nested sections. No privacy exemption or guard was weakened.
The final Dapr rerun initially refused an immutable test programme whose fixture
limits had changed under the same identity. The old database/records were retained;
new immutable fixtures ran on the separate UTF-8 database. An initial background
sidecar failed readiness; the owned foreground sidecar then passed the controls.

A temporary Windows baseline worktree failed on long paths and was removed by Git.
A subsequent author reset mistakenly resolved to the main workspace and discarded
only this task's uncommitted tracked edits (the workspace was clean initially).
New modules/tests/documents survived; the tracked edits were restored from recorded
patches, staged, and all final verification above reran against the restored source.
The Windows parity comparison used a source-only archive, with no Git reset or
worktree mutation. This mistake is retained here, not presented as a clean first run.

At this original local checkpoint, no hosted Foundation, real provider/semantic evaluation, browser UI study, live DEV
IAM execution, full integration sweep or fresh-clone runtime readiness is claimed.
All actual programme/Runtime fixtures use synthetic accounting and TEST authority.
External provider/hosted spend: **USD0**; no real reserves released. Owned test
services are stopped at handoff; their adverse and settled records remain on disk.

## Review and delivery

This is author implementation/self-challenge, not independent QA. Request review
across Research Intelligence, Evidence & Independent Evaluation, and Product &
Platform/Runtime: false acceptance/refusal, finite-profile prerequisites, all
enabled branches, current rights and immutable financial/event replay.

The original checkpoint recommended **HOLD merge** pending independent review and separately authorized exact-head
Foundation. Even draft PR creation runs the existing hosted scope job and docs
Onboarding workflow. Under the owner's explicit no-hosted-expenditure boundary,
prepare the complete local commit/PR text first; do not push/open the charge-triggering
PR without a separate decision. No workflow was modified to bypass this boundary.

Rollback is source/pin rollback; no ledger/data migration. Preserve readers for
admitted new-pin runs that need continuation. Old source rejects the unsupported
pin safely. #169 and #168 remain open. No merge, deployment, reserve release,
paid study or acquisition activation is authorized by this work. The subsequent
owner-authorized hosted cycle and unpublished refinement are recorded below.

## PR #173 investigation and local refinement

The ready-for-review PR publishes exact implementation
`e780fadd0e0154b3703eae88875a9badb82ac8d4`, parent latest merged main
`6e5c2e845e08474360cd97d17df1d017c9546ae4` (#172 included). The owner
authorized one normal Foundation FAST + INTEGRATION cycle including Onboarding,
monitored to USD1.00, in [this approval](https://github.com/suyog19/personalized-information-brief/issues/169#issuecomment-6791966762).
Final hosted results and cost exposure are consolidated in [PR #173](https://github.com/suyog19/personalized-information-brief/pull/173).
No second cycle, FULL run or rerun is authorized.

All four reference false refusals come from the same input uncertainty: a
48,000-input + 4,096-output future ceiling costs 52,096 tokens, whereas the
constructed 8,000-character future context quotes 13,609 tokens. The excess is
38,487 tokens; current requests and output ceilings are unchanged.

| Current characters | Capacity | Current quote | Conservative pair | Reference pair |
| --- | --- | --- | --- | --- |
| 1,000 | 25,000 | 6,609 | 58,705 | 20,218 |
| 8,000 | 60,000 | 13,609 | 65,705 | 27,218 |
| 24,000 | 60,000 | 29,609 | 81,705 | 43,218 |
| 35,000 | 60,000 | 40,609 | 92,705 | 54,218 |

The synthetic future value has no schema maximum. Production proposal references
also lack a maximum; review construction embeds proposal, intent, observations,
dialogue and correction context. Other strings/arrays have large schema bounds.
UTF-8 and JSON escaping further separate characters from serialized input bytes.
The existing profile also admits a 46,000-character constructed future context
(51,609 total quote). Neither request is a prediction of real generation.

Provider output ceilings count visible and non-visible tokens, not a guaranteed
serialized JSON byte bound: see [token counting](https://developers.openai.com/api/docs/guides/token-counting)
and [Responses creation](https://developers.openai.com/api/reference/resources/responses/methods/create).
An average characters-per-token ratio, hindsight request or extra counting call
cannot prove the size of a not-yet-generated proposal. No existing PII provider
contract supplies the missing bound. Therefore the four initial refusals cannot
be safely removed just by lowering this estimate. Fail-closed UNKNOWN for absent
profiles remains unchanged. Future refinement needs an enforceable versioned
request-size bound or owner-approved risk policy, not another model call or a
blanket ceiling increase.

A smaller, proven refinement removes only the unused synthesis/reference-repair
slot after `ResearchAgent.propose` returns. That slot is no longer executable;
independent review, its possible audit repair, composition/Fidelity and Attention
remain bounded. This does not change first-start admission, solve the four cases,
change model requests/fingerprints, or release funds. It adds constant-time local
state pruning, no provider calls, tokens, dependencies or ledger. It can admit
useful review after competing programme spend reduces headroom. Completion is
still conditional because future resources are not reserved.

Paired real PostgreSQL/Runtime tests leave enough programme capacity for current
review and every executable downstream role. Original e780 behavior refuses
before fresh review; the refinement completes it. A cold-repository crash/replay
test still reuses the exact synthesis receipt with one provider dispatch. These
are deterministic accounting/control-path findings, not semantic-quality evidence.

This refinement is local and unpublished: the authorized hosted cycle checks
e780, not these changes. It must not be pushed to trigger another cycle without
fresh authorization. Local verification: estimator **23 passed**; combined
PostgreSQL accounting/application suite **43 passed in 42.62s**; Ruff/check-format
and Linux-target mypy **319 files passed**. Broad local command
`python -m pytest tests/unit tests/evaluation tests/cloud -q --tb=short`:
**4,002 passed, 165 skipped, 15 warnings, 27 subtests in 97.04s**.
The exact local commit is included in the PR report. No real-model quality gain
or hosted verification of this follow-up is claimed.
