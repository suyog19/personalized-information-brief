# #168 Phase 2B — bounded reviewer-driven acquisition

11 November 2026. Local engineering candidate, **not live activation or semantic
acceptance**. Base: merged main `f6c1b80ef6c963b33393bdcb0937d4991d1bec5c`,
including #172 and #173; remote main was fetched again during verification and
remained this revision. #170 has no production implementation. Keep #168 open.

## Scope and decision

The existing [approved routing proposal](issue-168-recovery-routing-proposal.md),
[Phase 2A contract](../contracts/research-review-remedy-v0.1.md) and
[#169 contract](../contracts/research-sequence-feasibility-v0.1.md) are reused.
Only `research-review-acquisition:v0.1`, explicitly pinned alongside remedy and
sequence feasibility, can activate acquisition in an isolated admission. No
default/live pin or programme configuration changed. No migration, financial
ledger, model role, deployment or publication authority was added; no paid
provider/source work was executed.

The route uses existing Research decisions and source tools, the existing gap
allowance (at most three ordinary tool actions), new synthesis and whole fresh
independent review. Retained-only correction remains tool-free. Ambiguous defects
remain blocked. A new review can still withhold; neither route gets another
corrective opportunity. Historical Phase 2A-only admissions still close acquisition
with FEASIBILITY_UNAVAILABLE; qualified legacy gap behavior remains unchanged.

Application changes bind review-row targets and the original completion/evidence,
persist one admission event/limit, validate replay and recheck current permissions.
The sequence envelope now describes acquisition decisions/tools/steps as well as
existing finishing roles. An optional tool-admission hook in the existing research
budget wrapper feeds that envelope into the existing programme/Runtime atomic
claims. Actual operation reservations and settlement are unchanged.

Only impossible future work is pruned: parallel tools share one decision/step,
and stopping eliminates remaining acquisition slots. The existing producer-return
pruning from #173 is retained. Receipts and obligations are never pruned. If an
attempt retains no new evidence, stop explicitly rather than publish the unchanged
old completion as a newly reviewed outcome. New retained evidence always needs new
synthesis and fresh independent review, even when that review withholds again.

## Eligibility and affordability limits

Eligible: ordinary unfocused review with useful findings, approved
ACQUISITION_CANDIDATE classification, an independently retained permitted lead,
the three optional pins/dependencies and finite enforced capacity profiles.
Remaining tools/steps/actions can reduce the allowance below three. Existing
programme and Runtime token, USD, call, tool and step capacity must fit the complete
remaining envelope, including enabled repairs, selectors, composition, Fidelity
and Attention. Current exact wire quotes use the existing financial gateway.

The tracked diagnostic limits JSON has 500,000 tokens but **no**
`output_capacity_policy`, so adding these pins there would still yield UNKNOWN.
No tracked live/default programme was converted or declared eligible. The positive
fixtures explicitly bind the existing finite policy to their synthetic programmes;
real activation requires its own approved practical profile and configuration.

Unprofiled, focused or opaque advisory paths cannot establish this feasibility.
Unknown tariffs/insufficiently bounded requests refuse; context is never trimmed
to admit work. A future request can exceed its admitted input profile after valid
new evidence is retained. The conditional result then refuses; it does not guarantee
completion or hold funds against concurrent programme spending. This is an explicit
activation/product limitation, alongside ordinary source/provider failure.

Future input uses enforced provider-accounted byte ceilings, not historical token
averages. Every still-executable repair/downstream role remains budgeted. Tool cost
uses the maximum current ordinary tool tariff. Three tools need at most three
substantive decisions: at zero actions the existing agent finishes without a model
call; an earlier voluntary finish replaces a decision. Parallel batching safely
tightens this structural bound after its exact membership is known. There is no
forecasting LLM, arbitrary budget increase or synthetic future reservation.

The #169 comparison remains **9 constructed reference-affordable / 4 conservative
false refusals / 3 reference-unaffordable / 1 incremental futile start avoided**.
This work does not claim to fix those four first-start refusals. Acquisition adds
necessary future work and can further reduce eligibility. No safe reduction of
required context or unexecutable-role assumption was used to inflate admission.

The controlled full-publication fixture has a stricter three-tool run ceiling:
two initial tools leave one recovery inspection. This demonstrates benefit with a
smaller actual remaining allowance and the existing 500,000-token finite fixture
profile, without raising a production ceiling. The ordinary fixture allows the
full three-action envelope. Neither declares a real programme affordable by fiat.

## Scenario evidence

`tests/unit/test_review_acquisition.py`,
`tests/integration/test_review_acquisition.py` and
`tests/runtime/test_review_acquisition_workflow.py` provide the new matrix.
Existing remedy, gap-recovery, sequence, rights, privacy and publication suites
provide regression evidence. Model responses and original HTTP pages are controlled
fixtures; application, PostgreSQL accounting/claims, inspector, permissions, storage
and Dapr worker are real local implementations. No paid provider/source is contacted.

| Requirement/scenario | Required observable evidence |
| --- | --- |
| Retained representation | Existing remedy fixtures correct without tools and obtain fresh review; original veto retained |
| Missing material evidence, permitted public source without positive grant | Real ADMIN_PUBLIC fetch/inspect/store permissions; new retained original-source evidence; new synthesis/review |
| Useful acquisition | Controlled material coverage increases 1/2 to 2/2; two cited findings; fresh SUPPORTED or QUALIFIED review |
| Complete final publication | Separate explicit display-permitted fixture passes composition/Fidelity/rights/publication and stores a readable final brief |
| Restricted display | ADMIN_PUBLIC retention alone does not authorize passage release; ordinary final gate withholds |
| No lead / reviewer-only URL / stale target / model stop | No unauthorized acquisition; exact old WITHHELD completion retained only behind safe no-attempt/no-new-judgment fences |
| Explicit restriction, expiry, withdrawn permission | Current URL authority blocks before new source dispatch; cached candidate eligibility grants nothing |
| No profile / insufficient capacity | UNKNOWN or whole-sequence refusal before avoidable corrective dispatch; original veto retained |
| All five resource bounds | Current tool plus full tail fits at equality and refuses one unit (or USD epsilon) below token/call/tool/step/cost capacity |
| Source acquisition failure | No fabricated evidence or paid fresh synthesis/review; explicit failed stop; known receipts remain settled |
| Retained but unhelpful source | Fresh synthesis/review occurs, material gap persists and result remains WITHHELD |
| New independent rejection | Fresh WITHHELD result; no chained correction/acquisition; original negative review unchanged |
| Parallel discovery | Three total extra tools maximum; exact owned predispatch siblings allowed; one decision per batch; no duplicate charge |
| Pending programme / Runtime / unknown charge | No new source dispatch or obligation release; pending/ambiguous receipts stay fenced |
| Concurrent programme spending | Capacity is rechecked before decision and tool claim; later refusal cannot roll back a paid decision |
| Crash after admission/source/synthesis/review | Cold PostgreSQL repository reconstructs exact bound requests and unchanged paid receipts; each operation dispatched once |
| Stale/tampered review | Exact original binding fails before corrective dispatch |
| Source/configuration/retention withdrawal after acquisition | No new judgment/publication; current authority veto remains decisive |
| Real Dapr continuation | Admitted run traverses independent review, acquisition, synthesis and fresh review under the real workflow worker |
| Default/history compatibility | No default acquisition pin; dependency/root-pin rejection; unchanged legacy requests/accounting |

The useful single-inspection fixtures use nine scripted model calls and three
tools total, versus five model calls/two tools at the original withheld checkpoint.
That is four additional calls (decision, early finish decision, synthesis, review)
and one additional ordinary tool. Three-action parallel recovery also uses nine
model calls, with five tools total. Each scripted call declares 100 input and 100
output tokens; these are financial/replay test values, not measured model token
requirements. New source retention alone is not a semantic usefulness test.

At the fixture tariff, four such calls add 400 input + 400 output tokens and
USD0.0048; inspection is USD0 in the fixture. Parallel discovery additionally uses
two USD0.007 metadata tools. These are constructed ledger charges, not live price
or quality claims. Real cost/latency depend on chosen actions, request growth,
provider, repairs and finishing paths. Ordinary sequential recovery adds decision,
tool, synthesis and independent-review latency; parallel search can share one
decision/step. Refusal remains unpaid at the first sequence boundary. No extra
forecasting call or separate service/ledger is introduced.

The deliberately unhelpful-source case is one acquisition admission without a
material coverage improvement; the fresh reviewer withholds it. This small authored
matrix is not an estimate of real false-admission or false-refusal rates. Real-model
semantic utility and meaningful provider latency remain unmeasured.

## Verification and owner checkpoint

Environment: Python 3.11; Windows development venv and isolated WSL Python 3.11.18,
PostgreSQL 16.15 on owned TEST port 55469, SHA-256-verified Dapr 1.18.4. Separate
new TEST databases preserve adverse/pending records; none is DEV. No reserve release,
ledger reset, hosted job or external paid call was authorized or performed.

Implementation: **`285717cf0a02d70de2c7365e3ecd13506cb4bfe2`** on
`feat/research-review-acquisition`. The documentation checkpoint follows separately;
no push or PR publication has occurred.

| Check / exact command or selection | Result |
| --- | --- |
| `python -m ruff check .`; `python -m ruff format --check .`; `git diff --check` | PASS; 1,689 Python files formatted |
| `python -m mypy --platform linux src` | PASS, 319 source files |
| `python -m pytest tests/unit tests/evaluation tests/cloud -q --tb=short` (Windows) | **4,038 passed, 165 platform/prerequisite skips, 27 subtests passed**; existing serializer/metadata warnings retained |
| Focused unit remedy/gap/sequence/acquisition selection | **148 passed**, including 26 new activation/envelope/target cases |
| Fresh native Linux archive of implementation commit; owned UTF8 PostgreSQL; selection below | **89 passed, zero failures/skips**, including all 32 new PostgreSQL cases and the new real Dapr journey |
| New real Dapr journey from Windows using `PIB_TEST_DAPR_HOST=localhost` and a separate TEST database | **1 passed**; IPv6 loopback reaches this WSL sidecar |
| Existing Research + final-brief Dapr modules plus new workflow, mounted WSL checkout | **38 passed, 1 failed** (`attention-world` repeat); not a green full Runtime claim |
| `npm test -- --reporter=dot` in `web`; `npm test` in `consumer` | **194 + 30 passed** |
| `npm run build`, `npm run build:admin` in `web`; `npm run build` in `consumer` | PASS, TypeScript/Vite |
| `npm run test:browser` in `web` | **35 passed, 10 existing environment-gated skips**; unavailable local API proxies logged; not real consent/Admin boundary acceptance |
| `python scripts/check_onboarding_readiness.py` | PASS after staging, **5,177 tracked paths / 2,155 relative links** |

The passing **89-test native selection** ran the following command with
`PYTHONPATH=<fresh-archive>/src:<fresh-archive>`,
`PIB_TEST_POSTGRES_DSN=<owned-loopback-UTF8-TEST-database>`, `PIB_TEST_DAPR=1`
and `PIB_TEST_DAPR_HOST=127.0.0.1`:

```sh
python -m pytest \
  tests/integration/test_review_acquisition.py \
  tests/integration/test_research_sequence_execution.py \
  tests/integration/test_research_sequence_finance.py \
  tests/integration/test_research_financial_status.py \
  tests/integration/test_discovery_financial_batch_postgres.py \
  tests/integration/test_research_budget_freeze.py \
  tests/integration/test_narrative_privacy_audit.py \
  tests/integration/test_communication_meaning_publication.py \
  tests/integration/test_final_briefs.py \
  tests/runtime/test_review_acquisition_workflow.py -q --tb=short
```

This is freshly archived targeted-source verification, not a full fresh-clone or
FULL acceptance claim. Native logs/XML and adverse TEST databases remain private
local engineering artifacts. No original private report/user records were copied
into Git. Browser-generated replacements of historical tracked screenshots were
copied to private local evidence and the tracked originals restored.

### Adverse runs and limits retained

The exploratory mounted-WSL `pytest tests/integration` sweep reported **616 passed,
15 failed, 33 skipped, 45 errors**. Docker-backed handoff/upgrade prerequisites,
passwordless sudo and native ACL tools were unavailable; the existing cluster's
default SQL_ASCII encoding also affects fixtures that create their own databases.
This did not establish complete INTEGRATION acceptance. Two acquisition failures
had recorded review events **0.378151 and 1.219793 seconds before their proposals**.
Other retained native acquisition runs show the same temporal refusal, down to
1.654539 seconds before the proposal. A diagnostic captured the exact underlying
`independent review predates proposal` exception. These guards were not relaxed.

A later mounted-WSL acquisition collection reported **27 passed / 2 failed**
(stop and source-resume; both retained negative review/proposal deltas). The
Windows accounting collection reported **34 passed / 3 failed**, including final
publication and two existing correction-publication cases: `RESEARCH_OUTPUT_INVALID`.
Windows/Python and the WSL database use different wall-clock observations; the
publication guard uses the database clock. Do not label every opaque refusal
conclusively explained by that difference. The final single-host native archive
selection passes all these cases without a clock mock, changed fixture outcome,
security relaxation or financial release.

The broader WSL FAST attempt was stopped after **2,434 passed / 2 failed / 10 skipped**
to investigate its failures; it was not completed. On unchanged main `f6c1b80`,
the missing/denied `setfacl` failure reproduced, while the isolated legacy gap case
passed. Separate unchanged-main comparisons reproduced the ACL-upgrade assertion
and SQL_ASCII byte-identifier failure; Attention history and Attention/world repeat
passed in that comparison. The intermittent legacy gap failure and remaining
broad-sweep failures are not all conclusively attributed. No frozen evidence,
test expectation or production security control was weakened to make them green.

The first Windows Dapr attempt could not reach IPv4 loopback; `localhost` correctly
uses the available IPv6 forwarder. One overlapping test startup was discarded and
stopped, then a separate TEST database used. No interrupted financial records were
reset or released. Full hosted Foundation partitions, cohort, root/ACL/container
checks and complete browser/consent integration remain required.

### Owner checkpoint

**GO for one normal hosted verification cycle, conditional on fresh monitored USD
authorization before publishing a ready-for-review PR.** Use one normal PR event
for FAST + INTEGRATION and Onboarding; no draft-to-ready second cycle, automatic
rerun, FULL, provider evaluation or deployment. A proposed fresh ceiling is
USD1.00 including Onboarding; the owner must explicitly authorize the amount and
monitoring/stop boundary before any charge-bearing publication.

**HOLD for merge** until latest-head Foundation/Onboarding checks and owner review
are satisfied. Default/live acquisition and the subsequent controlled DEV semantic
acceptance campaign remain separately gated. #168 stays open. The four #169 false
refusals, absent live finite-profile eligibility, conditional completion risk and
unmeasured real-model utility must remain visible at activation review.

Author self-review covered authority, financial races, branch/call bounds, immutable
history and default-off compatibility. This is **not independent technical review**.
Research, Evidence/Evaluation and Product/Platform contributor lanes should review
the cross-boundary changes before merge. Hosted gates, controlled real-model DEV
acceptance and live/default activation remain separate owner decisions.
