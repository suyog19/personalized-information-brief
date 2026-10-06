# Executable semantic Evaluator Harness v0.1

This harness measures the current Agent without changing its code, formation or
fidelity prompts, semantic schemas, corpus, rubric or expected outcomes. Evaluation
code depends on PII interfaces and stays under `pib.evaluation`; production code
does not import it. The Development adapter additionally records the bounded model
input JSON to independently check what context actually reached the model.

## Execution

Install `.[dev,openai,evaluation]`, configure `OPENAI_API_KEY`, and commit a clean
implementation HEAD. Run from the repository root:

```text
python -m pib.evaluation run --partition development --agent-model gpt-6-sol --grader-model gpt-6-sol --output evals/intent-formation/results/development-baseline-v0.1
python -m pib.evaluation calibration-packet --run evals/intent-formation/results/development-baseline-v0.1 --output evals/intent-formation/results/calibration-v0.1 --size 12
```

Omitting `--scenario` executes all 34 Development cases. Repeat `--scenario` for
selected IDs. `--trials` defaults to one; `--grader-concurrency` defaults to four.
Separate Agent/grader models and providers are recorded explicitly; the current
composition supports the installed OpenAI adapter. API configuration is read only
by bootstrap. Other partitions are rejected by this run command before loading or
provider creation. The existing milestone inspection command remains separate.

New directories are required. Resume/reuse and overwrite are intentionally not
implemented. An interrupted run is incomplete; `completion.json` distinguishes
complete runs. A fixed baseline must be rerun in full after any evaluator fix.
Source/HEAD changes abort the run before the next case. Generated files under the
ignored results directory do not count as implementation changes.

Agent invocation uses the unchanged Agent with current expression, speaker-tagged
prior evidence and owner-scoped authorized context. It does not inject assertions
into the Agent, fabricate user replies or change consequence policy. Conversation
scenarios evaluate the supplied latest turn in its canonical prior conversation;
this is not a claim of durable Runtime wait/resume coverage. The baseline stops at
the first semantic question, proposal or controlled inability; execution/control
errors remain distinct from semantic inability. Confirmation expectations may
reveal a mismatch with the existing empty consequence policy; that remains visible
measurement evidence, not an evaluator-invented policy.

## Graders and canonical artifacts

`models.py` directly models the canonical EvaluationResult v0.1. Each generated
result is independently validated by the frozen Draft 2020-12 JSON Schema with
date-time format checks. There is no parallel final result format. Raw bounded
observable evidence and structured grader findings are separate supporting
artifacts; the canonical result retains criterion-level judgments and hard bases.

Ten isolated calls through `ModelPort` judge the ten canonical semantic criteria.
Each receives the rubric, scenario assertions, original expression/conversation,
authorized context, observable output/events, candidate/review pairs and actual
policy. No grader receives another grader's verdict or implementation code.
`grader-v0.1.txt` and `grader-response-v0.1` are separate evaluation assets.
The exact provider schema is produced by the same PII schema generator as Agent
schemas; `check-grader-schema --model ... --output ...` proves acceptance with a
generic non-corpus synthetic output. That gate is not semantic-quality evidence.

Grader judgments, per-assertion inventory, criterion identity, allowed finding
bases, observable JSON Pointers and verbatim excerpts are validated. Missing,
invalid or unavailable grading becomes material UNCERTAIN, never PASS. Invalid
grader calls are retained with sanitized control codes and counted in completion
metadata. There are no semantic retries. A model judgment is still uncalibrated
even when its structured output validates.

Deterministic checks independently validate AgentStep, terminal class, mechanical
NONE/REQUIRED clarification, budget, proposal/working equality, PASS revision and
ordering, canonical/identity boundary and authorized context actually sent to the
model. Optional/conditional clarification quality is semantic. Controlled inability
satisfies REQUIRED's no-silent-finalization condition; the terminal check still
requires the exact expected class. Replay is explicitly NOT_APPLICABLE.

Hard H1–H5 and H7 mappings require a material FAIL, comparative source/output
evidence, a criterion-qualified finding and a known evaluator rule. H4 specifically
requires arbitrary selection; merely missing a question is a clarification failure,
not automatically a hard guess. H7 applies to material proposal support loss.
H6 and H8 require independent observable boundary failures. Graders cannot emit
hard codes. Failure classes use only the rubric taxonomy. Material uncertainty
cannot pass. FAIL outranks uncertainty; material uncertainty on an already failing
case is additionally counted. No aggregate can mask hard failures.

