# Selected capability execution evidence v1

18 October 2026. Phase 2 of the evidence pilot, starting at
`5accd6f8a596b9c46e198031fe97c209f7728e20` on `sj-integrated`.
The local strategy SHA256 remains
`aab902d99d32da7e46155bc2f8533daec91ae994fe58d1a5c3c919a8c385f9af`.
Its contents were read as strategy context; embedded proposals are not additional
execution authorization or amendments to QA gates. No new acceptance is recorded.

## Evidence contract

`scripts/quality/execution.py` captures a bounded selection of existing mapped
UNIT/DETERMINISTIC tests using Python 3.11 and normal Pytest JUnit XML. It adds a
small pytest plugin, not another test runner or assertion layer. Exact node IDs
(including parameter IDs), collection and setup/call/teardown outcomes come from
pytest hooks; the importer does not reconstruct case identity from lossy JUnit
class names. A setup skip/error has `call_executed=false`. A passing assertion
requires successful setup, call and teardown. An assertion FAIL or teardown ERROR
is retained. An unmapped result remains visible but contributes no coverage.

The [receipt schema](schemas/execution-v1.schema.json) requires a UUID run identity,
timezone-aware start/end times, source revision, whole-checkout dirty flag, status
and tracked patch digests, relevant source/configuration file hashes and context
digest, mapping-registry digest, selected mapping IDs, command, Python/platform/
package versions, environment/profile, exit code and digests of XML/phases/log.
Untracked relevant source is included; source changes during execution invalidate
the receipt. Unrelated local edits are hashed, never exported as patches. All raw
artifacts are outside the checkout. No environment variables, credentials, user
records or assertion payloads enter committed summaries.

Import is read-only. It validates the existing registry and source/test digests,
receipt schema, explicit expected execution revision, current relevant source
content, immutable mapping version, environment/profile, timestamps, artifact
hashes, collection/result agreement, phases, totals and exit status. Missing or
ambiguous exact IDs, duplicate cases, invalid XML, failed collection, truncated
sessions, stale mappings and incompatible source content quarantine the entire
run. Quarantine is an artifact-eligibility decision, not an unsupported semantic
INVALID_EVALUATION judgment. Its reasons remain in the report; none of its results
can establish current verification. XML with declarations or over 10 MB is rejected.
A case producing both assertion failure and teardown error yields duplicate JUnit
case IDs and is conservatively quarantined rather than silently choosing an outcome.

Import requires `--revision` to identify the intended executed source revision.
A later documentation-only commit can re-import the earlier run if the entire
relevant source/configuration context and registry still match. This establishes
content compatibility, not execution at that later HEAD. The executed revision is
always retained. Whole-file mapping hashes remain intentionally conservative.
Receipts are local operator evidence, not cryptographically signed attestations;
an operator able to rewrite all receipts can forge them. Hashes detect accidental
mutation, not a hostile evidence producer. Preserve raw artifacts for audit.

## Interpretation and reports

`capability_report.py` generates three capability reports, an aggregate report and
one bounded normalized JSON record from imported runs. Reports read workbook
names/statuses through the existing OOXML reader and include full expected/prohibited
behaviors, source references, unchanged scenario dimensions/assessments, mapping
purposes, exact latest eligible case outcomes, all imported attempts and outstanding
evidence requirements. Latest means latest recorded eligible execution **per case**;
an absent parameter in a later subset does not erase its earlier result or claim
that a whole function was rerun. Failures remain in attempts after a later pass.
Duplicate run identities are rejected rather than double counted.

The distinctions remain explicit:

1. Static selector existence is not collection.
2. Collection is not assertion execution; setup may skip or fail.
3. Execution outcome is not behavior verification adequacy.
4. Scenario contributions are bounded by each mapping's purpose.
5. Component-only results never create scenario coverage.
6. Deterministic PASS never establishes real-model semantic correctness.
7. No result changes workbook status, scenario assessment, existing historical
   conclusions or owner acceptance. Full capability adequacy remains unestablished.

