# Cluster 3 Signal continuity contract correction - 16 October 2026

## Outcome and exact scope

Review v0.6 can faithfully represent continuing an original Signal while separately
acknowledging an already committed duplicate. This corrects a representation defect;
it is not new provider acceptance, real-model semantic evidence or owner acceptance.
No paid experiment, provider probe, hosted CI, broad regression, merge or deployment
was performed. New spend/reservations: USD 0 / USD 0.

Base: `ece1c05b861a949edaea7ad8de84d4b84cc06edd`, branch
`feat/cluster3-world-knowledge`, plus this local working-tree patch. Exact source
SHA-256 values and test receipts are in the ignored private directory
`local-dev-private/cluster3-signal-continuity-contract-20261016/`. The existing
Atlas integrity-file change was present at task start and was not modified.
Independent/cross-boundary human review in the existing five lanes remains required;
no merge or acceptance is claimed.

## Defect examined and correction

The exact v0.5 source, versioned contract, and retained
`cluster3-continuity-retest-20261015/material-gate-proof.json` were examined. That
proof's SHA-256 is
`41d44ddf445ff29c40b9cc543032255c010896c7dada2658f94e0af1c8aaf2bc`.
Against the retained duplicate, v0.5 rejects CONTINUES for changing identity,
DUPLICATE/UNRESOLVED veto publication, NO_UPDATE_NEEDED omits the proposed original,
and DISTINCT would misrepresent equivalence. That failure remains preserved.

[The v0.6 contract](../contracts/signal-continuity-review-v0.6.md) adds:

- Separate exact `historical_duplicates` relationships with original/duplicate
  identities, revisions and independent rationale.
- `ACKNOWLEDGED_DUPLICATE` for comparison against a retained duplicate, separately
  from `CONTINUES` against the exact original predecessor. No new identity can be
  acknowledged as historical. Coverage, uniqueness, no self-equivalence, no chains,
  and exact endpoint checks fail closed.
- Versioned review schema, instructions, fingerprints and Runtime/completion pins;
  old v0.5 execution/reviews retain their original shape and rules.
- Append-only migration 0025 extending the existing World guard. Original migrations,
  WorldProposal/WorldRevision contracts, Agent #1, canonical semantics, IAM,
  retention, final fidelity and financial controls are unchanged.

Historical acknowledgment grants no merge, deletion, Event redirection or evidence
rewrite. Independent REJECT/material/critical issues, newly proposed DUPLICATE and
UNRESOLVED still withhold the entire World/publication outcome. Deterministic code
validates exact structure and enforces vetoes; independent semantic judgment must
still reject false merges and unsupported equivalence. Fixtures do not prove that
models reliably make those judgments.

## Focused unpaid verification

Python: `.venv-ci/Scripts/python.exe`, 3.11. PostgreSQL and Dapr checks used the
existing Python 3.11 image with current source mounted read-only, a newly created
`pii_signal_contract_tests_20261016` database, and a dedicated test sidecar.
No original evaluation database or financial ledger was modified. Docker Desktop
was initially stopped, then started for these isolated tests; the owned test
runner/sidecar stopped afterward and the test database is retained.

| Check | Result |
| --- | --- |
| Ruff check and format check on the 6 changed production Python files and 5 affected test files | Passed |
| mypy on the 6 changed production Python files | Passed |
| Focused unit command below | 117 passed |
| `pytest tests/integration/test_world_historical_duplicates.py tests/integration/test_world_continuity_context.py -q -p no:cacheprovider` before adding the 3 raw-trigger tests | 18 passed (30.24s) |
| New direct SQL-guard tests, focused rerun | 3 passed (6.49s); exact trigger rejection, rollback and unchanged history |
| Append-only upgrade from 0023 and 0024 to 0025; exact history and repeated migration preserved | 2 passed (6.43s); focused rerun of the expanded upgrade test |
| Two affected Runtime nodes below | 2 passed (66.39s), zero skips |
| Production-generated v0.6 JSON schema / retained-context structural replay | Draft 2020-12 validation passed; three exact retained revisions represented, Event links unchanged; no independent acceptance synthesized |
| Historical manifest verification | 221 files across five relevant manifests unchanged, including retained financial evidence and latest gate proof |

