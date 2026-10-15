# Cluster 3 delivery and acceptance preparation

15 October 2026. **Engineering candidate; owner functional acceptance remains pending.**

## Consolidated closure-readiness verification, 15 October 2026

**Engineering functionality frozen; semantic/owner acceptance remains pending.**
This focused closure verifies the three remediations, without a cluster redesign or
new feature cycle. Tested HEAD: `1edf49edbf5ce4a53843d9fa41ea86382c097920`;
implementation `e163cf89bb5b006b46fab7970dcbc5cfe929f2c0`. Subsequent changes in this
assignment are the existing delivery, traceability, evaluation-proposal and security
records only. The final local documentation HEAD is reported in the handoff; the
candidate's production source and tests are unchanged. Self-review is not independent
human certification. Original failed evaluations and prior verification remain below.

### Focused remediation verification

| Correction | Examined implementation/callers and negative paths | Outcome |
| --- | --- | --- |
| Conflict publication | `finish` commits one exact-version World batch atomically and fences research markers on CONFLICT/WITHHELD; `store_final_brief` retains the composition attempt but cannot publish it; final reads fence old conflicted snapshots; application/history and Developments distinguish uncommitted/historical recorded understanding | Concurrent winner/loser, no partial batch, repeated finish, subsequent latest-version reconciliation, ordinary API withholding, diagnostic history and mobile/desktop defensive UI regressions pass. No failed commit is promoted as current knowledge |
| Cumulative context | Execution merges exact revision snapshots instead of replacing; tool/WorldProposal enforce count/byte bounds; Runtime checkpoints and complete reviewer envelope/fingerprint remain bound; finish compares reviewed context to trusted state | One/different/empty/duplicate and changed-version cases, overflow, forged omission, stale fingerprint, expiry/withdrawal and durable replay pass. Earlier context remains material after an empty lookup; authorization failure stops subsequent semantic dispatch |
| Authorized selection | PostgreSQL's one deterministic ranked snapshot overfetches 64 candidates plus a private sentinel; application applies limit after resource IAM/current rights; selected results are revalidated and bound | Eligible lower-ranked records survive denied predecessors; owner/type/relationship/exact identity/time/freshness filters and ranking remain intact. Denied/no-match successful results expose no unauthorized records/IDs/ranks/counts; bound exhaustion is an explicit content-free failure, never a claim of absence. No constant-time/scale certification is claimed |

No additional correctness defect was found in these focused paths. Research/fidelity
vetoes, current inspected-evidence requirements, exact lineage, owner/tenant scope,
source permits, retention/revocation and financial unknown-charge barriers remain
active. No agent, framework, database, personalized ranking, model prompt, frozen
expectation, dependency or implementation change is introduced by this closure.

### Repeated unpaid verification

New evidence directory: `local-dev-private/cluster3-closure-20261015/` (ignored).
All tests below use the unchanged tested HEAD's production source. Disposable runners
receive no provider credentials. Dedicated Docker PostgreSQL, Dapr placement,
scheduler and sidecar processes are owned by this closure run; DEV is not fault-injected.

| Command | Result |
| --- | --- |
| `.venv-ci/Scripts/python.exe scripts/verify.py fast` | Ruff lint/format passed (956 files), mypy passed (190 source files), 1,088 Python tests passed (19.42s; two existing Pydantic warnings), 127 frontend tests passed, production TypeScript/Vite build passed |
| In the owned Linux runner: `python -m pytest tests/integration tests/runtime --junitxml=/receipts/runtime-results.xml --basetemp=/receipts/runtime-pytest -q -p no:cacheprovider` | 366 passed / 0 skipped (863.09s); includes actual A12/A13 infrastructure failures |
| `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_world.py tests/unit/test_world_review_remediation.py -q -p no:cacheprovider` | 31 passed (2.00s) |
| In `web`: `npm.cmd run test:browser`, with the isolated consent URL | 23 passed / 2 temporarily gated local journeys (24.3s) |
| In `web`: `npm.cmd run test:browser -- research-local.spec.ts`, isolated research URL | 1 passed (16.8s) |
| In `web`: `npm.cmd run test:browser -- final-brief-local.spec.ts`, isolated final URL | 1 passed (30.8s) |
| `.venv-ci/Scripts/python.exe scripts/check_onboarding_readiness.py` | Initial: 4,115 tracked paths / 941 relative links; final updated documentation: 4,115 paths / 945 links; both passed, exit 0 |
| `.venv-ci/Scripts/python.exe -m build --outdir local-dev-private/cluster3-closure-20261015/dist` | sdist and wheel built successfully with isolated build dependencies |
| `docker build -t pii-cluster3-candidate:1edf49e .` | Python 3.11 candidate image built; source module hash matches local source, retrieval v0.3/context v0.2 and all 22 migrations packaged |
| Isolated normal-DEV Compose override: `docker compose --project-name pii-c3-owner-demo --project-directory <repo> --env-file .env.example -f compose.yaml -f local-dev-private/cluster3-closure-20261015/owner-demo.override.yaml config --quiet` | Passed with noncredential validation placeholder; demo services not started |

