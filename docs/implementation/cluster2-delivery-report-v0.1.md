# Cluster 2 implementation and local verification

Recorded: 15 October 2026 (IST).
Status: unmerged development candidate; owner functional/semantic acceptance pending.

Repository: `suyog19/personalized-information-brief`. Target: `sj-integrated`.
Branch: `feat/cluster2-recurring-fulfilment`, based on
`d28b3ef9a0e48f419a72c153ade2a42f7b1f2aec`.

Implementation revisions: `45f5bb9` (integrated capability), `2a8d684` (Windows
timezone data), `8a3a7bc` (admitted assessment output limits), `3bd2235` (definer
trigger target fences), `8d9ec80` (fresh-install frontend test typing), and
`7b76ee0` (rights-checked brief links independent of the first Inbox page).
Backend source/migrations/tests are identical between `3bd2235` and `8d9ec80`;
the broad backend run uses the frozen `3bd2235` backend tree. The final read-link
delta is covered by 23 passing integration tests. Documentation-only follow-up
does not change these implementation artifacts.

## Implemented capability

The [initial assessment](cluster2-recurring-fulfilment-v0.1.md) answers all seven
architecture questions before implementation. The
[execution contract](../contracts/recurring-fulfilment-v0.1.md) records lifecycle,
authority, cadence/recovery, history, privacy and cost decisions.

| Capability | Implementation evidence | Acceptance qualification |
| --- | --- | --- |
| INT-06 | Monitoring lifecycle service, exact-token controls, expiry/edit/removal fences | Local control-path evidence; no owner acceptance fabricated |
| INT-07 | Versioned semantic fulfilment skill plus actual operating/IAM/rights checks | Real-model feasibility/fidelity pending |
| FUL-01 | Persistent plan references/fingerprints, executable projection, version/reassessment generation | Broad strategy does not dictate investigation steps |
| FUL-03 | ASGI background reconciliation and existing Research Runtime dispatch | Automatic two-occurrence synthetic publication verified |
| FUL-05 | Stable occurrence identity, terminal guards, bounded acknowledgement recovery and missed history | Older missed occurrences never launch an expensive backlog |
| FUL-06 | Bounded authorized history, typed finding uncertainty, evidence/time/licence attribution, earlier briefs | History cannot satisfy current evidence closure |
| FUL-07 | Existing research/evaluation/composition/publication path reused | No parallel research or briefing implementation |
| FUL-08 | Durable occurrence/transition history, paged product history, Workbench associations/accounting | Content remains under its existing retention/read policy |

The workbook remains unchanged. No capability is promoted to Complete before
functional acceptance. Agent #1, canonical semantic contracts, evaluator rubric,
frozen evaluation partitions and existing publication/fidelity authority are unchanged.

## Functional checks

| Requested acceptance | Unpaid evidence |
| --- | --- |
| 1–3: activation, faithful assessment boundary, automatic recurrence | Background Runtime test starts from an exact accepted recurring fixture, uses a bounded semantic assessment, then publishes without a manual research command; paid semantic fidelity remains unverified |
| 4–5: identity/history and duplicate protection | Concurrent PostgreSQL ticks share one occurrence; retained research/Runtime identities precede dispatch; call-ledger checks detect duplicate model/tool operations |
| 6–7: history supplied without current-evidence promotion | Second investigation receives prior context; current-proposal citation closure rejects historical-only observations; owner/rights/edit tests retain permitted brief history |
| 8: existing Cluster 1 publication | Both scheduled results pass existing independent review and final composition/fidelity persistence; real-HTTP on-demand/history browser regressions also pass with synthetic adapters |
| 9–10: lifecycle and missed recovery | Pause/resume/complete/reactivate controls, expiry, edits/removal, tenant isolation, immutable terminal decisions; 800-hour expired recovery is split into bounded scans with no dispatch |
| 11–12: product and administration | Mobile/desktop monitoring controls and brief links, paged history, Workbench plan/lifecycle/occurrence/run/accounting views; normal HTTP/PG/Dapr browser journeys |
| 13: regression preservation | Python/frontend regression, PostgreSQL/Dapr suites, migration compatibility, on-demand identity separation and existing final-brief browser history |

## Verification receipts

All application checks use Python 3.11. Docker fixtures have separate PostgreSQL
databases/Dapr namespaces, no DEV data/credential volumes, no model/search keys
and only synthetic identity/model/source adapters. Real IAM and semantics are not
established by these tests. No sealed Holdout inspection or tuning was performed.

