# Retained Research correction privacy capacity v0.1

This opt-in contract supplements [sequence feasibility](research-sequence-feasibility-v0.1.md).
It bounds existing privacy screening; it adds no semantic role, model stage,
source permission, consent, funding or publication authority.

## Admission and version binding

An immutable optional `research-correction-privacy:v0.1` requires sequence
feasibility v0.1, correction context v0.1, their existing dependencies, an admitted
OutputCapacityPolicy and `max_attempts=1`. The Runtime root must carry
`model-post-response-child:v0.1`. Wrong/missing pins, profiles or retry bounds fail
closed. Root injection of the Research pin is rejected.

Only retained-evidence correction with standard `AuthorizedPersonalization` /
`AuthorizedKnowledgeCapability` / `UserUnderstandingService` and the existing
`LocalKnowledgePrivacy` sharing the exact funded Research ModelPort is bounded.
Those readers perform no model call during retrieval, dependency revalidation or
presentation-context retrieval. Task-output screening makes zero calls on a valid
cache hit or deterministic refusal, otherwise one existing privacy call. Opaque
semantic ports, differing funded models/policies, focused children and unsupported
personalization modes retain UNKNOWN. Existing recovery eligibility is unchanged.

DEV admission v0.3 explicitly adds this pin to new admissions over v0.2's existing
capabilities, requiring the already-approved programme to have one attempt.
v0.1/v0.2 and default snapshots retain their flags. No existing configuration,
programme, approval, allowance or running installation is amended automatically.
Generic Runtime version equality prevents silently resuming a prior root.

## Complete prospective envelope

### Academic Demo profile

