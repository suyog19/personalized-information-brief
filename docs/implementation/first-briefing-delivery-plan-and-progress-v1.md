# First evidence-backed briefing — delivery plan and progress register

## Team-demo stabilization — 13 October 2026

The owner's latest instruction resumes only stabilization and meeting preparation.
The broader Development/Validation programme remains paused. No paid model/search
calls, semantic prompt/skill improvements, data resets or budget changes occur in
this scope. Formal acceptance remains unconfirmed; PR #73 stays draft/unmerged.

Formatting blockers and bounded unpaid IAM recovery are verified. The material-veto
regression was a false payment-data match in a calculated cost reservation's
fractional digits, not an evaluator approval: the actual isolated failure was
`RESEARCH_EVENT_PRIVACY_DENIED`. Typed numerical telemetry now avoids that false
match; whole numeric card values, credentials and narrative text remain checked.
The full actual PostgreSQL/Dapr suite passes 298 tests with two explicit ownership
skips. The focused integrated suite passes 38, including supported, partial,
inconclusive, material withholding and the selected-run read route.

The owner additionally approved narrowly scoped read-only navigation to an existing
run. The audited RFC 9309 supported result is authorized and demonstrable through
all five Workbench views without changing its failed successor or starting research.
Refresh intentionally requires relogin; the selected opaque URL is preserved.
Final-head hosted CI and browser relogin evidence are recorded in the PR/handoff.
See the [meeting guide](pib-team-demo-2026-10-13.md) for links, startup, limitations,
verified costs and team talking points. The historical baseline below remains
evidence, not the current authorization to continue live testing.

## Latest implementation checkpoint — 2026-10-13

Draft PR #73 implements the integrated adaptive Research Agent and all five
Research Workbench views through the existing authenticated Product API and React app.
Agent #1 semantic prompts, clarification and fidelity behavior remain unchanged.
The earlier [read-only checkpoint](research-workbench-checkpoint1.md) is historical.
Actual offline PostgreSQL/Dapr/API and browser journeys pass with explicitly synthetic
semantic/source/IAM adapters. Real owner OTP authentication, signed workload research
and context allow/deny, original HTTPS source inspection, model execution, persisted
briefing and all five browser views have also been exercised.

**Current status: `LIVE_TESTING_IN_PROGRESS`; owner manual acceptance is unconfirmed.**
The completed six-intent DEV baseline delivered one independently source/summary-audited
SUPPORTED publication, four strict publication failures and one IAM availability outage.
Failed intermediate claims are not counted as supported user results. The first supported
case remained available after navigation and duplicate request handling. General
qualification/citation projection and low-value repeated-inspection improvements are
implemented as research Agent/prompt v0.3; full DEV retest and fresh Validation follow.
See [publication projection v0.3](../research/iteration0-publication-projection-v0.3.md)
and [explicit settled-run successor ADR](../architecture/adr-explicit-settled-research-retest-v1.md).

The owner approved USD30: unchanged Agent #1 USD2 and Research USD28, including USD6
protected manual UAT reserve; Research ceiling USD1.40/run. After the baseline,
35 fresh Agent #1 calls consumed USD0.651090 at conservative configured token ceilings.
Six corrected-schema research runs have USD0.840588 settled actual fees.
The preceding `res_4bdfa5c2a6361c788215253ca40c1373` schema rejection retains
USD0.105736 unknown-charge exposure. Total Research exposure is USD0.946324;
unknown exposure is not called zero spend or refunded. Historical budgets remain untouched.
All ten admitted source pages passed real guarded HTTPS readability checks.

Provider retention/display uses the owner's explicit `OWNER_DIRECTED_PIB_RETENTION`
policy. This records owner direction, not verified vendor contractual permission.
Source grants, financial caps and server authorization remain separate enforced gates.
The signed owner session is retained only in browser memory; no bearer was exported.

