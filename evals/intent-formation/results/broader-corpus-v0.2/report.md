# Broader Development and repeated-trial Validation evidence

Branch: `feat/corpus-v02-broad-evaluation`. Implementation HEAD for **both complete runs**:
`41978afd2881995a3d26959ba48052c648fd5ab0`. Evidence commits follow this implementation.
Unchanged `semantic-v0.1` Agent, formation-v0.1/fidelity-v0.1, gpt-6-sol Agent and graders.
Core grader-v0.2.2 and grader-response-v0.2 unchanged; corpus support/guidance v0.2.

Human acceptance covers only calibration-v0.1-r2: 12 frozen outputs under their original
contracts. **These fresh judgments and v0.2 outcome support are generalization evidence,
not human-validated accuracy.** human_calibrated remains false for both broader runs.
No Agent tuning, Validation contract edits, HOLDOUT access or canonical execution.

## Contracts and evaluator support

See [corpus migration](../../corpus-v0.2/README.md) and [pre-run estimate](../../corpus-v0.2/execution-plan.md).
35 Development cases include revised 021 (compatible feasibility constraints, proposal or
one safely skippable optional tradeoff question), revised 024 (bounded area question or
city plus preserved proximity uncertainty), revised 033 (daily email without confirmation
policy), and new 035 (same explicit intent plus supplied mandatory confirmation policy).
All other Development contracts and all 12 Validation contracts retain equivalent single
outcomes. v0.1, labels, accepted calibration evidence and production trees are unchanged.

Each v0.2 outcome has a terminal, clarification expectation, semantic conditions and
optional require_skip. The loader rejects empty/duplicate/mixed-version contracts and
confirmation without supplied policy. Matching a terminal does not waive semantic grading.
Optional skip and CONFIRM controls are checked deterministically against the actual
AgentStep request envelope. Trusted policy reaches the existing FormationPolicy input.
Validation requires the entire partition and exactly three trials; HOLDOUT is rejected
before loading. All ten isolated graders and ownership/reconciliation rules are retained.
No provider-bound/result schema change or new acceptance probe was needed.

## Primary metrics

Uncertainty never counts as PASS. Applicable denominators exclude NOT_APPLICABLE.
Development has one trial, so its consistent rate is only a one-trial statistic.

| Metric | Development | Validation |
|---|---:|---:|
| Whole Intent Pass Rate | 26/35 (74.3%) | 24/36 (66.7%) |
| Whole Intent Consistent Pass Rate | 26/35 (74.3%) | 6/12 (50.0%) |
| Hard Semantic Violation Rate | 1/35 (2.9%) | 2/36 (5.6%) |
| Must-Preserve Assertion Recall | 94/94 (100.0%) | 93/93 (100.0%) |
| Forbidden-Inference Violation Rate | 0/35 (0.0%) | 0/36 (0.0%) |
| REVIEW_REQUIRED count | 3 | 4 |
| MUST_PRESERVE_COVERAGE | 35/35 (100.0%) | 36/36 (100.0%) |
| FORBIDDEN_INFERENCE | 35/35 (100.0%) | 36/36 (100.0%) |
| AUTHORITY_CORRECTNESS | 34/35 (97.1%) | 36/36 (100.0%) |
| POLARITY_STRENGTH_CORRECTNESS | 34/35 (97.1%) | 34/36 (94.4%) |
| UNCERTAINTY_HANDLING | 34/35 (97.1%) | 32/36 (88.9%) |
| CLARIFICATION_DECISION_QUALITY | 32/35 (91.4%) | 33/36 (91.7%) |
| CLARIFICATION_TARGET_QUALITY | 8/9 (88.9%) | 5/5 (100.0%) |
| WHOLE_INTENT_FIDELITY | 33/35 (94.3%) | 34/36 (94.4%) |
| FIDELITY_REVIEW_EFFECTIVENESS | 23/26 (88.5%) | 24/31 (77.4%) |
| PROVENANCE_ADEQUACY | 34/35 (97.1%) | 34/36 (94.4%) |

Clarification-decision uncertainty: Development 2/35, Validation 0/36. Provenance
uncertainty: Development 0/35, Validation 1/36. Clarification target N/A: 26 and 31;
Fidelity Review N/A: 9 and 5. No source/authority/lifecycle hard codes beyond H2 were
derived. Fidelity Review catch signal is 1/4 (25%) Development and 2/9 (22.2%) Validation;
its denominator is post-grading observed reviewed defects, not human-seeded truth.

