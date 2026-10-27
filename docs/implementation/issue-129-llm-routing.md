# Issue #129 implementation and acceptance record

Baseline: `00cc6b01335c930124d409ee83570e72f7efab46`, current main on 26 October 2026.
Branch: `feat/llm-provider-selection`. Final implementation revision
`7a4d5efa8649cd3e6d583b668ad10b27d07b69ed` is installed in owner-approved local DEV
at schema revision 51. Engineering verification, independent Gate A review, manual
browser verification and the separately authorized Development comparison are
complete. The comparison retains two Sonnet semantic/contract failures; it does
not establish model equivalence or formal owner product acceptance. No hosted CI,
push, PR, merge or reserve release has occurred.

The dated sections below preserve earlier installation and stopped-pilot states.
Their pending-decision statements are historical; the final outcome follows.

## Final outcome — 27 October 2026

The owner approved the 8,192-output-token / 11-Sonnet-attempt amendment while
retaining the original USD 10 / 30-attempt aggregate ceiling, all charges and all
uncertain reservations. The remaining six Sonnet controls, seven Opus controls
and one OpenAI return probe then completed. No paid search, hidden retry, prompt
retuning, corpus change, reserve release or replay of stopped operations occurred.

| Model | All attempts / completed | Known actual USD | Held USD | Seven-control eligible outcomes | Seven-control cost USD | Latency min / median / max (s) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| gpt-6-sol | 8 / 8 | 0.121568 | 0 | 7 / 7 | 0.095052 | 2.434 / 10.945 / 16.001 |
| claude-sonnet-5-5 | 11 / 8 | 0.224654 | 0.354310 | 5 / 7 | 0.224044 | 4.031 / 14.289 / 21.663 |
| claude-opus-5-5 | 7 / 7 | 0.441668 | 0 | 7 / 7 | 0.441668 | 3.267 / 19.199 / 24.043 |

Totals: **26 attempts, 23 completed, three failed; USD 0.787890 known actual +
USD 0.354310 held = USD 1.142200 inclusive exposure**. All original STOP files,
ledgers and reservations remain unchanged. The held amounts are two HTTP 400
reservations (USD 0.119552 each) and one truncated-output reservation
(USD 0.115206). An HTTP status does not prove absence of a charge.

Catalog `llm-catalog-2026-10-26-v1` and tariff
`llm-standard-global-2026-10-26-v1` remain pinned. Reference USD per million input /
output tokens: OpenAI and Sonnet 2 / 10, Opus 4 / 20; the contract records official
sources and cache rates. Prices were rechecked on 27 October. Retained private run
identities under the existing `live-funding-20261024` accounting mount are
`issue129-development-pilot-sealed-20261026`, `issue129-diagnostic-20261027`,
`issue129-schema-diagnostic-20261027`, `issue129-pilot-v2-sealed-20261027` and
`issue129-pilot-v3-8192-20261027`. Their plans, responses, operation IDs, allowance
receipts, errors and STOPs remain private. Final content-free finance and unbilled
validator-replay reports are retained in the original checkout's ignored
`local-dev-private/issue129-capacity-proposal-20261027/` directory. No provider
response body, credential or private user record is added to Git.

The seven unchanged authored Development controls cover supported synthesis,
missing measurement, positive research review, rejection of invented zero,
composition, faithful Fidelity and rejection of strengthened causality. Actual
production validators were replayed without provider calls. Sonnet's
missing-measurement synthesis was withheld because its briefing did not preserve
every exact finding claim; its strengthened-causality Fidelity response said
REJECT but lacked known input citations. These remain failures, without special
cases or retuning. OpenAI and Opus passed all seven controls. Generated composition
passed its content validator but was not independently reviewed or published.
All compared responses have provider IDs and zero reported cache reads/writes;
live discounted-cache behavior is unproven and covered only by deterministic tests.
OpenAI controls used a 4,000 output limit; the amended Claude controls allowed
8,192, including provider reasoning. This limits direct cost/latency comparison.
This small component study does not prove integrated longitudinal quality,
statistical equivalence, Validation/Holdout performance or formal owner acceptance.

Authenticated real-DEV ADMIN actions demonstrated OpenAI → Sonnet → Opus → OpenAI
with SDK-level receipts and no restart during that sequence: runtime `9b12301`
started at 05:05:21.994648483 UTC before all final switch attempts. Eight durable
active-selection audit rows have actors, prior/next state and increasing versions.
The saved final configuration is OpenAI `gpt-6-sol`; Anthropic retains
`claude-sonnet-5-5`, enabled status, its independent USD 5 informational setting
and configured credential. OpenAI is also enabled/configured with USD 5.

