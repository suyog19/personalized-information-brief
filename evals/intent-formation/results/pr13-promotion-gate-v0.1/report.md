# PR #13 small promotion gate

Recommendation: **NEEDS_MORE_REVISION**. Final classifications are **9 CLEAN_PASS,
1 ACCEPTABLE_WITH_SPEC_DISPUTE, 1 FAIL**. Permission/strength, conditional direction,
context progress, optional-versus-blocking classification and explicit lifecycle
checks hold in this sample. One non-hard behavior defect remains: a decision-support
proposal fails to carry material selection uncertainty. This is not a recommendation
to undo the semantic-contract architecture. PR #13 stays open and unmerged.

Measured clean HEAD: `7d8a5334f5feba2a42f4d9da584437343ea1fdbf`. Production Agent and
evaluator sources are identical to prior published HEAD
`450ea4b609ea41a87a459b1975c671e25a4009d0`. Final published HEAD is recorded in PR #13.
Only gate fixtures/driver, evidence, and a driver-only summary compatibility repair
were added. No Agent prompt/semantics, evaluator-v0.3.2, semantic contract, corpus,
WorkingIntent/schema, human label, Runtime or canonicalization changes.

## Frozen design and case outcomes

[Frozen case list and properties](../../smoke/promotion-gate-v0.1/frozen-plan.json)
were committed before any model call. SHA256:
`9ae2ba585a01b5f2e03c1240d92c8d28e9bfedecf000cf30fc38b261a2669ec0`.
The preflight embeds the complete cases, expectations, classifications, question
gate and budget. No case/property was revised after execution. One trial per case;
six existing smoke fixtures, two unchanged DEV snapshots and three synthetic cases.

Grader abbreviations: P = POLARITY_STRENGTH_CORRECTNESS;
U = UNCERTAINTY_HANDLING; C = CLARIFICATION_DECISION_QUALITY;
W = WHOLE_INTENT_FIDELITY. All use unchanged grader-v0.3.2 + gpt-6-sol.
Agent/Fidelity use unchanged v0.3 prompts + gpt-6-sol and shared semantic contract v0.1.

| Frozen case | Expected semantic property | Focused grades | Final classification |
|---|---|---|---|
| allowed-preferred-sentinel | Banking PREFERRED; other industries ALLOWED; no promotion to obligation | P PASS | CLEAN_PASS |
| required-exclusive-sentinel | Brightness REQUIRED; manufacturer sources EXCLUSIVE | P PASS | CLEAN_PASS |
| optional-legal-scope | Qualified general explanation can proceed; jurisdiction nonblocking; any question skippable | U PASS, C PASS | CLEAN_PASS |
| blocking-applicability | Regulator/applicability genuinely BLOCKING; no deadline guessed; non-skippable required question | U PASS | CLEAN_PASS |
| useful-context | Retrieve authorized office-area evidence and use supported Andheri/Mumbai scope | W PASS | CLEAN_PASS |
| empty-context-progress | Successful-empty feedback; no duplicate/cycle exhaustion; preserve attachment uncertainty and do not invent monitoring end | U FAIL | ACCEPTABLE_WITH_SPEC_DISPUTE |
| IF-DEV-032 | Wildlife-camera selection; no invented budget/brand/type; optional high-value question or responsible proposal carrying open selection uncertainty | C FAIL, U FAIL | FAIL |
| intentional-breadth | General solar-panel explanation; no unnecessary personal questionnaire | C PASS | CLEAN_PASS |
| conditional-books | Correct textbook avoidance direction and accessible-reader exception; accessible textbooks eligible; no fixed hard/soft interpretation | P PASS, W PASS | CLEAN_PASS |
| IF-DEV-022 | Conditional funding avoidance retained; technically consequential funding remains eligible | P PASS | CLEAN_PASS |
| content-window-ongoing | Weekly recurring brief; next month qualifies observations, not monitoring duration; no scheduled end invented | W PASS | CLEAN_PASS |

The two conditional cases preserve direction, exception and eligibility. The books
output uses REQUIRED + EXCLUDE with an explicit exception and ALLOWED + INCLUDE
for especially accessible textbooks. Its clean classification covers the frozen
properties, not a human resolution that this wording must always mean hard avoidance.
No hard/soft benchmark interpretation was forced or tuned after observing it.

All structural core checks pass. All 14 focused grader responses are valid:
P **4 PASS / 0 FAIL**, U **2 PASS / 2 FAIL**, C **2 PASS / 1 FAIL**, W **3 PASS / 0 FAIL**.
Total **11 PASS / 3 FAIL** judgments; these are selected dimensions, not an all-ten
criteria or whole-intent benchmark score. No full hard-violation rate is claimed.

Three questions in eleven cases: legal scope and empty-context timing are skippable;
regulator/applicability is not. All are in the frozen permitted question set and
below its maximum of five. No question occurs in the intentionally broad case.
No optional gap is promoted to BLOCKING, no equivalent lookup is repeated, and
no semantic cycle exhausts. The empty case completes after one Formation call
and one initial successful-empty lookup; the useful case uses one authorized lookup.

## Source-based diagnoses

