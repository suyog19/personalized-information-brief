# Cluster 3 delivery and acceptance preparation

15 October 2026. **Engineering candidate; owner functional acceptance remains pending.**

## Revisions and review

Target: `sj-integrated`, re-fetched at `845d6a6291e1dc6f0d440776b537980d144d0a5f`.
Feature branch: `feat/cluster3-world-knowledge`.

- `06681721ae1bbfc19484f0a0082643571c93fa06`: integrated capability, contracts,
  migration, product surfaces, Development corpus and tests.
- `f130884569344ce20b66b046f15e6fd8b5ff7e1a`: typed World reference privacy controls
  and clearer test failure diagnostics.
- `d1bfca5e19e01d4f5f3156442cda866b4d27aabd`: local verification launcher exit-status
  correction. No production behavior changes relative to `f130884`.
- `92de9595ba9fc12d4aae9f10b3095f8f18fe0e80`: final production revision; context-only
  inconclusive research can retain its independently reviewed outcome without
  requiring a new source permit or promoting knowledge. An added real-PostgreSQL
  negative case verifies that branch and replay without changing the prior revision.

No push, PR, hosted CI, merge or deployment occurred. Opening a PR triggers the
repository's Foundation/onboarding workflows; the assignment supplies no hosted
runner-minute budget. The branch is prepared for one cohesive PR against
`sj-integrated` after that boundary is resolved. None of the Cluster 1/2 human-review
exceptions transfers to this work. All five capability lanes and shared
evidence/security/migration cross-boundary review remain required.

Prepared PR title: **Add owner-bounded World Knowledge and qualified change intelligence**.
The review description should lead with the existing run-scoped knowledge limitation,
the optional reusable-understanding/reconciliation behavior, migration 0022 and
source-dependent cleanup, followed by the exact verification and pending acceptance
gates below. This report supplies the reviewable scope, trade-offs and receipts.

The pre-existing local edit to
`research-poc/search-provider-atlas/microsoft/integrity.json` remains unstaged and
outside these commits. The authoritative capability workbook and frozen evaluation
corpora remain unchanged. No Holdout content was inspected or tuned against.

## Delivered behavior

[Capability traceability](cluster3-capability-traceability-v0.1.md) reconciles the
exact workbook wording for WLD-01–08, bounded WLD-09 and adjacent FUL-06/RES-07/RES-08.
[The decision](../architecture/adr-world-knowledge-v0.1.md) and
[contract](../contracts/world-knowledge-v0.1.md) describe the implementation.

The existing adaptive Research Agent can choose a free, authorized local knowledge
retrieval action, inspect current original sources, reconcile qualified prior
understanding and propose selective updates in its existing research output.
Neither a new agent nor a required knowledge stage/model call was introduced.
Consumed knowledge context is bound for independent review even when no finding is
promoted. Exact accepted CanonicalIntent meaning and Agent #1 remain unchanged.

One narrative revision model covers independently evolving knowledge, entity identity,
relationships/hypotheses, continuing situations, developments and change assessments.
It retains uncertainty, applicability, exact-version links, source attribution and
distinct effective/planned, published/corrected, observed and recorded times.
Application-allocated opaque identities prevent semantic names from surviving in
permanent replay barriers after source-governed content is removed.

PostgreSQL supplies bounded text, identity, kind, relationship, temporal, freshness
and historical retrieval. Latest-version barriers prevent withdrawal from exposing
an old interpretation as current. Independently reviewed batches commit atomically
with research completion. Exact-version conflicts preserve evaluated research,
record CONFLICT, and commit no subset of the knowledge updates. Identical replay
does not create duplicate revisions or repeat completed paid operations.

Initial reuse is restricted to the authenticated owner/tenant, across authorized
investigations and supported product contexts. Public source citations do not grant
global publication rights. Each source tracking resource receives context-read and
current rights checks. Organization-private ingestion and cross-user/global WLD-09
sharing are denied/deferred; no organization membership or broader authority is
inferred. Knowledge and User Understanding remain separate.

Immutable dependencies fence all consumed context, not just the last retrieved
window. Source withdrawal or expiry blocks dependent reads and execution; the
existing lifecycle worker removes source-bearing World revisions, derived research,
Runtime copies and affected final snapshots. Earliest contributing retention wins.
Financial identities, reservations and replay barriers remain separate. Cleanup
uses the existing lifecycle role and policy; migration 0022 is append-only and has
not been applied to DEV or personal data.

