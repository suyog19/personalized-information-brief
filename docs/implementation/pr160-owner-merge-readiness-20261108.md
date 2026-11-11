# PR #160 source-integration readiness — 8 November 2026

This report prepares an owner decision. It authorizes no merge, deployment,
restart, cloud/IAM/DNS change, paid call, financial release or branch deletion.
Historical HOLD/NOT RUN findings remain evidence; later acceptance below only
supersedes the particular behavior actually demonstrated.

## Baseline and consolidated scope

Refreshed GitHub and repository state: main/base
`ca1084764da50f2ca06ab0e30454c2539c716149`, initial PR head
`c92a3feb9f57c3d64da9e23d1bfea0849d672264`, mergeable with no base refresh
needed (0 behind, 63 ahead). Main protection requires an up-to-date branch and
latest-head **Foundation gate**, including for administrators. Human owner merge
authorization for this task remains separate from those technical gates.

Ancestry checks confirm these original heads are all included in #160:

| PR | Included head | Scope |
| --- | --- | --- |
| #155 | `7aadd8af56330ef2ba1eb51d822dba06f20a85fa` | Same-origin persistent Consumer session and Platform authority dependency |
| #156 | `7f100410f6a2eb16246e1b51113ce0854d8d5fde` | Deployment/acceptance planning |
| #157 | `e85a00cdbb84fb83aeabc83fe274561e83092d01` | Public/private edge packaging |
| #158 | `d90f6ed6442bcb488de8269ef68f58608c5f3acc` | Guarded runtime and retained state |
| #159 | `de3cb576f43c8a14c6ef136f08291f5e34216aef` | Non-applied infrastructure templates |

The consolidated delta adds the existing Compose/cloudctl DEV installation,
private Admin/public Consumer edges, refreshable workload role chain and
backend-only metadata policy, retained installation/backup controls, fixed
USD10/USD40 live funding, durable private model reservations, and a versioned
owner-approved token-capacity amendment. Conditional request validators and the
low-cost health probe preserve existing authority/health contracts. It also
contains deterministic fixtures and CI permission/crash-test corrections.
There are no new SQL migrations in this PR; installation evidence is at schema 59.
Existing local DEV paths, Agent #1 semantics, source rights, independent evaluator
authority, immutable financial history and publication vetoes remain in place.
This task adds no production capability or deployment interface.

## Original browser failure and bounded correction

