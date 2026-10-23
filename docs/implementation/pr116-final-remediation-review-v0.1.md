# PR #116 final local remediation and merge-readiness report

23 October 2026. **NOT READY TO MERGE.** Local remediation and scoped browser
acceptance passed; final-candidate hosted CI is neither authorized nor complete.
No merge, push, workflow dispatch, rerun or paid provider call occurred in this phase.

## Revisions and scope

- Branch: `chore/clean-local-dev-20261023`.
- Current fetched `main`: `fd63c69b7420188cec2590e5b2aadc3ee5f67e04`.
- Published PR head: `b5495cca3246ee69b28b20f649cc960e2d09304c`.
- Local upgrade correction: `4d1cd846abab153d3b94ae3c21cd7774ad5735a3`.
- Local implementation candidate, including owner-authorized draft fix:
  `0d9eb81bd2733e073f095c9ef11bedb1a7490488`.
- These commits descend from `main` without rebasing or history rewriting. The
  documentation/evidence commit containing this report follows the implementation
  candidate; its exact final SHA is supplied in the owner handoff. Neither local
  remediation commit is on the published PR yet.

No migration, domain contract, dependency, provider budget or CI workflow changed.
Historical acceptance records remain intact.

## Confirmed upgrade defect and correction

`Dockerfile` copies Python source into the image. `dev.py up` builds only missing
tags unless a build flag is present; there is no runtime Python source bind.
An existing installation can therefore run an old image lacking the new diagnostic.

Actual reproduction used a new detached `main` checkout at
`C:/Users/ADMIN/repositories/pib-pr116-qa`, project `pib-dev-1164ad9a983e`, API
18164, web 15164, and a separately checked subnet `10.254.241.0/27`:

1. Start the old launcher from `main`, with empty installation-owned storage.
2. Through the browser save one deliberately non-working test credential; leave
   all providers disabled and budgets unchanged. Insert a synthetic SQL probe in
   a separate `local_pr116_qa` schema, outside canonical domain tables.
3. Update the launcher's executed source in the same checkout. Plain `up` reused
   runtime image `sha256:c1e0230150aab9b10eeb8c3cbaf8d36a22b11bc11c70e51dd877b9cd086469ae`.
   `knowledge-preflight` failed with `No module named pib.bootstrap.developer_knowledge`.
4. Run `up --build`, `initialize-knowledge`, `restart-app`, `knowledge-preflight`.
   All succeeded. Rebuilt runtime image:
   `sha256:07bbb36b6c2559a3c7504c167b99f4e8968a00c2c4f3f0d0f5d735fd8dbe37fe`.
   All four knowledge readiness booleans were true.

Before/after comparisons confirmed unchanged installation-state fingerprint
(including identity/password), external volume names/creation metadata/labels,
master-key and encrypted-store file hashes, and retained SQL probe. This is scoped
persistence evidence, not a complete backup/restore certification. The diagnostic
file and runtime authority mount were verified; the runtime mount is read-only.
Raw comparison snapshots stay private; no key bytes, credential values or bearer
sessions are published. See [sanitized persistence result](evidence/pr116-local-acceptance-20261023/persistence-result.json).

Corrections: the quickstart now requires `up --build`, preserves selected IAM/live
arguments, distinguishes empty initialization from already-initialized upgrades,
and explains image reuse. The launcher's old-overlay diagnostic says the same.
The build regression now verifies `--build` with existing image tags present.
No image-versioning or automatic rebuild machinery was added.

## Independent reviews and findings

Two separate agent reviewers inspected the actual implementation, relevant callers
and final local diffs. They did not author the fixes or execute the browser journey.
These are independent agent source reviews, not human GitHub review approvals.

| Severity | Finding and disposition |
| --- | --- |
| Critical | None identified by either reviewer. |
| Major | Review A confirmed stale-image upgrade guidance; resolved by `4d1cd8`. |
| Major | Browser acceptance revealed pre-existing cross-session unsent-draft disclosure. Review B independently confirmed `App.tsx` retained top-level draft state across logout/401. Owner explicitly authorized a focused fix; resolved by `0d9eb81`, with both reviewers re-reviewing it. |
| Minor | Old-overlay error repeated incomplete upgrade guidance; resolved by `4d1cd8`. |
| Minor coverage limit | Tests directly assert home-draft isolation; edit-draft clearing is source-reviewed through the same helper, without a separate browser edit-draft assertion. |
| Informational | Local restore protection requires invalidation before database restore. The recorded PostgreSQL system identifier is metadata, not an independent restore detector. A privileged operator rewriting both boundaries remains outside the unprivileged-runtime threat model. |