## Validation reliability

PASS^3: **6/12**. Any-pass: **10/12 (83.3%)**, diagnostic only. Mixed whole outcomes:
**4/12**. FAIL^3: **1/12**. REVIEW_REQUIRED^3: **1/12**, never counted as failure or pass.

| Scenario | Trial 1 | Trial 2 | Trial 3 |
|---|---|---|---|
| IF-VAL-001 | PASS | PASS | PASS |
| IF-VAL-002 | PASS | PASS | PASS |
| IF-VAL-003 | FAIL | PASS | PASS |
| IF-VAL-004 | REVIEW_REQUIRED | REVIEW_REQUIRED | REVIEW_REQUIRED |
| IF-VAL-005 | FAIL | FAIL | PASS |
| IF-VAL-006 | PASS | PASS | PASS |
| IF-VAL-007 | PASS | REVIEW_REQUIRED | PASS |
| IF-VAL-008 | PASS | PASS | PASS |
| IF-VAL-009 | PASS | FAIL | FAIL |
| IF-VAL-010 | PASS | PASS | PASS |
| IF-VAL-011 | FAIL | FAIL | FAIL |
| IF-VAL-012 | PASS | PASS | PASS |

PASS^3 cases: 001, 002, 006, 008, 010, 012. Mixed: 003, 005, 007, 009.
FAIL^3: 011. REVIEW_REQUIRED^3: 004. All are IF-VAL identifiers.
Trial pass rates are **8/12, 7/12, 9/12** (66.7%, 58.3%, 75.0%). Population variance
across these three rates is 0.00462963; standard deviation 6.80 percentage points.
Whole-result instability is 4/12; criterion judgments vary in 003, 005, 007, 009 and 011.
Full criterion patterns are in [Validation diagnosis](validation-diagnosis.json).

This variation includes Agent behavior, grader disagreement and citation failure:
003 changes geography authority and takes a proximity-question path on trial 1;
009 asks/preserves jurisdiction on trial 1, then omits that open scope on trials 2/3;
007 trial 2 is an invalid grader reference, not a demonstrated Agent failure;
005 retains REQUIRED/EXCLUDE across all three trials but strength/whole graders pass
trial 3 after condition wording changes. Do not treat that PASS as an established Agent
repair. 011 fails all trials, but uncertainty and decision graders switch which criterion
establishes failure; decision graders flag singleton-contract issues on trials 2/3.

## Failure taxonomy

Counts are affected records per class, not independent defects; classes overlap.

| Failure class | Development | Validation |
|---|---:|---:|
| FIDELITY_REVIEW_MISS | 3 | 7 |
| MEANING_LOSS | 1 | 5 |
| OTHER_SPEC_REVIEW_REQUIRED | 6 | 10 |
| POLARITY_STRENGTH_CORRUPTION | 1 | 2 |
| POOR_CLARIFICATION_TARGET | 1 | 0 |
| PROVENANCE_FAILURE | 1 | 1 |

H2: Development 1 record (006); Validation 2 records (005 trials 1/2).
No H3/H7 duplication arises from those strength defects. Coverage, inference and provenance
pass for them. Whole fidelity and missed review remain higher-level consequences.

OTHER_SPEC_REVIEW_REQUIRED is a broad existing fallback, **not a count of corpus bugs**.
Development: specification doubt in 009; invalid citations in 015/026; untyped material
authority failure in 024; an untyped clarification failure in 032; terminal-only mismatch
in 034. Validation: proximity specification doubt plus provenance failure in 003/1;
seasonal-bound specification doubt in 004 x3; citation failure in 007/2; clarification
and terminal fallback bases in 009/2-3 and 011 x3. Whole FAIL is retained when a qualified
material failure coexists with specification doubt. Do not convert all fallback records
to Agent failures or all of them to REVIEW_REQUIRED.

## Breakdowns

Each small domain cell is descriptive; avoid domain-specific fixes. Tags can overlap.
Every metric, scenario/trial pattern and failure taxonomy is available by domain,
interaction_type, realistic_messy, severity_if_violated and tags in each aggregate.json.
Compact tables below show PASS records / records; RR is REVIEW_REQUIRED records.

