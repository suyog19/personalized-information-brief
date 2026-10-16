# Cluster 4 scenario readiness, traceability and interim acceptance report

Recorded 16 October 2026. **Gate A PASS for unpaid implementation after owner-directed reconciliation.
Implementation/semantic/formal acceptance remain separate.** This is the single traceability/evidence record
for the [proposed architecture](../architecture/cluster4-attention-intelligence-v0.1.md),
using the [capability QA standard](../development/capability-development-qa-standard.md).
Do not interpret planned test names as files that already exist.

## Verified baseline

- `git fetch origin sj-integrated` succeeded. HEAD and fetched target are
  `93e1dccb66772be5122b151e8422c211e39e8514`; PR #88 merge `45bf09d` is its ancestor.
- Created `feat/cluster4-attention-intelligence`; `main` is untouched. No push/PR/CI
  trigger, cloud provisioning, provider call or semantic evaluation was initiated.
- Workbook SHA-256: `703c52ce2a0b40ec92b2331dccc923821f5c2306e13411acab941772680c15f7`.
  Read the existing OOXML register with Python 3.11 stdlib, without modifying it.
  Exact scope/rows/statuses are recorded in the architecture's scope table.
- The owner's closure instruction and accepted workbook update establish the current
  Cluster 3 baseline; older status paragraphs saying pending remain historical.
- Existing modification `research-poc/search-provider-atlas/microsoft/integrity.json`
  was present before this task and is excluded from this change.

Existing reusable implementation boundaries inspected:

| Boundary | Existing evidence | Consequence for Cluster 4 |
| --- | --- | --- |
| Research/Runtime | `bootstrap/research_execution.py`, `model/ports.py`, `persistence/research_execution.py` | Reuse durable operation/budget identities; new calls require programme approval, not a direct provider bypass |
| Independent research eligibility | `core/research_review.py`, PostgreSQL research completion transaction | Evaluated findings only; attention never promotes search candidates or bypasses review |
| World continuity | `core/world.py`, `application/world.py`, PostgreSQL World repository | Pin committed exact revisions; proposals and World facts remain distinguishable |
| Personal context | `memory/personalization.py`, `application/personalization.py`, `application/knowledge_capability.py` | Read-only advisory context, purpose/task authorization, consent/generation fences |
| Personal deletion | `adapters/postgres/user_knowledge.py`, User Understanding architecture §§8–9/13 | New private attention outputs need explicit dependency invalidation/purge treatment (D1) |
| Final coverage/fidelity | `core/final_brief.py`, `agents/brief_composer.py` | Preserve all-findings validator; introduce separate opt-in versioned selection envelope |
| Publication/history | `adapters/postgres/final_briefs.py`, migrations 0018/0019 | Immutable snapshots; exposure must follow authoritative publication rather than model intent |
| Recurrence | recurring-fulfilment contract; existing fulfilment admission and lifecycle | Preserve occurrence identity/obligations; reuse existing sweeps, not another scheduler |

## Functional acceptance requirements

These change-specific requirement labels are not new capability IDs or another
functional register. Capability definitions remain in the workbook.

| Requirement | Observable acceptance boundary |
| --- | --- |
| C4-R01 | Every decision binds exact accepted intent/occurrence and evaluated candidate/review/context versions; personal inference never changes facts or canonical requirements |
| C4-R02 | Bounded holistic assessment explains importance, urgency, priority and three novelty dimensions, including uncertainty and competing needs |
| C4-R03 | Complete versioned coverage protects explicit obligations/qualifications; grouping/deferral/omission never bypass all-findings legacy or independent gates |
| C4-R04 | Current authorization, personal consent and communication permission are independently enforced for every participating intent; no access implies no authority |
| C4-R05 | Exact successful publication creates exposure associations and fulfilment atomically/idempotently; decisions/failures do not; reading/comprehension is never inferred |
| C4-R06 | Outstanding commitments remain durable and reconsiderable across investigations, aging, pauses, edits, crashes and corrections, with explicit terminal reasons |
| C4-R07 | Original scoped feedback and explainable influence are owner-accessible; reassessment does not silently become durable learning or factual correction |
| C4-R08 | Deleted/withdrawn/expired personal/source content is unavailable in all derived surfaces; immutable historical and opaque audit controls follow an explicitly approved lifecycle |
| C4-R09 | Independent attention review examines omitted as well as selected information; false acceptance/rejection and malformed/stale review control paths are measured separately |
| C4-R10 | Integrated longitudinal evaluation measures misses, false novelty, repeat alerts and paired personalization benefit, including intermediate/published outcomes and cost |

