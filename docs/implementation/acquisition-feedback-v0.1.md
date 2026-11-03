# Acquisition feedback and attempt tracking v0.1

F03/F07 Correction 1, based on main `979a476c139a539d00a6da22d469a6f6beb8add0`.
No live source/model execution, historical retry, deployment or financial changes.

## Scope and architecture challenge

An unavailable section could return usable headings that execution discarded.
Failed history also omitted exact request parameters, making prose an unreliable
record of prior attempts. Correction belongs at the existing inspector/history
boundary; Research retains semantic next-action selection. No new agent, pipeline,
recovery allowance, table or dependency is needed.

New optional admission snapshots pin `research-inspection-feedback:v0.1`; the
shared Runtime/programme version envelope is unchanged. Only these executions send
the optional `InspectRequest.feedback_version` and project unsuccessful results
into `ResearchHistoryItem.inspection`. The adapter classifies section mismatch,
unsupported format, transport failure, other unavailability and denial. Transport
failure is not proof of a transient condition and grants no retry authority.
No raw HTTP response, exception, private address or credential is exposed.

The history entry reuses its existing status and request fingerprint. It carries
safe request parameters, at most 50 safe headings of at most 200 characters, and
an optional `duplicate_ref`. Identity uses Pydantic-normalized URL, offset, exact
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
This author self-challenge is not independent review. Cross-boundary Research,
Evidence and Product/Platform review is recommended before owner acceptance.

## Compatibility and overhead

Absent additive fields are omitted during serialization. Legacy admitted runs do
not opt in; no old history or receipt is reconstructed. Successful observation
content, offsets, IDs, digests and receipt shape are unchanged. New history lives
in the existing bounded 40-entry Runtime working state and participates in the
existing investigation fingerprint. Prompt attribution gains an opt-in suffix.
Rollback must use a compatible reader for new history, without deleting records.

Added model calls, tool actions, dependencies and tables: zero. The new guidance
is approximately 120 tokens. Typical fixture feedback is a few hundred characters;
menus add up to 50 x 200 characters plus a bounded URL/request per failed attempt.
Actual context/token admission remains authoritative. No paid efficiency or
coverage improvement is claimed.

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
`python -m pytest tests/integration/test_inspection_feedback_checkpoint.py
tests/integration/test_postgres_runtime.py tests/integration/test_guarded_model_accounting.py
tests/integration/test_integrated_research_storage.py tests/integration/test_research_budget_freeze.py -q`;
`python scripts/verify.py fast --part python` on a fresh Linux clone.

Final verification results and exact revision are recorded in the PR. Fixtures establish
mechanism correctness, not semantic quality. Real browser-first coverage benefit,
latency and inclusive cost require separate authorized validation.
