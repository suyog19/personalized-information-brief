**Current activation, 25 October 2026:** approved-qualification rendering and a further
owner-approved USD 5 are deployed. Active programme `research-e2e-diagnostic-v0.1-500k-usd3-20261025-04`
has USD 9.769042 available at USD 3/run, retaining all other limits and expiry.
[Implementation and readiness evidence](../implementation/approved-qualification-rendering-v0.1.md).
Earlier funding checkpoints below remain historical; no research was triggered.

**Active owner-specific DEV override, 25 October 2026:** additional USD 5 approved;
new immutable programme has USD 5.390274 aggregate and USD 3/run. All non-financial
limits remain as below. The tracked limits JSON retains its original USD 2 baseline.
[Funding arithmetic, exact configuration and deployment verification](../implementation/bounded-research-correction-v0.1.md#additional-owner-funding-and-usd-3run-25-october-2026).
No new research was triggered; recurring monitoring remains OFF.

# Research end-to-end diagnostic profile v0.1

## Active 500,000-token successor — 25 October 2026

Owner requested 500,000 tokens after live run
`res_99f33fa09f115a3030248f603ce444cf` failed at the next investigation decision:
109,990 actual tokens plus a 104,311-token reservation exceeded 200,000. Four source
observations were retained, but synthesis/review/publication did not run. Settled
cost is USD 0.258460 and a new USD 0.368622 reservation remains unsettled.

At 09:53:35 IST, the existing diagnostic image was restarted with immutable successor
programme `research-e2e-diagnostic-v0.1-500k-20261025-02`. Only the token ceiling changed
in the tracked limits profile: 200,000 to **500,000**. The per-run ceiling stays USD 2.
No budget was replenished: the successor's aggregate allowance is only
`2 - 0.258460 - 0.368622 = USD 1.372918`, under the same approval reference and expiry.
Both predecessor programmes, receipts and unsettled reservations remain unchanged.
The current configuration hash is
`70ccb333b5124e4d243c61df2d7c0720afc41e4f2305cdfdc425ab5f55577928`.

The runtime reports 500,000 tokens and the carried allowance; API/UI health are HTTP
200. No run or operation was triggered by the update. Recurring monitoring stays OFF.
Focused profile/configuration tests: **28 PASS**, including the newly retained
214,301-token failure checkpoint fitting the new ceiling. Focused Ruff/format and
`git diff --check` pass. The earlier full workflow fixtures below used 200,000; no
live retry or new Dapr campaign was run for this configuration-only adjustment.
Financial admission can still stop work before the token ceiling. A failed run with
unsettled finance remains ineligible for replay; no retry safeguard was changed.

## Owner-authorized local deployment — 25 October 2026

The owner requested local deployment and will trigger research from the UI.
Deployment completed at 04:13:42 UTC / 09:43:42 IST. This supersedes the earlier
pending-deployment status below; live research and final browser outcome acceptance
have not been performed by the agent.

- Existing installation: `pib-dev-eb623b6bf9eb`, launcher/data in
  `C:\Users\ADMIN\repositories\pib-dev-main-fresh-20261024`.
- Backend built from the tested uncommitted diagnostic branch in the current
  `personalized-information-brief` checkout, base
  `945e18f429731919d0380eadcd7d21c28cc1e37f`.
- Active image: `pib-dev-eb623b6bf9eb-runtime:diagnostic-v0.1`, image ID
  `sha256:3abade040ef93fd924cb6bcebb655978a738fabd4fd07f5bf3790791d81cb4bf`.
  Both changed source files match the tested checkout byte-for-byte.
- New immutable programme: `research-e2e-diagnostic-v0.1-20261025-01`, aggregate
  USD 2 and USD 2/run, expires 26 October 2026 at 09:40:01 IST. Configuration hash:
  `d6cd7c05a1ea6d9f3f8a8edcabf7359fe299d8f78017d701c9d592ae8c59c437`.
- The owner saved Recurring monitoring OFF through Admin before activation.
  A programme/version change can otherwise trigger automatic fulfilment planning;
  leave it OFF for this manual diagnostic test. Other settings were not changed.
- Fresh own-account Platform DEV workload credentials expire 25 October 2026 at
  10:41:07 IST. Later testing requires normal SSO refresh and `restart-app` from
  the existing installation. The separate chat checkout's launcher has no volumes;
  do not attempt to recreate/adopt storage there.
- All six services healthy; UI, Admin route and API health return HTTP 200.
  Runs remained 5, research financial operations remained 19, and the standalone
  model ledger hash stayed unchanged throughout activation. No research was started.
  The historical USD 0.155866 reservation is still unsettled.

The saved installation Compose overlay selects the diagnostic image and new private
configuration. Rollback image tag: `pib-dev-eb623b6bf9eb-runtime:pre-diagnostic-20261025`;
prior overlay and deployment/authorization receipts are retained only in the
installation's private directories. No credentials or private ledgers are tracked.
The launcher checkout's source remains at its prior revision: rebuilding from that
older checkout would replace the diagnostic code. Future builds must use the tested
diagnostic source deliberately; ordinary saved-configuration restart retains it.

UI testing: the latest historical failed run remains ineligible for retry; nothing
was settled or weakened to enable its button. The existing UI shows only the latest
run, so it cannot select the completed Run 1 predecessor proposed in the earlier API
plan. For a UI-only test, submit the exact original expression as a **new item**, accept
it normally, then choose Research now. Agent #1 uses its existing separate approved
funding/consent gates; the new research programme grants it no additional authority.
Stop if any existing funding/authorization gate refuses; do not delete old history.
The deployment and all diagnostic verification itself made no paid calls.

## Original preparation and assessment

25 October 2026. Temporary local Development candidate, not a default, deployment,
spending approval or semantic acceptance. Implementation branch:
`feat/research-e2e-diagnostic-profile`, based on
`945e18f429731919d0380eadcd7d21c28cc1e37f`. The incident installation remains on
`f8efc92260912edc593b463b9c69b5391a7855c2` before the owner-authorized upgrade above.

## Configuration and feasibility

[The limits file](../../config/research-e2e-diagnostic-v0.1.limits.json) is an ordinary
`ResourceLimits` object. For an explicitly approved **new** `ResearchConfiguration`,
copy its complete contents into `program.limits`; retain all independently approved
identity, tariff, source rights, expiry and aggregate financial fields. Use a new
programme identity containing `research-e2e-diagnostic-v0.1`. Never edit an installed
programme in place, copy credentials, reuse the incident's unsettled operation,
or treat a placeholder approval reference as authority. Existing install/launcher
mechanisms apply only after owner approval. No new selector or configuration service.

| Bound | Diagnostic value |
| --- | ---: |
| Model calls | 20 |
| Total tokens | 500,000 (initial deployment: 200,000) |
| Per-operation output ceiling | 20,000 |
| Tool calls | 12 |
| Runtime steps | 30 |
| Runtime/model operation timeout | 300 seconds |
| Cost per run, including tools | USD 2 |
| Attempts per external operation | 1 |
| Clarifications | 3 |

Finishing now retains synthesis + research review (2 calls), Attention proposal +
review when selected composition uses Attention (2), and composer + independent
fidelity for **each** configured composition attempt (2 or 4). With Attention and
the unchanged two-attempt default, reserve 8: up to 12 investigation decisions plus
8 finishing calls fit 20; 12 tools fit, and the 30-step envelope has headroom. No
Attention calls are held back when composition is unavailable. Optional skill
selection, privacy calls and research revisions consume the same actual envelope;
the call calculation is not a guarantee for every optional branch.

The October 24 review checkpoint consumed 40,681 tokens and requested a 61,933-token
reservation: 102,614 exceeds the old 100,000 ceiling. With the existing reviewer
5,000-output cap, that same input bound requests 62,933: 103,614 fits 200,000.
Its USD 0.107738 settled cost plus the review reservation of USD 0.165866 fits USD 2.
This is a reproducible admission-size case, not a replayed independent judgment.

Limits remain independent ceilings: 20 calls cannot each consume 20,000 output
tokens within 200,000 total tokens or USD 2. Actual earlier usage can still exhaust
finishing capacity. At the incident tariff (USD 2/10 per million input/output),
200,000 all-output tokens cost USD 2 before any search; 12 USD 0.007 searches cost
USD 0.084. Every operation still reserves/checks actual conservative exposure.
Do not claim a worst-case guarantee across all simultaneous maxima.

## Remaining active bounds

- Research decision, synthesis, fulfilment and Attention receive the configured
  output ceiling. Research review and composition retain 5,000-token stage caps;
  final fidelity retains 2,500 (legacy path) / 3,500 (experimental meaning path).
  No profile enables experimental Attention meaning. No output-capacity policy is
  activated: prompts, payloads, schemas and independent criteria are unchanged.
- The standalone research OpenAI client now receives the programme timeout, fixing
  its former inner 120-second default. The durable model gateway already used it.
  Shared conversation/personalization funding retains its own approved limits.
- Tool policies retain a 60-second ceiling; original acquisition uses 20 seconds,
  1 MB, bounded redirects, and 6,000-character default / 12,000-character maximum
  inspection windows. HTTPS, public DNS, robots pacing, privacy and rights remain
  binding. No scheduler, robots bypass or blind source retry is added.
- IAM requests, database transactions, source expiry, schema/privacy bounds,
  programme/provider controls, current Admin settings, version checks, independent
  research/Attention/fidelity reviews and transactional publication vetoes remain.
- Research revision is bounded separately; composer revision is still at most one.
  Committed-result recovery is idempotent; ambiguous charges prohibit paid replay.
- Missing cadence/timezone still prevents recurring dispatch, not a manual baseline.
  Evidence insufficiency is not evidence of no change. A qualified partial result
  may publish only through the existing reviewed gates. Attention may justify silence.

## Deterministic verification

Use Python 3.11 and disposable TEST PostgreSQL/Dapr only. No DEV credential/data
mounts or paid providers. Focused tests cover old TOKEN_LIMIT rejection, diagnostic
review admission, exact replay, unchanged USD 2 rejection, configuration attribution,
provider timeout propagation and enabled finishing paths. Existing final-brief
workflow scenarios run with `PIB_TEST_RESEARCH_DIAGNOSTIC_PROFILE=1`; both the test
application and worker read the same tracked limits file. This flag exists only in
test support, not production configuration.

Verification on Python 3.11.9 (Windows host, Linux PostgreSQL 17.6/Dapr 1.18.4):

| Check | Result |
| --- | --- |
| `python -m ruff check .` | PASS |
| `python -m ruff format --check .` | PASS, 1,446 files |
| `python -m mypy --platform linux src` | PASS, 274 source files |
| Focused research/configuration/product/composition units | 151 PASS, two pre-existing fixture serializer warnings |
| Sufficiency/source/Attention selection units | 82 PASS |
| Isolated PostgreSQL admission/replay/financial/publication checks | 32 PASS in 85.03 seconds, no warnings |
| Native PostgreSQL/Dapr final-brief scenarios with diagnostic profile | 5 PASS in 218.38 seconds |
| `npm test` in `web` | 161 PASS, 14 files |
| `npm run build` in `web` | TypeScript and Vite PASS |
| `git diff --check` | PASS |

Exact focused commands (substitute the Python 3.11 venv executable for `python`):

```powershell
python -m pytest tests/unit/test_research_agent.py tests/unit/test_research_review.py tests/unit/test_research_dialogue_execution.py tests/unit/test_research_configuration.py tests/unit/test_research_diagnostic_profile.py tests/unit/test_research_product_service.py tests/unit/test_research_timeline.py tests/unit/test_final_brief.py tests/unit/test_research_runtime_dispatch.py -q
python -m pytest tests/unit/test_research_sufficiency.py tests/unit/test_research_source_tools.py tests/unit/test_attention_selection.py -q
python -m pytest tests/integration/test_research_diagnostic_resources.py tests/integration/test_model_capacity_runtime.py tests/integration/test_research_financial_status.py tests/integration/test_research_budget_freeze.py tests/integration/test_final_briefs.py -q
python -m pytest 'tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[supported]' 'tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[partial]' 'tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[attention-world]' 'tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[revision]' 'tests/runtime/test_final_brief_workflow.py::test_durable_final_composition_history_and_withholding[research-veto]' -q
```

The PostgreSQL tests use the explicitly created `pib_resource_tests` disposable
database; the workflow tests use **another** database, `pib_runtime_tests`, and
`PIB_TEST_DAPR=1`, `PIB_TEST_RESEARCH_DIAGNOSTIC_PROFILE=1`. Both are in the owned
`pii-e2e-diagnostic-tests-20261025` Docker network, with no DEV volumes or credentials.
An initial PostgreSQL run passed 32 cases. A subsequent repeat in the shared workflow
database collided with a worker (`RUN_NOT_RUNNING`); the final run uses the separate
resource database. This was test isolation, not a resource-gate correction.
All four owned TEST containers and their network were removed after verification;
the PostgreSQL data was temporary. The DEV stack stayed running. A final read-only
check confirms the historical review reservation remains USD 0.155866, unsettled.

The workflow witnesses exercised authoritative final storage, API history/inbox,
fidelity rejection/revision, World commit, Attention and unchanged review veto.
Supported/partial paths used 7 model calls and 2 tools; Attention+World used 9 model
calls and 2 tools. These are fixture usage values, not real-provider cost/token
measurements. Native Windows-targeted mypy reports 14 existing Linux-only OS-symbol
errors in secret-storage/provisioning files; the production Linux target passes.

No hosted CI, full backend suite, fresh-clone readiness or manual browser acceptance
was run. Fixture success establishes control flow, not semantic quality, real IAM
acceptance or reliable live acquisition. No live claims follow from these checks.

## Prepared live test — owner authorization required

Scope: **one manual research-to-brief run**, using the existing accepted original
intent version: "Hi, I am a software engineer, staying in Pune, India. Please monitor
for me what's latest happening in the field of agentic AI." Do not reformulate the
intent or change Agent #1. Existing tracking identity:
`trk_04f5e155196c48ada2adca0390ad5014`. Do not claim cadence or timezone was accepted.

Proposed new authority: one new diagnostic programme, USD 2 aggregate and USD 2/run,
zero UAT reserve, expiry no later than 24 hours after approval and no later than
source/provider permission expiry. No retries, replenishment, recurrence or second
paid run. This is a proposal, not an approved financial record. The historical
USD 0.155866 reservation remains unchanged and outside this programme. A distinct
programme does not resolve or bypass any retained unresolved-operation fence;
if admission refuses, stop and report it for separate owner review.

After approval: obtain the developer's own fresh Platform DEV workload identity and
the user's authenticated session; validate existing consent, provider selection,
credential availability and source rights. Review the exact configuration fingerprint,
new programme identity, tariff and implementation revision before authorized install
and local deployment. Never replay the failed historical review as if it completed.

The existing start API without `rerun_of` returns the latest retained run; it does
not launch a new run. Run 2 is ineligible for rerun (`TOKEN_LIMIT` and unsettled
finance). The proposed explicit manual request instead names the **completed,
fully settled Run 1** as predecessor:
`POST /api/v1/tracking/trk_04f5e155196c48ada2adca0390ad5014/research`, body
`{"rerun_of":"res_26d76681420e4ec06d220942e20281e1"}`. Retrieve the current owner
session and If-Match token normally; no bearer/edit material belongs in this file.
This requests new research under separately approved authority, not replay of Run 2
or its review operation. Owner approval must explicitly cover this predecessor.

Use this existing admission only if current owner/version, rights and exact Run 1
settlement checks permit it. Stop on any unresolved-operation restriction or missing
authority. Preserve all receipts and unknown exposure. Do not weaken a rerun gate to
make this test possible. New execution must retain `research-finishing-capacity=v0.1`.

Collect the existing Workbench events, operation receipts and final publication:

- configuration, model/prompt/schema versions, run ID, start/end and wall duration;
- per-stage actual model/tool calls, input/output tokens, latency, costs/reservations;
- discovery/inspection decisions, admitted evidence, limitations and novelty basis;
- independent research verdict, Attention decision, composition and fidelity result;
- World commit, final brief ID, history/inbox result, or exact non-delivery reason;
- total settled cost, unresolved exposure, stopping reason and remaining blockers.

The new `execution.allowance` event exposes actual usage, limits, finishing holdback
and remaining investigative actions. Existing `operation.completed` events expose
usage/cost/latency; audit events bind stage identities and terminal outcomes. No raw
private prompts or credentials are added to telemetry.

Finish with manual USER browser acceptance of the brief, citations, qualifications,
new/changed versus baseline understanding, personal relevance when authorized,
history and inbox. If no brief is justified or a stage fails, verify the explicit run
outcome instead. Report the entire journey without calling an unpublished draft a
delivered brief. One successful live run is a bounded smoke test, not reliability proof.

## Deployment and rollback

No running installation is changed by adding this file. The existing programme,
historical ledgers, reservations and retained evidence stay intact. Roll back by
selecting the previous approved configuration/image after owner authorization;
never rewrite durable runs, reuse an incompatible version envelope, or delete data.
