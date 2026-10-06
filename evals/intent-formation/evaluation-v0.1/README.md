# Intent Formation Evaluation v0.1

This directory defines how Intent Formation Agent runs are judged.

## Artifacts

- [Evaluation Rubric v0.1](rubric-v0.1.md)
- [EvaluationResult JSON Schema v0.1](evaluation-result.schema.json)

## Evaluation model

The canonical evaluation evidence is PII-owned and framework-independent.

```text
Scenario
   ↓
Real Agent run
   ↓
Observable semantic result / trace
   ├─ deterministic checks
   └─ semantic graders
          ↓
     EvaluationResult
          ↓
   human calibration / adjudication where needed
```

External evaluation tools may implement or assist these steps, but their native result formats are adapters, not the canonical evidence model.

## Initial execution policy

- Development: normally 1 trial per scenario.
- Validation milestones: 3 trials per scenario.
- Holdout milestones: 3–5 trials per scenario.
- Semantic graders should be calibrated against approximately 10–15 human-graded outputs before their aggregate results are treated as reliable.

No hard semantic violation may be averaged away by softer scores.
