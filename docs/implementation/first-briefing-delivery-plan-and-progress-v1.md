# First evidence-backed briefing — delivery plan and progress register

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
| 03 Research execution foundation | Exa behind provider-neutral port, durable Runtime operation ledger, cost ceilings and failure tests | Provider/recovery/idempotency/cost test evidence | NOT STARTED |
| 04 Adaptive research intelligence | Bounded LLM-driven investigation, follow-up search, supported findings, sufficiency decisions | Real Development cases with evidence quality and correct abstention | NOT STARTED |
| 05 Briefing and application integration | ResearchOutcome/Briefing, independent fidelity, Product API and durable projection | Complete authenticated API journey, truthful incomplete cases | NOT STARTED |
| 06 Browser experience | Research now, progress, citations, limitation display, refresh/relogin/edit/delete/errors | Normal local web journey ready for user | NOT STARTED |
| 07 Quality and regression | Full CI + DB/Dapr/boundary and semantic evaluations, failure drills, cost report | All hard correctness/privacy gates, no critical regressions | NOT STARTED |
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
| A1 | Reconcile three documentation PRs and avoid conflicts with old responsibility-oriented wording | PII architecture documentation review | Scoped routing ADR accepted at `57b9f55`; separate PR integration remains pending |
| A2 | Verify Exa configured endpoint/type, costs, content retrieval and timeout/idempotency semantics | Provider documentation plus adapter contract | OPEN |
| A3 | Verify exact DEV Platform IAM action/grant for research execution and read; never bypass external policy | Platform IAM authority | BLOCKED — actual Platform dev policy inspected; research actions absent; deployment evidence pending |
| A4 | Specify minimal typed research/evidence/briefing schema and negative fidelity tests | PII owned contracts | PARTIAL — deterministic foundation verified; semantic/provider gates open |
| A5 | Design research data inventory, retention/revocation, and concurrency fences against migration 0011 | PII DB/lifecycle | PARTIAL — dormant storage/fences/purge verified; Runtime cancellation, worker grants and production/backup policy pending |
| A6 | Verify provider-tool crash windows against operation ledger | Runtime integration tests | OPEN |
| A7 | Agree live-call budget and reserve some for user's browser tests | User approval | NOT REQUESTED |

## Progress log

- **2026-10-09:** Delivery baseline recorded after user alignment. Existing PR #47 contains impact analysis, minimal design, three design resolutions and provider/retention proposal. PRs #43 and #44 remain open; these have not been merged. No research production code, live research calls or user UAT is claimed.

## Next action

**Package A / Phases 01–02:** Follow the accepted scoped routing ADR and [verified persistence/IAM design](first-briefing-persistence-and-iam-v0.1.md). Resolve the external research authorization policy, production retention and controlled worker composition; then prove Runtime cancellation/reconciliation and provider crash windows before live enablement. Complete schema/coverage and independent semantic fidelity design. The current task authorizes dormant persistence and deterministic verification; do not implement the Research Agent reasoning loop or initiate paid calls.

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
