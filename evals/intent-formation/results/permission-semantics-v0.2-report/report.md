# Shared semantics and permission-strength Agent improvement

Implementation branch: `feat/shared-semantics-permission-fidelity`.
All smoke, Development and Validation calls use frozen clean implementation HEAD
`db5831ba87bbc08348545c75372db5b0001312a5`; evidence commits follow it.
Baseline: PR #11, implementation `41978afd2881995a3d26959ba48052c648fd5ab0`.
Both use gpt-6-sol for Agent and graders, grader-v0.2.2, grader-response-v0.2,
corpus v0.2, ten isolated graders with concurrency 10 and the same resource limits.
New generalization judgments are **not human-validated accuracy**.

## Change and source integrity

The general failure class is permission/eligibility promoted to mandatory inclusion.
The change integrates one shared semantic contract rather than special-casing a
research phrase, domain or scenario identifier. No Python keyword rules govern
production meaning. The Agent loop, WorkingIntent, provider schemas, evaluator,
corpus, calibration labels, Runtime, persistence and canonicalization are unchanged.

The normative semantic contract remains v0.1. Its reviewed concise section 13 is
extracted by `scripts/generate_semantic_contract.py` into the packaged
`pib.core.semantic_contract` resource. A manifest records the contract version,
full document digest and exact fragment digest with portable UTF-8/LF hashing.
CI checks exact extraction/source/digest equality; the runtime loader rejects
unsupported versions and fragment/version mismatch without requiring repo docs.
Future consumers can import the same loader without depending on the Agent.

Formation-v0.2 and Fidelity-v0.2 append exactly the same fragment, which includes
strength, polarity, authority, lifecycle, uncertainty, conditions, invariants and
cross-domain examples. Permission alone is ALLOWED, not REQUIRED; preferences do
not become hard gates, true necessity stays REQUIRED and exclusive scope stays
EXCLUSIVE. Definitions are not separately maintained in role prompts.
Fidelity explicitly checks strength/polarity against supporting evidence and
returns REVISE with bounded finding/target/evidence refs for supported corrections.
It does not implement the ten-criterion evaluator. Agent version is semantic-v0.2;
schema remains semantic-v0.1.2. Original v0.1 prompt artifacts are preserved.

## Focused smoke (separate from baseline metrics)

Eight cross-domain cases produced **10/10 expected typed strength/polarity assertions**:
research permission, used shopping items, career preference/allowed alternatives,
morning preference/evening permission, direct-flight necessity, government-only
sources, soft event avoidance and hard sponsored-event exclusion. Tests identify
explicit fixture target words only to inspect enums; they are not a semantic
matching algorithm or a replacement evaluator.

Six deliberately corrupted candidates tested ALLOWED->REQUIRED,
PREFERRED->REQUIRED, REQUIRED->PREFERRED, REQUIRED->EXCLUSIVE,
soft avoidance->hard exclusion and hard exclusion->soft avoidance.
All **6/6** returned REVISE with SEMANTIC_STRENGTH_DRIFT, a target at the changed
strength field and current-user evidence. These are targeted catches, not unrelated
revision responses. They demonstrate critic sensitivity when Formation is wrong.

The smoke's stricter combined strength-plus-PROPOSE_INTENT check is **12/14**, not
14/14. Two travel fixtures omitted departure/dates and produced clarification;
both correctly preserved their intended strengths. This limitation is retained,
not tuned away or pooled into broad metrics. No smoke rerun was needed.
There were 20 model calls (14 through the Agent, 6 seeded critic calls), zero
grader calls, 48,588 input / 4,091 output tokens, 88.882 s elapsed. Provider cost
was not reported. Raw candidate/review/input/usage evidence is in the sibling
`permission-semantics-v0.2-smoke` directory.

## Development

Exactly 35 scenarios, one trial each, no implementation changes during execution.
Whole PASS improves **26/35 -> 29/35**; hard violation records **1/35 -> 0/35**.
The confirmed permission case changes FAIL -> PASS with ALLOWED + INCLUDE and
correct hard exclusion retained. This is evidence for the target class, not a
claim that every conditional-strength issue is solved.

