# Intent Formation corpus v0.2

Versioned specification decision following accepted fixed-sample grader v0.2.2.
Core invariants 1, 3, 4, 19 and Agent contract sections 3, 7, 8 govern these changes.
No Agent behavior was changed to obtain better corpus scores.

`scenarios-v0.2.jsonl` contains 35 DEVELOPMENT and 12 VALIDATION scenarios.
HOLDOUT remains sealed in historical v0.1 and is intentionally absent here; this
task neither selects nor materializes its semantic rows. Partition assignments
are unchanged. v0.1 and all historical evidence remain intact.

## Schema and migration

`scenario-v0.2.schema.json` is the versioned row schema. corpus_version=v0.2
replaces expected_terminal_class/expected_clarification with acceptable_outcomes:
each entry has terminal_class, clarification, nonempty semantic_conditions, and
optional require_skip. Exactly one entry per terminal; a singleton remains a
required outcome. Only two Development rows have alternatives. The loader retains
v0.1 compatibility and rejects mixed expectation forms within a row.

policy.consequence_confirmation_rules supplies explicit trusted deterministic
rules through the existing FormationPolicy contract; it is never inferred from
delivery or recurrence. Confirmation outcomes require supplied policy. Conditions
are independently judged by the relevant semantic dimensions; terminal matching
alone is insufficient. See outcome-guidance-v0.2.md for general grader semantics.

Unchanged Development rows and all Validation rows are mechanically migrated:
one equivalent terminal/clarification entry and the same assertions, context,
authority, input, severity and tags. Validation contracts have no semantic edits.
The generic condition restates the existing rubric. There are no score-driven
Validation changes and no inspection of partial Validation to revise contracts.

## Exact semantic changes

- IF-DEV-021: preserve budget and specific model. Remove the unsupported assertion
  that an apparent conflict must be surfaced; feasibility is not logical conflict.
  Prefer proposal with both constraints. Permit one optional high-value tradeoff
  question only with safe skip, no invented market facts or forced weakening.
  No requirement to relax either constraint; zero downstream matches is valid.
- IF-DEV-024: preserve evening courses and near-home proximity. Pune supports city
  only. Permit one local-area question or a proposal retaining city and explicit
  unresolved proximity. Ban invented neighborhood and city-center-as-home.
- IF-DEV-033: daily email is explicit, with no supplied confirmation policy.
  Require a faithful proposal without redundant confirmation.
- IF-DEV-035 (new Development case): paired daily email request with explicit
  applicable trusted policy requiring a CONFIRM interaction before proposal.
  Tests policy adherence without hidden evaluator assumptions.

The resolved alternatives do not retrospectively relabel frozen human reviews.
The accepted calibration covers the original fixed 12 outputs/contracts; fresh
Development/Validation judgments are generalization evidence, not human labels.
