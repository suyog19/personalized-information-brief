# Signal continuity review v0.6

Authorized correction, 16 October 2026, to the representation defect in review v0.5.
Persisted WorldProposal/WorldRevision remain v0.1. Canonical intent, Agent #1,
Runtime authority, evidence eligibility and publication authority are unchanged.

## Independent decisions

`WorldResearchReviewResponseV06` / `independent-research-review-v0.6` retain bounded
pairwise `continuity_checks` and require a separate `historical_duplicates` array
(up to 12 relationships; empty when none). Each relationship contains
`duplicate_ref`, `duplicate_version`, `original_ref`, `original_version`, and a
nonempty `rationale`. Both endpoints must be distinct, exact retained Signal
revisions in the trusted consulted context. New identities, non-Signal endpoints,
missing revisions, repeated relationships, competing originals for an exact duplicate,
and duplicate chains/cycles are invalid.

The primary comparison uses `CONTINUES` against the original Signal and proposes
that exact identity. Against a retained duplicate, `ACKNOWLEDGED_DUPLICATE` maps
only to the original proposed identity and requires the separate historical
relationship plus `CONTINUES` at the exact original predecessor revision. This
allows justified continuity without pretending the retained duplicate is distinct.
All proposed Signals still require comparison against every exact Signal candidate.
An acknowledged duplicate and original cannot simultaneously be judged distinct.

`DUPLICATE` means a duplicate is being proposed, and still vetoes the entire
publication/World batch. `UNRESOLVED` also vetoes it, regardless of ACCEPT/QUALIFY.
`DISTINCT` remains available for independently justified different situations.
Historical acknowledgment grants no exception for a third/new duplicate identity.
Material/critical objections and REJECT continue to veto structurally valid output.

## Evidence, uncertainty and reversibility

The independent evaluator judges shared origin, scope, time, uncertainty, current
source support and contradictory evidence. Name/narrative similarity does not prove
equivalence. Unsupported equivalence or false merges require a material objection
or unresolved judgment, never a convenient DISTINCT or acknowledgment. Deterministic
code validates structure, coverage, exact endpoints, versions and vetoes; it cannot
prove semantic equivalence from text.

Acknowledgment is retained in the independently versioned review, not applied as a
merge or identity alias. It changes no historical World record, Event relationship,
source attribution, evidence digest or financial ledger. A justified Event-link
correction requires a separately reviewed, current-evidence-supported versioned
update with exact previous understanding. Old revisions and relationships remain.
A later review can dispute an earlier equivalence; there is no destructive merge,
record deletion, automatic redirection or irreversible identity consolidation.

## Version and publication boundaries

New World-enabled admissions pin `world-review:v0.6`; deployed/persisted v0.5 runs
retain their original reviewer instructions, response schema and fingerprint.
The v0.6 output schema is a separate type. The persisted review admits v0.6 fields
only at v0.6; legacy review shapes remain readable and cannot carry acknowledgment.
Runtime capability, input fingerprints and completion checks prevent downgrade.

Append-only migration `0025_world_historical_duplicates.sql` admits v0.6 at the
existing World insertion guard, keeps v0.5/v0.4/v0.3 compatibility, candidate coverage,
DUPLICATE/UNRESOLVED vetoes, evidence/rights checks and version fences, and validates
exact historical relationship/continuation structure. Existing migrations are
unchanged. Application validation remains the fuller structural boundary, including
contradictions, relationship uniqueness and chains/cycles. All World updates remain
atomic with research completion; final publication still requires existing fidelity,
rights and source-retention gates.

Local fixtures and the retained defect-proof structural replay establish that the
intended outcome is representable. They do not establish independent model judgment,
provider acceptance or owner functional acceptance. The v0.6 provider schema hash is
`86b15009843135337652c2d7a303291efc80104038f7d0322fd2c3be049f0e0b`.
No paid call is authorized by this contract. See the
[correction and verification report](../implementation/cluster3-signal-continuity-correction-2026-10-16.md).
