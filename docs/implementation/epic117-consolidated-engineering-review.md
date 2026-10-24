# Epic #117 consolidated engineering review — 24 October 2026

## Executive verdict

**READY WITH QUALIFICATIONS.** The nine Admin switches are implemented on one
shared settings facility. Independent cross-story review found no confirmed
Critical or Major defect. No production-code correction was required in this
review. The qualifications are existing capability acceptance limits and broader
verification still required before merge; they are not additional feature gates.
The owner should acknowledge the limits below before authorizing one consolidated
PR and its bounded hosted verification cycle.

This is local engineering readiness. Implementation, local fixture verification,
owner functional acceptance, real-model semantic validation and production
readiness are distinct. The first two have evidence; this review grants none of
the latter three. PIB remains an integrated development application.

## Exact baseline and provenance

- Worktree: `C:/Users/ADMIN/repositories/pib-epic117`.
- Branch: `feat/epic117-admin-capability-controls`.
- Reported production implementation: `9a7cba08d0e6be923bac15123eda03c2bfc05c86`.
- Final locally verified code/test candidate: `6325033752f164350d3bcc87612a46ef75a1046f`; the five fixture
  corrections are committed, with production source/migrations unchanged.
- Authoritative `main`, local `origin/main`, GitHub `main` and merge base agree:
  `158224de386fbf917005e3de37450d6b974dd537` (read-only GitHub check this review).
- First checkpoint `1ccfba58cf6588045ebd7686c0cfabdd3d12b41f` is an ancestor of
  the implementation. No merge or rebase separates the checkpoints.
- Final delivery includes five test-fixture corrections plus this report and its evidence manifest. Its exact commit
  is the commit containing this report, reported in the owner-facing checkpoint;
  the final verified code/test candidate is the exact SHA above.
- The pre-existing modification of
  `research-poc/search-provider-atlas/microsoft/integrity.json` remains unstaged
  and excluded. No related research-poc file entered the committed epic diff.

