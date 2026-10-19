# Cluster 6 independent Product and Platform architecture review v0.1

19 October 2026. Reviewer: separately executed Codex agent
`/root/c6_security_platform_review`, independent of the document author. This is
an architectural cross-boundary challenge, not human/security-officer approval,
functional acceptance, implementation verification or spending authority.

## Method and attribution

Read-only baseline inspection and independent examination of the complete proposed
contracts, architecture and critical scenario matrix. Source baseline:
`sj-integrated`, `50c993b770118c5124ed220497e159438381cc56`.
The only file authored by this reviewer is this report. No tests, application
execution, provider calls, CI, migrations, commits or branch operations occurred.

Reviewed documents (SHA256; changes require targeted re-review):

| Document | SHA256 |
| --- | --- |
| [Contracts](../contracts/conversational-intelligence-v0.1.md) | `a00f656b210d31e86f75a7d2415f7f9b94bd039fbfd57bc198c56cdb44773c0c` |
| [Architecture](../architecture/cluster6-conversational-intelligence-v0.1.md) | `ee117ea189a32551a7a40c8854ade6808ce4708b39a2e5f4f58f89088326f4d9` |
| [Scenarios](cluster6-gate-a-scenarios-v0.1.md) | `fabefbad621e8e1badf8a6a27f60fbfd13457d9794e6a8250ac376748c69609e` |

Authorities inspected: `CONTRIBUTING.md`, the capability-development QA standard,
Runtime capability and application-orchestration contracts, and the existing
user-understanding privacy/retention candidate. Actual source inspected:
`bootstrap/personalization_budget.py`, `adapters/model/local_acceptance_budget.py`,
`bootstrap/research_execution.py` (ResearchBudgetOperations),
`persistence/research_execution.py`, `application/services/research.py`,
`application/services/briefs.py`, `application/world.py`,
`adapters/postgres/final_briefs.py`, `adapters/postgres/evidence_lifecycle.py`,
`adapters/postgres/research_lifecycle.py`, `adapters/postgres/evidence_retention.py`
and `bootstrap/retention.py`. Existing Cluster 5 financial-composition review was
also checked; its original findings and limited recovery claims remain intact.

## Challenge and disposition

Source inspection raised these boundary requirements before the author completed
the drafts. They are preserved here as review inputs, not fabricated draft defects.

| Concern / potential severity | Exact reviewed disposition |
| --- | --- |
| Revoked evidence survives through answers, counterevidence, checkpoints or browser content / Critical | Contract section 3 binds cumulative/transitive consulted context, hides whole dependent artifacts and known copies, rechecks every read/replay/release/action boundary and limits browser display validity. External checks fail closed; already delivered bytes cannot be retracted. S11/S12/S25/S26 cover the lifecycle. No open architecture defect. |
| Invented retention duration, purge permission or universal deletion guarantee / Major | Existing finite applicable policy is required before persistence or paid processing, capped by selected brief lifetime; missing mapping disables the capability. No new duration/grant/SLA; existing privileged lifecycle fences before purge. Backup status stays unverified absent evidence; restore barriers precede access. Existing historical policies are not amended. No open architecture defect. |
| Separate model/privacy/research ceilings escape aggregate approval / Major | One authoritative existing persistent funded model allowance covers all model calls, including privacy and independent review. Runtime/research records are subordinate limits/receipts, never extra allowances. All incremental nonmodel fees are disabled. Serial admission requires full-chain conservative capacity and terminal assurance headroom. Binding retains opening exposure, prices, limits and stop conditions. S20-S22 cover the failure cases. No open architecture defect. |
| Existing local budget mistaken for multiprocess accounting or durable result cache / Major | Unsupported concurrent ledger writers deny execution. Reuse requires an authorized durable receipt; lost process-local privacy cache may cause unavailable/reconciliation-required, never new identities/recharge. Unknown exposure stops work without reserve release/reset. S18/S19/S21 express this limitation. No open architecture defect. |
| Historical child bypasses stale-version checks or current authority / Major | Section 5 explicitly binds historical scope plus current tracking/edit authorization and execution permission. Later changes fence operations/release; new work needs a new explicit admission. Historical mode does not relax existing parent-start guards or produce CanonicalIntent. S07-S10 preserve these distinctions. No open architecture defect. |
| Product API leaks Runtime machinery or introduces a semantic platform supervisor / Major | Product opaque tokens/safe states are required; semantic reasoning stays in CI/capability owners, application admits and sequences, Runtime controls reliable execution. No new infrastructure/framework/IAM privilege is proposed. No open architecture defect. |
| Status template used to evade factual answer review / Major | Section 2 makes exemptions application-enforced allowlisted forms. Generated material factual additions, including factual clarification premises, require independent final-content review or withholding. Reused projection requires unchanged already-reviewed text plus live rights checks. S23/S24 cover both paths. No open architecture defect. |

