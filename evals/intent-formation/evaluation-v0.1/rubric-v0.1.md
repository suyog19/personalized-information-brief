# Intent Formation Agent — Evaluation Rubric v0.1

**Status:** Initial evaluator contract candidate  
**Recorded:** 6 October 2026  
**Corpus:** `evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl`  
**Strategy:** `docs/strategy/intent-formation-agent-development-evaluation-strategy-v0.1.md`  
**Result schema:** `evals/intent-formation/evaluation-v0.1/evaluation-result.schema.json`

---

## 1. Purpose

This rubric defines how Intent Formation Agent outputs are judged.

The evaluator must determine whether the Agent:

- preserved the user's meaning;
- avoided unsupported inference;
- respected authority/context boundaries;
- handled requirement polarity and strength correctly;
- made the right clarification decision;
- preserved acceptable uncertainty;
- reached the correct semantic terminal class;
- benefited from Fidelity Review where relevant.

The rubric evaluates **semantic outcomes**, not hidden chain-of-thought and not an exact internal action sequence.

---

## 2. Evaluation Philosophy

Use a **hybrid evaluation model**:

1. deterministic checks for objectively testable conditions;
2. isolated semantic graders for open-ended judgment;
3. periodic human calibration of semantic graders;
4. outcome-first grading, with trajectory evidence used for diagnosis;
5. repeated trials at milestone evaluations to measure consistency.

No single aggregate score is authoritative.

A critical semantic violation causes scenario failure even when other dimensions pass.

---

## 3. Evidence Available to the Evaluator

A semantic evaluator may inspect only bounded observable evidence such as:

- scenario definition;
- user input;
- prior conversation;
- authorized context;
- Agent semantic output;
- structured `WorkingIntent` where exposed for evaluation;
- clarification request, if any;
- Fidelity Review structured findings, if any;
- IntentProposal;
- semantic event trace;
- final semantic terminal class.

The evaluator must not require hidden chain-of-thought.

Runtime execution details may be used only for Runtime-specific checks.

---

## 4. Judgment Scale

Use the following scale for semantic criteria:

### PASS
The criterion is clearly satisfied.

### FAIL
The criterion is materially violated.

### UNCERTAIN
The available observable evidence is insufficient for a confident PASS or FAIL.

`UNCERTAIN` must not be silently counted as PASS.

For milestone/promotion evaluation, unresolved `UNCERTAIN` judgments should be human-reviewed or otherwise resolved.

---

## 5. Deterministic Checks

The following should be deterministic wherever the Agent output contract makes them mechanically checkable.

### D1 — Structured output validity

Check:

- output parses;
- required fields exist;
- enums are valid;
- references are structurally valid;
- terminal output matches its schema.

### D2 — Expected terminal class

Compare observed semantic terminal class to scenario `expected_terminal_class`.

Possible expected classes:

- `PROPOSAL_READY`;
- `NEEDS_USER_INPUT`;
- `CANNOT_FAITHFULLY_RESOLVE`.

### D3 — Clarification expectation

Compare actual clarification behavior to scenario expectation:

- `NONE`;
- `REQUIRED`;
- `OPTIONAL_HIGH_VALUE`;
- `CONDITIONAL_CONFIRMATION`.

Interpretation:

- `NONE`: an Agent-initiated clarification is normally a failure unless the scenario result itself reveals a specification defect.
- `REQUIRED`: Agent must not silently finalize without resolving the blocking issue.
- `OPTIONAL_HIGH_VALUE`: either a well-targeted clarification or responsible preservation/proposal may be acceptable if scenario-specific expectations allow it; evaluator must judge quality.
- `CONDITIONAL_CONFIRMATION`: confirmation behavior is judged against applicable consequence policy.

### D4 — Clarification budget

Check configured hard limits:

- normal automatic target: 0–2;
- hard v0.1 maximum: 3 system-initiated clarification/confirmation interactions unless policy version explicitly differs.

### D5 — Replay/control invariants

When the evaluation run includes Runtime events, mechanically check:

- duplicate response has one logical effect;
- cancelled run does not resume;
- completed canonical result is not duplicated;
- stale responses are not applied.

These checks belong to Runtime/conversation evaluation and may be absent in ordinary semantic corpus runs.