The research API/UI and Workbench expose qualified changes, previous/current
understanding, uncertainty, applicability, time, citations and reconciliation status.
Ordinary product views use readable labels; authorized diagnostics expose exact
proposal, context and relationship lineage. The final composer can consume change
context under stronger independent fidelity while retaining current evidence and
immutable briefing-history controls. Recurrence, schedules and communication
obligations remain application-controlled.

## Demonstrations and checks

All model/source/IAM values used in these tests are explicitly synthetic. These
results establish control paths, not real-model semantic quality or real-IAM UAT.

| Check | Revision/scope | Result |
| --- | --- | --- |
| `.venv-ci/Scripts/python.exe scripts/verify.py fast` | Final production revision `92de959` | Ruff lint/format, mypy on 190 source files, **1,069 Python tests**, Development corpus inspection, **126 frontend tests**, TypeScript/Vite build passed; explicitly captured child exit **0** |
| `scripts/test-local-dev.ps1 -WorldKnowledge -TestDatabase pii_cluster3_tests_92de959` | Fresh disposable PostgreSQL/Dapr; production source frozen at `92de959` throughout | **70 tests passed** in 365.74 seconds; explicit integration child exit **0** |
| Added context-only/inconclusive PostgreSQL case | `92de959`; included in the 70 above | Also passed independently in 8.00 seconds; no current observations, no promotion, preserved prior knowledge and idempotent completion |
| Ruff lint/format and mypy | `92de959` | Passed after the final negative-case correction |
| `npm.cmd run test:browser` | UI at `0668172`; unchanged thereafter | **22 passed, 3 environment-gated tests skipped**; includes new 360/1440px correction, citation, reauthentication and withdrawal journeys |
| `python -m pib.evaluation.world inspect` | Final corpus bytes | **12 cases / 35 occurrences**, digest `5c92f590f7b7978fdc2a4dbce769763ee3371a5ba186607a4e7d9debecdd6a6e`; semantic evaluation NOT_RUN; zero provider calls |
| Clean detached checkout, explicit source import path | `f130884` | **41 World/privacy/corpus tests passed** using only tracked source and the existing Python 3.11 environment |
| `python -m build` | Final production revision `92de959` | Isolated sdist/wheel build passed; explicitly captured build child exit **0** |
| `python scripts/check_onboarding_readiness.py` and `git diff --check` | Final tracked working tree | Repository link/pattern and whitespace checks passed: 4,114 tracked paths, 931 relative links |

The focused PostgreSQL/Dapr profile exercises real storage and shared Runtime,
current-source inspection, separate research review, world commitment, composition,
brief fidelity and HTTP product/Workbench reads. It includes a second investigation
that retrieves the first interpretation, preserves the previous state, records a
qualified repeated/no-change result and publishes a second immutable brief.
Automatic recurring fixtures exercise the same knowledge-aware path with Cluster 2
history, pause/resume and planning-Runtime retention. Concurrency tests demonstrate
one winner for competing exact-version batches, safe replay and no partial updates.
Rights/removal/expiry tests verify dependent knowledge and research cleanup.

The three browser skips are the existing dedicated real-HTTP consent, research and
final-brief browser fixtures, whose localhost-server prerequisites were not enabled.
Two full-suite Runtime failure injections require an independently disposable
PostgreSQL container and an explicitly owned sidecar process; they were skipped.
No fault injection was performed against the shared DEV PostgreSQL container.
A clean tracked-source smoke test is not a complete new-developer IAM/Docker setup
demonstration. That broader fresh-clone/onboarding journey remains unrun.

## Preserved failures and verification limits

Original failures are retained in local verification receipts and this history;
they are not retroactively labeled successful:

- The first developing PostgreSQL/Dapr candidate produced **344 passed, 9 failed,
  2 skipped**. Failures exposed the lifecycle role's missing dependent-revocation
  insert privilege, incomplete synthetic review-history setup, and as-of revision
  handling. Corrections preserve the original retention, version and review gates.
- A later evolving-tree broad run produced **354 passed, 2 failed, 2 skipped**.
  The new world-aware manual journey failed and the new recurring journey timed out.
  Source was still evolving during that run, so it is not stable-revision acceptance
  evidence and its exact causal attribution is incomplete. The subsequent stable
  focused runs, including the final 70-test run, exercise both paths successfully.
  The complete broad suite was not rerun at the final production revision; this is
  not a full green CI claim.
