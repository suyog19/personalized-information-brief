// Curated, immutable record of DATED historical studies. These are documentary facts copied from the cited
// repository reports (verified against them on 2026-11-18). They are NOT live metrics and are never combined
// into one score, trend or KPI. Each entry carries its own population, denominator, source and limits.
const REPO = 'https://github.com/suyog19/personalized-information-brief/blob/main/'

export type Part = { label: string; numerator: number; denominator?: number; note?: string }
export type Study = {
  id: string
  title: string
  kind: 'EXECUTED' | 'PLANNED_NOT_EXECUTED' | 'PARTIALLY_EXECUTED' | 'SOURCE_INVENTORY'
  dated: string
  population: string
  evaluator: string
  parts: Part[]
  headline: string
  caveat: string
  source: { label: string; url: string }
  course: string
}

export const HISTORICAL_BANNER = 'Historical evaluation — not current system accuracy and not a live measurement.'

export const STUDIES: Study[] = [
  {
    id: 'intent-dev-val', title: 'Intent Formation — frozen Development and Validation corpora', kind: 'EXECUTED',
    dated: 'Calibrated rerun of PR #13; see report for run date',
    population: '35 Development records, and 12 Validation scenarios each run three times (36 trials) in a separate frozen partition',
    evaluator: 'Calibrated evaluator, whole-record PASS (REVIEW_REQUIRED is not a pass)',
    parts: [{ label: 'Development whole PASS', numerator: 28, denominator: 35 }, { label: 'Validation whole PASS', numerator: 25, denominator: 36 }],
    headline: 'DEV 28/35 and VAL 25/36 whole PASS for one historical agent version under one rubric.',
    caveat: 'Specific past rubric, model and cases. Not whole-PIB accuracy and not a measure of universal understanding. The two partitions are different populations, and the 36 Validation trials are repeats of 12 scenarios.',
    source: { label: 'R20 metrics report', url: `${REPO}evals/intent-formation/results/pr13-calibrated-rerun-report/metrics.md` }, course: 'T21',
  },
  {
    id: 'judge-calibration', title: 'Evaluator calibration against human labels', kind: 'EXECUTED',
    dated: 'Calibration v0.2 final; see report for run date',
    population: '12 human-labelled records (small calibration set)',
    evaluator: 'LLM judge compared with human whole-result labels',
    parts: [{ label: 'Whole-result agreement, before calibration', numerator: 9, denominator: 12 }, { label: 'Whole-result agreement, after calibration', numerator: 12, denominator: 12 }],
    headline: 'Whole-result agreement with human labels rose from 9/12 to 12/12.',
    caveat: 'Criterion-level disagreements remain (for example 11/12 on some criteria). Twelve records do not establish general judge reliability.',
    source: { label: 'R21 comparison report', url: `${REPO}evals/intent-formation/results/calibration-v0.2-final/comparison-report.md` }, course: 'T22',
  },
  {
    id: 'product-round-2', title: 'Product reliability — Round 2 cohort', kind: 'EXECUTED',
    dated: 'Report dated 3 Nov 2026',
    population: 'Ten distinct information needs in one round',
    evaluator: 'Independent Research Review, Composer Fidelity and publication gates',
    parts: [
      { label: 'Published and fully supported within scope', numerator: 3, denominator: 10 },
      { label: 'Published as qualified partial', numerator: 4, denominator: 10, note: 'a subset of the seven published, not extra runs' },
      { label: 'Not published', numerator: 3, denominator: 10 },
    ],
    headline: 'Seven of ten needs were ultimately published (three fully supported, four qualified partial); three were not.',
    caveat: 'One round, not a population reliability estimate. The initial 8/10 target was not met. A qualified partial is not full completion.',
    source: { label: 'R25 product follow-ups', url: `${REPO}docs/product/product-reliability-and-personalization-followups-2026-11-03.md` }, course: 'T25',
  },
  {
    id: 't0-v2-sources', title: 'T0-v2 source release — admission and provenance review', kind: 'SOURCE_INVENTORY',
    dated: 'Reviewed November 2026',
    population: '18 licensed source records: 6 AI Engineering, 6 Python, 6 Cricket',
    evaluator: 'Provenance and licence review of each record',
    parts: [{ label: 'Records passing source review', numerator: 18, denominator: 18 }],
    headline: '18/18 source records passed provenance and licence checks.',
    caveat: 'Source admission is not retrieval quality or answer accuracy. Eighteen sources are an evaluation opportunity, not real-world coverage.',
    source: { label: 'R37 T0 completion report', url: `${REPO}docs/implementation/issue-194-t0-complete.md` }, course: 'T34 / T38',
  },
  {
    id: 'personalization-staged-18', title: 'Staged 18-run personalization protocol — what was and was not executed', kind: 'PARTIALLY_EXECUTED',
    dated: 'Protocol prepared 15 Nov 2026; Development work executed afterwards',
    population: 'Stage A (2 runs) and Stage B (5 runs) executed, plus one explicitly authorized fresh beginner repetition: eight AI-engineering Development journeys. Six cross-domain Development journeys were authorized separately.',
    evaluator: 'Independent agent assessment only (see the Personalization evidence section)',
    parts: [],
    headline: 'Partly executed as Development evidence. Stage C (up to 11 broader Validation runs), Attention/Part 2 and Holdout were not executed.',
    caveat: 'The original study was not completed and no untouched Validation result exists. The six cross-domain question/profile tuples are now exposed through Development, so they cannot serve as an unseen Validation set. The protocol README still carries its pre-execution HOLD wording.',
    source: { label: 'Issue #188 baseline report', url: `${REPO}docs/implementation/issue-188-personalization-baseline-2026-11-15.md` }, course: 'T27',
  },
]
