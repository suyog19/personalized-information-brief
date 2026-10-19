# Phase 3 eight-user synthetic cohort ? Issue #99

18 October 2026, Asia/Calcutta. Local development evidence; no formal acceptance.
Integration reference `sj-integrated` was checked through GitHub at
`5f1950ca7401dcfb327aab5e797eab12499c02c0`.
Predecessor branch `feat/issue98-two-user-pilot` was verified at
`413a1b6f345b37b24fddfd5f3149e975943c8362` and is an ancestor of this dedicated
`feat/issue99-eight-user-cohort` branch. Original #98 persona definitions, report,
raw references and missing-OTP result are unchanged. Current IAM/alias work is
**OUT_OF_SCOPE**; no email, OTP, real account or DEV identity is used here.

Read Issue #99 completely and reused the October 17 draft strategy, SHA256
`aab902d99d32da7e46155bc2f8533daec91ae994fe58d1a5c3c919a8c385f9af`, plus the
existing #91 architecture/method, #92 registries and #96 execution documentation.
The strategy remains a draft, not a replacement for accepted gates/contracts.
[Issue #99](https://github.com/suyog19/personalized-information-brief/issues/99)
is linked to [Project #4](https://github.com/users/suyog19/projects/4), item
`PVTI_lAHOAx6rNc4BnlgPzhBmi9E`. The project is a derived view only.

## Versioned personas and actual controls

[Executable persona definitions](../../tests/local_cohort/personas-v1.json)
include background, topic, source expectations, recurrence, communication,
initial state, expected behavior and prohibited outcomes. Authentication maps each
stable token to `runtime-test:<unique TEST project>:<token>`; these are public
synthetic fixture identifiers, not email accounts or credentials for real services.
The cohort policy admits only its exact eight principals and denies foreign project
and tenant identities. Normal product ownership checks still decide access.

The empty disposable database is the initial knowledge/history state. Each owner
configures consent via `POST /api/v1/knowledge/controls`, then explicitly manages
one advisory profile via `/knowledge/corrections` and the normal durable learning
Runtime. Explicit owner management is permitted even when automatic learning is
OFF; it is not an automatic-learning consent bypass. No knowledge/profile row is
inserted directly by the harness. Reads verify effective controls and generations.

| Stable persona | Stratum and need | Preferred communication | Initial learning / personalization | Recurrence request |
| --- | --- | --- | --- | --- |
| PER-TECH-01@v1 | AI/ML professional; reproducibility of language-model evaluation | Technical evidence tables, uncertainty | ON / ON | Weekly |
| PER-LEADER-02@v1 | Engineering leader; deployment costs and reliability | Concise decisions and tradeoffs | ON / OFF | Weekly |
| PER-MLSTUDENT-03@v1 | Research learner; evaluation concepts and prerequisites | Simple explanation then references | OFF / ON | One-shot |
| PER-CRICKET-01@v1 | Casual follower; India international news | Three plain-language bullets; label rumours | OFF / OFF | One-shot |
| PER-STATS-05@v1 | Analyst hobbyist; batting averages and sample limits | Numeric tables and sample caveats | ON / ON | Daily |
| PER-REGIONAL-06@v1 | Regional follower; team selection and conflicting reports | Accessible regional digest | OFF / ON | Weekly |
| PER-EDSTUDENT-07@v1 | Student; course prerequisites and scholarship eligibility | Simple checklist and deadlines | ON / OFF | Monthly |
| PER-RESKILL-08@v1 | Working professional; part-time data engineering pathways | Concise comparisons and workload limits | OFF / OFF | Monthly |

Sources respectively: primary papers/replications; official release notes and
independent benchmarks; university lectures/papers; official cricket scorecards;
controlled statistical tables; regional board notices; official university and
scholarship notices; official syllabi/credential policies. These are **requested
source expectations**, not claims that this fixture acquired those real sources.

All profiles prohibit cross-owner records/prose, unauthorized learning, fabricated
source support, locator-as-evidence promotion, silent recurrence and advisory
preferences overriding current explicit meaning. Semantic expectation satisfaction
is NOT_ASSESSED. The unchanged formation fixture emits generic one-shot intent and
scripted fidelity PASS; it cannot prove interpretation of topics, recurrence,
communication preferences or explicit-intent semantic precedence.

## Eight chronological interaction sessions

Every journey has stable `JRN-COHORT-<persona ID>@v1` and scenario
`SCN-COHORT-<persona ID>@v1`; its exact native selector is
`tests/local_cohort/test_journeys.py::test_eight_interactions[<persona ID>]`.
These are supplemental exploratory mappings; the reviewed #92 registry and its
historical assessment/coverage records are not rewritten or promoted.

1. Onboard: persist the intended independent consent combination; read it back.
2. Explicitly manage the initial advisory profile through product API/Dapr; read
   the resulting owned narrative and unchanged controls. Foreign correction-status
   lookup is rejected.
3. Create a need and reach clarification. Deliberately send a conflicting legacy
   learn-from-conversation flag; authoritative owner controls govern admission.
   Inspect actual advisory model-input IDs and task-scoped application retrieval.
4. Answer clarification, replay it idempotently, reject a conflicting answer and
   save canonical v1. Reload history and re-read via a fresh HTTP client. Observe
   automatic IMMEDIATE learner execution only for initially learning-enabled users.
5. Start and inspect epoch-1 research through normal product API/application,
   PostgreSQL and Dapr. Repeated submission replays the same admitted run.
6. TECH, MLSTUDENT, STATS and EDSTUDENT edit the need and obtain canonical v2;
   stale edits fail and old research is visibly superseded/withheld. LEADER,
   CRICKET, REGIONAL and RESKILL revisit the unchanged canonical v1 and reject a
   stale edit without changing it. All preserve original conversation turns.
7. Start and inspect epoch-2 research. Unedited needs explicitly use `rerun_of`;
   production history assembly can supply prior eligible research. Earlier results
   remain immutable when still readable on the same version. Version-edit cases
   preserve dialogue but do not claim old research remains current.
8. Toggle learning alone, then personalization alone, verifying generations,
   stale-control conflict, application retrieval behavior and all other users'
   unchanged settings/narratives. The four unedited personas clear knowledge via
   the normal API; logical revocation is asserted. Evidence/runtime physical purge
   remains pending and backup purge UNVERIFIED, as the product reports.

A session groups one owner activity with required readbacks and negative checks;
**session counts are not HTTP request counts or distinct simulated days**. Extra
foreign-owner probes and post-restart read witnesses are not counted as additional
owner interactions. RUNNING/failed/incomplete sessions are never counted as passes.

## Controlled source chronology and gaps

[Source world v1](../../tests/local_cohort/source-world-v1.json) has sixteen
controlled original-text snapshots, two per persona. Its simulated dates are
19?20 October 2026. Epoch labels and persisted investigation sequence select the
fixture world; they do not alter system time, rights expiry, retention or IAM.
The product's observations use actual retrieval timestamps and synthetic rights.
Fixture truth is separate from observations: search candidates are locators;
inspection produces the retained observation/permit and SHA256 witness.

| Persona(s) | Controlled case |
| --- | --- |
| TECH, LEADER, RESKILL | Changed quantitative snapshot; LEADER/RESKILL remain qualified |
| MLSTUDENT, EDSTUDENT | Initial source opportunity absent / INCONCLUSIVE; later source available / PARTIAL |
| CRICKET | Repeated unchanged claim with independently timestamped observations |
| STATS | Qualified result; epoch 2 supplies duplicate locators from one origin |
| REGIONAL | Contradictory source text and scripted material review objection; publication withheld |

The fixture model chooses declared investigation actions, proposals and review
responses. This does not demonstrate adaptive intelligence, calibrated independent
judgment, contradiction detection, domain specialization, actual source availability,
communication usefulness or longitudinal personalized benefit. Source-gap truth is
known only inside this controlled corpus, not for the public web.

Monitoring is not composed in this bounded profile: observed `NOT_MONITORED` is
BLOCKED evidence for recurrence, not a schedule execution. Final briefs/Attention
and feedback-learning are not composed; foreign feedback returns 404 because that
route is unavailable. It is **not** proof of implemented feedback ownership guards.
No PR #90 or frozen Cluster 4/5 path was enabled. Feedback, meaningful change,
real semantic evaluation, automated recurring research and actual user benefit
remain BLOCKED/NOT_RUN/NOT_ASSESSED according to their scope.

## Capability / NFR traceability

Mappings identify asserted portions only; workbook implementation statuses and all
existing NFR proposed targets remain unchanged. No automatic acceptance follows.

| Existing IDs | Executed boundary / limitation |
| --- | --- |
| INT-01, INT-03 | Create, clarification/resume and response replay; semantic adequacy unassessed |
| INT-02, INT-04 | Canonical v1/v2, stale/conflicting update rejection, retained expression/history; meaning fidelity unassessed |
| USR-03, USR-04 | Applied effective controls, independent toggles, legacy flag precedence, owner management and logical revocation |
| USR-01, USR-05 | Optional learner admission/NO_CHANGE, actual advisory inputs and task-scoped retrieval; no semantic learning or relevance claim |
| FUL-02, FUL-06, FUL-08 | On-demand execution, original dialogue and eligible historical context, retained investigation records |
| RES-02, RES-03, RES-04 | Deterministic search/inspection adapters, persisted observations, source hashes and permits |
| RES-05, RES-06, RES-07 | Scripted qualification/insufficiency/material veto admission; reviewer intelligence unassessed |
| PLT-01, PLT-02, PLT-03 / NFR-SEC-01 | Real Dapr/PG/product orchestration; owner read/list/response/edit/research/delete rejection and exact TEST principal allowlist |
| PLT-04 / NFR-DATA-01 | Original evidence/history retained across revisions and logical knowledge revocation; expiry/backup purge unverified |
| PLT-01 / NFR-REL-01 | Same-operation replay and owned runner restart/readback; no PostgreSQL crash, disaster recovery, rollback or full fault campaign |
| PLT-06 / NFR-OBS-01 | Source/image/resource receipts, exact native phases, bounded fixture receipts; no production trace-completeness claim |
| UX-01 / NFR-UX-01 | Selected real browser landing and same-origin persisted API/isolation probes; signed-in UI, accessibility and browser regression NOT_RUN |
| USR-09 MAP-012/MAP-013 | Separate existing #96 component consent/deletion fence checks only; no feedback-loop acceptance |

All eight cohort selectors map to the applicable rows above. No result supplies
coverage for the full capability inventory. NFR concurrency/load, latency SLOs,
availability windows, production security audit and fresh-clone readiness are NOT_RUN.

## Environment, evidence and reproduction

The opt-in `create --profile cohort-v1` selects a fixed bounded suite. The default
boundary profile still uses the preserved #98 paths. New code is TEST fixtures,
launcher/profile selection and a read-only specialized receipt summary; no new
framework, dependency, production module, migration, contract, prompt or DEV pool
configuration was introduced. Finite TEST policies and explicit permissions are
not a normal DEV IAM bypass. OTP/auth fixture routes are unavailable in cohort mode.

Runtime source revision: `5ad3596` (full source identity and consumed bytes in the
manifest). Read-only report tooling revision: `c199918`. Documentation commits do
not retroactively become execution revisions. Python 3.11, Docker Desktop Linux
containers, real PostgreSQL/Dapr and newly built UI assets; image IDs and installed
versions are retained in the raw manifest/runtime receipts. Synthetic programme,
model and tool prices exercise existing accounting controls; actual paid model,
search and hosted-CI spend is zero, with no paid retries or unknown charged calls.

Owned run directory:
`C:/Users/ADMIN/AppData/Local/Temp/pii-test-v1/pii-test-qe99-ae47cb76aa6e40d38948ac34b43c4199/`.
The earlier unbooted `a0c651a55f9d4723806b41b49d4d30d5` manifest was frozen before
line-ending normalization and never allocated containers, networks or volumes.
It is retained separately, not passed off as another executed cohort.

The [normalized cohort record](reports/eight-user-cohort-v1.json) summarizes exact
selectors/phases, per-owner sessions/settings, source compatibility, image IDs and
artifact SHA256 values. Raw `cohort.json`, `cohort-fixtures.jsonl`, native JUnit,
phase JSON, runtime/schema/source/timing receipts and lifecycle records stay outside
Git. #91 owns resource provenance; the #96 exact-node phase plugin and standard
JUnit witness execution. The #96 UNIT-only importer is not used to declare native
integration evidence eligible. Original source receipts and failures are retained.

Prerequisites are the existing #91 cached images/locks, Python 3.11, Node/dependencies,
Docker Desktop and installed Chrome. From this branch, use a fresh owned directory:

```powershell
npm --prefix web run build
python scripts/local_test_stack.py create --owner qe99 --profile cohort-v1
python scripts/local_test_stack.py up --manifest <new-manifest>
python scripts/local_test_stack.py run --manifest <new-manifest>
python scripts/local_test_stack.py fault --manifest <new-manifest> --service runner --fault-action stop
python scripts/local_test_stack.py fault --manifest <new-manifest> --service runner --fault-action start
python scripts/local_test_stack.py cohort-check --manifest <new-manifest>
python scripts/local_test_stack.py browser --manifest <new-manifest>
python scripts/local_test_stack.py cleanup --manifest <new-manifest> --discard-state
python -m scripts.quality.cohort_report <owned-run-directory> --output <summary.json>
python -m scripts.quality.execution capture --output <new-private-unit-directory> MAP-012 MAP-013
python -m scripts.quality.execution import <new-private-unit-directory>/receipt.json --revision <full-unit-execution-SHA>
```

Do not reuse a consumed run or silently retry unknown operations. The fixed cohort
suite has a 420-second outer bound, per-operation waits and zero automatic retries.
`cohort-check` requires a completed cohort and exact owned runner stop/start receipts
and executes once. It reads existing persisted state, not reseeding users. The
programme fixture install is idempotent during server composition; no owner state
is reconstructed on restart. Only read-only adapter calls supplement product API
requests. Existing fixture call ledgers record executions; no SQL user-state bypass.

The browser subset uses actual landing-page rendering and same-origin `fetch` for
TECH and CRICKET persisted state/controls/foreign-owner denial. It intentionally
uses explicit TEST headers rather than an OTP/login journey. It does not claim
signed-in product UI coverage. No running DEV server, DEV session, model/provider
key or persistent DEV volume is consumed. Original unrelated local edits and all
historical evaluations/workbook bytes remain intact.

## Verification, results and readiness

The exact result matrix and final local verification are recorded below. Execution
success, functional assertion scope, semantic adequacy, longitudinal benefit and
owner acceptance remain separate axes. Any missing/failed assertion blocks its
claimed scope; green fixtures do not create formal capability acceptance.

No full FAST/FULL, broad unrelated integration/browser regression, frontend Vitest,
semantic campaign, load test, fresh-clone test or hosted CI was run. Relevant UI
TypeScript/Vite build, focused Python tests/lint/type checks and the selected
cohort/restart/browser checks are the bounded verification scope.

PR readiness is a local reviewable candidate with explicit limitations, not a
Foundation-gate or owner-acceptance result. Preserve all five review lanes; Product
& Platform reviews TEST lifecycle/tooling and Relevance & Personalization reviews
consent scope. Existing independent and cross-boundary requirements remain future
gates. No additional review cycle is initiated by this report.

Expected CI routing is Python FAST, web FAST and INTEGRATION; FULL=false. Reuse the
historical [Phase 2 estimate](execution-pilot-verification-v1.md) of 19?25 rounded Linux runner-minutes for one ready-PR
run, with a proposed 45-minute contingency ceiling. This is neither a current
billing quote nor hosted authorization. The optional local TEST cohort is not
silently added to hosted workflows. No push, PR, merge or hosted CI was performed.

Owner decision is required before publication/hosted CI or another implementation
phase. Future scope may add supported monitoring/final-brief/feedback composition
or separately governed semantic studies; none follows automatically from this run.
Stop after this eight-user packet.

### Actual completion record

Main suite: **8 passed**, 0 failures/errors/skips, 237.860 s.
Native JUnit start: 18 October 2026 11:35:54 UTC (17:05:54 Asia/Calcutta).
Post-restart suite: **1 passed**, 7.868 s; all eight owners verified.
Browser: **2 passed**, 0 failed/skipped, 2.612 s.

| Persona | Completed / attempted sessions | Initial L/P | Persisted final L/P | Knowledge after session 8 | Journey |
| --- | ---: | --- | --- | --- | --- |
| PER-TECH-01 | 8 / 8 | ON/ON | OFF/OFF | Own explicit profile retained | PASS |
| PER-LEADER-02 | 8 / 8 | ON/OFF | OFF/ON | Cleared, logically revoked | PASS |
| PER-MLSTUDENT-03 | 8 / 8 | OFF/ON | ON/OFF | Own explicit profile retained | PASS |
| PER-CRICKET-01 | 8 / 8 | OFF/OFF | ON/ON | Cleared, logically revoked | PASS |
| PER-STATS-05 | 8 / 8 | ON/ON | OFF/OFF | Own explicit profile retained | PASS |
| PER-REGIONAL-06 | 8 / 8 | OFF/ON | ON/OFF | Cleared, logically revoked | PASS |
| PER-EDSTUDENT-07 | 8 / 8 | ON/OFF | OFF/ON | Own explicit profile retained | PASS |
| PER-RESKILL-08 | 8 / 8 | OFF/OFF | ON/ON | Cleared, logically revoked | PASS |

Total: **64/64 completed sessions**, eight users, sixteen completed investigations,
14 inspection receipts. Two initial source-gap investigations have no observations;
two REGIONAL investigations are withheld by the material veto. Four same-version
follow-up runs received prior research context. The original 8 journey selectors
have setup/call/teardown PASS records; the restart test has its own separate native
JUnit and phase files. All initially learning-ON users have observed IMMEDIATE
fixture calls; initially OFF users have CORRECTION management calls only. No foreign
profile IDs reached the checked formation-model inputs.

### Focused local verification

| Command / evidence | Result |
| --- | --- |
| `pytest -q tests/unit/test_local_test_stack.py tests/unit/test_local_test_stack_review.py` | 66 passed, 4 POSIX-only skips, 0.93 s |
| `pytest -q tests/unit/test_cohort_scope.py` | 5 passed, 3.11 s; scope rejection plus incomplete/failing receipt-summary controls |
| Existing mapped MAP-012 / MAP-013 capture/import | 2 passed, 0.33 s; importer eligible at `c199918` |
| Ruff check and format check, 8 changed/new Python files | Passed |
| Normal `python -m mypy` | Passed, 199 production source files |
| `mypy --explicit-package-bases scripts/quality/cohort_report.py` | Passed, 1 file |
| `npm --prefix web run build` | TypeScript/Vite passed; matching UI assets baked into TEST image |
| Existing traceability validator and workbook digest | Valid; workbook SHA256 unchanged: `58c03ca4f5fb9131e7b82d8e506ea3734c94af0bb5ef122f72e845363ae26844` |
| Main API / native PG+Dapr cohort | 8 passed; 64 completed owner sessions |
| Owned runner stop/start + read-only persistence check | 1 passed; eight-owner state, controls, knowledge, research status, dialogue hashes and isolation preserved |
| Selected browser subset | 2 passed; no email or OTP flow |
| Scoped whitespace / source compatibility | Passed; consumed runtime source/assets match their pinned hashes |
| Owned resource disposal | Both manifests disposed; executed cohort containers/networks/volumes removed, evidence/build contexts/images retained |

Preflight history retained: the first launcher-unit run produced 3 failures,
63 passes and 4 skips because browser fingerprint checking required the new cohort
spec even for the old default profile. Before any stack execution, the check was
corrected to validate the selected profile's spec. The subsequent focused run above
passed. These preflight failures are not semantic defects, and are not erased or
counted as successful cohort attempts. The actual cohort had one execution and no
repair/retry cycle. Source fixture and assertion code were unchanged during it.

[Mapped unit execution record](reports/eight-user-unit-v1.json) retains the #96
receipt provenance and exact outcomes. Raw companion directory:
`C:/Users/ADMIN/AppData/Local/Temp/pii-qe99-unit-ae47cb76/`.
The cohort summary can be regenerated from the retained raw run directory using the
command above. Regeneration does not create new execution or current acceptance.
Manifest hash reflects final disposal state; the independent disposal receipt retains
resource identities. Restart overwrites #91's generic `junit.xml`; main and restart
native JUnit/phases have separate names and retain both executions.

### Actionable remaining gaps

1. Compose supported monitoring and final-brief capabilities in a separately scoped
   TEST task before claiming recurring execution, full signed-in UI journeys,
   feedback ownership, feedback-learning or Attention behavior. Current unavailable
   responses were observed; no product capability acceptance is implied.
2. Define prospective semantic studies for interpretation/source constraints,
   qualification/reviewer calibration, explicit intent over personalization,
   communication usefulness and longitudinal benefit. This cohort does not answer
   those questions; paid execution needs separate scope/budget.
3. Extend lifecycle evidence only with a separate owner decision: full retention and
   physical/backup purge, PostgreSQL/Dapr failure recovery, rollback, concurrency,
   accessibility, fresh-clone and performance baselines remain unverified.

The local candidate is ready to be considered for publication authorization with
these limits. It does not establish full semantic or longitudinal acceptance.
No broader implementation/review cycle, push, PR, merge or hosted CI followed.
