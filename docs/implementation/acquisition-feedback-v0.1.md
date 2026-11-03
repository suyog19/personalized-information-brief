# Acquisition feedback and attempt tracking (admission v0.2)

F03/F07 Correction 1, based on main `979a476c139a539d00a6da22d469a6f6beb8add0`.
No live source/model execution, historical retry, deployment or financial changes.

## Scope and architecture challenge

An unavailable section could return usable headings that execution discarded.
Failed history also omitted exact request parameters, making prose an unreliable
record of prior attempts. Correction belongs at the existing inspector/history
boundary; Research retains semantic next-action selection. No new agent, pipeline,
recovery allowance, table or dependency is needed.

New optional admission snapshots pin `research-inspection-feedback:v0.2`; the
shared Runtime/programme version envelope is unchanged. Only these executions send
the optional `InspectRequest.feedback_version` and project unsuccessful results
into `ResearchHistoryItem.inspection`. The adapter classifies section mismatch,
unsupported format, transport failure, other unavailability and denial. Transport
failure is not proof of a transient condition and grants no retry authority.
No raw HTTP response, exception, private address or credential is exposed.

The durable history entry reuses its existing status and request fingerprint. It
carries safe request parameters, an optional `duplicate_ref`, and a tool operation
reference. Source-derived headings live only in the existing authority-bearing
inspection receipt, not a second copy in history. Identity uses normalized URL, offset, exact
section and window size; only fragment and feedback opt-in are excluded. Query
order and exact section spelling remain significant. Identity is advisory: no
dispatch is suppressed, restarted or automatically retried. This avoids wrongly
blocking reinspection after transport failures or changed source conditions.

The adapter already returns no navigation or continuation metadata for failed
section inspection. This increment preserves the available section menu without
inventing locators, evidence, offsets or observations. Denials carry category and
opaque identity only; sensitive requests and headings are withheld. Existing
privacy, authorization, rights, robots, operation and financial checks still run.

Self-challenge: a duplicate flag cannot prove futility; a transport flag cannot
prove transience; headings may contain sensitive text or hostile instructions.
Therefore duplicate handling is advisory, headings remain untrusted locators,
existing privacy screening applies, and failed attempts retain no evidence refs.
The two independent Major findings on `05c62fc` were reproduced before correction:
three large Unicode menus produced 361,934 model-facing history bytes and an
unpaid pre-dispatch context failure; disabling Admin storage after acquisition
did not revalidate the failed menu. The revised boundary addresses both below.

## Bounded projection and retained-source authority

The deterministic model projection has a cumulative **12,288-byte optional
feedback budget**, measured using actual default JSON escaping (including
non-BMP Unicode). It preserves every mandatory history field. Attempt identity
and safe request details precede whole exact headings; distinct menus share the
remaining space round-robin, newest first. Identical final-URL/menu pairs appear
only once. Explicit omission/count notes explain compaction, unavailable authority
and duplicate menus. Durable attempts and operation fingerprints are not compacted.
No user requirements, evidence or review context are removed to make room.

Failed menus opt into `InspectionResult.metadata_version:v0.1`, carrying the
existing full source lineage, operation permissions, rights refs and retention
deadline, with **no observation**. Existing SQL source-storage fences cover receipt
admission and later checkpoints/operations. Owner-scoped receipt loading and the
existing pre/post model-release guard check current rights and retention. Failed
menus additionally require currently enabled Admin fetch/inspect/store permission
where their acquisition depended on it. These pure retained-lineage checks do not
refetch sources or call robots/network at each model decision. Tool replay still
uses the established full revalidation path. Denial preserves the safe financial
receipt and charge, without retaining newly rejected source content.

Legacy optional v0.1 admissions remain readable. Their old unattributed menus are
not projected; new v0.1 inspections return category without a source menu. No old
record is rewritten or granted fabricated authority. Absent-feedback admissions
and successful observation/provenance semantics remain unchanged. A revoked or
expired retained dependency blocks continued content use under existing fences;
this increment does not introduce another recovery mechanism.

Safe bounded v0.1 history and original decision/synthesis prompts remain byte-exact,
so authorized retained operations preserve their request identities. If a legacy
step already has a paid operation but its old context would need changing (for
example unattributed source menus), continuation stops explicitly with
`RESEARCH_LEGACY_FEEDBACK_CONTEXT_UNAVAILABLE`. The completed or ambiguous receipt
and its charge are preserved; there is no redispatch, rewritten fingerprint or
fabricated grant. Without such an operation, fresh decisions can use the safely
withheld/compacted view. Exact legacy prompt requests and both STARTED/SUCCEEDED
protected-context cases are covered by `test_inspection_feedback_legacy.py`.