Read Epic [#117](https://github.com/suyog19/personalized-information-brief/issues/117)
and stories #118–#124 through GitHub, both checkpoint reports, associated tests,
migrations and evidence. Their planning-only authorization text is historical;
the owner's current instruction authorizes this bounded local review and commits.
No issue state/comment was changed.

Linear epic history, oldest first:

| Commit | Scope |
|---|---|
| `5133af1` | Shared Admin persistence; composition and recurring controls |
| `c533628` | Current independent source-operation admission |
| `32a8f78` | Internal retention separated from passage display |
| `df766ea` | Global acquisition and durable-content enforcement |
| `1ccfba5` | First checkpoint browser/backend evidence |
| `0da5891` | Migration and real Dapr recurrence/recovery verification |
| `ff244e1` | Remaining four controls and regressions |
| `9a7cba0` | Final evidence/report; LF normalization of new 0048, no SQL semantic change |

The base-to-reported-implementation diff contains **121 files, 7,677 insertions and 377
deletions**: README 1, documentation 12, retained evidence 15, migrations 5,
production Python 41, tests/fixtures 36 and web 11. This review changes five existing
fixture files (one newly changed relative to main). Final delivery contains **124
changed paths**, including this report and manifest; the final path inventory is
in [the consolidated manifest](evidence/epic117-consolidated-20261024.json).
The broad source diff is consequential enforcement and test wiring for these
seven stories; no unrelated feature, dependency, workflow or Agent #1 prompt
change was found. Historic migrations 0001–0044 are unchanged against main.

## Story status and nine-switch behavior

Every row is implemented and locally verified with deterministic/synthetic
fixtures. This is not a claim of new owner functional or semantic acceptance.

| Status | Consolidated assessment |
|---|---|
| Implemented | All nine controls and seven stories |
| Locally tested | Focused deterministic unit/API/SQL/frontend checks; reused exact-source browser, restart and Dapr evidence |
| Functionally accepted | Local fixture journeys witnessed; new owner acceptance not granted by this report |
| Semantically validated | No new real-model validation or benefit acceptance |
| Production-ready | Not claimed or authorized |

| Story / setting | ON | OFF / preserved boundary |
|---|---|---|
| #118 `allow_fetch_all_public` | Eligible public URL fetch without positive host grant | Existing source-specific authority |
| #118 `allow_inspect_all_public` | Eligible inspection without positive host grant | Existing source-specific authority |
| #118 `allow_store_all_public` | Bounded internal evidence retention without positive host grant | Existing storage authority; no unauthorized content in receipts/checkpoints/evidence |
| #119 `enable_brief_composition` | New eligible admissions can compose and publish after independent review | Research completion remains savable; no new composition or historical backfill |
| #120 `enable_recurring_monitoring` | Valid accepted schedules eligible for bounded dispatch | New activation/future dispatch suppressed; owner pause/completion/history retained |
| #121 `enable_world_knowledge` | Supported maintenance, retrieval and consumption | New use/updates denied; historical revalidation and retained knowledge preserved |
| #122 `enable_attention_intelligence` | Supported legacy selection and independent review | Ordinary research and separately enabled standard composition remain |
| #123 `enable_personalized_research` | Eligible context with explicit user consent and funded privacy/model authority | Ordinary nonpersonalized research; knowledge and user settings retained |
| #124 `enable_feedback_adaptation` | New eligible, consented, reviewed and funded feedback processing | Capture/history continue; new learning/adaptation denied; no old backlog on ON |

The flags are independent operational availability controls, not nine grants of
execution authority. Source operations still compose: acquisition that would
retain a response requires fetch, inspect **and** store authority, each supplied
by its current flag or an eligible existing source grant. Fetch/inspect ON with
store OFF and no storage grant conservatively refuses content acquisition.

## Cross-capability assessment

| Combination / risk | Verified behavior and evidence |
|---|---|
| All source flags OFF | Original documented source permissions remain usable; `test_public_source_operation_permissions.py` fallback case |
| All source flags ON / mixed states | All eight combinations across unrelated topics; positive grants unnecessary for corresponding ON operations; explicit denial/expiry still wins. Unit source-operation/acquisition and PostgreSQL public-permission suites |
| Fetch/inspect ON, store OFF | No unauthorized durable response body, retained prompt, receipt, checkpoint or evidence; source-storage SQL fences include incoming receipts and crash gaps |
| Internal evidence versus publication | Original citation/factual brief allowed; copied passages require display permission. Passage-release unit/SQL tests and factual-brief browser journey |
| Composition ON, Attention OFF | Actual Composer/Fidelity path and factual cited browser publication remain available |
| Composition OFF, Attention ON | Unit real-execution test retains outcome without brief; persistence test retains completed research and refuses later backfill |
| Disable during composition | Stops subsequent Fidelity/publication; completed research persists; financial receipts retained |
| Recurring OFF / one shot | Only recurring admissions/dispatch denied; ordinary research remains available. Browser and admission tests |
| Recurring OFF then ON | ACTIVE/PAUSED/COMPLETED owner state and accepted plans retained; current owner/funding/source checks still apply; bounded latest-only recovery and stable occurrence IDs |
| World OFF | Ordinary research continues; retained revisions and authorized historical validation remain; no new World-derived writes |
| World ON / revoked source | Supported no-feature-reference update/retrieval works; original owner/source checks and dependency invalidation remain. World continuity withdrawal regression prevents reuse after revocation |
| Personalization Admin ON, user OFF | Disabled context; no personal binding or model-context injection. Existing consent/generation and unit fallback tests |
| Personalization Admin ON, user ON | Eligible funded context may bind; SQL valid/mismatched/consent-loss completion cases in prior final checkpoint remain applicable |
| Personalization Admin OFF, user ON | Ordinary research, no new personal-derived storage; historical knowledge retained; SQL no-context completion with existing financial ref |
| Adaptation OFF | Feedback capture/read succeeds; no learning or Attention feedback backlog. SQL capture-era/disable/re-enable cases |
| Adaptation ON | Financial configuration, consent, source/privacy generations, independent learning review remain; new capture-epoch eligibility required |
| In-flight advanced disable | Consequential writes recheck current settings/dependencies; known charges and ambiguous dispatch identities survive; exact already-committed recovery uses no fresh model call |
| Unavailable settings database | No cached permissive value: lookup error denies new permission; source-dispatch failure regression and shared uncached reader |

New research pins optional component versions in immutable Start input using
`research_capability_snapshot` / `component_versions`; accepted programme and
Runtime envelope fingerprints are preserved. Old feature references remain for
historical attribution, not duplicate enablement for new supported execution.
Personalization references still bind real funded model/privacy authority;
FeedbackConfiguration still binds actual ceilings and ledgers. These are legitimate
financial controls. No new spending authority comes from a toggle.

## Shared database, API and UI

One `admin_capabilities` singleton, `admin_capability_audit`, `CapabilitySettings`,
`PostgresCapabilities`, `/api/v1/admin/capabilities` GET/PATCH and existing Provider
Administration UI serve all nine fields. All default OFF. Strict Boolean input,
closed schema, current authenticated ADMIN checks, non-admin denial, 409 stale
version handling and atomic rollback on audit failure are tested. User-supplied
roles are not trusted. Audit UPDATE/DELETE/TRUNCATE is prohibited.

Current reads are uncached. Short PostgreSQL SHARE fences serialize consequential
admission/content writes with Admin UPDATE; no external provider call holds the
settings lock. Owner pause/completion stays possible while availability is OFF.
Application-login tests exercise column grants, singleton protection, immutable
audit and migration reapplication. This is application-authorized administration;
the ordinary database login is not itself a separate human Admin identity.

| Migration | Additive responsibility |
|---|---|
| 0045 | Five OFF defaults, singleton and immutable audit |
| 0046 | Revoke broad app/PUBLIC privileges; grant reads, allowed column updates and audit insert; reapplied after bootstrap grants |
| 0047 | Accepted-plan validity retains original authority; current recurring activation/dispatch guards |
| 0048 | Four OFF defaults; feedback capture epoch; Attention consumed dependencies; World and personal completion guard corrections |
| 0049 | Four additional column grants, reapplied after 0046 |

Fresh initialization and pre-epic upgrade fixtures create new databases, seed
historical programme/source/permit bodies, apply 0045–0047 and then through 0049,
verify defaults, actual `pii_app` updates, immutability and reapplication. The
historical seeded bodies/fingerprints are checked unchanged. Existing actual
container restart evidence records byte-equal canonical digests of all nine
settings, audit, programmes and SourcePermits. No owner DEV database was used. The task-owned PostgreSQL container was returned
to its original stopped state after testing; its volume and the new review
database/financial fixtures are retained.

## Verification evidence and limits

The two checkpoint totals overlap and are **not summed**. First-checkpoint 431
unit / 94 unique SQL cases describe that earlier increment. Final-checkpoint
278 unit / 78 SQL/API / 25 frontend / 2 browser / 1 Dapr describe its selected
commands. All recorded final source SHA-256 entries matched the initial reviewed worktree
before the test-only corrections below. Production source remains unchanged.
Unchanged final browser/Dapr/restart evidence is reused instead of rerunning it
to increase counts. Earlier failures remain in their original reports.

New consolidated commands/results, exact suite paths and inventories are recorded
in [the manifest](evidence/epic117-consolidated-20261024.json). Newly run:

- Focused unit suites: **384 passed**, zero failed/skipped.
- Focused PostgreSQL/API suites: **119 distinct cases pass**, zero unresolved or
  skipped. The first authenticated run passed 71 / failed 16; the corrected World
  and shared-fixture run passed 69, including all 16 failures. These runs overlap
  on 37 case IDs: `87 + 69 - 37 = 119`, with the latest result per case retained.
- CapabilityAdmin, ProviderAdmin, BriefFeedback, Monitoring Vitest: **29 passed**.
- Ruff check and format check: **PASS**, 276 source/fixture files, plus all 77 changed Python paths, checked for format.
- `mypy --platform linux src`: **PASS**, 274 source files.
- `npm --prefix web run build`: **PASS**, TypeScript and Vite.
- Independent review's 120 unit passes overlap the 384; do not add them.

The initial consolidated SQL invocation omitted the task password: **87 connection
failures**, before application assertions, not implementation failures. Its JUnit
is retained privately. The corrected invocation uses only credentials from the
labelled task-owned container and a new task database, with no password output or
committed credentials. The authenticated broader run then passed 71 and failed
16 World cases. These exposed test fixture defects omitted by the earlier selected
checkpoint commands: tests changed only the Runtime snapshot while immutable
launch metadata now governs versions; schema 23/24 setup also used modern adapters
requiring absent Admin tables. Five fixture files now admit historical versions
before launch, assert exact Runtime agreement, and seed old-schema rows through
enabled SQL guards. Rejection/publication assertions remain intact. The affected
World suites and shared integrated fixture passed all 69 cases in 350.03 seconds;
final results and unique case reconciliation are in the manifest. Existing Dapr packaging FutureWarning remains unchanged.

Full repository suites, fresh-clone readiness, real Platform DEV IAM, real-provider
execution, paid semantic/benefit evaluation and sealed Holdout were **not run**.
No PR-preflight/readiness workflow was run. Broader FAST/INTEGRATION/cohort checks
belong to the separately authorized PR cycle.

`git diff --check` diagnoses 64 CRLF/trailing-whitespace lines in the retained
first-checkpoint `global-source-verification.json`; no other path fails that check.
This review preserves that historical evidence byte-for-byte. It is a nonblocking
artifact hygiene qualification, not a runtime defect.

## Reused real browser, restart and Dapr observations

The [final checkpoint report](epic117-remaining-admin-controls.md) and
[manifest](evidence/epic117-remaining-20261024/final-verification.json) record two
actual Chrome journeys against the built app, real Product API, ResearchExecution,
Composer, source inspector and isolated PostgreSQL. Authentication, models and
HTTP/DNS are controlled synthetic fixtures; browser dispatch uses RuntimeService
directly. This is not actual Platform DEV IAM or live provider acceptance.

Reviewed screenshots show the nine-switch interface, saved values and grouped
descriptions. Assertions cover save/reload, server restart, conflict refresh,
non-admin denial and expiry. The backend journey proves source evidence ON/OFF,
composition ON/OFF without historical backfill, factual publication without copied
passages, schedule owner-state preservation, feedback capture OFF and World
commit ON followed by ordinary research OFF. Browser audit: seven completed
executions, one foundation CREATED fixture, one committed World revision, one
feedback record, five non-display SourcePermits, zero unknown receipts/unsettled
simulated operations. The screenshot alone does not establish these assertions.

The behavior fixture's personalization settings endpoint is unavailable and
adaptation funding is absent; its zero adaptive dispatches do not prove successful
ON adaptation or user-consent UI acceptance. Those controls have unit/SQL evidence.
This is an explicit browser coverage limitation requiring owner acknowledgement.

The real Dapr 1.18.4 final test passed in **34.34 s** against task-owned PostgreSQL,
placement, scheduler and sidecar, read-only source mount and synthetic model/source
data. It covers OFF admission/dispatch, worker restart OFF, ON latest-only resume,
no duplicate dispatch, accepted plans, owner pause and simulated settlement.
Due occurrences during OFF are preserved without dispatch; recovery marks older
misses with bounded bookkeeping and admits only the latest eligible occurrence.
An explicit scheduler/worker sweep is required; flipping the flag launches nothing.

## Independent cross-story review and dispositions

Independent agent `independent_review`, which did not author this implementation,
reviewed exact `9a7cba08` against `158224d`. It inspected shared Admin/Platform,
source rights/publication, Runtime/recurrence, World historical access, Attention,
feedback/personalization privacy, SQL concurrency and financial/IAM protections.
It found **0 confirmed Critical / 0 confirmed Major** issues. Its focused command
passed 120 overlapping unit tests; it did not execute database/browser tests.
No production finding required an exception, redesign or owner decision on new
architecture. The parent SQL run subsequently found the World fixture defects
described above; the agent prepared test-only corrections and the parent reviewed
their source and ran the affected suites. These test defects are resolved only by
the final passing rerun, not by the earlier no-production-findings opinion. This is independent agent
review, not human approval in the five capability lanes. Earlier checkpoint findings and their fixes remain documented
in the two original reports; they are not new findings counted again here.

## Qualifications, compatibility and outstanding defects

No confirmed blocking implementation defect remains from this consolidated review.
Before PR creation, acknowledge these existing limits:

1. Experimental Attention `communication_meaning_version="v0.1"` remains denied by
   `ResearchProgram.execution_supported`. Historical finding-reference admission
   and prompt-attribution repairs plus separate functional/semantic acceptance are
   still needed for that route. ON enables supported legacy selection only.
2. Feedback effectiveness remains unproven; Cluster 5 Gate C/D, C5-BM/C5-BE limits
   remain. The switch does not satisfy those gates or establish benefit.
3. World remains within accepted bounded development/source/evaluation constraints.
   Personalization requires actual consent and funded privacy/model configuration;
   paid personalized discovery remains unsupported.
4. Synthetic engineering tests do not establish live IAM/provider semantics,
   fresh-clone readiness or production suitability. Browser consent/adaptation
   coverage and historical JSON whitespace limitations are stated above.

The source acquisition guards retain HTTPS/DNS/SSRF, robots, redirect/access,
explicit restriction, retention and provenance rules. No blanket quotation licence
is fabricated; deterministic passage screening is a versioned overlap veto, not
semantic plagiarism validation. Original immutable evidence, programme history,
accepted plans, source/owner checks, consent/generation/restore fences, independent
evaluation and publication vetoes remain. Known costs and uncertain attempts retain
their original ledgers/identities; disablement is not zero-cost settlement.

## Proposed single PR / hosted verification budget — not authorized

Read-only recent job measurements, retrieved this review:

| Run | Measured jobs | Elapsed / rounded job-minutes |
|---|---|---|
| [39962334564](https://github.com/suyog19/personalized-information-brief/actions/runs/39962334564) | Scope 8s, web 54s, Python 117s, cohort 399s, integration 1299s, gate 3s | 31.33 / 34 |
| [39962334816](https://github.com/suyog19/personalized-information-brief/actions/runs/39962334816) | Onboarding 17s | 0.28 / 1 |
| [39931837853](https://github.com/suyog19/personalized-information-brief/actions/runs/39931837853) | Scope 7s, web 39s, Python 114s, cohort 439s, integration 1787s, gate 3s | 39.82 / 43 |

The latest complete cycle therefore used **35 rounded runner-minutes including
onboarding**; the preceding Foundation run used 43 before onboarding. Integration
has approached its 30-minute limit, and an earlier run `39954055964` timed out;
successful local checks do not promise hosted success. Allow roughly **40–48
runner-minutes** for this larger diff's one verification cycle.

Current configured job timeouts total **62 minutes** (scope 2, Python 5, web 5,
integration 30, cohort 15, gate 2, onboarding 3). Propose a hard planning ceiling
of **70 Linux runner-minutes / USD 0.50 total** for one consolidated ready-PR
cycle: at the [published Linux x64 rate of USD 0.006/minute](https://docs.github.com/en/billing/reference/actions-runner-pricing),
70 minutes is USD 0.42, leaving USD 0.08 for artifact/storage/accounting margin.
This is a conservative gross estimate, not an invoice or reliance on free quota.

After separate owner authorization: publish this existing branch once, open one
epic PR against main, allow its selected FAST Python/web, complete INTEGRATION,
cohort/browser, Foundation gate and onboarding checks. Obtain the five review-lane
and cross-boundary human reviews before merge. No automatic rerun, extra head
push, manual FULL, model/search/provider work or deployment is included; stop for
decision on failed checks or budget pressure. The local review itself created no
PR/draft, push, merge/rebase, hosted run, paid call or owner-resource mutation.
