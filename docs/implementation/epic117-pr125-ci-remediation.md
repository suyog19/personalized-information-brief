# PR #125 focused local CI remediation - 24 October 2026

Local-only correction of the first hosted cycle for Epic #117. Published base of
this correction is `dafedb3ed6053c100e7a9b421e744ddba690fa84` on
`feat/epic117-admin-capability-controls`. The exact final local revision is the
commit containing this report, supplied in the owner handoff. PR #125 remains open
and unmerged at the published revision. This report grants no publication,
spending, merge, functional or semantic acceptance authority.

## Failure reconciliation

The [53-case manifest](evidence/epic117-pr125-ci-remediation-v0.1.json) lists every
exact hosted failed node, root cause, correction files and verification selector.
The full baseline command used the existing `.venv/Scripts/python.exe` (3.11.9):
`python -m pytest tests/unit tests/evaluation`. It reproduced all 53 failed nodes:
**2,838 passed, 53 failed, 51 skipped, 10 warnings, 98.53 seconds** on Windows.
Hosted Linux had 2,879 passed / 53 failed / 10 skipped. Platform-specific skips
explain the 41-pass difference; neither outcome is silently substituted for the other.

| Cases | Root cause and focused correction |
|---|---|
| 41 quality/cohort/RES-05 | Twelve stale current whole-file references across four Epic-modified files invalidated the registry and dependent execution/coverage assertions. Manually reconcile those references and reproduce current static coverage only. |
| 2 Attention quarantine | Untyped Start/Runtime doubles lack `versions` / `agent_run_id`; unconstrained completion mock is truthy and chooses recovery instead of unfinished admission. Reuse valid typed envelopes and explicit unfinished sessions; require quarantine before any model/program-ready/finish with Admin OFF and ON. |
| 7 research reconciliation | World double lacks `revalidate_for_use`; intended World synthesis also lacks explicit Admin ON and its historical component version. Supply the existing policy fixture and the current service interface. Added disabled/revoked-use tests must stop before model dispatch. |
| 2 provider composition | Mocked operator controls do not replace the newly composed Admin settings reader. Inject existing synthetic `StaticCapabilities` with all flags OFF; existing source grants and provider/key/rights/tariff/source veto assertions remain required. Production PostgreSQL authorization is unchanged. |
| 1 World admission | Default Admin OFF correctly suppresses continuity retrieval. Test both OFF (no retrieval/context/model) and ON (bound context, synthesis and independent review). No automatic enablement. |

No production Python, migration, workflow, domain contract, dependency or provider
configuration changed. No finding required redesign or relaxing an execution guard.
The fixtures exercise historical Runtime component-version fallback without changing
production version selection. The complete suite retains historical compatibility,
privacy, financial, source revalidation and authorization assertions.

## Current mapping versus historical evidence

[Versioned registry reconciliation](../quality/epic117-registry-reconciliation-v0.1.json)
records all twelve old/new digests: BRF-06-B01 through B04, MAP-006/007/014,
MAP-008/015, MAP-RES05-CP1-012 through 014. These pin the Attention architecture,
Attention unit/integration modules and research-source-tool unit module.
Their mapped selectors and assertions were inspected. No schema, selector,
purpose, role, edge, expectation, prohibition, approval or acceptance state changed.

Only current static coverage reports were regenerated; their changed value is the
registry input digest. The receipt pins seven historical artifacts unchanged from
the published commit, including original RES-05 execution/cases/specification and
Attention evidence. Original registry bytes are preserved in that Git revision;
historical execution hashes/results remain original. Validation remains effective:
zero registry errors, all **33 existing warnings** retained, 78-capability denominator,
20 behaviors and 37 mappings unchanged, and zero current-registry executions/passes.
Historical receipts do not become executions against the reconciled mapping.

## Immutable evidence formatting disposition

`evidence/epic117-admin-controls-20261024/global-source-verification.json` is the
original first-checkpoint artifact introduced by
`df766eaf96ac1e147594258b73dc88b5fe1b8fcc`, blob
`f7d69dcefa0f9ac392a9cfd56ffc4251f90648b5`. Its 5,794 original bytes are identical
in the originating commit, published commit and corrected worktree:

`SHA-256 819d6f5927e2e84bd123ffa25e514a6d00de4a5a9f3762e81288138c496bf9a2`

All 64 diagnostics are CRLF line endings; there are no actual spaces/tabs before
them. The established `.gitattributes` exact-path `-text` / `cr-at-eol` treatment
now recognizes those endings and retains trailing-space/space-before-tab checks.
The existing onboarding raw snapshot facility pins the exact bytes and records
origin provenance. Ten added regression cases cover byte mutation/normalization,
exact path scope, real trailing-space rejection, unrelated CRLF rejection and
continued credential scanning. No evidence bytes, meaning, credential rule or
repository-wide whitespace gate changed. No replacement/normalization or additional
owner disposition is needed for this authorized preferred solution.

