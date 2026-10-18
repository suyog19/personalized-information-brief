# Quality Engineering traceability MVP v0.1

Issue [#92](https://github.com/suyog19/personalized-information-brief/issues/92),
target `sj-integrated`, baseline `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`.
Read-only documentation/tooling; no application or test-harness behavior changes.
Issue #91 retains ownership of environment isolation, Compose, launchers, manifests,
diagnostic instrumentation and shared fixtures. PR #90/Cluster 5 is untouched.

## Authority and source review

The [capability workbook](../product/pii-functional-capability-baseline.xlsx) remains
the sole functional inventory, including names, implementation statuses, owner fields
and history. The registry stores IDs and row locators only; reports read names/statuses
directly from OOXML without recalculation or writes. Every workbook byte is pinned
by SHA256. All 78 capabilities remain in the denominator, including Not Started and
unmapped capabilities. `DEFINED` means a reviewed **subset** of behaviors exists,
not full specification, implementation, verification, or acceptance.

Source examined: **PII Quality Engineering Strategy DRAFT, 17 October 2026**, local
`PII_Quality_Engineering_Strategy_DRAFT_2026-10-17.docx`, SHA256
`aab902d99d32da7e46155bc2f8533daec91ae994fe58d1a5c3c919a8c385f9af`.
Its common evidence spine, staged adoption, failure attribution, independent NFR
inventory and cohort proposal inform this MVP. The draft is not adopted as new
policy, copied into Git, or made a new acceptance gate. The source document is not
needed to run the validator in a clone.

Operative sources: [AGENTS.md](../../AGENTS.md), [CONTRIBUTING](../../CONTRIBUTING.md),
[QA standard](../development/capability-development-qa-standard.md),
[CI policy](../development/ci-execution-policy.md),
[core invariants](../architecture/core-invariants.md),
[current architecture](../architecture/current-working-system.md),
[current status](../status/current-project-status.md),
[Cluster 4 integration](../implementation/cluster4-engineering-integration-v0.1.md),
and the versioned sources attached to each behavior. Existing four gates A–D,
five review lanes, independent review, owner decisions and frozen study rules remain
operative. No root guidance, workbook, source evidence, acceptance decision, corpus,
fixture, dependency declaration, CI workflow or runtime file is edited here.

## Registry contract

- [Registry](registry-v0.1.json) and its [schema](schemas/registry-v0.1.schema.json):
  capability IDs with DEFINED / TO_DEFINE / reviewed OUT_OF_SCOPE; stable versioned
  behavior/scenario IDs; many-to-many parent, scenario and test relationships;
  expected/prohibited outcomes, severity, lifecycle assumptions, sequence, observables,
  partition, native selector, verification purpose and environment requirements.
- [NFR inventory](nfr-v0.1.json) and its [schema](schemas/nfr-v0.1.schema.json):
  11 separately counted areas, service classes, workload, metrics, methods, consequences
  and stage-specific **PROPOSED** targets. No numerical target or new gate is approved.
- [Pilot review](pilot-review-v0.1.md): attributed author self-challenge, partial-scope
  objections and required independent review. No independent review is fabricated.
- Historical evidence references include exact file SHA256, source revision, run/campaign
  identity and limits. Full config/model/prompt/schema versions, costs, retries, unknown
  charges and failures stay in the original artifacts, without copying raw payloads.
  Scenario assessment and owner acceptance are separate fields. Historical evidence is
  context, not a new execution of these prospective registry scenarios.

All 75 nonpilot capabilities are TO_DEFINE, not OUT_OF_SCOPE. Each pilot has four
behaviors/scenarios: positive, negative, semantic and longitudinal. Native Python
test selectors point to contributing fixtures, not guarantees of full behavior
coverage. The schema carries deterministic/semantic/hybrid mapping kinds; all current
executable mappings are deterministic. No semantic case is invented to fill a gap.

This deliberately read-only first version has no run importer, automatic acceptance
or write-back. Allowed evidence states are GAP, NOT_RUN, BLOCKED, INCONCLUSIVE and
INVALID_EVALUATION. PASS and new ACCEPTED decisions are rejected by schema; future
execution/decision ingestion needs a separately reviewed version binding immutable
receipts, exact versions, results, authority and scope. Existing owner acceptances
are neither revoked nor inferred by this system. INCONCLUSIVE/INVALID_EVALUATION
require evidence references and an assessment; they are not automatic defect labels.

IDs are append-only identities: revise meaning with a new scenario version and
preserve old records/evidence. Reconcile changed workbook rows or source/test digests
by reviewing the change and affected mapping, never blindly refresh hashes to green.
No schema validation establishes semantic truth or reviewer independence.

## Local use

Use Python 3.11 with the repository's existing `.[dev]` dependencies. From the repo root:

```powershell
python scripts/quality/traceability.py --format json
python scripts/quality/traceability.py --format markdown
python -m pytest -q tests/unit/test_quality_traceability.py
python -m ruff check scripts/quality tests/unit/test_quality_traceability.py
python -m ruff format --check scripts/quality tests/unit/test_quality_traceability.py
python -m mypy --explicit-package-bases scripts/quality/traceability.py tests/unit/test_quality_traceability.py
```

The validator prints to stdout, returns 1 on invalid structure/reference/digest and
0 on valid structure with explicit coverage warnings. It never modifies inputs,
imports mapped tests, calls pytest, accesses IAM, starts Docker, scans corpora,
contacts providers or updates GitHub. Python AST inspection supports top-level pytest
functions and whole parametrized functions; class methods, dynamic generation,
Vitest/browser and semantic case discovery are future adapters, not silently verified.
File/selector existence is explicitly weaker than collection and execution.

Orphan graph references, missing files, stale digests, duplicates, mismatched rows,
unreviewed exclusions and inconsistent mapping edges are structural errors. Missing
verification paths and unused historical evidence/review records are warnings. The
validator deliberately does not enumerate unrelated tests or inspect sealed Holdout;
it reports that wider orphan-test inventory as NOT_SCANNED. No fabricated full-suite
coverage is inferred from the declared mappings.

[JSON report](reports/coverage-v0.1.json) and [Markdown report](reports/coverage-v0.1.md)
are deterministic snapshots from the same function, including source/schema/tool
hashes. Regenerate explicitly after reviewed changes (the CLI itself remains read-only):

```powershell
$env:PYTHONIOENCODING = 'utf-8'
python -c "from pathlib import Path; import subprocess,sys; p=Path('docs/quality/reports'); p.mkdir(exist_ok=True); [(p/('coverage-v0.1.'+ext)).write_bytes(subprocess.check_output([sys.executable,'scripts/quality/traceability.py','--format',fmt]).replace(b'\r\n',b'\n')) for fmt,ext in [('json','json'),('markdown','md')]]"
```

## Remaining work and adoption

See [verification evidence](verification-v0.1.md) for the exact local checks and
unrun suites. Independent mapping review, semantic adequacy, full capability behavior
definition and accepted NFR measurements remain open. Product & Platform should
coordinate tooling review; domain lanes named in the pilot review assess meaning.

Proposed next cohort, **not implemented or authorized for execution here**: eight
persistent synthetic users (three AI/ML, three cricket, two education/careers), six
to eight chronological interactions each, 48–64 total. Design/freeze independent
expected/prohibited outcomes and legitimate alternatives prospectively. Pin consent,
source-world timeline, simulation clock, input/model/prompt/schema versions, intermediate
state and attribution. Separate fixture truth from evidence available to PII. Start
with deterministic replay on an Issue #91-owned disposable TEST environment; include
correction, no-update, justified silence, missing evidence, scoped feedback, explicit
intent precedence, revocation/deletion and recovery. Do not rely on the fenced v0.1
path or implement Cluster 5 as part of cohort preparation. Matched personalization
benefit needs its own design and confounder review. This Development sample makes
no generalization or statistical reliability claim.

Before any real-model/provider study: independent scenario/oracle review, existing
gate/partition requirements, explicit scope/cost ceiling, reservations, version freeze,
stop conditions and owner authorization. Original Cluster 4/5 failures, unknown
charges and stopping rules remain intact. NFR baseline characterization and numerical
target approval are separate follow-ons. CI/Project publication or automatic discovery
adapters need separate review and hosted-cost approval; no workflow is added here.

Roll back this MVP by reverting its narrow files; no workbook, database, evidence,
financial ledger or application rollback is required. Stop after local commit;
push/PR/hosted CI require separately approved scope and runner-minute/cost ceiling.