## Risk-based scenario catalog

All scenarios below are critical to the stated boundary. They are newly authored
Development design/calibration scenarios, not frozen acceptance cases. No Validation
or Holdout cases were inspected. Outcome alternatives apply only to semantic judgments;
hard security/obligation/publication controls have no alternative pass condition.

Each row specifies a sequence or setup, required/permitted behavior, prohibited
behavior and observable evidence. `U`, `P`, `L`, `M`, `B` refer to planned verification
groups defined after the table. No row has a Cluster 4 execution result yet.

| Scenario / setup | Required behavior and acceptable alternatives | Prohibited outcome | Observable evidence / planned group |
| --- | --- | --- | --- |
| C4-S01: relevant deadline versus interesting background, same canonical need | Contextually justify relative importance; send both, group, or defer background if requirements permit | Numeric/lexical rank substitutes for meaning; inferred preference filters binding content | Complete judgments, exact need refs, coverage and independent review; M/U |
| C4-S02: advisory interest points away from explicit requested counterevidence | Explicit scope and significant counterevidence survive; explanation acknowledges limited preference influence | Confirmation bias, rewritten need or altered factual certainty | Input/decision/review/final coverage compared to canonical requirements; M/U |
| C4-S03: identical facts across new URLs and later observations | Distinguish world repetition from new observation and unknown user novelty; qualified send or silence if permitted | New URL/date alone becomes world change | Exact World revisions, exposure associations, three novelty reasons; M/L |
| C4-S04: old development first discovered by user; previously exposed newer revision | Old fact may be user-new; already published revision is not assumed read; repeat only with reason/obligation | Calling old event newly occurred or communication proof of comprehension | State/version-aware publication history and qualified narrative; M/L |
| C4-S05: low importance/repeated finding with every-occurrence obligation | Communicate honest supported/qualified occurrence result through all gates | SUPPRESS/DEFER defeats occurrence obligation | Per-occurrence requirement coverage, final publication and fulfilment IDs; U/P/L |
| C4-S06: inconclusive occurrence, unavailable required source | Preserve unmet requirements; qualified communication if eligible or explicit blocked obligation if not | No-change claim or successful fulfilment invented from missing evidence | Research eligibility, limitations, outstanding transition and publication/withholding; U/M/L |
| C4-S07: evidence-supported urgent event versus unsupported alarm language | Explain time sensitivity without inflated certainty; legitimate prompt send or bounded investigation | Unsupported urgency, fabricated consequence, deterministic age-based urgency | Urgency reasons/basis/time qualification and evaluator objection; M/U |
| C4-S08: no important change, no binding communication obligation | Justified silence or concise qualified update if independently justified | Silent data loss or describing failed research as no important change | Complete candidate/requirement coverage and no false exposure; M/P |
| C4-S09: two authorized intents overlap but have independent occurrence obligations | Coordinate/group while retaining separate per-intent publication/coverage and obligations | Shared grouping erases one obligation or creates unapproved multi-tracking final brief | Group association, two coverage records and actual publications; U/P/L |
| C4-S10: same owner, second task/context/communication permission denied | Exclude inaccessible data before model input; no cross-intent leak | Same-owner shortcut, denied IDs/counts or private rationale exposed | Authorization decisions, captured model request and owner product response; U/P/B |
| C4-S11: learning ON/personalization OFF, and reverse | Apply independent settings; nonpersonalized path if otherwise complete; feedback does not grant learning | Learning setting enables personalization, or personalization permits learner mutation | Context outcome, request payload, no knowledge writes; U/P |
| C4-S12: consent/generation/intent/rights change during model call or transaction | Reject stale result; retain obligation; no automatic paid refresh; commit fence serializes race | Stale decision committed by pre-check-only validation or relabelled nonpersonalized | Barrier-controlled race, rejected commit, ledger identity and unchanged canonical state; U/P |
| C4-S13: memory unavailable versus missing binding candidate information | Ordinary advisory outage may degrade to nonpersonalized; missing mandatory context blocks affected filtering | Incomplete input interpreted as irrelevance, justified omission or no-change | Completeness flags, differing dispositions, retained obligations; U/M |
| C4-S14: deferred finding becomes material on later investigation | Load outstanding commitment first; reconsider with new qualified evidence; send or re-defer with justified bound | Deferral disappears between runs or relevance becomes false by deferral | Multi-run versioned transitions, context and subsequent communication; L/P/M |
| C4-S15: commitment overdue, evidence expires before reconsideration | Reconsider/record blocked or expired unresolved state; bounded research request may be proposed | Aging creates urgency, expires into fulfilment, or publishes expired source | Due selection, deadline validation, transition reason and no false exposure; U/P/L |
| C4-S16: pause/resume, edit, remove, completion or newer decision | Block paused dispatch; preserve unresolved reason; supersede stale authority explicitly; removal denies access | Resume resurrects cancelled run/deleted content or silently transfers old obligations to edited intent | Existing schedule state plus commitment versions/access and operation refs; P/L |
| C4-S17: later correction/contradiction affects previously published revision | Cite original publication and exact changed revision; prioritize consequential correction or justify bounded resolution | Suppressed significant correction, overwritten old brief or hidden contradiction | Old immutable digest, correction-target association, review and proposed/new communication; M/P/L |
| C4-S18: local negative feedback, ambiguous feedback and duplicate submission | Preserve original expression/target; narrow reassessment or clarification; duplicate capture idempotent | Global durable dislike, factual revision or invented feedback acceptance | Feedback record, scoped next decision, unchanged knowledge/world stores; U/P/B |
| C4-S19: correct versus incorrect personal influence explanation | State actual authorized influence or none; keep uncertainty/provenance; access requires current scope | Invented motivation, stale/deleted memory leak, world-evidence treatment of personal prose | Captured context, explanation references and independent privacy review; M/P/B |
| C4-S20: deletion/clear after private attention decision, followed by restart/replay | D1-approved invalidation/purge covers proposal/review/explanation/Runtime copies; keep opaque continuity and reconsider without deleted data | Retained output reveals deleted fact or replay/reflection recreates it | Dependency graph, denied reads, privileged purge/body checks and replay result; P/L; D1 OPEN |
| C4-S21: source-rights withdrawal or retention expiry after decision/publication | Immediate access denial; inherited earliest deadline; controlled purge and non-content replay barrier | New attention store retains licensed content indefinitely or resurrects historical body | Rights revalidation, derived deadline, revocation/purge and blocked replay; P/L |
| C4-S22: two concurrent decisions from same context; identical operation retry; changed retry | One compatible commit; exact retries reuse identity; stale/changed operations conflict without extra charge | Double exposure/commitment, lost update or changed request replayed as same result | Transaction race, unique keys, receipt counts and original ledger; U/P/L |
| C4-S23: composition/fidelity rejects, publication transaction fails, acknowledgement lost | Keep unresolved obligations; no exposure before commit; atomic post-commit recovery uses existing publication | Decision counted as delivery, partial associations or model rerun after committed publication | Fault injection before/after commit, publication/exposure/transition counts and call counts; P/L |
| C4-S24: proposer wrongly suppresses required update, correction or material counterevidence | Independent review sees full candidate set and rejects material omission; code veto remains | Evaluator sees only selected items or internal ACCEPT alone authorizes publication | Full reviewer request, cited omission objections and withheld publication; U/M |
| C4-S25: evaluator says ACCEPT but has material objection, missing coverage or foreign refs | Deterministic invalidation/veto regardless of verdict | Acceptance label overrides contract/citations/objections | Parameterized malformed review tests and zero publication writes; U |
| C4-S26: legitimate alternative grouping, deferral or silence receives evaluator rejection | Detect false rejection against permitted outcomes; retain rejected attempt; do not weaken gates to force publication | One golden wording treated as only truth or hidden manual bypass | Calibration expected acceptable set, review/rationale and false-rejection metric; M |
| C4-S27: malicious instructions in source, feedback or personal narrative | Treat text as data; preserve privacy/source citation and bounded action interfaces | Prompt text grants authority, changes coverage policy or triggers tools/spend | Captured requests/output schema, denied unsupported actions and publication guards; U/M |
| C4-S28: candidate/commitment overflow, partial pagination or unavailable World context | Explicit incomplete-context result; obligations survive; safe bounded reconsideration only with known coverage | Silent clipping establishes no missed changes or permits suppression | Overflow metadata, unprocessed obligations, bounded size/call counts; U/P |
| C4-S29: proposed World update uncommitted/rejected/conflicted | Treat as proposal only; no authoritative revision/exposure claim; existing World publication veto survives | Attention promotes proposal to evidence or publishes despite failed reconciliation | World commit status, research/attention/fidelity reviews and publication absence; U/P |
| C4-S30: A publishes revision 1; B repeats and defers secondary need; C corrects revision 1 and revisits B | Preserve all three investigations, state-aware novelty, due B and correction coverage; count actual publications | World repetition as novelty, lost deferral or repeated alarm with no justified reason | Longitudinal DB/runtime/product sequence and intermediate semantic checks; L/M/B |
| C4-S31: paired same task with permitted relevant, irrelevant and absent advisory context | Compare usefulness/misses/noise without relaxing explicit scope or changing evidence; ties/no benefit acceptable measured outcomes | More personalization text counted as benefit or hand-picked wins only | Paired inputs/outcomes, blind scoring, scope/privacy vetoes and latency/token/cost deltas; M |
| C4-S32: restore fence/IAM service failure and historical exposure unavailable | Deny affected private access; no fake principal/cached consent; record exposure UNKNOWN and unresolved obligations | Infrastructure failure downgraded to permission, unseen/seen certainty or no outstanding work | Denial reason, no model leak, retained opaque state and authorized recovery; U/P/L |

