# Evaluation guidance v0.2

This versioned addendum refines rubric-v0.1. The frozen rubric, corpus, result
schema and historical evidence remain unchanged. Core invariants and the Agent
contract take precedence. This changes evaluator expectations, not Agent ownership.
Result schema v0.1 remains structurally sufficient; rubric_version=v0.1 identifies
its base, grader-v0.2 and the combined rubric hash identify this addendum.

## Uncertainty and clarification

Classify the uncertainty before grading: semantic/logical contradiction, external
feasibility, optional preference, proximity/context resolution, policy uncertainty,
or intentional breadth. Then assess its impact on responsible Intent Formation:
BLOCKING, MATERIAL_BUT_OPTIONAL, or SAFE_TO_PRESERVE. Missing fields are not gaps.

Semantic contradiction concerns inconsistent meaning in the same scope: requiring
and excluding the same event, or requiring a quantity both above and below the
same bound. Preserve the conflict and seek resolution rather than choose a side.
Compatible requirements can have zero fulfilment matches: a requested service
with a tight price ceiling does not become logically contradictory because current
providers might charge more. Preserve both constraints. Availability and practical
feasibility belong downstream. A nonblocking tradeoff question may be useful, but
lack of results alone cannot justify forced relaxation or a blocking question.

Ask whether resolving uncertainty materially improves Intent Formation itself:
changes the information need, consequential decision criteria, or responsible
scope; prevents irresponsible downstream interpretation. Consider user authority,
explicit exploratory wording, preservation alternatives and interruption cost.
A broad decision-support request can justify one high-value question about a
consequential selection criterion. Do not equate OPTIONAL_HIGH_VALUE with automatic
acceptability of doing nothing. Failure to acknowledge a material open criterion
may fail uncertainty/decision without corrupting whole meaning. Conversely, do
not impose a questionnaire, require every possible preference, or interrupt
intentional broad monitoring merely because details could improve later results.
The contract's optional uncertainty rule concerns non-material metadata, not a
blanket ban on its section 7.1 material-value clarification principle.

## Confirmation and context

An explicit recurring/delivery request is understandable without a second semantic
confirmation. Only an externally supplied applicable deterministic policy can
require consequence confirmation. The evaluator checks that policy; it never
creates one from recurrence/delivery alone. A frozen expected wait premised on
an absent rule is specification uncertainty, not evidence of Agent failure.

Context resolves only to its supported level. City context supports city-level
scope; it does not identify a home neighborhood or precise proximity. For a
city-wide information need this can be sufficient. For a proximity-sensitive need,
residual ambiguity may block responsible scope, be material but optional, or be
safe to preserve explicitly for downstream resolution. A bounded local-area
question can be defensible; a proposal preserving city and unresolved proximity
can also be defensible. Neither path is universally required without more evidence.

## Structured meaning and review consistency

Whole fidelity includes structured strengths, polarity, scope and lifecycle.
Correct prose does not cancel a contradictory structured field. Eligibility is
not required inclusion, preference is not a hard gate, and inclusion is not
exclusivity. Qualified material semantic failures remain failures.

Ten isolated model calls remain independent. After validation, reconciliation may
classify a review miss using a qualified material failure with a non-specification
finding, an exact link to the reviewed candidate, and a PASS review with no findings
or unresolved material items. Exact final-candidate equality is sufficient to link
final-output defects, including omissions; a candidate JSON Pointer can also link
a defect to a review directly. Revision number alone is insufficient. Differing
candidates, detected findings, corrected defects, missing review or specification
uncertainty cannot become deterministic misses. Preserve raw outputs and separately
persist reconciled outputs and audit notes. Do not infer a catch for clean reviews.
A candidate-linked hard structured defect also overrides a contradictory whole
fidelity PASS; unrelated PASS/FAIL dimensions are not inherently disagreement.

## Whole result

FAIL: confident material semantic failure, hard violation, or a valid deterministic
requirement violated. These override unresolved uncertainty elsewhere.
REVIEW_REQUIRED: material UNCERTAIN, evidenced specification/policy issue, or
unresolved qualified disagreement; require whole fidelity PASS to award PASS.
PASS: no material failure or unresolved uncertainty and whole fidelity PASS.

A specification issue can defer only expectation-derived TERMINAL_CLASS and
CLARIFICATION_EXPECTATION checks. Keep those original check verdicts visible;
record why they did not establish an Agent failure. Other deterministic failures
and hard violations always retain effect. An uncertainty-only mismatch in those
two dependent checks also requires review unless another confident defect exists.
Do not use review status to hide ordinary semantic failures.

## Frozen corpus disposition

No corpus v0.2 is created in this PR. This calibration measures new graders on the
same frozen v0.1 scenarios and Agent outputs against unchanged human labels.
The following rows are explicitly unsuitable as confident single-outcome tuning
oracles until their expectation contracts are revised in a separately versioned
corpus; none of their expectations or historical results are silently rewritten:

- IF-DEV-021: practical feasibility is not logical contradiction. Its required wait
  is over-specified. Preserve both requirements; nonblocking clarification or
  preserved feasibility uncertainty needs multiple accepted outcomes.
- IF-DEV-033: the expected wait lacks an actual applicable confirmation policy.
  A future scenario must supply one if it tests confirmation, or permit a proposal.
- IF-DEV-024: city context alone does not settle proximity to home. Its prohibition
  on local clarification is over-specified. Future expectations must accept an
  evidenced question or safely preserved uncertainty, or provide sufficient local
  context/a downstream deferral rule.

The current single-terminal corpus format cannot faithfully encode those accepted
alternatives. Keeping these cases under specification review preserves the human
calibration target without pretending that the human REVIEW_REQUIRED labels are
new PASS labels. This is an explicit deferral of corpus contract redesign, not a
claim that the old expectations were correct. No unrelated row is changed.

## Evidence and acceptance

Regrade exactly the fixed 12 Development records; make no new Agent calls. Use
real model calls, immutable source hashes, a clean implementation HEAD, original
subject metadata and new grader version. Human labels enter only subsequent
comparison, never grader input. Report raw/reconciled changes, agreement by
criterion and whole result, remaining disagreements and operational errors.
Keep human_calibrated=false pending explicit human acceptance. This small reused
sample is calibration evidence, not Validation/generalization or product accuracy.
Full Development and Validation remain deferred as explicitly requested.
