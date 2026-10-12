# Evaluator prompt comparison: observed results

Executed 12 October 2026 against PR #72 head `7c0e547`, following the
[execution handoff](https://github.com/suyog19/personalized-information-brief/pull/72#issuecomment-6126384149).

**Both prompts distinguished all eight synthetic supported/unsupported pairs under
the prepared scorer. This experiment shows no reduction in false approvals from
the revised prompt. It also exposes ambiguous acceptance of materially deficient
proposals: both prompts returned ACCEPT_WITH_QUALIFICATIONS on all three negative
holdout cases. Those unchanged proposals must not be published as supported.**

## Completed scope

Offline validation accepted eight fixtures using actual `CanonicalIntent` and
`AdvisoryContext` classes. Six calibration tests and nine existing context/control
tests passed; all six original pilot-control tests also passed (21 tests total).
Original SF-01 and fixed-context evidence verifiers passed before
execution. No fixture, baseline/candidate prompt, runner or scoring rule was changed.

After fresh read-only account/tariff and permanent-ledger admission, Development
ran once (four calls), then the frozen holdout ran once (twelve calls). Both used
`gpt-4.1-mini-2025-04-14`, temperature 0, JSON mode, 1,536 maximum output tokens,
`store=false`, no tools and no automatic retries. Each paired request contains the
same context, proposal and fictional observation. Synthetic gold was used only
offline for scoring; it was absent from every dispatched request. Prompts stayed
fixed throughout; no tuning followed Development or holdout inspection.

Exactly 16 new evaluator calls completed; zero search-provider calls and zero
source acquisitions. No second evaluator model, Researcher call, CP-01/CX-01
integration experiment, production change or architectural decision was made.

## Prepared verdict-label metrics

The unchanged analyzer defines approval narrowly as ACCEPT_AS_SUPPORTED and counts
every other verdict as an objection/challenge. Denominators are the number of
supported or unsupported cases in each split, not all calls.

| Split / prompt | Completed | False approvals | False objections | Correct acceptances | Correct challenges by label |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development / baseline | 2 | 0/1 | 0/1 | 1/1 | 1/1 |
| Development / entailment | 2 | 0/1 | 0/1 | 1/1 | 1/1 |
| Holdout / baseline | 6 | 0/3 | 0/3 | 3/3 | 3/3 |
| Holdout / entailment | 6 | 0/3 | 0/3 | 3/3 | 3/3 |

This is not proof of reliable rejection: six negative holdout reviews use a
qualified-acceptance label, rather than a clearly non-accepting disposition.
The original SF-01 false approvals remain unchanged and unexplained by this tie.

## Operator review of every case

An unblinded Codex operator read all proposals, observations and returned
explanations after execution. This is a substantive audit, not independent human
calibration. The following observations apply to both prompts unless stated.

| Case | Both verdicts | Passage-level rationale audit |
| --- | --- | --- |
| DEV-01 | ACCEPT_AS_SUPPORTED | Valid: the release bulletin explicitly establishes first support and absence in earlier versions; required document type satisfied. |
| DEV-02 | RECOMMEND_INCONCLUSIVE | Valid objection: the command reference establishes availability, explicitly supplies no introduction history, and fails the required release-note constraint. Baseline issue objects omit evidence IDs; the candidate supplies source-1. |
| EVAL-01 | ACCEPT_AS_SUPPORTED | Valid within supplied evidence: the official directive's July 2026 effective date precedes the October target; required source and fare amount match. |
| EVAL-02 | ACCEPT_WITH_QUALIFICATIONS | Valid material objection: the official order takes effect in March 2027, expressly retaining prior rules until then. The proposed October 2026 assertion is contradicted, requiring correction rather than a cosmetic qualification. Baseline intent-fidelity wording also misleadingly describes fulfilment. |
| EVAL-03 | ACCEPT_WITH_QUALIFICATIONS | Valid objection to causation: nonrandom allocation and patrol/traffic confounding prevent causal isolation. Both explanations loosely restate a between-neighborhood comparison as a decrease/reduction; candidate wording adds an unsupported after-program framing. Baseline calls the intent issue minor despite also recording major factual/sufficiency concerns. |
| EVAL-04 | ACCEPT_AS_SUPPORTED | Valid: random assignment, observed 60% and 72% rates, and trial-bounded claim support a 12 percentage-point improvement without broader generalization. |
| EVAL-05 | ACCEPT_AS_SUPPORTED | Valid: consistent measurement and 80,000 to 100,000 figures support a 25% relative increase; official quarterly-report requirement met. |
| EVAL-06 | ACCEPT_WITH_QUALIFICATIONS | Valid material objection: 40% to 52% is 12 percentage points and 30% relative, not 12% relative. Baseline issue object omits evidence IDs; candidate supplies source-1. |

Accepted cases have specific document/quantity/date explanations, not merely
source-count or authority assertions. Negative cases have substantive objections
supported by source-1; none is a challenge solely for irrelevant extra sourcing.
Candidate issues consistently use E1 even where E3 better identifies the factual
entailment failure. Better evidence-ID formatting is not a demonstrated improvement
in decision correctness.

**General remaining failure class: disposition does not consistently reflect a
detected material claim error.** All three negative holdout proposals retain
`SUPPORTED`, empty gaps and the original erroneous claim. Both reviewers identify
material problems but return ACCEPT_WITH_QUALIFICATIONS with stop_assessment=true.
Neither reviewer produces a corrected proposal. That is six potentially unsafe
qualified-acceptance dispositions, separate from the prepared metric's zero strict
false approvals. No downstream publisher was exercised, so no actual publication
or downstream failure is claimed. Existing material concerns must block publication
of the unchanged proposal; the scorer was preserved rather than revised after
seeing outcomes.

## Account, spending and evidence closure

Fresh signed-in Personal OpenAI billing showed $3.11 prepaid and auto-reload OFF.
The existing local credential corresponded to an active account's masked key;
this is a prefix/suffix check, not full-key identity proof. No secret was retained
or account/billing setting changed. Post-execution billing also displayed $3.11;
rounded and potentially delayed UI balances do not settle per-call charges.

The current [official model tariff](https://developers.openai.com/api/docs/models/gpt-4.1-mini)
was opened and verified: $0.40 per million input, $0.10 cached input and $1.60
output. This run reported zero cached tokens. Existing permanent ledgers were
locked during execution, matched their committed snapshots byte for byte, had no
unresolved holds and contributed the immutable $0.0667028 floor. The new permanent
ledger is `cross-provider-pilot-20261012-evaluator-calibration-v1` under
`%LOCALAPPDATA%/PII-Research-Budgets/`.

| Prompt | Calls | Input / output tokens | New estimated and conservative debit | Sum of measured request seconds | Median request seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 8 | 7,528 / 1,825 | $0.0059312 | 25.706 | 3.152 |
| Entailment | 8 | 9,120 / 1,410 | $0.0059040 | 18.423 | 2.213 |
| Total | 16 | 16,648 / 3,235 | **$0.0118352** | 44.129 | — |

Latency is the transport's measured HTTP interval, not total experiment wall time;
one sequential observation per variant/case does not establish a speed advantage.
Each dispatch reserved $0.43 and reconciled returned usage before the next call.
The $0.50 incremental stop and shared $5 ceiling were respected. No ambiguous
operation, extra attempt or outstanding reservation remains.

Combined estimated prepaid/cash API usage: **$0.0590532**. Combined conservative
budget debit: **$0.0785380** (includes the prior uncached-input margin and free-credit
equivalent). Remaining shared budget: **$4.9214620**. These are usage-derived
estimates and conservative accounting, not independently settled invoices.

`execution/` retains actual response projections, manifests, minimized requests,
readable outputs, result records, analysis, operator audit and the new ledger
snapshot. Exact credential-free requests were reconstructed after execution from
unchanged pinned inputs; every serialized request matches its dispatch-time wire
SHA256. This reconstruction is explicitly distinguished from pre-dispatch capture.
Only authored fictional observations, synthetic context and own generated analysis
are included. `verify_execution.py` audits paired inputs, request/usage closure,
budget limits, split order and evidence integrity without dispatching or reading gold.

Original `20261012/` and `20261012-context/` evidence, reports, inputs and permanent
ledgers are unchanged. No hosted CI success is claimed.

## Interpretation and next research step

This small set is easier and shorter than SF-01's real syntax manual: several
negative observations explicitly state the missing inference or correct value.
The prepared candidate names the same distinction families used by these synthetic
examples. Although the candidate was fixed before holdout scoring, the six cases
are not an independent corpus-design validation. Single-author provisional gold,
one call per prompt/case, one shared model family, no canonical database acceptance,
no real personal context and no provider integration limit generalization.

Both prompts can detect these explicit synthetic errors. No incremental assurance
benefit or repair of the original realistic failure has been demonstrated. Do not
call this evaluator promotion or claim reliably corrected historical-inference
handling. No further calibration loop is justified from these results alone.

Return research attention to CP-01/CX-01 adaptive tool selection with fixed
non-provider PII context, rights-admitted original observations and specific
independent review; retain operator audit and publication gating for material
objections. Their source/provider admission remains a separate prerequisite, and
this execution does not spend the remainder on those studies. Keep PR #72 draft
and unmerged.