All seven hosted jobs passed for
[`64e4b4001f8106d493d10fd021af1333704ca55a`](https://github.com/suyog19/personalized-information-brief/commit/64e4b4001f8106d493d10fd021af1333704ca55a)
in [CI run 38354133479](https://github.com/suyog19/personalized-information-brief/actions/runs/38354133479).
That evidence applies to that exact commit. Final-head checks after the current general
improvements remain pending; PR #73 stays draft and unmerged.

Platform PR #757 is now merged; current DEV policy source includes
`pii.research.execute`. Historical entries below describing it as open are
superseded at source/merge level only. Signed real PII workload allow/deny and
deployment verification are not inferred from that merge. Read-only conversation
diagnostics uses existing `pii.context.read` plus a separate server DEV owner gate;
it does not substitute a generic Runtime grant for research admission.

**Baseline approved in conversation:** 2026-10-09  
**Status:** Active delivery milestone; not completed  
**Owner acceptance:** User's explicit sign-off after manual testing on the normal local browser setup  
**Source of truth:** This document for phase status, blockers and acceptance. Update it in the same PR as material progress, not through untracked verbal claims.

## Goal

From an already accepted CanonicalIntent, the authenticated user can initiate a real, bounded, on-demand investigation, receive an evidence-backed briefing with source links and uncertainties, and return to the result in the existing local browser app. The original Intent is not silently rewritten; one run does not imply recurring monitoring is active.

## Non-negotiable engineering rules

- **Analyze broadly, implement narrowly, verify comprehensively.** Maintain the impact matrix and trace requirements to tests before implementation.
- Every iteration contributes to a complete end-to-end user value slice; avoid framework-first expansion.
- Reuse existing Intent Formation, Runtime, application, IAM, PostgreSQL, User Knowledge and UI.
- No unapproved paid model/search calls. Account for both implementation evaluation and final manual acceptance.
- Differentiate real evidence sufficiency from technical run completion; preserve citation and uncertainty fidelity.
- On edit/delete, fence stale publications, cancel/reconcile work and prevent research resurrection.
- No claiming the milestone is complete until the user personally completes normal-browser tests and explicitly accepts it.

## Phase plan and exit gates

| Phase | Deliverables | Exit gate | Status (2026-10-09) |
| --- | --- | --- | --- |
| 01 Baseline and architecture closure | Reconcile exploratory PR #43, vertical-slice PR #44 and impact/design PR #47; define scope, contracts, acceptance cases | Approved coherent baseline, no critical contradictions | IN PROGRESS |
| 02 Security and lifecycle | DEV IAM research permission, owner-scoped data and retention/purge; version/delete fences | IAM allow/deny, privacy, deletion and retention verified | IN PROGRESS — dormant storage verified; live IAM and lifecycle integration gated |
| 03 Research execution foundation | Exa behind provider-neutral port, durable Runtime operation ledger, cost ceilings and failure tests | Provider/recovery/idempotency/cost test evidence | IN PROGRESS — generic tool recovery verified; concrete provider and launch composition pending |
| 04 Adaptive research intelligence | Bounded LLM-driven investigation, follow-up search, supported findings, sufficiency decisions | Real Development cases with evidence quality and correct abstention | NOT STARTED |
| 05 Briefing and application integration | ResearchOutcome/Briefing, independent fidelity, Product API and durable projection | Complete authenticated API journey, truthful incomplete cases | NOT STARTED |
| 06 Browser experience | Research now, progress, citations, limitation display, refresh/relogin/edit/delete/errors | Normal local web journey ready for user | NOT STARTED |
| 07 Quality and regression | Full CI + DB/Dapr/boundary and semantic evaluations, failure drills, cost report | All hard correctness/privacy gates, no critical regressions | IN PROGRESS — deterministic foundation/regression evidence; semantic and browser acceptance open |
| 08 User manual acceptance | Browser guide and user-performed real tests; fixes/reverification | **Explicit user acceptance** | NOT STARTED |

Phases may overlap where dependencies and risk permit. These phases are **one milestone**, not eight obligatory PRs or approvals.

## Four coherent delivery packages

- **A — Architecture and contracts:** documentation reconciliation, exact versioned schemas, IAM/provider/retention design, impact/acceptance traceability.
- **B — Safe research backend:** persistence, security, Runtime, tools, bounded semantic research.
- **C — Briefing experience:** evidence fidelity, API, UI, user-observable flows.
- **D — Acceptance corrections:** only verified bugs or gaps needed to pass defined gates.

Create focused PRs only as needed; do not auto-merge. Merging is not user acceptance.

## Acceptance scenarios (manual local browser, user-operated)

1. Normal local startup and OTP login.
2. Select existing saved Intent and start Research now.
3. Observe truthful progress and real sourced briefing.
4. Inspect links, support and limitations.
5. Contradictory or insufficient public evidence is handled without fabrication.
6. Refresh/reauth without losing the result or duplicating paid work.
7. Duplicate research initiation handled safely.
8. Edit Intent mid-run; old-version result not labeled current.
9. Delete Intent mid-run; no visible revival or late publication.
10. Documented realistic failure/recovery case through supported local runbook.
11. Preserve existing Intent capture/clarification/edit/delete.
12. Preserve User Knowledge consent, correction, deletion and personalization controls.

**UAT state: NOT STARTED.** These scenarios are acceptance obligations, not results already obtained.

## Cost controls

Use zero paid calls for documentation, static analysis, unit and deterministic integration tests. Before live provider/model calls, verify endpoint/type pricing and maximum call envelope and explicitly obtain one total budget including Development, Validation and user UAT reserve. Track actual and reserved costs per run; never silently replenish.

## Current concrete blockers / unknowns

| ID | Question or blocker | Owner / route | Status |
| --- | --- | --- | --- |
| A1 | Reconcile three documentation PRs and avoid conflicts with old responsibility-oriented wording | PII architecture documentation review | RESOLVED for scoped foundation — accepted ADR preserved; merged #43/#44 reconciled at `270fe0b` |
| A2 | Verify configured provider request/result, costs and ambiguity/recovery semantics | Adapter contract and actual paid operation ledger | IMPLEMENTED/OFFLINE VERIFIED; live execution/reconciliation pending signed IAM; bounded retention/display follows latest owner-directed policy, not a vendor contractual verification claim |
| A3 | Verify exact DEV Platform IAM action/grant for research execution and read; never bypass external policy | Platform IAM authority | PARTIAL — #757 merged and action present in policy source; signed current-workload allow/deny and supported deployment verification remain pending |
| A4 | Specify minimal typed research/evidence/briefing schema and negative fidelity tests | PII owned contracts | PARTIAL — deterministic foundation verified; semantic/provider gates open |
| A5 | Design research data inventory, retention/revocation, and concurrency fences against migration 0011 | PII DB/lifecycle | PARTIAL — storage, authorized cancellation/reconciliation, local worker provisioning and controlled cleanup tested; production/backup policy pending |
| A6 | Verify provider-tool crash windows against operation ledger | Runtime integration tests | PARTIAL — generic TOOL reservation/replay/ambiguity and real worker crash tests verified; concrete Exa contract/reconciliation still gated |
| A7 | Agree live-call budget and reserve some for user's browser tests | User approval | APPROVED in chat 2026-10-13: USD30 total, USD2 fresh Agent #1 ledger plus USD28 Research including USD6 protected UAT; actual spend USD0 |

## Progress log

- **2026-10-09:** Delivery baseline recorded after user alignment. Existing PR #47 contains impact analysis, minimal design, three design resolutions and provider/retention proposal. PRs #43 and #44 remain open; these have not been merged. No research production code, live research calls or user UAT is claimed.

## Historical next action — 2026-10-09, superseded by the current checkpoint

**Phases 01–03:** Follow the accepted scoped routing ADR and [security/Runtime foundation](first-briefing-runtime-security-foundation-v0.1.md). Obtain the supported approved Platform DEV rollout and signed real-workload allow/deny evidence. Complete authorized product launch/read, immutable start-command composition and the concrete provider contract/URL safety/pricing tests using unpaid fixtures. Close coverage/fidelity design and approve a research evaluation/UAT budget before the separate reasoning-loop increment. Production retention remains separately gated; no paid calls or merges are authorized here.

## References

- [Architectural exploration PR #43](https://github.com/suyog19/personalized-information-brief/pull/43)
- [Vertical slice delivery principle PR #44](https://github.com/suyog19/personalized-information-brief/pull/44)
- [Impact and minimum design PR #47](https://github.com/suyog19/personalized-information-brief/pull/47)
- [Minimum technical design](first-briefing-minimum-technical-design-v0.1.md)
- [Three design resolutions](first-briefing-three-design-resolutions-v0.1.md)
- [Provider/contracts/retention proposal](first-briefing-provider-contract-retention-v0.1.md)


## Package A — architecture reconciliation note (2026-10-09)

Inspected the actual branch content of PR #43 (adaptive intelligence exploration), PR #44 (vertical-slice principle) and main's `docs/architecture/application-orchestration-product-boundary-v0.1.md`.

- PR #43 explicitly states that responsibilities **do not** dictate agent count or pipeline, and leaves research topology open.
- PR #44 requires complete end-to-end value and forbids mapping six responsibilities automatically to six agents. It supports, rather than overrides, PR #43.
- The already accepted application-orchestration document says execution is a **graph, not a fixed pipeline**, and keeps business flow separate from Runtime. This is compatible with an adaptive first research run at the principle level.
- **Specific contract tension remains:** its diagrams and responsibility-handoff narrative still imply separate #2 fulfilment planning before downstream execution in some examples. The first one-shot Research Agent must not silently assume #2 is mandatory, or reassign canonical responsibility ownership under an old diagram.
- Proposed resolution: add a narrowly scoped clarification/ADR stating that the first research-on-demand use case is routed by the application orchestrator to a single research agent through the existing Runtime, without changing earlier CanonicalIntent authority. The numbered responsibilities remain **semantic concerns**, not forced per-agent dispatch stages. Preserve existing operational safety and downstream contracts; no broad rewrite.
- PR #43 is exploratory, while PR #44 is a governing delivery principle. Keep their statuses distinct and integrate only after appropriate review rather than merging indiscriminately.

**A1 is PARTIALLY RESOLVED at document-review level; ADR and PR integration remain open.** No implementation authorization, live spending or milestone acceptance is implied.

## Package A progress update — 2026-10-09

- Drafted [on-demand research routing ADR](../architecture/adr-on-demand-adaptive-research-routing-v0.1.md), making clear that numbered responsibilities do not mandate an agent-per-responsibility pipeline. Existing Application Orchestrator and Runtime boundaries remain authoritative. **ADR pending review.**
- Drafted [research contracts review checklist](../contracts/first-briefing-research-contract-review-v0.1.md), including independent evidence fidelity, prompt-injection/URL safety, lineage, retention and provider schema acceptance.
- **A1:** architecture conflict is documented with a narrowly scoped proposed resolution; not yet approved/merged.
- **A4:** minimum contract families identified and cross-boundary review requirements recorded; exact Python schemas and negative tests remain to implement.
- **A2/A3/A5/A6/A7:** still open; no paid calls or production implementation. Phase 01 remains **IN PROGRESS**.

## Package A implementation update — 2026-10-09

- Added `src/pib/core/research.py`: closed, provider-neutral ResearchRun, SourceObservation, EvidenceAssessment, Finding, ResearchOutcome, Briefing types, basic coherence checks, and referential citation closure. No API, database or live execution enabled. This is a **contract foundation only**, not evidence that factual claims have been semantically verified.
- Added `tests/unit/test_research_contracts.py` with deterministic cases for invented citations, unsupported sources, stale Intent references, invalid URLs, inconsistent terminal results and hidden hard-constraint gaps. Tests were authored through GitHub; **local execution/test results not yet verified**.
- External check: Exa's current published pricing shows Fast/Auto Search at $7 per 1,000 requests with up to 10 results; extras/deep and contents have separate pricing. This is a **rate reference, not approval to incur charges**. Verify actual configured request parameters and response-loss/idempotency semantics before paid calls.
- Platform IAM repository candidate `suyog19/suyogjoshi-platform` was identified via repository discovery, but the actual research action/grant is **not verified**. Do not infer from the existing generic Runtime grant.
- **Package A / Phase 01 remains IN PROGRESS.** Contract code is drafted and committed, but provider schema acceptance, static/unit/CI verification, full IAM/retention design and design review remain pending. Zero live research/model calls made.

## CI repair note — 2026-10-09

- Inspected GitHub Actions for the initial contract commit: Fast Python checks **failed** at Ruff F401 (unused `Text` import in `src/pib/core/research.py`); Fast web checks passed. Full Python/runtime/browser checks were skipped because the prerequisite failed.
- Removed unused import in commit `589a830800fd04c9a547596fab2a99ea671d4639`. **The follow-up CI result is not yet confirmed; do not report green verification prematurely.**
- No paid provider/model calls. Phase 01 and Package A remain **IN PROGRESS**.

## Package A verified contract foundation — 2026-10-09

**Implementation reference:** [`a86206dc6055fc2b0f3ef911822cdf91b2eddb38`](https://github.com/suyog19/personalized-information-brief/commit/a86206dc6055fc2b0f3ef911822cdf91b2eddb38). Continued the existing PR #47 branch; no merge or deployment of research capability.

Inspected the latest baseline [Actions run 37887925374](https://github.com/suyog19/personalized-information-brief/actions/runs/37887925374), at `1a59bb0e15a95d6e142e7958d4b6c2bd7abd2179`: Ruff lint passed, formatting failed in `tests/unit/test_research_contracts.py`, and later Python steps did not execute. Fast web checks passed; downstream full suites were skipped. The earlier unused-import fix therefore did not establish green CI.

Reformatted the test file and repaired the general failure class of **structurally admissible artifacts with incomplete evidence closure or provenance**:

- Check assessment references for every outcome finding, including findings omitted from the briefing; resolve competing-source references too.
- Require a supplied supporting passage to be a verbatim contiguous part of its referenced observation's stored excerpt. An unavailable/contentless source or an invented passage cannot support a displayed claim. This checks passage provenance, **not semantic entailment**, source reliability or factual truth. Partial retrieval and exact subpassages remain valid.
- Require an outcome reference for a completed research run; preserve the distinction between technical completion and semantic sufficiency, including completed inconclusive results.
- Reject whitespace-only bounded text and require timezone-aware timestamps. This also prevents mixed naive/aware run times from escaping validation as a Python comparison error.

### Verified local results

Executed on Python 3.14.4, Ruff 0.16.10 and mypy 1.20.2:

| Check | Verified result |
| --- | --- |
| `.venv/Scripts/python.exe -m ruff check .` | PASS |
| `.venv/Scripts/python.exe -m ruff format --check .` | PASS — 338 files formatted |
| `.venv/Scripts/python.exe -m mypy` | PASS — 142 source files |
| `.venv/Scripts/python.exe -m pytest tests/unit/test_research_contracts.py -q` | PASS — 46 tests |
| `.venv/Scripts/python.exe -m pytest tests/unit -q` | PASS — 603 tests |
| `git diff --check` | PASS |

Focused negative coverage includes exact run/outcome/Intent lineage, duplicate artifact identities, invented finding/citation IDs, unrelated existing citations, undisplayed dangling assessments, missing competing sources, fabricated passages, unavailable content, disputed/insufficient support, private-boundary labels, malformed fingerprints, whitespace-only text, missing timezones and terminal/time-order coherence. Positive cases retain partial retrieval, exact subpassages, inconclusive results and JSON round trips. These deterministic results are **not semantic-quality evidence**.

### Remaining risks and blockers

- **Architecture:** reasoning-loop architecture and routing ADR remain pending discussion/review. No loop, agent prompts, tool adapter, API, migration or browser research flow was implemented.
- **Contracts (A4):** schema version/envelope, full required/attempted/met/unmet/unknown coverage representation, bounded launch/usage fields and independent semantic fidelity review still require design closure. Current checks do not prove that hard requirements, contradictions or qualifiers are faithfully conveyed in briefing prose. Provider acceptance of the exact future model-bound schemas remains unverified.
- **Security (A3/A5):** exact deployed DEV research IAM permissions, authorized owner-scoped loading of every supplied artifact, edit/delete publication fences and research-specific retention/purge remain unverified. Matching refs and `information_boundary=PUBLIC` are not authorization. No bypass was added.
- **Provider/recovery (A2/A6):** Exa configuration/pricing and ambiguous-call semantics, operation-ledger crash windows and safe fetch/redirect/address/response-size handling remain open. `HttpUrl` validates URL syntax/scheme, not public network reachability or SSRF safety.
- **Budget/acceptance (A7):** no research model/search spending authorized or initiated in this task. Earlier Intent manual-test allowances are not research approval. Development/Validation semantic evidence and user browser acceptance remain outstanding; HOLDOUT was not inspected.

**Package A / Phase 01 remains IN PROGRESS.** The deterministic foundation is locally verified; live research readiness and milestone completion are not claimed. CI verification is recorded separately below against its exact tested commit.

### Verified GitHub Actions results

[Foundation checks run 37888436634](https://github.com/suyog19/personalized-information-brief/actions/runs/37888436634) completed **SUCCESS** against exact implementation commit `a86206dc6055fc2b0f3ef911822cdf91b2eddb38`:

- Fast Python checks: PASS (Ruff lint/format, mypy, unit tests, unpaid Development corpus inspection and package build).
- Fast web checks and full browser tests: PASS.
- Full Python tests: PASS on Python 3.11 and 3.14.
- Full durable runtime: PASS on Python 3.11 and 3.14, including real disposable PostgreSQL/Dapr failure tests and the unpaid synthetic consent browser boundary.

All seven jobs ran and passed; none were skipped. This supersedes the historical CI repair uncertainty above. These are contract/regression/runtime checks, not research semantic evaluation or real-user research UAT. This register update changes documentation only; its follow-up PR-head checks must be verified independently before claiming that later head is green.

## Research Agent architecture inputs captured — 2026-10-09

- User confirmed prompt-first agentic reasoning, no unnecessary deterministic semantic pipeline, narrative-first semantic knowledge, future RAG-capable knowledge ports, tool/skill-oriented execution, and robust handling of inherently imperfect external information.
- These expectations are preserved in [Research Agent prompt-first and resilience principles](../architecture/research-agent-prompt-first-resilience-principles-v0.1.md). They refine the *design*, not the security and evidence integrity controls.
- Codex updated PR #47 independently: its report records repository-wide Ruff/format, mypy, 46 focused research contract tests, 603 unit tests and full CI at implementation commit `a86206dc6055fc2b0f3ef911822cdf91b2eddb38`. Agent execution, IAM research grant, research retention, semantics and browser UAT remain open. A later branch head may need new CI verification.
- **Next:** reconcile narrative-first domain content with existing typed contract boundaries; prepare focused tool/skill and knowledge port design; verify IAM, research retention and tool crash windows. Do not implement LLM loop before closing these gates.
- Package A remains IN PROGRESS. No paid research calls.

## Autonomous progress — 2026-10-09 (scoped architecture closure)

- Reconciled the user's latest instructions with the routing ADR. The first slice now explicitly accepts a **bounded, prompt-first Research Agent** behind the existing application/Runtime boundaries, without requiring a dedicated Planning Agent or fixed six-responsibility pipeline. This is *not* a permanent multi-agent decision.
- Preserved source-content distrust, skills/tools, narrative-first findings and minimum metadata, future retrieval ports, and layered failure handling in the companion design principles.
- The separate Platform IAM authority could not be confirmed from code search in the candidate `suyog19/suyogjoshi-platform` repository; research-specific permission remains **OPEN**. Do not substitute `pii.runtime.start` for product research authorization without policy review.
- The preceding workflow against head `7194e3d` was still in progress at inspection. This documentation edit has a new head and requires fresh latest-head CI evidence.
- Next permitted implementation: code-only owner-scoped typed storage and deterministic concurrency/retention tests **after** reading the exact existing migration and policy design. No real research execution, model calls, or external search until all release gates close. Package A remains IN PROGRESS.

## Verified dormant persistence and Platform policy inspection — 2026-10-09

**Implementation/design commit:** [`a1a26f23040191d19b620cc464f04704e7593941`](https://github.com/suyog19/personalized-information-brief/commit/a1a26f23040191d19b620cc464f04704e7593941). Continued PR #47 without merging. The earlier entries above are historical; current gates are summarized here and in the blocker table.

Read the accepted routing ADR and prompt-first resilience principles before implementation. The general failure class addressed is **stale, foreign or replayed research content surviving its exact owner/version/lifecycle authority**. Added provider-neutral storage contracts, PostgreSQL adapter and additive migration 0015, using existing PostgreSQL and lifecycle roles. [Persistence and IAM design](first-briefing-persistence-and-iam-v0.1.md) records the full inventory, lock order, conservative non-production deadline, authority boundaries and remaining activation gates.

### Policy evidence

Inspected actual Platform repository `suyog19/suyogjoshi-platform`: main `f55988a66910b36d2b2bc081a656ea793b1f0a37` had no PII policy implementation; dev `ead6fd6fca5484fb93dc8a7e4ee335dea7c8b650` contains the workload-authenticated eligibility policy and merged PRs #754/#756. Its closed action set includes `pii.evidence.expire`, but **no research execution/read action**. See the pinned implementation, API and test links in the design document. Repository inspection is not deployed DEV allow/deny evidence. No generic Runtime grant was substituted and no Platform policy was changed.

### Verified local checks

Executed against implementation commit `a1a26f23040191d19b620cc464f04704e7593941`:

| Check | Verified result |
| --- | --- |
| `.venv/Scripts/python.exe -m ruff check .` | PASS |
| `.venv/Scripts/python.exe -m ruff format --check .` | PASS — 344 files |
| `.venv/Scripts/python.exe -m mypy` | PASS — 144 source files |
| `.venv/Scripts/python.exe -m pytest tests/unit/test_research_contracts.py tests/unit/test_research_persistence.py -q` | PASS — 51 tests |
| `.venv/Scripts/python.exe -m pytest tests/unit -q` | PASS — 608 tests |
| Real PostgreSQL: `python -m pytest tests/integration/test_research_storage.py tests/integration/test_evidence_lifecycle.py tests/integration/test_postgres_tracking.py -q -p no:cacheprovider` | PASS — 23 tests (15 research, 8 existing regressions) |
| `git diff --check` | PASS |

PostgreSQL verification used an isolated `pii_research_tests_v2` database on the existing local PostgreSQL service and a disposable existing Runtime image with current source mounted read-only. No migration was applied to the user's `pii_dev` data. Repeated migration calls also verified migration replay. Credentials were not recorded. Tests used synthetic canonical data and policy decisions, not paid model/search or live IAM calls.

Research tests cover concurrent identical admission/source/publication; conflicting replay; foreign user and tenant operations; cross-run source closure; stale edit token/canonical version; admission and publication racing edits/deletion; late publication/write/re-admission; active-Runtime purge deferral and retry receipts; immutable source/audit/revocation records; denied PUBLIC purge execution; unexpired-data preservation; expiry after a request waits for a tracking lock; and authorized, owner-scoped, idempotent purge. Unit tests prove IAM denial/outage prevents database access. Database privilege checks validate ordinary DML guards and restricted function execution, not resistance to a database superuser. These are deterministic boundary results, not semantic-quality evidence or cancellation crash-window proof.

### GitHub Actions

The architecture baseline at `57b9f55b5c9772749fe9d5aadecbbbea04b42ee6` passed **all seven jobs** in [run 37890117884](https://github.com/suyog19/personalized-information-brief/actions/runs/37890117884). Implementation commit `a1a26f23040191d19b620cc464f04704e7593941` independently passed **all seven jobs** in [run 37891370914](https://github.com/suyog19/personalized-information-brief/actions/runs/37891370914):

- Fast Python checks: Ruff lint/format, mypy, **608 unit tests**, unpaid Development corpus inspection and build passed.
- Fast web checks and full browser tests passed.
- Full Python tests: **720 passed, 134 environment-gated skips**, on each of Python 3.11 and 3.14.
- Full durable Runtime: **228 real PostgreSQL/Dapr tests passed** on each version, including all 15 new research lifecycle tests; both unpaid synthetic consent browser boundaries passed.

No job was skipped. This is deterministic regression evidence, not research semantic evaluation. This subsequent documentation-only register commit has separate PR-head CI; the cited implementation result does not implicitly assert a later head's status.

### Outstanding gates

- **A3:** Platform must settle the research authorization policy and provide deployed signed allow/deny evidence. No live research ingress is enabled.
- **A5/A6:** controlled worker EXECUTE grant/composition, Runtime start/cancel/reconcile and provider response-loss/crash-window proofs remain open. Revocation/purge do not claim cancellation of a running workflow. Pending purge requires a new operation after terminal reconciliation.
- **A5:** production duration, metadata lifecycle, backups/restore suppression and deletion SLA remain unresolved. The dormant 30-day upper bound follows existing non-production evidence retention, not an approved production guarantee. Runtime operation-ledger content has its separate existing lifecycle.
- **A2/A4:** provider contract/URL safety, launch budgets/coverage schema, prompt-first semantic work and independent fidelity validation remain open. Stored reference/provenance closure does not prove factual entailment.
- **A7/acceptance:** no research spending initiated or approved here; Development/Validation research evidence and user browser acceptance remain outstanding. HOLDOUT was not inspected.

**Package A and Phases 01–02 remain IN PROGRESS.** No reasoning loop, new infrastructure/framework, paid calls, research deployment or PR merge. Stop at the external policy/operational decisions above before composing live execution.

## Platform IAM dependency implementation — 2026-10-09

- Documentation PRs #43 and #44 have been successfully squash-merged into `main`, preserving the architectural exploration and vertical-slice development principle.
- Created [Platform IAM PR #757](https://github.com/suyog19/suyogjoshi-platform/pull/757) against platform `dev`: adds only the exact `pii.research.execute` action to the existing trusted-workload/ACTIVE USER eligibility allowlist, with expanded existing positive/negative test cases. This **does not constitute a deployed DEV grant**. IAM is an eligibility authority and PII must also enforce exact owner/resource authorization.
- **A3: IMPLEMENTED IN OPEN EXTERNAL PR, NOT VERIFIED/DEPLOYED**. Must pass platform CI, review and DEV deployment smoke, then verify live allow/deny from the PII workload before research is enabled.
- PR #47 remains unmerged; recheck mergeability and its latest-head CI after bringing merged main documentation into the branch. Do not prematurely merge the research foundation.
- No paid model/search calls and no Research Agent reasoning loop.

## Security and Runtime foundation handoff — 2026-10-09

### Exact implementation references

- Main reconciliation: [`270fe0b45f05c6c135943f728bafd989b3ab01eb`](https://github.com/suyog19/personalized-information-brief/commit/270fe0b45f05c6c135943f728bafd989b3ab01eb) brings main `e3b7b6783302d8676f979f6379d359c87f24c070` into PR #47, preserving merged PRs #43/#44 and the scoped ADR without conflicts. This is branch reconciliation, not a PR merge.
- Foundation: [`ac71cddef198fcfb06329b74924025d239335697`](https://github.com/suyog19/personalized-information-brief/commit/ac71cddef198fcfb06329b74924025d239335697) implements research operation authority, cancellation/reconciliation, local worker provisioning and generic tool recovery on the existing Runtime ledger.
- Retention observability: [`0c1b1d7e6f79c137b2094afbe262de0ee69132fa`](https://github.com/suyog19/personalized-information-brief/commit/0c1b1d7e6f79c137b2094afbe262de0ee69132fa) reports research-only removal as PURGED and unresolved active dependencies as PENDING, with two additional real PostgreSQL cases.
- External IAM candidate: [`134b2a680fbe498b5dea5a962ce4e812dea62e3f`](https://github.com/suyog19/suyogjoshi-platform/commit/134b2a680fbe498b5dea5a962ce4e812dea62e3f), [Platform PR #757](https://github.com/suyog19/suyogjoshi-platform/pull/757), reviewed without changing policy code. Added required `status:no-auto-merge` metadata.

General failure classes addressed: **uncertain external dispatch being repeated or losing reserved exposure**, and **revoked research retaining an active execution, resurfacing content or reporting pending cleanup as complete**. See [the foundation design and limitations](first-briefing-runtime-security-foundation-v0.1.md). Existing Runtime, PostgreSQL, Dapr and IAM remain the only infrastructure; no second engine or semantic research pipeline.

### Implementation, verification and deployment are separate

| Workstream | Implemented/reconciled | Tested | CI evidence | DEV deployment / acceptance |
| --- | --- | --- | --- | --- |
| Platform research eligibility | Exact execute action in open #757 | 126 focused policy tests PASS; trust/ACTIVE USER/null tenant/fail-closed behavior preserved | Product CI and Candidate Validation PASS at `134b2a6` | NOT DEPLOYED by this task; signed real workload allow/deny NOT VERIFIED; Protected approval/review and human dev merge required |
| PII architecture reconciliation | Merged main documents into open #47 at `270fe0b` | No conflicts; prior #47 baseline also green at `36c7d91` | [Baseline run 37892977167](https://github.com/suyog19/personalized-information-brief/actions/runs/37892977167) and foundation CI below PASS | PR #47 OPEN; not merged; no user acceptance |
| Lifecycle and retention | Exact owner/Runtime gate; revoked-run operation denial; authorized status/cancel; bounded reconciliation; narrow local worker provisioning; artifact plus existing ledger cleanup | Real PostgreSQL isolation, races, denied cancellation/recovery, worker privilege and late receipt cases PASS; real Dapr termination case PASS | Foundation CI at `ac71cdd` PASS; follow-up `0c1b1d7` also locally verified | Provisioning/composition code only; user's `pii_dev` not migrated/deployed; production/backup policy UNVERIFIED |
| Tool recovery | Stable action identity/fingerprint, atomic budgets, success replay, bounded envelopes/timeouts, conservative ambiguity and safe diagnostics | Deterministic fake provider; four actual Dapr worker process-crash windows PASS; no second provider call on uncertain replay | Foundation CI at `ac71cdd` PASS | No Exa adapter, real search/model call, research execution registration or research browser flow |

Platform repository DEV head remained `ead6fd6fca5484fb93dc8a7e4ee335dea7c8b650` at inspection. Its workflow permits only the exact current dev head, with environment branch rules excluding feature branches. Deploying the open candidate would require the prohibited unapproved merge or a workflow bypass. Neither was attempted. Green candidate CI does not prove deployed eligibility or satisfy Protected assurance.

### Verified checks

| Check | Result and scope |
| --- | --- |
| Ruff lint and format | PASS; 356 files formatted |
| Mypy | PASS; 150 source files |
| Focused research units | PASS; 68 tests across contracts, persistence and tools |
| All units | PASS; 625 tests |
| Focused PostgreSQL | PASS; **50 tests** across `test_research_runtime.py`, `test_research_storage.py`, `test_evidence_lifecycle.py`, `test_postgres_tracking.py`, including `0c1b1d7` |
| Broad local `scripts/test-local-dev.ps1 -FullRuntime` | PASS; **252 passed, 2 skipped** at the earlier local test stage; later added cases were individually/focally verified and included in implementation CI |
| Focused actual Dapr revocation/cancellation | PASS; 1 additional waiting-workflow case reached PostgreSQL CANCELLED and Dapr TERMINATED; late sources denied |
| `git diff --check` | PASS |
| Platform focused policy | PASS; **126 tests** at candidate `134b2a6` |

The local broad skips are the explicitly disposable PostgreSQL-container and owned-sidecar-process failure drills, for which the ordinary local harness supplies no control references. They execute in CI. Local tests use isolated `pii_local_tests` / `pii_research_tests_v2` data and test-only policy/provider fixtures. The test script now mounts current source/migrations read-only and installs existing test dependencies; it does not pass model/API credentials. No user's normal database migration or production deployment was performed.

### Exact CI verification

[PII run 37895387929](https://github.com/suyog19/personalized-information-brief/actions/runs/37895387929) completed **SUCCESS** at implementation `ac71cddef198fcfb06329b74924025d239335697`; all seven jobs ran and passed:

- Ruff lint/format, mypy, **625 units**, unpaid Development corpus inspection and build.
- Fast web and full browser tests.
- Full Python: **737 passed, 164 environment-gated skips** on each of Python 3.11 and 3.14.
- Full durable Runtime: **258 real PostgreSQL/Dapr tests passed** on each version, including the five added Dapr lifecycle/process-crash cases and local-only skipped drills; both synthetic consent browser checks passed.

Platform head `134b2a6` independently passed [Product CI 37892955240](https://github.com/suyog19/suyogjoshi-platform/actions/runs/37892955240) and [Candidate Validation 37892955426](https://github.com/suyog19/suyogjoshi-platform/actions/runs/37892955426), including the candidate attestation job. These are CI results, not DEV deployment or formal Protected approval. PII follow-up/register commits have their own latest-head checks; the cited result is bound only to `ac71cdd`.

### Remaining gates and next increment

1. **A3 / external release:** complete Platform Protected assurance and human dev merge, then supported DEV deployment and signed allow/deny from the real PII workload. No inferred grant or local bypass.
2. **Phases 02–03 / composition:** implement authorized product launch/read and durable immutable research start command, exact research execution definition/version routing and recovery tests. No reasoning loop or product endpoint is registered here.
3. **A2/A6 / concrete provider:** verify exact tool request/result, maximum pricing, ambiguous provider semantics, SSRF/redirect/address/response limits and provider retention. Generic operation safety is proven with a fake; real Exa behavior is not. Stable logical action IDs must come from durable agent state, never a fresh retry ID after ambiguity.
4. **A5 / operational privacy:** production durations, metadata lifecycle, backups/restore propagation and deletion SLA remain undecided. Local body cleanup and logical fences are verified; complete erasure is not. In-flight remote work can outlive cancellation, and unresolved reserved exposure is retained.
5. **A4/A7 / intelligence and acceptance:** coverage/fidelity design, separately approved research evaluation/UAT budget, real Development/Validation evidence and normal-browser user acceptance remain outstanding. HOLDOUT was not inspected.

Recommended next increment: close the supported DEV policy gate, then build the bounded application/provider seams with unpaid contract tests before separately implementing the prompt-first adaptive reasoning loop. Preserve narrative-first findings, tool/skill choice and future retrieval interfaces; do not substitute deterministic research stages.

**Phases 01–03 and 07 are IN PROGRESS. Phases 04–06 and 08 are NOT STARTED.** The overall milestone remains incomplete until the user manually tests and explicitly accepts the full normal-browser experience. Zero paid model/search calls; no production changes deployed; both PRs remain open and unmerged.

## Integrated Iteration 0 implementation — 2026-10-13

This entry supersedes historical missing-implementation statements above. It follows
the [complete execution charter](iteration0-complete-build-codex-handoff-v1.md),
continues draft #73 on its existing branch, and preserves #72 and predecessor evidence.
The pre-existing local modification to `research-poc/search-provider-atlas/microsoft/integrity.json`
is excluded from implementation commits.

### Working implementation

- The authenticated Product API exposes `POST/GET /api/v1/tracking/{id}/research`,
  `GET /api/v1/tracking/{id}/research/{run_id}`, and
  `POST /api/v1/tracking/{id}/research/{run_id}/cancel`. Starts require the quoted
  current saved-item ETag. Owner, canonical version, immutable programme and stable
  operation identity are derived on the server. Explicit `rerun_of` only admits a
  completed, settled, current predecessor; duplicate successor requests are idempotent.
- Application Service → existing Orchestrator → shared AgentRuntimePort → registered
  ResearchExecution uses the existing Dapr Workflow, PostgreSQL operation ledger and
  durable model/tool boundaries. Registered START routing is now correct as well as
  worker dispatch. Agent #1 prompts, clarification and fidelity semantics are unchanged.
- The Research Agent receives exact accepted intent, retained original dialogue with
  historical gaps, admitted passages, inspected section/window menus, discovery
  locators, actual discovery availability, operator-admitted original-source scopes,
  entrypoints and licence/policy references, public action history and bounded
  reviewer feedback. It chooses search,
  inspection or stopping using five versioned skills; no compulsory phase sequence
  or seeded domain/source winners. Context changes/expiry and rights revocation fence
  subsequent calls and publication. Original dialogue is not regenerated or persisted
  again in research scratch state.
- Real Exa metadata-only discovery and original HTTPS inspection are implemented behind
  PII-owned ports. Discovery titles/URLs are not evidence. Exact host/path rights,
  public DNS pinning, redirects, robots, crawl limits, response/type/size/timeout bounds,
  passage hashes, offset/section/truncation and complete redirect lineage are retained.
  Technical secrets are rejected; grants default to denied. Optional copyright/permission
  notices follow the grant into persisted observations and source displays.
- Original-source-only investigation remains a usable optional capability when discovery
  is disabled. The agent can choose independent original URLs and navigate inspected
  pages using bounded admitted anchors. Navigation locators record the original inspected
  page/observation, retrieval time, target policy reference and acquisition origin;
  they are not evidence and do not launder provider metadata into original-source claims.
  A [ten-page independently reviewed source pool](../../evals/research/iteration0-licensed-original-source-catalog-v0.1.json)
  and separate [six-case DEV](../../evals/research/iteration0-licensed-dev-study-v0.1.json) /
  [three-case fresh VALIDATION](../../evals/research/iteration0-licensed-validation-study-v0.1.json)
  manifests supplement the preserved historical broader manifests. The pool is
  capability metadata, not a compulsory source strategy or answer key. Current configured
  discovery availability follows owner policy; source-only mode is not forced.
- A separate reviewer ModelPort invocation assesses exact proposal/intent/passages and
  observed checkpoints. Material/critical issues veto publication regardless of the
  label. One bounded feedback opportunity requires a new matching independent review.
  Honest PARTIAL/INCONCLUSIVE is qualified output; persistent objections are WITHHELD.
  Deterministic closure and veto cannot detect every silent false approval.
- Migration **0016** adds immutable launches, ordered bounded events, permit/review and
  programme-budget records. Reservations precede dispatch across all programme owners;
  ambiguity retains exposure, tariff overruns retain actual costs and freeze admission,
  and the UAT reserve requires an explicit operator phase release. Ordinary application
  roles cannot install/replenish/release a programme. Expiry/revocation cleanup includes
  source-bearing Runtime copies while preserving revocation and budget identities.
- Additive migration **0017** repairs a historical DEV marker-16 collision
  without deleting or rewriting markers, stored conversations or historical research
  evidence. Real PostgreSQL legacy/fresh tests verify exact prior rows/timestamps
  and unchanged fresh-schema relation identities.
- Saved items now provide Research now, active polling, bounded cancel, linked Research
  again, citations and honest outcome/publication states. All five Workbench views use
  the API's exact-version persisted projections. Detailed timeline/passages/reviewer
  data remain behind the existing server DEV owner/context gate. Operation events record
  actual token/cost/latency, reservation and provider/schema versions and recover after
  an event-write interruption. Ordinary briefing reads omit diagnostic internals.

### Verification and acceptance matrix

These are deterministic engineering results, not live semantic-quality evidence.
Latest verification counts and hosted CI are recorded in the PR description.

| Local check | Observed result |
| --- | --- |
| Ruff lint / format; mypy; Python package build | PASS; 170 source files type checked; sdist and wheel built |
| All Python unit tests | Included in the final full host pytest; semantic-quality evidence remains separate |
| Full default host pytest | 942 PASS, 195 external-service/paid/environment skips; this does not substitute for DB/Dapr |
| Full isolated DB/Dapr regression | 288 PASS, 2 explicitly owned destructive-process skips on the latest integration and compatibility build; followed by generic wire-schema unit coverage |
| Final integrated PostgreSQL/Dapr/HTTP tests | 28 PASS on fresh migration-0017 database, including immutable counters, known fees, settlement-crash accounting, retention fee transfer and four real durable journeys |
| Frontend unit / production build | 84 PASS; build PASS |
| Full Playwright | 16 PASS, 2 opt-in real-local-server skips |
| Separate unmocked HTTP API browser | Supported PASS; partial PASS, including final 360px evaluation layout, source passage, version, refresh/relogin; optional source-only catalogue PASS |
| Actual isolated application-role permission smoke | Row lock PASS; programme body mutation, installation and UAT release DENIED as required; transaction rolled back |

Commands: `.venv/Scripts/python.exe -m ruff check .`, `ruff format --check .`,
`mypy`, `pytest -q -rN`, `pib.evaluation inspect-corpus --partition development`
(34 DEV scenarios; no HOLDOUT inspection), and `python -m build`;
`scripts/test-local-dev.ps1 -FullRuntime` / `-IntegratedResearch` with new isolated
test databases; `npm --prefix web test`, `npm --prefix web run build`,
`npm --prefix web run test:browser`; and
`scripts/test-research-browser.ps1 -Case supported` / `-Case partial`.

Privacy-safe **offline synthetic** screenshots from the actual API/DB/Dapr browser
fixture (not live provider results or owner acceptance):
[normal partial result](assets/iteration0-offline-partial-result.png),
[independent evaluation and wrapped actual action refs](assets/iteration0-offline-partial-evaluation.png).
The fixture deliberately has no configured personalization; its explicit unavailable
banner is unrelated to research completion and is not evidence of live knowledge readiness.

| Charter row | Actual state and evidence | External remainder |
| --- | --- | --- |
| 1: unchanged original Agent #1 / exact canonical | IMPLEMENTED; existing regression suites and actual API browser original-dialogue/version assertions | Real owner acceptance pending |
| 2: saved-item authenticated start through shared Runtime | IMPLEMENTED; actual HTTP, PostgreSQL and Dapr browser supported/partial journeys with synthetic IAM/provider/model | Signed live IAM and installed approved programme/configuration |
| 3: adaptive live skill/tool choice | IMPLEMENTED; real ModelPort/Exa/inspection adapters, generic decision contracts | LIVE UNVERIFIED; no paid dispatch |
| 4: admitted original passages/provenance/gaps | IMPLEMENTED; actual PostgreSQL atomic permits/lineage/TTL and deterministic original-source adapter tests; current owner-directed bounded retention/display policy recorded | Live acquisition and independent original-source audit |
| 5: independent assessment and honest publication | IMPLEMENTED; supported/partial/inconclusive/material-veto actual Runtime tests | Semantic calibration, independent original-source audit |
| 6: five real persisted views | IMPLEMENTED; unmocked HTTP browser supported/partial reads, refresh/relogin and mobile diagnostics | Real owner/model/source browser journeys |
| 7: recovery/lifecycle/cost | IMPLEMENTED; actual DB/Dapr restart, duplicate/edit/delete/owner/expiry tests and aggregate budget/retention tests | Live provider charge reconciliation and operational production policy |
| 8: tests/CI/browser | Local full regression plus isolated DB/Dapr and browser verification; initial cc8ce96 seven-job hosted CI PASSED | Latest final-head CI PENDING; no earlier-head substitution |
| 9: diverse live study / independent audit | Harness and separate 6 DEV / 3 fresh VALIDATION manifests implemented; USD30 and owner retention/display policy approved | IN PROGRESS: owner signed admission passed; initial wire-schema rejection corrected before the fixed semantic batch |
| 10: batch synthesis / generic correction / retest | Bound export/audit/checkpoint/baseline harness implemented; summary audit mandatory | NOT RUN: no live batch to synthesize or justify semantic tuning |
| 11: manual owner acceptance | [Concrete browser checklist](research-owner-browser-uat-v1.md) implemented | NOT REQUESTED AS READY / NOT CONFIRMED |

Offline browser fixtures supply synthetic semantic responses through actual production
ResearchExecution, HTTP API, Dapr and PostgreSQL. They do not route-mock the research
API and do not prove live source fidelity, signed IAM, intelligence or user acceptance.
The full local DB/Dapr regression has two explicit skips for disposable PostgreSQL
container and owned-sidecar destruction controls; those controls are supplied in CI.
Default host pytest/browser runs additionally skip their external-service opt-ins.

### Live admission and approved integrated budget

**Approved by the owner in this chat, 13 October 2026:** USD **30 total**, including
**6 protected for UAT**. The earlier proposal is now funded authorization, not a
pending approval request. Signed IAM and authenticated owner admission have passed.
To include formation rather than borrowing its old allowance, allocate at most **2**
to a fresh explicitly approved existing local acceptance ledger for unchanged Agent #1
and **28** to the immutable Research programme (of which 6 is protected UAT). Thus
development/validation ceilings sum to 24 and total exposure cannot silently borrow
or replenish old PR #72/local allowances. Research per-run ceiling **1.40**, single
technical attempt, bounded 20 model/12 tool calls and 8,000 output tokens per call.
Six DEV baselines + six generic retests + three fresh VALIDATION runs have a maximum
research exposure of **21**; formation must stop at its separate 2 ceiling. If budgets
prevent completion, report the actual stopping point; no automatic increase.

Verified primary tariff references: [GPT-6 Sol](https://developers.openai.com/api/docs/models/gpt-6-sol)
and [OpenAI pricing](https://developers.openai.com/api/docs/pricing): standard input
USD2/M and output USD10/M under the short-context threshold; cached-input discounts
are not assumed in reservations. Research selects standard pricing, explicit cache mode without write breakpoints,
and bounds input bytes below the long-context threshold. [Exa pricing](https://exa.ai/pricing): Auto
search up to ten results USD7/1,000 requests (**0.007** each), without optional content
or summaries. A plausible run with ten model calls averaging 12,000 input/1,000 output
tokens and four searches costs approximately **0.368**; this is an estimate, not measured
spend or guaranteed quality. Byte-based conservative admission may stop earlier.

**Observed formation allowance usage USD0.091215; unresolved first research
reservation USD0.105736. Approved new envelope: USD30.**
Initial research ID `res_4bdfa5c2a6361c788215253ca40c1373` failed
with provider schema rejection before inspection. Its exposure and evidence remain
intact; no accepted semantic outcome is claimed.
No live outcome, latency, independent source audit, calibration rate or improvement is
invented. New Agent #1 study formation uses at most the approved fresh USD2 allocation;
no old formation or PR #72 allowance is borrowed or replenished.

Current provider policy and remaining dispatch gates:

1. The owner's latest chat override permits bounded retention/display of provider
   outputs according to PIB need under `OWNER_DIRECTED_PIB_RETENTION`, including Exa
   metadata when enabled in the trusted configuration. This is owner authorization,
   **not** a claim that vendor contractual permissions have been independently verified.
   It supersedes the earlier provider-contract blocker for this implementation; no
   additional provider-terms investigation or permission reconfirmation is required.
   Search metadata remains a locator, never factual evidence or proof of original-source
   acquisition. The study sends authorized public needs; no personal account integrations
   or unapproved private memories.
2. Deterministic operational policy still controls actual host/path, redirect, public-IP,
   robots, type/size/time bounds, owner/version, attribution, retention expiry and purge.
   The existing non-production 30-day run limit remains the outer retention bound.
   The [licensed-source review snapshot](../research/integrated-research-licensed-source-review-20261013.md)
   remains historical source evidence and an optional source-only pool; its earlier
   exclusion of Exa does not override the latest owner-directed provider policy.
3. Provider credentials supplied locally through existing configuration boundaries,
   current PII DEV workload session, owner bearer session and actual signed execute/context
   allow **and** deny. The unpaid stdin-based preflight records policy versions/reasons;
   Platform #757 merge alone is not proof. No token or credential enters committed data.

Once admitted, run the supported and honest-insufficiency browser cases, the whole
fixed DEV cohort, independent exact passage **and summary** audits, checkpoint/E2E
whole-batch synthesis, generic fixes where justified, previous-case regression and
fresh VALIDATION. Do not inspect HOLDOUT. Study commands and schema live in
`pib.evaluation.research_study`; `--audits` and `--summary-audits` are required for
source-audited acceptance rates. Missing audit/need utility/false-abstention evidence
remains PENDING/UNKNOWN. Keep source-bearing exports under their approved retention
in ignored private storage; do not commit unapproved extracts.

Use [the startup, secure preflight, phase-release and manual UAT checklist](research-owner-browser-uat-v1.md).
**PR #73 remains draft and unmerged. The milestone remains incomplete until live
evidence and the owner's explicit manual acceptance.**


### Live admission technical correction

The first real decision request was rejected by the provider's strict schema
validator. The model-facing HTTP URL used unsupported `format: uri`; the generic
Pydantic wire generator now emits an HTTP scheme pattern while retaining complete
local `HttpUrl` validation. Research wire schema is `research-decision-v0.3`; the
research prompt stays `research-prompt-v0.2`. Exact Agent #1 schema snapshots and
hashes remain unchanged. The historical failed record and its reservation remain
intact; no operation was retried or cost reset. The new-schema study must use an
explicit new accepted item, preserve this technical-preflight failure separately,
and complete the whole fixed cohort before semantic improvements are selected.