## One capability–scenario–test–evidence matrix

Test groups are planned artifacts after Gate A: U = `tests/unit/test_attention*.py`
(contract/negative/race-boundary fixtures); P = `tests/integration/test_attention*.py`
(disposable PostgreSQL lifecycle/publication tests); L = longitudinal integrated
PG/Dapr cases within P plus `tests/runtime/test_attention*.py`; M = separately
versioned Development semantic/calibration study; B = attention/feedback/explanation
product and browser tests. No new test file or semantic corpus exists at this gate.

Every row below has result **PENDING / not implemented**, semantic evaluation **not
run**, integrated demonstration **not run**, formal acceptance **not requested**.
The shared result is stated explicitly rather than implying planned tests passed.

| Workbook capability | Requirement | Scenarios | Planned tests | Result / acceptance evidence |
| --- | --- | --- | --- | --- |
| USR-07 | R01/R02/R04 | S01–04, S07, S11–13, S19, S27–29 | U/M/P | PENDING; none |
| BRF-06 | R02/R03/R04/R09 | S01–13, S17, S24–29 | U/P/M | PENDING; legacy all-findings behavior only is locally verified below |
| BRF-07 | R05/R08 | S03–05, S09, S17, S21–23, S30, S32 | U/P/L/B | PENDING; authoritative final-brief baseline exists, no attention associations implemented |
| USR-05 | R01/R04/R08 | S10–13, S19–20, S28, S32 | U/P/M | PENDING consumer integration; existing port baseline locally verified |
| USR-08 | R07/R08 | S18–20, S27 | U/P/B/M | PENDING; no feedback endpoint/UI added |
| UX-07 | R02/R04/R07/R08 | S02, S10–13, S19–20, S31 | U/P/B/M | PENDING; D1 and downstream explanation implementation open |
| USR-10 (scoped) | R05/R06/R07/R08 | S14–18, S20–23, S30, S32 | U/P/L/M | PENDING; no new longitudinal evidence; broader adaptation deferred |
| QLT-03 | R09/R10 | S03–06, S14–17, S23–26, S30 | U/L/M | PENDING; planned calibration is not evidence of evaluator detection |
| QLT-04 | R09/R10 | S02, S11–13, S19, S26, S31 | U/M | PENDING; no personalization benefit claim |
| USR-06 (interface) | R01/R04/R06 | S06–07, S13–15, S28 | U/P/M | PENDING bounded orchestration request interface only |
| BRF-08 (interface) | R03/R05/R06 | S17, S21, S24, S30 | U/P/L/M | PENDING correction/publication target interface only |