## Compatibility and overhead

Absent additive fields are omitted during serialization. Legacy admitted runs do
not opt in; no old history or receipt is reconstructed. Successful observation
content, offsets, IDs, digests and receipt shape are unchanged. New history lives
in the existing bounded 40-entry Runtime working state and participates in the
existing investigation fingerprint. Prompt attribution gains an opt-in suffix.
Rollback must use a compatible reader for new history, without deleting records.

Added model calls, tool actions, dependencies and tables: zero. Each model-context
assembly/release reads the existing owner-scoped receipts and source fence; at
most 40 receipts enter projection. Receipt envelopes are limited to the existing
60,000-byte tool result boundary by omitting optional whole headings if needed.
There is one durable menu copy per inspection receipt; no new persistence store.
Prompt guidance and optional feedback add bounded input, not a fixed token count:
12,288 escaped bytes is a conservative token upper bound, usually much less.
Normal overall context/token/financial admission remains authoritative; mandatory
context alone or combined near its existing limit can still be rejected. This is
not a guarantee that arbitrary evidence/history fits. No paid efficiency or
coverage improvement is claimed.

Measured history bytes (small fixed mandatory test history, JSON ASCII escaping):

| Attempts | Repeated ASCII menu | Repeated Unicode menu | Unicode optional delta |
| --- | ---: | ---: | ---: |
| 1 | 10,630 | 12,397 | 12,259 |
| 3 | 11,638 | 11,023 | 10,609 |
| 12 | 13,786 | 13,180 | 11,522 |
| 40 | 17,656 | 17,524 | 11,974 |

Forty distinct Unicode menus: 17,476 total history bytes / 11,926 optional bytes.
The enforceable 12,288-byte bound covers any valid 40-entry projection, including
long request fields; these fixture totals are measurements, not global totals.

## Scenario / test / evidence matrix

| Requirement | Scenario and prohibited outcome | Deterministic evidence |
| --- | --- | --- |
| Failed section feedback | Returned actual headings reach the next decision; no evidence refs | `test_next_decision_receives_failed_attempt_after_checkpoint_and_can_reinspect` |
| Attempt identity | Equivalent normalized requests annotate a duplicate; another section/window does not | `test_attempt_identity_distinguishes_windows` |
| Justified reinspection | Transport failure followed by successful explicit attempt; no automatic retry | `test_transport_reinspection_can_succeed_without_automatic_retry` |
| Privacy/authorization | Denied/private URLs never release request details or headings | `test_actual_denial_does_not_release_menu_or_request_details`, `test_denied_metadata_and_sensitive_locators_are_not_projected` |
| Durability/accounting | PostgreSQL reload retains metadata; ambiguous model operation remains unreplayable; foreign owner denied | `test_attempt_checkpoint_restart_and_ambiguous_operation_fence` |
| Successful inspection | Opt-in and legacy results have identical passage/provenance/receipt content | `test_successful_inspection_is_unchanged` |
| Legacy continuation | Absent opt-in leaves new history/request fields absent | parameterized next-decision test |

Local verification: 15 focused tests, 221 existing focused Research/source/privacy
regressions and 59 disposable PostgreSQL checkpoint/accounting/storage tests passed
(groups overlap broader checks). Linux-targeted mypy and repository Ruff/format
passed. The native Windows FAST wrapper stopped at 14 POSIX-only typing errors in
two unchanged secret-storage modules; Linux FAST and hosted exact-head checks are
the authoritative broader witnesses. The first PostgreSQL pass emitted one test
fixture enum-serialization warning, corrected by using `RunStatus.RUNNING`.

Commands: `python -m pytest tests/unit/test_inspection_feedback.py -q`;
`python -m pytest tests/unit/test_inspection_feedback_bounds.py
tests/unit/test_inspection_metadata_authority.py -q -s`;
`python -m pytest tests/integration/test_inspection_metadata_storage.py
tests/integration/test_global_source_storage_postgres.py -q`;
`python -m pytest tests/integration/test_inspection_feedback_checkpoint.py
tests/integration/test_postgres_runtime.py tests/integration/test_guarded_model_accounting.py
tests/integration/test_integrated_research_storage.py tests/integration/test_research_budget_freeze.py -q`;
`python scripts/verify.py fast --part python` on a fresh Linux clone.

Final verification results and exact revision are recorded in the PR. Fixtures establish
mechanism correctness, not semantic quality. Real browser-first coverage benefit,
latency and inclusive cost require separate authorized validation.
