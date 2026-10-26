# PR #128: focused hosted-check remediation ? 26 October 2026

This follow-up resolves the demonstrated hosted-check failures on the existing
`chore/capstone-main-integration-20261026` branch. Review base:
`b6a3d39cfd334abc58055e4562b87f1ecaf4df08`; target `origin/main`:
`a601bca27e0b8fe2573677897dff7ee8c74dd007`.
It supplements the [integration report](capstone-integration-20261026.md).

## Root causes and bounded corrections

1. **Stale review-count assertion.** The `veto` fixture now returns an independent
   `REJECT` with a material `authorization` issue. Authorization is outside the
   repairable issue set. The retained local trace records correction admission
   `ISSUE_CLASS_OR_CONTINUITY` and publication `WITHHELD`. A second review would be
   inappropriate. The test now requires one evaluation, the actual authorization
   category from the structured review event, and explicit correction refusal.
   The existing absence-of-briefing and publication-withheld assertions remain.

2. **AI and Cricket fixture state contamination.** The preceding final-brief
   module leaves shared TEST capability state with composition ON, Attention and
   World Knowledge OFF. Research-only domain witnesses previously configured no
   capability state. Their platform specialization path therefore inherited an
   enabled Composer. After two searches and the first inspection, four model calls
   had been consumed. The 16-call fixture reserved twelve more: eight finishing
   calls (synthesis/review, optional research correction, and two Composer/Fidelity
   attempts), plus four specialization selection calls. Thus `remaining_actions`
   became zero and deterministic finishing bypassed another scripted decision.
   Only one source had been inspected. Steps (4/16), tools (3/12), tokens and
   financial limits were not exhausted; this was model-call finishing headroom.

   Fresh TEST state produces both observations. Explicitly seeding composition ON
   reproduces both hosted failures. The scripted domain model still requests the
   second inspection when given action allowance; the retained-source assertions
   are valid. This is an implicit TEST profile exposed by the enlarged finishing
   allowance, not evidence that two-source research should be weakened.

   `domain_journey` now explicitly configures its research-only or final-flow
   profile before admission. Prior composition OFF/ON is parameterized for all
   three platform-policy variants. Both observation and citation-count assertions
   remain unchanged. The existing final-flow fixture retains its existing
   40-model-call/30-step limits and enabled composition/Attention/recurrence.
   No production control, request ceiling or financial programme changes.

3. **Windows checkout preparation.** The existing Microsoft workflow checked out
   long retained evidence paths before enabling Git long paths. The passing Atlas
   workflow already sets `core.longpaths=true` before checkout. The Microsoft
   workflow now uses the identical Windows-only preparation. Evidence names,
   bytes, manifests, triggers and permissions remain unchanged.

## Files and independent review

- `.github/workflows/microsoft-poc-checks.yml`: three-line pre-checkout preparation.
- `tests/runtime/test_integrated_research_workflow.py`: correct authorization veto
  review count and assert actual correction refusal.
- `tests/runtime/test_res_module_workflow.py`: explicit profile and prior-state
  regression parameterization.
- This report: root causes, executable verification and remaining authorization.

Independent review found one Major assertion error during development: the
user-facing evaluation issue projection omits `category`. It was corrected to use
the retained `evaluation.completed` event rather than changing production output.
Re-review found no remaining Critical/Major issue. Reviewed test/workflow SHA256s:

| File | SHA256 |
| --- | --- |
| Integrated workflow test | `d21a36ec3e234dba270e52961cc2460d06b0753c01dd38083d229aab75f16720` |
| Domain workflow test | `fbc1ef518fc2f48571cd6be010dd31c43da37ceaa9aa795df0ef3e1e199c1df1` |
| Microsoft workflow | `446014ddc7c02915415673af2dfc32c2cf3fc3013ae175e1bb95cea60e93d418` |

No `src`, configuration, migrations, schemas, Agent #1, evidence, source rights,
independent reviews, publication vetoes or financial controls were modified.
The independent reviewer checked Ruff/format and all fourteen domain cases collect.

## Local verification

All runtime checks use Python 3.11 and real Dapr/PostgreSQL in a task-owned,
externally network-isolated TEST project. They use scripted model responses and
synthetic financial records. No DEV resources, provider calls or hosted checks.
Raw receipts remain in the existing private local evidence directory under
`pr128-remediation-20261026`; failed intermediate evidence is retained.

Before changes:

- Exact veto/AI/Cricket selectors on fresh TEST state: **1 FAIL, 2 PASS**, 91.84 s.
- Exact AI/Cricket selectors after composition ON seed: **2 FAIL**, 68.53 s.
- Windows private checkout of the original revision: `core.longpaths=false`
  **FAIL**, filename too long; `core.longpaths=true` **PASS**. Retained Microsoft
  manifest and failing Google source-capture SHA256s match the original checkout.

