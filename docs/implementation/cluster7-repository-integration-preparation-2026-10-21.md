# Cluster 7 repository integration preparation

21 October 2026. Owner-authorized PR preparation for
[`feat/cluster7-discovery-reuse` into `sj-integrated`](https://github.com/suyog19/personalized-information-brief/pull/111).
Owner-approved development closure:
`ae92d0afe4f35fdeaaf90a2e84a2a5e8b24fcc28`.
This record adds integration hygiene and preserves the original failed CI outcome;
it does not amend capability acceptance or authorize merge.

## Branch, diff and preservation

Fetched target `sj-integrated@b6da4dd7cc49680a8b02c192d76d120f49d8cab9` was an
ancestor of the approved closure, with zero missing target commits and 57 feature
commits. The initial PR head `ddc56ab68eb7aca84f50c0bf973029a0254d2aeb` adds only
the scoped `.gitattributes` rule below; it was pushed without force. The initial
remote PR's 164 changed filenames exactly matched the intended local diff. GitHub
reported mergeable, with no integration conflict. The complete diff includes the
accepted shared Research/specialization contracts and IAM receipt correction,
not merely the final closure documents. No migration, dependency, workflow or
research-poc change is included.

Source Directory default remains OFF. Original controlled A/B report, comparison
JSON, TEST adapter, indexed browser artifacts, workbook, registry, 28 curated records
and historical IAM report retain their exact bytes. Unrelated modified Atlas
`microsoft/integrity.json` and untracked RES-05 review ZIP remain excluded and
unchanged. No historical reservation/ledger was reset or released. The
**USD0.255768 unresolved reservation and unproven IAM incident cause remain separate
and unresolved**. See the [owner closure](cluster7-development-owner-accepted-closure-2026-10-21.md)
and [receipt correction](iam-model-receipt-integrity-v0.1.json).

## Integration findings and bounded corrections

1. Full-PR whitespace preflight flagged all 328 CRLF lines in
   `tests/integration/test_specialization_world_reconciliation.py`. Commit
   `ddc56ab` adds one exact-path `.gitattributes` rule using the existing
   `-text whitespace=trailing-space,space-before-tab,cr-at-eol` pattern. It preserves
   reviewed executable bytes and normal trailing-space checks. No test/source
   normalization, broad whitespace suppression or workflow change.
2. Initial [Foundation run 39566118300](https://github.com/suyog19/personalized-information-brief/actions/runs/39566118300)
   failed FAST Python: **6 failed, 2,513 passed, 2 warnings in 47.60s**. FAST web
   succeeded; [onboarding run 39566117306](https://github.com/suyog19/personalized-information-brief/actions/runs/39566117306)
   passed. Integration and cohort were skipped by their prerequisite gates, so
   neither is claimed as passed for that head. No blind retry was dispatched.
3. Five failures were stale exact active-code-drift assertions in historical study
   tests: three calls through `tests/cluster5_freeze_support.py` and two parametrized
   cases in `tests/unit/test_missing_information_study.py`. The accepted IAM
   diagnostics correction changed `src/pib/adapters/platform_iam/authorization.py`,
   which those studies already hash as execution input. Add that path to the
   existing exact expected drift sets. This does not accept changed code for paid
   dispatch: original manifests, corpus, expected judgments, prices, approval gates
   and hashes remain frozen. Existing refusal-before-IAM/provider tests still pass.
4. The sixth failure was a rollout/rollback fixture that intentionally throws
   `RuntimeError` inside a model call. The accepted receipt guard correctly wraps
   it as `PortError` with `MODEL_EXECUTION_INTERRUPTED` and DISPATCH evidence. The
   test now observes the catalog and asserts its exact identity outside the guarded
   call, expects the public error/phase, then retains the original working-state and
   rollback assertions. Moving the catalog assertion outside prevents the guard
   from hiding a failed test assertion. No production exception/accounting behavior
   changed.

These are test-maintenance corrections for the generic effects of versioned
execution drift and receipt-safe exception wrapping, not frozen-policy changes,
scenario-answer tuning or financial exemptions. No production code, canonical
semantics, Agent #1 behavior or IAM/consent/retention boundary changed after the
owner-approved closure.

## Focused verification and required PR gates

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_cluster5_recovery_study.py tests/unit/test_cluster5_research_recovery.py tests/unit/test_cluster5_study.py tests/unit/test_missing_information_study.py tests/unit/test_research_skill_integration.py tests/unit/test_guarded_model_accounting.py tests/unit/test_platform_iam_recovery.py -q -p no:cacheprovider --tb=short
167 passed in 8.39s
.venv-ci/Scripts/python.exe -m ruff check tests/cluster5_freeze_support.py tests/unit/test_missing_information_study.py tests/unit/test_research_skill_integration.py
All checks passed
.venv-ci/Scripts/python.exe -m ruff format --check tests/cluster5_freeze_support.py tests/unit/test_missing_information_study.py tests/unit/test_research_skill_integration.py
3 files already formatted
```

Onboarding preflight checked 4,660 tracked paths and 1,679 relative Markdown links.
Preservation and registry checks passed: 78 existing capabilities, 11 RES Complete,
registry VALID with zero errors and 33 existing warnings. Full-PR diff whitespace
passes with the scoped CRLF rule. Normal ready-PR routing selects FAST Python/web,
complete INTEGRATION/browser and the eight-user cohort; FULL is not selected or
dispatched. Final latest-head outcomes and exact revised SHA are reported in PR #111.
Initial failed results remain historical and are not relabeled successful.

The prior independent review records cover cross-boundary authorization/publication,
semantic-consumer scoping, privacy context, contradictions and the World witness,
with their original revision/digest limits. Corrected findings and limitations remain
in those records. This integration inspection is the coordinator's review, not a
fresh independent approval of the latest PR. No PR review had been submitted at
initial inspection. Preserve independent/cross-boundary review requirements and
the five review lanes before merge.

Current GitHub target protection read returned “Branch not protected” and no
rulesets. No permission or protection setting was changed; enforce the existing
owner/reviewer/Foundation policy manually. Source Directory remains controlled
TEST only with simulated models/providers/sources/identity; 75.9% recorded input
overhead without measured benefit remains follow-up. No paid model/search calls,
FULL run, new browser experiment or deployment. Pushes are ordinary fast-forward
feature updates; no force push or merge. **Stop for owner merge review.**