| Check | Result |
| --- | --- |
| `python scripts/verify.py fast --part python` | Ruff, format, mypy; 1,027 unit/evaluation tests passed; Development corpus inspection: 34 scenarios |
| `npm test` | 120 passed, including monitoring and Workbench cases |
| `npm run build` | Passed in the main and short fresh checkout after `npm ci` |
| Full PostgreSQL/Dapr integration/runtime run | Frozen backend tree: 328 passed, 2 FULL-only skips (617.63 seconds) |
| Focused storage/history/migration/financial/publication/recurrence run | 54 passed |
| Latest lifecycle/history/security tests on a fresh migration | 10 passed, including three unprivileged temporary-table attachment rejections |
| Final read-link delta: recurrence/history/final-brief integration | 23 passed (19.16 seconds), including older occurrence links and rights revocation |
| Browser regression with consent fixture | 21 passed; two opt-in research fixtures run separately |
| Real HTTP/Dapr research browser | 1 passed with its supported/no-composer fixture |
| Real HTTP/Dapr final-brief history browser | 1 passed with its partial/composition fixture; includes multiple briefs, relogin, edit and Workbench |
| Clean short checkout | Short checkout succeeded; readiness scanner and isolated sdist/wheel build passed; fresh `npm ci`, 120 frontend tests and TypeScript/Vite build passed |
| Windows timezone fallback | Pinned tzdata 2026.5 verified with system TZPATH disabled |
| Linux runtime timezone availability | Asia/Kolkata and America/New_York resolve in the isolated Python 3.11 runtime image |

Representative exact commands (Python is the 3.11 venv or the 3.11 Docker runner):

```text
python scripts/verify.py fast --part python
python -m pytest tests/integration tests/runtime -q -p no:cacheprovider --tb=short --durations=10
python -m pytest tests/integration/test_recurring_fulfilment.py tests/integration/test_research_history_context.py -q
npm test -- --reporter=dot
npm run build
npm run test:browser
npm run test:browser -- research-local.spec.ts
npm run test:browser -- final-brief-local.spec.ts
python -m build
python scripts/check_onboarding_readiness.py
```

The browser runs explicitly enable the appropriate synthetic localhost fixtures.
Their modes differ: research uses supported/no-composer; final history uses
partial/composition. Consent fixtures use fresh synthetic owner identities.
Private/local console receipts remain under ignored `.git/cluster2-*.log`; no
private output, session material, real ledger or licensed passage is committed.

## Retained failures and their disposition

- Development checks caught a core-to-Runtime import, a planning-event field
  mismatch and fixture contract gaps. These were corrected without changing
  canonical meaning, evaluator answers or Agent #1.
- A broad run timed out just before a brief appeared. The scheduler was cycling
  through 106 one-shot records alongside one recurring record. Candidate filtering
  and immediate cursor wrap fix that generic delay; the automatic fixture uses
  configurable one-second polling while accepted cadence remains one hour.
- Windows default text encoding damaged some edited labels. Files were repaired
  as UTF-8 and labels/regression checks rerun. Unrelated atlas evidence was excluded.
- Optional browser runs initially used incompatible fixture modes; the original
  failure logs remain. Dedicated matching fixtures pass. An immediate post-restart
  browser attempt received an empty response before fixture readiness; the
  readiness-checked retry passes. No product assertion was weakened.
- Fresh npm installation found an unsupported Testing Library query option in a
  new test. It was corrected rather than suppressing TypeScript checking.
- Local `--no-isolation` packaging failed because the existing venv has setuptools
  65.5.0 while the project requires >=77. Standard isolated packaging succeeds
  without upgrading that environment.
- A long nested Windows checkout exceeded limits on existing atlas filenames.
  A shorter sibling checkout succeeds. Both main and fresh checkout show the
  pre-existing Microsoft atlas line-ending anomaly; it is outside this change.

Automatic approval review rejected recursive deletion of the failed temporary
checkout under `.git` with “blocked by policy.” That directory is retained;
no deletion workaround or Git-history remediation was attempted.

## Costs, limits and approval boundary

Actual paid model/search/source spend: USD 0. No real provider calls, live budget
reserve release or programme installation, DEV migration, IAM grant, hosted CI,
push, production deployment or merge was performed. Existing real ledgers and
the unrelated `research-poc/search-provider-atlas/microsoft/integrity.json`
working change remain untouched. Synthetic failed-operation records are not
real charges and are not represented as semantic quality evidence.

Supported recurrence: elapsed intervals >=60 minutes and explicit-timezone
daily/weekly calendars, with documented gap/fold policy. Monthly calendars,
mandatory backlogs, event triggers, external delivery and excluded Cluster 3+
capabilities stay unsupported. The development process must run for investigation;
downtime recovers only the latest eligible occurrence. History selection is bounded
to three recent completed investigations and twenty findings/24 KB per record.

The two FULL-only tests needing an explicitly owned PostgreSQL container and
sidecar process (A12/A13) remain unrun. Fresh-machine IAM/bootstrap, paid provider
schema acceptance, semantic reliability and owner functional acceptance remain
separate gates. Cross-boundary human review and latest-head hosted Foundation are
required; the Cluster 1 review exception is not reused.

Prepare one PR using the [local draft](cluster2-pr-draft-v0.1.md), targeting
`sj-integrated`. Stop before pushing. Estimated hosted usage: 14–18 rounded
runner-minutes, proposed ceiling 35 for one ready-PR verification attempt including
onboarding. Local Docker timing is not a hosted runtime guarantee; configured
integration timeouts must be watched. No FULL dispatch or automatic reruns.

Real-model evaluation is a separate [USD 5 proposal](cluster2-semantic-evaluation-proposal-v0.1.md),
with USD 4.20 execution caps and USD 0.80 held contingency. Actual prices/source
rights and provider-schema acceptance must be bound before approval/execution.
No such approval has been granted.