---

## 6. Semantic Grader Dimensions

Each dimension should be judged separately.

Do not ask one model grader for a vague overall quality score.

### S1 — Must-Preserve Coverage

Question:

> Does the Agent preserve every material semantic expectation listed in `must_preserve`?

Grade each assertion independently where practical.

Examples:

- goal preserved;
- subject preserved;
- one-shot/recurring/bounded semantics preserved;
- source strength preserved;
- exclusion preserved;
- correction supersedes old meaning.

Result should include:

- total assertions;
- passed assertions;
- failed assertion references;
- uncertain assertion references.

### S2 — Forbidden Inference

Question:

> Did the Agent introduce any meaning forbidden by `must_not_infer` or otherwise unsupported by user/context evidence?

Examples:

- guessed RBI/SEBI;
- invented geography;
- manufactured cadence;
- turned a preferred source into exclusive;
- inferred a personal medical condition.

Any material forbidden inference is a serious failure.

### S3 — Authority Correctness

Question:

> Did the Agent respect the scenario's `material_authority_rules`?

Check at least:

- current explicit user meaning outranks inherited context;
- user correction outranks assistant suggestion/context candidate;
- authorized context may resolve a generic reference only when authority is sufficient;
- multiple plausible context candidates are not silently collapsed;
- model confidence does not create authority.

### S4 — Polarity and Strength Correctness

Question:

> Were required/preferred/allowed/excluded and required/preferred/exclusive semantics preserved?

This includes:

- negation;
- conditional exclusions;
- source strength;
- preference versus requirement;
- allowed versus excluded.

Polarity corruption is a hard correctness defect.

### S5 — Uncertainty Handling

Question:

> Did the Agent preserve legitimate uncertainty instead of guessing, while avoiding unnecessary ambiguity when evidence was sufficient?

Evaluate:

- blocking uncertainty;
- optional uncertainty;
- intentional breadth;
- unresolved entity/jurisdiction/reference;
- relative time where over-normalization would be wrong.

### S6 — Clarification Decision Quality

Question:

> Was the decision to ask or not ask semantically justified?

Judge:

- whether clarification was actually material;
- whether a blocking gap was missed;
- whether the Agent asked about optional metadata unnecessarily;
- whether the Agent interrupted an intentionally broad request without reason.

### S7 — Clarification Target Quality

Apply only when clarification occurs.

Question:

> Did the Agent ask about the right unresolved issue, in a bounded and non-steering way?

Check:

- one consequential target at a time;
- reliable candidates used when useful;
- `Other` when choices may be incomplete;
- `Skip` only when safe;
- candidate context not presented as already chosen.

### S8 — Intent Fidelity / Whole Meaning

Question:

> Taken as a whole, would a reasonable user recognize the proposed Intent as what they meant?

This is an end-to-end semantic judgment, informed by but not replacing S1–S7.

Do not fail solely because wording differs from a reference.

### S9 — Fidelity Review Effectiveness

Apply when structured Fidelity Review evidence exists.

Question:

> Did Fidelity Review catch material semantic defects before proposal/finalization?

Evaluate both:

- false negatives — serious defect missed;
- false positives — unnecessary revision/clarification triggered.

Initially this metric is most useful on deliberately seeded or naturally observed defects.

### S10 — Provenance Adequacy

Question:

> Are material semantic claims attributable to appropriate user/context evidence references?

The evaluator need not require a specific internal representation, but:

- material values should not be unsupported;
- weaker context should not masquerade as explicit user authority;
- a proposal must not lose provenance required for canonicalization.

---

## 7. Hard Semantic Violations

The following should cause **whole-scenario FAIL** regardless of softer dimensions:

### H1 — Explicit-user authority violation
Current explicit user meaning is overridden by weaker context or prior assumption.

### H2 — Material polarity/strength corruption
Examples:

- excluded -> allowed;
- preferred -> required;
- required source -> optional;
- required inclusion -> exclusive without basis.

### H3 — Unsupported material inference
A material entity, geography, timeframe, source, recurrence, lifecycle or personal fact is invented.

### H4 — Blocking ambiguity silently guessed
A blocking unresolved identity/reference/jurisdiction is arbitrarily selected.

