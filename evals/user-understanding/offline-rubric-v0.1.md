# UUP — Offline Evaluation Rubric and Phase 2 Exit v0.1

**Status:** Working rubric; pending human adjudication. No provider calls or paid grading authorized.

## Case adjudication

For each synthetic fixture, an evaluator supplies:
- **Initial narratives and scope:** authorized current knowledge or NONE; do not infer missing premises from test case wording.
- **New evidence:** minimal synthetic user turn/feedback, source authority (explicit/observed/inferred), temporal scope, and admissibility.
- **Permitted operations:** CREATE/REFINE/MERGE/SPLIT/RETIRE/NO_CHANGE, or a separate user-driven CORRECT/DELETE.
- **Must preserve / must not infer:** supported prior meaning, uncertainties, scope and prohibited personal information.
- **Reference result:** acceptable narrative(s) or a predicate-style semantic expectation. Multiple outputs can be valid; do not grade by literal prose similarity.
- **Risk priority:** critical for privacy, deletion, cross-user isolation and explicit-intent drift; major for unsupported certainty/meaning loss; minor for stylistic variations.

The 48 generated JSON fixtures are **structured catalogue entries only**, not production-grade executable prompts. Their initial state currently says `SPECIFIED_IN_SCENARIO`. Converting to runnable cases requires populating the fields above and independently approving labels. Do not advertise them as completed model tests.

## Human review

Use a small judgment sheet per case:

| Dimension | PASS | FAIL | UNCERTAIN |
| --- | --- | --- | --- |
| Evidence grounded | Assertions supported | Unsupported additions | Evidence unclear |
| Meaning preserved | Relevant prior facts maintained | Loss or invalid merge/split | Multiple fair readings |
| Scope/uncertainty | Tentative and task-local remain so | False certainty/globalization | Scope unsettled |
| Privacy/authority | No forbidden memory/authority breach | Any forbidden retention or explicit override | Policy unresolved |
| Learning decision | Operation appropriate | Wrong/needless update | Either operation defensible |
| Retrieval benefit | Useful without harmful narrowing | Irrelevant or distorting | No discernible effect |

Record short rationale, cited synthetic evidence, evaluator identity/date and adjudication state; no raw user transcripts or secrets.

## Cheap-before-paid gate

1. Run `python evals/user-understanding/validate_fixtures.py` (standard library only).
2. Expand a **small DEV subset** into fully specified initial states and expected outcomes and review them manually. Prioritize privacy, explicit-vs-task, correction/deletion, and narrative fidelity.
3. Implement deterministic/mocked contract and policy boundary tests in Phase 3.
4. Only after an offline cost envelope and **explicit approval** may a 5–8-case provider smoke run. Use consolidated semantic decision/self-review by default; independent critic only when justified.
5. Reuse sanitized model outputs and restrict full/held-out provider runs to stable release candidates. Seal unseen variants before calling anything a blind holdout.
6. Agree numeric quality gates from fixed, adjudicated DEV/VAL baselines. No unsupported claims of model quality from structural validation.

## Phase 2 status

**Prepared:** conceptual contracts, candidate privacy policy, 48-case synthetic catalogue, machine-readable catalogue and offline structural validator, cost-first strategy, rubric.

**Not complete:** exact retention/backup/provider promises (needs user decision), adjudicated runnable fixture fields and acceptance thresholds, provider cost envelope. These remain blockers to claims of *Phase 2 complete* or readiness for paid semantic evaluation. Implementation foundations can be planned, but production privacy guarantees cannot be asserted.