After corrections:

| Check | Actual result |
| --- | --- |
| Domain module, including prior-state OFF/ON and full AI/Cricket publication | **14 PASS** |
| Research correction, persistent veto, rights recovery, repeated overlap native neighbours | **4 PASS** |
| Partial/inconclusive/authorization-veto native review cases, final assertion | **3 PASS**, 54.74 s |
| Resource/diagnostic/Composer recovery integration and bounded-correction unit checks | **18 PASS**, 12.14 s |
| Microsoft offline basket, Python 3.11 native Windows | **88 PASS**, contracts and all five planning scripts PASS |
| Microsoft offline basket, Python 3.11 network-disabled Linux | **88 PASS**, contracts and all five planning scripts PASS |
| Ruff / formatting | **PASS** for changed tests and Microsoft basket |
| Mypy, Python 3.11 | **278 application files PASS**, **17 Microsoft files PASS** |
| Windows checkout with long paths enabled; retained file digest comparisons | **PASS** |
| Diff whitespace check | **PASS** |
| Onboarding integrity | **PASS**, 4,859 tracked paths / 1,866 relative links before adding this report |

There are no skips in the selected corrected runtime/resource cases. Fourteen
domain cases and four native correction/rights neighbours passed in the initial
488.48 s combined run. That run also passed partial/inconclusive and failed the
superseded category assertion: pytest had imported it before the independent
review correction. The final three-case run above reloaded the corrected source
and passed. All **21 distinct selected native scenarios** have passing evidence;
the superseded failure receipt is retained rather than silently relabelled.

An initial shell launch stopped on CRLF before running tests; the private Linux
launcher was corrected to LF. Host-default Python 3.14 type-check attempts lacked
runtime dependencies. The configured `.venv-ci` Python 3.11 type check above passed.
These were local harness issues, not suppressed product test failures. No source
files changed after the independently reviewed hashes above were verified.

Full runtime, frontend and manual browser acceptance are not claimed by this
focused rerun. The new hosted cycle must validate the final PR head.

Receipt SHA256s (original XMLs retained locally):

| Receipt | SHA256 |
| --- | --- |
| `baseline.xml` | `b21fb236efd414e01c6a4e35dcfc4c9c0696f36c61261a699dba6a0815a03ac8` |
| `contaminated.xml` | `2726a561a80e70ea1cbe09133cf06471fc85d931924026ba69abec1d8ef640e1` |
| `verified.xml` | `93aaa64d29fff2f9de22cbfe761345e6956ba5bf7ba65ed3b7c5a8d50b2c3c38` |
| `final-review.xml` | `18171c39119ddf6fed80eb3d76927833fbbaa6eba1e33b67aaeab38125254555` |
| `resources.xml` | `b09cd2b06d830e2ab5d8bec355789e68d201fc69875af52a687a408803a47858` |

Commands for the runtime coverage:

```text
python -m pytest tests/runtime/test_res_module_workflow.py
python -m pytest tests/runtime/test_integrated_research_workflow.py::test_api_research_qualified_and_material_review_veto
python -m pytest tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[correction] tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[correction-persistent] tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[attention-rights] tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[attention-rights-repeat]
python -m pytest tests/integration/test_bounded_correction_resources.py tests/integration/test_research_diagnostic_resources.py tests/integration/test_composer_rights_recovery.py tests/unit/test_bounded_research_correction.py
```

The complete unit/evaluation, frontend and other runtime suites were not repeated:
this patch changes only fixture setup/assertions and checkout preparation. Prior
passing evidence remains in the integration report and hosted cycle at the base.
A new latest-head hosted Foundation gate is still mandatory.

## Publication proposal and limitations

Stop before push. A single separately authorized push to the existing PR will
select Foundation Python/web/integration (not FULL), onboarding, Atlas on Windows
and Linux, and Microsoft offline on Windows and Linux. Scope is evaluated against
the whole PR, so passing workflows can run again. The first hosted cycle's gross
compute estimate was USD 0.32; actual invoice access was unavailable. Propose a
fresh **USD 15 maximum for one cycle**, no reruns. The unchanged configured timeout
compute envelope is about USD 12.252, leaving margin for overhead. Monitor the
cycle and cancel owned runs if needed to stay below the separately approved cap.
No existing approval is interpreted as permission to start this cycle.

The known Attention past-`reconsider_at` timestamp limitation remains unchanged.
Deterministic fixture success is not semantic acceptance. Owner live browser
acceptance remains outstanding. No deployment, DEV/database/credential/funding
changes, merge, direct `main` update or Brief Fulfilment Supervisor work.
