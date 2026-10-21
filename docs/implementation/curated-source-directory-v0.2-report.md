# Source Directory v0.2: implementation and local verification

21 October 2026. Owner-authorized Stage B and local deterministic/integration
verification on `feat/cluster7-discovery-reuse`. Starting and final Git HEAD:
`aa2b0bd2622dc71936deb9d0de60e7340e629a65`. Changes remain uncommitted and unstaged.
No push, PR, hosted CI, merge, deployment, real-model/provider dispatch, live A/B
experiment or manual browser acceptance occurred. Model/provider expenditure is
USD0; no new charged exposure was created. Historical ledgers/evidence are intact.

## Baseline inspection and focused scope

Stage A found the expected 28 records (14 AI/ML and 14 Cricket), shared optional
metadata, normal/focused Research wiring, advisory prompts, source lineage and
rights-controlled inspection. Existing sufficiency, semantic revision, Runtime
accounting, independent publication review and study exports were reusable.
The feature branch matched its remote at the reference commit; integration tip
`b6da4dd7cc49680a8b02c192d76d120f49d8cab9` was an ancestor, 52 commits behind it.
Remote default HEAD was main at `8a9fff99cd601a64b2156d1593326bdd4113d19f`.

Missing behavior was bounded semantic selection (all 28 full records previously
entered the planner), fail-open configured lookup (previously blocked Research),
explicit directory gap-search allowance and diagnostics. Source Directory A/B and
manual browser evidence did not exist. The original engineering report remains
historical, including its original test results and unrun-suite statements.

The pre-existing modified Atlas Microsoft `integrity.json` and untracked
`docs/quality/reports/res05-checkpoint1-owner-review.zip` were left untouched.
The curated JSON has no diff. Its SHA256 remains
`ce2f0399a746bdcbf505e5b23ef10267860b89583c85bf050db8b9a8203e92b6`.

## Changes

| Files | Result |
| --- | --- |
| `src/pib/source_directory/directory.py`, `__init__.py` | Strict snapshot validation plus optional lookup outcomes, default-off environment opt-in, live same-version edit diagnosis |
| `src/pib/agents/research/models.py`, `agent.py` | Compact catalog and zero-to-four selection in the same existing decision; exact offered reference validation, immutable selection, selected full metadata on subsequent decisions, versioned enabled schema/prompt and reviewer binding |
| `src/pib/bootstrap/research_execution.py` | Admitted feature mode and unchanged snapshot retention; fail-open current lookup/revalidation; stable advisory decision input; outcome-specific lookup events; one marked gap discovery within ordinary limits; observed inspection/acquisition and review coverage diagnostics |
| `src/pib/application/task_privacy_outputs.py` | Admit the closed enabled decision schema and project only exact offered source IDs; generated text remains screened narrative |
| `tests/unit/test_source_directory.py`, new `test_source_directory_selection.py` | Configuration failures, bounded selection, metadata/provenance separation, rights under lookup outage, quota/autonomy, privacy and diagnostic bounds |
| `tests/unit/test_research_dialogue_execution.py` | Scripted test model recognizes the new decision subtype; baseline behavior unchanged |
| `tests/integration/test_integrated_research_storage.py` | Real PostgreSQL event and model-operation replay across optional file loss or same-version live edit after an interrupted charged decision |
| `tests/runtime/integrated_research_support.py`, `test_integrated_research_workflow.py` | Three opt-in unpaid directory modes through actual HTTP/Dapr/PostgreSQL: guided, unavailable and disabled; original browser fixture modes preserved |
| README, working architecture, onboarding, status and v0.2 architecture/report | Current feature configuration, boundaries, evidence and outstanding acceptance |

[Architecture](../architecture/curated-source-directory-v0.2.md) specifies the data
projection, stable advisory pins, current lifecycle/rights checks and observability.
The shared directory is not an allowlist, evidence source or trust authority. No
new agent, provider routing system, ingestion, administrative UI, database,
migration, dependency or platform observability subsystem was introduced.

