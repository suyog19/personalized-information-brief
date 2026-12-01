# Centralized Policy Management & Historical Traceability — requirements v0.1

**Status:** Owner-reviewed initial requirements, with POL-012 long-lived Programme/funding model newly agreed in principle; complete specification remains draft pending detailed review. No architecture, funding amounts or implementation approved.  
**Date:** 12 November 2026  
**Tracking:** [Epic #179](https://github.com/suyog19/personalized-information-brief/issues/179)  
**Nature:** Requirements baseline only. Not approval for architecture, implementation, merging, deployment, funding, live policy activation, data migration, security relaxation, or model/provider calls.

## 1. Objective and motivation

PIB currently mixes immutable installed Research Programme configuration, protected cloud funding and source authority, persisted Admin capabilities and providers, optional programme-bound feature admission, and code-pinned semantic/version contracts. Some values can be changed through Admin without restarting the app; other policy-value changes require operator file and new-programme/install workflows. There is no single owner-facing inventory, revision workflow or policy attribution view across these layers.

Provide an **application-owned, centrally governed policy-management capability** so all *in-scope operational policy values* are DB persisted, immutable by revision, independently manageable through the existing Admin frontend, activated without reinstall/restart, and historically attributable to every affected transaction and operation. A **Programme is a long-lived ongoing business/operational entity**, rather than a one-off DEVELOPMENT/UAT campaign. It can receive separately approved incremental funding, consume that funding over time, suspend new charge-bearing work when authorized funds are insufficient, and safely resume eligible pending work after funding is added—without a new Programme or app restart.

Design must **preserve existing security, IAM, consent, source rights, independent evaluation, financial ledgers, recovery and immutable-evidence boundaries**. Administrative policy editing does not fabricate the underlying rights, budget, licence or approval.

### Success in plain language

- An authorized Admin sees every manageable policy group and its current effective values **in one coherent Admin experience**.
- A reviewed change creates a new immutable version, validates compatibility, and becomes effective for the appropriate scope without restarting PIB or replacing the installation.
- An Admin can add an approved funding allocation to the **same ongoing Programme**; PIB notifies on low balance, pauses new charge-bearing operations when funds are insufficient and resumes eligible pending work after replenishment, preserving all original accounting and operation identities.
- Existing transactions remain reproducible and explainable using their actual original versions and decision-time restrictions.
- Normal PIB execution uses a common policy-resolution contract, avoids excessive DB reads, and fails safely when authority is uncertain.
- Existing Admin attributes appear **once**, not in both an old panel and a new competing policy editor.

## 2. Vocabulary and scope

- **Policy family/group:** a coherent, independently manageable set of related operational decisions (provisional grouping, not yet accepted schema).
- **Policy revision:** immutable versioned content, schema version, unique identity and canonical content digest.
- **Active binding:** scope-specific reference to the effective revision; distinct from the immutable revision.
- **Transition:** attributed staging, validation, activation, reversion or revocation event with effective time and prior/new identity.
- **Effective policy set:** the compatible revisions applicable to a specific request/owner/programme at a specific decision point.
- **Run snapshot:** the effective policy-set references captured for a new journey.
- **Operation attribution:** the exact revision set and relevant restrictive overlay checked for a consequential operation.
- **Legacy attribution:** verified historical identity, or explicit UNKNOWN/UNAVAILABLE when earlier evidence is insufficient.
- **Programme:** long-lived ownership/purpose and lifecycle identity for an ongoing activity, independent of individual UAT exercises, funding windows and policy revisions.
- **Funding allocation:** immutable, explicitly authorized addition to a Programme's available funding, with approval provenance, scope, currency/amount, idempotency and effective time. Not itself a policy revision or replacement programme.
- **Available-to-commit balance:** approved allocations minus settled obligations and outstanding reserved/uncertain exposure, applying existing financial eligibility rules; not an estimate based solely on posted spend.
- **Budget-based suspension:** reversible admission pause on new charge-bearing work when remaining authorized funds are insufficient; it is not cancellation, an excuse to discard ambiguous operations, or a total loss of read-only application access.
- **Installation:** an independently configured PIB deployment/state set (for example local DEV versus pib-dev), not a required unit of policy replacement.

**In scope for inventory:** all supported operationally configured authorities, persisted Admin settings, resource capacities, source/discovery rights, approved optional capabilities, and implementation-version pins that affect admission or behavior. The inventory determines what is **editable policy**, **secret/reference**, **code/semantic release artifact**, or **independent external authority**. Do not assume every versioned software constant becomes an Admin-editable policy.

**Out of scope without separate owner approval:** replacing Platform IAM; giving Admins authority to manufacture third-party licences or funding; removing the independent source-policy restore witness; making frozen evaluation/semantic contracts user-editable; new model/provider calls; destructive schema migrations; changing PROD deployment or widening privacy/consent/retention rights.

## 3. Functional requirements and acceptance criteria

These IDs are stable. Tests, migration records and future implementation issues must reference them.

### POL-001 — Live reconfiguration, no new installation/restart

**Requirement:** An authorized change to an existing supported policy value must not require a new PIB installation, container rebuild, process restart, or replacement of the Research Programme *solely to update that policy*. The application discovers and applies the validated effective revision through its normal running interfaces.

**Acceptance:** In an already running PIB, Admin validates and activates revision N+1; a new eligible request observes N+1 without restart/reinstall or new Programme, and ongoing work follows defined pinned-versus-live guard semantics. An unauthorized/incompatible change is rejected with no partially effective revision. A normal code/schema deployment to introduce *new functionality* is a different event and not prohibited by this requirement. Existing spending/rights approval requirements remain mandatory.

### POL-002 — Comprehensive Admin frontend

**Requirement:** The existing Admin frontend provides discover/list, detail, source-of-authority, edit-as-new-revision, compare/diff, validate, stage (if needed), activate/revert, history, dependency and effective-state views for every manageable policy family; no parallel required command-line/manual-file workflow for normal policy-value changes.

**Acceptance:** Admin can complete a full supported revision lifecycle from the browser; proposed changes and validations are visible before activation; server-side authorization is decisive even if UI controls are bypassed; transitions show actor and outcome. Workflows requiring independent approval/witness must remain honestly pending until actually authorized, never falsely report success.

### POL-003 — Immutable, versioned policy content

**Requirement:** Every revision has stable family ID, revision ID/number, schema/version, bounded validated body, content digest, scope and creation provenance. Historical revision bodies and audit transitions are append-only. Activation/reversion updates an explicitly versioned active binding, not a historic body.

**Acceptance:** Concurrent/stale activation attempts and duplicate idempotency keys with changed content fail safely; exact retries return the original result. Older versions remain byte/semantically reconstructible. A revert is a new audited transition that does not undo permanent source-rights revocations, expiries or later safety restrictions.

### POL-004 — Independent coherent groups

**Requirement:** Policy attributes are grouped according to responsibility and authority, enabling unrelated groups to be revised independently while declaring cross-group dependencies and precedence.

**Acceptance:** Updating provider presentation/selection does not silently rewrite source or funding authority; incompatible joint states are rejected or fail closed before use. A dependent run can explain its resolved versions. Group boundaries are proposed in design after a complete attribute inventory, not assumed from this draft.

### POL-005 — PostgreSQL persistence with recovery safety

**Requirement:** All in-scope definitions, revisions, active bindings, transition/audit records and durable attribution references are persisted in the existing PIB PostgreSQL environment. Secret values are handled through the existing protected secret boundary, not copied into policy JSON. Restore safety that depends on independent monotonic evidence must be retained.

**Acceptance:** Restart and recover verified DB state reconstruct the same effective policy and history. A stale DB restore cannot resurrect withdrawn/revoked access, overwrite an immutable version or reset financial reservations. Unavailable/mismatched DB or required witness prevents unsafe authorization. No unverified claim that DB persistence alone replaces the current source-policy external journal.

### POL-006 — Central application-owned policy APIs

**Requirement:** Provide a PII/PIB-owned policy-resolution and management contract, with consistent API behavior for Admin management, validation and PIB internal consumers. Existing enforcement points remain authoritative where required; central management must not create a second weaker policy engine or an extra external service by default.

**Acceptance:** Inventory proves one authoritative owner and decision path for each attribute; API and schema versioning are explicit; business modules can resolve applicable revisions without directly parsing deployment policy files as the source of mutable values. Financial reservations and source/storage/brief release are still enforced at their authoritative transactional boundaries.

### POL-007 — Regular-user validate-only policy access

**Requirement:** Regular users may request scoped eligibility/validation decisions for actions they are authorized to attempt, but cannot list policy internals, edit, stage, activate, revoke, revert, view sensitive policy bodies, infer other users' configuration or access administrative audit records.

**Acceptance:** USER can obtain a bounded permit/deny/unavailable result and safe reason code for an owned request; it has no policy mutation or funding side effect. Anonymous, cross-owner, cross-tenant and enumerate/disclosure attempts are denied. Validation alone does not reserve cost, grant a licence or guarantee future eligibility at execution time.

### POL-008 — Full authorized Admin management, bounded by independent authority

**Requirement:** Admin provides complete in-scope management powers, including read/history, create revised content, validate, propose/stage and activate/revert/revoke, with authenticated actor, installation/tenant/programme scope and audit. "Full access" does not mean permission to edit immutable history, bypass approval requirements or independently grant money, consent, source licences or unsafe provider dispatch.

**Acceptance:** Authorized Admin can perform each supported operation without manual DB manipulation. Unauthorized scope, absent required approval, stale expected revision, invalid proof or unmet independent source-witness state returns a clear non-success. No privileged route bypasses source/IAM/privacy/independent-review gates.

### POL-009 — Low-overhead, correct caching

**Requirement:** Because policy updates should be rare, ordinary safe reads should be served efficiently through version-aware caching or equivalent reuse. Activation/restriction changes must become effective according to explicit consistency semantics, not an arbitrary stale TTL. No new cache server is presumed.

**Acceptance:** Multi-process/concurrent reader tests verify read-after-activation and no mixed policy-set versions. A stale cached allowance cannot authorize revoked rights, overfund a financial operation or weaken safety controls. DB/cache outages produce a defined safe availability outcome, not silent fallback to outdated broader grants. Repeated ordinary requests do not need to fetch full immutable policy bodies on every call, subject to authoritative critical checks.

### POL-010 — One source of truth; no Admin duplication

**Requirement:** Reuse and consolidate the existing persisted Admin Provider Administration and nine Application Capability settings, as well as the existing source-policy lifecycle, rather than duplicating fields in new tables or separate editable views. Each editable attribute has exactly one owner, storage path, effective resolver and Admin editing surface.

**Acceptance:** A mapping from all current configuration attributes to their post-migration owner is complete. Old and new UI/API entrypoints, if temporarily retained, delegate to one canonical authoritative value and cannot diverge. Migration checks detect conflicts rather than silently selecting an arbitrary copy. Existing functioning configuration is not reset.

### POL-011 — Complete historical policy attribution

**Requirement:** Persist run-level applicable revision references at admission, plus operation/decision-level attribution to every consequential policy actually consulted at its decision/commit boundary, including changes during a run, revocations, independent restrictions and source rights. Retain the exact historical revision values and provenance, not merely current settings or a display label.

**Acceptance:** Given a previous tracking/run/operation ID, an appropriately authorized Admin can reconstruct (a) the admitted set; (b) the effective decision-time versions/digests/attributes; (c) relevant activation/revocation events; (d) safe allow/deny reasons and proof of source, capacity and funding authority, including the relevant immutable Programme funding allocation/ledger events, top-ups and spending/reservation decisions. A run started under N but dispatched or committed under a later N+1 restriction shows both truthfully. Old receipts/request fingerprints are not rewritten. For pre-migration transactions with insufficient evidence, the display explicitly says UNKNOWN/UNVERIFIED rather than inventing a version. Normal USER access remains bounded and private.

### POL-012 — Long-lived Programme lifecycle, incremental funding and safe resumption

**Requirement:** A Programme is a durable, ongoing entity identified independently of particular tests, funding windows, policy versions or activities such as UAT. Authorized Admins can allocate additional funds to the *same Programme*, in multiple immutable, attributable funding events, without programme reinstallation, replacement or process/container restart. PIB tracks commitments against the cumulative authorized funding; notifies the Admin as the usable balance nears exhaustion; suspends admission of new paid operations when funds are insufficient; and resumes eligible pending work after valid replenishment. There is no implicit requirement to create a new Programme for another UAT/test activity or policy revision.

**Acceptance criteria:**

1. **Stable identity:** Create one Programme and process at least two separately approved top-ups over time. The Programme ID, existing run IDs, historical approvals, operation requests/receipts and prior policy-version records remain intact. The Programme can continue beyond a finite test window, subject to separately applicable authority/expiry.
2. **Explicit immutable funding:** Each initial allocation and top-up is a distinct, append-only, Admin-authorized funding event with stable allocation ID, programme ID, amount/currency, actor, approval reference, timestamp, scope and idempotency identity. Repeated authorized submissions do not double-credit; rejected/unauthorized top-ups have no monetary effect. Policy activation or reboot never refills or rewinds the ledger.
3. **Accurate balances:** Show the Programme's total approved funding, settled spend, reserved/unknown obligations and *usable* balance. Admission must use the existing authoritative, race-safe financial reservation and commitment checks, never simply the displayed balance or informational provider budget.
4. **Low-balance notification:** Issue an Admin-visible alert when the usable balance crosses a defined low-balance trigger. Alerts are traceable and avoid repeated notification storms. Threshold value, delivery channel and acknowledgement/reset semantics are design decisions, not assumed fixed values.
5. **Exhaustion suspension:** If a prospective paid operation cannot be authorized against available funds, the Programme enters an observable funding-limited/suspended state for *new charge-bearing dispatch*; no unapproved borrowing/negative spend occurs. Read-only history and permissible non-paid functions remain accessible. A dispatched, unsettled or ambiguous operation retains its exact original identity and outstanding exposure; pausing does not cancel, retry, waive or zero it.
6. **Replenishment and resumption:** After a valid top-up, the available balance updates atomically and eligible paused work may resume **without reinstall or restart**, after renewed IAM, source, consent, privacy, policy, capacity and financial admission checks. New operations may start when funds suffice; an ambiguous already-dispatched operation is *never automatically retried* under a new identity. Work that is terminally failed/cancelled or independently blocked remains in its proper state, not resurrected merely by funding.
7. **Activity independence:** DEVELOPMENT, UAT and later production-like activities are modelled as appropriate testing/release contexts or scopes—not fixed, mandatory Programme types or per-activity funding programme replacements. Any separation required for access, accounting or environment isolation must be explicit in the architecture rather than assumed from today's `ResearchProgram.stage` enum.
8. **Audit and history:** Admin can reconstruct a Programme's funding timeline and show which authority, reservations and policy revisions governed each previous charge-bearing decision, without changing historical values.

**Compatibility note:** Today's `ResearchProgram` has immutable funding fields, expiry, `DEVELOPMENT|UAT` stage and programme fingerprint; cloud-live authority pins its complete configuration digest. This requirement intentionally changes that **future operating model**. It does **not** authorize rewriting an existing funded Programme, modifying past approvals, draining/releasing unknown holds, or attempting a live migration before a separate reviewed design and rollout. In the design, distinguish long-lived Programme identity, immutable approved funding increments, separately versioned operating policy, authoritative actual spend/reservations, and independently pinned run/operation records.

## 4. Cross-cutting preservation requirements

These are independently testable acceptance gates, not optional implementation preferences.

- **SEC-01 — Authorization:** Preserve Platform DEV IAM, tenant/owner isolation, privilege separation, explicit source restrictions, consent and secret handling; policy text/model output is never an authorization grant.
- **FIN-01 — Conservation:** No policy activation/refund/reset/reinstallation path may fabricate programme approval, capacity, spending headroom, settlement or replay. **Only an explicitly authorized, immutable funding allocation can increase Programme funding headroom**; existing known/unknown charges and reservations retain exact identities. Top-ups must never retrospectively authorize an earlier over-budget operation.
- **SRC-01 — Rights and restore:** Reuse source-policy #165 lifecycle and independent operator witness. Retirement versus historical revocation, expiry, retention, negative restrictions and source-location checks remain differentiated.
- **EVD-01 — Evidence integrity:** No historical passage, citation, original model request/response, publication review, decision, version envelope or immutable artifact is altered merely to migrate policy management.
- **RUN-01 — In-flight semantics:** Immutable admission pins remain attributable. Current restrictive policy is checked at decisive boundaries where required; policy change never silently produces a new paid operation or implicit retry.
- **REL-01 — Safe rollout:** Additive/backward-compatible migration, explicit preflight, no active change during requirement/design work, witnessed restoration/rollback, and separate authorization for DEV deployment and paid acceptance.
- **PERF-01 — Complexity restraint:** Reuse existing PIB modules, database, administration, security and telemetry. No unnecessary service/cache infra, additional agent/model stages or repeat LLM calls.
- **AUD-01 — Audit:** Attribute creation, validation, activation, revocation, rejection and recovery to exact authorized actor and scope; protect immutable records against application-serving writes.

## 5. Provisional inventory to investigate (not an assertion of live values)

| Existing authority / surface | Examples | Current general mechanism | Inventory/design concern |
| --- | --- | --- | --- |
| Research Programme | programme ref, approval, stage, expiry, budgets, tariff, model, scope, limits, optional approvals | Immutable programme fingerprint + installed record | Evolve from one-off DEVELOPMENT/UAT programme to stable ongoing Programme identity; separate historical programme binding from new policy/funding authorities |
| Runtime limits and output capacity | steps/model/tool calls, max total tokens/cost, role input bytes/output tokens | Programme limits + optional capacity amendment | Version/independent activation without retroactive alteration |
| Source policy | grants, host/path, fetch/retain/display, expiries, revocation | Versioned policy, SQL records + independent restore witness (#165) | Reuse lifecycle and finish Admin integration; preserve witness |
| Provider and discovery authority | Exa rights, optional discovery adapters, tariffs | Protected research configuration + Admin provider controls | Distinguish approved rights/fees from enabled switches |
| Cloud funding authority | approval ref, model/research partitions, config digest | Protected cloud authority and retained ledgers | Distinguish existing immutable environment guard from new approved Programme top-up ledger; no silent budget refill or relaxed provider/approval guard |
| Programme funding lifecycle (target, not yet implemented) | initial allocations, additional top-ups, spend/holds, usable balance, alerts, funding suspension/resume | Today distributed across installed programme/cloud/local ledgers; no assumed runtime top-up support | Canonical, append-only funding events; notify, pause, safely resume with same Programme identity |
| DEV recovery admission | owner allowlist, expiry, optional recovery pins | Protected programme-bound configuration | Versioned opt-in, no unauthorized release of experimental capability |
| Admin Provider Administration | enabled, informational budget, model selection, credential status | Database-backed Admin API and protected SecretStore | Single source of truth; budget metadata is not spend authority |
| Admin Application Capabilities | nine on/off fields incl. public source, brief, recurring, World, Attention, personalization | Database-backed Admin API | Preserve operational semantics, avoid duplicate controls |
| Run/agent/version envelopes | prompt, semantic review, runtime, component and schema versions | Versioned code/run pins | Some are software release artifacts, not Admin-editable policy values |
| Privacy, retention, IAM and publication protections | task privacy, consent, source expiry, independent review | Distributed domain and external authority enforcement | Inventory as invariant/decision source; no weakening or unapproved editability |

**Required inventory columns:** unique attribute; semantic meaning; authoritative owner; scope; default; current storage and confidentiality; deployed effective value/evidence; existing Admin route/UI; validation; dependencies; change/rollback procedure; expiry; caching; run/operation attribution; proposed group; migration and tests. Clearly separate **supported in main**, **deployed to pib-dev**, and **actually active in pib-dev**; repository code alone cannot establish private live values.

## 6. User journeys that must be designed and demonstrated

1. Admin views effective policy groups with source of authority, revision, status and dependencies, without exposing secrets.
2. Admin edits an existing value to create a candidate immutable revision; previous values remain unchanged.
3. Admin validates a candidate, sees compatibility, funding/source/authority requirements, and receives clear denial for an invalid candidate.
4. Admin activates an authorized compatible revision; new work observes it without restart or new installation.
5. Admin safely reverts a revision. Revocations/expiries/historical evidence cannot be rolled back by reversion.
6. Two Admin sessions race an activation; exactly one consistent transition wins, duplicates are idempotent.
7. A USER validates an owned action without seeing administrative policy bodies or causing a paid request.
8. An Admin opens an old transaction and inspects its admitted policy set, per-operation versions, effective restrictions and original values.
9. A policy changes during research; operation-level revalidation denies unsafe new work while unchanged historical attribution and financial accounting survive.
10. A process/restart, DB rollback, journal outage or cache mismatch occurs; no stale broader policy is served.
11. Migration begins from an existing populated DEV with saved Admin settings and source policy; no duplicate attributes, lost evidence, new funding or reset of unresolved charges.
12. An Admin makes two approved funding allocations to the same Programme across its lifetime; no new installation, programme or restart is required; the immutable funding history and past run attribution remain inspectable.
13. PIB approaches a low usable balance, notifies Admin once per defined threshold event, refuses new chargeable dispatch when funds are insufficient, then resumes eligible paused work after authorized top-up. Already-dispatched uncertain operations are neither retried nor reclassified.
14. UAT is initiated as an activity/context under appropriate Programme permissions rather than requiring replacement of an expiring UAT-specific programme. Historical stage/programme scope is preserved until reviewed migration.

## 7. Decisions intentionally deferred to architecture review

- Exact grouping and whether bindings are installation-, tenant-, programme-, owner- or capability-scoped; precedence and conflict rules.
- How long-lived Programme identity, immutable **incremental** funding authorizations and editable operating/resource policy revisions coexist with today's immutable funded programme/run fingerprints, original tariffs, fixed DEVELOPMENT/UAT stage and expiry. Define separate scope/approval and migratable compatibility before changing live semantics.
- Programme funding low-balance threshold, notification delivery/deduplication, available-balance calculation, partial insufficiency, state transitions and safe continuation of interrupted/pending work; define what 'resume' means without replaying ambiguous calls.
- Which rules are operator-editable versus code/semantic release pins or independent external decisions.
- Security and approval workflow: whether some activation types require another actor, what the operator witness must commit, and acceptable UI treatment.
- Immediate activation is preferred for v1; scheduled activation is not approved or required.
- Cache architecture/invalidation consistency across processes, recovery behavior, and when to issue authoritative database reads.
- Data model/API naming, version migration, archival/retention, performance targets and actual policy-comparison formats.
- How to expose safe regular-user validation without disclosing sensitive rules or offering an oracle.
- Handling incomplete pre-migration versions and current private DEV policy evidence.

Record decisions with rationale, affected requirement IDs, scenarios, failure behavior and independent review. Do not silently resolve boundary conflicts by weakening existing contracts.

## 8. Deliverables, review gates, and traceability

1. **Requirements (this draft)** — owner review of POL-001–POL-012, exclusions and acceptance criteria, including the clarified ongoing Programme/funding operating model. Stable IDs remain traceable.
2. **Actual policy inventory** — all attributes and authorities, existing and deployed; exact active DEV values only through approved read-only inspection.
3. **Architecture and migration proposal** — alternatives and minimal preferred design, schema/UI/API, cache, source witness, funding, historical attribution, rollout/recovery, complexity and cost.
4. **Implementation issues** — split only after the owner accepts the requirements and architecture; each issue cites requirements/tests and permitted changes.
5. **Verification** — unit, integration, SQL concurrency/recovery, security negative tests, Admin browser, historic replay, existing programme/financial/source regressions and explicitly authorized live acceptance.

A traceability matrix is required before implementation: **Requirement ID -> authority/attribute -> contract/API/UI -> scenario -> automated test -> outcome/evidence -> release gate**. For inherited controls, use existing tests rather than creating a second verification engine.

## 9. Relevant current sources

- [Research Programme and capacity](../../src/pib/persistence/research_execution.py)
- [ResearchConfiguration, admissions and readiness](../../src/pib/bootstrap/research.py)
- [Source policy contracts](../../src/pib/tools/source_policy.py), [application lifecycle](../../src/pib/application/source_policy.py), and [approved #165 lifecycle contract](../contracts/source-policy-lifecycle-v0.1.md)
- [Current application capabilities](../../src/pib/application/capabilities.py), [provider administration](../../src/pib/application/provider_administration.py)
- [Runtime resource limits](../../src/pib/runtime/models.py), [output capacity roles](../../src/pib/model/capacity.py)
- [Cloud live authority](../../src/pib/bootstrap/cloud_live.py), [DEV capacity candidate](../deployment/pib-dev-capacity-2m.md)
- [Admin API routes](../../src/pib/api/product_api.py), [collaboration and change boundaries](../../AGENTS.md)

**Open review status:** The owner agreed to the ongoing Programme and funding-replenishment direction; the design and exact mechanics remain unapproved. No architecture, UI design, DB migration, actual DEV policy revision, acceptance test or deployment is claimed by this requirements-only document.