At 05:34:46 UTC the final reviewed runtime `7a4d5ef` replaced `9b12301` using the
existing guarded image-only installation. No migration or paid call ran. Every
historical non-audit row digest and audit prefix, private configuration/ledger
hash, mount and supporting container was preserved; no retention purge occurred.
Schema remains 51, active/outbox counts are zero and recurrence is OFF. Own
`pii-dev-workload` credentials were refreshed in memory through the existing source;
expiry is 06:34:32 UTC. Web and `/healthz` return 200; unauthenticated tracking
returns 401. The authenticated Admin page refreshed the saved OpenAI selection
and both configured credential statuses after installation. Private screenshot:
`.local/issue129-final-provider-state.jpg` in the original IDE checkout.
All 259 installed production Python files match the candidate byte-for-byte;
the existing Docker allowlist intentionally excludes 27 evaluation modules.

Runtime image: `pib-issue129-runtime:7a4d5ef`, image ID
`sha256:b1cdd29ea781ae8a9c2239b6b31c834c7de762b58260d5ca62ea34b24cfc6fce`.
Web remains `pib-issue129-web:9344af6`; no subsequent web source changed.
On operator restarts retain the complete recorded Compose override chain,
including the final image override in
`local-dev-private/issue129-final-install-20261027/diagnostic.override.json`.
The private installation receipt records the full effective chain; a bare launcher
restart would select older images. Do not discard financial history to restart.

### Final engineering and independent challenge

The paid comparison used runtime `9b12301` / `anthropic-wire-schema-v2` with the
versioned catalog and tariff below. Subsequent strict JSON decoding rejects
non-finite encoded numbers, preserving the same wire schema/hash. Final review
fixes add explicit CLI tariff binding and retain optional cache/effort details on
failed receipts. They change neither paid prompts nor financial history and were
verified unpaid; no repeat paid comparison is claimed for these narrow fixes.

At `7a4d5ef`, `python -m pytest tests/unit tests/evaluation -q` passes **3,141**, with
67 platform/prerequisite skips and two existing serializer warnings (100.04s).
`python -m ruff check src tests dev.py scripts/issue129_development_pilot.py` passes;
the corresponding format check passes for 597 files. `python -m mypy --platform
linux src` passes for 286 source files. Candidate `PYTHONPATH` was explicitly set;
the source schema generator and frozen evidence were not changed. Relevant earlier
PostgreSQL, Dapr, Linux credential-store, Vitest, TypeScript, Chrome and packaging
checks are attributed below; those suites were not all repeated after the narrow
CLI/receipt fix. Fresh dependency installation, exhaustive integration failure
injection and latest-head hosted Foundation remain unrun.

The owner-authorized separate read-only review agent
`/root/issue129_independent_review` initially found two P2 gaps at `13602e9`: missing
standalone CLI Anthropic tariff binding and missing cache/effort fields on failed
receipts. Both are fixed in `7a4d5ef`. Re-review reports **Gate A PASS**, 80 focused
tests passing in 15.72s, no regression or unresolved critical objection. Its five
lanes covered Research Intelligence, Evidence & Independent Evaluation, Ongoing
Fulfilment, Relevance & Personalization, and Product & Platform. The reviewer
changed no files and accessed no private data, credentials, network or paid API.
This independent architecture challenge does not substitute for owner acceptance.

### Issue acceptance criteria — engineering evidence

