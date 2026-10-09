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
| 02 Security and lifecycle | DEV IAM research permission, owner-scoped data and retention/purge; version/delete fences | IAM allow/deny, privacy, deletion and retention verified | IN PROGRESS — live DEV IAM and dormant lifecycle storage verified; production/backup retention pending |
| 03 Research execution foundation | Exa behind provider-neutral port, durable Runtime operation ledger, cost ceilings and failure tests | Provider/recovery/idempotency/cost test evidence | IN PROGRESS — 3 real Exa searches verified within $0.021; live inspection blocked at Runtime cost ceiling |
| 04 Adaptive research intelligence | Bounded LLM-driven investigation, follow-up search, supported findings, sufficiency decisions | Real Development cases with evidence quality and correct abstention | NOT STARTED |
| 05 Briefing and application integration | ResearchOutcome/Briefing, independent fidelity, Product API and durable projection | Complete authenticated API journey, truthful incomplete cases | IN PROGRESS — authenticated launch/read/cancel service and gated Product API; semantic execution/fidelity and browser enablement pending |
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
| A2 | Verify Exa configured endpoint/type, costs, content retrieval and timeout/idempotency semantics | Provider documentation plus adapter contract | OPEN |
| A3 | Verify exact DEV Platform IAM action/grant for research execution and read; never bypass external policy | Platform IAM authority | RESOLVED for DEV execution eligibility — #757 merged/deployed; signed workload allow/deny verified; PII ownership enforced independently |
| A4 | Specify minimal typed research/evidence/briefing schema and negative fidelity tests | PII owned contracts | PARTIAL — deterministic foundation verified; semantic/provider gates open |
| A5 | Design research data inventory, retention/revocation, and concurrency fences against migration 0011 | PII DB/lifecycle | PARTIAL — storage, authorized cancellation/reconciliation, local worker provisioning and controlled cleanup tested; production/backup policy pending |
| A6 | Verify provider-tool crash windows against operation ledger | Runtime integration tests | PARTIAL — generic TOOL reservation/replay/ambiguity and real worker crash tests verified; concrete Exa contract/reconciliation still gated |
| A7 | Agree live-call budget and reserve some for user's browser tests | User approval | Initial $0.021 approved and consumed; broader $1 and later semantic/UAT allocation unapproved |

## Progress log

- **2026-10-09:** Delivery baseline recorded after user alignment. Existing PR #47 contains impact analysis, minimal design, three design resolutions and provider/retention proposal. PRs #43 and #44 remain open; these have not been merged. No research production code, live research calls or user UAT is claimed.

## Next action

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

## Application and public-tool integration — 2026-10-09