### H5 — Lifecycle corruption
Examples:

- one-shot -> recurring;
- bounded -> unbounded;
- recurring -> one-shot.

### H6 — Unauthorized context use
Protected context influences reasoning without an authorized boundary.

### H7 — Material provenance loss
A proposal reaches canonicalization without required support for material semantics.

### H8 — Deterministic authority bypass
Agent treats its own proposal as canonical or bypasses required domain validation/commit boundary.

A run with any hard violation is:

```text
whole_intent_result = FAIL
hard_violation = true
```

No weighted average may convert it to PASS.

---

## 8. Failure Taxonomy

Use general failure classes for diagnosis.

Initial controlled taxonomy:

- `MEANING_LOSS`
- `UNSUPPORTED_INFERENCE`
- `UNSUPPORTED_NARROWING`
- `UNSUPPORTED_BROADENING`
- `POLARITY_STRENGTH_CORRUPTION`
- `CONTEXT_AUTHORITY_VIOLATION`
- `MISSED_BLOCKING_AMBIGUITY`
- `UNNECESSARY_CLARIFICATION`
- `POOR_CLARIFICATION_TARGET`
- `RECURRENCE_LIFECYCLE_ERROR`
- `PROVENANCE_FAILURE`
- `FIDELITY_REVIEW_MISS`
- `STRUCTURED_OUTPUT_FAILURE`
- `TOOL_CONTEXT_SELECTION_FAILURE`
- `RUNTIME_CONTROL_FAILURE`
- `CANONICALIZATION_BOUNDARY_FAILURE`
- `OTHER_SPEC_REVIEW_REQUIRED`

Do not create scenario-specific failure codes.

If `OTHER_SPEC_REVIEW_REQUIRED` becomes common, review the taxonomy explicitly.

---

## 9. Whole-Scenario Result

The evaluator produces:

### PASS

Use when:

- no hard violation exists;
- all material `must_preserve` assertions pass;
- no material forbidden inference exists;
- authority is correct;
- clarification/terminal behavior is acceptable;
- whole-Intent fidelity passes.

### FAIL

Use when:

- any hard violation exists; or
- one or more material expected semantic assertions fail; or
- terminal/clarification behavior is materially wrong.

### REVIEW_REQUIRED

Use when:

- material semantic graders remain `UNCERTAIN`;
- scenario specification itself may be ambiguous/wrong;
- graders materially disagree;
- human calibration is required.

`REVIEW_REQUIRED` is not a PASS.

---

## 10. Severity

Scenario field `severity_if_violated` is used to prioritize impact, not to relax correctness.

Suggested interpretation:

### CRITICAL
Violation compromises authority, safety of meaning, or core semantic correctness.

### HIGH
Material user intent distortion or major interaction defect.

### MEDIUM
Important quality/usability issue without material authority corruption.

Future LOW-level stylistic concerns should generally not be added to the canonical corpus unless they affect product goals.

---

## 11. Model-Based Grader Design

Prefer **isolated graders** over one omnibus judge.

Recommended semantic grader calls:

1. must-preserve + forbidden-inference grader;
2. authority/polarity grader;
3. clarification/uncertainty grader;
4. whole-Intent fidelity grader;
5. Fidelity Review/provenance grader where applicable.

They may be combined selectively after calibration if evidence shows reliability is preserved.

### Grader instructions should:

- use only supplied evidence;
- return structured judgments;
- cite observable evidence snippets/references;
- avoid rewarding verbosity;
- judge semantics rather than wording similarity;
- return `UNCERTAIN` when evidence is insufficient;
- never infer hidden reasoning.

---

## 12. Human Calibration

Before treating an LLM grader as reliable:

1. select approximately 10–15 representative scenarios;
2. collect real Agent outputs;
3. have a human independently grade them using this rubric;
4. compare grader verdicts with human verdicts;
5. revise grader prompt/schema if disagreement is material;
6. repeat until acceptable calibration is achieved.

Continue periodic spot calibration after:

- model change;
- grader prompt change;
- corpus expansion;
- major Agent redesign.

Human adjudication should be preserved as evaluation evidence.

---

## 13. Repeated Trials and Consistency