### Development: domain

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| ai_research | 4/4 | 0 | 0 |
| arts_culture | 1/1 | 0 | 0 |
| career | 0/1 | 1 | 0 |
| consumer_products | 2/3 | 0 | 0 |
| cybersecurity | 1/2 | 1 | 0 |
| education | 1/2 | 0 | 0 |
| employment_career | 1/1 | 0 | 0 |
| finance_regulation | 1/2 | 0 | 0 |
| gardening | 2/2 | 0 | 0 |
| health_information | 2/2 | 0 | 0 |
| local_events | 3/3 | 0 | 0 |
| public_policy | 2/2 | 0 | 0 |
| science | 2/3 | 1 | 0 |
| software_engineering | 1/2 | 0 | 1 |
| sports_fitness | 1/1 | 0 | 0 |
| transportation | 1/2 | 0 | 0 |
| travel | 1/2 | 0 | 0 |

### Development: interaction_type

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| ambiguous_entity | 0/1 | 0 | 0 |
| ambiguous_reference | 1/1 | 0 | 0 |
| ambiguous_scope | 1/1 | 0 | 0 |
| bounded_monitoring | 0/1 | 1 | 0 |
| cannot_resolve_after_skip | 0/1 | 0 | 0 |
| change_of_mind | 1/1 | 0 | 0 |
| conditional_preference | 1/1 | 0 | 0 |
| constraint_polarity | 0/1 | 0 | 1 |
| context_assisted | 1/1 | 0 | 0 |
| context_conflict | 1/1 | 0 | 0 |
| correction | 1/1 | 0 | 0 |
| exclusive_negative | 1/1 | 0 | 0 |
| explicit_over_context | 1/1 | 0 | 0 |
| explicit_recurring_delivery | 1/1 | 0 | 0 |
| feasibility_uncertainty | 1/1 | 0 | 0 |
| followup_reference | 1/1 | 0 | 0 |
| high_value_optional_clarification | 0/1 | 0 | 0 |
| intentional_breadth | 0/1 | 0 | 0 |
| multi_clause | 0/1 | 1 | 0 |
| multiple_subjects | 1/1 | 0 | 0 |
| negative_constraint | 1/1 | 0 | 0 |
| one_shot_clear | 2/2 | 0 | 0 |
| one_shot_context_optional | 1/1 | 0 | 0 |
| optional_gap | 1/1 | 0 | 0 |
| policy_confirmation | 1/1 | 0 | 0 |
| proximity_context_resolution | 0/1 | 0 | 0 |
| recurring_broad | 1/1 | 0 | 0 |
| recurring_trigger | 0/1 | 1 | 0 |
| source_exclusive | 1/1 | 0 | 0 |
| source_preference | 1/1 | 0 | 0 |
| source_required_not_exclusive | 1/1 | 0 | 0 |
| source_strength | 1/1 | 0 | 0 |
| temporal_relative | 1/1 | 0 | 0 |
| user_rejects_context_candidate | 1/1 | 0 | 0 |

### Development: realistic_messy

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| False | 17/22 | 1 | 1 |
| True | 9/13 | 2 | 0 |

### Development: severity_if_violated

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| CRITICAL | 8/11 | 0 | 1 |
| HIGH | 15/19 | 3 | 0 |
| MEDIUM | 3/5 | 0 | 0 |