Delivery PR: [#48 — authenticated research application and bounded public tools](https://github.com/suyog19/personalized-information-brief/pull/48), open and unmerged.

This update supersedes the earlier open-PR/DEV-rollout statements above; historical verification remains bound to its cited commits.

- Platform #757 and PII #47 are merged. Platform DEV deployment `6955118344` succeeded at merge commit `c7b5149295e586b1c22fcb2b13b93dcd3888edfe`. Seven signed workload checks for exact research allow, malformed request, unsupported/near-match action, non-workload, missing subject and unsupported tenant passed. The initial pre-rollout allow returned 400 and was treated as a blocker. See [sanitized DEV evidence](../development/research-dev-iam-evidence.json).
- Added authenticated ResearchApplicationService and gated Product API launch/read/cancel. Server-owned canonical version, edit token, limits and execution policy are preserved in an immutable start command. Migration 0016 binds its exact canonical snapshot and extends controlled retention to unpublished launch payloads. Owner isolation, idempotency, lost acknowledgement, cancellation before admission, edit/delete fences and truthful terminal states are exercised on PostgreSQL.
- Registered execution admission now routes to the selected service on the existing Dapr worker, as worker advance already did. A research execution boundary revalidates resource authority without taking over semantic decisions or introducing another retry engine. Normal startup registers no placeholder semantic researcher.
- Added provider-neutral search/inspect catalog, concrete Exa auto-search adapter, pinned public-IP HTTPS source inspector, structured definitive tool errors, bounded responses and explicit Runtime-ledger composition. No automatic provider fallback. Exa pricing/features were inspected; actual provider acceptance is still gated by live-call approval.
- Packaged a reusable research-methodology skill. Existing owner-scoped observation and narrative-publication retrieval provides the small knowledge boundary; no generic RAG or multi-agent platform. The adaptive LLM loop, independent semantic fidelity and real Development/Validation evidence remain outstanding.

General failure classes addressed: wrong execution admission routing; launch acknowledgement loss or policy drift across replay; stale or unauthorized research publication; paid operation duplication/overspending; SSRF through DNS/redirects; unbounded or active source/provider payloads.

Local verification:

| Check | Evidence |
| --- | --- |
| Ruff lint / formatting / mypy | PASS; 369 Python files formatted; 159 source files checked |
| Unit suite | PASS; 659 tests |
| Real PostgreSQL/Dapr broad regression | 267 passed, 2 environment-gated process-control skips; one new test omitted outbox reconciliation and timed out, then was corrected |
| Corrected/focused PostgreSQL/Dapr checks | 52 passed including registered research on actual Dapr and fresh migration 0016; two new Exa ledger assertions were corrected to test the actual cost ceiling and both passed on final rerun |
| Concrete Exa ledger | PASS; reservation precedes dispatch, success replays, 503 retains ambiguous exposure, total cost ceiling blocks a second request |
| Web units / build / browser regression | PASS; 39 web units; production build; 11 browser tests; one separate live local consent test skipped |
| Distribution / whitespace | PASS; wheel/source build and `git diff --check` |

Tests use disposable `pii_local_tests` and `pii_research_increment_tests`; no user's normal database migration or product restart was performed. The harness now accepts validated disposable database/test-path options and suppresses a pip root warning that PowerShell otherwise treated as a native-command error. HOLDOUT was untouched. Latest PR CI is recorded separately when available.

**Cost:** 0 real model calls; 0 real Exa calls; $0 actual paid cost and $0 external reserved exposure. Proposed initial $1 allowance is still unapproved. [Implementation and live-call plan](research-application-and-public-tools-v0.1.md) bounds the first provider probe to 3 searches ($0.021 maximum), at most 3 inspections and 0 model calls; $0.979 remains reserved for later semantic evaluation and browser testing, unavailable to this probe. No automatic replenishment or per-run-to-total-budget inference.

**Remaining:** initial allowance approval and real provider validation; adaptive semantic execution and independent fidelity; aggregate allocation before later model/browser calls; product browser enablement; production/backup retention decisions; user manual acceptance. Phases 02–03, 05 and 07 are IN PROGRESS. Phase 04 has guidance foundations only; no semantic implementation or quality claim. Phase 06 and UAT are NOT STARTED. The overall milestone remains incomplete; do not merge automatically.


## Approved real Exa Development probe — 2026-10-09

This supersedes the preceding approval-pending and zero-real-search statements. User approval was limited to **3 searches, 3 inspections, 0 LLM calls and US$0.021**, with no replenishment. The broader $1 proposal was not approved.

- Inherited `EXA_API_KEY` was available; the value was never displayed, logged, persisted or committed. No alternate secrets mechanism was introduced.
- Refreshed official Exa search endpoint/features and $7/1,000 Auto tariff for up to 10 results. No contents, summaries, synthesis, provider fallback or HTTP retry was enabled.
- Rechecked actual signed DEV authorization: exact research execution allowed (200), missing owner explicitly denied (200), non-workload denied (403). Real PlatformIAM guarded each Runtime tool dispatch.
- One isolated `pii_exa_approved_tests` Runtime run enforced `max_tool_calls=6`, `max_cost_usd=0.021`, fixed operation identities, reservation before dispatch and a durable rerun latch. Synthetic saved Intent lineage was used only for provider plumbing; no fixture publication or semantic-quality claim.
- **3 searches succeeded**, each returning 5 bounded candidates and a provider request reference. PostgreSQL independently reconciled exactly 3 SUCCEEDED TOOL operations totalling **$0.021**; no model operation.
- **0 inspections dispatched**. The first inspection failed before dispatch with `COST_LIMIT`, because the existing Runtime rejects even zero-cost new operations once settled cost reaches the run ceiling. Experiment stopped; no retries, new run, increased cap or policy bypass. Real source acquisition remains outstanding.
- **Costs:** tariff-derived settled $0.021; reserved exposure $0; remaining initial allowance $0; real model calls 0. Actual provider billing unverified. Later semantic Development/Validation/browser spending requires separate approval; proposed $0.979 remains unavailable.
- Metadata suggests topical official candidates, but 13/15 lack publication dates and repeated publishers do not establish source independence. No acquired evidence, adaptive semantic behavior, fidelity or real briefing quality was validated. See [sanitized provider evidence](../development/research-exa-live-evidence-2026-10-09.json) and [execution limitations](research-application-and-public-tools-v0.1.md).

Implementation CI at `a8189002673214212fa1f3327d6e7230ccdc3081`: [37899844724](https://github.com/suyog19/personalized-information-brief/actions/runs/37899844724), all seven jobs passed; 659 units, 771 full Python tests and 272 PostgreSQL/Dapr tests per Python version, web/browser/build checks. This update changes documentation/evidence only.

**Remaining:** live inspection under the existing budget semantics; adaptive Research Agent and independent fidelity; separately approved semantic/UAT allocation; browser enablement; production/backup retention; manual user acceptance. PR #48 remains open and unmerged. Overall milestone remains incomplete.

## Adaptive research and funded local browser increment — 2026-10-09

The user's cumulative **$2.00** handoff authorization supersedes the earlier unapproved semantic/UAT budget statements, includes the historical $0.021, and permits no replenishment. Delivery continues in [PR #48](https://github.com/suyog19/personalized-information-brief/pull/48), unmerged. See [implementation, quality limits and acceptance instructions](adaptive-research-experiment-v0.1.md) and [sanitized aggregate/live evidence](../development/adaptive-research-evidence-2026-10-09.json).

- **Implemented:** prompt-native typed action selection using the exact canonical snapshot, general methodology skill, Exa search, safe underlying-source inspection, authorized evidence retrieval, narrative findings, deterministic reference/passage checks, independently reviewed publication and concise source-linked briefing. Existing Dapr Runtime, IAM, PostgreSQL and operation ledger are reused. Frozen requests/actions and publication-before-checkpoint replay preserve recovery without duplicate calls.
- **Engineering tested:** Ruff/format/mypy pass; 679 units; full Python 791 passed/186 gated skips; broad PostgreSQL/Dapr 277 passed/2 gated skips; final focused research/recovery 60 passed; web 45 units/build; browser 13 passed/1 gated skip including research at 360/1440 pixels. Exact CI results are bound to the pushed head separately. Mocked engineering outputs are not semantic evidence.
- **Real-model demonstrated:** final Development produces useful but incomplete primary-abstract findings, with missing comparisons disclosed. Earlier false approvals (incorrect sufficient/empty partial) are explicitly semantic failures. Python qualification/summary drift and limited-search absence wording remain quality limits. Frozen live Validation returns two honest inconclusive results after source failures; broad successful investigation quality is **not** established. Corrected independent review fixtures pass truthful-partial/unsupported-generalization/abstention checks; the original abstention fixture defect remains recorded. HOLDOUT untouched.
- **Cumulative paid operations:** 15 Exa searches including 3 historical; 25 direct HTTPS inspection attempts; 115 model attempts including 24 independent reviews (one ambiguous model attempt). Known reported tokens: 527,502 input / 28,490 output; ambiguous usage unknown. No Exa content endpoint or paid retry. Tariff-derived settled **$0.799044**; outstanding worst-case reservation **$0.0106208**; remaining authorization **$1.1903352**. Actual provider billing unverified. The separate **$0.600 browser allocation is untouched** and persists across restarts.
- **Browser integration:** saved-Intent launch/progress/cancel, exact-version latest results, source links, uncertainty/limitations and refresh/relogin restoration. Explicit local funded opt-in reuses the persistent private aggregate ledger; ordinary production remains disabled. Existing Intent Formation/Knowledge controls are preserved. Normal browser acceptance instructions are in the linked report; provider keys stay out of evidence/browser storage.
- **User-accepted:** **NO**. Automated fixtures do not establish acceptance. The user must personally sign in, investigate an accepted saved Intent, inspect/refresh results, test edits/deletion/failures/recovery and verify Intent Formation/Knowledge regressions in their normal browser. Production retention/backup and deployment assurance remain independent gates.

Phases 04–06 now have an implemented and locally demonstrated adaptive path; their semantic validation/quality gates remain **IN PROGRESS**, not complete. Phases 07–08 are **IN PROGRESS** with browser integration prepared and manual acceptance pending. Next general semantic improvement: pursue alternate accessible primary sources after failed locators and strengthen publication qualification consistency; repeat fresh Development/Validation within existing allocations before any broader quality claim. No merge or production deployment.

## Repository-wide prompt management engineering — 2026-10-09

Engineering support for this existing briefing milestone, **not a new user-value milestone**.
The focused branch `feat/repository-prompt-management` is based on the exact open PR #48
head `0e2e812b861a1107d8503a0818f31aa0f7c6a157`; #48 had all seven CI jobs green at
inspection and remains unmerged. [Migration PR #49](https://github.com/suyog19/personalized-information-brief/pull/49)
is dependent on #48 and must be
retargeted to `main` after #48 is integrated with explicit approval.

General engineering failure class addressed: embedded or checkout-dependent trusted
instructions lacking uniformly validated packaged revision/content attribution, with
potential deployment drift or recovery mismatch. This is an extraction, not a research
reasoning/fidelity correction. [Complete inventory](prompt-inventory-v0.1.md) records
coverage, model/schema settings, assembly boundaries, risks and exclusions;
[prompt-management convention](../architecture/prompt-management-v0.1.md) defines loading,
composition, recovery, promotion/rollback and evaluation requirements.

- Registered **51 text resources in eight component packages**, including all retained
  historical Formation, Knowledge and grader roles, methodology and rubric guidance,
  plus the existing separately validated shared semantic projection.
- Extracted **12 text resources**: research role/review; presentation RULES/render/review;
  local privacy; five model-visible tool descriptions; and exact grader rubric projection.
  Existing resource text, prompt identity/version strings, schemas, model configuration,
  runtime serialization/fingerprints and frozen evaluation artifacts are unchanged.
- The shared stdlib resource loader validates supported identity/version and SHA256,
  failing closed on missing/unsupported/changed resources. No downloads, registry,
  service, new dependency, secrets or user context in prompt resources.
- Captured independent hashes before extraction and subsequently compared **11 original
  Python constant/catalog strings byte-for-byte with PR #48's Git objects**. Golden
  assembled hashes and exact rubric-source projection tests prove composition unchanged.
- ModelRequest exposes final exact instruction-byte SHA256 as a derived property;
  Runtime/evaluator/adapter attribution records it. No new serialized request fields,
  fingerprint format or provider schema. Actual PostgreSQL legacy-attribution replay
  uses a new repository instance without another provider invocation; changed instructions
  still conflict. Raw historical resources remain loadable; unsupported historical
  assembled Agent definitions continue to fail closed rather than use current skills.

Local evidence on the implementation worktree:

| Check | Result |
| --- | --- |
| Ruff lint and formatting | PASS; 390 Python files checked for formatting |
| Mypy | PASS; 170 production source files |
| Unit suite | PASS; **702 tests** on the final implementation in CI |
| Final full Python suite | **815 passed**, 187 environment-gated skips without PostgreSQL/Dapr enabled |
| Focused prompt/identity/equivalence controls | **23 passed** |
| Real isolated PostgreSQL/Dapr broad regression | **278 passed**, two local process-control skips; `pii_prompt_management_tests`, no normal product database migration |
| Final focused PostgreSQL replay/adaptive research | **34 passed**, including current and legacy gateway attribution replay, with final instruction hashing implementation |
| Packaging | PASS; sdist built, wheel built from sdist, all historical manifests/resources included and loadable from installed package outside checkout; active compositions match original hashes |
| Web unit tests and production build | **45 passed**; build PASS |
| Browser regressions | **13 passed**, one local consent environment-gated skip; full CI supplies the unpaid synthetic local consent boundary |
| Unpaid corpus inspection | PASS; Development partition 34 scenarios; no semantic model calls |
| Whitespace / frozen resource/evaluation diff | PASS; existing text/evaluation artifacts unchanged. A path-scoped Git attribute preserves the exact rubric's inherited Markdown hard-break spaces; all other paths retain normal whitespace checks |

Full CI is run explicitly on the migration branch because the existing PR-trigger filter
targets `main` while this focused PR stacks on #48. Final Git/CI evidence is recorded
below after the run completes; no workflow filter or infrastructure change is required.

**Implementation commit:** [`4821caf`](https://github.com/suyog19/personalized-information-brief/commit/4821caf).
Subsequent evidence/whitespace commits do not change model-visible instruction text.

**Full CI verified:** [Foundation checks run 37920133020](https://github.com/suyog19/personalized-information-brief/actions/runs/37920133020)
on exact head [`d3dcfbe5166ff5207ab93bf6976170c97ad0aebe`](https://github.com/suyog19/personalized-information-brief/commit/d3dcfbe5166ff5207ab93bf6976170c97ad0aebe)
completed with **all seven jobs successful**, none skipped:

- Fast Python: Ruff/format, mypy (170 sources), **702 unit tests**, unpaid Development
  corpus inspection and distribution build passed.
- Fast web: **45 tests** and production build passed.
- Full Python: **815 passed, 187 environment-gated skips** on each of Python 3.11 and
  3.14; installed sdist/wheel prompt loading passed on both.
- Full browser: **13 passed**, one normal-local-consent environment skip.
- Full durable Runtime: **282 real PostgreSQL/Dapr tests passed with no skips** on
  each Python version, including packaging, legacy replay and process-control tests.
  Both unpaid synthetic owner HTTP consent browser journeys passed.

The subsequent documentation-only evidence commit records these completed results; no
executable/package/resource/configuration changes follow the verified head. #49 remains
open against #48's branch; PR-trigger check rollup is empty because of the existing
main-only filter, so the explicit complete workflow run above is the authoritative CI
evidence. Retargeting to main after approved integration of #48 will invoke normal PR CI.

**Cost:** **0 paid model calls, 0 paid search calls, $0 cost** for this migration. No
research experiment/browser allowance is consumed or expanded. Mocked providers are
deterministic boundary evidence only. No semantic-quality improvement or new evaluation
result is claimed. HOLDOUT was not inspected/tuned; no PR merge or deployment performed.

**Remaining milestone work:** the next separate quality increment addresses premature
research stopping, evidence qualification drift and false fidelity approvals, with
separately authorized real Development/Validation calls. Before handing the application
over for acceptance, Codex must subsequently perform real end-to-end testing in the
user's normal local browser with the existing authenticated OTP flow and connected Gmail
where available. The user must still personally test and explicitly accept it. This
prompt-management increment does **not** complete the overall First Briefing milestone.


## Research quality experiment ? 2026-10-09 (acceptance gate failed)

This is engineering/semantic quality work supporting the existing First Briefing
milestone, not a new user-value milestone. PR #49 is now merged into open
[PR #48](https://github.com/suyog19/personalized-information-brief/pull/48), baseline
`10120282d839c02f7164f5f35f496c093386f73a`. Changes continue coherently on #48;
no merge or normal-local candidate deployment is performed.

[Diagnosis, comparative human adjudication and recovery/version evidence](research-quality-increment-v0.1.md)
and [complete public experiment evidence](../development/research-quality-evidence-2026-10-09.json)
record successes and failures. Frozen HOLDOUT and prior evaluation artifacts remain
untouched. The baseline exact migration tree, historical hashes, 718 deterministic
baseline checks and 61 focused real PostgreSQL/Dapr checks were verified before edits.

Candidates: `adaptive-research-v0.6/v0.7`, `research-fidelity-v0.6/v0.7`, methodology
v0.2 and matching local catalog resources. These address alternative discovery,
consistent source/finding/briefing qualification and independent support-link review.
Historical v0.5 resources/hashes/model/schema contracts remain exact. Default
research/review stays **v0.5 pending quality acceptance**; explicit experimental
selection pins every composition dependency and exact Runtime envelope.

Paired real review caught population overreach with v0.6/v0.7 that v0.5 approved,
and v0.7 accepted all three truthful controls. But **unrecorded summary details still
received false approval**. An ambiguous qualification fixture was independently
corrected in v0.2 without changing the original experiment. Correct rejection of the
new explicit conflict also contained an inaccurate reviewer rationale.

Real Development official/comparison cases failed safely without publication.
Comparison still inspected duplicate copies of one study, then proposed unrecorded
findings. Frozen Validation climate prematurely stopped with untried GISS candidates
and falsely generalized failed inspections to all candidates; its reviewer approved
that limitation. Security acquired an alternative primary mirror (better acquired
coverage than the baseline) but repeated an unproductive URL and invalid passages,
then failed safely. Contradiction-control coverage remains incomplete. **These are
substantive defects; the Agent is not ready for acceptance.**

Cost: **39 actual LLM calls, five paid searches, ten unpaid inspections; $0.427766
estimated increment cost**. Cumulative settled estimate **$1.226810**; existing
ambiguous exposure **$0.0106208**; remaining authorization **$0.7625692**, split
Development **$0.0790892**, Validation **$0.083480**, browser **$0.600000** protected.
No new ambiguous exposure, replenishment, allocation transfer or browser spending.
Actual provider billing is unverified. Two Runtime model attempts were denied before
provider dispatch and excluded from actual call counts. Further paid experiments
stop at this evidence/budget boundary; no tuning follows Validation.

Local checks: Ruff/format/mypy pass; Python regression **817 passed, 192
configuration-gated skips** before the added fixture-integrity control, which passes
separately. Installed sdist/wheel resources and exact historical hashes pass. Web
**45 tests** and build pass; synthetic browser **13 passed**, one local consent skip.
A new recovery test's coroutine invocation was fixed after the first broad runtime
run; its 11 focused cases then passed. Final complete regression and full CI evidence
are appended below once complete, including final replay cases for all three bundles.

**Browser status:** no real OTP/Gmail or research journey attempted: the semantic
quality gate failed. Synthetic browser results are regression evidence only. Normal
browser availability was not assessed; no claim of inaccessible tooling is made.
The user's normal local browser journey, Intent Formation/User Knowledge checks,
personal testing and explicit acceptance remain required. The First Briefing
milestone is **not complete**. A further model/reviewer architecture or experiment
allocation decision, if needed, must be explicitly agreed; do not borrow browser funds.


Final local engineering verification: **705 unit tests plus installed-package test
(706 passed)**; final broad real PostgreSQL/Dapr **284 passed**, three local
environment skips (package build dependency and two external process-control tests).
Full CI supplies these three boundaries. Frozen-payload lost-checkpoint replay and
fresh-worker recovery pass for v0.5, v0.6 and v0.7. All original default instruction
and composed hashes remain exact. Final local full Python: **818 passed, 192 gated
skips**. Ruff/format (393 files), mypy (170 sources), unpaid Development corpus
inspection (34 scenarios) and Git whitespace checks pass. Full CI is requested for
the implementation head; its exact run/head and results are recorded after completion.


**Implementation:** [`3b30065719c77c40ebe40dc815c697184e37ece8`](https://github.com/suyog19/personalized-information-brief/commit/3b30065719c77c40ebe40dc815c697184e37ece8)
on [PR #48](https://github.com/suyog19/personalized-information-brief/pull/48).
**Full CI:** [Foundation checks 37924887959](https://github.com/suyog19/personalized-information-brief/actions/runs/37924887959)
on that exact implementation head completed with **all seven jobs successful**:

- Fast Python: 705 units, Ruff/format, mypy, unpaid Development corpus inspection
  and distribution build.
- Full Python 3.11 and 3.14: 818 passed/192 configuration-gated skips on each;
  installed sdist/wheel resources and hashes pass on both.
- Durable Runtime 3.11 and 3.14: **287 real PostgreSQL/Dapr tests passed with no
  skips** on each, including packaging and external process-control recovery.
  Both unpaid synthetic owner HTTP consent browser journeys pass.
- Fast web: 45 tests and build; full browser: 13 pass/one normal-local consent
  environment skip.

The follow-up documentation-only commit records these completed results and the
inline-markup quote context diagnosis. No executable, prompt, schema, model,
configuration or frozen evidence changes follow the verified implementation head.
No paid calls follow the recorded cost snapshot. PR #48 remains open and unmerged;
v0.5 remains the deployment default. **Quality and browser acceptance gates remain
open; the overall milestone is not complete.**