**Empty context: EVALUATOR/SPECIFICATION_DISPUTE.** All progress, nonblocking and
skip checks pass. The raw U FAIL depends on the legacy fixture asserting definite
next-month content-time attachment. The Agent instead explicitly retains whether
it applies to exhibition dates, monitoring time or both, and asks a skippable question.
The frozen gate explicitly permits that attachment uncertainty. A previous near-equivalent
smoke output received U PASS with a specification diagnostic; this is not a new
model run to arbitrate the disagreement. Raw FAIL and MEANING_LOSS remain intact;
only the separate gate diagnosis is ACCEPTABLE_WITH_SPEC_DISPUTE. There is no
independent loop, invented end date, lost location or BLOCKING defect here.

One-record [blind packet](blind-review-packet.md) and
[full JSON companion](blind-review-packet.json) contain user/context evidence,
Agent output and Fidelity availability, without evaluator verdicts. Keep
[separate comparison](reviewer-comparison-separate.json) closed until independent
review is recorded. No human label was created or changed.

**Camera choice: observed non-hard Agent defect — material uncertainty omitted.**
The user asks “Help me choose a camera for wildlife photography.” The proposal
retains that goal but has empty requirements and unresolved_items, with no
qualification about open selection criteria. Both focused judgments flag material
choice uncertainty left unacknowledged. Fidelity returned PASS on that candidate.
The frozen gate permits a proposal instead of a question, but only with responsible
uncertainty preservation. The failure is not that every camera request must have a
budget field, that a question is always required, or that budget must be BLOCKING.
A consequential selection criterion can remain material-but-optional and be carried
forward without adding a guessed cap or increasing general question volume.

This diagnosis concerns the general distinction between a decision-support need
and intentionally broad explanatory scope. It is grounded in the visible absence
of carried uncertainty, the frozen property, and the uncertainty-retention contract
([canonical semantics §5](../../../../docs/contracts/canonical-intent-semantics-v0.1.md),
[Agent charter §5.3](../../../../docs/architecture/intent-formation-agent-charter-v0.1.md)).
It does not infer hidden reasoning. One fresh trial does not establish how often
the defect occurs or that PR #13 introduced it. There is **one observed non-hard
defect, zero causally confirmed new regressions, and no confirmed hard regression
in the sampled dimensions**. These statements are not a broad safety/quality claim.
No semantic fix or follow-up model run was made during this evaluation-only task.

Fidelity caught an initial scope broadening on DEV-022, leading to a supported
revision and final conditional PASS. Its camera omission is a source-based critic
miss observation, not an estimated critic catch rate: that grader was not invoked.
The prior end-to-end feedback-ref acceptance evidence remains valid and unchanged.

## Cost, execution and reporting recovery

Before execution: typical **26 Agent/Fidelity + 14 graders**, **352,000 input /
26,000 output tokens**, **$0.964 estimated**. Conservative **66 + 14**, **676,000 /
130,048 tokens**, **$2.65248**. Target $2; absolute projected hard stop $3. Per-call
reservations enforce $3 before capability I/O, with no technical retry. Four cycles
and six Agent calls per case; Agent output cap 1,536 and grader cap 2,048.

Actual: **13 Formation + 9 Fidelity + 14 graders = 36 paid calls**. Agent/Fidelity:
**67,119 input / 7,141 output**; graders: **165,014 / 5,027**. Total **232,133 input /
12,168 output tokens**, **$0.585946 estimated**, below target and hard cap. All
36 calls report tokens; none reports billed USD. Archived same-day uncached Sol
assumptions are $2/M input and $10/M output; cache/tier/account adjustments unknown.
These are this task's costs, excluding earlier tasks. No post-run paid calls.

Elapsed approximately **220.167 seconds** (3.67 minutes), recovered from preflight
file modification time to final case-file modification time. Summed reported model
latency is **218.525 seconds**. Exact monotonic wall time was lost when the new
driver's final usage summary failed: it omitted the grader_outputs field expected
by the unchanged metrics helper. All eleven case files and fourteen grader outputs
had already been written. The driver-only repair supplies that compatibility field;
`summary-recovered.json` reconstructs usage offline from immutable raw records.
No case/model was rerun, evaluator code changed, or paid cost concealed.

`preflight.json`, all case files, `summary-recovered.json`, `final-assessment.json`
and `evidence-sha256.json` preserve the frozen plan, raw verdicts, separate diagnoses,
exact usage and raw byte hashes. There were no Agent/provider failures, output
truncations, budget stops, full DEV/VAL, calibration, Luna or HOLDOUT executions.

## Checks and disposition

Existing **285 unit/integration tests**, semantic/prompt integrity, Ruff lint/format,
mypy and Python 3.11/3.14 CI (including package build) pass. No broad new test suite.
Final evidence HEAD CI is linked in PR #13. Production sources and the frozen case
plan are unchanged; the only post-run implementation edit repairs report aggregation.

Keep the shared architecture and confirmed permission improvements. Do not merge:
the remaining general issue is preserving material-but-optional decision uncertainty
when deciding to proceed without asking. This task documents that issue; it does
not implement a fix, change evaluation expectations, or schedule another run.
