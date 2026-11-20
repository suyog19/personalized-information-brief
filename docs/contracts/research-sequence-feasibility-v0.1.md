**Qualified integration (12 November 2026).** Explicit [gap-recovery v0.3](qualified-gap-recovery-v0.3.md) supplies a complete bounded qualified acquisition plan through the existing #168/#169 machinery. Historical v0.2 qualified paths still return UNKNOWN; no UNKNOWN guard is removed from an unprofiled or unbound path.

**Optional tool allocation (11 November 2026).** A programme's `research-tool-allocation-v0.1` fixes initial and recovery tool quotas summing to the global limit. Before initial tool claims, the existing `RemainingSequence` resource primitive protects the recovery tool-count remainder atomically. Its zero model/token/cost tail is only a phase quota and never a claim that the complete recovery journey is financially feasible. Once recovery is genuinely admitted, the complete #169 envelope below still applies without pruning enabled branches. Existing records without allocation retain their original semantics; exact programme/runtime pins and paid receipts remain unchanged on replay.

# Research sequence feasibility v0.1

11 November 2026. Implements the owner's [conditional-lookahead design GO](https://github.com/suyog19/personalized-information-brief/issues/169#issuecomment-6790993197).
Base: merged #172, `6e5c2e845e08474360cd97d17df1d017c9546ae4`.
This is development source, with no live admission/configuration change.

## Admission and authority

`research-sequence-feasibility:v0.1` is an explicit optional immutable Research
capability pin, requiring revision, gap recovery and finishing capacity v0.2.
It is rejected in the Runtime root. Defaults do not emit it. Existing admissions,
provider-visible requests, canonical semantics, Agent #1 and independent vetoes
retain their contracts. The inactive #168 route remains inactive even when this
pin is present. A separate Phase 2B integration/QA/activation decision is required.

The application constructs the corrective continuation. Runtime understands only
prospective resource demand. Neither a model nor a feasibility FIT authorizes
source access, spending outside existing approval, or publication.

## Quote and future envelope

`model.reservation.quote_model_request` extracts the gateway's existing arithmetic
unchanged: prepared instructions/input UTF-8 bytes, provider-accounted wire schema
and 1,024 protocol margin bound input tokens; add the effective output ceiling.
USD uses the admitted input/output tariffs. This is not a token predictor or an
extra provider call. Actual operation reservation/settlement remains authoritative.

For an unknown future request, use the **existing admitted output-capacity policy's
input/output role ceilings**, including all repeated review context and the new
proposal. Under this pin the concrete gateway quote must also fit that full
provider-accounted input ceiling. This avoids assuming that domain-schema input
accounting covers a larger provider wire schema. Context is never clipped and the
policy is never reduced by the gate. Future input overflow remains possible and
refuses safely; an admissible envelope is not proof that generation will fit it.

No policy, unknown role/call envelope, focused child or opaque personalization
wrapper or acquisition plan yields `CORRECTION_SEQUENCE_UNKNOWN`. In particular,
**legacy unprofiled programmes cannot gain a credible financial FIT merely by
adding this pin**. Their default behavior remains unchanged without the pin.
Useful activation requires separately approved finite profiles or a refined
estimation design. This increment grants no configuration/ceiling amendment.

Retained correction is one synthesis, then mandatory independent research review.
The envelope includes enabled producer-reference and reviewer-audit repairs,
pending skill selectors, composition/Fidelity attempts and Attention proposal/
review with its enabled correction pair. Source-rights revision is inside the
existing composition-attempt bound; rendering conflict terminates that path.
Mutually exclusive renderings share the composition role rather than being added
as separate pipelines. Once synthesis returns (including any reference repair),
its unused producer slots leave the prospective tail. Cold replay reconstructs
that same phase after replaying synthesis. Other unused optional repair slots
conservatively remain in the tail until completion; this can cause false refusal.
This phase change does not release a reservation or alter consumption. Successful exact receipt
replays consume their slot without dispatch or double counting.

## Financial boundaries and uncertainty