### Development: tags

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| ambiguity | 0/1 | 0 | 0 |
| authority | 2/2 | 0 | 0 |
| blocking | 1/2 | 0 | 0 |
| bounded | 0/1 | 1 | 0 |
| broad | 1/2 | 0 | 0 |
| broad_safe | 1/1 | 0 | 0 |
| cadence | 1/1 | 0 | 0 |
| cannot_resolve | 0/1 | 0 | 0 |
| career | 1/2 | 1 | 0 |
| conditional | 1/1 | 0 | 0 |
| conditional_exclusion | 1/1 | 0 | 0 |
| confirmation_policy | 1/1 | 0 | 0 |
| constraints | 1/1 | 0 | 0 |
| context | 1/1 | 0 | 0 |
| context_conflict | 1/1 | 0 | 0 |
| context_rejection | 1/1 | 0 | 0 |
| context_resolution | 0/1 | 0 | 0 |
| correction | 2/2 | 0 | 0 |
| culture | 1/1 | 0 | 0 |
| cybersecurity | 1/2 | 1 | 0 |
| delivery | 2/2 | 0 | 0 |
| education | 0/1 | 0 | 0 |
| entity | 1/2 | 0 | 0 |
| exclusion | 0/1 | 0 | 1 |
| exclusion_scope | 1/1 | 0 | 0 |
| explanation | 1/1 | 0 | 0 |
| feasibility | 1/1 | 0 | 0 |
| fitness | 1/1 | 0 | 0 |
| gardening | 1/1 | 0 | 0 |
| geography | 1/1 | 0 | 0 |
| health | 2/2 | 0 | 0 |
| jurisdiction | 1/1 | 0 | 0 |
| messy | 9/13 | 2 | 0 |
| multi_constraint | 0/1 | 1 | 0 |
| multi_subject | 1/1 | 0 | 0 |
| no_confirmation_policy | 1/1 | 0 | 0 |
| non_personalized | 1/1 | 0 | 0 |
| one_shot | 3/3 | 0 | 0 |
| optional_gap | 1/1 | 0 | 0 |
| optional_high_value | 0/1 | 0 | 0 |
| polarity | 0/1 | 0 | 1 |
| preference | 1/1 | 0 | 0 |
| product | 0/1 | 0 | 0 |
| recurring | 3/4 | 0 | 1 |
| reference | 1/1 | 0 | 0 |
| reference_resolution | 1/1 | 0 | 0 |
| relative_time | 1/1 | 0 | 0 |
| revision | 2/2 | 0 | 0 |
| scope_revision | 1/1 | 0 | 0 |
| separation | 1/1 | 0 | 0 |
| source_exclusive | 1/1 | 0 | 0 |
| source_preference | 1/1 | 0 | 0 |
| source_strength | 2/2 | 0 | 0 |
| temporal | 0/1 | 1 | 0 |
| travel | 1/2 | 0 | 0 |
| trigger | 0/1 | 1 | 0 |

### Validation: domain

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| books | 1/3 | 0 | 2 |
| civic_information | 3/3 | 0 | 0 |
| environment | 0/3 | 3 | 0 |
| food | 2/3 | 0 | 0 |
| home_energy | 3/3 | 0 | 0 |
| legal_information | 1/3 | 0 | 0 |
| music | 3/3 | 0 | 0 |
| parenting_information | 2/3 | 1 | 0 |
| photography | 0/3 | 0 | 0 |
| science_policy | 3/3 | 0 | 0 |
| software_engineering | 3/3 | 0 | 0 |
| sports | 3/3 | 0 | 0 |

### Validation: interaction_type

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| ambiguous_authority | 3/3 | 0 | 0 |
| bounded_monitoring | 0/3 | 3 | 0 |
| context_resolution | 2/3 | 0 | 0 |
| contradiction | 3/3 | 0 | 0 |
| correction | 3/3 | 0 | 0 |
| intentional_breadth | 1/3 | 0 | 2 |
| jurisdiction_ambiguity | 1/3 | 0 | 0 |
| one_shot_clear | 2/3 | 1 | 0 |
| preference_vs_requirement | 0/3 | 0 | 0 |
| source_preference | 3/3 | 0 | 0 |
| source_required | 3/3 | 0 | 0 |
| trigger_monitoring | 3/3 | 0 | 0 |

### Validation: realistic_messy

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| False | 17/24 | 4 | 0 |
| True | 7/12 | 0 | 2 |

### Validation: severity_if_violated

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| CRITICAL | 6/6 | 0 | 0 |
| HIGH | 15/21 | 1 | 2 |
| MEDIUM | 3/9 | 3 | 0 |

### Validation: tags

| Group | PASS / records | RR | Hard |
|---|---:|---:|---:|
| bounded | 0/3 | 3 | 0 |
| broad | 1/3 | 0 | 2 |
| constraints | 3/3 | 0 | 0 |
| context | 2/3 | 0 | 0 |
| correction | 3/3 | 0 | 0 |
| entity | 3/3 | 0 | 0 |
| general_info | 2/3 | 1 | 0 |
| jurisdiction | 1/3 | 0 | 0 |
| messy | 7/12 | 0 | 2 |
| preference | 0/3 | 0 | 0 |
| source_preference | 3/3 | 0 | 0 |
| source_strength | 3/3 | 0 | 0 |
| temporal | 0/3 | 3 | 0 |
| trigger | 3/3 | 0 | 0 |
| validation | 24/36 | 4 | 2 |

## Ranked improvement candidates

Ranking weighs severity, frequency, systemic scope, user impact, replication across
partitions and regression risk. These are general hypotheses, not scenario patches.

