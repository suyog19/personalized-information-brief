# PIB Centralized Policy & Ongoing Programme — Architecture Options v0.1

**Status:** PROPOSED DESIGN FOR OWNER REVIEW — NOT ACCEPTED, NOT IMPLEMENTATION AUTHORITY.  
**Date:** 12 November 2026  
**Tracking:** [Epic #179](https://github.com/suyog19/personalized-information-brief/issues/179) · [Design Issue #182](https://github.com/suyog19/personalized-information-brief/issues/182)  
**Requirements:** [PR #180](https://github.com/suyog19/personalized-information-brief/pull/180), POL-001–POL-012.  
**Inventory:** [PR #181](https://github.com/suyog19/personalized-information-brief/pull/181) at `39df0cc14b483ebfcf70fa1dd40911723ff0dcbf`; its source baseline `4f5c0dce94b8fcb5833f1fd2b30e8b36f68b11e6`.  
**Platform Notifications:** Source inspected on `suyog19/suyogjoshi-platform` main at source refs; live delivery/IAM/deployment not checked.  
**Evidence limit:** static source/contracts/SQL and owner decisions only; no application, DEV database, Cloud or provider execution. No new tests. **No live data deletion or migration is authorized.**

## 1. Decision statement and top-line recommendation

The owner wants a **long-lived tenant-owned PIB Programme**, one tenant default Programme in v1, automatic mapping of newly registered tenant users, a **single logical common budget** for all eligible charge-bearing PIB activities, direct Admin top-ups without a second human approval, activity/user/operation spend attribution, low-balance alerts at **20% of cumulative approved funding**, funding-limited admission and **automatic safe resumption of genuinely undispatched eligible work**. Every operational policy should be dynamically managed through the existing Admin experience, with immutable revisions and historical operation-level attribution. Prompts, semantic/evaluation algorithms and schemas stay release-managed. Restrictive security/rights/consent/provider controls must be checked at the relevant current enforcement point; admitted run operating ceilings remain pinned.

**New owner migration preference (important):** Existing disposable PIB application/DEV data may be dropped **if that materially avoids unnecessary migration effort**. Prefer a one-time **fresh-start cutover**, after explicit, reviewed disposition of financial obligations and independent safety/audit/retention evidence, rather than maintaining a complicated compatibility migration for otherwise disposable historical test activity. This is permission to **design** for a destructive option, **not permission to execute a deletion**.

**Recommended architecture to evaluate:** Stay inside the current integrated PIB application and PostgreSQL. Add a stable tenant Programme identity; **one canonical Programme finance admission/obligation journal for future charges**, with the existing Runtime, source, consent, provider and domain-level guards retained; adapt each currently distinct charge path to this admission rather than sum existing ledgers as credits. Reuse current provider/capability/trace administration and the witnessed source-policy lifecycle. Add minimal versioned policy records **only for operational settings without a suitable existing owner**, plus a common resolver/attribution contract (not an extra service/engine). Use the existing Platform Notifications worker through a narrowly authenticated new PIB event integration if suitable; do not assume its current closed event set already accepts alerts.

This is a **candidate**, not an approved design. The alternatives and evidence gates below must be independently challenged before any implementation.

## 2. Fixed decisions versus decisions requiring design

| Concern | Owner-decided outcome | Design work, not yet approved |
| --- | --- | --- |
| Programme scope | Tenant/organization owner, one default ongoing Programme per tenant, new tenant users auto-resolved, no v1 manual mapping/timebound variants | Trusted tenant binding and tenant/installation isolation when today's Admin rows are singletons |
| Budget | One common logical Programme pool; visibility per activity, user, run, operation, provider | Actual authoritative charge owner across P/R/L/C, legacy liabilities, cross-store transitions |
| Top-up | Direct authorized Admin, no second actor; immutable allocation, amount/reason/actor/time, usable after confirmed commit | Currency/precision, safeguards, limit ceilings, provider account credit and evidence |
| Suspend/resume | Durable pre-dispatch waiting for funding; auto resume after top-up and current revalidation; never retry ambiguous/terminal/expired operations | Safe checkpoint granularity, race/restart behavior and distinction from existing recurrence and IAM waits |
| Alerts | Below 20% of cumulative authorized funds and insufficient-admission event; deduplicate | Delivery, durable rearm/dedup, Admin recipient, rate/failure recovery; Platform reuse |
| Policies | Manage operational values live via existing Admin; governed rights only within independent authority; prompts/semantics/schemas release-managed | Per-attribute classification, grouping, domain-specific approval/activation and cache bounds |
| Effective time | New operational revisions for new runs; old run limits pinned; current restrictive rights/consent/provider gates apply at relevant boundary | Exact per-family boundary, races, restoration and attribution |
| Legacy data | May discard disposable existing DEV/application data to simplify migration | Specific destructive data scope, required historic/financial/rights evidence retention and exact approved cutover |

## 3. Alternatives — Programme finance

**Why the boundary matters:** The corrected inventory documents `P` (aggregate Research Programme SQL), `R` (Runtime operation reservation), `L` (inclusive local file budget), `C` (conversation activity barrier) and independent `X` (historical evaluation allowance). A single external model charge may appear in **multiple** envelopes, which are *not* multiple sources of funds. Some generic Intent/Presentation calls may have only R and an optional L without a verified installation-wide funded envelope. The model must not claim a unified balance by adding their totals.

| Option | Design | Benefits | Risks / unmet outcome | Assessment |
| --- | --- | --- | --- | --- |
| **F-A: Federated overlay** | Add common Programme funding/headroom reservation as an outer guard but retain existing P/R/L/C as independently funded gates. | Small initial change; reuse existing ledgers and their local checks. | Old fixed P/L budget windows can block a fully funded Programme; multiple holds for same external call; crash and reconciliation across SQL+file, balance complexity; top-ups may still require file/Programme replacement. **Not sufficient as permanent v1 model** without special amendments. | Useful transition/testing shim, not recommended as final authority. |
| **F-B: Canonical Programme obligation authority with adapters** | Use one PostgreSQL Programme funding/allocation/charge identity ledger as the **funding authority for future programme-eligible external consumption**. Each charge path reserves against it once using stable original operation identity **before** external dispatch. Existing Runtime per-run, source/rights, conversation whole-activity, tariff and model bounds remain independent checks. P/L financial wrappers are adapted to the same operation/receipt identity or explicitly retained as non-credit protective checks during a bounded transition. | One cumulative budget, coherent top-ups, traceable spend, database atomic admission across tenant users, honest alerts; avoids pretending overlapping ledgers are additive. | Requires careful per-call integration incl privacy/presentation/feedback/child research; crash windows still exist between DB, provider and existing wrappers; old historical P/L obligations require explicit disposition. | **Preferred target**, especially with one-time fresh-start cutover and rigorous integration tests. |
| **F-C: Replace all ledgers, Runtime and execution finance** | Build a new generic finance engine, replace P/R/L/C, rewrite old histories. | Conceptually uniform. | Very broad change, loses mature guards and evidence, high risk/cost; violates minimal-change principle. | **Reject for v1**. |

**Preferred interpretation of F-B:** One *logical owner* of spend, not one giant distributed transaction. The Programme ledger records **one monetary obligation per external provider/tool operation**. It can contain a pre-dispatch hold, exact known cost, or unresolved hold, while other preconditions and envelopes constrain but cannot independently create a second credit or dispatch lane. Existing Runtime operation identity and receipts are still the definitive provider/usage evidence. A new required checkpoint must be shown to cover *all* paid model/tool paths; otherwise the single Programme budget is only aspirational.

### 3.1 Proposed authority records (conceptual, not an accepted schema)

| Concept | Minimal fields / invariants |
| --- | --- |
| `Programme` | Stable programme_id, tenant_id, status, created_at, default-for-tenant binding; **no fixed expiry or mutable historical approved budget embedded in identity**. V1 one default Programme per tenant; user membership resolved from trusted IAM tenant, not user-submitted programme ID. |
| `FundingAllocation` | Immutable allocation_id, programme_id, amount, currency, Admin actor, reason, committed_at, idempotency key, immutable content hash; unique exact command. Sums provide cumulative approved funding. No approval by second person in v1, but authentication/authorization mandatory. |
| `ProgrammeCharge` | Unique stable billable-operation key, programme, tenant/owner, run, activity/stage, provider/model/tool, tariff ref, original request/funding/policy references, reserved amount, known actual if available, financial status, dispatched/unknown disposition and immutable receipt references. Allowed monotonic status advancement with checked identities. |
| `FundingWait` | Original work/run identity, exact pre-dispatch checkpoint and required cost/capacity, blocked_at, reason, idempotent resume-claim state, funding generation/attempt identifiers, observed owner/rights/plan/capability/version context, expiry/deadline. Must never contain an ambiguous attempted dispatch. |
| `FinancialSummary` | Read-only authoritative projection: `approved = Σ verified allocations`; `exposure = Σ settled known costs + Σ unreleased reserved/unknown exposure` **without double counting**; `available_to_commit = max(0, approved - exposure)`; optional reserved future-budget partitions only where independently mandated. Do not use advisory `remaining_budget()` or provider `budget_usd` for admissions. |
| `FundingAlertEvent` | Immutable crossing/funding-insufficient event with programme, balance generation/level, threshold, created_at, dedup/event key, delivery state pointer and failure visibility. Delivery status cannot change authoritative budget. |

**Data types:** Prefer `Decimal` plus explicit fixed USD denomination for v1, not floating-point arithmetic for new funding events. Proposed user-facing top-up currency/precision and upper bound must be owner-reviewed. Exact monetary conversion and precision when interfacing with existing provider tariffs/float receipts require tests and conservation proof.

**Important unresolved question:** If an old installation has outstanding uncharged/unknown paid operations, a fresh v1 Programme cannot simply treat those as free or as a new approved credit. Preserve a **content-minimal legacy liability register** or separately retained protected original financial authority until reconciliation/retention policy allows disposal. Decide whether old obligation exposure must constrain any further spend by the same tenant/provider account; this is a migration/authorization gate, not a math assumption.

### 3.2 Proposed reservation and settlement boundary

1. Authenticate trusted owner+tenant and resolve **the** default Programme; determine operation type and scope.
2. Perform all applicable **pre-dispatch** validity checks: active Programme, run/operation pins, model/tariff, current feature and provider selection, source/consent/privacy authority as appropriate, source witness, any accepted plan, resource/call bounds and expiry.
3. Under PostgreSQL Programme funding lock, insert or recover the **same** durable `ProgrammeCharge` reservation by stable operation key. Check cumulative money *and* overlapping run/activity ceilings without adding those as credit. If insufficient and **no provider dispatch ever happened**, persist a safe funding-wait checkpoint; no model/tool request.
4. Claim the existing Runtime operation under its prior identity and retain exact dispatch evidence; if a crash occurs between Programme reserve and Runtime claim, keep a conservative hold and reconcile from original proof. Do **not** infer NOT_DISPATCHED solely from absent response.
5. Dispatch once using existing provider adapter; record exact attempt/receipt/usage/outcome. A network 200 with truncated/no reliable receipt remains unknown and holds its reservation.
6. Advance financial cost monotonically from verifiable receipt, preserving known FAILED charges and tariff-overrun freeze. Never silently release a held amount on timeout, restart or new funding.
7. Update available-to-commit projection and queue non-blocking, idempotent threshold events.

**A critical design test** is whether all PIB calls—including independent privacy/minimization, presentation, child Research, feedback/learning, and future provider discovery—use the admitted charge key without duplicate reservation/dispatch. F-B cannot be approved until adapters and crash windows are fully enumerated and tested.

## 4. Alternatives — Policy management and storage

| Option | How it works | Upside | Downside | Assessment |
| --- | --- | --- | --- | --- |
| **P-A: Domain-native revisions + a common management/resolution contract** | Keep existing `admin_capabilities`, `provider_administration`, `active_llm_configuration`, `llm_trace_settings` and corresponding auditors; use their CAS+snapshot history. Reuse witnessed `source_policy_*` tables. Add independent revision/binding persistence **only** for currently file-based editable operational settings. Expose an application-level resolver/validation API and unified Admin navigation. | Minimal duplication, small risk to established controls, natural independent authority, no new microservice/Redis. | More than one storage shape; need a coherent effective-selection/attribution contract, and explicit current-to-historical mapping across audits. | **Preferred**. |
| **P-B: Generic central revision registry for every family** | Copy all Admin values and source policies into one generic policy document+head store and make every subsystem read it. | Uniform interface and generic diff/rollback. | Competing values during migration, dual writes or wholesale replacement of mature source, privacy and provider guard code; danger of abstracting away independent authority. | Reject as the default; only consider a read-only materialized index, not a competing writable source. |

**P-A design principle:** Management can be centralized in **experience and contracts** without centralizing every enforcement implementation. Current SQL handlers remain authoritative for funding reservations, source/storage rights, consent/IAM and independent publication decisions. A `PolicyResolver` returns a typed, scoped collection of **effective revision references and validated configuration**; it is not the only place allowed/denied decisions happen.

### 4.1 Initial operational policy group proposal

The owner agreed **per-attribute classification**, not entire-service editing:

1. **Capabilities:** Nine existing Admin feature flags; future optional operational flags only after authorizing a release. Preserve singleton/tenant scope truth, historical audit and existing UI.
2. **AI Providers & Model Selection:** Existing provider enabled, selected model, active LLM, credential-status *references*; credentials remain in SecretStore; licence/tariff/funding independent.
3. **Run/Resource Controls:** New independently revisable model-call, tool-call, timeout, token role/capacity, per-run cost ceilings and supported operational allocations, constrained by original admitted run and actual funding.
4. **Research & Discovery Admission:** Approved discovery modes and managed opt-ins only within source/licence and programme validity, with source-rights independently protected.
5. **Source Rights:** Existing dedicated grant/policy stage/activation/revocation/witness lifecycle; source rights provenance, expiry, and negative restrictions not editable as magic toggles.
6. **Programme Funding & Alerts:** Admin top-up and low-balance configuration as governed *financial operations/events*, not a general editable `approved_budget_usd` policy field. Funds are immutable allocations; spending obligations and alerts are operational records.
7. **Diagnostics:** Existing DEV trace setting as separate current Admin control, not a precondition for complete financial/history evidence.

**Not general Admin-editable in v1:** Prompt text, evaluator criteria, agent semantic workflows, JSON/wire schemas, executable skills/instructions, frozen evaluation data, IAM logic, privacy algorithms, security invariants and independent publication veto. Consent remains user-authorized. External rights remain independently proven. The first seven items are **provisional user-facing groups**, subject to the exact field register and authority review; a single generic group table is not prescribed.

### 4.2 Scope and zero-duplication strategy

- **Tenant Programme ownership:** `tenant_id` from authenticated Platform IAM, not any body parameter; automatic default Programme resolution for newly registered tenant users, no v1 user-to-Programme CRUD. Persist resolved Programme on run for historical attribution.
- **Existing Admin singleton limitation:** Current provider/capability/trace rows are **installation-wide**. An installation serving more than one tenant cannot pretend these are already tenant-partitioned. V1 may use one-tenant-per-installation **only with an explicit enforced tenant invariant**, or implement tenant-scoped settings migration where actual multi-tenant service is required. Select only after validating intended installation topology. Do not infer it from audit tenant labels.
- **Existing Admin UI:** Enhance navigation/details/history and reuse `/admin/providers`, `/admin/capabilities`, `/admin/trace-settings`, `/admin/executions`. Do not create a second editable grid for the same provider or capability flags. New `/admin/policies` may be a **directory/inspection page** with links to domain editors, not a shadow authority.
- **Source Admin:** `GET/POST stage` already exists; full activate/revoke requires protected coordinator and independent witness. A future browser workflow must obtain actual authenticated approval and safely hand off to that coordinator with an honest PENDING/FAILED/COMPLETED state. Admin role alone is not witness control.

### 4.3 Version, effective time and historical attribution

- **New runs:** capture the effective operational revision identities/config limits at admission. Existing runs preserve original operating ceilings until terminal completion (or new separately approved action); latest revisions do not silently raise previous max calls/tokens/cost.
- **Live current denials:** recheck restrictive source/consent/privacy/provider/identity authority at the appropriate boundary of a new action, storage or publication. A model attempt already authorized and dispatched under the accepted final provider admission rule may finish; disabling provider blocks the **next attempt**, not historical cost.
- **Operation evidence:** each consequential permitted or denied operation records the actual relevant revision ID/digest and current authority/epoch consulted, plus the decision/event identity. Avoid a guessed timestamp join; preserve whether a snapshot was pinned or revalidated.
- **Lawful erasure:** preserve necessary, permitted content-free financial/audit/rights references while erasing private passages/user records as required. Mark historical attributes `PURGED`, `UNKNOWN`, `UNAVAILABLE` or `LEGACY_UNVERIFIED`; never copy secrets or fabricate a deleted policy body. The availability of a DEV diagnostic trace is not required for the financial system to function.
- **Caching:** cache immutable content by digest and bounded memory if useful, not current grants by unbounded TTL. Retain current SQL and witnessed reads/locks for funding, revocation, provider and privacy at critical boundaries. Existing privacy caches use policy/owner/context keys and avoid repeated paid screening; invalidation should be scoped, not indiscriminate.
- **Versions as a vector:** independently mutable domain families may have different revisions. There is no requirement for one global sequence or universal policy-set ID if exact per-decision reconstruction can be proven.

## 5. Funding suspension and automatic resumption

**Initial v1 state model (proposed):**

```text
READY (eligible, undispatched)
  | insufficient available-to-commit funds, proven no dispatch
  v
WAITING_FOR_FUNDING (durable checkpoint, stable work identity)
  | confirmed Admin top-up + claim + all current checks pass
  v
READY_TO_DISPATCH --> DISPATCHED --> SUCCEEDED / KNOWN_FAILED / UNRESOLVED

Any waiting work -- deadline/rights/consent/plan/resource invalid --> BLOCKED / EXPIRED / CANCELLED
Any DISPATCHED/UNRESOLVED operation -- top-up --> NO AUTOMATIC REDISPATCH
```

A durable waiting work item is **not** a terminal FAILED Runtime operation. Existing Runtime supports a narrowly bounded pre-dispatch IAM wait and monitoring has durable occurrence/recovery; design must reuse these patterns where applicable, not change terminal record semantics by fiat.

**Resumption conditions:** same trusted owner+tenant and Programme; original run/work identity and request fingerprint; no prior paid attempt; valid accepted plan/canonical/version snapshot; source/retention and consent still valid; operator/feature/provider current authority; adequate cumulative funding and remaining *pinned* per-run resource/cost/call limits; no tariff freeze or unknown charge replay; atomic single-worker claim. If independently blocked, keep a reason without continuous paid retries.

**Automatic** means new funding triggers a bounded idempotent workflow to consider eligible waiting work, not a promise that every blocked or expired request will resume. No new LLM call merely to decide that an already-terminal operation should stay terminal. Define ordered/fair scheduling and stale wait expiry before coding.

## 6. Platform Notifications reuse assessment

**Code-confirmed current capability:** `suyogjoshi-platform` has a Notifications Lambda worker triggered via SQS, DynamoDB notification records and `messageId-channel-index` duplicate-delivery suppression, with SES email and Telegram channels. Its [retry model](https://github.com/suyog19/suyogjoshi-platform/blob/main/docs/operations/notification-retry-model.md) documents application-level three attempts/channel, SQS visibility/retry and a DLQ for Lambda failures. The [service manifest](https://github.com/suyog19/suyogjoshi-platform/blob/main/services/notifications/service.yaml) declares no public notification API routes.

**Binding constraint:** the [worker's closed `SUPPORTED_EVENTS`](https://github.com/suyog19/suyogjoshi-platform/blob/main/services/notifications/src/worker.py) currently recognizes message/training events, not a PIB funding alert. Sending an arbitrary `pib.programme.balance-low` message today would be **ignored**, not delivered. The existing contact `POST /messages` is a public intake route with anti-abuse/visitor semantics, **not** a secure admin-alert producer API. Do not abuse it to claim generic authenticated notifications.

**Reuse candidate:** Introduce a versioned, purpose-specific PIB alert event handled through the existing Platform queue/worker and channels, with minimally scoped IAM or authenticated internal producer; map Programme Admin recipient from trusted Platform identity, not from unvalidated event text. Use a PIB durable outbox or equivalent existing reliable publishing pattern with deterministic per-crossing event ID, sending asynchronously after financial commit. Idempotent consumer delivery and bounded retries needed. Include tenant isolation, environment stage safe recipient settings, SQS access, diagnostics and cost review. If Platform code/IAM or deployment creates disproportionate coupling, use a smaller existing supported notification pathway with the same security/durability contract; avoid a new unrelated mail service.

**Noncritical dependency:** A notification failure or slow queue is visible/retryable but must not rollback a valid top-up, block finance settlement, or permit additional paid dispatch. Verify actual Platform DEV deployment, supported producer path, IAM rights and recipient behavior before promising delivery.

**First alert trigger:** below 20% **of cumulative approved Programme allocations**, using conservative available-to-commit balance. Second event is insufficient money for a *specific* new paid admission. For v1 the 20% default need not be user-configurable. Suggest one deterministic event per level/crossing generation; re-arm only on a meaningful recovery above the threshold, avoiding floods when a top-up changes both numerator and denominator. The algorithm and user channels are an open design acceptance question, not an approved threshold change.

## 7. Fresh-start versus in-place migration

The owner explicitly welcomes discarding **existing disposable application/DEV data** to avoid unnecessary migration effort. This changes the preferred cutover approach, but does not eliminate financial, source, privacy, approval and immutable-evidence obligations.

| Option | Benefits | Remaining work / risks | Recommendation |
| --- | --- | --- | --- |
| **M-A: Full populated in-place migration** | Preserves existing requests, briefs and current UI history. | Highest schema/backfill/legacy cross-ledger mapping complexity; old finite Programme fingerprint/expiry may conflict with new ongoing identity; test data may not justify effort. | Not preferred for disposable DEV state. |
| **M-B: Fresh-start v1 with selective obligated-data preservation** | Introduces correct ongoing Programme, new policy revisions and finance authority cleanly; avoids treating legacy finite DEV runs as new funded operations. Less conversion and cleaner tests. | Must isolate/retain or legally dispose required existing financial liability records, source revocation/witness/restore evidence, consent/erasure audits and any legally required records. Requires explicit approval for actual data deletion and planned rollback. | **Preferred**, conditional on validated preservation/disposal plan and live DEV evidence before action. |
| **M-C: Reset all PostgreSQL/files/witness/ledgers unconditionally** | Lowest apparent up-front effort. | Destroys unknown provider financial exposure, allows stale rights resurrection/false new budget, loses required audit/consent evidence; unsafe and conflicts with requirements. | **Not acceptable.** |

### 7.1 Proposed clean-start sequence — gates, **not executable instructions**

1. **Inventory the exact installation** (commit, migrations, Programme IDs/expiry, live provider/capability/source/witness revisions, consent/retention, all financial receipts/holds) using authorized read-only metadata access; do not export private request/response bodies.
2. **Classify each legacy data category:** (a) disposable research/brief/test data; (b) content-minimal retained financial obligations and verifiable receipts; (c) independent source-policy revocation/restore witness history; (d) required consent/erasure/audit evidence; (e) protected secrets/credentials; (f) external provider billing liability that cannot be reset by deleting PIB rows. Define legal expiry and privacy-safe treatment for each.
3. **Establish legacy financial cutoff proof:** never make unknown or reserved obligations vanish; choose a protected minimal legacy liability store or controlled retirement of the original environment. Do not claim provider charges refunded, settled or safe to replay. Decide whether old obligations consume new limits.
4. **Plan isolated new v1 database/schema/installation identity** or controlled clean bootstrap and seed **one default Programme/tenant** with explicit initial funding allocation; never infer budget from obsolete provider controls or reinstall resets. Do not copy old paid receipts as fresh credits.
5. **Preserve independent safety epochs:** reconcile source witness and privacy/knowledge restore fences; do not reinstate an old positive source grant from stale SQL. Only create new rights/approval records with valid authority.
6. **Verify cutover/rollback:** test new admin policies, funding ledger, user auto-map, per-call admission, duplicate/dispatched/unknown recovery, retention and notifications. Restore path must not consume budget twice or resurrect withdrawn grants. Keep old application non-serving while legacy obligations remain protected.
7. **Owner execution checkpoint:** present exact data to be erased, protected retained obligations, any legally required erasure, affected running jobs and irreversible effects, backout plan and cost for **explicit owner authorization** before deleting any old storage.
8. Only then perform a separately approved deployment/cutover. Accountable final reports distinguish newly minted authority from retired historical data; do not promise restoration of erased user content.

## 8. Suggested phased implementation **after** architecture acceptance

This is sequencing guidance, not authorization to create code or implementation PRs.

| Phase | Scope | Exit evidence |
| --- | --- | --- |
| 0 — Design and owner review | Confirm F-B/P-A/M-B alternatives, scope, monetary precision, external approval evidence, provenance and valid resumption | Approved design record; no live mutation |
| 1 — Foundations | Tenant default Programme, canonical funding allocation/charge identities, scope and effective-operation revision model, privileged protections | SQL concurrency/idempotency, unambiguous denial before provider dispatch, audit proof |
| 2 — Paid-path integration | Every CF01–CF12 paid path uses canonical funding checks; retain existing Runtime/rights/semantic guards | No unfunded or duplicate external call, exact overlapping-envelope accounting under crashes; no provider calls required for deterministic gate verification |
| 3 — Policy & Admin | Common typed policy resolution, reuse existing Admin editors and source coordinator, run/operation attribution | CAS/version/caching/outage/tenant scope + complete historical revision tests |
| 4 — Suspend & alert | Durable WAITING_FOR_FUNDING, post-top-up recheck, Platform notification event/outbox | Single resume claim, no ambiguous retry, threshold/dedup/failure isolation, mocked delivery tests |
| 5 — Fresh-start DEV cutover | Authorized state disposition, isolated new v1 environment/bootstrap and acceptance | Old obligations preserved/legally disposed, recovery witnesses intact, supported integration/browser/e2e acceptance; explicit owner go/no-go |

### 8.1 Verification matrix and high-value scenarios

- **Finance / POL-012 / FIN-01:** two top-ups under one tenant Programme; concurrent users racing the last cent; unknown/provider timeout; known FAILED charge; idempotent top-up replay; duplicate provider operation; reserve→Runtime claim crash; original provider receipt→aggregate settlement crash; nonfinancial capacity exhausted despite funds; full charge accounting across every CF01–CF12 route; no duplicate L/P money.
- **Run and expiry / POL-001/011/012 / RUN-01:** old run retains limits; live denial at next source/privacy/provider/financial boundary; accepted plan expiry vs funding wait; source revocation; cancellation/purge; resumed item has no prior dispatch; bounded worker retries; previously terminal remains terminal.
- **Policy / POL-002–010:** one source of editable state per group; stage/activate/revert/deny; existing Admin scope isolation; immutable revision history; historic and live restriction vector; witness mismatch; stale/cross-worker cache; no user policy oracle; correct inability to override IAM/source/provider approvals.
- **Migration / POL-005/011/012:** old unknown charge preserved without private payload; stale DB restore cannot reopen rights; original source rights revocation and privacy/consent epochs protected; no automatic transfer of old credits; erasure-safe historical UNKNOWN labels.
- **Notifications / POL-012:** threshold crossing and top-up rearm, insufficient-admission event, duplicate SQS messages, provider SES/Telegram outage, wrong tenant recipient, exhausted delivery and dead-letter visibility. No financial outcome depends on notification delivery.
- **Quality and cost:** supported Python3.11 unit/integration, PostgreSQL privileges/concurrency, Dapr/resume, browser Admin, independent QA. Fixtures cannot prove live semantics; actual `pib-dev` installation/effective state remains NOT VERIFIED. Paid provider checks require separate explicit authorization.

## 9. Outstanding design decisions requiring explicit review

1. **Top-up authority and amount safety:** USD precision, acceptable min/max per allocation, concurrency limit, actor authorization and whether Admin confirmation is sufficient for unusually large amounts (no second actor mandated for v1).
2. **Old financial obligations:** whether pre-cutover unknown/reserved exposure on the same provider account must debit the new Programme headroom; controlled archival/reconciliation and provable funding ceiling.
3. **Scope:** whether the first PIB installation serves exactly one tenant, and if so how to enforce that invariant, vs tenant-partitioned Admin settings from day one.
4. **Policy versioning detail:** per-field classification review against the 1,011-row bounded register; domain-native revision archival sufficiency and whether new operational groups need an append-only generic table only for themselves.
5. **Notification experience:** whether v1 must show in-app Admin alerts, send email, Telegram or combinations; event rearm/ack/cooldown defaults. The 20% trigger itself is agreed.
6. **Resumption granularity:** which existing checkpoints are truly undispatched and reversible; how far the existing Workflow/Runtime/recurrence APIs need an explicit nonterminal wait state; outstanding rights and plan expiry semantics.
7. **Retention-safe history:** minimum non-personal audit/evidence needed post lawful erasure and whether independently witnessed financial restoration is needed when a DB snapshot is old.
8. **Cloud and real-provider authority:** how new Programme spend is matched to genuine provider account limits and how partial `pib-dev` live settings are verified before cutover.
9. **Provider budget contract discrepancy:** historical fractional SQL values vs integer-only Admin API vs older decimal documentation. Treat the Admin `budget_usd` field as **informational** and decide whether to correct the contract to actual API or to remove this confusing field in a later version; do not change spend authority by renaming it.

## 10. Design review decision request

**Requested owner decision, not implementation approval:** Is F-B (single canonical Programme obligation authority with adapters), P-A (domain-native policies + common resolution/attribution), and M-B (fresh-start with independently protected minimal old obligations) an acceptable direction for a detailed implementation specification?

Before that decision, invite independent review on:

- Every paid external dispatch path and overlapping financial envelopes.
- Expiry, retention, revocation and source/privacy restore proof.
- Avoidable complexity, likely failures and end-to-end resource impact.
- Scope and unified Admin UX without duplicate mutable state.
- Actual Platform Notifications integration contract and cost.
- Whether the disposable-data permission materially simplifies cutover without fabricating spend/headroom or destroying required evidence.

**Nothing in this document authorizes deletion, deployment, code/schema edits, provider calls, settlement/release of unknown charges, financial top-ups, policy activation or merge of this or the earlier draft PRs.**