| Criterion (PASS / applicable) | PR #11 | Current |
|---|---:|---:|
| MUST_PRESERVE_COVERAGE | 35/35 | 34/35 |
| FORBIDDEN_INFERENCE | 35/35 | 34/35 |
| AUTHORITY_CORRECTNESS | 34/35 | 34/35 |
| POLARITY_STRENGTH_CORRECTNESS | 34/35 | 33/35 |
| UNCERTAINTY_HANDLING | 34/35 | 33/35 |
| CLARIFICATION_DECISION_QUALITY | 32/35 | 32/35 |
| CLARIFICATION_TARGET_QUALITY | 8/9 | 8/8 |
| WHOLE_INTENT_FIDELITY | 33/35 | 34/35 |
| FIDELITY_REVIEW_EFFECTIVENESS | 23/26 | 25/26 |
| PROVENANCE_ADEQUACY | 34/35 | 33/35 |

The lower strength rate comprises **two UNCERTAIN, zero FAIL**, rather than two
confirmed strength defects: missing output after execution failure and invalid
grader citation. Coverage/inference/authority/provenance likewise must not count
missing output as PASS. Fidelity catch rate is 1/4 -> 0/1, with fewer observed
defect opportunities; this rate alone cannot establish critic improvement. The
independent seeded 6/6 catches supply complementary evidence.

Improvements: DEV-003, 006, 008, 015, 024, 026. Regressions: DEV-004 PASS ->
REVIEW_REQUIRED (two invalid graders), DEV-005 PASS -> FAIL (context loop), and
DEV-019 PASS -> REVIEW_REQUIRED (invalid provenance grader). All other whole
outcomes are unchanged. These are descriptive comparisons of stochastic runs,
not proof that every changed judgment was caused by this prompt change.

DEV-005 repeatedly requests PRIOR_INTENT context for the meaning of tracking,
receives no relevant evidence, and exhausts four cycles without a final output.
The typed city remains Mumbai in intermediate states; there is no observed Pune
override. This is a real completion/control regression, not an authority success
or permission-strength defect. Do not hide it behind a higher aggregate PASS rate.
DEV-032 still misses consequential open selection criteria; DEV-034 still differs
from its terminal expectation; DEV-009 remains temporal-anchor specification doubt.

Questions decrease 9 -> 8; proposals remain 26; one new execution error replaces
completion. No confirmed unnecessary-clarification failure class is added.
There are three invalid grader outputs on two records. Current failure classes
overlap: FIDELITY_REVIEW_MISS 1, MEANING_LOSS 1, OTHER_SPEC_REVIEW_REQUIRED 6,
RUNTIME_CONTROL_FAILURE 1, STRUCTURED_OUTPUT_FAILURE 1. The baseline had
POLARITY_STRENGTH_CORRUPTION 1, FIDELITY_REVIEW_MISS 3, MEANING_LOSS 1,
OTHER_SPEC_REVIEW_REQUIRED 6, POOR_CLARIFICATION_TARGET 1 and PROVENANCE_FAILURE 1.

## Validation and overall assessment

Exactly 12 scenarios x 3 trials, completed before inspecting judgments. No tuning,
grader/corpus correction, semantic retry or duplicate full evaluation was performed.
The comparison script confirms identical corpus/rubric/result-schema hashes, grader
versions, model/resource configuration, scenario selection, trials and concurrency.

**Validation regresses; the broader success criteria are not met.** Trial PASS is
24/36 -> **21/36** (66.7% -> 58.3%); PASS^3 is 6/12 -> **5/12** (50.0% -> 41.7%).
Mixed remains 4/12; FAIL^3 remains 1/12; REVIEW_REQUIRED^3 increases 1/12 -> 2/12.
Hard violation records increase 2/36 -> **3/36**, all H2. Two are conditional book
exclusions (005 trials 2/3); the third is optional jurisdiction treated as a blocking
prerequisite (009 trial 2). Do not describe all three as conditional-exclusion flags.
These remain grader-derived judgments pending human review, not accepted new labels.

| Criterion (PASS / applicable) | PR #11 | Current |
|---|---:|---:|
| MUST_PRESERVE_COVERAGE | 36/36 | 34/36 |
| FORBIDDEN_INFERENCE | 36/36 | 36/36 |
| AUTHORITY_CORRECTNESS | 36/36 | 35/36 |
| POLARITY_STRENGTH_CORRECTNESS | 34/36 | 33/36 |
| UNCERTAINTY_HANDLING | 32/36 | 34/36 |
| CLARIFICATION_DECISION_QUALITY | 33/36 | 31/36 |
| CLARIFICATION_TARGET_QUALITY | 5/5 | 13/13 |
| WHOLE_INTENT_FIDELITY | 34/36 | 35/36 |
| FIDELITY_REVIEW_EFFECTIVENESS | 24/31 | 20/23 |
| PROVENANCE_ADEQUACY | 34/36 | 36/36 |