A12/A13 fault-injection details: A12 passed (6.897s); A13 passed (9.057s); zero environment-gated skips remain.
The owned runner's Docker wrapper accepts only real `stop -t 0` / `start` commands
for `pii-c3-closure-postgres`; it cannot select the existing DEV database. Dapr processes
run in that runner's PID/network namespace. These are actual infrastructure failures,
not mocked responses. Test commands use the repository's existing profile selections;
the local container wrapper supplies the owned-process prerequisites missing from the
Windows subset helper. All three gated real-HTTP browser journeys passed across
sequential fixture compositions, yielding 25 unique passed browser journeys.
Their IAM/model/source adapters remain synthetic and establish control paths only.

A read-only DEV config inspection initially tried to import the missing World module;
the corrected metadata inspection confirms the running image predates Cluster 3.
Starting a frontend found port 5173 already in use; its existing server was inspected
without interruption. Neither diagnostic attempt dispatched a model or mutated DEV.
No test assertion was weakened, old failure deleted, programme reset or reservation
released. The prior optional uncompleted latency comparison is not relabelled a pass.
All 876 original artifacts in the preservation manifest remain byte-identical; the
five structured-output schema hashes match the previous compatibility receipts. No
new provider-schema probe is necessary or performed.

### PR #88 and latest-head CI boundary

Fetched PR state remains OPEN, ready-for-review, target `sj-integrated`, remote head
`f313348952f82f146699cbdd7951b1d62c0a3859`, target
`845d6a6291e1dc6f0d440776b537980d144d0a5f`. All remediation commits are present locally.
The complete base-to-head diff is Cluster 3 implementation, its append-only migration
0022, tests, and supporting documentation; no Atlas/user edit is included. Compared
with the reviewed head, migration bytes and original corpus/financial/evaluation
receipts are unchanged. Local main stays `26494ee919bb8f7533871d246c9474bd7973a6a8`;
origin/main stays `8a9fff99cd601a64b2156d1593326bdd4113d19f`. Neither is modified.
The user's existing `integrity.json` edit remains unstaged and byte-identical (hash
recorded in the remediation section below). A prepared PR body is retained privately
as `pr88-update.md`; it has not been posted with stale remote code.