| # | Criterion | Result and evidence |
| --- | --- | --- |
| 1 | Independent configuration, one active pair, restart durability | PASS: API/UI/PostgreSQL and browser restart tests; real DEV settings preserved through final runtime replacement. |
| 2 | Provider allowlists, authority, readiness and concurrency fail closed | PASS: catalog/Admin/CAS/credential/store/selector negative tests; unsupported storage and absent credentials do not dispatch. |
| 3 | Switch without restart, SDK evidence, safe pinned work | PASS: final real sequence above, response/attempt identities; routing tests and PostgreSQL in-flight receipt witness; incompatible programme pins stop. |
| 4 | All live paths and publication boundaries | PASS: inventory below, selector/composition regression and PostgreSQL/Dapr research/composer veto tests. Historical standalone experiments remain explicitly outside scope. |
| 5 | Strict schema, bounded transport, safe failures | PASS: wire-v2 live typed outputs, original validators, refusal/truncation/rate/auth/schema/network/timeout synthetic tests; three paid failures retained. This does not mean every semantic output passes. |
| 6 | Tariffs, usage, funding and versions | PASS for implemented contracts: finite explicit binding, cache/effort accounting, inclusive reservations and pin tests; pilot conservation above. No real cache-hit claim; provider budgets remain informational. |
| 7 | Rotation/removal/disable, no secret disclosure | PASS: credential/selector/echo tests, Linux secure-store tests; owner entered real key through status-only UI. No real key rotation was performed for the study. |
| 8 | Migration/defaults/grants/backward compatibility, tests, manual browser | PASS for local scope: recorded isolated migration/grants/API/UI/unit/integration/browser checks plus authenticated DEV manual switching/refresh. Latest-head hosted CI and clean dependency install remain unrun. |
| 9 | Separately authorized real comparison | COMPLETE WITH ADVERSE RESULTS: all three models compared under amended USD 10 / 30 ceiling; Sonnet 5/7, others 7/7. No equivalence or broader semantic acceptance claim. |

Implementation and the issue's bounded local demonstration are complete. Formal
owner product acceptance, any publication/longitudinal study, hosted CI and
integration/merge are separate decisions; no acceptance or merge is fabricated.

The [selection contract](../contracts/llm-provider-selection-v0.1.md) specifies the
configuration, wire schema, failure and accounting boundaries. Existing financial
authority and Agent #1 behavior remain intact. No new package dependency is added.

## Call-path inventory

| Capability | Live entrypoint | Routing and pin behavior |
| --- | --- | --- |
| Understanding / intent formation | runtime_server → compose_durable → IntentExecution → DurableModelGateway | Fresh generic admissions resolve DB provider/model; raw selector revalidates each attempt |
| Intent presentation / Fidelity | product_api → ModelIntentPresentationRenderer / Fidelity | Request or reconciler scope binds selection; key/version includes provider/model; next call fences a switch |
| Conversations / focused investigations | configure_conversations → ConversationExecution / ResearchExecution | Shared approved allowance and exact conversation programme pin; incompatible selection stops |
| Adaptive research / synthesis | compose_research → ResearchExecution | Programme provider/model pin plus DB selector; search is separate |
| Independent research evaluation | ResearchExecution → research review capability → shared ModelPort | Same attempt fence, independent prompt/verdict and deterministic publication veto retained |
| Attention / relevance / world review | ResearchExecution and attention adapters → durable model | Same programme and Runtime pin; no alternate OpenAI branch |
| Final brief composition / Fidelity | BriefComposer / BriefFidelityReview → durable model | Existing approval, evidence and rights gates; same raw dispatch selector |
| Feedback / immediate and reflective learning | product_runtime → FeedbackExecution / KnowledgeLearningExecution | Fresh generic admissions resolve selection; existing inclusive grants remain binding |
| Privacy / minimization / sanitization | LocalKnowledgePrivacy and guarded nested ModelPort | Attempt-local scope or owning programme pin; same funded provider, no standalone vendor client |
| Recurring / background fulfilment | Runtime reconciler → admitted ResearchExecution | Existing programme remains pinned; future calls reject an incompatible selection |
| CLI / semantic evaluations | configured_model / authorized_evaluation_model | Explicit allowlisted provider/model pins; historical composer evaluation defaults stay OpenAI; fresh Claude evaluation requires explicit tariff arguments |

Vendor client construction is confined to the OpenAI adapter and the Anthropic
Messages adapter. Anthropic uses HTTPX directly, with no hidden SDK retry layer.
The historical DatabaseControlledOpenAI import is an alias to the neutral selector;
production composition uses DatabaseControlledModel. Historical standalone study
scripts are not repinned or granted new authority.

## Requirement / scenario / evidence matrix