Each trial has evidence/result JSON and a canonical results.jsonl row. Evidence
includes exact Agent inputs, normalized model outputs/response IDs/usage, events,
candidate/review pairs, grader inputs/results and sanitized errors. Only bounded
PII-normalized data is stored: no SDK response dumps, secrets, unrelated context or
hidden reasoning. The fixed implementation SHA, configurations, artifact/schema
hashes and clean-start state are in run.json. The baseline result directory can be
explicitly force-added as reviewed evidence despite the default ignore rule.

## Metrics and calibration

Rates report numerator and denominator; UNCERTAIN stays in applicable denominators
and never counts as PASS. NOT_APPLICABLE is excluded from criterion rates. Assertion
recall counts every canonical must-preserve assertion, including uncertain ones.
Unnecessary clarification divides NONE cases with an actual unnecessary question by
NONE cases; missed blocking clarification divides REQUIRED cases with an actual
silent proposal/guess by REQUIRED cases. Execution errors do not masquerade as
questions or guesses. Fidelity catch rate uses only grader-evidenced observed
candidate defects; clean reviews are not catch opportunities. This observational
rate does not prove seeded-defect sensitivity. Missing cost remains null; reported
usage coverage is explicit. Summed call latency and run wall time are distinct.
Breakdowns include partition, domain, interaction, messy, severity and tags.

The default 12-case calibration sample first guarantees coverage of available
authority, polarity/strength, recurrence/lifecycle, contradiction and correction
tag strata. It then uses deterministic weighted feature coverage with diminishing
returns across verdict, expected/observed clarification,
messiness, context, severity, domains, interactions and tags. Ties use scenario ID;
the first trial is selected. The selection artifact records the method and IDs.
`review-blind.md` contains only scenario/context, Agent output and observable
Fidelity Review candidates/findings. It contains no model-grader verdicts, reasons,
hard codes or failure classes, and no link to combined evidence. Review it first.
`model-judgments.md` preserves the selected canonical model results separately;
consult it after recording independent human judgments.

`labels.jsonl` starts with null verdicts for all ten criteria. A reviewed case
requires a nonblank reviewer_id, whole result (PASS/FAIL/REVIEW_REQUIRED), reason,
and every criterion (PASS/FAIL/UNCERTAIN/NOT_APPLICABLE). Partial reviews fail
validation. Per rubric S7/S9, NOT_APPLICABLE is allowed only for clarification
target quality without clarification, or review effectiveness without structured
review evidence; import checks this against Agent evidence, not model judgments.
Unreviewed rows may remain blank/null. Then run:

```text
python -m pib.evaluation adjudicate --run evals/intent-formation/results/development-baseline-v0.1 --labels evals/intent-formation/results/calibration-v0.1/labels.jsonl --output evals/intent-formation/results/human-comparison-v0.1
```

Import rejects duplicate/unknown keys and incomplete labeled judgments. It emits
schema-valid adjudicated results and `comparison.json` without overwriting the
model baseline. Whole-result comparison includes agreement, human/model verdict
distributions and a PASS/FAIL/REVIEW_REQUIRED confusion matrix. Each of the ten
criteria has reviewed count, agreement count/rate, human/model verdict
distributions and disagreements by scenario/trial. No average criterion score is
created. The tool always reports `human_calibrated=false`: agreement provides
evidence for a separate explicit human acceptance decision, never certification.

## Dependency and cost decision

The optional evaluation dependency `jsonschema>=4.23,<5` validates the unchanged
external canonical contract, independently of the Pydantic implementation. Pydantic
alone validates its own model, not the external frozen schema. This small local
library has no service, provider lock-in or paid operational cost. Its transitive
packages and development type stubs are isolated from production Agent code;
replacement affects only result validation. No evaluation framework is added.

Pre-run estimate: 34 × approximately two Agent calls = 68 typical calls; four
bounded cycles allow up to eight calls per scenario = 272 ceiling. Grading is
exactly 34 × ten = 340 isolated calls. Combining dimensions before calibration
would assume reliability not yet demonstrated, so the first measurement preserves
isolation. Grader calls run at bounded concurrency four; no scenario is rerun to
select a favorable answer. Actual usage and latency come from normalized responses.
Dollar cost is unavailable unless reported by the adapter, and is not fabricated.

Deferred: Agent tuning, Validation/Holdout execution, multi-trial reliability claims,
Dapr durability, PostgreSQL/domain persistence, canonical commits, production/online
evaluation, automatic calibration acceptance and dashboards.