Before the first paid corrective selector/synthesis, and before each genuinely new
model operation throughout its finishing path, compare exact current quote plus
the remaining bounded tail against current run calls/tools/steps/tokens/USD and
programme headroom. Current-step tail steps are zero because retained correction
and its finishing stages execute inside the already-admitted Runtime step; the
earlier correction admission still requires a further step. Acquisition cannot
infer step/tool affordability from that retained-only rule.

Read preflight is diagnostic. The existing programme reserve repeats prospective
USD admission under its programme lock; Runtime begin repeats scope and full
resource admission under the run/operation lock. Scope binds owner, Runtime run,
limits and exact versions; programme admission additionally binds the original
funding fingerprint and operation reference. Serialization/provider I/O is outside
these locks. Only the **actual operation** is reserved. No future balance, hold,
synthetic STARTED operation, table, ledger, cancellation or reserve-release policy
is introduced. An application preflight uses a pure resource check, not an operation
claim. Runtime metadata retains versioned tail demand and a plan fingerprint.

Unknown charges, STARTED/DEFERRED operations, pending reservations and programme-only
crash exposure keep existing fences. No new identity/free retry can evade them.
Programme receipt-derived exposure, tariff freeze and unreleased UAT boundaries
remain authoritative. Funds are **not held for the tail**: competing spend, context
growth or authority changes may still prevent completion after paid work.

`research.sequence.feasibility` private events report estimate kind, current/tail
tokens/USD/calls, scope/funding/plan digests, original review and shortfalls. They
are audit evidence, not spend balances or a reusable authorization receipt.
UNKNOWN/input overflow also appears in the existing bounded-decline reason.

## Durability and original review

Existing request fingerprints stay unchanged. Exact durable successes/failures
continue through existing replay/accounting; they are not rejected as new work
because remaining headroom changed. STARTED ambiguity retains its original receipt.
The new pin reads the original action allowance event **before** attempting to
append a new usage snapshot, validates its bindings, and reconstructs model input.
Live authority/accounting still controls every new operation. Existing events and
receipts are never rewritten to make replay pass.

An unpaid correction decline may retain the original WITHHELD result only if
actual model/tool counters equal its admitted baseline, Runtime uncertainty checks
pass, and programme accounting has no unresolved/unsettled operation. After any
corrective attempt or paid receipt, later refusal preserves the new history and
normal failed/withheld outcome; it cannot be relabelled an unpaid decline or rolled
back to conceal spending. Publication always requires the fresh independent verdict.

Reservation and settlement replay compare amounts using PostgreSQL's existing
float8-to-numeric storage conversion. This repairs Python float round-trip equality
conflicts without revaluing a recorded charge, changing fingerprints, releasing a
reservation or accepting a different stored amount.

## #168 integration boundary

Phase 2B's additional explicit `research-review-acquisition:v0.1` pin now supplies
the bounded plan described below. Its [contract](research-review-remedy-v0.1.md#phase-2b-conditional-bounded-acquisition)
retains all financial conditions here. Without that pin the historical behavior
in this paragraph is unchanged; default/live admissions remain inactive.

Missing-evidence candidacy still closes FEASIBILITY_UNAVAILABLE. The existing
qualified-gap route under this new pin declines FEASIBILITY_UNKNOWN before any
additional acquisition. Phase 2B must supply a bounded, attributed acquisition plan
including decision/selectors, tool tariffs/call/step allowance, result/context growth,
new synthesis, fresh review and enabled downstream paths. Current URL/operation
permissions, rights, consent, retention, IAM and all dispatch/publication guards
must be rechecked. A reviewer's URL is not authorization. Reuse the single remedy
opportunity and this financial interface; no second ledger or default activation.

See [implementation verification and limitations](../implementation/issue-169-sequence-feasibility.md).
## Optional retained-correction privacy envelope (#226)

Explicit `research-correction-privacy:v0.1` adds enforceable privacy slots to the
existing retained-evidence sequence. It requires finite admitted profiles, one
attempt, standard bounded readers/wrapper and the versioned Runtime post-response
child binding. Unknown, focused, acquisition and Attention-correction paths retain
their refusals. Historical v0.1 sequences and request identities are unchanged.
See the [complete bound and replay contract](research-correction-privacy-v0.1.md).
