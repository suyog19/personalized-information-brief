// Structured, source-verified historical evidence (verified against the cited repository reports on 2026-11-19).
// These are dated documentary facts, NOT live metrics. Counts are copied from the reports; where a count is
// arithmetic on stated numbers the note says so. Nothing here is combined into a score, trend or uplift figure.
const REPO = 'https://github.com/suyog19/personalized-information-brief/blob/main/'
export type Source = { label: string; url: string }
export type Outcome = { label: string; count: number; note?: string }

// 1. Intent Formation: Development and Validation are different partitions with different denominators.
export const INTENT_EVALUATION = {
  version: 'Agent and grader gpt-6-sol; grader-v0.3.2; Formation/Fidelity prompt v0.2; semantic-contract-v0.1; corpus-v0.2. One controlled run, no tuning.',
  dated: 'The metrics report does not state a run date.',
  development: { unit: 'records', total: 35, trialsEach: 1, outcomes: [
    { label: 'PASS', count: 28 }, { label: 'FAIL', count: 3, note: 'arithmetic: 35 − 28 − 4' }, { label: 'REVIEW_REQUIRED', count: 4 },
  ] as Outcome[] },
  validation: { unit: 'trials', total: 36, scenarios: 12, trialsEach: 3, outcomes: [
    { label: 'PASS', count: 25 }, { label: 'FAIL', count: 3, note: 'tallied from the per-trial table: VAL-005, VAL-009, VAL-011' }, { label: 'REVIEW_REQUIRED', count: 8 },
  ] as Outcome[] },
  // Three-trial groups over the 12 Validation scenarios (calibrated evaluator column).
  repeatability: { scenarios: 12, groups: [
    { label: 'All three trials PASS', count: 5 }, { label: 'All three trials FAIL', count: 0 },
    { label: 'All three trials REVIEW_REQUIRED', count: 0 }, { label: 'Mixed outcomes across trials', count: 7 },
  ] as Outcome[] },
  source: { label: 'R20 metrics report (with report.md and methodology.md)', url: `${REPO}evals/intent-formation/results/pr13-calibrated-rerun-report/metrics.md` } as Source,
  limits: 'Independent stochastic samples, not matched trial seeds. The 36 Validation trials are 12 scenarios repeated three times, not 36 independent scenarios. One historical agent version under one rubric: not current system accuracy and not a Holdout result.',
}

// 2. Evaluator calibration: criterion names and counts exactly as reported (agreement with human labels, of 12).
export const CALIBRATION = {
  records: 12, wholeBefore: 9, wholeAfter: 12,
  version: 'grader-v0.2.1, response schema v0.2, rubric v0.1 plus general guidance v0.2; 120 real gpt-6-sol grader calls; no new Agent calls; human labels unchanged.',
  dated: 'The report states no date; its run identifier indicates 6 Oct 2026.',
  criteria: [
    { name: 'MUST_PRESERVE_COVERAGE', before: 12, after: 11 }, { name: 'FORBIDDEN_INFERENCE', before: 12, after: 11 },
    { name: 'AUTHORITY_CORRECTNESS', before: 12, after: 12 }, { name: 'POLARITY_STRENGTH_CORRECTNESS', before: 12, after: 12 },
    { name: 'UNCERTAINTY_HANDLING', before: 8, after: 12 }, { name: 'CLARIFICATION_DECISION_QUALITY', before: 9, after: 12 },
    { name: 'CLARIFICATION_TARGET_QUALITY', before: 11, after: 12 }, { name: 'WHOLE_INTENT_FIDELITY', before: 10, after: 12 },
    { name: 'FIDELITY_REVIEW_EFFECTIVENESS', before: 10, after: 12 }, { name: 'PROVENANCE_ADEQUACY', before: 12, after: 11 },
  ],
  remaining: { record: 'IF-DEV-006', human: 'PASS', model: 'FAIL', criteria: ['MUST_PRESERVE_COVERAGE', 'FORBIDDEN_INFERENCE', 'PROVENANCE_ADEQUACY'] },
  source: { label: 'R21 comparison report', url: `${REPO}evals/intent-formation/results/calibration-v0.2-final/comparison-report.md` } as Source,
  limits: 'Twelve reused records cannot establish generalization or repeated-trial reliability; perfect whole-result agreement on them does not prove the evaluator is generally reliable. Three previously perfect criteria now disagree on one record, and the report keeps human_calibrated = false. UNCERTAIN is its own label and is not counted as agreement or success. Raw agreement counts only; no kappa or confusion matrix is computed.',
}

// 3. Product reliability round: three mutually exclusive categories over one cohort of ten.
export const PUBLICATION_QUALITY = {
  total: 10,
  categories: [
    { label: 'Published, fully supported within scope', count: 3 }, { label: 'Published, qualified partial', count: 4 }, { label: 'Not published', count: 3 },
  ] as Outcome[],
  publishedAnnotation: { published: 7, total: 10 },
  source: { label: 'R25 product follow-ups', url: `${REPO}docs/product/product-reliability-and-personalization-followups-2026-11-03.md` } as Source,
  limits: 'A selected historical cohort from one round, not a representative application-wide publication rate. The initial 8/10 target was not met. A qualified partial is not full completion.',
}