Unit command:

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_world_historical_duplicates.py tests/unit/test_world_continuity_review.py tests/unit/test_world_signal_recognition.py tests/unit/test_world_comparative_findings.py tests/unit/test_research_review.py tests/unit/test_world.py tests/unit/test_world_review_remediation.py tests/unit/test_research_agent.py -q -p no:cacheprovider
```

Runtime nodes (same `-q -p no:cacheprovider` flags):

```text
tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[world]
tests/runtime/test_recurring_fulfilment_workflow.py::test_background_recurring_research_publishes_briefs_and_supplies_history[remove-brief-world-recurring]
```

New fixture coverage includes acknowledgment plus continuation, historical
relationships without any proposed update, exact history/Event/source preservation,
false continuity/equivalence structure, unknown/non-Signal/revision-mismatched
endpoints, self/cyclic/repeated relationships, incomplete coverage, genuinely
distinct new Signals, new duplicate vetoes, unresolved identity, independent semantic
objections, and v0.6 downgrade rejection. Real SQL tests exercise idempotent commit,
whole-batch withholding, exact historical preservation and guard enforcement even
when application review validation is deliberately bypassed in the test.

The first three direct SQL-guard tests failed because the test expected raw
`psycopg` trigger exceptions while the existing Database adapter maps those to
`PortError`. The test-only transaction wrapper now exposes the real trigger errors;
the corrected three-case rerun passed. Production error handling was not changed.
These original failures are retained, not relabeled as an uninterrupted green run.
Across the focused PostgreSQL invocations, 22 unique final cases passed (one upgrade
case overlaps the initial 18-case run). Repository link/whitespace checks also passed.

The v0.5 provider schema remains exactly
`70078bd7c1e22e06214eeb08d67d75334da4c5293ab0611cd017961f7b48be09`.
The new v0.6 schema is
`86b15009843135337652c2d7a303291efc80104038f7d0322fd2c3be049f0e0b`.
Its provider acceptance remains untested. No full FAST/full regression, frontend,
browser, fresh-clone demonstration, Validation/Holdout or hosted checks were run.

## One prepared continuation, no dispatch

The private `minimal-continuation-plan.json` prepares exactly one new governed
continuation of original `wld_27935ccc2dcc8a8777725cf6eb35784b@1`, preserving retained
duplicate `wld_b2c6d37914ddfdbc81c3c3587d18fbdc@1` and Event
`wld_4d1aaa2cc46ef7aa4fca5a2e6f821c69@1`. It reuses the established T0/T1 evidence;
it does not repeat successful establishment/A:2 or invent another occurrence.
No research program, run admission, budget reservation or semantic evaluation copy
was created. These identifiers occur only in this retained-evidence preparation,
not production logic or generic test expectations.

Before any separately approved dispatch: freeze the corrected source; use a new
isolated evaluation copy with migration 0025; verify current real DEV IAM and source
rights/retention; retain all previous ledgers; use a fresh governed run and explicitly
approved ceiling. The plan proposes at most 7 calls / USD 0.30 new exposure only for
a future decision; this is not a granted allowance. The supervisor must handle
`WorldResearchReviewResponseV06` and all semantic/disposition vetoes before any
subsequent dispatch. Stop after this one investigation or its first material issue.

Retained totals remain USD 0.865872 settled model spend and USD 0.600780 unresolved
model reservations, including USD 0.134866 reserved but undispatched at the last
stop. Nothing was released, reset or reused. The retained permits were reported to
expire at 2026-10-16 23:59 UTC; this preparation does not revalidate or extend them.
Expired evidence requires a separate lawful decision, never an implicit extension.

**Representability: yes. Real-model continuity acceptance: pending. Paid execution:
not authorized by this preparation and not started.**