`academic-demo-correction-v0.1` approves USD 12, 5,000,000 cumulative tokens, 60
Runtime model calls and 50 steps for new runs of the isolated localhost Academic
Demo. The profile binds the existing programme fingerprint and expiry and uses the
existing funded ledger. The shared aggregate allowance, role profiles, six-tool
limit and one-attempt rule continue to apply. Fresh setup saves the profile and a
retained demo can explicitly amend future admissions after quiescing serving work.
[Operator procedure](../development/teammate-demo-setup.md#research-correction).

The profile adds `research-sequence-feasibility:v0.1` and
`research-correction-privacy:v0.1` to new admission snapshots. Existing recovery
and acquisition pins keep their original mapping. For a personalized run on this
profile, Attention can make its ordinary proposal and review. The optional
Attention correction pair is unavailable at dispatch, so the corrected Research
tail excludes those two calls and their privacy children. The full planned tail
with two Composer/Fidelity attempts and both Research repair branches is 20
model calls, 2,362,112 tokens and USD 5.445120 before any pending selectors and
prior usage. Admission includes one further Runtime step and zero new tools.

The correction admission records missing admission, unsupported topology or route,
and resource shortfalls. The diagnostics projection can identify an absent pin for
an original `PRIVACY_WRAPPER_CAPACITY_UNKNOWN` event without rewriting it.

### Accounting and enforcement

Let `n[r]` be every still-possible substantive call from existing `finishing_roles`:
synthesis/reference repair, independent review/audit repair, pending selectors,
enabled Attention/review pairs and configured Composer/Fidelity attempts. Rights
revision remains inside the existing composition-attempt bound. Set
`N = sum(n[r])`. The maximum additional privacy calls is **N**, not a historical
cache estimate. Each uses the admitted privacy profile's input-byte and output-token
ceilings. For input/output tariffs `p_in` and `p_out`, the full envelope is:

```text
calls  = 2 * N
tokens = sum(n[r] * (input[r] + output[r])) + N * (input[privacy] + output[privacy])
USD    = sum(n[r] * (input[r]*p_in + output[r]*p_out))
         + N * (input[privacy]*p_in + output[privacy]*p_out)
```

Initial correction admission checks this whole envelope, one further Runtime step,
current inclusive run limits, programme headroom and unresolved obligations. Every
new actual operation then uses the existing exact quote plus the remaining tail,
with atomic programme and Runtime resource checks. Only the current operation is
reserved. Competing spend or actual input exceeding its profile can still prevent
completion; FIT is conditional, not an escrow or a semantic success guarantee.

When the transport uses LocalAcceptanceBudget, admission also checks its existing
funded ledger. Earlier privacy calls remain charged there under their original
accounting, so Runtime headroom alone cannot establish funded headroom. A scoped
`prospective-model-tail-v0.1` carries only future role counts, the existing profile
and tariff ceilings. Under the existing dispatch lock, every actual call checks
current reservation plus the complete remaining tail against total USD/calls and,
where present, the active conversation activity's USD/call/role quotas and expiry.
No new balance or reservation is created. Unresolved receipts, unknown tariff or
activity authority and unsupported continuations refuse. A lookahead refusal before
provider dispatch carries existing BEFORE_DISPATCH evidence; historical unknown
holds remain untouched. This optional check leaves legacy unscoped calls unchanged.

The wrapper permits at most one privacy dispatch per screen and only the privacy
schema role. The existing policy prepares/enforces full input/output bounds; the
sequence additionally checks the complete provider-accounted wire input. No text
is clipped and no bound, tariff, allowance, model or provider setting is increased.

## Nested operation, uncertainty and replay

After a real parent response arrives, the owning application registers one generic
post-response child (`parent:post-response:1`). Under the Runtime run lock, its
content-free binding fixes the parent request fingerprint, response fingerprint
and sole child identity. A child cannot register a further child. A new claim may
coexist only with its exact registered STARTED parent; every other unresolved
operation remains a veto. Ownership, version, idempotency and resource checks still
apply under the existing locks. Registration stores no output and releases no hold.

The parent reservation remains in usage while screening executes. The prospective
tail excludes that in-flight parent, preventing double reservation of its slot;
the child is separately quoted, claimed and settled through ResearchBudgetOperations
and the existing funded provider ledger. The two accounting records describe the
same invocation, not two provider calls. Unknown parent/child charges remain held.
After the final settlement, Runtime clears a floating-point rounding remainder only
under the run lock with zero reserved tokens and no outstanding operation receipt.
DENY retains normal privacy/campaign-stop behavior, parent failure and publication
veto. A paid/attempted correction cannot be rolled back as an unpaid decline.

A successful durable parent includes its permitted screen. Replay reuses that
receipt, consumes the paired prospective privacy slot and makes no duplicate call.
Cold caches retain the same child identity. Original policy cache keys, technical
checks, raw/typed policy text and decision schemas are unchanged. A crash with a
STARTED parent still fails ambiguous-operation recovery; the binding is never
permission to repeat an uncertain provider call. Historical original screens retain
their original accounting/attribution; there is no retrospective ledger rewrite.

## Review, finishing and excluded paths

Every corrected proposal receives fresh independent Research Review. PARTIAL is
not an automatic acceptance. Composer, Fidelity, source rights, current owner /
knowledge generation / consent, privacy and publication checks remain decisive.
The full original negative review and correction history remain retained.

Personalized acquisition/gap recovery and Attention correction keep their explicit
UNKNOWN refusals. This pin does not supply their independent complete bounds or
enable an unadmitted feature. Existing non-personalized sequences are unchanged.

See [implementation and verification](../implementation/issue-226-privacy-correction.md).

Resource-event integrity fields `scope_fingerprint`, `plan_fingerprint`,
`funding_fingerprint` and `capacity_policy_ref` are application-computed SHA-256
metadata. Their complete canonical hexadecimal form receives the existing
structural digest classification; narrative, malformed values and literal secrets
remain strict. Neither timeline nor persistence privacy checking is bypassed.
[Diagnosis and regression evidence](../implementation/issue-228-ci-blocker.md).