| Requirement | Critical scenario and prohibited outcome | Evidence |
| --- | --- | --- |
| Independent settings / active pair | Configure both, switch away/back, restart; never lose the other model/budget | ProviderAdmin Vitest; provider-admin browser restart; active_llm_configuration PostgreSQL tests |
| Closed catalog and ADMIN authority | Cross-provider model, arbitrary model, stale selection, USER claim; no unauthorized configuration or call | Batch/unit security tests; PostgreSQL CAS/privileges; browser USER denial |
| Raw routing | One ModelPort OpenAI → Claude → OpenAI; no old-provider or fallback request | test_llm_transport_routing uses real OpenAI SDK and Anthropic HTTP code with synthetic HTTP transport |
| Pins / tariffs / revocation | Change provider/model, remove or rotate key, disable; no incompatible subsequent dispatch | test_llm_provider_selection; operator dispatch; credential rotation tests |
| Schema fidelity | Recursive/open JSON, original bounds, extra keys and wrong wire types; no weakening of local validation | test_anthropic_schema; test_anthropic_model |
| Financial evidence | Refusal/truncation/schema rejection/echo after usage; preserve known numeric receipt, never rejected content | Anthropic adapter tests; shared durable receipt tests |
| In-flight switch | Switch while a request runs; do not lose original fee receipt or rewrite its identity | PostgreSQL test_switch_during_attempt_preserves_original_durable_receipt |
| Secure storage | Environment non-editable; encrypted backend missing/corrupt; never fall back or echo a key | Existing Linux SecretStore/bootstrap/rotation tests, extended identity allowlist and credential audit migration |
| Product / publication boundaries | Existing research, evaluator, composer and ownership vetoes continue working | Existing unit/evaluation and targeted PostgreSQL/Dapr suites |

## Verification and limits

Native verification uses `.venv-ci/Scripts/python.exe` (Python 3.11.9). Windows
PostgreSQL tests use WindowsSelectorEventLoopPolicy, as required by psycopg.
Migrations and actual pii_app grants run only on the owned disposable PostgreSQL
container `pib-issue129-test-postgres`, with synthetic TEST credentials and databases.
No existing DEV container, credential volume, user record or financial ledger is edited.

Linux checks mount candidate src/tests/migrations and set `PYTHONPATH=/app/src`.
Initial Docker commands omitted that override and loaded the installed baseline;
those results are not candidate evidence. Initial Runtime setup also lacked full
migrations and later the public config/source-directory fixture mount. These failed
setup attempts were retained; fixes affect only the test command, not application
admission, queue limits, corpus or publication behavior. The final candidate commands
include the source override and tracked public config mount.

The first broad Python run exposed preflight fixtures missing the new active-selection
interface. Later historical-freeze checks detected additions to the domain schema
module. Wire registration/accounting was moved to a separate module, restoring the
original domain schema file byte-for-byte. Archived manifests, corpora, prompts,
answers and paid-dispatch gates remain unchanged; the 95 focused freeze tests pass.

Manual Chrome inspection used the isolated `tests.provider_admin_server` at loopback,
synthetic ADMIN login, and a no-model TEST fixture: staged OpenAI and Claude models,
independent enablement/budgets, dummy credential addition, provider switching, save,
reload/reauthentication and retained settings. The page exposed status only; the
submitted dummy value was cleared. Automated Chrome additionally verifies actual
server restart and USER denial. This is unpaid UI acceptance, not real DEV IAM or
semantic quality acceptance. Screenshot: `web/test-results/provider-administration.png`.

Self-challenge identified and corrected stale selector composition, schema incompatibility,
projected-schema reservation size, missing fee evidence, and receipt persistence during
a switch. A final concurrency check also requires the observed target-provider revision
when activating a provider; a concurrent model edit cannot silently change the selected
pair. This is author self-review, not an independent architecture/security review.
Cross-boundary review is recommended across Research, Evidence/Evaluation and Product/Platform.
This initial self-review did not establish independent Gate A PASS or owner
functional acceptance. The separate final challenge is recorded above.

### Recorded engineering checks

Main implementation revision: `f85292db0d423c192dfe9dc82fc339118fa4f8ad`.
Follow-up revision: `1b1c06799090b7f9eb9e4805a495c5a87280acc8`, retaining OpenAI
cached-input counts and fencing the target-provider revision during activation.