[Failed run 42365715260](https://github.com/suyog19/personalized-information-brief/actions/runs/42365715260)
at c92a3fe passed FAST Python/web, PostgreSQL, recurring and cohort checks; Runtime/
browser failed and Foundation correctly failed. The consumer suite had 43 passes,
one explicit dedicated-fixture skip and the encoding-test failure. Its retained
error context shows Published briefs still **Loading**, not a missing Unicode
character, API error or changed earlier-version behavior.

The encoding fixture stored one intercepted Playwright Route per pathname and
fulfilled just that Route. React StrictMode cancels/replays effects; the component
correctly ignores its obsolete response. A late replacement request could remain
parked after the test released an obsolete request. An independent controlled
reproduction exposed both requests, delayed abort forwarding 100 ms and replacement
interception 500 ms, and reproduced the identical failure with the old fixture.
With the same controlled interleaving, a shared per-endpoint response promise
passed every original assertion. Diagnostic delays exist only in private
reproduction evidence, not committed test logic. The historical CI had tracing
disabled: the defect and identical failure are reproduced, but that run's precise
scheduler interleaving is inferred rather than directly observed.

The only test-code correction makes every matching request await the same
endpoint response gate. The existing loading assertions release the response;
later replacements receive it too. Production components, assertions, timeouts,
CI configuration, retry count and test eligibility are unchanged. No production
UI regression was found. Failure artifact/error context, old FAIL and gated PASS
reproductions are retained under ignored local-dev-private/pr160-readiness-20261108,
not committed as temporary test variants.

## Independent engineering/security review and verification

Fresh-context reviewer `/root/security_integration_review` inspected the complete
consolidated c92a3fe production delta against ca10847, frontend authority handling,
IAM/topology/operators, budget durability/capacity amendment and test-control
changes. Verdict: **Accepted for bounded DEV source integration**, subject to
latest-head required CI and final-delta review. No material source/security blocker
or credential disclosure found. Separate fresh-context Platform dependency and
browser-failure reviewers verified the deployment boundary and reproduction.
These are agent review records, not human GitHub approvals.

Independent existing-image Linux test command (read-only checkout/root, no network,
no live credentials forwarded, disposable tmpfs) from this worktree:

```powershell
docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=64m --env PYTHONDONTWRITEBYTECODE=1 --mount 'type=bind,source=C:/Users/ADMIN/repositories/pib-cloud-integration,target=/workspace,readonly' pib-cloud-verify:integration -q -p no:cacheprovider tests/unit/test_browser_session.py tests/unit/test_cloud_workload_credentials.py tests/unit/test_cloud_live_funding.py tests/unit/test_local_budget_durability.py tests/cloud/test_cloud_state.py tests/cloud/test_iam_proposal.py tests/cloud/test_metadata_policy.py tests/cloud/test_cloud_operator.py
```

Result: **144 passed, zero skips**, 12.33 s. Image follows
tests/cloud/Dockerfile.verify, Python 3.11, USER 0:0 with metadata disabled.
Independent Windows configuration/service/budget command:

```powershell
& 'C:/Users/ADMIN/repositories/pib-cloud-verify-env/Scripts/python.exe' -m pytest -q -p no:cacheprovider tests/unit/test_browser_session.py tests/unit/test_cloud_workload_credentials.py tests/unit/test_cloud_live_funding.py tests/unit/test_research_configuration.py tests/unit/test_research_product_service.py tests/unit/test_local_acceptance_budget.py tests/unit/test_local_budget_durability.py
```

Result: **202 passed, 18 explicit Linux-only skips**, 6.02 s. The Linux command covers
the protection/durability cases skipped on Windows; neither is all-repository
integration evidence. `git diff --check origin/main...HEAD` passed. Existing exact
Platform regression evidence was reused; no repeated paid acceptance or FULL
packaging milestone was needed. Final browser/FAST and hosted results are pinned
to the final head in the PR readiness comment.

Local final-delta Consumer verification (Node24, lock-selected Playwright
Chromium, Windows): `npm test`30/30 pass; `npm run build` TypeScript/Vite pass;
`CI=1 npm run test:browser -- browser-tests/encoding.spec.ts --repeat-each=20 --workers=1`
20/20 pass; `CI=1 npm run test:browser`44 pass, one pre-existing
quote-persisted-e2e dedicated PostgreSQL/Dapr fixture prerequisite skip. This is
not claimed as that dedicated persistence journey. The initial Chrome baseline
also passed20 repetitions, illustrating intermittency; the controlled old FAIL/
new PASS reproduction establishes the defect more directly than repeated passes.
An initial bundled-browser attempt failed before launch because the selected
browser was not installed; the browser prerequisite was then installed normally.
No application assertion was bypassed to address that setup failure.

## Candidate versus deployed evidence

Recorded deployed revision is
`e13e840e7a0c95cafbaef1f6d255a74061b5eafa`. The 7 November backend-only handoff
receipt records APPLIED, manifest verified, all image IDs unchanged, and unchanged
stateful/edge processes and financial/secret/settings witnesses. Business image
code remains the accepted `a72ce8210ba5612a21f084fa5df59462c014cbed` code; e13e840
changes the existing Compose health command. The 8 November retained metadata
again identifies the e13e840 runtime image/release and schema 59.

Deployed e13e840 passed [Foundation run 42363615623](https://github.com/suyog19/personalized-information-brief/actions/runs/42363615623)
and [integrity run 42363615670](https://github.com/suyog19/personalized-information-brief/actions/runs/42363615670).
Only README, status, operations and acceptance documentation changed between
e13e840 and initial head c92a3fe. Those historical passes do not satisfy the
latest-head gate. This task does not redeploy its candidate or claim new live
acceptance from fixture checks.

The complete [7 November acceptance record](../deployment/pib-dev-personal-use-20261107.md)
was read, including its older preparation checkpoints. Retained receipts were
inspected locally without executing them or reading credential/session stores.
Public summaries exclude private account/run exports and provider responses.

| Actual behavior | Evidence/disposition |
| --- | --- |
| Real Consumer/Admin login, OTP, refresh/full browser restart restoration, logout and regular User denial of Admin | Private/shared DEV acceptance receipts; PASS for observed journeys. Admin deliberately uses memory-only authentication. |
| Real OpenAI and Exa, original-source inspection, independent review, published brief open/navigation/reopen | 7 November real supported publication; PASS for that journey, not broad semantic reliability. |
| Cross-owner brief read | Real Admin Consumer denied access to the regular User's brief; PASS. This remains distinct from authorized Admin diagnostic access. |
| Admin monitoring and original request/response inspection | Actual originals displayed COMPLETE; no copy/download. Overall capture remains PARTIAL, not complete. |
| Admin-owned completed research with no publication | Real research completed, independent review withheld the brief; publication veto remained closed. Not counted as a published brief. |
| Later regular User campaign, 8 November | Existing retained final receipt records six fresh runs: two SUPPORTED published brief readbacks, one INCONCLUSIVE publication, two withholdings and one provider-output failure. All seven services healthy at that checkpoint. No campaign was repeated for this task. |

The later campaign's historical task exposure was USD3.375686
(USD3.119960 settled + USD0.255726 held), inside its separately authorized USD20
ceiling; prior holds were preserved. It is not a current global balance or provider
invoice. The 7 November USD1.550994 exposure snapshot in older documentation is
historical and must not be presented as the current balance after later runs.

## Platform #763 disposition and automatic deployment boundary

Companion [Platform #763](https://github.com/suyog19/suyogjoshi-platform/pull/763)
remains open at `ac2c964c3a1b39bc69c2ada97612034e778106c8`, targeting `dev`
`d7949658dfcf8ff7c4ecfca436724dc3c9e15540` (0 behind/3 ahead). Existing exact-head
[Product CI 42184354418](https://github.com/suyog19/suyogjoshi-platform/actions/runs/42184354418)
and [Orchestrator CI 42184354438](https://github.com/suyog19/suyogjoshi-platform/actions/runs/42184354438)
pass. Canonical independent implementation, Functional/Non-Functional QA and
TL/EM evidence remains accepted with risks. `status:accepted` does not remove
`status:no-auto-merge` or Protected human integration requirements.

The unchanged exact implementation is already manually deployed through an
inspected Identity-only Code/S3Key change set. Retained comparison proves
UPDATE_COMPLETE, unchanged parameters/non-code configuration and eight other
functions. Independent review rehashed the preserved candidate archive
`fc2f0529ee9df32e3be515e2f5f2ee1de2b7d2fae50e64d67e4ee015b7fb22fd`, compared
app.py/auth.py byte-for-byte with ac2c964, and confirmed only those two archive
members differ from the original. Configured issuance is 30 days with no TTL
override; this is not a natural 30-day expiry journey.

Real existing Admin/User sessions, User logout/reload closure and fresh
user-controlled OTP passed. Zero observed throttles is a limited observation.
Website/learning/admin HTTP 200 probes are not full authenticated collateral
journeys. Deployed revoke/disable/re-enable, same-user dual-session isolation,
representative shared-service capacity and natural expiry remain unproven by
these receipts. Training/Messages/Feedback retain separate eventually consistent
readers; no platform-wide immediate-revocation claim is made.

Platform #763 **merge is not a missing PIB source dependency**: its exact accepted
implementation is deployed. Its remaining operational/release gates do not
authorize another shared deployment and do not establish Platform merge readiness.
At the reviewed dev base, [ci.yml](https://github.com/suyog19/suyogjoshi-platform/blob/d7949658dfcf8ff7c4ecfca436724dc3c9e15540/.github/workflows/ci.yml)
runs on push to dev and calls [deploy-dev.yml](https://github.com/suyog19/suyogjoshi-platform/blob/d7949658dfcf8ff7c4ecfca436724dc3c9e15540/.github/workflows/deploy-dev.yml)
to build/deploy the shared SAM stack without a change-set confirmation. GitHub
DEV has branch policy but no required-human-reviewer environment gate. Therefore
merging #763 can automatically deploy the whole shared stack and replace the
manual Identity overlay. Separate human authorization and release review remain
mandatory; do not merge it as a routine prerequisite of PIB #160.

## Residual limitations and release gates

| Limitation | Severity and disposition |
| --- | --- |
| Populated cold shutdown/restoration and backup freshness | High operational limitation. Empty-state encrypted backup/quarantined TEST restore and backend-only graceful handoff do not prove populated serving recovery. Preserve state and controlled running window; no force stop, empty promotion, reinitialization or old-release pin override. Not exercised by source merge. |
| Backend access to underlying management/channel credentials | Material accepted security residual of the reviewed role-chain design; backend-only metadata and explicit Parameter Store value/history denials are not complete host-compromise confinement. No new permission investigation or change in this task. |
| Natural session expiry; deployed revocation/disable and shared-consumer/capacity acceptance gaps above | Operational security acceptance gaps. Deterministic boundary tests/source and configured TTL evidence remain distinct from real acceptance. Natural expiry is owner-deferred, not PASS. Future shared deployment/production-readiness requires explicit disposition. |
| Diagnostic payload gaps | Medium diagnostic limitation. Durable execution/review/accounting can survive incomplete original capture. No privacy/trace gate is relaxed. Owner-scoped Explorer limitation is separately tracked in #161. |
| USD0.029060 financial presentation discrepancy | Medium diagnostic limitation; underlying accounting streams overlap. Do not add overlapping UI totals or alter ledgers to reconcile presentation. Historic unresolved holds remain inclusive and retained. |
| CPU credits, full shared capacity, allocated AWS invoice | Observed health-probe improvement is not a sustained load benchmark; no resize/surplus billing authorization. Allocated infrastructure billing remains unavailable, estimates are not invoices/hard caps. |
| Retained bearer authority | Bearers are replayable until revocation/expiry; previously authorized requests/displayed bytes cannot be withdrawn retrospectively. Preserve origin, cookie, upstream and restore fences. |

These limits constrain operation, future rollout and broader readiness. None is
silently marked PASS by source integration. A verified source blocker or failed
latest-head required check remains HOLD.

## Merge automation and rollback

PIB workflow inventory has no push-to-main deployment workflow. Foundation runs
on relevant pull_request events and explicit dispatch, not post-merge push.
Other checked-in workflows perform repository/research evidence checks, not
deployment. Merging #160 integrates source and can close the PR normally; it
does not invoke the documented manual cloudctl/SSM operation or deploy Platform.
No out-of-repository automation was changed or inferred to be safe.

Source rollback is a reviewed revert PR with required checks. It does not
automatically change the retained running release. Any operational rollback is a
separately authorized compatible handoff using retained manifests/images/keys and
financial state. Do not down-migrate schema 59, reset keys/ledgers, release unknown
holds, force-stop populated workers or run empty-install commands. Platform
rollback requires the preserved original archive and an inspected reverse
code-only change set (or Protected revert plus authorized delivery); coordinate
PIB sign-in closure before restoring weaker Platform authority. IAM rollback must
close ingress/remove backend metadata access before restoring older grants;
already issued STS credentials can survive until expiry. No rollback is executed
by this report.

## Final-candidate evidence

The final PR description/readiness comment pins the full candidate and base SHAs,
latest-head run URLs/results, independent final review and owner recommendation.
This file retains the baseline and acceptance reconciliation without embedding a
self-referential commit hash. Required checks must be read at that exact head;
historical green results and agent review are not a GitHub human approval.