Original GAP, NOT_RUN, BLOCKED, INCONCLUSIVE and INVALID_EVALUATION assessments,
where present, retain their scope. Execution PASS/FAIL/SKIP/ERROR are a separate
axis. Historical CI totals are never split into invented scenario outcomes.
USR-09's existing general learning/consent/privacy contributions cannot establish
the deferred feedback loop or paired benefit. RES-05 source absence remains unknown
without an independent source-availability/retrieval/inspection oracle. BRF-06's
semantic continuity and historical prompt/reference-admission limitations remain.

## Reproduction

Run from the repository root in the existing Python 3.11 development environment.
Use an unused absolute directory outside Git, such as an operator-private temporary
folder. The producer creates that directory exclusively and never retries a run.
The following maps select existing unit tests only (MAP-008 and MAP-015 are omitted):

```powershell
python -m scripts.quality.execution capture --output C:/operator-private/qe-run-unique MAP-001 MAP-002 MAP-003 MAP-004 MAP-005 MAP-006 MAP-007 MAP-009 MAP-010 MAP-011 MAP-012 MAP-013 MAP-014
python -m scripts.quality.execution import C:/operator-private/qe-run-unique/receipt.json --revision <executed-full-revision>
python -m scripts.quality.capability_report C:/operator-private/qe-run-unique/receipt.json --revision <executed-full-revision> --output docs/quality/reports
```

Raw logs/XML/phase records/receipts remain outside Git. The generated normalized
JSON contains only bounded provenance, identities, outcomes and approved registry
text. To reproduce Markdown from the committed normalized record without raw
artifacts, use a temporary output directory:

```powershell
python -m scripts.quality.capability_report --records docs/quality/reports/pilot-evidence-v1.json --output C:/operator-private/qe-render-unique
```

This last command **re-renders a historical record**. It does not validate raw
artifacts, refresh eligibility, or establish verification against a new revision.
Fresh import requires the digest-matching original artifacts and source context.
Committed derived files normalize line endings to LF and retain one final newline;
apply the same whitespace normalization when comparing re-rendered files.

The existing Issue #91 launcher remains unchanged. Its `run` command invokes a
fixed `tests/local_stack` witness; it does not expose selected native integration
selectors/JUnit. MAP-008 and MAP-015 therefore remain NOT_RUN in this bounded pilot.
No custom Docker execution, stack mutation, new IAM fixture or harness extension
is introduced. Unit and integration collections are never combined. Docker server
availability alone is not evidence that integration prerequisites were satisfied.

## Local verification and boundaries

```powershell
python -m pytest -q tests/unit/test_quality_execution.py tests/unit/test_quality_traceability.py
python -m ruff check scripts/quality tests/unit/test_quality_execution.py
python -m ruff format --check scripts/quality tests/unit/test_quality_execution.py
python -m mypy --explicit-package-bases scripts/quality/execution.py scripts/quality/capability_report.py scripts/quality/pytest_receipt.py tests/unit/test_quality_execution.py
```

Importer tests use synthetic records for PASS/FAIL/SKIP/ERROR and malformed/stale
negative cases. They are **not execution evidence for capability scenarios**.
Actual mapped execution is recorded separately in the generated reports and the
[completion record](execution-pilot-verification-v1.md). No full FAST, broad regression,
browser, semantic, load or stress suite is claimed. No paid calls, hosted checks,
push, PR, merge, database tables/services, application/agent changes, workbook edits,
DEV pooling changes or PR #90 actions are part of this work.

Rollback is a narrow revert of Phase 2 quality files. Existing registry snapshots,
scenario definitions, workbook, source evidence and historical acceptance remain.
Product & Platform owns the tooling review under the existing five lanes; applicable
domain review remains as recorded in the original pilot review. This milestone
does not initiate another independent review or implementation phase.