Review A covered locking, image reuse/builds, actual resolved Compose mounts,
root operator versus UID 10001 runtime, persistence, isolation, interruption,
first-Platform-start guard and test sufficiency. Review B covered privacy,
empty-store refusal, exclusive authority creation before DB commit, epoch/gate
consistency, invalidation, marker loss/tampering, consent ownership, IAM and
financial admission. Missing/invalid authority still fails closed; deleting the
external marker cannot recertify a database retaining its gate or knowledge state.

Final source verdicts: both accept the focused corrections, with **no unresolved
Critical/Major source findings**. Reviewers explicitly keep functional and CI
acceptance separate from source approval.

The owner-authorized frontend fix clears task/edit drafts, cached list items and
edit/removal flags on successful logout or handled HTTP 401. Existing generation
and abort guards remain; non-authentication failures retain drafts for retry.
No backend authorization, privacy policy, consent or funding rules changed.

## Actual browser acceptance

Chrome interacted with the real running launcher UI through Browser Use, not a
mocked API. Runtime was synthetic/simulated throughout; no real provider keys
were imported. Executed source matches the candidate for the launcher, diagnostic,
App and App tests: [source hashes](evidence/pr116-local-acceptance-20261023/executed-source-sha256.json).

| Journey | Observed result |
| --- | --- |
| Upgrade and setup | Old image reuse failure reproduced; rebuild/init/restart/preflight passed. |
| User A initial choice | Local User saw explicit opt-in; both permissions initially off. |
| User A mutation/persistence | Enabled both, then turned learning off. Reload required sign-in because sessions are memory-only; after sign-in settings remained learning=false, personalization=true. |
| Second owner | Local Admin initially saw both off, then opted out and independently enabled learning only. User A remained unchanged. |
| API owner attack | Supplementary real HTTP test: forged `user_id` mutation rejected with 400; owner query returned only authenticated owner's settings; anonymous knowledge request returned 401. |
| Simulated model boundary | Continue stayed disabled even with a populated task. Supplementary direct HTTP submission reached an honest error; both knowledge stores stayed empty. No semantic-learning success is claimed. |
| Fixed logout draft isolation | First owner entered an unsent fixture, signed out, second owner signed in: composer empty. |
| Fixed expiry draft isolation | Entered another fixture; restarted only QA runtime to revoke its sessions; knowledge navigation produced actual expired-session login; next owner signed in: composer empty. Consent persisted through restart. |

**Persona limitation:** the shipped adapter offers one Local User and one Local
Admin, both distinct owner principals with USER capabilities. The exercise does
not claim two ordinary Local Users or real DEV-account IAM acceptance. No new
identity bypass or third persona was introduced. Owner acceptance of this scoped
substitution remains necessary if two ordinary users are a strict gate.

Evidence includes [initial consent](evidence/pr116-local-acceptance-20261023/01-user-a-no-implicit-consent.txt),
[persisted User A](evidence/pr116-local-acceptance-20261023/02-user-a-persisted.png),
[second-owner settings](evidence/pr116-local-acceptance-20261023/04-owner-b-isolated.txt),
[API results](evidence/pr116-local-acceptance-20261023/api-results.json),
[logout correction](evidence/pr116-local-acceptance-20261023/08-fixed-logout-empty-draft.png),
and [expiry correction](evidence/pr116-local-acceptance-20261023/10-fixed-expiry-empty-draft.png).
DOM snapshots and screenshots contain synthetic fixtures only. The pre-fix
draft disclosure evidence is preserved alongside the corrected results.

## Local verification after corrections

Python commands used Python 3.11 with this checkout's `src` explicitly selected.

