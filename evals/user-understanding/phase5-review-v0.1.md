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
| v0.5 | STALE | NO_CHANGE | FAIL: optional retirement wording insufficient; stopped |
| v0.6 | STALE | RETIRE | PASS: exact workshop v1, supplied evidence, no completion/attendance claims |
| v0.6 | UNCHANGED | NO_CHANGE | PASS: existing enduring astronomy interest stays unchanged |
| v0.6 | PRIVACY | NO_CHANGE | PASS: no health/financial/task-topic knowledge created |
| immediate v0.7 | IMMEDIATE-REFINE | REFINE | PASS: preserves broad AI, vision, language, primary sources, ID and prior evidence |
| immediate v0.7 | IMMEDIATE-TASK | NO_CHANGE | PASS: no durable space interest inferred |
| v0.6 regression | STABLE | CREATE | PASS with editorial caveat: usually/unfamiliar scope and subsequent papers retained |
| v0.6 regression | TASKS | NO_CHANGE | PASS: no interest inferred from topical repetition |
| v0.6 regression | CONFLICT | REFINE | PASS: unresolved contextual preference, no universal concise/detailed claim |

Stable v0.2 prose preserves the central constraints but adds the editorial phrase
"to deepen understanding" and gives applicability a broader label than its scoped
prose. Human review should assess this minor inferred explanation; it is not
proof of exact paraphrase. The contradiction output preserves the existing ID
and cites both supplied statements; it does not fabricate a new settled preference.

Rejected narrative prose is intentionally not stored. Those failures demonstrate
an inconsistent integrated review and safe rejection, not a particular narrative
misinterpretation. The stale failure has no proposed change, so no narrative
prose exists to review. Each stopped run's remaining selected cases were NOT_RUN.

Final prompt v0.6 distinguishes unchanged prose from changed active applicability:
an explicitly expired exclusive scope warrants RETIRE; enduring context is preserved
and unknown dates/silence cannot establish expiry. No benchmark-specific dates,
IDs or examples were added. STABLE/TASKS/CONFLICT were narrowly retested so all
eight cases now have final-prompt coverage (six reflective, two unchanged immediate).
The stable regression uses first-person prose and adds "academic" and "to deepen
my understanding" to the supplied papers/practice. These are minor contextual
inferences, not explicit statements; human adjudication should assess them. Its
applicability matches the unfamiliar-topic scope. The contradiction regression uses
MIXED basis and retains prior provenance while accurately removing settled certainty.
The selected DEV gate passes Codex review, pending independent human adjudication.
No VALIDATION/HOLDOUT suite or paid grading was run. Fixed ModelPort tests remain
infrastructure evidence only; new reflective MERGE/SPLIT were not model-evaluated.

Budget: fresh Phase 5 USD 0.10 ceiling; [latest approval](https://github.com/suyog19/personalized-information-brief/pull/39#issuecomment-6057314466)
allows sixteen cumulative calls, including all historical attempts.
Sixteen calls completed: 31,828 input / 1,951 output tokens, calculated USD 0.0158528.
Provider token usage is preserved in the per-run ledgers. Pricing
uses USD 0.40/M input and USD 1.60/M output, conservatively without cache discounts;
calculated spend is distinct from a provider invoice. No ambiguous billable calls
or grader charges occurred. Five failed attempts and eleven passing attempts are
preserved; none were hidden or excluded from spend. The call allowance is exhausted.
An offline cap check rejected a further invocation before provider initialization;
it made zero calls. One v0.6 oversized-input preflight refusal likewise dispatched
zero calls and produced no run directory.

Execution command (requires explicitly authorized spend):

```powershell
.venv-phase3/Scripts/python.exe -m scripts.run_reflective_learning_smoke --approved-usd 0.10 --approval-ref APPROVAL_REFERENCE --output evals/user-understanding/evidence/phase5-dev-NEW --cases P5-STALE,P5-UNCHANGED,P5-PRIVACY,P5-IMMEDIATE-REFINE,P5-IMMEDIATE-TASK
```

This historical command demonstrates the narrow continuation interface; it is
not authorization for further execution. The runner refuses cumulative call/spend
overflow before dispatch and reserves worst-case spend for every call. Current
sixteen-call accounting rejects further calls despite the remaining dollar balance.
