# PR90 stabilization findings: independent review v0.1

18 October 2026. Reviewed the findings in
[integration stabilization findings](cluster5-integration-stabilization-findings-v0.1.md)
against the preserved exact-suite failure report, current local production paths,
and private evidence-clone analysis scripts and receipts. This review authorizes
no implementation, privacy-policy change, commit, push, hosted CI or merge.

**Engineering integration pending; functional acceptance pending.**

## Independent evidence and conclusions

I separately ran `inspect_evidence.py` with `PYTHONPATH=src` against the disposable
evidence clone. Its database queries explicitly use PostgreSQL
`default_transaction_read_only=on`. Docker inspection confirmed that the evidence
container mounts the separate evidence volume. No provider or model calls, worker
startup, source changes or full-suite reruns were involved in this reproduction.

The retained Attention published-brief body passes the existing guard. Applying
the production `brief_context(PublishedBrief)` transformation produces exactly one
rejected leaf, `/brief_refs/0`: a generated reference with a coincidental 17-digit
Luhn match. I independently obtained the same SHA-256 receipt as the findings
report. The same value passes under recognized singular `brief_ref`. The rejection
occurs before model generation, after historical authorization and assembly. It
does not establish unauthorized historical disclosure or a consent failure.

For the original veto launch, I independently reproduced the generated command
expression rejection and `append_evidence()` raising
`EVIDENCE_TECHNICAL_PRIVACY_DENIED` before accessing a connection. The 13-digit
Luhn-match receipt agrees with the findings report. I also reviewed
`replay_veto.py` and its successful HTTP replay receipt: HTTP 503 / `UNAVAILABLE`,
the exact evidence rejection code through the application/orchestrator/Runtime
path, and zero corresponding runtime rows afterward. I did not independently
repeat that writable HTTP replay. Its use of the already admitted launch follows
the admission-recovery branch; it proves the same failing Runtime/evidence path,
without recreating the original initial admission.

Production transaction ordering explains the persisted footprint. Research launch
admission commits first. Runtime creation then inserts the runtime row and appends
evidence in one transaction; the evidence rejection rolls back that insertion.
Dapr delivery is not reached. The sanitized HTTP error is therefore not evidence
of infrastructure outage or semantic publication veto. The preserved preliminary
import-path and ETag errors are invocation failures, not production failures or
passing checks.

Both current failures are deterministic for the preserved identities. Their shared
failure class is opaque-reference representation crossing a narrative/payment
guard. Different generated identities can produce different results across runs.
The earlier hosted partial-case 503 lacks sufficient underlying evidence to assign
it this cause. Missing-role setup and the prior A6 readiness deadline remain
separate, previously documented defects.

## Isolation and scope

The suite-global outbox, shared Dapr queues, mode-specific replacement workers and
preserved abort/recovery events justify further targeted isolation verification.
They do not establish causation for these two failures. Resource contention,
execution order and background-work interference must remain hypotheses until
supported by specific run/state witnesses. Speculative cleanup or timeout/retry
changes would exceed this evidence.

The proposed follow-up scope is appropriately narrow, but requires the owner's
separate privacy/architecture decision before implementation:

1. Apply the existing typed opaque-reference rule specifically to `brief_refs`,
   retaining rejection of actual card/credential content and narrative scanning.
2. Avoid duplicating canonical reference/version in newly generated command prose,
   while preserving the exact immutable typed binding, original user expression,
   historic evidence and replay/idempotency attribution.

This is a review of proposed scope, not approval of a production patch. The second
change needs particular review of evidence provenance and versioned replay
behavior; it must not silently rewrite historical evidence. Selecting fixture IDs
that evade the guard would conceal a production defect and is not acceptable.

Future implementation needs cross-boundary privacy review across the Relevance &
Personalization and Product & Platform lanes, with Evidence & Independent
Evaluation review of provenance and retained evidence. Existing five-lane review
responsibilities and publication authority remain intact.

## Disposition

No unresolved Critical/Major issue was found in the causal findings or the decision
to stop. The two original production defects remain unresolved integration
blockers; this review does not clear them or replace regression verification.

The mandatory stop follows the owner's instruction: "If a production privacy-rule
change is necessary, stop and request a separate architectural decision." No
production guard adjustment or fixture workaround is approved by this review.
The findings correctly defer fresh individual/module/context runs, a complete
exact-dependency run and implementation regression gates, including FAST and
browser tests, until an authorized correction exists. Documentation-only
repository integrity and preflight checks may proceed for these investigation
records; they do not establish a fresh source integration gate. Earlier passing
results remain historical evidence.

Any approved correction must preserve negative privacy, authorization, retention,
source-rights, veto, quarantine and immutable-evidence behavior. A clean local
integration gate and independent review with no unresolved Critical/Major issues
remain prerequisites for committing corrections and preparing the PR update.
Owner authorization is still required before charge-bearing hosted checks. No
Gate C, Gate D, C5-BM or C5-BE acceptance is implied.