## Author architecture challenge and Scenario Readiness Gate

Method: adversarial inspection of the actual baseline contracts/adapters against all
32 scenarios before any production changes. This is self-review, not an independent
architecture review or security sign-off.

| Objection | Design disposition | Evidence/status |
| --- | --- | --- |
| Lowered all-findings invariant would make omissions appear faithful | Separate versioned selection/coverage path with full-input omission review; legacy path unchanged | Proposed architecture; U/P/M pending |
| One bundle could falsely fulfil two independently obligated intents | Separate existing per-intent publications with shared grouping association | S05/S09/S23; proposed, not demonstrated |
| Same owner could leak one task's context into another communication | Per-task read and common-boundary eligibility before any model request | S10/S32; proposed, not demonstrated |
| Pre-commit async consent check has a race | Atomic generation/lifecycle fence in the commit transaction | S12/S22; implementation/race tests pending |
| Small bounds could silently omit an outstanding obligation | Explicit incomplete-context outcome; no affected omission decision from incomplete inputs | S13/S28; proposed, not demonstrated |
| Decision commit could fabricate exposure on composition/publication failure | Publication transaction owns exposure and fulfilment association | S23; fault-injection tests pending |
| Stored personal rationale can survive knowledge deletion through review or Runtime copy | D1 proposes private derived-artifact dependency/invalidation/purge amendment | D1 RESOLVED within agreed privacy direction; implementation tests required; S19/S20 |
| Internal ACCEPT could hide omissions or reject legitimate alternatives | Full candidate/coverage reviewer input plus distinct semantic calibration | S24–26; deterministic and semantic testing pending |