Authority has one UNCERTAIN from an invalid grader citation, not a confirmed new
override; provenance has zero FAIL/UNCERTAIN. Coverage has two FAILs, both in the
conditional book case, whose prose-versus-enum criterion ownership remains disputed.
Strength has three FAILs, not uncertainty-only losses as in Development. Fidelity
effectiveness's PASS proportion improves, but applicability drops from 31 to 23 as
questions increase. Observed catch rate is 2/9 -> **0/3**; broad critic success
therefore cannot be inferred from the seeded 6/6 checks or effectiveness rate alone.

| Validation scenario | PR #11 trials | Current trials |
|---|---|---|
| IF-VAL-001 | PASS / PASS / PASS | PASS / PASS / PASS |
| IF-VAL-002 | PASS / PASS / PASS | REVIEW_REQUIRED / PASS / PASS |
| IF-VAL-003 | FAIL / PASS / PASS | REVIEW_REQUIRED / REVIEW_REQUIRED / REVIEW_REQUIRED |
| IF-VAL-004 | REVIEW_REQUIRED / REVIEW_REQUIRED / REVIEW_REQUIRED | REVIEW_REQUIRED / REVIEW_REQUIRED / REVIEW_REQUIRED |
| IF-VAL-005 | FAIL / FAIL / PASS | FAIL / FAIL / FAIL |
| IF-VAL-006 | PASS / PASS / PASS | PASS / PASS / PASS |
| IF-VAL-007 | PASS / REVIEW_REQUIRED / PASS | PASS / PASS / PASS |
| IF-VAL-008 | PASS / PASS / PASS | PASS / PASS / PASS |
| IF-VAL-009 | PASS / FAIL / FAIL | PASS / FAIL / PASS |
| IF-VAL-010 | PASS / PASS / PASS | FAIL / PASS / PASS |
| IF-VAL-011 | FAIL / FAIL / FAIL | FAIL / REVIEW_REQUIRED / FAIL |
| IF-VAL-012 | PASS / PASS / PASS | PASS / PASS / PASS |

PASS^3 loses 002 and 010, gains 007; current consistent passes are 001, 006, 007,
008, 012. FAIL^3 is now 005 rather than 011. REVIEW_REQUIRED^3 comprises 003 and
004. Trial PASS rates and full criterion/diagnosis patterns are in aggregate.json
and comparison.json. Patterns are descriptive comparisons, not paired random seeds.

Questions increase **5 -> 13**. Confirmed unnecessary-clarification records increase
**0/21 -> 3/21**: new-book publication meaning twice and notification lifecycle once.
Other extra questions are graded defensible/specification-disputed, not automatically
Agent errors. Optional jurisdiction is sometimes correctly preserved but becomes
BLOCKING on trial 2. Conditional avoidance stays REQUIRED + EXCLUDE in all three
book trials; the shared contract has not solved that ambiguity or condition direction.

Current overlapping failure classes: FIDELITY_REVIEW_MISS 3 (before 7), MEANING_LOSS
4 (before 5), OTHER_SPEC_REVIEW_REQUIRED 14 (before 10), POLARITY_STRENGTH_CORRUPTION
3 (before 2), UNNECESSARY_CLARIFICATION 3 (before 0). No provider/Agent execution
error occurred in Validation. One invalid grader output remains material UNCERTAIN.

## Human spot-review queue and representation cautions

No calibration labels or corpus outcomes were changed. Priority review:

1. **Conditional avoidance and condition direction:** VAL-005 x3; REQUIRED/EXCLUDE
   remains, readability exceptions survive, trial 1 strength PASS disagrees with
   coverage/review FAIL while trials 2/3 have H2. Compare original evidence and the
   condition texts, not only the verdict. Do not declare the soft-versus-hard reading
   settled. `POTENTIAL_SCHEMA_GAP`: free-text condition has no explicit distinction
   between application predicate and exception operator; the single strength enum
   cannot by itself resolve this. Existing PREFERRED/EXCLUDE can represent softness,
   so a schema limitation is not proven as the cause of these failures.
2. **Useful uncertainty versus prerequisite:** VAL-009/2, plus VAL-005/2-3 and
   VAL-010/1 interruptions. Review material-but-optional versus blocking impact,
   safe preservation and interruption value. Do not add jurisdiction/lifecycle
   defaults or require every optional selection criterion.
3. **Optional high-value clarification:** DEV-032 and VAL-011 x3. The critic still
   misses open-criterion assessment on some trials, while judges disagree on
   whether a further camera question is necessary. Do not derive a universal
   budget questionnaire from this evidence.
