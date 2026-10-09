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


## 9. Second-pass repository inspection — confirmed findings (2026-10-09)

The following code was inspected directly; all conclusions here are design inputs, not implemented research functionality.

### Frontend and user journey

- `web/src/App.tsx` owns the single-page tracking experience, manual navigation, authentication, polling, refresh and edit/delete states. Its route parser accepts `/following/{tracking_id}`; any research view should preserve direct-link restoration after reauthentication, cancellation of stale network requests and focus management.
- `web/src/Knowledge.tsx` separately supports correction, deletion and independent learning/personalization controls. It should not be coupled to research progress or automatically treated as a briefing store.
- `web/src/api.ts` and frontend tests **remain to be individually traced at function/test-case level** before API shape is finalized.
- React/Vite/TypeScript with Vitest/Playwright are already in `web/package.json`. No frontend framework replacement is justified.

### Runtime and application composition

- `src/pib/adapters/dapr/runtime.py` already supports `register_execution_service(agent_definition, service)` and routes a persisted run by its agent definition to the registered RuntimeService. One Dapr worker retains controlled lifecycle and durable commands; a new research definition can potentially reuse this routing.
- `src/pib/bootstrap/product_runtime.py` demonstrates composition of a separate knowledge-learning RuntimeService and integration into the same worker. Research will require its own semantic execution adapter/service with suitable version limits; **do not treat registration alone as proof that durable research tool calls have the necessary checkpoint or replay semantics**.
- `src/pib/bootstrap/runtime_server.py` composes the ProductAPI, TrackingService, projection and presentation, with a background reconciler. Research should be integrated through the existing application boundary rather than directly from a browser to Dapr.
- Existing `AgentRuntimePort` and Runtime policy provide start/status/resume/cancel but must be checked against research-specific longer waits and external tool result persistence.

### Persistence and lifecycle

- `src/pib/adapters/postgres/tracking.py` uses `owner_scope`, `removed_at` filtering, recorded start commands, run-id checks, edit-token/concurrency controls, and removal reconciliations. Research records should separately bind to `tracking_id` plus the immutable canonical ref/version and respect tombstones; do not add research state directly to the canonical Intent payload.
- Existing presentation persistence relates to Intent representation; a research briefing is a different domain artifact. Need an owned run/result/read model, cited evidence references, historical lineage, publication fences, and retention model.
- `src/pib/bootstrap/retention.py` sweeps across run/tracking/evidence/user-knowledge owners. New research artifacts must participate in authorized retention/deletion policies and privacy-ledger logic, not just vanish from the UI. Detailed retention SQL relationships remain a design gate.

### Privacy and settings

- User Knowledge has separate learning and personalization switches; research must not automatically grant itself permission to learn personal facts or create public/shared knowledge from private observations.
- For the first PUBLIC-web slice, limit acquisition to public content, preserve source boundaries, and ensure ownership of private user research requests, result visibility and exposure.
- Need to inspect authorization port/policy mappings before finalizing new API permissions. Do not assume an existing tracking permission automatically authorizes research execution.

### Verification inventory

- CI policy in `docs/development/ci-execution-policy.md` has fast static/unit/browser-build checks and full Playwright, Python, PostgreSQL+Dapr integration for review-ready PRs; green CI is necessary but not sufficient.
- Existing frontend scripts `npm test`, `npm run build`, `npm run test:browser` can be extended; existing runtime/repository tests cover a foundation but not research evidence fidelity, run publication fences, source reliability or longitudinal results.
- User's **manual browser acceptance is a strict final gate** using normal `scripts/local-dev.ps1 up`, not automated Playwright alone.

### Updated impact-to-test traceability matrix

| Change / boundary | Direct code entry | Required integration and regression verification |
| --- | --- | --- |
| Start research from saved item | `web/src/App.tsx`, `web/src/api.ts`, ProductAPI | Valid saved Intent only; consistent button states; duplicate clicks; bearer auth; exact version |
| Research run dispatch | ApplicationOrchestrator, `product_runtime.py`, Dapr adapter | Correct agent definition/version; idempotent start; status; restart and tool replay |
| Evidence and briefing storage | New owned persistence plus existing PostgreSQL DB | Provenance/citations; absent or contradictory evidence; owner boundaries; no unsupported conclusions |
| Edit/delete during research | TrackingService and PostgresTrackingRepository | Tombstone and stale-version fences; cancellation; old result cannot surface as current |
| Normal browser lifecycle | `App.tsx`, React API client, localhost startup | Refresh, login again, poll, unexpected 401/404/409/503, stale requests, accessibility |
| Knowledge toggles/privacy | `Knowledge.tsx`, knowledge capability, retention | Learning OFF, personalization OFF, purge/restore pending, no accidental private-to-shared promotion |
| Failure/cost/runtime telemetry | AgentRuntimePort, Dapr adapter, research tool adapters | Model/search spending envelope, timeout/recovery, partial results, diagnostic IDs |
| Cross-system quality | Existing Python/Web/Playwright/CI suites + new semantic evals | Original #1 quality remains; independent sources; citation faithfulness; manual user sign-off |

### Remaining evidence gaps / design blockers

The pass established that the present application has realistic extension seams, but did **not** close every uncertainty:

1. Trace `web/src/api.ts` and browser tests against proposed start/status/result contract.
2. Inspect concrete model/tool-call budget/cost accounting and tool result checkpointing before promising resumability.
3. Inspect PostgreSQL migrations and evidence lifecycle/purge logic to define research artifact retention and deletion semantics.
4. Inspect IAM authorization contracts and policy configuration for the new research operation.
5. Choose narrowly scoped research agent and evidence/briefing output contracts; identify evaluation corpus and quality gates.
6. Resolve effect of future recurring user intent on one-shot research semantics; do not represent ongoing tracking as active after one research run.
7. Define a controllable browser-level failure/recovery acceptance drill in the normal local environment.

**Assessment:** No new infrastructure or framework is justified by inspection so far. Implementation design is still gated on the enumerated items. The resulting feature must remain local-development-only until explicitly approved otherwise.


## 10. Third-pass targeted inspection — closing design uncertainties (2026-10-09)

This pass inspected concrete code in the following additional files: `web/src/api.ts`, `src/pib/runtime/execution.py`, `src/pib/adapters/postgres/runtime.py`, `src/pib/adapters/postgres/evidence_lifecycle.py`, `src/pib/adapters/platform_iam/authorization.py`, `src/pib/bootstrap/durable_runtime.py`, and `migrations/0011_controlled_evidence_lifecycle.sql`.

### Confirmed integration facts

- **Typed browser transport:** `web/src/api.ts` uses a small generic `request<T>` wrapper, in-memory bearer authentication, no-store and If-Match support. Add typed research DTOs and routes without changing the generic transport contract unnecessarily. Existing `Tracking` states must not be reinterpreted as briefing states.
- **Runtime execution contract:** `ExecutionPort` exposes `prepare_start`, `prepare_resume`, `step_identity`, and `step`; `StepResult` can terminate with a result reference. Agent-specific execution must be provided behind this port.
- **Durability:** `PostgresRuntimeRepository` includes operation begin/finish methods and an operation ledger, alongside atomic admission/checkpoints. We need design-level proof that a specific external search operation is checkpointed/settled correctly, not a blanket assertion that all arbitrary tool calls are automatically exactly-once.
- **Authentication and authorization:** `PlatformIAM` authenticates bearer tokens through `/me` and sends signed authorization decisions to the separate policy authority. Therefore adding a research action is a **cross-repository policy dependency** unless existing authorized actions legitimately cover it. A missing policy permission must fail closed, never be bypassed to make the demo work.
- **Retention:** `PostgresEvidenceLifecycle` currently handles controlled evidence expiry and run cancellation. Migration 0011 installs revocation records, immutability guards, retention audit and protected purge functions. Research evidence/result storage must integrate with this mechanism or a compatible explicit lifecycle; accidental indefinite retention or resurrection is unacceptable.
- **Existing dependency choice:** `compose_durable` already provides OpenAI model, Dapr Runtime and PostgreSQL adapters behind PII-owned ports. There is no demonstrated need for a new workflow framework, vector database or graph database in this first slice.

### Design positions proposed for the first implementation (not yet approved)

1. **Research launch:** Explicit, authenticated on-demand action on a saved, accepted Intent version; do not auto-activate recurring monitoring.
2. **Research execution:** A single bounded LLM-driven researcher is the lowest-complexity testable hypothesis. Adaptive tool choice inside a run; no dedicated Planning Agent or mandatory downstream six-stage pipeline. This needs quality evaluation, not philosophical endorsement.
3. **Evidence:** Store versioned/attributable source locators, acquisition time, relevant excerpts or bounded evidence claims as permitted, and evidence links for each material briefing assertion. Source pages and generated summaries are not automatically trustworthy canonical Evidence.
4. **Result state:** Research run, research outcome and briefing are distinct from `Tracking.state=saved`. Distinguish terminal technical failure from completed but inconclusive research and from a defensible partial briefing.
5. **Lifecycle and privacy:** Separate run-owned artifact(s), owner- and Intent-version-scoped access, tombstone and stale publication fences, consent-safe handling, and specified retention/revocation rules.
6. **Browser contract:** Propose `POST /api/v1/tracking/{id}/research` to start; `GET /api/v1/tracking/{id}/research/{run_id}` for status/result, but finalize path, idempotency and DTO only after security and concurrency review.
7. **Presentation:** Briefing representation and citation validation independent of existing Intent rendering; faithful uncertainty wording and explicit research coverage/limitations.
8. **Manual acceptance:** Existing normal local startup, actual browser controls and real sources, no mocked critical path; explicit user sign-off remains last milestone gate.

### Stop/go gates still requiring proof before implementation

| Gate | Status | Evidence required |
| --- | --- | --- |
| Research tool-operation replay | OPEN | Trace model/search adapter boundaries; specify operation reservation, result reuse and uncertain-outcome treatment under crash |
| IAM research action | OPEN | Identify actual policy action and corresponding grant/denial in Platform IAM (possibly a separate repository change) |
| Research retention | OPEN | Exact research data inventory and lawful purge/revocation/cancellation mapping |
| Evidence/briefing fidelity | OPEN | Typed minimal output contract plus independent evidence-to-claim validation with negative cases |
| End-to-end browser behavior | DESIGN READY, NOT TESTED | Explicit route/result DTO, refresh/edit/delete races and manual test scripts |
| Semantic quality | OPEN | Development evaluation corpus and bounded real-model spend approved before calls |

**Decision:** These are well-scoped pre-implementation gates, not reasons to build a new platform. We may prepare the minimum technical design and exact test plan next; no production feature should be coded while authoritative policy, retention and tool-operation semantics are undefined.
