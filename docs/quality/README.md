# Quality Engineering traceability MVP v0.1

19 November PR #248 refreshes current digests for the Research review and its
runtime test module. The change adds quotation delivery validation and a fixture
entry point. Existing selectors, criteria, acceptance states and historical
receipts stay in place.

18 November PR #222: [current-reference reconciliation](pr222-registry-reconciliation-v0.1.json)
refreshes four current test mappings after the accepted Research instruction-version
update. Golden request fingerprints, selectors, criteria, acceptance states and
historical receipts remain unchanged; only current static reports are regenerated.

14 November PR #186: [current fixture-reference reconciliation](pr186-registry-reconciliation-v0.1.json)
updates one current focused-investigation test digest after correcting its synthetic
model-local proposal ID. Only current static coverage reports are regenerated;
historical receipts/hashes, selectors, assertions, roles, coverage and acceptance
states remain unchanged. No integrity rule is weakened or semantic pass inferred.

6 November PIB #145: [reviewed current-reference reconciliation](pib145-registry-reconciliation-v0.1.json) updates the current RES-05 source and component-test digests for PR #154. Historical receipts, original hashes, selectors, statuses and acceptance remain unchanged.

24 October Epic #117 continuation: [manual registry reconciliation](epic117-registry-reconciliation-v0.1.json)
updates twelve current whole-file references across four reviewed source/test files.
Only current static coverage reports are regenerated. Historical evidence, RES-05
Checkpoint 1 receipts and original hashes, all scenario/acceptance states, mapping
selectors/roles and integrity rules remain unchanged. No new execution or acceptance
is inferred; the 33 existing gap warnings remain.

19 October RES-05 Checkpoint 1: [owner specification](res05-checkpoint1-specification.md),
[24-case traceability](res05-checkpoint1-cases.json) and
[local report](reports/res05-checkpoint1.md). Eight additional RES-05 behaviors and
eight GAP scenarios extend the registry; B01-B04, original scenario records,
Cluster 6 hash corrections and historical evidence remain intact. Twenty-two new
component-only mappings identify bounded fixture contributions without implying
semantic scenario coverage. Current totals are 20 behaviors, 20 scenarios and 37
mappings (including three new unrun integration selectors). Earlier pilot
counts below describe the original population. The schema
is unchanged; owner specification approval is NOT_INDEPENDENT and grants no
functional acceptance. RES-05 remains **Partial**.

19 October Cluster 5 reconciliation: the current registry pins the existing feature
workbook (only USR-06 and QLT-04 changed from Not Started to Partial in the earlier
feature checkpoint) and four research-review source hashes. The latter now bind
advisory personalization into independent-review fingerprints. Derived coverage
is regenerated; no mapping, scenario, historical execution, review or acceptance
is promoted. Earlier Issue #92 provenance below is historical.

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
and the versioned sources attached to each behavior. Existing four gates Aâ€“D,
five review lanes, independent review, owner decisions and frozen study rules remain
operative. No root guidance, workbook, source evidence, acceptance decision, corpus,
fixture, dependency declaration, CI workflow or runtime file is edited here.

## Registry contract

The original Issue #92 independent review returned CHANGES REQUIRED. The local
correction described in [correction evidence](corrections-v0.1.md) uses registry
`schema_revision: 2` within this unaccepted v0.1 draft. The starting commit preserves
the previous draft; scenario/behavior identities and expectations are retained.
The [externally supplied independent delta review](independent-delta-review-v0.1.md)
returned APPROVE WITH CONDITIONS; all three original major findings are FIXED and
original-review reconciliation is satisfied. See [PR readiness](pr-readiness-v0.1.md)
for final local FAST evidence and the proposed hosted budget. Owner acceptance and
applicable domain/cross-lane reviews remain separate.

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
behaviors/scenarios. Scenario `orientation` (positive, negative, mixed or neutral)
is separate from the multi-valued `dimensions` (deterministic, semantic,
longitudinal, NFR), so a negative semantic longitudinal scenario is representable.
These describe verification needs, not proof that a corresponding study ran. Native Python
test selectors point to contributing fixtures, not guarantees of full behavior
coverage. The schema carries deterministic/semantic/hybrid mapping kinds; all current
executable mappings are deterministic. No semantic case is invented to fill a gap.

