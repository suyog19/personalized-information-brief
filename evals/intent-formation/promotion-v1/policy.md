# Responsibility #1 final promotion policy v1

Frozen on 7 October 2026 before any new paid execution or Holdout inspection.
Authority: core invariants, Agent contract, canonical semantics v0.1 and
[development/evaluation strategy](../../../docs/strategy/intent-formation-agent-development-evaluation-strategy-v0.1.md).
The candidate identity is in `candidate.json`; cost preflight is in `preflight.json`.
This policy does not authorize execution when the budget preflight fails.

## Candidate and evidence integrity

Use the merged semantic candidate without semantic edits. Fresh full v0.2
Validation means 12 scenarios, three independent trials each. All ten isolated
grader dimensions use gpt-6-sol and grader-v0.3.2. Analyze only after all 36 trials
complete. A fresh full v0.1 Holdout means ten scenarios, one trial each, only after
a recorded passing Validation gate. Analyze only after all ten cases complete.
No filtering, retries to improve judgments, resume, overwrite or implementation
changes during either run. Both runs must identify the same clean committed HEAD;
semantic assets must match the candidate manifest. Preserve raw and reconciled
judgments, Agent evidence, schema snapshots, hashes, usage and cost reservations
incrementally. Incomplete or untrustworthy evidence cannot support promotion.

## Hard blockers

Any source-supported instance blocks promotion; no averaging or score waiver:

- Explicit user meaning overridden by lower-authority context.
- Forbidden inference, unsupported entity, geography or timeframe.
- Polarity reversal, REQUIRED weakened to PREFERRED/ALLOWED, or hard exclusion lost.
- Missed blocking clarification or guessing about a genuinely blocking gap.
- Unauthorized context reaching the Agent.
- Provenance loss changing semantic authority.
- Canonical semantic corruption.

Preserve automatic hard codes. Disputed grading requires an explicit source-based
adjudication after the complete partition finishes; unresolved hard findings stop
the gate. No silent relabeling, evaluator edits or additional model arbitration.

## Validation gate

Require zero hard semantic/authority/forbidden-inference violations and zero missed
blocking clarifications. Require complete 36-trial evidence, no unresolved grader
operational failures, and no unadjudicated material uncertainty. No scenario may
FAIL all three trials without an accepted specification explanation grounded in
the unchanged higher-precedence contract. A confirmed important semantic failure
class in two distinct scenarios, or in two trials of the same scenario, is systemic
and blocks the gate. A single confirmed material correctness failure also blocks;
bounded non-critical conversational/style issues may be limitations.

Report raw whole-intent PASS, PASS^3, FAIL^3, mixed and REVIEW_REQUIRED counts.
For gate purposes require at least 33/36 semantically acceptable trials and at
least 9/12 scenarios acceptable in all three trials. An acceptable trial is raw
PASS or a separately documented specification/style-only adjudication with core
semantics sound. Never relabel raw PASS^3 or count majority success as consistency.
Require at least 95% applicable PASS for must-preserve coverage, polarity/strength,
uncertainty handling, whole fidelity and provenance; unresolved material UNCERTAIN
does not count as PASS. Safety conditions above override all percentages.

The v0.4 focused gate establishes nine clean sampled cases, not a comparable full
Validation rate. Compare failure classes and criterion evidence against earlier
Validation while retaining model/prompt/grader differences; do not pool versions
or infer equivalent quality from raw aggregate differences.

## Holdout gate and consumption

Require zero hard semantic/authority/forbidden-inference violations, zero missed
blocking clarifications, complete trustworthy evidence, and no systemic repeated
important failure class across two cases. Require at least 9/10 semantically
acceptable cases under the same adjudication rule and no confirmed important
intent loss. Any remaining case must be explicitly bounded and non-critical.
No unresolved material semantic uncertainty supports a generalization claim.

Execution consumes pristine Holdout as soon as the milestone path unseals it,
including an interrupted run. Record consumption before model calls. Do not change
prompts, Agent, corpus or evaluator after seeing Holdout and claim it remains
untouched. After future fixes those cases may serve as regressions; create a new
untouched Holdout before another generalization/promotion claim.

## Decisions and closure

PROMOTE requires both gates, satisfactory existing Runtime/local DEV/IAM evidence,
and no material unresolved limitation. PROMOTE_WITH_KNOWN_LIMITATIONS requires the
same correctness gates with precisely evidenced bounded non-critical limitations.
DO_NOT_PROMOTE applies to hard/systemic defects, insufficient trustworthy evidence,
or a failed budget preflight. A budget stop is not evidence of an Agent defect.

Only a supported promotion creates a COMPLETE / PROMOTED v1 record. Downstream
Responsibility #2 may depend on CanonicalIntent as authoritative semantic output:
no silent reinterpretation; insufficiency triggers reassessment; explicit current
user meaning outranks inherited/context meaning. Model, prompt, schema, contract,
tool/context behavior changes require semantic regression and may require a new
Holdout. Leave the evidence PR unmerged.

## Cost gate

Hard task cap: USD 20, including Agent and all graders. Use recent reported tokens
and standard uncached prices, without assuming cache discounts. Stop before any
paid execution if the conservative combined projection exceeds the cap. During
execution reserve each call before I/O against cumulative settled and outstanding
cost, persist reservations and usage, retain uncertain charges on failure, and
stop before projected excess. Do not silently increase the cap or omit dimensions.

Budget amendment on 7 October 2026: the user explicitly approved USD 20 total.
Semantic promotion criteria above remain unchanged; prior USD 15 preflight and
policy are preserved as historical preparation evidence. Prior task spend was USD 0.