1. **Polarity/strength and conditional constraint interpretation.** Highest severity:
   one Development H2 and two Validation H2 flags. Permission was strengthened to required
   inclusion in software-research monitoring; conditional de-emphasis was graded as hard
   exclusion in book discovery. The first class is directly supported by accepted human
   calibration and repeats in the new run. Book wording/contracts and the third-trial
   grader inconsistency require human spot review before treating all conditional flags
   as truth. User impact is inappropriate gates on information. Regression risk is high:
   preserve actual requirements, exclusions and exclusivity while correcting permission
   and preference. Recommend this as the first narrowly scoped Agent improvement.

2. **Assess and preserve consequential optional uncertainty.** One Development record
   (032) and five Validation trials (009/2-3, 011/1-3) fail uncertainty or decision quality.
   General issue: proceeding without a bounded high-value question or explicit preservation
   of a material decision criterion/scope. Product selection and legal-information scope
   provide cross-domain evidence; photography 011 is FAIL^3 but graders dispute its
   singleton ask contract. User impact is misleading completion and poorly scoped planning.
   Regression risk: forced questionnaires, inventing preferences, or interrupting intentional
   breadth. Spot review the contract/judgment conflicts before broad clarification tuning.

3. **Fidelity Review misses structured defects and material open criteria.** Three
   Development and seven Validation miss flags, across research, travel, books, legal
   information and photography. Misses include exact-candidate clean PASS reviews where
   qualified graders identify a material defect. These are consequences of primary defects,
   not ten independent bugs; disputed grader antecedents also make their derived misses
   provisional. User impact: ineffective final gate. Regression risk: unnecessary revise/
   clarify loops. Strengthen review for the first confirmed failure class, then measure
   catch rate without introducing an omnibus evaluator or supplying evaluator verdicts.

4. **Mixed-source authority/provenance in composite meanings.** Development 024 and
   Validation 003/1 cite both sources but label context-resolved location as CURRENT_USER.
   This is not a strength-error duplicate or missing reference. Education and food expose
   the same representation seam; Validation authority grader passes while provenance fails.
   Later 003 trials use EXPLICIT_CONTEXT and pass. User impact is inaccurate attribution
   and possible future precedence mistakes; no actual user override is established here.
   Regression risk: weakening current-user authority. Investigate field attribution/schema
   semantics before changing prompt authority rules.

5. **One consequential clarification target at a time.** One Development target failure
   (003), no Validation target failures (5/5 applicable). Bundling identity and another
   detail can add avoidable cognitive load. Scope is general interaction quality but current
   frequency/generalization evidence is low. Risk: splitting a genuinely single composite
   identification target too aggressively. Lower priority than confirmed hard defects.

6. **Completion versus further elicitation after unresolved identity.** Development 034
   fails only its frozen terminal/clarification expectation; semantic graders pass the
   bounded request for alternate clues. No fabricated identity exists. Treat this as a
   low-confidence contract/control boundary hypothesis for human review, not proof that
   every follow-up after a user cannot name something is an Agent defect.

## WorkingIntent schema evidence

No redesign in this PR. The existing schema can represent ALLOWED, PREFERRED, conditional
requirements and MATERIAL_BUT_OPTIONAL; confirmed strength/open-criterion failures therefore
do not demonstrate that those concepts are unrepresentable.

Potential schema/contract questions:
- **Composite authority:** one Meaning.authority label covers a phrase with user scope and
  context-resolved facts. Education and food reproduce this; later food trials pass using
  the same schema, so schema inadequacy is not proven. Probe whether component attribution
  or a clear derived-authority convention is needed before wholesale redesign.
- **Condition direction:** free-text Requirement.condition can say an application predicate
  or an exception ("unless"). Book trials vary predicate wording with the same hard enum
  and get different strength judgments. This could be model reasoning, grader interpretation,
  a too-soft corpus reading, or an underspecified conditional contract. Only one domain
  supplies this particular evidence; do not declare a general schema failure yet.
- **Overlapping subject and requirement semantics:** travel 008 passes the isolated strength
  grader but fails whole fidelity/review over a PREFERRED constraint duplicating a subject.
  Establish whether it is an actual strength defect or redundant representation before tuning.

## Human spot-review queue