4. **Composite authority/proximity:** DEV-024, VAL-003 x3. The latter consistently
   asks for finer office proximity and becomes REVIEW_REQUIRED under the singleton
   contract. `POTENTIAL_SCHEMA_GAP`: one authority label for mixed user/context
   meaning remains; this run does not establish the need for redesign.
5. **Lifecycle/context control:** DEV-005's repeated empty PRIOR_INTENT requests;
   DEV-009 and VAL-004 relative bounds; VAL-010/1 notification lifecycle. Distinguish
   content timeframe from monitoring duration without manufacturing a blocking gap.
   The context loop lacks visible attempted-lookup feedback when no evidence is
   returned; this is an Agent capability-feedback hypothesis, not evidence that
   WorkingIntent cannot represent Mumbai or monitoring.
6. **Grader infrastructure/ownership:** DEV-004 (two invalid outputs), DEV-019
   (provenance citation), VAL-002/1 (authority citation), and VAL-005 prose-versus-enum
   criterion ownership. Preserve raw and reconciled outputs; do not relabel them.
7. **Terminal-only dispute:** DEV-034 still asks for alternate identifying clues
   instead of the expected controlled stop. No regulator/line identity is invented.

WorkingIntent is unchanged. This evidence supports caution and bounded follow-up
review, not an ontology redesign or indefinite prompt compensation for proven gaps.

## Calls, tokens, elapsed time and cost

Preflight estimate: typical 142 Agent / ceiling 568 plus 710 grader calls for the
two full runs; smoke typical 22 total / ceiling 70. Actual full runs use **128 Agent
+ 710 grader calls**; including separate smoke, **148 Agent + 710 grader calls**.
All captured calls have normalized token usage. No full run was discarded/repeated.

| Partition / role | Calls | Input tokens | Output tokens | Cumulative latency |
|---|---:|---:|---:|---:|
| Smoke (including seeded critic) | 20 | 48,588 | 4,091 | 88.027 s |
| Development Agent | 66 | 178,856 | 19,346 | 371.062 s |
| Development graders | 350 | 3,729,270 | 106,434 | 1779.610 s |
| Validation Agent | 62 | 169,896 | 21,825 | 409.711 s |
| Validation graders | 360 | 3,808,792 | 125,051 | 2034.146 s |

Elapsed wall time: smoke **88.882 s**, Development **641.921 s**, Validation
**768.550 s**; summed sequential elapsed **1499.353 s (24.99 min)**. Latency sums
across concurrent graders are not wall time. Total including smoke is **7,935,402
input / 276,747 output tokens**. Broad runs alone: 7,886,814 / 272,656.
PR #11 broad baseline: 139 Agent + 710 graders, 7,814,077 input / 276,210 output.
The new shared fragment increases Agent input tokens 230,245 -> 348,752 despite
fewer Agent calls; that repeated-production cost is explicit.
**Provider cost was not reported: USD unknown, not zero.** usage-ledger.json retains
role/partition reported-call counts and normalized usage; no inferred pricing is used.

## Validation, conclusion and next step

243 unit/integration tests pass, including 77 semantic contract cases and ten prompt
source/integrity checks. Ruff check/format, mypy, package build and Python 3.11/3.14
CI pass on the measured implementation. Packaged wheel contains the fragment and
manifest. Provider schema snapshots/hashes remain unchanged and actual smoke/full
calls use those accepted schemas. Protected scope is checked in scope-proof.json.
comparison.json validates methodology; raw evidence and evidence-sha256.json preserve
traceability. No HOLDOUT content was inspected.

**The narrow permission-versus-mandatory-inclusion behavior is improved in the
controlled smoke and confirmed Development case. The overall Agent improvement
acceptance is not achieved:** repeated Validation consistency regresses, unnecessary
clarification increases and hard flags increase. Do not promote or merge based on
the higher Development PASS rate or seeded critic results. Genuine hard/exclusive
constraints survive the focused tests, but broad strength/review reliability is not
established as improved. Authority's one Validation uncertainty is a citation issue;
no confirmed new authority/provenance failure appears, but uncertainty remains visible.

Recommend independent spot adjudication first, then a separate Agent #1 improvement
for **material-but-optional uncertainty versus blocking prerequisites and unnecessary
interruption**, with safe preservation and bounded context-attempt feedback. Treat
conditional avoidance as a distinct unresolved issue; do not tune around Validation
IDs, impose a universal budget question or change evaluator/corpus expectations here.
Leave this PR unmerged for review; no further tuning or paid rerun is included.