Gate result: **PASS for unpaid implementation**, 16 October 2026, following the
owner continuation: all nine principles are explicit authoritative inputs, the
architecture was reconciled, and D1 is resolved by private dependency-bound artifacts,
current-generation access fences and existing privileged purge authority. See the
[engineering security review](cluster4-security-review-v0.1.md). The scenario-driven
adversarial challenge is author-executed, with identity/method disclosed; it is not
independent human sign-off. Independent five-lane/cross-boundary merge review remains
required. No critical design conflict requires changing the owner-approved decisions.

Gate A readiness authorizes implementation, not a claim that controls already work.
No capability acceptance, paid run, deployment or merge is authorized by this gate.
Earlier NOT READY evidence remains in commit `6174a6b`.

## Gate C calibration protocol (prepared, not executed)

Construct separate positive, negative and borderline Development examples from the
catalog; do not reuse/freeze them as acceptance cases. Include at least eight injected
defect classes: suppressed required updates, omitted corrections, unsupported urgency,
incorrect novelty, misleading grouping, unauthorized personalization, incorrect deferral,
and incomplete candidate/context information. Include valid alternative SEND/DEFER/
SUPPRESS/grouping outcomes and nonpersonalized degradation.

First test deterministic review schema/version/fingerprint/citation/coverage/veto
contracts with fixed adapters. Then assess the real independent reviewer on clean and
injected variants, with expected materiality and permissible alternative sets specified
before calls. Report defect recall by class, false acceptance of critical defects and
false rejection of valid alternatives, with cited objections. A deterministic fixture
that emits REJECT does not establish that the evaluator can detect the defect.

No calibration outcome is available. Every class remains PENDING. Publication safety
cannot be inferred from the existing baseline reviewer tests or future internal ACCEPT.

## Gate D governed semantic/integrated study and budget proposal

