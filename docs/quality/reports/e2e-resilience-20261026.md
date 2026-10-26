**Closure follow-up:** [Independent review, narrowed quote policy v0.2 and local
DEV manual-acceptance preparation](e2e-resilience-closure-20261026.md). The results
below retain the original candidate's source/receipt attribution. Its broader
ASCII-whitespace quote policy was subsequently narrowed after independent review;
it must not be treated as the final reviewed implementation.

# Research-to-brief boundary resilience — 26 October 2026

Engineering candidate under [Issue #102](https://github.com/suyog19/personalized-information-brief/issues/102),
[Issue #104](https://github.com/suyog19/personalized-information-brief/issues/104) and
[Project #4](https://github.com/users/suyog19/projects/4). This extends the existing
[11-NFR inventory](../nfr-v0.1.json); every target remains PROPOSED and formal
evidence NOT_RUN. No SLO, capability acceptance or live acceptance is inferred.
The October 17 strategy's evidence separation is retained as described in the
[existing QE source review](../README.md#authority-and-source-review).

## Revision and operating boundaries

Initial clean checkout: `feat/research-e2e-diagnostic-profile` at
`58b09f1b5658c19df47fb88d3a8f5064df6dea6e`. Work is on
`fix/e2e-boundary-resilience`, same base plus the reviewable working diff.
The [source manifest](e2e-resilience-20261026-source.json) identifies the exact
implementation bytes and native TEST snapshot digest.
Source-manifest SHA256: `103ed52bf5047c966e77a5791603c8e71e3bb2296851dd531f7329e290c46ccb`.
Receipt-index SHA256: `a66a03cc0ca8beba4d0ec7b33619b86ed7d93d76b652cbfe134f161eaf2e0f27`.
Neither `main` nor `sj-integrated` was substituted for that base.

Read-only installation inspection identified project `pib-dev-eb623b6bf9eb`, image
`pib-dev-eb623b6bf9eb-runtime:world-review-authority-v0.1`, immutable image ID
`sha256:d8d4ebbd7c80784c9f3ac596f2737f25a7a39194c2e94fdaa8873bd4664a1e6b`.
The installed `world_authority.py`, `brief_composer.py` and
`discovery_metadata.py` hashes match this checkout's unchanged prior-fix files.
This candidate is **not deployed**. Retained-evidence diagnostics used read-only
database transactions and emitted only bounded engineering projections. No IAM
principal/session was fabricated and no model/provider/DEV research was dispatched.
No financial record, historic receipt, frozen corpus, migration or credential changed.

## A. Root causes and retained evidence

* Attention: `assess_attention` passed the first review to `validate_attention`,
  whose independent veto raises `ValueError`. There was no Attention correction
  path. `ResearchExecution` retained the research and rethrew, recording a generic
  `attention.failed` event without the rejection category. Research correction
  operates earlier and cannot repair a downstream Attention proposal.
* Quote: `validate_briefing_references` required literal substring membership.
  In `res_01c15f96960ea687bfbe337eeb15e0fc`, `assessment_google_cloud` omits four
  additional LF characters present in the inspected source passage. Token sequence,
  punctuation and order match. Quote SHA256
  `1a5e42a7fb655e50f7e3a201d1162f9ef6361a1c803bf9ad455696a26c6ffb1f`;
  retained observation excerpt SHA256
  `f20258f5abb53dad442f17b6ea3bbe361024dc016383f2b53b9cf6a4d7dd2b48`.
  These identify originals, not rewritten evidence or a fabricated review acceptance.
* `res_d76f74fb01813d646cfcadd1606dec03` retains its FAILED terminal record and
  usage, but its operations/events/completion are absent in the current store.
  A brief follow-up check found one Attention admission and content-free audit
  events (14 successful model operations), but zero retained Attention review
  bodies. The owner knows of no other retained report. The reported caveat-scope
  objection cannot now be independently adjudicated from that record. Equivalent synthetic regressions test the failure class; they do
  not establish that the historical reviewer was correct or that a real model
  would correct this exact case. No retention rule was bypassed to reconstruct it.

The owner clarified the incident: research review accepted six findings as a
qualified update, Attention proposed communicating them, and independent Attention
review said two performance caveats must cover both latency and architecture.
`test_six_qualified_findings_share_two_performance_caveats_after_review` constructs
six supported findings and those two shared caveats. It demonstrates both fresh
acceptance after union-scope correction and persistent independent rejection.
This is an authored representative oracle, never an exact historical replay or
real-model semantic judgment.

Retained terminal snapshots confirm that none of the five runs exhausted its
20-call, 500,000-token or USD 3 ceiling (no current Runtime cost reservation):

| Run prefix | Model calls | Tokens | Recorded cost USD |
| --- | ---: | ---: | ---: |
| `res_94460a4f` | 15 | 256,972 | 0.621232 |
| `res_c207655d` | 6 | 73,826 | 0.172580 |
| `res_743bc1a3` | 12 | 209,535 | 0.513198 |
| `res_d76f74fb` | 14 | 280,691 | 0.693550 |
| `res_01c15f96` | 9 | 120,867 | 0.295390 |

These are retained usage projections, not new charges or authority to reconcile
historical financial records.

Existing qualification policy already requires complete source wording and
evidence-grounded applicability, including shared/comparative caveats. A reviewer
objection is neither evidence nor authority to strengthen a claim. The correction
prompt explicitly permits a supported alternative after examining the objection;
fresh independent review and structural validation remain binding.

Earlier fixes remain in this base and are verified through their existing tests:
[Composer date handoff](../../implementation/approved-qualification-rendering-v0.1.md),
[discovery metadata](../../implementation/discovery-metadata-recovery-v0.1.md), and
[World allocation authority](../../implementation/world-review-authority-v0.1.md).

## B. Focused blocking-condition map and NFR traceability

| NFR | Existing requirement | Clarification in this candidate |
| --- | --- | --- |
| NFR-RES-01 | Bounded external-dependency degradation without false success | Optional metadata and verifiable ASCII layout differences must not discard viable evidence; integrity/rights gates remain mandatory |
| NFR-REL-01 | Crash/restart recovery and idempotent replay | Separately measure one bounded in-run correction with fresh independent review; no equivalence to crash recovery |
| NFR-OBS-01 | Trace completeness and stalled-stage visibility | Reuse receipts/events to record rejection category, correction admission/attempt/result and final delivery outcome |
| NFR-UX-01 | Accessible interaction and uncertainty/error comprehension | Distinguish supported delivery, no change, inconclusive evidence, technical failure and reviewed findings blocked before final publication |

| Boundary / code | Class and current handling | Existing NFR / clarification |
| --- | --- | --- |
| Discovery adapters: `adapters/research_tools` metadata normalization | Missing optional titles and malformed individual candidates are non-material; retain valid locators and known charges. Failed acquisition remains a tool outcome for adaptive alternative selection. | RES-01: explicit optional-metadata tolerance; existing deterministic metadata tests |
| `core/research.py::validate_briefing_references` | Missing observation/provenance and changed quote text are mandatory rejection. ASCII SPACE/TAB/CR/LF runs are layout-only for passage membership. | RES-01: narrowly clarify layout tolerance; quote regression module |
| `agents/research/agent.py` / `world_authority.py` | Required application allocation pool supplied to synthesis and independent review; foreign IDs/authority mismatch reject. Allocation grants no factual or publication authority. | REL-01 / SEC-01: complete handoff; existing World authority regressions |
| Research independent review / `bootstrap/research_execution.py` | Mandatory material veto remains; existing v0.2 research correction retains evidence, checks resources and re-reviews once. | REL-01: bounded in-run correction is separate from crash/restart recovery |
| World reconciliation / PostgreSQL commit | Owner/version/identity conflict and independent rejection still prevent canonical commitment; already admitted evidence does not grant World authority. | SEC-01 / REL-01: unchanged; native World and final-brief tests |
| `agents/research/attention.py::assess_attention` | One correction only for cited MATERIAL OMISSION/OBLIGATION/CONSOLIDATION/RELEVANCE objections. CRITICAL, PRIVACY, missing/foreign context and structural invalidity remain terminal. Unsupported or empty rejection is not automatically repairable. | REL-01: correction/admission/re-review; RES-01: preserve qualified findings |
| `bootstrap/research_execution.py` Attention handoff | Current call/step headroom plus unchanged Runtime token/cost/programme reservations; explicit refusal for unavailable capacity. Advisory privacy wrappers with unknown call envelope decline repair. No ceiling increases. | COST-01 / PERF-01 / SEC-01 support REL-01 |
| Composer / independent Fidelity / `core/final_brief.py` | Reviewed selected findings include required date qualifications. Unrenderable content and independent Fidelity veto still withhold; no rejected/unreviewed revision reaches final persistence. | REL-01 / UX-01: qualified delivery or explained withholding |
| `adapters/postgres/final_briefs.py` / brief service / inbox | Durable reviewed composition, selection/rights/version checks, exact replay and owner-scoped retrieval remain mandatory. | REL-01 / SEC-01: native journey tests |
| Existing receipts/events and `application/services/research.py` | Correction requested/started/completed/failed/declined events retain categories and review fingerprints. `attention.failed` records stage, actual port code or review veto, research disposition and no-publication outcome. Public projection adds only an authorized stopping-stage marker. | OBS-01: failure/recovery decisions; UX-01: reviewed findings blocked downstream differ from technical failure or no news |

## C. Implemented corrections and review limits

* `agents/research/attention.py`: reuse the existing proposal/reviewer requests,
  ModelPort and validation. Correction gets the complete cited review, unchanged
  admitted context and original proposal; fresh review sees the revised proposal
  and full context. Distinct `:correct` / `:correct-review` operation identities
  reuse existing durable receipts. Only the accepted final pair forms the decision.
* `application/research_capabilities.py`: pin the new optional correction contract
  for Admin-admitted Attention even without a historical programme feature reference;
  accept legacy snapshots without inheriting correction from a newer envelope.
  Current Admin enablement and immutable historical pins still govern availability.
* `application/attention.py`: pass correction admission/event callbacks and bind
  `attention-correction-v0.1` into the existing request/replay fingerprint.
* `bootstrap/research_execution.py`: pin correction and quote-policy versions on
  new admissions, check remaining headroom, preserve durable replay, and record
  content-free correction/failure events with deterministic event timestamps.
* `core/research.py`: collapse only ASCII SPACE/TAB/CR/LF runs for membership
  comparison. Do not join tokens, change case/punctuation, normalize Unicode,
  remove zero-width characters, rewrite originals, or change digests/rights checks.
* `application/services/research.py`, `web/src/ResearchResult.tsx`,
  `web/src/research-api.ts`: distinguish reviewed research blocked at Attention.
  Existing explicit rerun eligibility recognizes the two corrected boundary
  versions while still requiring exact settlement, allowed failure class and
  current owner/version/rights. Reads never dispatch a retry.
* Native/unit/browser tests add correction, binding veto, quote-integrity,
  authorized outcome projection and rerun controls. The active-source drift
  expectation in `test_missing_information_study.py` includes `core/research.py`;
  frozen manifests and paid preflight refusal remain unchanged.

Author self-challenge (Codex; NOT_INDEPENDENT): checked disclosure, authority,
replay timestamps/identities, false repairability, correction-review separation,
capacity refusal, quote transformations and rejected-publication paths. The change
adds no agent/framework/service or canonical semantic authority. Cross-lane review
through the existing five capability lanes remains pending;
this report does not substitute for independent engineering review.

## D. Regression and executable evidence

Final engineering results (all unpaid; [machine-readable receipt index](e2e-resilience-20261026-checks.json)):

- Full Windows unit suite: **3,027 PASS / 67 platform-prerequisite SKIP / 0 FAIL**,
  93.99 seconds. Nine warnings include existing serialization warnings and JUnit
  record-property warnings. After the final native-only fixture clarification,
  its two unit controls also passed.
- Native Dapr/PostgreSQL: **11 distinct selected journey scenarios have final PASS
  outcomes**. Snapshot v2: 9 PASS / 2 fixture FAIL, 376.15 seconds; targeted
  snapshot v3: both corrected fixtures PASS, 41.41 seconds. Production source bytes
  are identical in these two snapshots; initial FAIL receipts remain retained.
- Selected PostgreSQL integration modules: **50 PASS**, 82.14 seconds.
- Frontend: **162 PASS** across 14 files; TypeScript/Vite build **PASS**. Chrome
  Playwright: **3 PASS**, including 360/1440px existing research views and the new
  reviewed-without-final-publication message. These use synthetic API routes.
- Ruff check/format, Linux-target mypy (278 source files), and `git diff --check`:
  **PASS**. Registry validation: **PASS**, 11 NFRs, zero current registry passes;
  existing gaps plus one context-only evidence warning are retained.

These results establish deterministic cooperation and refusal paths, not semantic
quality, functional acceptance, an accepted NFR baseline or production readiness.

| Historical failure / required negative | Executable reference | Result |
| --- | --- | --- |
| `res_94460a4f…`: required date outside claim reaches Composer, Fidelity still binding | `tests/unit/test_brief_approved_qualifications.py`; native `...[attention]` | PASS |
| `res_c207655d…`: missing optional candidate metadata | `tests/unit/test_discovery_metadata_recovery.py`; native `...[attention]` | PASS |
| `res_743bc1a3…`: allocation authority shared with review; unauthorized context rejects | `tests/unit/test_world_review_authority.py`; native `...[attention-world]` | PASS |
| `res_d76f74fb…`: equivalent caveat-scope objection → one correction → fresh review | `tests/unit/test_attention_correction.py`; native `...[attention-correction-world]` | PASS constructed six-finding + native correction; original exact review unavailable |
| `res_01c15f96…`: four extra LF characters; original text retained | `tests/unit/test_supporting_quote_whitespace.py`; native `...[attention-correction-world]` | PASS retained whitespace diagnosis + unit/native regression |
| Persistent Attention rejection → no composition/publication | native `...[attention-correction-reject]`; correction unit module | PASS |
| Changed words, case, punctuation, joined words, Unicode whitespace → rejection | quote unit module | PASS |
| Missing source / authority; foreign reviewer citations / privacy / CRITICAL veto | quote, World authority, Attention correction modules | PASS |
| Insufficient correction resources → explicit refusal, no successful decision | correction unit module; native `...[attention-correction-resource]`; existing `tests/integration/test_bounded_correction_resources.py` | PASS |
| Qualified and inconclusive findings → review → Composer/Fidelity → durable brief → inbox | `tests/runtime/test_final_brief_workflow.py` partial/inconclusive/Attention/World modes | PASS |
| Repeated information / NO_CHANGE differs from insufficient evidence and technical failure | native World modes (second research); `web/src/Developments.test.tsx`, `ResearchResult.test.tsx`; `web/browser-tests/research.spec.ts` | PASS |

Native selector prefix above is
`tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding`.
Tests use synthetic models/sources/IAM on isolated TEST PostgreSQL/Dapr, never live
semantic evaluation. Original private logs and JUnit receipts stay outside Git in
`local-dev-private/resilience-20261026/`.

Verification commands (host Python is `.venv-ci/Scripts/python.exe`; native runner
is Linux Python 3.11, source mounted read-only with no DEV credentials):

```text
python -m pytest tests/unit -q --tb=short --junitxml=<private>/unit-complete.xml
python -m ruff check src <changed Python tests>
python -m ruff format --check <changed Python files>
python -m mypy --platform linux src
npm test -- --reporter=dot
npm run build
npm run test:browser -- research.spec.ts
python -m pytest tests/runtime/test_final_brief_workflow.py -q -p no:cacheprovider --tb=short -k 'attention or partial or inconclusive or research-veto or correction-persistent'
python -m pytest tests/runtime/test_final_brief_workflow.py -q -p no:cacheprovider --tb=short -k 'attention-correction-resource or research-veto'
python -m pytest tests/integration/test_attention.py tests/integration/test_final_briefs.py tests/integration/test_bounded_correction_resources.py tests/integration/test_world_reconciliation_revision.py -q -p no:cacheprovider --tb=short
```

TEST uses PostgreSQL 17.6, existing native Dapr 1.18.4 images, pinned TEST-only
pytest dependencies, synthetic model/source/IAM adapters and a private Docker
network. No new test framework. The first TEST launcher attempt found missing
local image aliases; existing image bytes were aliased only for TEST. One initial
shell script had Windows line endings and stopped before tests; it was corrected.
All attempts/logs are retained privately. Disposable TEST containers, volumes and
network were removed after verification; image caches and private receipts remain.
The final post-documentation traceability suite passed 45 tests. DEV services still
use the original World-authority image; no deployment occurred.

Initial results retained: 3,006 unit PASS / 2 source-drift expectation FAIL / 67
platform SKIP. After documenting active drift, the focused product/study set
passed 130 tests. Initial native run: 5 PASS / 4 FAIL due to mixed source versions
between parent and workers during edits; fixed-snapshot rerun uses fresh owned
TEST PostgreSQL and Dapr state. Initial frontend run exposed encoding mistakes
introduced while editing two test files; originals restored as UTF-8 before rerun.
The first fixed-snapshot native campaign had 8 PASS / 2 fixture FAIL: the new
World fixture omitted its World proposal, and the reject fixture unnecessarily
admitted World while Admin World was OFF. Those fixture admissions/proposals were
corrected. An older research-veto fixture also permitted a correction whose
synthetic feedback lacked evidence references; its assertion had only checked no
brief. It now uses an authority veto and requires the actual independent REJECT,
not a technical interruption. Snapshot v2 then had 9 PASS / 2 fixture FAIL:
the authority-veto output still labelled itself ACCEPT (its material objection
correctly withheld publication), and the resource fixture still had sufficient
remaining headroom. Snapshot v3 makes the veto explicitly REJECT and consumes
existing correction headroom through an earlier research repair, then verifies
explicit Attention resource refusal. Both cases pass, with no production limit
or publication-rule changes. A subsequent full unit run had 3,026 PASS /
1 stale-derived-report FAIL / 67 SKIP while NFR documentation was being updated;
current coverage reports are regenerated without acceptance promotion.

## E–G. Journey result, remaining risks and live proposal

**The deterministic Research → independent Review → World/Attention → correction
and fresh review → Composer/Fidelity → durable final brief → inbox retrieval
journey succeeds.** Native World modes also verify a second investigation records
REPEATED_INFORMATION / NO_CHANGE, while separate partial/inconclusive cases retain
uncertainty. Rejected research, rejected correction, unavailable resources and
unrenderable composition do not create a final brief.

No live semantic or manual owner browser acceptance, full integration sweep,
fresh-clone readiness, hosted CI or deployment is claimed. All new paid exposure
is **USD 0**. No new acceptance is inferred for the historical five runs.

Demonstrated limitations, ordered by ability to block a usable brief:

1. A real reviewer can still reject a corrected scope, or a genuine unsupported
   claim/rights/authority issue can remain. Publication must stay blocked.
2. Correction may be unavailable because of remaining resources, complete-feedback
   byte bounds or unknown advisory privacy-wrapper capacity. Future request sizes
   are conditional; current atomic financial reservations remain authoritative.
3. The exact historical Attention review is unavailable in the retained store;
   its semantic objection cannot be independently adjudicated here.
4. New correction routing applies only to new versioned admissions. No historical
   decision, failed run, receipt or acceptance is rewritten. This candidate is not
   installed in DEV.

Smallest proposed live acceptance, **requiring separate owner authorization**:
one new owner-triggered public-source research run with World and Attention enabled,
two related performance findings (latency and architecture), shared performance
caveats and a required date qualification, through
research review, applicable Attention correction/re-review, Composer/Fidelity,
durable publication and manual inbox open/reload in the browser. Reuse current
approved models/tariffs and valid source grants; record all operations, prices,
spend and unresolved exposure. Proposed **aggregate and per-run maximum USD 3**,
one run, no automatic rerun or reserve release, and no replenishment of prior
authority. Confirm an unexpired approved programme before dispatch; do not raise
limits to make the scenario fit. A naturally triggered actionable objection is
needed to establish live correction quality; if none occurs, record that aspect
NOT_EXERCISED rather than manufacturing reviewer rejection. Any failure or
uncertain charge stops the scenario and requires a fresh owner decision.