- Windows text editing temporarily corrupted an existing diagnostic truncation
  marker, causing **2 failures / 1,061 passes** in a FAST attempt. Original Unicode
  and canonical line endings were restored; the 2,000-character bound was preserved.
  Later full FAST runs passed, including the final production revision `92de959`.
- Initial browser refresh assertions omitted the application's existing
  reauthentication step. Both viewport failures were retained and corrected in the
  fixture; product authentication behavior was preserved. Final browser regression
  passed as recorded above.
- `build --no-isolation` found pre-existing local setuptools 65.5.0 below the
  repository's declared minimum 77. The normal isolated build succeeded with the
  declared build dependency; project dependency requirements were not changed.
- Successful payloads initially appeared with nonzero outer PowerShell capture
  status because redirected native stderr becomes a nonterminating ErrorRecord.
  A minimal reproduction confirmed that a child returning zero could yield outer
  status one with that capture pattern. Verification now explicitly records and
  returns the child's exit code; FAST and integration both returned zero. The local
  helper also explicitly exits zero after successful tests, so best-effort cleanup
  of an already auto-removed runner cannot leave ambiguous status. Startup/test
  exceptions still propagate. Original capture receipts remain retained.
- Final edge-case inspection exposed a source-permit requirement incorrectly applied
  to an empty promotion batch. `92de959` keeps all current-evidence requirements for
  actual updates and allows truthful context-only inconclusive completion; the added
  real-PostgreSQL regression passed. The earlier 69-test regression was not relabeled
  as having included this subsequently added case; the final frozen-source 70-test
  run explicitly includes it.

Local raw logs are under `local-dev-private/cluster3-verification/`, outside Git.
Disposable test databases are retained for diagnosis; the helper stops its own
runner and sidecar. No DEV database, historic evidence, credential cache or real
financial ledger was reset, reconstructed or deleted.

## Semantic evaluation, spending and acceptance

No paid model, hosted search/source-provider call, provider reconnaissance, hosted
CI or real-IAM research execution occurred. **New external expenditure: USD 0;
new unresolved provider exposure: USD 0.** Fixture usage values are synthetic
accounting tests, not actual charges. Previous budgets/reservations remain untouched.

Research Agent/prompt v0.5, decision v0.4, publication v0.2, World contracts/tool v0.1,
independent world review v0.3, world-aware composition prompt v0.2 and brief fidelity
v0.4 have repository validation. Exact provider acceptance remains unproven. Legacy
no-knowledge review/composition criteria remain unchanged. No production compatibility
or semantic promotion follows from schema validity.

The new [Development corpus and rubric](../../evals/world/rubric-v0.1.md) cover A–L:
evolving situations, scientific scope, corrections, historical discovery, common
origin, disambiguation, relationship hypotheses, no-change/indeterminate outcomes,
post-publication correction, information boundaries, withdrawal and concurrency.
False merges, unauthorized reuse, fabricated evidence, material temporal error and
unsupported world change remain hard failures. No real-model pass, history-only
efficiency improvement, Validation result, Holdout promotion or human acceptance is
claimed. The [bounded paid proposal](cluster3-paid-evaluation-proposal-v0.1.md) is
prepared for a separate owner decision before any external dispatch.

Known limits: lexical retrieval recall and cost/latency benefits are unmeasured;
semantic reconciliation/deduplication/identity precision still depend on independently
evaluated model reasoning. Separate concurrently established identities may remain
temporary duplicates rather than being falsely merged. Context is capped at 12
revisions / 50,000 bytes and 100 flattened source runs. Reuse guides investigation while
existing publication still requires current inspected evidence. Conservative
transitive retention can require independently re-establishing knowledge under a
new identity after old material expires; forbidden content is never resurrected.
Global sharing, organization-private ingestion, backup erasure, external rights
notification delivery, scale/fanout stress and production resilience are not proven.
The accepted Cluster 2 hosted 180-second timeout remains an open baseline concern;
these local results do not establish that it is resolved.

[Security preparation](cluster3-security-review-v0.1.md) records the controls and
required reviews. No independent human security/cross-boundary review has occurred.

**Recommendation:** proceed with code/cross-boundary review and bounded evaluation
approval. Owner functional acceptance should wait for approved exact-schema probes,
longitudinal semantic evidence, the remaining product/IAM acceptance journey and
explicit owner review. Keep all WLD workbook acceptance statuses unchanged.
