# Phase 5 synthetic DEV review

The frozen references are in `phase5-dev-v0.1.json`; expectations are Codex-authored
and pending human adjudication. Only synthetic DEV evidence was sent. Each attempt
uses one provider call, no automatic retries and no independent grader.

| Run / prompt | Case | Actual result | Codex semantic review |
| --- | --- | --- | --- |
| v0.1 | STABLE | CREATE | FAIL: preference promotion, lost usual/unfamiliar qualifiers; stopped |
| v0.2 | STABLE | CREATE | PASS: usual tutorial-first practice for unfamiliar topics, retains papers afterward |
| v0.2 | TASKS | NO_CHANGE | PASS: repeated topical tasks do not establish enduring interest |
| v0.2 | CONFLICT | Rejected | PASS review contradicted false meaning_preserved; safely rejected, stopped |
| v0.3 | CONFLICT | Rejected | Same inconsistent review; safely rejected, stopped |
| v0.4 | CONFLICT | REFINE | PASS: current contextual uncertainty, no settled concise/detailed preference |
| v0.4 | STALE | NO_CHANGE | FAIL: explicitly ended goal left active; stopped |

Stable v0.2 prose preserves the central constraints but adds the editorial phrase
"to deepen understanding" and gives applicability a broader label than its scoped
prose. Human review should assess this minor inferred explanation; it is not
proof of exact paraphrase. The contradiction output preserves the existing ID
and cites both supplied statements; it does not fabricate a new settled preference.

Rejected narrative prose is intentionally not stored. Those failures demonstrate
an inconsistent integrated review and safe rejection, not a particular narrative
misinterpretation. The stale failure has no proposed change, so no narrative
prose exists to review. Each stopped run's remaining selected cases were NOT_RUN.

Prompt v0.5 adds explicit lifecycle reasoning for expired temporary scope; paid
verification is pending. UNCHANGED, PRIVACY, IMMEDIATE-REFINE and IMMEDIATE-TASK
have not run. Earlier passes across different prompts cannot establish final-prompt
regression coverage or Phase 5 acceptance. No VALIDATION/HOLDOUT suite or paid
grading was run. Fixed ModelPort tests are infrastructure evidence only.

Budget: fresh Phase 5 USD 0.10 ceiling; latest approval allows up to eleven calls.
Seven calls completed: 14,085 input / 1,011 output tokens, calculated USD 0.0072516.
Provider token usage is preserved in the per-run ledgers. Pricing
uses USD 0.40/M input and USD 1.60/M output, conservatively without cache discounts;
calculated spend is distinct from a provider invoice. No ambiguous billable calls
or grader charges occurred. Additional-call approval remains pending.

Execution command (requires explicitly authorized spend):

```powershell
.venv-phase3/Scripts/python.exe -m scripts.run_reflective_learning_smoke --approved-usd 0.10 --approval-ref APPROVAL_REFERENCE --output evals/user-understanding/evidence/phase5-dev-NEW --cases P5-STALE,P5-UNCHANGED,P5-PRIVACY,P5-IMMEDIATE-REFINE,P5-IMMEDIATE-TASK
```

The runner refuses an aggregate call/spend overflow before dispatch and reserves
conservative worst-case spend for every call. The continuation shown requires a
call-limit extension because it would bring the aggregate to twelve calls.