One nonblocking clarity suggestion remains: define thread closure separately from
cancellation. Closure already denies new work; cancellation fences future operations.
Document whether already admitted children may reconcile after closure, preserving
safe receipts and all release/rights fences. This does not permit new execution or
require a new Runtime state.

## Verdict and residual obligations

**Architecture challenge: READY in the Product and Platform lane and the reviewed
privacy/security/Runtime/financial boundaries. No unresolved Critical or Major
architecture finding identified in these exact drafts.** Overall Gate A still
requires the other cross-capability reviews and a correctly attributed final record.

This does not establish implementation correctness. Gate B must prove lifecycle
copy inventory, lock/CAS races, admission/dispatch atomicity, no hidden paid path,
serial budget headroom, restart refusals and browser invalidation. Gate C must
calibrate factual materiality and semantic reviewer error rates. Gate D requires
separate DEV IAM, explicit approved scope/ceiling, pinned versions/prices and honest
demonstration. No existing C4 quarantine or C5 semantic/financial limitation is
resolved or waived here.

The new conversation surface has no approved universal retention policy by virtue
of this record. If no applicable authorized finite policy can be mapped, it remains
unavailable; proposing a new duration or permission needs the existing owner and
relevant security review. Paid discovery is deliberately outside the minimum path.
These are explicit operating boundaries, not hidden approvals or new Gate A gaps.

## Targeted final-draft re-review

19 October 2026. The same independent reviewer inspected the subsequent changes
to contract sections 2/3/6 and scenarios S06/S18/S24. Initial hashes and the
nonblocking suggestion above remain preserved as historical review evidence.

Final reviewed hashes:

| Document | SHA256 |
| --- | --- |
| Contracts | `83d0ed918fd7504c0dc368d5a90248b304dc0b22326fb708ee4295e87bcd5f83` |
| Architecture (unchanged) | `ee117ea189a32551a7a40c8854ade6808ce4708b39a2e5f4f58f89088326f4d9` |
| Scenarios | `7066783859980728b5174f2cc8f584be504f29254dacefa9b15aac5dc7f01431` |

The closure clarification resolves this review's suggestion: close denies new
turns/handoffs while admitted bounded work may finish/reconcile; cancellation
fences remaining work; deletion and invalidation remain distinct. Thread/turn
control states do not substitute for visibility, capability effects or financial
states. Reopening requires fresh admission and revives no old operation.

The separate Research/Evidence review's archival-projection objection is addressed
without introducing a review bypass: old review reuse preserves original question,
time scope and qualifications; a materially different question requires matching
question/scope binding or new independent review. S06/S24 expose this boundary.
Explicitly naming LocalAcceptanceBudget as authoritative monetary charge owner,
with operation-linked subordinate Runtime/research receipts, also removes possible
aggregate-spend double counting.

**Final recommendation remains architecture READY for the reviewed boundaries;
no unresolved Critical/Major finding and no new boundary expansion identified.**
All implementation, calibration, live acceptance and policy-mapping limitations
above remain. Overall Gate A disposition belongs in the combined review record.