| Check | Recorded result |
| --- | --- |
| Ruff check / format, src and tests | PASS |
| mypy --platform linux | PASS, 286 source files; native Windows default reports existing POSIX-only os APIs |
| Python unit + deterministic evaluation, follow-up revision | 3,112 passed, 67 platform/prerequisite skips, two pre-existing serializer warnings; 188.02s |
| Clean detached checkout, focused adapter/schema/accounting/capacity/concurrency tests | 82 passed on the follow-up revision; dependencies reused from the Python 3.11 verification venv |
| Native selected PostgreSQL Runtime/research/learning/conversation/provider integration | 93 passed |
| Candidate Linux PostgreSQL/Dapr product, research and final-brief collections | 35 passed |
| Committed clean-checkout Dapr follow-up | Three passed; research-veto worker hit its existing 30-second startup deadline under concurrent QA, then passed alone in 15.67s; no deadline or code was changed to obtain a pass |
| Linux encrypted-store/bootstrap/credential/rotation unit tests with candidate source override | 57 passed |
| Vitest | 163 passed |
| TypeScript / Vite build | PASS |
| Chrome provider administration and credential workflow | Two passed; encrypted-store browser case skipped because its separate explicit URL was not configured |
| Python 3.11 sdist/wheel build | PASS using isolated build 1.6.1 / setuptools 84.2.1; the original verification venv's setuptools 65.5 was too old for the existing >=77 build requirement |

Targeted follow-up checks passed: activation CAS and batch PostgreSQL (4), OpenAI
cache receipt/adapter/transport (24), Linux encrypted-store PostgreSQL integration
(2), ProviderAdmin Vitest (12), and Chrome (2 passed, 1 prerequisite skip).
Full hosted Foundation,
exhaustive integration/runtime failure injection, clean dependency installation,
real DEV browser/IAM acceptance and paid model/schema acceptance are not claimed.

## Historical governed live acceptance — initial approved pilot stopped

On 26 October 2026 the owner explicitly approved the documented Development-only
pilot: USD 10 inclusive, at most 30 attempts across the three models, no paid search.
The owner selected “Approve pilot; I will specify account/environment and backend”.
This authorizes the scope and ceiling below. Subsequent owner decisions select
local DEV, approve installation and confirm that the Anthropic key is saved.
The owner subsequently selected the existing local DEV installation. Read-only
inspection identified project `pib-dev-eb623b6bf9eb`, Platform IAM account
`533267271027`, encrypted-file credential storage and installed revision `00cc6b0`.
The running workload session is expired; the configured own-account
`pii-dev-workload` source successfully answered STS identity on 26 October 2026.
The store initially contained an OpenAI record and no Anthropic record. The owner
subsequently saved the Anthropic key through secure Provider Administration; both
credential statuses are now configured. Credential values were not printed or
copied. See the stopped pilot record below; no reserve release has occurred.

### Owner-approved local installation

Built `pib-issue129-runtime:9344af6` and `pib-issue129-web:9344af6` locally from the
tested candidate. A private override changes only the `migrate`, `pii-runtime` and
`web` image fields; effective Compose comparison confirms all other settings,
mounts, volumes and services are unchanged. The owner then explicitly approved
installation. At 20:48:11 IST on 26 October 2026 both images were installed and all
six services were healthy. Additive migrations 0050–0051 applied successfully.
OpenAI remains active; Anthropic remains disabled and unselected. Existing own-account
workload credentials were refreshed in memory through the authorized source and
expire at 21:44:13 IST. Signed IAM authorization checks for the sole persisted
tracking owner passed context read, runtime start and research execution.

Pre-installation queues were idle; post-installation active/outbox counts remain
zero and recurring monitoring remains OFF. Every existing non-audit row digest
matches, with only the expected migration rows and disabled Anthropic row added.
Existing audit prefixes match and no retention purge occurred. Private configuration,
financial files, all mounts and the PostgreSQL/Dapr containers are unchanged.
All 259 installed production Python files match the reviewed source. Web and health
return HTTP 200; unauthenticated tracking returns 401. Runtime imports and the
built web image's TypeScript/Vite build pass without network access.

Private receipts are retained under
`local-dev-private/issue129-deployment-20261026/`. The first attempt stopped before
any mutation on an inaccessible Windows test-fixture link; the corrected preservation
scan and installation both completed. Retain the existing full Compose override
chain plus that directory's `deployment.override.json` on operator restarts; the
original launcher alone selects older images. No reset, funding transfer, historical
replay or reserve release occurred. The owner must enter the Anthropic key through
the upgraded secure Admin UI; never send it in chat. Live acceptance remains pending.

Preparing installation also exposed a Compose/launcher omission for environment
credentials. The follow-up passes `ANTHROPIC_API_KEY` only in the environment-backed
Compose path, blanks it under encrypted storage and strips it from ordinary launcher
inheritance, matching OpenAI. Launcher/verifier tests: 46 passed, 7 Linux-only skips;
Ruff/format pass. No runtime or UI source changed in this follow-up.