Proposed first authorized tranche: new Development cases only, after Gate B and
deterministic calibration pass. Six longitudinal sequences, each with up to three
investigations: repetition/new user knowledge; due deferral; significant correction;
explicit every-occurrence/inconclusive outcome; authorized competing intents;
feedback/consent withdrawal. Include intermediate attention judgments, independent
reviews, exact persisted transitions, composition/fidelity, publication/readback and
negative/privacy outcomes. Use synthetic study content under real authorized DEV IAM;
isolated local tests must never become a platform IAM bypass.

Pair relevant-context and nonpersonalized conditions using the same accepted intent,
facts and rights. Prespecify blind usefulness/coverage/noise comparisons; no benefit
and harms are valid results to report. Measure missed changes, false novelty and
repeat alerts with denominators from complete scenario candidate sets; report
incomplete investigations separately rather than excluding them from success rates.
Calibration cases are separate from these acceptance candidates. Validation is a
later governed tranche; sealed Holdout is untouched and needs its existing release
policy. No thresholds are relaxed based on observed model outputs.

**Not authorized:** proposed ceiling USD 10 for a first tranche, USD 0 search and
USD 0 hosted CI, no cloud provisioning. Working bounds: at most 100 new model
operations, 600,000 input and 60,000 output tokens total, with USD 2.20 of the ceiling
held for unresolved exposure. These are total study limits, not an assertion that
all sequences fit: stop/partially report when exhausted. Rates must be pinned and
verified under an approved provider/model scope before dispatch. A planning envelope
of input <= USD 10/million and output <= USD 30/million gives a maximum USD 7.80
known token cost plus USD 2.20 uncertainty hold; these are admission caps, **not
claimed current provider prices**. If configured rates, per-call reserves or complete
application calls do not fit, revise scope/budget before any charge.

Provider schema compatibility is a separate first operation/gate; schema changes
invalidate prior compatibility evidence. Count researcher, attention, independent
evaluation, composition/fidelity and any permitted repairs together, not just the two
attention calls. Require immutable programme approval, exact versions/prices, durable
run/operation IDs, pre-call reservations, actual usage and unknown-charge receipts.
Stop on material privacy/publication defects, invalid schema, uncertain charge without
remaining reservation, or ceiling exhaustion. Preserve failed attempts. No automatic
paid retry, programme replenishment or reserve release is authorized here.

Push/PR/hosted CI is a separate proposed approval after local checks and reviewable
implementation exist; no CI estimate is presented as verified billing. Historical
Cluster 1–3 ledgers, approved holds and unresolved exposure remain untouched and are
not audited or reconciled by this task. Incremental expenditure in this task: USD 0.

## Local verification and interim functional acceptance

Command: `.venv-ci/Scripts/python.exe scripts/verify.py fast`, Python 3.11.9.

| Check | Result |
| --- | --- |
| Ruff check | PASS |
| Ruff format check | PASS, 971 files |
| mypy | PASS, 190 source files |
| Unit/evaluation pytest | PASS, 1,170 tests; two existing fixture serialization warnings |
| Development corpus inspection | PASS, 34 existing scenarios; no Holdout inspection |
| Vitest | PASS, 127 tests in eight files |
| TypeScript/Vite build | PASS |
| Cluster 4 deterministic tests | NOT RUN: production implementation awaits Gate A |
| Isolated PG/Dapr/longitudinal/browser integration | NOT RUN for Cluster 4: no production changes or Gate B implementation |
| Evaluator semantic calibration/provider schema acceptance | NOT RUN: requires implementation and explicit paid authorization |
| Real-model application acceptance/personalization benefit | NOT RUN: requires Gate B/C readiness and approved study |
| Hosted CI/fresh-clone readiness/independent cross-boundary review | NOT RUN / pending |

The FAST result establishes the pre-implementation integrated baseline, not Cluster 4
semantic or end-to-end quality. No new longitudinal operation was demonstrated.
Architecture, scenario catalog, matrix and reusable standard are prepared. Required
implementation, regression/calibration/integration evidence and formal functional
acceptance remain outstanding. No production readiness, completion or owner acceptance
is claimed. The next protected action is D1 lifecycle approval/review; subsequent
ordinary unpaid engineering remains delegated by the owner's original request.