Every scenario-contribution mapping must share a declared behavior with each linked
scenario, and every declared mapping behavior must occur in a linked scenario.
Only mappings with consistent edges, current digests and existing selectors count
toward mapped behavior/scenario coverage or suppress missing-mapping warnings.
One invalid edge excludes that mapping from coverage conservatively. Many-to-many
contributions remain supported; a contribution does not establish complete coverage.

`COMPONENT_ONLY` entries have capability IDs but no behavior/scenario edges. MAP-014
retains default SEND/two-call/identity-minimization context under UNRESOLVED policy,
without counting as OPTIONAL SEND coverage. MAP-015 instead references the existing
PostgreSQL recovery test: its OPTIONAL need selects SEND/DEFER, and assertions check
the selected exposure and retained deferred commitment. It is NOT_RUN here; no
dedicated OPTIONAL SEND unit selector or semantic appropriateness is established.

Review records declare author/method/independence, capability IDs, scope kind,
descriptive reviewed scope and decision. OUT_OF_SCOPE requires an attached record
covering that capability with CAPABILITY_EXCLUSION scope and EXCLUDE_FROM_SCOPE
decision. An unrelated pilot review cannot authorize exclusion. Excluded capabilities
still remain in the denominator. These are recorded QA scoping decisions, not owner
acceptance or changes to the workbook. Attribution can describe human or independent
review, but schema validation cannot authenticate an author, prove independence or
establish that the linked receipt supports the declared decision. Reviewers must
inspect the digest-pinned receipt. No actual exclusion or new independent review is
recorded by this correction; only disposable test fixtures exercise those records.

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
unrun suites at the starting commit, and [correction evidence](corrections-v0.1.md)
for subsequent checks, and [PR readiness](pr-readiness-v0.1.md) for final FAST results.
The focused independent delta review is recorded above. Broader semantic adequacy,
full capability behavior definition and accepted NFR measurements remain open.
Product & Platform should coordinate tooling review; domain lanes named in the
pilot review assess meaning.

Proposed next cohort, **not implemented or authorized for execution here**: eight
persistent synthetic users (three AI/ML, three cricket, two education/careers), six
to eight chronological interactions each, 48â€“64 total. Design/freeze independent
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

Technical debt: whole-file digests deliberately remain unchanged in design. Shared
source/test edits can invalidate multiple mappings even when assertions are unaffected.
Consider a reviewed digest/reference inventory or finer scope later, preserving
immutable provenance and explicit reconciliation. No automatic hash refresh is added.

Roll back this MVP by reverting its narrow files; no workbook, database, evidence,
financial ledger or application rollback is required. Stop after local commit;
push/PR/hosted CI require separately approved scope and runner-minute/cost ceiling.

## Phase 2: selected execution evidence

The [execution pilot](execution-pilot-v1.md) extends the read-only registry with
separate run receipts and generated capability reports. The original v0.1 coverage
snapshot above remains a static mapping report with zero executions; it is not the
Phase 2 execution assessment. Registry definitions, all 78 workbook IDs and all 12
scenario definitions remain unchanged. PASS/FAIL/SKIP/ERROR live in separate execution
records, never in workbook status or owner-acceptance fields.

## Phase 3 two-user pilot

[Issue #98 two-user report](two-user-pilot-v1.md) records two three-interaction
synthetic TEST journeys, actual API/browser receipts, separate DEV IAM status,
capability/NFR mappings and remaining consent/semantic gaps. No acceptance or
workbook status changes follow from these deterministic outcomes.

## Eight-user cohort

[Issue #99 cohort report](eight-user-cohort-v1.md) extends the preserved two-user
pilot on a separate branch. It records actual consent controls, source timelines,
per-owner execution and explicit semantic/acceptance gaps. The read-only specialized
`scripts/quality/cohort_report.py` summarizes the existing TEST receipts; it is not
a new test runner or an extension of the UNIT-only importer eligibility contract.

## Required hosted cohort continuation

The owner-approved [Issue #99 CI wiring](issue99-hosted-ci-wiring-v1.md) adds the
8-journey / 1-restart / 2-browser witness to Foundation without rewriting the local
cohort or two-user evidence. Its mandatory counts and bounded usage remain separate
from semantic adequacy and owner acceptance.