Development only; no Validation or sealed Holdout inspection. Compare exactly the
three catalog models using controlled, rights-cleared synthetic research observations
and existing intent/research/evaluator/composer/privacy/learning contracts. Retain
failures, intermediate artifacts, model/prompt/schema versions, both schema hashes,
provider response IDs, latency, usage, prices and unresolved exposure.

Approved ceiling: USD 10 inclusive, at most 30 single attempts (10/model), no paid
source discovery, max 48,000 total input bytes per attempt including wire schema and
provider overhead allowance, max 4,000 output tokens. Standard global tariffs above
give a conservative aggregate token exposure bound of USD 5.44. Use the existing
durable reservation/settlement and persistent allowance mechanisms, with the recorded
explicit approval and model-specific programme/tariff bindings. Reference prices
alone do not admit execution. No retries of ambiguous charged attempts or automatic
release of an uncertain reserve. Stop on credential echo, rights/privacy veto,
unverified tariff, incompatible schema/model, exhausted ceiling or unknown charge.

Use real signed DEV IAM and the developer's own authorized credential source; do not
copy sessions, keys or historical ledgers into a TEST identity. Owner confirmation
must identify the approved account/environment and scope before execution. API/schema
acceptance and quality equivalence remain unknown until that pilot passes. The
issue's live acceptance checkbox and overall closure remain pending authorized
environment selection, execution and assessment of the retained results.

### Prepared pilot runner

`scripts/issue129_development_pilot.py` defaults to unpaid preparation. It captures
seven requests from the existing ResearchAgent, ResearchReviewer and BriefComposer
using only authored Development fixtures: adequate and missing-measurement
synthesis; supported and invented-zero research review; supported composition;
faithful and strengthened-conclusion Fidelity review. Authored review seeds are
explicitly unbilled fixtures. Prompts, typed output classes, domain hashes, source,
catalog and tariff revisions are pinned. The largest captured wire-accounting
envelope is 34,295 bytes, below the approved 48,000-byte bound.

The intended sequence is OpenAI, Sonnet, Opus, then one OpenAI return probe: 22
single attempts if every phase completes. The approved maximum remains 30, at
most 10/model. Separate immutable local allowances partition the approved USD 10
as OpenAI 2.50, Sonnet 2.50 and Opus 5.00; they use the existing persistent
LocalAcceptanceBudget, not historical grants. The runner neither changes active
selection nor enables providers; those actions use the authenticated Admin UI.
Fresh signed IAM and the DB selector revalidate every attempt. It retains requests,
response IDs, versions, usage/cache/tier evidence, latency, both schema hashes and
failures privately. Any failed/unknown attempt stops the campaign without retries
or reserve release. OpenAI Standard cached reads use the verified discounted rate;
unknown tier/cache usage leaves the reservation held.

Preparation, Ruff and formatting pass. An unpaid container preflight initially
identified the launcher's read-only `/acceptance` mount; its failure is retained.
The runner instead uses its own directory in the existing writable `/live-accounting`
mount, with no mount change. The subsequent preflight safely refused the missing
Anthropic credential before creating any allowance, reservation or paid attempt.
The final sealed runner/plan must match before dispatch; retained preparation
attempts are never overwritten. Component results require semantic assessment and
do not independently prove integrated product acceptance or quality equivalence.

Unpaid preparation command (choose a fresh ignored output directory):

```powershell
.venv-ci/Scripts/python.exe scripts/issue129_development_pilot.py --output local-dev-private/issue129-pilot-<fresh-run-id>
```

Unpaid preflight inside the existing DEV runtime, after copying the sealed runner
and plan into a new private accounting subdirectory:

```sh
python /live-accounting/<pilot-directory>/runner.py --preflight --model gpt-6-sol --output /live-accounting/<pilot-directory>
```

`--dispatch` is the separately approved charge-bearing mode. Do not run it while
the key is absent, selection is incompatible or the campaign has a STOP receipt.

### Approved pilot result — stopped after Sonnet HTTP 400

Sealed plan SHA-256:
`61a568299c0f72c5ee0683980165ef203812a10a48d755614b0421360ee2e1bf`.
Runner revision: `ab32187374a6b47bf9d7228b06434167f30971be`; installed application
source remains the reviewed candidate `9344af6`. Private request/response receipts,
allowance identities, failed reservations and STOP remain in the existing writable
accounting mount's `issue129-development-pilot-sealed-20261026` directory.

