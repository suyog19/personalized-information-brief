# Issue #165 Phase 2 design checkpoint

**Status: contract drafted; awaiting review; structural implementation not started.**
Recorded 10 November 2026. Baseline `14698431a3d81fec86c6d4aba76a15c85039f92f`.
The owner authorized Phase 2 subject to a design checkpoint, explicitly requiring
review of the lifecycle/activation contract before structural implementation.

Review target: [Source-policy activation and lifecycle v0.1](../contracts/source-policy-lifecycle-v0.1.md).
This design follows the [consolidated issue proposal](https://github.com/suyog19/personalized-information-brief/issues/165#issuecomment-6769487877).
The private Phase 1/dependency evidence remains owner-held; no original requests,
run identities, user records, financial exports or private grant configuration is
copied into this document or the PR.

## Review decisions

The proposed contract makes these choices concrete:

1. Store immutable grant versions and bounded policy manifests in the existing
   application database; atomically activate one manifest per enrolled programme.
2. Retire positive membership independently of historical revocation. Preserve
   explicit negative restrictions unless their change is separately authorized.
3. Enroll against the original programme/source-policy fingerprints. Never replace
   funding or token-capacity identities to change source configuration.
4. Serialize activation with short operation admission/commit fences; no network
   I/O under a DB lock. Recheck admitted authority after dispatch before accepting
   evidence. Retirement after evidence commitment preserves original rights.
5. Resolve legacy permits against explicitly imported exact versions; an unavailable
   archive is not definitive revocation and must not cause permanent brief withdrawal.
6. Permit an empty active grant policy and provide current conditional capabilities
   to the model. Under all-public ON, no routine positive locator list is sent.
7. Keep authenticated Admin/application ownership, tenant/programme authority scope,
   current source-safety/privacy/rights gates and independent publication authority.
8. Rollback is a new epoch; revocations and financial uncertainty cannot be undone.

No new service, infrastructure product, dependency, semantic classifier or model
stage is proposed. Five logical durable record families cover archive, manifests,
binding, activation history and revocation tombstones. This is a material lifecycle
change, not a prompt-only patch; the retained-history and active-run distinctions
must be reviewed before implementation.

## Existing code and compatibility boundaries

| Area | Current behavior | Planned boundary after contract review |
| --- | --- | --- |
| `src/pib/bootstrap/research.py` | Source list fingerprints programme; `same_core`/`ready` reject changes; catalogue enumerates positive grants. | Keep legacy path; enrolled policy provider resolves current acquisition versus exact historical authority. Preserve immutable programme checks. |
| `src/pib/persistence/research_execution.py` | Programme, launch, permits and token-capacity bind original authority. | Add optional attributable policy references; never rewrite original bodies/fingerprints or widen capacity. |
| `src/pib/adapters/research_tools/http.py` | Operation-specific globals, matching explicit denies, expiry and grant checks; retained checks use current grant list. | Preserve operation rules; use active policy for acquisition and exact archived versions for historical rights, with current restrictions/revocations. |
| `src/pib/adapters/postgres/research_content.py` | Storage validates permits and successful source-bearing tool receipts, plus live lifecycle/financial boundaries. | Extend those existing fences with exact policy attribution and activation concurrency. No new ledger or Runtime business ownership. |
| `src/pib/application/services/briefs.py` and `src/pib/adapters/postgres/final_briefs.py` | Definitive rights-revoked result can persist a brief/run revocation. | Keep true withdrawal handling; never classify retirement or transient policy absence as definitive revocation. |
| `src/pib/bootstrap/cloud_live.py` and cloud handoff | Exact protected financial/configuration hash; requires positive grant. | Explicit enrollment/configuration compatibility; zero active grants accepted without changing financial invariants. Retain restore/rollback fences. |
| `src/pib/agents/research/models.py`, `agent.py`, `skills.py`, execution context and capability pins | Model-visible scopes omit conditional public flags and may look exhaustive. | Small versioned observed-capability input and wording correction, attributed to independent review; no semantic retuning. |
| Application/Admin API and migrations | Existing authenticated Admin plumbing and durable PostgreSQL stack. | One bounded policy-command service using current IAM roles plus enrolled tenant/programme authority; additive schema only, no new UI required. |

Detailed schema/SQL, endpoint spelling and class names are implementation choices
after review; the identities, atomicity, scope, invariants and outcomes in the
contract are mandatory. Any implementation that cannot satisfy them returns to
the checkpoint rather than weakening a safeguard.

## Capability–requirement–scenario–test–result–evidence matrix

The existing [capability workbook](../product/pii-functional-capability-baseline.xlsx)
remains the register: RES-03 (row 19), PLT-04 (row 71), RES-01 (row 17) and RES-08
(row 24) are the primary mappings. RES-02 and RES-06 cover discovery independence
and review attribution. No workbook status is promoted by this design.

All candidate results below are **PLANNED / NOT RUN**. Listed tests are proposed
verification evidence, not existing test names or passing results. Use controlled
transports/model fixtures; no paid calls or Holdout inspection.

| ID / capability | Setup and sequence | Required / prohibited result | Planned verification and evidence |
| --- | --- | --- | --- |
| SP01 / RES-03, PLT-04 | Enroll exact baseline twice; then try wrong programme digest, tenant or reference-body collision. | Exact retry returns same receipt; mismatches denied; no historical rewriting or inferred grant. | Unit + isolated PostgreSQL import/authority tests; before/after original digests and audit. |
| SP02 / RES-03 | Stage valid add/update without activation. | Active capability unchanged; staged version immutable. | Service/DB tests; head/epoch and stored version digests. |
| SP03 / RES-03 | Activate add/update at expected epoch. | Future operation uses exact new version; old permit retains old rights/deadlines. | Acquisition + historical-rights integration; attributed operation/permit records. |
| SP04 / PLT-04 | Retire positive grant with existing permits and final brief. | Grant supplies no fresh permission; old evidence/brief remains eligible under original bounds; no revocation/purge side effect. | Actual brief service and repository integration with before/after barriers. |
| SP05 / PLT-04 | Retire grant carrying false restriction bits; try undeclared restriction removal. | Negative precedence remains; undeclared weakening rejected. | Overlap/path/bit matrix plus atomic activation rejection proof. |
| SP06 / PLT-04 | Revoke exact version, read/replay old evidence, activate old manifest. | Denial immediate, dependent lifecycle appropriate; no resurrection through policy rollback or fallback to old config. | Real grant/brief/World fences, tombstones, replay and rollback tests. |
| SP07 / RES-03 | Expired active authority, expired restrictive entry, valid documented replacement and retired archive. | Preserve current expiry/denial/replacement precedence; no extended deadline or manufactured licence. | Existing inspector plus new registry unit/integration matrix. |
| SP08 / RES-03, RES-01 | Empty policy; all eight flag combinations; valid grant versus no grant. | Independent operation permissions; durable inspection needs all three; zero grants is valid configuration. | Parameterized exact context-to-admission checks; zero-I/O denial witnesses. |
| SP09 / RES-02 | Cross discovery ON/OFF with inspection availability and budgets. | One never implies the other; provider/credential/financial fences unchanged. | Captured ModelRequest and real tool boundary under fixtures. |
| SP10 / PLT-04 | Two writers, stale epoch, duplicate key with changed body, failed audit or commit. | Exactly one activation wins; retry stable; no partially visible policy. | Concurrent PostgreSQL tests and transactional failure injection. |
| SP11 / RES-03 | Decision created, then retirement/revocation before dispatch. | No dispatch under lost authority; no automatic extra LLM call, new ID or rights fallback. | Paused controlled transport/dispatch tests; call and accounting counts. |
| SP12 / RES-03, PLT-05 | Dispatch, then retire/revoke before receipt/content commit. | Source content withheld; known spend/unknown exposure retained; no replacement attribution. | Storage/Runtime integration failure injection and ledger witness. |
| SP13 / RES-03 | Commit evidence, then retire; later unrelated policy revision. | Retained use succeeds within original rights; unrelated epoch change alone does not veto it. | Post-commit barrier tests, historical replay and independent review context. |
| SP14 / PLT-05 | Activate/rollback around settled, failed and unresolved paid-operation fixtures. | Original programme/launch/capacity/ledger bytes and cumulative exposure unchanged; no budget replenishment. | Immutable DB-row digests and recovery tests using synthetic charge receipts. |
| SP15 / PLT-04 | Missing archive, unavailable database, corrupt manifest or incomplete import. | Fail closed as unavailable; no permanent brief/run revocation solely from outage. | Failure injection through actual brief service; absence of revocation writes. |
| SP16 / PLT-04 | Restart/restore/schema rollback with stale policy or tombstone state. | Protected witnesses prevent reopening stale authority; no legacy fallback after enrollment. | Isolated migration/handoff/restore tests; exact epoch/witness evidence. |
| SP17 / RES-01, RES-08 | All flags ON with unrelated grant; then OFF/mixed; more than locator bound. | No routine unrelated positive list under all-ON; omission distinct from empty; hints non-exhaustive; no rule truncation. | Exact serialized ModelRequest, caps and input-byte measurements. |
| SP18 / RES-06 | Ordinary/focused/correction/gap-recovery contexts and legacy pins. | New observation/digest binds correctly; old request identities unchanged; reviewer cannot grant permission. | Context-builder, trusted-binding and persisted review-receipt tests. |
| SP19 / PLT-03, PLT-04 | Wrong Admin scope, ordinary USER, missing IAM, injection in metadata, unsafe URL/DNS/redirect/robots, invalid display request. | Existing denials remain; no policy authority or display rights inferred from model/URL/global flags. | API negatives, real source adapter fixtures and privacy/release integration. |
| SP20 / PLT-04 | Activate while erasing/restoring/committing a source result; activate revision with unrelated changes. | Correct lock order; no deadlock or post-revocation disclosure; unrelated changes do not erase valid acquisition. | Concurrent DB/Dapr stress/fault tests; timing and ordering witnesses. |
| SP21 / PLT-04 | Retained ADMIN_PUBLIC evidence, flags later OFF, then positive-grant retirement. | Original bounded historical rules preserved; no passage display or authority relabeling. | Existing public-source regression plus policy-aware historical checks. |
| SP22 / PLT-01 | Crash after successful source-bearing receipt, before permit persistence; activate, restart and replay. | No redispatch; uncommitted content passes current commit fence before use; financial receipt retained. | Runtime recovery/storage tests across crash/activation orderings. |

## Author self-challenge and unresolved review

Method: Codex author review of the proposed contract against the scenario matrix,
existing source adapter/storage/brief paths and programme/cloud approval checks.
This is **not independent review** and does not pass Gate A by itself.

| Challenge | Proposed resolution | Review status |
| --- | --- | --- |
| Retirement could accidentally erase explicit denials. | Positive membership and restrictive bits have separate lifecycle; activation rejects undeclared restriction weakening. | Pending security/owner review. |
| Missing archive could trigger permanent brief revocation. | Separate unavailable from definitive withdrawal; test actual service side effects. | Pending Evidence & Evaluation / Product & Platform review. |
| Policy change could secretly authorize a fresh funded programme. | Binding targets full original programme; all financial identities immutable and conserved. | Pending owner/financial-boundary review. |
| Old run could replay old privileges or be silently reprompted. | Live policy checks at operation boundaries; preserve launch/operation and semantic pins. | Pending Research / Ongoing Fulfilment / Runtime review. |
| Receipt precedes permit; race could grandfather uncommitted content. | Explicit commit fence and exact source-receipt attribution; no lock across I/O. | Pending Product & Platform review. |
| Archive could become indefinite retention of private data. | Only source authority metadata, no passages/user exports; existing privacy/retention and restore barriers apply. | Pending privacy review. |

Gate A is **NOT READY: review pending**, not a finding that implementation is
already permitted. No critical decision is silently delegated to a later coder.
The owner's checkpoint review should confirm the intended rights semantics and
funding/activation scope; relevant collaborators should challenge cross-boundary
details. No mandatory PR-approval policy is being invented: this checkpoint is
explicitly required by the user's Phase 2 authorization and the QA standard.

## Complexity, performance, cost and reliability assessment

- **Complexity:** medium/high relative to the original prompt-only symptom because
  the accepted direction includes durable grant lifecycle, legacy import, revocation
  and concurrency. Keep it to application services, existing DB/adapters and one
  command surface. No new Admin UI or full source-management platform is needed.
- **Performance:** a bounded current manifest plus batched exact historical-version
  lookup, not a scan of all policy history. Reuse existing settings/transaction
  boundaries; registry reads may add DB work. Do not promise zero extra DB reads.
  Measure cold/warm reads, activation/dispatch contention and worst-case input bytes
  after implementation; no latency benchmark has been performed for this design.
- **Cost:** zero additional model/provider calls for capability determination.
  Compact observations add input bytes while routine locator omission can remove
  bytes; measure actual net delta without assuming savings. Existing context limits,
  price pins and reservations remain. No paid semantic study is authorized.
- **Reliability:** atomic heads, immutable versions, idempotent activation and
  monotonic tombstones make history attributable. Main risks are migration/import
  mistakes, stale reads, lock ordering, unavailable-versus-revoked classification,
  receipt/permit races and rollback compatibility. The matrix requires negative
  and recovery evidence before any readiness claim.

## Checkpoint verification and subsequent work

This change is documentation only. The repository link/credential-pattern integrity
check, focused link validation and `git diff --check` are the relevant current
checks; record actual commands/results in the draft PR. No runtime, integration,
browser, lint/type/frontend or semantic result is claimed for unimplemented code.
The original private Phase 1 report remains unchanged.

Executed at this checkpoint with Python 3.11.9:

```powershell
.\.venv-ci\Scripts\python.exe scripts/check_onboarding_readiness.py
git diff --cached --check
```

Both passed. The repository check covered 5,138 tracked paths and 2,109 relative
Markdown links; its declared scope is working-tree credential patterns and links,
not a privacy or Git-history clearance. A focused read-only check also verified
every relative link in the two new documents and the unchanged SHA-256 of the
private Phase 1 report. No new model/provider call or live inspection was needed.

After the exact contract is reviewed: record the decision/revision here, implement
additive storage and application/adapter contracts, verify the scenario matrix with
comprehensive deterministic tests, update architecture/status/onboarding as behavior
changes, and prepare the final implementation PR evidence and assessment. The draft
checkpoint PR must not claim issue closure or completed implementation tests.

**Explicit exclusions:** no merge, deployment, live policy/configuration/flag change,
real source revocation or paid model/provider evaluation. Those exclusions persist
after contract review unless the owner separately changes them.
