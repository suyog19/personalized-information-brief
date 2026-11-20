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
These fixtures are control-path evidence only. Independent boundary review found
no blocking privacy or authority issues. A fresh owner-confirmed first-person
professional-interests statement passed live privacy review (PERMIT/PERMITTED),
existing management review/Fidelity and atomic commit. Its attributed knowledge
was visible through the normal UI after refresh and owner reauthentication.
Automatic learning remained disabled; knowledge use remained enabled. The old
persona and its veto were untouched.

A subsequent normal UI Kubernetes/Ray investigation admitted one explicit
narrative at generation 7. Content-free reconstruction of the advisory payload
matched the admitted context fingerprint; five personalized Research calls
succeeded. The next operation failed BEFORE_DISPATCH after platform IAM returned
HTTP 429 across its three bounded attempts (PLATFORM_AUTHORIZATION_UNAVAILABLE).
No Research Review, final Fidelity or publication was reached. All new paid calls
completed and the failed operation settled at zero; no uncertain operation was
replayed. Existing terminal-run/rerun fences provide no supported continuation
for this case. Independent inspection confirmed that limitation. No terminal
status, version, authorization or financial gate was altered to force recovery.

The A/B comparison remains inconclusive; its stateless leg was not dispatched.
The smallest next reliability task is safe continuation after temporary platform
IAM unavailability, preserving completed paid work and fresh authorization.
Focused IAM/accounting diagnostics added 58 passing existing regression tests.
Incremental live cost including profile, intent and Research privacy calls was
USD 0.180910; cumulative campaign exposure USD 13.822852, with historical
USD 0.524488 reservations separate. No push, merge or shared deployment occurred.
