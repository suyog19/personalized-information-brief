# PIB team demo — 13 October 2026

Scope is stabilization and presentation of existing records. The broader
Iteration 0 programme remains paused. PR #73 stays draft and unmerged. This is
meeting readiness, not formal owner acceptance or research-quality promotion.

## Open the actual supported record

UI: <http://127.0.0.1:5173>. Backend readiness:
<http://127.0.0.1:8123/healthz>.

Saved need: **Robots.txt and access authorization**.
Owner-authenticated Workbench bookmark:

<http://127.0.0.1:5173/following/trk_a344320b14f64d2798082e7eabd795d9/research?run_id=res_53b8e1fa3e6a1a224dc0b8ed04961bd0>

The selected run is a preserved real model/source execution: COMPLETED,
SUFFICIENT, independent ACCEPT, publication PUBLISHED. It has five model calls,
two original-source inspections, five cited findings and USD0.090222 recorded
cost. An operator separately audited the original RFC passages and final summary.
Its researcher prompt was v0.2; this historical success does not establish live
quality of the later v0.3 improvements. Those broader retests remain unfinished.

The latest attempt for the same saved item failed at IAM. Selecting the earlier
supported run does not alter, erase or conceal that latest failure. **Show latest
attempt** returns to its truthful current state. Historical selection is a protected
GET only: same owner, DEV capability, current canonical version, ETag and rights
checks; it cannot start, replay or publish research.

## Suggested seven-minute demonstration

1. Sign in before sharing the screen; enter the OTP locally. Credentials remain
   in memory. Refresh deliberately requires sign-in and restores the resource URL.
2. Open the bookmarked existing run. Conversation shows the exact retained user
   expression and explicit historical gaps. This direct need had no retained
   clarification exchange; missing assistant turns are not regenerated.
3. Finalized intent: show goal, source requirement, exclusions and one-shot scope.
   Expand accepted canonical JSON briefly. It contains an opaque owner ID;
   collapse it before capturing or sharing screenshots outside the owner session.
4. Research activity: show the choice to inspect the introduction, the follow-up
   security section, the stopping decision, tool receipts and evidence references.
   Expand the first decision details to show the inspection skill.
5. Final result: show the actual robots.txt/access-authorization distinction and
   clickable RFC citations. Sources retain their licence/attribution information.
6. Evaluation: show independent ACCEPT, the three observed checkpoint assessments,
   caveat about supplied passages, and the separate publication decision. Automated
   acceptance is not human acceptance or broad reliability evidence.
7. Optionally show the preserved technical failure below, then return to the
   supported bookmark. Do not click Research now/again, create a new need, edit,
   remove, release UAT funds or start evaluation during the meeting.

Safe failure example (real initial schema rejection; no evidence acquired):

<http://127.0.0.1:5173/following/trk_280e8253d894455d9855f1b089045c7c/research?run_id=res_4bdfa5c2a6361c788215253ca40c1373>

Its activity separates zero Runtime recorded cost from USD0.105736 unresolved
programme exposure. No unsupported success or independent evaluation is invented.
The material-veto example is verified with synthetic semantic fixtures over actual
PostgreSQL/Dapr/HTTP tests; it is not a claimed live withheld research outcome.

## Startup and meeting-time authentication

The existing local Docker volumes and DEV records are preserved. Refresh workload
credentials shortly before the meeting if they will expire during it. From the
repository, use the same private approved configuration and ledger selectors:

```powershell
$env:PIB_RESEARCH_CONFIGURATION='/research-configuration/program.json'
$env:PIB_LOCAL_ACCEPTANCE_LEDGER='/acceptance/integrated-iteration0-agent1-budget.json'
$env:PIB_RESEARCH_WORKBENCH_DEV_OWNERS=(Get-Content -LiteralPath local-dev-private/research/dev-owner-subject.txt -Raw -Encoding UTF8).Trim()
.\scripts\local-dev.ps1 restart-app
Invoke-RestMethod http://127.0.0.1:8123/healthz
```

`restart-app` refreshes the selected workload credentials and recreates only the
app service; it does not reset data. If services are stopped, use `up` with those
selectors instead. If AWS reports an expired SSO session, run
`aws sso login --profile platform-dev-sso` locally, then retry. No external IAM
policy change is needed. If the UI server is stopped, in another terminal:

```powershell
cd web
npm run dev -- --host 127.0.0.1
```

Sign in again just before presenting if the owner session expires. A temporary
IAM 503 should offer retry without treating it as an invalid session. No bearer,
OTP, AWS credential or environment dump belongs in meeting screenshots or logs.

## Factual team update

The existing PIB app connects unchanged intent capture to an accepted CanonicalIntent,
an adaptive Research Agent, reusable skills/tools, original-source inspection,
persistent execution/evidence traces, independent evaluation and publication safety.
The five Workbench views expose that real persisted flow with exact owner/version
authority. We have one independently audited supported live result. The six-intent
baseline also exposed four publication failures and an IAM outage; research quality
and coverage still need systematic improvement. Subsequent retests were interrupted
by IAM throttling and remain preserved as failures.

Stabilization fixes formatting, transient unpaid IAM recovery, a calculated-metric
privacy false positive that incorrectly crashed the material-veto journey, and the
approved read-only navigation to an existing run. No Agent #1 behavior, research
prompt/skill, historical run, financial ledger or budget is changed by this scope.

After the meeting, a separately resumed phase should complete Development retests
and fresh Validation, audit outcomes and checkpoints, synthesize general weaknesses,
improve and retest. HOLDOUT and formal owner acceptance remain separate.

## Verification and spending

Local evidence: Ruff and formatting pass; mypy passes for 170 source files;
the full actual PostgreSQL/Dapr suite passes 298 tests with two explicit
process/container-ownership skips. The focused integrated suite, including selected
run reads and supported/partial/inconclusive/material-veto journeys, passes 38 tests.
Python unit tests pass 903 checks; frontend unit tests pass 105 and production
build succeeds. Full browser regression passes 16 with two opt-in local-fixture
skips; the amended read-only selection/503/relogin cases pass at 360 and 1440 px.
Final-head hosted CI is recorded in the PR and handoff. No earlier green commit substitutes
for final-head CI.

No additional paid model or discovery calls were made for stabilization. The
formation ledger remains 35 calls / USD0.651090 at conservative prices. Research
actual fees remain USD0.889780, plus USD0.105736 unresolved exposure. Combined
recorded total is USD1.540870; conservative exposure is USD1.646606 of the approved
USD30. The USD6 manual-UAT reserve is intact, with zero release records.