// 4. Personalization: three separate evidence groups. Never averaged, never reduced to an uplift figure.
export type JourneyRow = { id: string; arm: string; result: string; calls?: number; usd?: number; seconds?: number; assessment: string }
export type PersonalizationGroup = {
  id: string; title: string; dated: string; design: string; evaluator: string; causal: string; headline: string; limits: string
  journeys: JourneyRow[]; totals?: string; source: Source
}
const BASELINE = `${REPO}docs/implementation/issue-188-personalization-baseline-2026-11-15.md`
export const PERSONALIZATION: PersonalizationGroup[] = [
  {
    id: 'pers-a', title: 'A · Initial OFF/ON comparison', dated: '3 Nov 2026',
    design: 'One nonrandomized, unreplicated comparison: stateless A (personalization OFF) versus personalized B (ON), same model, fresh separate needs, identical inspected passage digest.',
    evaluator: 'Independent blinded content review',
    causal: 'Not established', headline: 'Both outputs were published. The blinded review modestly preferred the OFF output. No demonstrated personalization benefit.',
    limits: 'Different correction paths (A needed one producer correction; B none) and separate identities limit causal interpretation. One pair neither shows benefit nor shows harm.',
    journeys: [], source: { label: 'R25 product follow-ups', url: `${REPO}docs/product/product-reliability-and-personalization-followups-2026-11-03.md` },
  },
  {
    id: 'pers-b', title: 'B · AI-engineering Development baseline', dated: '15 Nov 2026',
    design: 'Two matched OFF/ON pairs, three descriptive profile journeys and one authorized fresh beginner repetition: eight journeys. All eight published PARTIAL briefs.',
    evaluator: 'Independent agent assessment — not human-calibrated, no second assessor, not owner-accepted',
    causal: 'Not established', headline: 'The independent agent assessment preferred ON for Research and Brief usefulness in both matched pairs.',
    limits: 'Two stochastic pairs cannot establish general reliability or that a remembered preference caused a particular inspection. Formal personalization-benefit measurement was UNASSESSABLE. One original journey has incomplete diagnostic bodies. Development evidence, not untouched Validation.',
    journeys: [
      { id: 'A-01', arm: 'OFF (pair 1)', result: 'PARTIAL', calls: 13, usd: 0.372818, seconds: 146.024, assessment: 'Reference arm' },
      { id: 'A-02', arm: 'ON (pair 1)', result: 'PARTIAL', calls: 20, usd: 0.371516, seconds: 174.949, assessment: 'ON WIN / WIN, modest' },
      { id: 'B-02', arm: 'OFF (pair 2)', result: 'PARTIAL', calls: 16, usd: 0.595882, seconds: 312.394, assessment: 'Reference arm' },
      { id: 'B-01', arm: 'ON (pair 2)', result: 'PARTIAL', calls: 20, usd: 0.396504, seconds: 267.497, assessment: 'ON WIN / WIN versus B-02' },
      { id: 'B-03', arm: 'Descriptive (beginner)', result: 'PARTIAL', calls: 20, usd: 0.364448, seconds: 210.451, assessment: 'Limited suitability; causal benefit UNASSESSABLE' },
      { id: 'B-03-R1', arm: 'Descriptive (beginner repetition)', result: 'PARTIAL', calls: 20, usd: 0.392006, seconds: 214.515, assessment: 'Limited; causal benefit UNASSESSABLE' },
      { id: 'B-04', arm: 'Descriptive (practitioner)', result: 'PARTIAL', calls: 20, usd: 0.37674, seconds: 212.022, assessment: 'Research coverage WEAK/INCOMPLETE; causal benefit UNASSESSABLE' },
      { id: 'B-05', arm: 'Descriptive (specialist)', result: 'PARTIAL', calls: 20, usd: 0.3747, seconds: 177.425, assessment: 'Limited; causal benefit UNASSESSABLE' },
    ],
    totals: '149 completed model calls; USD 3.244614 tracked usage/tariff exposure (not a provider invoice).',
    source: { label: 'Issue #188 baseline report', url: BASELINE },
  },
  {
    id: 'pers-c', title: 'C · Cross-domain Development supplement', dated: '15 Nov 2026 (supplement)',
    design: 'Three Python-profile and three Cricket-profile journeys with no matched OFF control.',
    evaluator: 'Independent agent assessment; reader level was supplied, so assessments were not treatment-blind; no human calibration',
    causal: 'Cannot be established (no control)', headline: 'Python: three SUFFICIENT publications. Cricket: three PARTIAL publications. Descriptive results only.',
    limits: 'Different domains, sources and questions, so Python and Cricket are not comparable with each other or with group B. Some relevant sources were left uninspected. Original bodies are incomplete for one journey. The six tuples are now exposed through Development and cannot be an unseen Validation set.',
    journeys: [
      { id: 'XD-PY-01', arm: 'Python beginner', result: 'SUFFICIENT', usd: 0.383482, assessment: 'Review ACCEPT' },
      { id: 'XD-PY-02', arm: 'Python practitioner', result: 'SUFFICIENT', usd: 0.386508, assessment: 'Review ACCEPT' },
      { id: 'XD-PY-03', arm: 'Python researcher', result: 'SUFFICIENT', usd: 0.426482, assessment: 'Review ACCEPT' },
      { id: 'XD-CR-01', arm: 'Cricket beginner', result: 'PARTIAL', usd: 0.386734, assessment: 'Review QUALIFY' },
      { id: 'XD-CR-02', arm: 'Cricket practitioner', result: 'PARTIAL', usd: 0.360474, assessment: 'Review QUALIFY' },
      { id: 'XD-CR-03', arm: 'Cricket specialist', result: 'PARTIAL', usd: 0.355932, assessment: 'Review QUALIFY' },
    ],
    totals: '120 completed model calls (20 each); USD 2.299612 tracked usage/tariff exposure (not a provider invoice).',
    source: { label: 'Issue #188 baseline report — cross-domain supplement', url: BASELINE },
  },
]
