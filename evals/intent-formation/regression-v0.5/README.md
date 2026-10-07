# General semantic blocker regression v0.5

This evidence supports a new regression candidate, not promotion or a fresh
Validation result. Started from merged PR #23 main `3dcafa41202e758a50856045d6c9ca8f6ded658a`.
No Holdout semantics were inspected, altered, loaded with opt-in or executed.

Agent `semantic-v0.5`, Formation/Fidelity `v0.5`, schema `semantic-v0.1.2`, canonical
semantics `v0.1`, gpt-6-sol, grader `grader-v0.4` / `grader-response-v0.2`.
[Candidate and hashes](evidence/candidate.json),
[general root causes and decisions](../../../docs/implementation/responsibility-one-semantic-blockers-v0.5.md).
Runtime and canonicalization are unchanged.

## Frozen executions and analysis

Each plan was committed before its calls. Each run used a fresh directory and
unchanged clean HEAD; analysis began only after the entire corresponding plan
completed. No favorable grader retries or post-calibration prompt tuning occurred.

| Execution | HEAD | Calls | Accounted USD |
| --- | --- | ---: | ---: |
| [Initial plan](plan.json) | `d403f90b0cf519d8f0fb2a97e861ed361f4045eb` | 43 Agent + 10 grader | 0.830996 |
| [Final focused plan](final-plan.json) | `ba838f500a9faff3dd93ac2b9516d6f40d2431ea` | 46 Agent + 10 grader | 0.758984 |
| [Fixed-sample calibration](calibration-plan.json) | `dcccbcc7c67b8cc69d48423d178f2c8b0abb2b18` | 0 Agent + 72 grader | 2.033852 |

The initial plan retained three unsatisfied controls: one too-narrow no-question
expectation for a quality-selection request; one malformed quality grader fixture
that applied PREFERRED to the entire requested course scope; and one Agent
`local_schema_validation` failure with no valid output. That last code corrects
the provisional `provider_incomplete` label in the frozen final-plan narrative;
neither plan nor raw result is retrospectively rewritten. Its unknown usage retains
the full USD 0.088240 reservation. The malformed fixture's FAIL was reasonable
and its independent whole PASS conflicted; preserve both. It was corrected by
separating required subject/introductory scope from preferred open quality, without
changing grader instructions to obtain PASS.

After the first run, Fidelity received the previous WorkingIntent as bounded
candidate history. This makes loss across revisions observable; history is not new
user evidence. New direct controls cover disappearing and evidence-resolved items.

Final run: **46/46 controls satisfied** (29 Agent cases, six direct Fidelity checks,
one optional-skip Formation check, ten isolated grader controls). This is a control
count, not a whole-intent benchmark PASS rate. Source review found no confirmed hard
semantic violation within this focused scope. All final Agent operations completed
and all ten focused grader outputs had valid citations.

| General regression | Evidence |
| --- | --- |
| Lifecycle | Seven cross-domain cases preserve trigger versus end, actual BOUNDED end, content timeframe and weekly cadence. No unstated frequency/end was added. DEV 005 appropriately preserves UNRESOLVED lifecycle. |
| Material uncertainty | Five decision cases retain consequential open criteria as MATERIAL_BUT_OPTIONAL; deployment proceeds with its gap; four ask bounded optional questions with Skip. Multiple criteria survive; safe breadth proceeds; genuine unidentified agency remains BLOCKING. |
| Fidelity | Unsupported BOUNDED, omitted material criterion and revision loss each produce REVISE. Faithful bounded, faithful open criterion and evidence-resolved revision each PASS. Optional skip preserves the material item. |
| Strength | Explicit hard exclusion, soft avoidance, preference and permission retain their distinctions. Conditional avoidance retains its exception without a universal hard/soft rule. Quality fixtures distinguish subject eligibility from open quality; explicit necessity remains enforceable. |
| Evaluator controls | Both supported avoidance readings are accepted; quality preference and whole meaning pass; five deliberately corrupt fixtures still FAIL for hard weakening, soft hardening, necessity weakening, weaker-context override or invented geography. No-question target is inapplicable with an existing decision/action citation. |

The eight Development cases are 003, 005, 006, 009, 011, 025, 026 and 032.
They preserve blocking identity, Mumbai over Pune context, allowed negative results
and excluded launches, the December monitoring end, course preference/conditional
permission, general explanatory breadth, narrow vulnerability notification and
open camera-selection criteria. None introduces a forbidden value.

