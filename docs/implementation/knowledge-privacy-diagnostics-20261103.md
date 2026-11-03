# Reasoned User Knowledge privacy diagnostics ? 3 November 2026

## Demonstrated failure and scope

The previous owner-scoped synthetic-persona submission passed restore/IAM and
reached NARRATIVE privacy review, then returned CORRECTION_PRIVACY_DENIED before
Runtime creation or knowledge persistence. Legacy PrivacyDecision contains only
verdict and minimized_excerpt: the substantive historical reason is unrecoverable.
No historical reason is backfilled, and no wrong policy judgment is asserted.
General occupation, interests and explanation preferences are already permissible
under the existing policy. A persona/task instruction is not evidence that a
first-person self-disclosure was rejected. No privacy permission rule is changed.

## Small correction

PIB_NARRATIVE_PRIVACY_DIAGNOSTICS=v0.1 explicitly selects diagnostic NARRATIVE
prompt v0.3/schema narrative-privacy-decision-v0.1 on the existing local funded
policy. The exact existing INSTRUCTIONS are retained; only response-format guidance
and fixed existing privacy categories are added. PERMIT requires PERMITTED; DENY
requires an existing exclusion or UNCERTAIN. Missing/malformed/incoherent reasons
fail closed as UNAVAILABLE, not an invented semantic denial. Narrative text is
never rewritten; EXCERPT and TASK schemas/prompts/identities remain unchanged.

The original owner/mode/text operation identity is deliberately preserved. The
loader requires the same LocalAcceptanceBudget instance used by privacy, a readable
single-attempt ledger, and the new mode enforces that flag again under the budget
lock before dispatch. This protects prior hashes in the active retained ledger;
it is not an automatic cross-ledger index. No ledger switch/refill may be used to
retry old input. A completed charge alone is not a privacy verdict and no stored
audit event is reused as authority.

Fixed decision/category/version/hash diagnostics go to the existing private audit.
They contain no raw input, rejected response, free-form reason or owner identifier.
Hashes and categories remain pseudonymous private control data subject to existing
DEV audit/retention/access limits. No new retention or backup-erasure guarantee is
made. Audit remains best-effort: verify receipt readback for a live claim; database
failure may leave reason not retained. It never permits a new provider retry,
changes a privacy result or authorizes knowledge storage. Existing in-memory
privacy cache and fail-closed restart replay behavior remain; no authoritative
receipt cache or orchestration framework is introduced.

## Verification and live acceptance

Focused deterministic tests cover fixed allowed/denied fixtures, secret rejection
before provider, invalid reasons/rewrites, owner-scoped cache, versioned cache key,
legacy paid hash refusal, same-budget wiring and per-dispatch single-attempt guard.
A PostgreSQL test reads the diagnostic event and proves raw/owner prose absent.
Existing knowledge integration and Dapr workflows preserve restore/IAM, consent,
source/version, independent semantic/Fidelity and atomic persistence boundaries.
These fixtures are control-path evidence only. One owner-confirmed fresh first-
person statement will be submitted through the normal UI after independent review;
the old persona and its veto remain untouched. Successful storage is not claimed
until visible persisted knowledge is verified after refresh/reauthentication.