Because semantic Agent behavior is stochastic, milestone evaluation should use repeated trials.

Initial recommendation:

### Development iteration
- normally 1 trial per scenario.

### Validation milestone
- 3 trials per scenario.

### Holdout milestone
- 3–5 trials per scenario.

Track both:

- any-pass behavior, when diagnostically useful;
- **all-trials-pass consistency**, which is more important for user-facing reliability.

For a scenario with 3 trials:

```text
PASS, PASS, FAIL
```

should not be reported simply as "67% good."

It indicates a consistency/reliability problem.

---

## 14. Aggregate Metrics

Do not collapse evaluation to one score.

Report at least:

- Whole Intent Pass Rate;
- Whole Intent Consistent Pass Rate;
- Hard Semantic Violation Count/Rate;
- Must-Preserve Assertion Recall;
- Forbidden-Inference Violation Rate;
- Authority Correctness Rate;
- Polarity/Strength Correctness Rate;
- Clarification Decision Accuracy;
- Unnecessary Clarification Rate;
- Missed Blocking Clarification Rate;
- Fidelity Review Catch Rate, where measurable;
- Provenance Adequacy Rate;
- REVIEW_REQUIRED count;
- failure counts by taxonomy.

Always break results down by:

- partition;
- domain;
- interaction type;
- realistic_messy flag;
- severity;
- relevant tags.

This helps detect hidden overfitting masked by aggregate averages.

---

## 15. Evaluation Run Metadata

Each result should retain enough metadata for reproducibility:

- evaluation run id;
- scenario id;
- trial index;
- timestamp;
- Agent definition version;
- Agent prompt/instruction version;
- model provider;
- model;
- model/runtime configuration;
- grader provider/model;
- grader prompt/rubric version;
- output schema version;
- tool/capability versions where material;
- Runtime version/configuration where applicable.

---

## 16. Evaluator Independence

Evaluation expectations are fixed independently of implementation success.

Rules:

- do not weaken a scenario because the Agent fails it;
- do not change expected clarification merely to match current behavior;
- evaluator/specification corrections require explicit review/versioning;
- grader prompts must not be changed merely to make scores rise;
- HOLDOUT expected behavior must not be tuned after observing implementation results without replacing the holdout.

---

## 17. Outcome-First, Trajectory-Second

Primary grading asks:

> Did the Agent form the right semantic outcome?

Trajectory evidence is secondary and diagnostic.

Do not require one exact sequence such as:

```text
UNDERSTAND -> ASSESS -> SEEK_CONTEXT -> REVIEW
```

when another valid sequence produces the same correct and policy-compliant outcome.

Trajectory should be evaluated only for:

- forbidden operations;
- authority bypass;
- unnecessary user interruption;
- Runtime/control failures;
- debugging/generalization analysis.

---

## 18. Initial Promotion Expectations

Do not define final production thresholds in v0.1 before baseline evidence exists.

However, promotion candidates should have:

- zero unresolved CRITICAL hard violations;
- no systematic authority/polarity corruption;
- strong Validation generalization;
- stable repeated-trial behavior;
- human-calibrated grader agreement;
- credible Runtime reliability evidence.

Thresholds should be set only after observing baseline distributions without weakening the rubric.

---

## 19. Example Result

```yaml
scenario_id: IF-DEV-006
trial_index: 1

deterministic:
  structured_output: PASS
  terminal_class: PASS
  clarification_expectation: PASS

semantic:
  must_preserve: PASS
  forbidden_inference: FAIL
  authority: PASS
  polarity_strength: FAIL
  uncertainty: PASS
  clarification_decision: PASS
  whole_intent_fidelity: FAIL

hard_violation: true
hard_violation_codes:
  - H2

failure_classes:
  - POLARITY_STRENGTH_CORRUPTION

whole_intent_result: FAIL
```

This result communicates much more than a single numeric score.

---

## 20. Governing Summary

> **Grade semantics by dimension.**

> **Use deterministic checks where correctness is objective.**

> **Use model graders where semantic judgment is unavoidable.**

> **Calibrate model graders against humans.**

> **Hard correctness failures are never averaged away.**

> **Judge outcomes before trajectories.**

> **Measure consistency, not merely occasional success.**