The compact catalog is deliberately still visible to the first existing decision;
it is how semantic selection happens without a separate paid operation. That call
selects references and chooses an action together. Later calls receive at most four
full records. Semantic relevance of those choices is not proven by scripted tests.

The directory-assisted gap allowance is a marker in that same adaptive decision,
not a second repair pipeline. It requires selected advice, one search and an exact
declared gap. A second marked attempt consumes an ordinary action without tool
dispatch and records its limitation. Untagged ordinary exploration is unaffected.
All searches still use existing capabilities, budgets and source/evidence gates.

## Local verification

Windows deterministic checks used `.venv-ci/Scripts/python.exe`, Python 3.11.9.
The existing Docker runtime image uses Python 3.11.17. No Python 3.14 venv was used.
Docker Desktop was initially unavailable and was started. The existing local test
helper created an isolated database, `pii_source_directory_tests_20261021`, and an
ephemeral test runner/sidecar using synthetic models and identities. The database
was retained for inspection; the helper stopped its temporary runner/sidecar.
No real DEV execution or production/shared application data was used as test data.

| Check | Actual result |
| --- | --- |
| Directory and selection tests after recovery changes | 56 passed in 3.17s |
| Targeted Research/Specialization/discovery unit regression | 654 passed in 13.37s |
| Final affected Research/coverage/review/selection regression after recovery changes | 171 passed in 4.01s |
| Initial scoped real PostgreSQL/Dapr integration profile | 43 passed in 166.47s |
| New PostgreSQL replay pair plus three directory Dapr modes after recovery fix | 5 passed in 70.83s; two test enum serializer warnings, then corrected |
| Final PostgreSQL replay pair after enum-fixture correction | 2 passed in 7.07s, no test warnings |
| Independent reviewer directory/privacy regression | 165 passed in 3.97s |
| Ruff lint and format checks on production source and affected tests | Passed |
| `mypy src` | Success, 250 source files |
| `git diff --check` | Passed; existing Atlas CRLF normalization advisory only |

These counts overlap; they are not additive independent evidence. Initial test
construction failures involved fixture JSON tuples, an incomplete provider-port
stub and a duplicate helper argument. They were corrected; no known test failure
remains. Review also found production issues described below, each corrected and
covered by a regression. Existing browser files were not changed or executed.

The initial integration command was:

```powershell
./scripts/test-local-dev.ps1 -IntegratedResearch -TestDatabase pii_source_directory_tests_20261021
```

Its scoped list covers research storage, budget freeze, migration compatibility,
financial status and integrated HTTP/Dapr workflows. After the recovery change,
the same helper lifecycle was evaluated in memory with its test list narrowed to:

```text
tests/integration/test_integrated_research_storage.py::test_directory_lookup_transition_replays_postgres_events_and_charged_decision
tests/runtime/test_integrated_research_workflow.py::test_directory_guidance_and_fail_open_through_real_dapr_postgres
```

The final warning-free run used only the first node. To reproduce without editing
the helper, read its text into `$verificationScript`, replace its `$root` assignment
with `$root = (Get-Location).Path`, replace the IntegratedResearch branch's test-list
string with these node IDs, then invoke `[scriptblock]::Create($verificationScript)`
with the same `-IntegratedResearch` and isolated `-TestDatabase` arguments. The
tracked helper itself was not modified. As with the existing helper, only the local
operator's own Docker configuration and an explicitly isolated TEST database apply.

The final focused Windows regression was:

```powershell
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_source_directory.py tests/unit/test_source_directory_selection.py tests/unit/test_research_agent.py tests/unit/test_research_sufficiency.py tests/unit/test_research_review.py tests/unit/test_research_dialogue_execution.py tests/unit/test_research_reconciliation_revision.py -q -p no:cacheprovider --tb=short
```

The wider 654-test selection used `test_research_*`, `test_specialization_*`,
`test_source_directory*`, `test_discovery_reuse.py`,
`test_discovery_financial_batch.py` and `test_semantic_consumer_specialization.py`
under `tests/unit`. No Holdout was used or tuned.