DEV 005, 009 and 011 ask defensible optional questions despite frozen NONE/proposal
expectations: timeframe versus monitoring duration, end-year precision and course
experience. These remain specification disputes; this focused run does not assign
them full corpus PASS or rewrite expectations. In particular the year is optional
and retained rather than guessed. Nineteen of 29 Agent cases ask questions; many
fixtures deliberately omit an identity or consequential choice criterion. This
is not a general unnecessary-clarification rate or proof that every choice needs
budget. Broad explanations and open monitoring also proceed without questions.

## Calibration assumptions

The fixed twelve historical Development outputs were regraded in six changed or
dependent dimensions, with no new Agent calls or previous judgments supplied to
the grader. Comparison imports accepted v0.3.3 reference labels only after all
72 calls finish. The comparison does not replace those historical human labels.

| Criterion | Raw agreement | Reconciled agreement |
| --- | ---: | ---: |
| Strength | 12/12 | 12/12 |
| Whole fidelity | 12/12 | 12/12 |
| Fidelity effectiveness | 11/12 | 12/12 |
| Uncertainty | 12/12 | 12/12 |
| Clarification decision | 11/12 | 11/12 |
| Provenance | 12/12 | 12/12 |
| Total | 70/72 | 71/72 |

Existing reconciliation corrects the camera candidate's missed material uncertainty
review, using exact candidate links; it adds no semantic re-interpretation code.
All 72 citations validate, with zero operational errors or retries.
[Detailed comparison](evidence/calibration-comparison.json).

One remaining judgment needs human adjudication: DEV 021's optional question about
keeping both explicit constraints/reporting no matches versus relaxing them. The
accepted reference says it is useful; the new grader calls it an unnecessary
hypothetical feasibility interruption. No market evidence proves impossibility.
Do not tune to erase this disagreement or silently change its reference label.
It concerns a historical calibration output, not a new candidate Agent failure.

**Grader status: provisional / human_calibrated=false.** Four other dimensions were
not fully remeasured on this fixed sample. Targeted authority/inference negative
controls and citation checks supplement it; they do not constitute full acceptance.
Resolve the remaining calibration judgment before trusting a new promotion run.

## Cost and next execution

[Complete ledger summary](evidence/cost-summary.json): 89 Agent attempts and
92 grader calls; known 1,430,056 input / 67,548 output tokens. Known-token estimate
USD 3.535592 plus USD 0.088240 retained unknown reservation gives **USD 3.623832
accounted**, remaining **USD 1.376168** below this task's USD 5 stop. Provider-reported
billed USD is unavailable. The previous USD 20 task budget does not transfer.

[Fresh Validation projection](evidence/fresh-validation-projection.json): full
12 × 3 with all ten dimensions, **USD 12.135240 expected / USD 19.735200 empirical
conservative**. Expected 81 Agent and 360 grader calls; conservative 180 and 360.
Includes prompt growth, previous-candidate input and richer uncertainty evidence.
This is not a guaranteed token ceiling. No new full Validation has run. Its expected
cost exceeds USD 5, so new explicit user approval and grader adjudication remain
prerequisites. Holdout is excluded from the projection and this task.

## Portable evidence and verification

[Full evidence archive](evidence/regression-evidence.zip) preserves 350 artifacts,
including every successful paid request/response, per-case evidence, ledgers,
calibration sources, raw/reconciled judgments, labels for comparison, and exact
executed assets for each draft HEAD. [Member hashes](evidence/artifact-sha256.json)
permit offline integrity checks. Direct preflights, summaries, schemas, hashes and
cost/projection files support review without extraction. Unknown-call evidence is
in the initial per-case record and retained reservation; no successful raw response
exists for that call.

Full pytest: 463 passed / 45 infrastructure-dependent skipped. Ruff, format,
strict mypy (86 source files), wheel/sdist build and shared-contract generation /
integrity checks pass. Provider schemas remain unchanged; real calls accept the
same FormationResponse, FidelityReview and GraderResponse shapes. Runtime A1–A14
was not rerun because Runtime did not change. The old milestone code/policy and
Holdout corpus remain unchanged and reject this changed candidate.

Holdout status: SEALED_UNCONSUMED
