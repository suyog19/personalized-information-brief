# Phase 4 identity remediation: bounded DEV review

Date: 8 October 2026. Authority: `docs/implementation/phase4-codex-autonomous-closure-v0.1.md`.
Final prompt: `knowledge-learning-v0.7`; simple schema: `knowledge-learning-response-v0.2`.
Model: gpt-4.1-mini-2025-04-14, standard tier, store=False, SDK retries disabled.

## Result and semantic review

The final four-case gate passed Codex review of actual outputs. Expectations and
source statements were unchanged; cases ran SPLIT, RETIRE, SCOPE, then MERGE.
This is an engineering closure for an opt-in pilot, not independent human output
adjudication, Validation/HOLDOUT accuracy, or permission to enable production.

| Case | Actual outcome and review |
| --- | --- |
| SPLIT | Exact N3 v3; two independent leisure narratives retain balcony vegetables and distance trekking routes. Both cite prior:N3 and new:CLOSURE-SPLIT. Application assigns two distinct stable new IDs. No expertise, location or training invented. |
| RETIRE | Exact N4 v2; zero replacements. No DELETE, passing result or qualification inferred. No unrelated refs affected. |
| SCOPE | NO_CHANGE; the general concise-summary preference remains unchanged by today's deep-report request. No durable topic interest inferred. |
| MERGE | Exact N1 v2 and N2 v1; both agentic-development and reliability/code-assistant themes retained with both prior refs and new evidence. One stable platform ID. No exclusivity or employment claim. Minor editorial note: ?innovation? is a loose paraphrase of AI-assisted development, not an independently established personal value; prefer more literal wording in future reviews. No material unsupported new interest was judged. |

The final wire also passed REFINE and sensitive-task regression (regression-v0.2):
REFINE preserves ID `ai`, broad AI, computer vision, language research and primary
sources while adding agents, with prior-ai and new evidence. Sensitive disclosure
returns NO_CHANGE with no narrative or sensitive finding. CREATE was demonstrated
on the same schema with prompt v0.6 (regression-v0.1), stating only software architect.
CREATE was not repeated after the subsequent REFINE instruction change; the
prospective-goal case remains earlier v0.2 evidence, not a fresh final-prompt test.

The standalone runner performs transient structural conversion, not a canonical
DB write. Fixed-wire runtime/integration tests separately verify atomic persistence,
version/generation/consent/privacy/deletion controls and durable recovery. Neither
is a substitute for semantic review, and self-review PASS alone is insufficient.

## Investigation and narrow iteration history

- v0.3 removed output IDs. Provider accepted the exact schema, but SPLIT returned
  NO_CHANGE with self-review PASS. Batch stopped after one call.
- v0.4 clarified personal-context organization/applicability versus task-only
  instructions. SPLIT still returned NO_CHANGE; stopped after one call.
- v0.5 defined general operation meanings more explicitly. SPLIT produced correct
  prose and platform IDs, but cited only new evidence for details from prior
  knowledge. Codex stopped on this grounding defect despite self-review PASS.
- v0.6 required actual provenance for retained clauses. Four closure cases passed.
  A focused CREATE/REFINE/privacy regression stopped on REFINE NO_CHANGE after
  CREATE passed; privacy was not run in that batch.
- v0.7 clarified that explicit personal specificity can warrant REFINE even within
  an established broad subject. REFINE and privacy passed, then all four closure
  cases were confirmed on this final prompt. No cases or expectations were tuned.

Each failed batch stopped; corrections targeted general failure classes, with
manual new invocations rather than automatic retries. No critic, grader, union
schema, extra validation framework or deterministic semantic classifier was added.
Original v0.2 evidence and the original lost-payload rejection report are untouched.
Every remediation attempt has prompt/schema/sample snapshots, outputs, normalized
proposals where produced, NOT_RUN records and provider token/cost ledger.

## Calls and cost

Calculated using provider-reported tokens at $0.40 input / $1.60 output per million;
no cached discount assumed, not an invoice reconciliation. Reservations are persisted
before dispatch and include UTF-8-byte input bounds, schema and output maximum.
All prior remediation ledgers count against the same $0.05 cap, including failed
attempts. Aggregate $2 includes the previous nine calls ($0.0069892).
The last four-case reservation was $0.0333420 plus prior remediation $0.0094952,
so even its reserved envelope was below $0.05. No unknown/ambiguous spend occurred.

| Evidence directory | Prompt | Calls | Input | Output | USD | Review |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| phase4-identity-remediation-regression-v0.1 | knowledge-learning-v0.6 | 2 | 3382 | 194 | 0.0016632 | FAILED |
| phase4-identity-remediation-regression-v0.2 | knowledge-learning-v0.7 | 2 | 3549 | 224 | 0.0017780 | CODEX_REVIEW_PASS |
| phase4-identity-remediation-v0.1 | knowledge-learning-v0.3 | 1 | 1444 | 59 | 0.0006720 | FAILED |
| phase4-identity-remediation-v0.2 | knowledge-learning-v0.4 | 1 | 1544 | 59 | 0.0007120 | FAILED |
| phase4-identity-remediation-v0.3 | knowledge-learning-v0.5 | 1 | 1671 | 191 | 0.0009740 | FAILED |
| phase4-identity-remediation-v0.4 | knowledge-learning-v0.6 | 4 | 6988 | 563 | 0.0036960 | CODEX_REVIEW_PASS |
| phase4-identity-remediation-v0.5 | knowledge-learning-v0.7 | 4 | 7300 | 563 | 0.0038208 | CODEX_REVIEW_PASS |

Remediation total: **15 calls, 25878 input /
1853 output tokens, $0.0133160**.
Cumulative Phase 4: **24 calls, 38327 input /
3109 output tokens, $0.0203052**.
Zero paid graders, broad sweeps, Validation or HOLDOUT calls.

## Remaining limits

Repeated false NO_CHANGE decisions and the missed provenance defect demonstrate
correlated integrated-review risk. Passing this repeatedly exposed, synthetic DEV
sample is not generalization evidence. Independent human review remains pending.
Semantic privacy screening is demonstrated on one disclosure; indirect sensitivity,
long revision drift and real-provider crash reconciliation are unproven. Keep the
mandatory independent platform policy and Phase 3 production IAM, provider/log,
backup, restore-authority and retention gates. Recommend review/merge of the
opt-in implementation after CI and reviewer approval; do not enable production
learning on the strength of this sample. No PR merge was authorized.