| Model | Attempts | Outcome | Settled actual USD | Unconfirmed reserved USD |
| --- | ---: | --- | ---: | ---: |
| gpt-6-sol | 7 | All seven original typed outputs and deterministic reference/eligibility validators pass | 0.095052 | 0 |
| claude-sonnet-5-5 | 1 | First synthesis returned provider_http_400 after 653 ms; no output or usage | Unknown | 0.119552 |
| claude-opus-5-5 | 0 | Not dispatched after STOP | 0 | 0 |

Total retained exposure is USD 0.214604, including known actual and the unreleased
Sonnet reservation; eight of at most 30 attempts have been used. OpenAI latency
range is 2.434–16.001 seconds, median 10.945 seconds. All seven have provider response
IDs and zero reported cached-input tokens. Author assessment finds the two synthesis
outputs preserve trial scope and missing measurement uncertainty; independent
research review accepts the supported candidate and rejects invented zero with
cited objections. Fidelity accepts the faithful seed and rejects strengthened
causality. These are seven fictional component controls, not independent review,
integrated longitudinal acceptance or evidence of cross-provider equivalence.

The real ADMIN UI saved OpenAI → Sonnet → OpenAI without an application restart;
SDK-level evidence includes successful OpenAI receipts and the attempted
Anthropic request with both schema hashes. Sonnet successful schema/semantic
acceptance and the Opus comparison are NOT PROVEN. OpenAI is restored as active;
the owner's separate Anthropic enablement, budget, model and credential are retained.

The cause of HTTP 400 is unproven. The original adapter deliberately discarded
provider error prose; the available console workspace log had no matching Sonnet
entry. Public documentation and offline inspection show supported wire keywords,
zero optional fields and 16 unions after reference expansion, but do not establish
the rejection reason. No schema change is justified from this evidence. Do not
infer a billing error or a zero charge from HTTP status alone.

A local diagnostic improvement retains only allowlisted error type, validated
request ID and coarse error category. It never retains provider prose/body, changes
fee settlement, releases reserves or retries. Synthetic HTTP/error/transport tests:
32 passed; Ruff/format and targeted Linux mypy pass. It is separate from the
installed source until explicitly recorded as installed. Any new charge-bearing
diagnostic operation requires a decision after this campaign's STOP, preserving
the original eight attempts and USD 0.119552 unconfirmed exposure.

## 27 October resumed investigation

The owner explicitly requested resumption after the pause. The original STOP,
seven settled OpenAI calls and failed Sonnet reservation remain unchanged. No
historical charge is replayed or released. Investigation stays within the existing
aggregate USD 10 / 30-attempt approval, including retained exposure.

The IDE checkout was found on `main` and was left there; engineering continues in
the existing isolated `pib-issue129-clean` worktree on `feat/llm-provider-selection`.
Diagnostic tests reran against that worktree's source: 32 passed. At 10:15:44 IST,
the tested diagnostic-only runtime image `fbab88e` replaced `9344af6`. Schema remains
51; no migration ran. Effective Compose comparison admitted only the runtime image
change. All historical non-audit table digests and audit prefixes match, with zero
new retention purges. Existing private files, funding and uncertain reservations,
mounts, web and PostgreSQL/Dapr containers are preserved. Private installation
receipts and the required additional override are in
`local-dev-private/issue129-resume-20261027/`. Workload expiry is 11:08:23 IST.

A new basic-schema diagnostic is prepared as a distinct operation, rather than a
replay of the original synthesis: at most one request, 1,024 output tokens and
USD 0.05 within the aggregate approval. The unpaid preflight passed real signed
IAM, measured a 1,289-byte input envelope and verified original receipt hashes.
No new allowance or attempt was created. Execution still requires the authenticated
Admin selection path; the current browser session does not expose Manage providers.
The owner's Admin session is requested. This diagnostic has no product/publication
effects and will retain its own result/exposure without clearing the old STOP.

## 27 October v2 synthesis and capacity stop

The authenticated Admin session selected Sonnet without restart. A distinct basic
schema diagnostic completed with `{status: ready}`: 250 input / 11 output tokens,
1.991 seconds and USD 0.000610. A subsequent separate research-schema diagnostic
returned HTTP 400 with safe `invalid_request_error` / `structured_schema` metadata
and a request ID. Offline Draft 2020-12 validation passed for the original schema;
the provider log contains the successful basic request but no corresponding failed
schema entry. The precise provider compiler reason remains unknown.