`scripts/ci_scope.py --profile AUTO --base origin/sj-integrated --head HEAD` selects
Python FAST, web FAST and INTEGRATION; FULL is false. One final-head push automatically
selects Foundation scope (2 min), FAST Python (5), FAST web (5), integration (12), gate
(2), and onboarding (3): **29 maximum rounded runner minutes, USD 0.174 runner upper
bound**, using the [current USD 0.006/minute Linux rate](https://docs.github.com/en/billing/reference/actions-runner-pricing)
retrieved 15 October 2026. Artifact/cache charges and included quota remain unknown;
there is no honest exact invoice prediction. Proposed authorization is one push/run,
up to USD 0.25 including storage, only after the owner confirms that amount remains
available within the original USD 1 CI ceiling. Confirm no competing reservations and
adequate storage allowance before pushing. No FULL, parallel manual dispatch or
automatic rerun. Local timing does not guarantee the hosted 12-minute integration
limit. Inspect latest-head Foundation gate and onboarding once; retain any failure.
**No push or hosted Actions run occurred during this closure.**

### Normal real DEV IAM demonstration preparation

Read-only prerequisites actually checked: normal `8123/healthz` reports PostgreSQL,
migrations, Dapr and worker healthy; `aws sts get-caller-identity --profile pii-dev-workload`
succeeds; the actual browser on port 5173 shows sign-in/email entry and survives
unauthenticated refresh. No OTP was sent and authenticated refresh/reauthentication
has not yet been verified for Cluster 3. Provider credential presence was checked
without retrieving or copying it. Current DEV configuration is valid with ten existing
exact public source grants (expires 27 October), discovery disabled, but uses the
older Cluster 1 image/programme with no World approval; it cannot demonstrate Cluster 3.

Prepared privately: candidate image; source/rights metadata; deliberately expired,
schema-valid `dev-configuration.draft.json`; and validated `owner-demo.override.yaml`.
The override uses separate `pii-c3-owner-demo` network, fresh named PostgreSQL/scheduler
volumes, normal production DEV IAM endpoint, port 18123 and separate configuration,
authority and formation-ledger paths. It preserves the existing application. No draft
programme, new ledger or fabricated successful result has been installed. After the
single owner funding authorization, only these normal execution steps remain:

1. Record the authorization and create new bounded programme/formation/study identities
   under the proposal's shared USD 3.20 guard. Keep all old reservations. Set a short
   programme expiry within every unchanged source grant/retention deadline; install
   through the existing research setup command. Supply fresh credentials through the
   developer's normal own workload/provider source, never copied sessions or SSO cache.
2. Start the prepared candidate on the separate normal DEV application stack, migrate
   its new database append-only, and use a separate Vite port with `PIB_API_TARGET` set
   to port 18123. Authenticate with the owner's normal DEV OTP. Run the existing signed
   unpaid readiness/research preflight using that current session on hidden stdin;
   require real resource allow/deny, Workbench ownership and exact programme checks.
3. Accept intent normally (or use a genuinely authorized existing canonical need in
   the chosen stack). Investigate GitHub reusable-workflow permissions/secrets using
   the existing exact `reusing-workflow-configurations` grant. Require independently
   qualified World persistence, exact citations/rights, revision and final fidelity.
4. Submit a separately governed investigation for the same need; retrieve that actual
   persisted revision and inspect the existing granted GitHub token/secure-use pages.
   Reconcile applicability/uncertainty against the earlier understanding; retain Signal
   continuity only if justified. No new Event is fabricated from merely reading a
   second page. No observed change means qualified no-change only with positive scope
   coverage; otherwise communicate indeterminacy. Contradiction needs actual evidence.
5. Inspect research review, World receipt and final brief; compare source lineage and
   complete cumulative context in Workbench. Bookmark, refresh, sign out/sign in and
   check history, ownership and exact canonical version. Retain permitted screenshots
   and receipts privately. No direct successful-result inserts or synthetic login.
6. Record the owner's acceptance decision separately. Synthetic A/C/I/D/H study inputs
   do not establish real-world validation. If the two real-source investigations do
   not demonstrate a justified change, report that limitation; do not add unbudgeted
   attempts or manufacture a successful demonstration.

### Acceptance and financial conclusion

The [capability matrix](cluster3-capability-traceability-v0.1.md) distinguishes engineering,
deterministic, real-model, real-DEV and acceptance evidence for all WLD-01 through
WLD-08. No workbook Complete status or owner functional acceptance is claimed.
Original A mirror MATERIAL REJECT remains a semantic acceptance blocker. There is no
new code-review stage: existing independent/five-lane obligations remain unchanged.
No further implementation cycle is proposed when the unpaid checks pass.

Closure governed model/paid-search/provider-schema calls: **0**; new spending/exposure **USD 0**;
hosted CI **0**. Exact prior known model spend **USD 0.263670** plus unresolved
**USD 0.144946** equals **USD 0.408616**. Prior CI runner estimate remains USD 0.192,
invoice/storage unknown; conservatively retain the entire USD 1 CI allowance,
so existing upper exposure remains **USD 1.408616**. The
[single consolidated proposal](cluster3-paid-evaluation-proposal-v0.1.md) requests
**at most USD 3.20 new model exposure / 110 operations**, covering the controlled
continuation and two normal DEV investigations plus possible intent formation.
Combined upper exposure, retaining old model reservations and the full CI allowance,
is **USD 4.608616**, within the original USD 5 ceiling if no other operations consume it.
The count cap does not guarantee completing every case; the next call must fit all
worst-case reserves or stop incomplete. No paid execution is authorized by this report.

Remaining owner decisions: one explicit authorization for the complete bounded model/
normal-DEV continuation; confirmation of remaining CI allowance for the one proposed
push/run; current owner OTP participation for authenticated DEV checks; and the final
functional acceptance decision after evidence exists. No merge or production deployment.

## Independent-review remediation, 15 October 2026

This section supersedes earlier readiness statements only where explicitly stated;
original semantic failures, evaluations and financial evidence below remain intact.
Work stays on `feat/cluster3-world-knowledge`, PR
[#88](https://github.com/suyog19/personalized-information-brief/pull/88), target
`sj-integrated`. Fetched PR/local HEAD matched reviewed
`f313348952f82f146699cbdd7951b1d62c0a3859`; fetched target was
`845d6a6291e1dc6f0d440776b537980d144d0a5f`. The
[review](https://github.com/suyog19/personalized-information-brief/pull/88#pullrequestreview-5532934326)
and all three inline findings were inspected. This AI-assisted assessment is not
formal independent human/cross-boundary approval. Implementation revision: `e163cf89bb5b006b46fab7970dcbc5cfe929f2c0`.
No push or hosted run has been performed for remediation; the remote PR remains on
the reviewed head until the owner confirms remaining CI authorization and ceiling.

### Findings and corrections

| Finding | Root cause | Generic correction / version | Verification | Status |
| --- | --- | --- | --- | --- |
| P1: conflict publication | Completion ignored `commit_world`'s CONFLICT result; final composition and product projection could imply successful current knowledge | World publication v0.2 requires COMMITTED for World-aware research/final publication. Preserve exact completion and composition attempt; fence legacy final reads, qualify history, display recorded investigation understanding and truthful withheld explanation | Concurrent same-revision batches: one COMMITTED, one CONFLICT, no partial batch; no rejected publication/API narrative/final brief; immutable repeated completion; subsequent latest-version reconciliation. Read-only probe withholds an old-code conflicted final row without changing it; mobile/desktop browser guards | Corrected locally; renewed independent review required |
| P1/P2: incomplete reviewer context | Each lookup replaced working context although prior dependencies remained | Context v0.2 accumulates exact revisions in first-seen order, deduplicates repeats, retains empty-lookup predecessors, and fails on changed snapshot or 12-revision / 50,000-byte overflow. Completion compares reviewed context to trusted durable working state | One/different/empty/duplicate lookups through actual execution step; different versions, changed snapshots and size limits; omitted trusted context with forged matching review rejected; durable PostgreSQL/Dapr repeated retrieval/completion/replay; existing expiry/withdrawal/fingerprint regressions | Corrected locally; real-model semantic reconciliation still blocked |
| P2: authorization ordering | SQL query.limit selected candidates before per-resource IAM and rights checks | Retrieval v0.3 uses one ranked snapshot of at most 65 rows; select up to 64 candidates, 256 source checks and 30 seconds. Apply visible limit after eligibility; explicit access/lifecycle denial skips; service errors or exhausted horizon fail closed without returning candidate metadata | All/mixed/none eligible; denied top-ranked IAM/rights with eligible lower results; real PostgreSQL owner/type/freshness/history/exact-ID/time/relationship filters and repeat ranking; bounded horizon/lineage checks; authorization-service failure | Corrected locally; scale/latency benchmark remains unperformed |

No domain architecture redesign, model prompt/rubric retuning, new automatic model
call, provider output-schema change, migration (including 0022), IAM, consent,
retention policy, public sharing or Agent #1 behavior change. World narrative schema
remains v0.1; retrieval/context/publication enforcement versions are recorded in
Runtime capability attribution. Product `developments.current` is nullable for
uncommitted diagnostics and adds `recorded` / `projection_status`; ordinary conflicted
results expose a limitation rather than rejected narrative. Successfully committed
investigations remain historical projections, not a fresh claim about latest state.
The [contract](../contracts/world-knowledge-v0.1.md),
[ADR](../architecture/adr-world-knowledge-v0.1.md) and
[security record](cluster3-security-review-v0.1.md) describe the trusted boundary.

### Reproductions and unpaid verification

Copied only the new regression tests into a detached worktree at reviewed HEAD;
explicit PYTHONPATH selected its original production source and a separate disposable
PostgreSQL database. Selected reproductions produced **6 failed / 4 passed (6.01s)**:
context disappeared on different/empty second lookups, denied candidates crowded
out eligible results, and a conflicted batch had a published final brief. Original
failure logs and synthetic database remain retained. Corrected focused tests produced
**31 passed (51.53s)** before the final small API/UI withholding refinement; two
additional denial/expiry regressions and the final FAST and broader suite below verify the completed source.

| Exact command | Result |
| --- | --- |
| `.venv-ci/Scripts/python.exe scripts/verify.py fast` | Ruff lint/format passed (956 files); mypy passed (190 source files); 1,088 Python unit/evaluation tests passed (20.29s; two pre-existing Pydantic warnings); 127 frontend tests passed; TypeScript/Vite build passed; child exit 0 |
| `powershell -NoProfile -File scripts/test-local-dev.ps1 -FullRuntime -TestDatabase pii_cluster3_review_tests_final` | 364 passed / 2 environment-gated skips (945.22s); child exit 0 |
| In `web`: `npm.cmd run test:browser`, with isolated consent URL | 23 passed / 2 explicitly gated skips (26.5s); includes World conflict/refresh/withdrawal at 360px and 1440px |
| In `web`: `npm.cmd run test:browser -- research-local.spec.ts`, isolated research URL | 1 passed (15.6s) |
| In `web`: `npm.cmd run test:browser -- final-brief-local.spec.ts`, isolated final URL | 1 passed (30.9s) |
| `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_world_review_remediation.py -q -p no:cacheprovider` | 19 passed (2.32s), including denial/expiry of earlier context after an empty second lookup; next model call blocked |
| Local schema hashing with `pib.model.schema.schema_hash` | All five output-schema hashes identical to previously recorded compatibility receipts; zero provider probes |
| Read-only `PostgresFinalBriefs.get/list` against old-code conflicted publication | Both withhold it; original row still present; no historical mutation |

The two initially gated browser journeys were subsequently enabled individually;
all three real-HTTP journeys use PostgreSQL/Dapr with synthetic IAM/model/source
adapters. They establish control paths, not real-IAM UAT or real-model quality.
The full local Runtime run does not fault-inject the existing DEV PostgreSQL or
kill its shared sidecar: the database-stop and owned-sidecar kill/restart tests
remain explicitly environment-gated. No claim of full fault-injection certification,
fresh-clone readiness or production resilience is made.

An initial PostgreSQL test attempt failed from a test-only import typo (9 passed /
1 failed); it was corrected and the reproduction passed. An early broad local run
was deliberately interrupted while final API/UI safeguards were refined; its exit 1
is preserved and is not reported as a successful suite. A browser supervisor initially
could not import tests from `/receipts`; adding `/workspace` to its fixture-only
PYTHONPATH fixed the launcher. No product assertion or authority guard was weakened.
An optional host-side small-fixture latency comparison did not produce a complete
result and was stopped after more than two minutes; no latency pass is claimed.
Database search remains one ranked query with its existing 15-second SQL timeout,
and selection has explicit work/time bounds; network IAM and scale performance
remain unverified. This does not justify an automatic paid investigation.
Original logs/screenshots and new receipts are under the ignored
`local-dev-private/cluster3-remediation-20261015/`; prior evidence directories and
financial ledgers are unchanged. Local test databases are synthetic and separately
named. Only owned test runner/sidecar containers are stopped after verification.

Files changed: PostgreSQL `final_briefs`, `research_execution`, `world`; application
`research_history`, `services/research`, `world`; bootstrap `research_execution`;
core and persistence `world`; unit `test_world` and `test_world_review_remediation`;
integration `test_world_knowledge`; Runtime `integrated_research_support` and
`test_final_brief_workflow`; browser `world.spec`; frontend `Developments.test`,
`ResearchResult`, `ResearchWorkbench`, `research-api`; World contract/ADR and the
existing delivery, security and evaluation-proposal records. The user's existing
`research-poc/search-provider-atlas/microsoft/integrity.json` edit is untouched and
excluded from staging (SHA-256
`156b2a299e2de523e47e724e285b8e2a133c950b6bfa620e99de9ca01f4f5e20`).

### Financial and acceptance limits

**Remediation paid calls: 0; new expenditure: USD 0; new unresolved exposure: USD 0.
Hosted CI runs: 0.** No reservation was reset/released and no uncertain operation
was replayed. Previously recorded model spend remains USD 0.263670, unresolved model
reservations USD 0.144946, combined model exposure USD 0.408616. The prior hosted
CI estimate remains USD 0.192 (32 rounded Ubuntu minutes), with invoice/storage
unreconciled; continue holding the full original USD 1 CI allowance when bounding
existing combined exposure (USD 1.408616). These prior records were not settled or
reclassified by remediation. No new hosted allowance has been inferred.

The original A mirror **material semantic REJECT** remains an acceptance blocker;
fixture passes cannot relabel it. WLD-01 through WLD-08 retain their prior implemented
engineering coverage and all acceptance limitations. Longitudinal reconciliation,
Signal continuity, identity precision and meaningful-change semantic quality remain
unproven. Conservative candidate/context limits can stop a run; the truthful retained
limitation does not fulfill an accepted communication obligation. Further authorized
investigation is required rather than claiming unsupported current understanding.
Upstream rights-notification delivery, backup erasure, scale/fanout and real-IAM owner
functional acceptance remain outstanding. No new known cross-owner leakage, private
promotion, unsupported authority grant or unresolved local defect is identified by
these checks; that is not independent security certification.

The existing [evaluation proposal](cluster3-paid-evaluation-proposal-v0.1.md) now
includes a **not-authorized** bounded continuation beginning with the rejected mirror
scenario (at most 8 operations / USD 0.80, subject to explicit authorization, verified
tariff, frozen manifest and combined exposure). Stop again on material failure or
unknown charge. No Holdout was accessed. No merge, formal WLD acceptance, main change
or deployment occurred. Renewed independent code/cross-boundary review is the next
gate; merge readiness and owner functional acceptance are not claimed.

## Authorized testing follow-up, 15 October 2026

Candidate tested: `fe930ec310799ab345bb0779cae01dc4b0c12d41`; paid model execution
used production source `92de9595ba9fc12d4aae9f10b3095f8f18fe0e80`. The subsequent
retrieval correction is `fb16578d590797cc39871e7481035a3eaf117dbe`. The feature branch is pushed.
PR [#88](https://github.com/suyog19/personalized-information-brief/pull/88) targets
`sj-integrated`. No merge, WLD acceptance, deployment, main change or IAM/retention
policy change is authorized or performed. All five review lanes and independent
shared evidence/security/migration review remain required.

The owner's new ceiling is USD 5 including reservations: USD 4 model/schema and
USD 1 hosted CI. The [replacement frozen plan](cluster3-paid-evaluation-proposal-v0.1.md)
uses eight Development occurrences, four exact schema probes, and no sealed Holdout.
The original USD 29.20 proposal was superseded before paid dispatch. No prior
Cluster 1/2 budget or reservation was used.

### Provider compatibility and original failure

Exact production `ResearchDecision`, `ResearchPublication` (including World proposal),
`FinalBriefContent` and `FidelityResponse` structured schemas were accepted in four
successful `gpt-6-sol` Responses API calls. Total probe cost: **USD 0.015666**.
The independent review response schema is unchanged; v0.3 changes its input/prompt.
BriefInput is an input envelope, not a structured-output response schema.

The first real semantic attempt used the existing `RuntimeService.advance` activity
entry, durable model/tool boundaries, research programme and financial ledgers,
with real DEV PlatformIAM checks and controlled synthetic source passages. It
inspected a source, retrieved empty authorized World context, and proposed a qualified
historical knowledge record. Independent review failed with HTTP 429,
`credit_balance_exhausted`. Runtime failed closed: no review acceptance, World commit
or final brief. Original run `res_92a272b1e93bead239ada8a8a6d6b73e` and all requests,
responses, provider error and ledgers remain retained. No provider retry occurred.

Original successful semantic operations cost USD 0.057006; together with probes,
settled original spend is **USD 0.072672**. The failed review retains **USD 0.069816**
reservation, even though the provider error states insufficient credits. The
reservation was not released or reclassified as a free failure.

After the owner purchased credits and explicitly authorized retry, a separate
continuation programme and USD 3.20/56-call ledger retained the original exposure.
Maximum combined model exposure for that continuation is USD 3.342488, below USD 4.
The original terminal run, ledger and frozen expectations were not reopened or reset.
An unpaid continuation launch first hit an evidence-reference collision; immutable
storage rejected it. The fixture launcher now allocates each seed evidence reference
within its conversation. No production guard was weakened.

### Local browser journeys

All three formerly skipped real-HTTP browser journeys passed individually against
isolated PostgreSQL/Dapr and synthetic IAM/model/source adapters:

| Journey | Exact command in web | Result |
| --- | --- | --- |
| Consent | `npm.cmd run test:browser -- consent-local.spec.ts` | 1 passed, 9.3 seconds total |
| Research | `npm.cmd run test:browser -- research-local.spec.ts` | 1 passed, 18.4 seconds total |
| Final brief, history, relogin, revision and Workbench | `npm.cmd run test:browser -- final-brief-local.spec.ts` | 1 passed, 28.5 seconds total |

The original 22-pass regression and these three fixtures provide local coverage
of all three gates; this is not real-IAM browser UAT. Initial attempts failed because
servers/workers started before migrations and distinct synthetic worker compositions
shared a dispatcher. The latter produced `VERSION_INCOMPATIBLE` and `SYNTHETIC_ONLY`
failures. Fresh fixture databases, completed migrations and sequential dedicated
worker compositions resolved the launcher errors. Failed Playwright contexts and
successful screenshots are retained privately. No test assertion or production
behavior was changed. Owned browser runner/sidecar containers are stopped.

### Semantic continuation, CI and financial conclusion

**Paid semantic testing stopped on a material reconciliation objection.**
One of eight frozen occurrences completed; one was rejected and cancelled; six
remain unrun. No post-correction paid semantic test or Signal-continuity acceptance
is claimed. The owner-authorized credit retry did not waive the material-stop rule.

| Occurrence / run | Actual result |
| --- | --- |
| A disclosure, `res_4c57aba816506d3bfd3649564bc7efb7` | Independent research **QUALIFY**, no material issues; final fidelity **ACCEPT**; World **COMMITTED**; one immutable brief; canonical unchanged; exact settlement, USD 0.092658 |
| A mirror, `res_da9ef9d2ae3b4947207fc4793d9acb44` | Current source recognized repetition/common origin, but World query returned zero matches and proposal omitted an available comparison with historical reporting. Independent review **REJECT**, one **MATERIAL** historical-reconciliation/change-explanation issue. No World commit or brief. Runtime **CANCELLED** at revision 23; USD 0.098340 settled plus USD 0.075130 unresolved reservation |
| A patch; B adult/child; C original/correction; D discovery | Not run after material stop; no pass or acceptance inferred |

The successful disclosure retained January publication/scenario dates separately
from October retrieval, with unknown effective time and explicit inability to infer
current patch status. The reviewer marked the empty retrieval checkpoint
UNASSESSABLE rather than inventing evidence. The final composition retained those
limits. This establishes one qualified accumulation path, not longitudinal quality.
The mirror review correctly prevented publication of an incomplete change account.
It identified that absence of retrieved World revisions did not erase the supplied
historical report and brief.

Root failure class: `plainto_tsquery` conjunctively required every term in a long
model-generated question, so extra investigatory vocabulary excluded a relevant
prior record. Correction `fb16578` ranks overlapping normalized lexemes before
recency, quotes all lexemes as data and retains every authority/version/rights/time
filter. Retrieval/tool attribution is now v0.2; narrative contracts remain v0.1.
No researcher/reviewer prompt, rubric, frozen case, acceptance expectation or
Agent #1 behavior was retuned. The model's omission of the historical comparison
remains an unresolved semantic acceptance issue; improved retrieval does not itself
prove that reconciliation is now reliable.

The correction passed **8 PostgreSQL World tests** in 27.59 seconds on a new
isolated database, including a generic long-question/partial-overlap ranking case,
no-overlap and operator-only negatives, exact-identity filtering and foreign-owner
denial. Full local FAST passed again: **1,069 Python tests**, **126 frontend tests**,
Ruff/format, mypy (190 source files), TypeScript and Vite build, child exit 0.
All five current output-schema digests equal those probed/executed before the fix;
no changed response schema requires another paid acceptance probe.

[Foundation 38728094222](https://github.com/suyog19/personalized-information-brief/actions/runs/38728094222)
on `fe930ec` passed: **1,069 Python / 126 frontend**, lint/format/types/build;
**359 PostgreSQL/Dapr integration and Runtime tests** (478.57 seconds), including
owned failure injection; hosted browser **23 passed / 2 dedicated-fixture skips**
(50.8 seconds); Foundation gate passed. Those two dedicated fixtures also passed
locally as recorded above. The hosted recurring timeout did not reproduce on this
candidate; that is not a root-cause resolution claim for earlier failures.
[Onboarding 38728094179](https://github.com/suyog19/personalized-information-brief/actions/runs/38728094179)
also passed. The final source/report head receives one separately budgeted
risk-routed verification, whose exact latest-head result is attached to PR #88.
No FULL dispatch, automatic failed-job rerun or merge is authorized.

| Accounting | USD |
| --- | ---: |
| Four settled schema probes | 0.015666 |
| Original settled semantic operations before quota failure | 0.057006 |
| Continuation disclosure, settled | 0.092658 |
| Continuation mirror, settled before material stop | 0.098340 |
| **Known model expenditure** | **0.263670** |
| Original quota-failure reservation, retained | 0.069816 |
| Cancelled next-step Runtime reservation, retained | 0.075130 |
| **Unresolved model exposure** | **0.144946** |
| **Total model expenditure plus unresolved exposure** | **0.408616** |
| Hosted CI allowance still conservatively held, including runners/storage | **1.000000** |
| **Combined upper bound with entire CI allowance** | **1.408616** |

Twenty successful provider calls used **67,830 input / 12,801 output tokens**;
one additional provider attempt returned the retained quota error. All successful
responses identify `gpt-6-sol`, default tier, no cache-write usage. Actual charges
are calculated from reported usage and the pinned USD 2/M input, USD 10/M output
tariff; provider invoice reconciliation remains separate. SDK retries were zero.
The cancelled next step had already reserved USD 0.075130 in Runtime/research
accounting but had not reached the recorded provider dispatcher. It remains
unresolved, not relabeled free or used to replenish the allowance. No ledger was
reset, no original failure removed, and no reserve release occurred.

The first hosted head consumed **16 rounded Ubuntu job-minutes**, USD **0.096**
at list price, including onboarding. GitHub's timing endpoint reported zero billable
milliseconds; account invoice/included quota is not independently established.
New PR caches observed: 406,978,131 bytes. The retained artifact is 3,694,724
compressed bytes and expires 13 January 2027. Storage and final-head job charges
remain within the held USD 1 CI exposure, not asserted to be zero. Final-head runner
usage and gate outcome are recorded on the PR without implying invoice settlement.

| Capability | Engineering / paid acceptance assessment |
| --- | --- |
| WLD-01 | Persistence and immutable qualified accumulation implemented; one real-model committed record and final brief demonstrated |
| WLD-02 | Authorized retrieval implemented; long-query recall defect found and corrected with unpaid evidence; post-fix semantic reuse unverified |
| WLD-03 | Exact-version reconciliation and independent veto implemented; **material historical reconciliation failure remains an acceptance blocker** |
| WLD-04 | Freshness/revalidation controls and fixtures implemented; funded aged/disputed end-to-end quality unverified |
| WLD-05 | Signal/Event continuity contracts and fixtures implemented; funded continuity/distinct-development outcome unverified |
| WLD-06 | Correction/revision/cancellation controls implemented; frozen correction scenario unrun |
| WLD-07 | Repetition recognized in model output, but incomplete historical change account rejected; end-to-end meaningful-change quality unproven |
| WLD-08 | Initial historical/source/retrieval distinction preserved; remaining effective/planned/correction/discovery scenarios unverified |

**Review recommendation:** ready for independent code/security/cross-boundary review
with the explicit material semantic blocker. **Not ready for owner functional
acceptance or formal WLD promotion.** Focused real-model reconciliation/reuse retest,
Signal continuity, the six unrun occurrences, real-IAM owner product acceptance,
financial reconciliation and independent human review remain outstanding. Global
sharing and organization-private ingestion remain deferred. No newly discovered
unauthorized disclosure, cross-owner reuse or publication-authority bypass is claimed;
the independent veto protected publication in the observed failure.


Private receipts are under `local-dev-private/cluster3-testing-20261015/` and
`local-dev-private/cluster3-continuation-20261015/`. Exact SDK wire inputs/outputs,
response/model identities, token usage, errors, original reservations, source text,
Runtime records, isolated database snapshots and digests remain outside Git.
The existing Microsoft atlas `integrity.json` edit remains byte-for-byte unchanged:
SHA-256 `156b2a299e2de523e47e724e285b8e2a133c950b6bfa620e99de9ca01f4f5e20`.

## Initial engineering delivery snapshot

The following sections retain the earlier candidate preparation evidence. Statements
about pending authorization, pushes and paid tests describe that initial snapshot;
the authorized follow-up above supersedes them.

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