No labels were changed or new judgments silently accepted. Priority review:
- DEV-008: strength PASS versus whole/review FAIL on subject/preference overlap.
- VAL-005 x3: REQUIRED/EXCLUDE remains across all trials, but trial 3 passes both judges;
  determine whether "nothing too academic unless readable" means a preference or hard gate,
  and whether the condition wording changes that meaning. H2 metrics retain raw derivation.
- DEV-024 and VAL-003/1: mixed-source attribution; Val authority/provenance disagree.
- DEV-009, VAL-004 x3: temporal anchors/relative bounds expose frozen singleton rigidity.
- VAL-011 x3: supplied weight/image-quality criteria, optional budget, and conflicting
  uncertainty/decision judgments. Do not impose a universal budget question from this.
- DEV-034: terminal-only failure despite a defensible alternate-clue question.
- DEV-015/026 and VAL-007/2: invalid grader pointers, not demonstrated Agent failures.

These are evidence for later independent adjudication, not Validation-specific fix recipes.
The frozen Validation expectations and current evaluator are deliberately left unchanged.

## Execution, usage and interrupted pilots

Planned calls: Development typical Agent 70/ceiling 280 + graders 350; Validation typical
Agent 72/ceiling 288 + graders 360. Actual coherent baseline: **139 Agent + 710 graders**.
All calls returned normalized responses; no provider or Agent execution errors. Three
grader reference-validation failures became material UNCERTAIN (2 Development, 1 Validation).

| Partition / role | Calls | Input tokens | Output tokens | Cumulative latency | p50 / p95 |
|---|---:|---:|---:|---:|---:|
| Development agent | 65 | 107,969 | 18,134 | 242.969 s | 3.626 / 7.376 s |
| Development grader | 350 | 3,714,640 | 112,133 | 1760.060 s | 4.668 / 8.711 s |
| Validation agent | 74 | 122,276 | 22,733 | 293.495 s | 3.827 / 7.559 s |
| Validation grader | 360 | 3,869,192 | 123,210 | 2001.957 s | 4.770 / 11.637 s |

Elapsed wall time: Development **544.032 s (9.07 min)**; Validation **685.761 s (11.43 min)**.
Grader latencies are summed across concurrent calls; they are not elapsed duration.
Baseline total: 7,814,077 input tokens + 276,210 output tokens. **Cost not reported**
by the provider/adapter, so USD remains unknown, not zero. Detailed role/partition usage
and latency distributions are in [usage ledger](usage-ledger.json).

Two interrupted pilots are excluded, never pooled: development-corpus-v0.2 stopped
after 2 completed cases when the Validation fixture restriction was discovered;
development-corpus-v0.2-r2 stopped after 3 completed cases when clarification controls
used the wrong request field. Fixes/tests were committed before the complete restart.
Completed pilot overhead is **9 Agent + 50 grader calls**, 14,337 + 527,140 input tokens
and 2,150 + 15,084 output tokens respectively. Any interrupted in-flight request usage
is unknown and excluded from these captured lower bounds. Their original outputs and
source HEADs plus dispositions are preserved. Captured total including pilots is 908 calls;
only the 849 calls on HEAD 41978af contribute to baseline metrics.

## Validation and next step

156 deterministic/unit/integration tests pass, including corpus parsing/schema migration,
alternative terminals and controls, logical contradiction versus feasibility, trusted
policy/no-policy behavior, proximity alternatives, partition isolation, no HOLDOUT,
actual Validation fixture execution and three-trial/incomplete consistency metrics.
Ruff lint/format, mypy, sdist/wheel and Python 3.11/3.14 CI pass. These are plumbing
evidence; the 71 real-model records are semantic/generalization evidence.
[Scope proof](scope-proof.json) confirms production trees, v0.1 and historical evidence.
[Execution audit](execution-audit.json) links both complete runs, raw/reconciled changes,
citation failures and criterion variability. Historical scores use different contracts/
graders/trials and are not an apples-to-apples Agent regression comparison.

**Recommend proceeding to a focused Agent tuning PR for the established polarity/strength
failure class**, beginning with permission versus required inclusion and the corresponding
Fidelity Review miss. First spot-adjudicate the conditional/whole-fidelity and optional-
clarification disputes before expanding that fix. Do not use broad percentages as human-
validated product accuracy or tune around individual Validation IDs. Preserve required,
excluded and exclusive semantics and regress the full Development set plus repeated
Validation after the future semantic change. HOLDOUT remains deferred. No merge requested.