Wire-schema v2 is a generic nullable-container representation change: nullable
object/array subtrees become JSON-encoded strings with their full original schema
and reachable definitions in descriptions. Unused grammar definitions are pruned.
Full original typed validation still follows decoding; no prompt/corpus, Agent #1
semantics, source rights or publication veto is relaxed. The synthesis grammar has
two expanded unions rather than 16. All seven pilot schemas pass offline JSON
Schema validation. Focused schema/adapter/transport checks: 42 passed; full Python
unit/deterministic evaluation: 3,126 passed, 67 skipped, two existing warnings.

Runtime `0155a07` was installed at 10:26:02 IST with the existing preservation
guards: no migration, no changed private files/financial history, all historical
non-audit row hashes and audit prefixes preserved, no new purge, and unchanged
mounts/web/PostgreSQL/Dapr containers. Retain
`local-dev-private/issue129-wire-v2-20261027/diagnostic.override.json` as the final
additional Compose override. Failed preflight preparations are retained: one
excluded the basic ledger filename from the opening count; another found Windows
newline translation in a runner seal. Both stopped unpaid, before any allowance
or model attempt. A fresh byte-exact continuation seals all previous receipt hashes,
subtracts prior exposure and counts from each model's allowance, and retains STOP.

V2 Sonnet synthesis for the supported comparison passed full local typed and
deterministic evidence/reference validation: 15,630 input / 1,407 output tokens,
14.289 seconds, USD 0.045330. Author inspection confirms scoped ten-hour/100-node
counts and throughput, explicit limitations and no universal safety inference.
This demonstrates this schema/fixture, not quality equivalence or every live schema.

The next missing-measurement synthesis reached 4,000 output tokens after 25.977
seconds (`provider_incomplete`) and was withheld. Reported input is 15,631 tokens.
Its full USD 0.115206 reservation remains held; no partial output is used, no call
is retried, and no remaining control or Opus attempt follows that STOP. OpenAI is
restored. Across all original/diagnostic/v2 attempts: 12 calls (OpenAI 7, Sonnet 5,
Opus 0), nine completed; USD 0.140992 known actual plus USD 0.354310 held exposure,
USD 0.495302 inclusive. Neither HTTP 400 reservation has been released.

The requested amendment is at most 8,192 output tokens per future attempt and
11 Sonnet attempts, retaining the original USD 10 / 30-attempt aggregate ceiling,
rights-cleared inputs, single attempts and all prior charges/holds. This is not
yet approved or executed. The original scenarios and rejection controls stay fixed.
The private amendment proposal seals every old STOP/ledger hash and remains
explicitly `PENDING_OWNER_APPROVAL` with dispatch disabled. Completion would use
six remaining Sonnet controls, seven Opus controls and one OpenAI return probe:
26 total attempts including all 12 prior attempts. At 48,000 input bytes and
8,192 output tokens per future call, conservative inclusive exposure is USD
4.231622 for that sequence; even the worst permitted remaining 18 calls under
the proposed per-model limits bound it at USD 5.477062. Both figures include all
old holds and round up to USD micro-units. The USD 10 ceiling is unchanged; these
calculations are proposal evidence, not permission to dispatch or release money.

A further local receipt fix preserves content-free ModelExecutionEvidence fee/usage
alongside the unchanged failed-call reservation, rather than losing the adapter's
numeric receipt. It omits the raw operation ref and output. Truncation diagnostics
now retain `incomplete` / `max_output_tokens` rather than `unknown`. Targeted
receipt/adapter tests pass (45); budget/continuation/capacity checks pass (66).
Neither old private ledger nor failed reservation is rewritten by this fix.
The complete suite after that fix passes: 3,127 unit/deterministic evaluation tests,
67 skips, two existing warnings (88.59 seconds); targeted Linux mypy and Ruff pass.
Runtime `9b12301` was installed at 10:35:32 IST using the same image-only preservation
guards. Schema remains 51, queues are idle, and every existing non-audit row/audit
prefix, financial file, historical reservation, mount and supporting container is
preserved. No paid call or reserve release accompanied installation. Append
`local-dev-private/issue129-receipt-20261027/diagnostic.override.json` to the retained
override chain on operator restarts. OpenAI remains the saved active provider.

## Rollback

Disable both LLM rows before reverting application
code to an older OpenAI-only build; otherwise old code would ignore active selection.
Retain additive migrations and audit/history. Do not downgrade SQL, delete receipts,
reset ledgers or automatically replay failed work. Re-enable only under the reviewed
application/version and existing financial authority.
