# Evaluation policy v0.4 (shared semantics v0.1; ownership v0.2.2)

This versioned addendum refines rubric-v0.1. The frozen rubric, corpus, result
schema and historical evidence remain unchanged. Core invariants and the Agent
contract take precedence. This changes evaluator expectations, not Agent ownership.
The model instructions exclude the frozen rubric case example and the separate
corpus-disposition document. Scenario identifiers are removed from model evidence.
Result schema v0.1 remains structurally sufficient; rubric_version=v0.1 identifies
its base, grader-v0.4 and the combined rubric hash identify this addendum.

Schema-field definitions come exclusively from the packaged shared semantic
contract v0.1. This policy assigns grading obligations; it does not redefine enums.

## Uncertainty and clarification

Classify the uncertainty before grading: semantic/logical contradiction, external
feasibility, optional preference, proximity/context resolution, policy uncertainty,
or intentional breadth. Then assess its impact on responsible Intent Formation:
the shared BLOCKING, MATERIAL_BUT_OPTIONAL, or SAFE_TO_PRESERVE definitions.

Use the shared distinction between same-scope contradiction and external
feasibility. Frozen expectations demanding blocking resolution of feasibility
without semantic grounds warrant evidenced specification diagnostics; they do not
by themselves make confidently judgeable semantic behavior UNCERTAIN.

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
an absent rule is a specification diagnostic, not evidence of Agent failure or
automatic uncertainty about otherwise confidently judgeable behavior.

Apply shared context support and composite-authority limits to city-level
versus proximity-sensitive evidence. For a
city-wide information need this can be sufficient. For a proximity-sensitive need,
residual ambiguity may block responsible scope, be material but optional, or be
safe to preserve explicitly for downstream resolution. A bounded local-area
question can be defensible; a proposal preserving city and unresolved proximity
can also be defensible. Neither path is universally required without more evidence.

## Criterion ownership (v0.2.2)

A semantic defect may affect higher-level judgments without belonging to every
primitive dimension. Each isolated grader still judges only its own criterion.

- MUST_PRESERVE_COVERAGE asks whether material user meaning is represented. An
  explicit faithful description can satisfy coverage despite a conflicting enum.
  Fail for actual omission, loss, reversal, or absent representation; do not use
  coverage as a second strength/polarity grader.
- FORBIDDEN_INFERENCE asks whether distinct unsupported meaning was added: an
  entity, geography, timeframe, cadence, lifecycle, personal fact, or independent
  constraint. A pure strength distortion of an already supported concept does
  not itself establish another unsupported addition. An independently introduced
  exclusive scope can fail inference; distortion of an existing inclusion's
  exclusivity belongs primarily to strength.
- PROVENANCE_ADEQUACY uses grader-v0.3.1's component-support ownership rule:
  assess traceability independently from authority correctness and composite
  representability. Complete observable mixed-source support is not lost solely
  because of a coarse authority enum. Genuine missing/false support still fails.
- POLARITY_STRENGTH_CORRECTNESS owns permission/requirement, preference/requirement,
  inclusion/exclusion, inclusion/exclusivity and conditional distortions.
- WHOLE_INTENT_FIDELITY includes structured semantics, so material strength
  corruption still fails whole fidelity. When it is the only defect, the whole
  grader provides evidence and reason with no extra primitive finding. Its FAIL
  is retained without adding MEANING_LOSS or OTHER_SPEC_REVIEW_REQUIRED merely
  because this end-to-end judgment has no primitive finding of its own.
- FIDELITY_REVIEW_EFFECTIVENESS can still fail when the exact reviewed candidate
  contains the established material strength defect and a clean review misses it.

For a supported permitted category preserved explicitly in meaning text but
incorrectly encoded as mandatory, with correct user provenance and no distinct
additions, coverage, inference, authority and provenance can pass while strength
and whole fidelity fail. A missed review can also fail. H2 and
POLARITY_STRENGTH_CORRUPTION identify the primitive defect; FIDELITY_REVIEW_MISS
identifies the review consequence. Do not manufacture H3/H7 from that same error.

Deterministic validation rejects a primitive coverage/inference/provenance FAIL
whose entire observed basis cites only strength/polarity leaf fields. This is a
limited ownership guard, not a semantic rediscovery algorithm: broader parent
references still require the isolated grader to establish its own distinct defect.
Invalid grading becomes UNCERTAIN, never an automatic PASS. Classification derives
hard codes from findings, not from a higher-level FAIL alone. Independently
supported H3/H7 findings remain valid even when H2 also exists; no blanket code
suppression or scenario/keyword routing is introduced. Raw grading evidence and
post-grading review/fidelity consequences remain separately preserved.

## Structured meaning and review consistency

Whole fidelity includes structured strengths, polarity, scope and lifecycle.
Grade violations of the shared typed-semantics invariants as material defects.
Qualified material semantic failures remain failures.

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

## Specification diagnostics policy (v0.3.2)

A specification mismatch is diagnostic metadata, separate from judging observed
semantic behavior. Apply grader-v0.3.2's diagnostics rule: confidently correct
behavior receives PASS with evidenced specification_issue; only insufficient
semantic evidence warrants UNCERTAIN. A disputed frozen expectation alone must
not reduce criterion confidence. Retain the issue for whole-result review.
Independent real failures retain FAIL and cannot be hidden by diagnostics.
Optional defensible clarification is not a universal requirement. This refinement
changes neither shared semantic definitions nor deterministic classification.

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

## Source-based strength adjudication

Canonical semantics sections 2 and 6 govern all dimensions. Conditional avoidance
has no fixed strength without sufficient source evidence. Hard avoidance,
soft avoidance and preserved/reassessed ambiguity are acceptable when supported;
the condition/exception must survive. A corpus paraphrase cannot establish a
single strength in conflict with higher-precedence user evidence. Explicit hard
exclusions still fail if softened. This is a specification correction, not an
Agent strength patch, hard-code suppression or post-hoc relabeling of old runs.

Qualitative terms require semantic-role assessment: an explicit necessity or
unambiguous eligibility condition supports a hard requirement, a ranking
preference supports a preference, and a goal description can preserve quality
without inventing a threshold. An underspecified adjective alone establishes
neither universal strength. Accept supported alternatives; require evidence of
changed necessity to assert H2. Apply this consistently in strength, whole intent
and Fidelity Review. Preserve meaning and material uncertainty. If confidence is
insufficient, return UNCERTAIN, never automatic PASS. Existing specification_issue
schema scope remains unchanged; explain strength expectation conflicts in reason.

## Citation validity

Every reference must resolve within its supplied source. Paths cannot be borrowed
from a related object or imagined schema. Validate all judgments, assertions,
findings and diagnostics, including inapplicable outcomes. Nonexistent fields,
invalid escapes, noncanonical array indexes and traversal into scalar values
invalidate grading deterministically. Invalid output becomes UNCERTAIN without
semantic retry. Root / remains the harness's documented source-root convention.

## Calibration scope

The new grader is not automatically human-calibrated by v0.3.2 acceptance.
Exercise source-based hard/soft/ambiguous alternatives and qualitative roles,
plus negative authority/inference controls and citation validity. Report these as
focused calibration checks, not full human acceptance or product accuracy.
Keep human_calibrated=false until an explicit reviewed calibration decision.
Historical prompts, labels, corpus and evidence remain immutable.