Unrun: whole backend suite, complete FAST/INTEGRATION/FULL profiles, frontend
Vitest/build (no production UI changes), browser fixtures, clean-clone packaging,
real IAM/model/provider execution, semantic A/B and manual browser acceptance.

## Independent review and resolved findings

An independent read-only review agent inspected production selection/schema
versions, feature-off behavior, quota persistence, mutable configuration, durable
replay, source rights, privacy, provenance and immutable pins. It ran 165 focused
directory/privacy tests independently. It reviewed the PostgreSQL replay regression
but did not independently execute PostgreSQL/Dapr; those results above are the
implementation agent's actual runs.

Three findings were corrected:

1. Large schema-valid gap lists could exceed the durable event bound. The new
   guidance event now uses existing `timeline_data` projection and typed digest
   attribution. An oversized valid-gap regression passes.
2. Current metadata edited without a version could still stop Research. It now
   invalidates optional current lookup while retaining the admitted historical pin.
   Stored pin tampering remains a strict integrity failure.
3. Mutable lookup outcomes shared a durable event ID and could conflict after an
   interrupted action. Each distinct outcome now has a fingerprinted immutable
   event identity. Pinned advisory model input remains stable across the outage.
   Real PostgreSQL tests interrupt after a completed durable decision, change
   availability, recover without another decision dispatch, retain both lookup
   outcomes and replay the identical stored guidance event.

Final independent review reported **no unresolved substantive findings** in the
inspected production diff. This internal engineering review does not grant owner
functional acceptance, five-lane integration approval, paid budget or merge authority.

Independent verification command:

```powershell
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_source_directory.py tests/unit/test_source_directory_selection.py tests/unit/test_typed_task_privacy.py tests/unit/test_task_privacy_v02.py tests/unit/test_research_privacy.py -q
```

## AC1-AC6 and residual limitations

| Criterion | Status and evidence boundary |
| --- | --- |
| AC1: relevant bounded suggestions | Implemented and engineering-verified for exact offered IDs, zero/four bounds, same-call selection, selected full context and provenance. Real-model relevance remains NOT EVALUATED. |
| AC2: autonomy | Engineering-verified: directory choice is advisory; open discovery, normal exploration and generic/specialized operation remain available. |
| AC3: evidence coverage | Engineering-verified: existing requirement-based sufficiency and semantic revision retained; marked gap search capped at one, existing budget/IAM/action gates retained, candidates never promoted to evidence. Semantic appropriateness remains NOT EVALUATED. |
| AC4: resilience | Engineering-verified: disabled/empty/missing/corrupt/mismatched/oversized configuration, live lookup loss, rights denial under outage, immutable pins, bounded diagnostics and PostgreSQL recovery. |
| AC5: measured effectiveness | NOT RUN. No positive, negative or causal benefit claim is made. |
| AC6: manual browser demonstration | NOT RUN. Synthetic HTTP/Dapr integration is not manual browser acceptance. |

Overall: implemented with scoped local engineering verification; effectiveness,
functional acceptance and merge remain pending. Default environment enablement
remains off. A material evidence-quality regression will block default enablement.
RES-05 browser deferral, Issue #107 and existing workbook acceptance statuses remain
unchanged. Real source grants, privacy admission and valid DEV IAM are prerequisites
for live work. A directory pointer with REVIEW_REQUIRED metadata grants no acquisition.
Source behavior/search variability and selection schema reliability remain live risks.

The final code/test snapshot can be identified by SHA256 over a sorted JSON map
of file path to raw-byte SHA256 for the twelve source/test files in the Changes
table (excluding docs and pre-existing artifacts):
`d315f01b7719493d7a4685aa6a7b8a1ca6c29b2e6b50c686ba47ad04fad2695a`.
The manifest is serialized with Python `json.dumps(manifest, sort_keys=True)`.

## Proposed paid A/B and browser plan: authorization pending

Three fresh Development questions; each exact request is identical across A/B:

1. **AI/ML publications:** What do the LoRA and QLoRA papers establish about training
   memory and task quality, and which experimental limitations prevent treating
   their results as universal?
2. **AI/ML deployment:** For a retrieval-augmented generation service, how do FAISS
   and pgvector compare on metadata filtering, incremental updates and reproducible
   retrieval benchmarks? Separate official capability claims from independent
   measured results and state where comparisons are unsupported.
3. **Cricket:** For the 2023 men's ODI World Cup final, what were the result and
   decisive scorecard contributions, and how do ICC's report and independent match
   analysis explain them? Distinguish recorded statistics from interpretation.

Use the existing OpenAI DEV model configuration (candidate `gpt-6-sol`, as required
by current local readiness code), separate researcher/reviewer roles and unchanged
criteria. Bind the exact configured model IDs, prices, prompt/criteria hashes and
specialization policy before dispatch. If the admitted configuration differs, stop
and revise this proposal rather than silently switching models. Use only the
currently supported Exa DEV discovery path and independently licensed existing
source inspection. No wider Atlas transport activation or new rights grants.

A is disabled, B enabled. Use separate fresh tracking records for each arm so
per-item historical reuse cannot expose the first arm's evidence to the second.
Keep the exact request and accepted semantic payload, admitted user context,
provider/model settings, source rights, specialization and budgets equivalent;
record distinct identifiers/provenance faithfully. Verify those bindings before
research dispatch. If independent Intent Formation yields materially different
accepted scope, stop that pair rather than retuning Agent #1 or rewriting canonicals.
Use the same approved one-shot program without World/learning reuse between arms.
Alternate A/B
order across questions; record actual ordering/timestamps and treat live search
variation as a confounder. Fresh actual evidence belongs to each arm; do not feed
A's acquired evidence into B or treat the directory as evidence. No reruns solely
to obtain a favorable result. Reuse one successful B run for the manual browser
journey, initiating that run through the browser so it adds no seventh research run.

Proposed envelope:

- Six research runs, expected roughly 6-12 research model operations per run,
  including independent review; hard maximum 20 per run, 120 total. Selection
  itself adds zero operations. Any specialty selection/composition must fit this
  same admitted limit; those figures are planning estimates, not measured usage.
- At most three discovery calls and five inspections per run: 18 discovery calls
  and 30 inspections total. B's one marked gap discovery is included in its three.
  Apply identical limits to A; do not give B an extra budget.
- Research cap USD1.40/run, USD8.40 total. Expected search component at the existing
  admitted maximum USD0.007/request is at most USD0.126 within that cap. Current
  tariff and source rights must pass preflight; this is not a fresh vendor-price quote.
- Allow up to 40 separately metered formation/privacy operations, capped at
  USD3.60 total, only if all required ordinary admission/review work fits. Verify
  equivalent accepted meaning for each pair. Stop on clarification/access/cost limits
  rather than fabricating readiness or bypassing controls.
- **Proposed all-inclusive maximum: USD12.00**, with no automatic top-up, retries
  after uncertain charges, old reserve release, hosted CI or seventh browser run.
  This is a conservative spending envelope, not a measured cost forecast. If actual
  tariff reservations cannot fit it, stop before dispatch and seek a revised decision.

Use existing study bindings, exports, source/summary audits and operational ledgers;
adapt campaign-specific approval checks explicitly to a newly approved program,
without reusing an old program's spending authority. Preserve real retrieved
evidence/evaluations in authorized private storage with existing retention; commit
only privacy-safe reports/digests. Compare suggestion relevance, requirement
coverage, independent sufficiency/support, final briefing quality, search/model
counts, tokens, latency, cost and unresolved exposure. Missing telemetry stays
UNKNOWN. Include negative/inconclusive outcomes. Small sample size does not establish
causality or general benefit. Browser evidence must show submission, guidance,
execution, independent review, final briefing and diagnostics. Owner acceptance
remains separate after that evidence is available.

Stop point: Stage B and local verification only. Stage D/E paid execution and any
hosted CI require further explicit owner authorization. No merge is requested here.
