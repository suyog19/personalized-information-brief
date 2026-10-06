# Canonicalization boundary implementation v0.1

Implements [the merged boundary contract](../architecture/canonical-intent-canonicalization-boundary-v0.1.md)
without model calls, prose interpretation, semantic evaluations, new dependencies,
or changes to the architecture contract.

## Components and contracts

- `pib.core.intent`: shared immutable semantic value types and
  `IntentSemanticPayload`. Agent `WorkingIntent` retains its revision separately.
  Existing imports from Agent models continue to work. Formation and Fidelity
  provider schemas exactly match the recorded accepted schemas.
- `pib.core.canonicalization`: versioned `CanonicalIntent`, `FormationAttribution`,
  `Committer`, validator-produced `AcceptedIntent`, atomic `CanonicalCommit`,
  `CanonicalizationResult`, existing `CanonicalReceipt`, and all 15 controlled
  rejection codes from the architecture. Failures use existing `ControlError` /
  `PortError`; there is no separate exception hierarchy.
- `pib.agents.intent_formation.canonicalization`: trusted integration
  `CanonicalizationRequest`, `CanonicalizationValidator`, and thin
  `CanonicalizationService`. These are independent of the semantic Agent loop
  and never receive a `ModelPort`.
- `pib.persistence.ports.CanonicalIntentRepository`: authenticated current/history
  reads and one validated acceptance command. No generic write or update API.
- `pib.adapters.in_memory.canonical_intents.InMemoryCanonicalIntentRepository`:
  process-local contract implementation with immutable version history.

## Trusted handoff

Authenticated integration must supply the request's `Principal`, conversation,
current user-input evidence reference, explicit `intent_semantics_version`,
expected canonical version, logical operation/key, and version attribution.
The version attribution includes trusted Agent definition and prompt attribution;
the proposal's Agent definition must match it. Identity is never read from the
proposal. Extra proposal fields such as identity or canonical receipts fail schema
revalidation.

Integration must also retain and supply `reviewed_payload`: the exact
`WorkingIntent` snapshot supplied to Fidelity. The existing review schema names a
revision but does not carry a payload hash. Requiring this trusted snapshot closes
exact-payload consistency without changing the model-facing schema. The boundary
compares it with the proposed payload after recursive JSON/schema revalidation.
The handoff must not reconstruct this snapshot from an untrusted proposal.
Runtime wiring that durably retains the snapshot is subsequent integration work.

Compatibility is explicit: semantics `v0.1`, proposal schema `semantic-v0.1.2`,
Agent contract `v0.1`, semantic policy `v0.1`. Missing/unknown semantics fail;
there is no latest-version fallback. Prompt and Agent definition strings are
attribution, not new semantic compatibility mappings. Missing attribution and
invalid lifecycle state fail `INVALID_PROPOSAL`; mismatched review revision and
non-PASS reviews have their specific rejection codes.

## Validation and access

The validator enforces PASS review, matching revision/snapshot, supported enums,
lifecycle basis, provenance coverage including conditions/unresolved items,
undefined strength/polarity pairs, and blocking unresolved items. Optional and
safely preservable uncertainty survives acceptance unchanged.

`AuthorizationPort` is reused for `intent.canonicalize` on the conversation.
Its authenticated owner/tenant decision is independent of semantic authority.
The authorization policy version is retained on canonical state and in bounded
telemetry. A deployment must supply an actual owner/tenant authorization adapter;
the implementation does not ship an allow-all default.

The new `EvidenceMetadataPort` resolves trusted, immutable metadata under principal
access. It adds kind, owner, tenant, optional conversation scope, stability, and
source references without exposing evidence bodies to canonical state.
Conversation evidence still resolves through existing `ConversationRepository`;
its reference, conversation, user role and derived-source references must agree.
Context metadata resolution must establish record existence/access, not merely
return an unverified index entry. Source chains are recursively checked, must be
covered by proposal provenance, and cannot contain cycles. Assistant output,
unstable references and capability feedback are ineligible semantic evidence.

Adapters may conceal foreign-reference existence by returning `None`, yielding
`EVIDENCE_NOT_FOUND`; distinguishable adapter access denials yield
`EVIDENCE_NOT_AUTHORIZED`. The validator independently checks owner/tenant and
conversation identifiers even if an adapter accidentally exposes foreign metadata.

Authority checks establish source-class compatibility only: current natural input,
current structured response, earlier user input, and explicit context require a
matching attributable source. A composite needs a compatible supporting source,
not identical authority on every evidence item. All mixed-source references must
still pass provenance and access checks. No per-clause decomposition, conflict
interpretation, or semantic entailment is claimed.

## Commit, concurrency, replay and failure

Repository identity and idempotency scope are `(tenant, user, conversation)` and
`(tenant, user, conversation, key)` respectively. A stable canonical reference
identifies that conversation's Intent history; revisions allocate positive
versions. `None` expects no existing version. Every successful non-replay commit
compares the expected version and allocates exactly the next version under a lock.
There is no last-write-wins behavior.

Fingerprint `sha256-v1` hashes sorted-key, compact UTF-8 JSON of the entire
revalidated logical request. It includes identity, operation reference, key,
version expectation, proposal, review snapshot, current evidence reference and
version attribution. Ordered semantic collections retain their order. It excludes
generated canonical identity, timestamps, tracing, Runtime state and object
identity. Integration must reuse the same operation reference and logical key
after a lost acknowledgement.

Replay/conflict lookup occurs before optimistic version comparison. Identical
replays return the original receipt; changed requests fail `IDEMPOTENCY_CONFLICT`.
Access and evidence validation still run on replay, so replay does not bypass
revoked permissions or unavailable evidence.

The in-memory repository stages history, fingerprint/outcome, and receipt privately
under one process lock. One state-root replacement publishes all of them together.
There is no await between comparison and publication. Injected failure after
version staging, after outcome staging, or immediately before publication leaves
the previous state intact. A retry then commits once. A failure after publication
is a lost acknowledgement and replay returns the recorded receipt.

Telemetry emits `intent.canonicalization.requested`, `validated`, `rejected`,
`committed`, `idempotent_replay`, and `version_conflict`, with bounded reference,
version, policy and reason metadata. Evidence bodies, prompt contents and hidden
reasoning are not emitted.

## Verification and limits

`tests/unit/test_canonicalization.py` covers section 13 acceptance, fidelity,
invariants, evidence/authority, security, immutable history, optimistic concurrency,
logical fingerprint/replay, lost acknowledgement, and atomic failure boundaries.
Tests use deterministic ports and real threads for commit races; no model calls.
The full ordinary test suite, Ruff, mypy, package build and existing Python
3.11/3.14 CI matrix are the verification gates. This is deterministic contract
evidence, not evidence of semantic interpretation quality.

The architecture merge changed the semantic source document outside the packaged
instruction projection but left its source digest stale. Only that manifest's
source-document digest is refreshed; the fragment and its digest are unchanged.
The historical prompt preservation test now gates the relocated types by exact
accepted provider schemas rather than freezing the old Python source location.
Recorded evaluation artifacts remain untouched.

Deferred: PostgreSQL transaction/schema adapter and durability, real evidence/context
metadata adapters, IAM policy implementation, Dapr activity/workflow integration,
durable reviewed-snapshot handoff, distributed deployment and future compatibility
mappings. The in-memory adapter is suitable for contract closure and single-process
use, and loses state on process exit. It makes no durable/distributed claim.
No architectural contradiction was found.
