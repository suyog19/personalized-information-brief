# First evidence-backed briefing — impact analysis and acceptance baseline

**Status:** Initial repository-grounded impact analysis; not yet implementation authorization  
**Recorded:** 2026-10-09  
**Goal:** Deliver the first useful, evidence-backed briefing in the existing local PII browser experience.  
**Current baseline:** Intent Formation, runtime, application services, saved-item UI, controlled User Knowledge.

## 1. User-visible outcome and scope

A user signs in through existing IAM, opens an already saved information need, starts a bounded, on-demand research run, observes truthful progress, and reads a concise briefing containing supported findings, sources, uncertainty and limitations. The browsing experience must retain edit/delete/clarification, learning settings and recovery.

**Start with real public-web research**, not user-private connectors, autonomous recurring schedules, multi-agent delegation, global knowledge graphs or specialization administration. Recurring intents are not silently narrowed: “research now” is one run, not activation of ongoing monitoring.

## 2. Definition of done — strict user acceptance

Do not declare the milestone completed because the code merged, CI passed, or an automated browser run succeeded.

- Implemented: new journey is integrated and automated checks/real semantic evaluation meet agreed criteria.
- Ready for user acceptance: normal local startup, complete visible functionality and a prepared manual browser test checklist.
- **User accepted:** the user personally completes manual browser testing on their normal local setup and explicitly approves the experience.

The implementation must provide a practical test guide with test intents, actions, expected displays, failures and recovery steps. No test-only shortcuts, mock critical research operations or special modified app just for acceptance.

## 3. Confirmed repository touchpoints

The following paths were inspected on the repository default branch during the initial analysis.

| Path | Existing responsibility | Likely impact |
| --- | --- | --- |
| `src/pib/application/services/tracking.py` | Save, list/read, edit, delete, project canonical acceptance, knowledge generation | Attach research to exact owned canonical version; enforce edit/delete fences; avoid modifying saved meaning |
| `src/pib/application/orchestration/service.py` | Builds and routes #1 Runtime commands; status/resume/cancel | New research dispatch/lifecycle command, not automatic #2/#3 pipeline; preserve #1 path |
| `src/pib/runtime/ports.py` | Authorized durable start/status/resume/cancel | Reuse Runtime contract for new agent definition and guarded operations |
| `src/pib/api/product_api.py` | Authenticated product HTTP boundary for tracking, knowledge | Add explicit research start/status/result routes with simple user-facing states and bounded error translation |
| `src/pib/application/presentation/service.py` | Canonical Intent presentation | Keep Intent presentation independent; define evidence-backed briefing presentation |
| `src/pib/bootstrap/runtime_server.py` | Composition and application assembly | Wire research capability using existing ports/adapters |
| `docs/contracts/product-api-v0.1.md` | User-facing tracking meaning | Continue distinguishing saved Intent from active research |
| `docs/architecture/application-orchestration-product-boundary-v0.1.md` | Application flow and Runtime separation | Reconcile responsibility-oriented wording with proposed adaptive research; do not silently redefine authority |
| `AGENTS.md` | Architecture precedence, tooling, evaluation, budget discipline | Preserve real-model evaluation, no premature dependencies or unapproved architectural changes |
| `scripts/local-dev.ps1` | Normal local deployment/readiness | Ensure research path is available through normal `up` and observable through normal diagnostics |

**Still to inspect before design sign-off:** actual frontend components/API client/tests; PostgreSQL schema/repositories and transactions; concrete Dapr agent routing and tool adapter lifecycle; internal evidence persistence/retention; observability; IAM grants; consent, purge and suppression paths; CI/browser coverage; deployment configuration. The above table is not a claim that complete impact analysis is finished.

## 4. Cross-system impact checklist (preliminary)

Status key: **I** likely impacted, **U** uncertain/needs inspection, **P** preservation/regression-critical.