## Local verification

Final complete FAST Python rerun: **2,906 passed, 0 failed, 51 skipped,
10 warnings, 121.28 seconds**. All 53 original hosted failed node IDs matched the
local baseline exactly, and all their final verification selectors now pass. The
15 additional cases are 10 evidence-integrity, two extra Attention quarantine,
one World OFF and two World revalidation-denial checks.

Independent agent `independent_review`, which authored none of these corrections,
reviewed the final source, registry reconciliation, original evidence treatment and
53-case manifest. It found **0 Critical / 0 Major** issues; its independent focused
run passed **202 tests**, zero failed/skipped, one existing Dapr warning, 76.00s.
Its three minor report-encoding observations were corrected. This is not human
GitHub approval.

Private raw baseline/final logs and JUnit are retained in the existing
`local-dev-private/epic117-pr125-ci/` evidence directory and are not committed.

- Focused fixture/security checks: **70 passed**, zero failed/skipped, 8.53 seconds;
  includes the new ON/OFF and source/disable revalidation-denial paths.
- Quality/cohort regression suites: **115 passed**, zero failed/skipped, 64.22 seconds.
- Six affected mapped UNIT selectors: **15 passed**, zero failed/skipped, 0.77 seconds.
- Onboarding unit checks: **26 passed**, zero failed/skipped.
- `python -m ruff check .`: PASS.
- `python -m ruff format --check .`: PASS, 1,439 files.
- `python -m mypy --platform linux src`: PASS, 274 source files.
- `python -m pib.evaluation inspect-corpus --partition development`: PASS, 34 scenarios;
  sealed Holdout was not inspected.

The ten warnings are one existing Dapr packaging warning, two Pydantic serializer
warnings and seven `record_property`/JUnit xunit2 warnings from retaining JUnit.
Documentation/onboarding checks and working/staged/base-relative `git diff --check`
also pass; the exact-path CRLF exception is included in that verification.

These selected counts overlap the full suite and must not be added to it. Windows
skips remain explicit: 16 Linux encrypted backend, 16 Linux DEV filesystem,
7 Linux container filesystem, 7 isolated-root UID/GID, and five single Linux/POSIX
ACL/descriptor/store cases. No PostgreSQL/Dapr/browser campaign was rerun: changes
are current metadata, byte-integrity controls and unit fixtures. Original hosted
integration/cohort/browser results remain SKIPPED, not inferred successful.

## Changed-file inventory

The local correction has fourteen paths:

- `.gitattributes`
- `scripts/onboarding-scan-review.json`
- `tests/unit/test_onboarding_readiness.py`
- `tests/unit/test_cluster4_development_admission.py`
- `tests/unit/test_provider_authority.py`
- `tests/unit/test_research_reconciliation_revision.py`
- `tests/unit/test_world_relationship_readiness.py`
- `docs/quality/README.md`
- `docs/quality/registry-v0.1.json`
- `docs/quality/reports/coverage-v0.1.json`
- `docs/quality/reports/coverage-v0.1.md`
- `docs/quality/epic117-registry-reconciliation-v0.1.json`
- `docs/implementation/epic117-pr125-ci-remediation.md`
- `docs/implementation/evidence/epic117-pr125-ci-remediation-v0.1.json`

## Readiness and execution limits

Experimental Attention remains quarantined; Feedback & Adaptation effectiveness
remains unproven. Admin switches grant no exception to privacy, consent, IAM,
source safety, independent evaluation or funding. No full functional/semantic,
live IAM/provider or production acceptance is claimed. Independent agent review
is not human GitHub approval in the five review lanes.

Owner DEV resources were untouched. No Docker/DEV database/owner configuration
was started, stopped or changed. No push, PR update/comment, hosted workflow/rerun,
merge, paid provider/model call or semantic experiment occurred. The pre-existing
unstaged Microsoft atlas `integrity.json` line-ending modification remains excluded.

One subsequent standard ready-PR cycle is estimated at **40-48 rounded Linux
runner-minutes**, or **USD 0.32-0.37** including a conservative USD 0.08
artifact/storage allowance at the verified [USD 0.006/minute planning rate](https://docs.github.com/en/billing/reference/actions-runner-pricing). The
prior approved 70-minute / USD 0.50 ceiling is a useful planning maximum, not
renewed authorization. The shortened failed first cycle's six minutes do not
predict a successful full integration cycle. A subsequent exact-head publication
and hosted cycle require separate owner authorization; no automatic reruns.