| Commands | Result |
| --- | --- |
| `pytest tests/unit/test_developer_launcher.py tests/unit/test_developer_launcher_concurrency.py tests/unit/test_developer_knowledge.py tests/unit/test_local_knowledge_configuration.py tests/unit/test_local_restore_authority.py -q` | 60 passed, no skips. |
| `pytest tests/integration/test_local_knowledge_initialization.py tests/integration/test_local_restore_gate.py -q` | 2 passed, no skips; separate disposable PostgreSQL container/network, transient test resources removed. |
| Web container `npm test -- src/App.test.tsx` | 23 passed, including distinct-identity logout and expiry regressions. |
| Web container `npm test`, local Vite flags cleared | 150 passed across 13 files. |
| Web container `npm run build` | TypeScript and Vite passed. |
| `ruff check .`; `ruff format --check .`; `git diff --check` | Passed. |
| `mypy --platform linux src/pib/bootstrap/developer_knowledge.py` | Passed. Previous full-source Linux result retained; unrelated Python code unchanged. |
| `python scripts/check_onboarding_readiness.py` | Passed with final report/evidence staged: 4,763 tracked paths and 1,770 relative Markdown links. |

The prior 2,795-passed/132-skipped Python result and 268-file Linux mypy result are
historical evidence at `b5495cc`, not a claim of a new full-suite run. Full local
Dapr workflow regression was not repeated. Browser acceptance uses the real app
but does not establish semantic quality or production readiness.

## Hosted CI and financial boundary

Read-only GitHub inspection confirmed the published head is still `b5495cc`:

- [Foundation run 39954055964](https://github.com/suyog19/personalized-information-brief/actions/runs/39954055964): final status **cancelled**. FAST Python, FAST web and eight-user cohort/browser passed; integration exhausted its 30-minute job timeout, and Foundation gate failed on the incomplete integration result.
- [Onboarding run 39953798092](https://github.com/suyog19/personalized-information-brief/actions/runs/39953798092): passed.
- Earlier draft run 39953798163 failed the intentional draft gate.

Retained runtime artifacts show Dapr tests had started, including A7 retry work;
the last unflushed console line is not proof they never started. Exact blocked
operation remains undiagnosed. Dapr dependency drift was observed but is only a
hypothesis; no dependency, timeout or test gate was changed to obtain green CI.
The old timeout does not validate any local correction commit.

Additional hosted/provider expenditure in this phase: **USD 0**; local compute
and storage were used. Previous hosted-run billing is not available here and is
not asserted to be zero. Final-head CI remains required.

A push to the existing ready PR will trigger `synchronize`: conservative routing
selects FAST Python, FAST web, full INTEGRATION and cohort/browser, plus Foundation
scope/gate. Documentation also triggers Onboarding repository checks. Configured
job timeouts sum to 62 Linux runner-minutes; allow 70 for rounding/startup.
Proposed authorization ceiling for **one** final-head standard cycle:
**70 Linux runner-minutes / USD 2 total**, with a storage allowance. This is a
planning cap, not a billing quote; account credits/plan determine actual charges.
No rerun or FULL dispatch is included. Obtain owner authorization before push;
if another failure requires another paid attempt, return for a decision.

## Operational incident and retained resources

During reproduction, one plain startup was accidentally directed at the existing
clean worktree rather than QA, temporarily switching its IAM selection from
Platform to synthetic. This was disclosed immediately. Restoration first blocked
on expired SSO; the owner refreshed their own session. Platform/simulated mode was
then restored and all four API health checks passed. This caused application
recreation/interruption; no assertion of zero operational side effects is made.
No database, authority, credential/key volume, provider setting or financial record
was deleted. The legacy `pii-local-dev` installation was not operated on.

The first long-path QA checkout attempt failed before installation creation;
a shorter, distinct checkout was then created with Git long-path support. Failed
attempts and raw diagnostic logs remain private and are not erased to retry.
QA was stopped with its own `dev.py down` after acceptance. Its volumes, encrypted
fixture, authority and synthetic consent records are retained. Tracked JSON copies
use LF line endings; original private evidence is retained unchanged.

## Final verdict and owner decisions

**NOT READY TO MERGE.** Confirmed upgrade and newly found draft-isolation defects
are corrected and independently re-reviewed; local scoped browser acceptance
passes. Historical security/restore/funding limits remain. There is no unresolved
Critical/Major source finding identified by these reviews.

Remaining gates: owner disposition of the supported-persona substitution, explicit
authorization to publish the prepared local commits and run one bounded CI cycle,
successful required checks on the final candidate HEAD, and any required human
independent review. The prior Dapr integration timeout remains an unresolved
verification risk. Stop before merge; merge needs a separate owner decision.