| Dimension | Status | Design / verification question |
| --- | --- | --- |
| User interaction and copy | I | Initiation, progress, no findings, partial findings, failures, citations and stale-result explanations |
| Semantic reasoning | I | Bounded adaptive research, evidence sufficiency, confidence, abstention, contradictory sources |
| Agent Runtime and tools | I | Real search, result persistence, operation replay, cancellation, budgets and telemetry |
| Product API / contracts | I | Ownership-scoped research endpoints and versioned result DTOs |
| Canonical Intent | P | Never silently rewrite hard requirements; bind to exact accepted Intent version |
| Database and lineage | I | Research run/result/source records, owner, Intent version, idempotency, retention |
| Browser authentication | P | Existing IAM and in-memory bearer, no new credential surface |
| User Knowledge / consent | U/P | Whether authorized personalization applies to research; learning must not silently broaden |
| Privacy / information boundary | I | Public-only first slice and no unsafe cross-user leakage |
| Edit/delete races | I | Old-version results must be explicitly historical or inaccessible as appropriate; removal fence |
| Briefing representation | I | Separate from Intent title/summary, provenance-preserving user-facing synthesis |
| Knowledge reuse | U | Store enough evidence continuity for later slices without claiming sophisticated reuse now |
| Observability and cost | I | Request/agent/tool provenance, bounded spend, run outcomes and diagnostics |
| Evaluation and regression | I | Real semantic tests, failure tests, local manual browser acceptance |
| Production deployment | P | Explicitly deferred; do not add production infrastructure just for this slice |

## 5. Critical failure and correctness scenarios

1. Accepted Intent is changed while research is running: stale research may remain historical but must not be presented as results for the new version.
2. Saved item is removed while a research run is active: revoke user-facing access and prevent revival/publication; determine cancellation/reconciliation path.
3. Browser refresh/reauthentication during work: status and briefing must be retrievable without duplicate research.
4. Duplicate “Research now” or uncertain acknowledgement: preserve idempotency, avoid unapproved duplicate spend.
5. Tool timeout, worker crash, partial search and budget exhaustion: report honest state, resume/retry safely, avoid losing valid evidence or repeating paid operations gratuitously.
6. Search returns irrelevant, contradictory, paywalled or insufficient sources: do not fabricate a complete answer, source or certainty.
7. Research finishes without adequate evidence: explain inconclusive result and limitations, distinct from technical failure.
8. User has personalization disabled or learning disabled: respect each independent control.
9. Cross-owner/tenant run and result access: indistinguishable from absent where required.
10. Intent requires recurring monitoring: one-shot “Research now” must not claim the recurring obligation was fulfilled.

## 6. Manual browser acceptance plan — draft

Using the normal local frontend and existing login, personally verify:

- Sign in and view saved information needs.
- Start research from a saved item, observe accurate progress and eventual briefing without CLI intervention.
- Open supporting sources, read material uncertainties and understand whether research was partial/inconclusive.
- Refresh/sign in again and view the same authorized research result without rerunning it.
- Attempt duplicate initiation and verify no unintended repeated run/spend.
- Modify an Intent mid-run and confirm stale-version result is not passed off as current.
- Delete a saved item during an active run and confirm it no longer appears or exposes its result.
- Exercise a realistic failure/recovery condition with a documented local operator procedure; UI reports it safely.
- Verify a deliberately difficult/contradictory or no-useful-evidence request, showing calibrated uncertainty rather than invented facts.
- Verify existing Intent creation, clarification, edit, deletion, and User Knowledge consent/correction/deletion independently still work.
- **Only explicit user sign-off closes the milestone.**

This checklist will be finalized against design and testability before implementation.

## 7. Open decisions before implementation

1. Research agent shape and which existing Runtime operations/tools it can reuse; no dedicated Planning Agent decision by default.
2. Minimal structured evidence/result contracts, claim citation fidelity and sufficiency gate.
3. Research persistence and UI projection: preserve canonical source/version and publication fences.
4. Public-source scope, tool/provider policy, exact budget and stopping limits.
5. Whether or when authorized User Knowledge is used; do not implicitly invent automatic exposure learning.
6. Progress/polling, cancellation and user-visible partial-failure semantics.
7. Suitable real-model evaluation scenarios and reference expectations.
8. Whether existing application orchestration docs require a separate ADR to describe the adaptive research route.

## 8. Next engineering action

Complete **second-pass repository inspection**, including frontend, concrete Runtime adapters, database, consent/retention, source adapters, local startup and test inventory. Convert uncertain entries into impacted/unaffected with evidence and derive an exact dependency/regression matrix. Then design the smallest viable solution and obtain any necessary architectural approvals before writing production features.

Do not merge or claim acceptance solely on the basis of this preliminary impact record.
