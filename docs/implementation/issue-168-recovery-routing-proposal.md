# Issue #168: reviewer-driven recovery proposal

11 November 2026. **Design GO recorded at e4d8230 for inactive Phase 2A only.**
The [owner decision](https://github.com/suyog19/personalized-information-brief/pull/171#pullrequestreview-5854773206)
resolves the three design HOLD objections and authorizes focused implementation;
it does not approve Phase 2B activation, merge or issue closure. The original
proposal below records the pre-GO decision packet. See the
[current implementation evidence](issue-168-phase2a.md) and
[source contract](../contracts/research-review-remedy-v0.1.md) for actual behavior
and remaining independent implementation/QA and #169 gates.
Baseline: `79263505f3cbb2393945bd9878d79811da41a7c0` (`main` and `origin/main`).
Branch: `docs/issue-168-recovery-routing-proposal`.

[Issue #168](https://github.com/suyog19/personalized-information-brief/issues/168)
requires a revised routing contract. This document proposes that delta; it does
not amend the [accepted sufficiency contract](../contracts/research-sufficiency-v0.1.md),
enable a capability or authorize spending. Phase 2 remains unimplemented.
Gate A is **NOT READY** pending owner decision, independent challenge and the
capacity integration decision below. The routing analysis is an author self-review.
The [owner review](https://github.com/suyog19/personalized-information-brief/issues/168#issuecomment-6788821405)
supports the direction but explicitly holds implementation. This revision addresses
that review; it does not claim independent QA PASS or formal contract acceptance.

## Evidence and scope

The issue's shareable summaries and owner review comments are the sole historical
evidence used here.
Private reports, original trace payloads and private archives were not read or
copied. The reported 13 historical journeys contain no confirmed eligible positive
acquisition case. Plausible leads do not establish fetch success or affordability.
The historical effective optional recovery and finishing pins were v0.2; the
root v0.1 envelope does not describe those optional semantics. Source-policy #165
was not deployed for those journeys and is outside this change.

The proposed change concerns ordinary Research after a valid independent review.
Agent #1, canonical intent, focused-child policy, Runtime authority, publication
judgment, source authorization and financial authority remain with their existing
owners. No new model stage, service, dependency, table or migration is proposed.

## Owner review disposition (revision for renewed review)

| Owner comment | Revision and evidence | Remaining gate |
| --- | --- | --- |
| PREMATURE representation repair must survive | RETAINED_ONLY now accepts a cited evidence-sufficient representation defect with PREMATURE; A1/A1n specify the generic positive/negative pair. The executable baseline pair below passes for both current routes. | Implement the new classification regression only after GO; no proposed-route PASS claimed. |
| Avoid an exhaustive grant-locator gate | Eligibility explicitly resolves current URL-specific fetch/inspect/store permissions, including ADMIN_PUBLIC, independent of `source_scopes`. A3a/b/c define unlisted public, explicit denial and reviewer-only URL fixtures. Existing permission/acquisition/context tests pass. | New-route integration fixtures and current-authority QA after GO. |
| Resolve #168/#169 ordering | Phase 2A is inert without approved feasibility and does not emit the new default pin; #169 supplies feasibility before Phase 2B acquisition activation. #168 stays open until full acceptance. | Explicit owner approval and contract/QA gate; separately approved #169 strategy. |
| Make the exact proposal accessible | Documentation-only branch/draft PR publication; private traces remain outside Git. | Owner GO/HOLD on this exact revision; no merge authorization inferred. |

## Current route at the exact baseline

| Boundary | Existing behavior and source |
| --- | --- |
| Publication disposition | `review_disposition()` in `src/pib/core/research_review.py` applies `sufficiency_concerns()` before verdict labels. Material unfaithful coverage, unsupported claims/summary, lost qualifications and PREMATURE stopping withhold. Continuity DUPLICATE/UNRESOLVED, REJECT and MATERIAL/CRITICAL issues also withhold. |
| Gap identities | `material_gaps()` and `material_gap_references()` in `src/pib/core/evidence_gap_recovery.py` exclude every WITHHELD review. Other material requirements qualify unless ESTABLISHED or REPORTING_OMISSION_ESTABLISHED. v0.2 identities bind the full retained review digest and requirement position. |
| Gap entry | `_research_step()` in `src/pib/bootstrap/research_execution.py` requires the recovery pin, unused pass, ordinary scope, no correction feedback, material gaps and at least one finding. It checks call/step/token/cost headroom, tool allowance, action allowance under finishing v0.2, privacy-wrapper uncertainty and programme headroom. |
| Finishing v0.2 | Pending specialization selections replace already-consumed selectors. `correction_capacity_reason()` checks unresolved reservations and inclusive call/step ceilings, but token/money headroom here does not reserve every future request. |
| Durable gap work | State retains `gap_recovery_used`, original completion, initial observation identities, start iteration and action count. `recovery_remaining()` caps use at three ordinary actions. v0.2 validates exact requirement references, action kind, duplicates and remaining allowance; parallel searches consume individual actions. |
| Gap resume/closure | Resume validates the original review still has eligible gaps. Zero-action v0.2 closure can reuse the original qualified completion only with unchanged evidence and no attempted new synthesis/review receipts. New acquisition proceeds through synthesis and fresh independent review. Errors with an uncertain provider outcome retain normal Runtime failure semantics. |
| Retained correction | `research_correction_eligible()` in `src/pib/core/research_correction.py` allows WITHHELD with at least one MATERIAL issue, no CRITICAL/unknown issue, no DUPLICATE/UNRESOLVED continuity, and no prior revision. The six categories include `coverage`; they do not distinguish missing facts from representation defects. |
| Correction dispatch | Revision v0.2 retains full bound feedback/original completion, sets `remaining=0`, forces `finish`, and independently rejects non-finish dispatch. Correction uses no acquisition tools and requires fresh review. The original veto remains retained. |
| Predispatch checks | `correction_request_admission()` checks each actual request's input/output bound, consumed/reserved tokens, cost, programme headroom and remaining calls. `DurableModelGateway` in `src/pib/runtime/model.py` owns claims, receipts, atomic reservations and replay. Pair affordability is conditional, not guaranteed. |
| Terminal completion | Unresolved WITHHELD never enters brief composition. Publication/source/context checks and `ResearchCompletion` remain authoritative; failed or unreviewed corrective work cannot be promoted. A terminal run is not reopened by these routes. |

Removing only the WITHHELD filter is unsafe: it would also broaden gap identities,
resume validation and original-completion reuse without distinguishing hard vetoes.

## Proposed contract delta

Use a new optional `research-review-remedy:v0.1` admission pin alongside existing
recovery v0.2, revision v0.2 and finishing v0.2 pins. This is a proposed name,
not a supported pin today. Keep the root envelope unchanged. Unsupported combinations
fail closed. Historical absent-pin admissions, serialized requests, fingerprints,
receipts and checkpoints keep their exact current semantics.

Application code selects one route from validated structured judgments. It must
not infer missing facts, retained support, useful URLs or authority from issue
summaries, category names alone, URL text or topic-specific rules. Research still
chooses the actual bounded semantic investigation action through its existing call.
The route grants no publication authority.

Apply the following ordering only to a valid WITHHELD review under the new pin:

1. **BLOCKED:** CRITICAL or unknown issue category; rights/privacy/consent/retention
   or provenance/integrity failure; DUPLICATE/UNRESOLVED continuity; invalid context
   binding; absent sufficiency audit; UNASSESSABLE stopping; focused scope; prior
   corrective opportunity consumed; or no useful finding. Preserve the veto.
2. **ACQUISITION_CANDIDATE:** at least one material UNANSWERED or UNINSPECTED
   requirement, PREMATURE stopping, every issue category `coverage` (or no issues),
   all claims supported, summary supported, qualifications preserved, and every
   material requirement reported faithfully. Require all other material requirements
   to be established or to have one of those two missing-evidence statuses.
   This is a narrow acquisition-only objection. A verdict of REJECT alone neither
   authorizes acquisition nor bypasses these conditions.
3. **RETAINED_ONLY:** the existing retained-correction issue/severity/continuity
   predicate passes, all material requirements are ESTABLISHED or
   REPORTING_OMISSION_ESTABLISHED, and a representation defect is attributed to
   already retained, inspected evidence in the complete cited review feedback.
   Stopping may be JUSTIFIED, LIMITED **or PREMATURE**. PREMATURE alone does not
   prove an acquisition gap. Every material repair issue must reference retained
   inspected observation identities; any cited finding must belong to the original
   proposal. The application validates those bindings, not semantic entailment.
   The reviewer supplies the representation judgment, and a fresh independent
   review must judge whether the model-authored repair actually resolves it.
   No material acquisition gap, hard veto or missing/unsafe original authority
   is permitted. Full feedback and current retained-evidence authority remain
   mandatory; no new tools are available.
4. **BLOCKED / AMBIGUOUS_REMEDY:** every other combination. In particular mixed
   acquisition/support defects, CONFLICTED or UNAVAILABLE material requirements,
   missing evidence with JUSTIFIED/LIMITED stopping, and PREMATURE stopping with
   neither an acquisition gap nor a demonstrated retained-evidence representation
   defect do not silently become text-only correction.

Nonmaterial issues with unknown/safety categories also block. Nonmaterial coverage
statuses do not create an acquisition target. Existing non-WITHHELD useful-partial
recovery remains unchanged, subject to the shared opportunity limit below.

This conservative rule deliberately refuses some potentially useful repairs:
faithful narrowing of a partial answer, acquisition to resolve a conflict, or an
alternative to an unavailable source may be legitimate. Existing fields cannot
reliably distinguish all those cases without further semantic interpretation.
The first revision should measure those false refusals rather than add a classifier
call or pretend a category proves retained support. An independently reviewed
broader contract can follow if evidence warrants it.

### Admission and source leads

ACQUISITION_CANDIDATE is eligibility for an opportunity, not admission of a tool
call or proof of source feasibility. Require at least one retained candidate with
usable original-source locator within the accepted task/source boundary and current
URL/operation-specific effective authorization, plus the existing researcher
decision targeting a review-bound eligible
requirement. Candidate metadata is untrusted and never factual evidence. No lead
means BLOCKED / NO_AUTHORIZED_LEAD, with no speculative decision/tool call.

Here, **admitted scope is not membership in `source_scopes`**. That locator list is
bounded, non-exhaustive and may be `NOT_ENUMERATED`. An independently retained,
task-eligible public candidate can qualify with no positive grant locator when
the existing effective permissions allow its fetch, inspect and store operations
under `ADMIN_PUBLIC`. Resolve each operation through the existing URL-specific
authorization boundary (`operation_permission()` / `access_for()` in
`src/pib/adapters/research_tools/http.py`); do not add a parallel permission rule
or require a `SOURCE_RIGHTS` basis where the existing contract accepts ADMIN_PUBLIC.
Global permission does not override an explicit matching restriction, expiry,
revocation, consent, lifecycle, retention/storage, policy-readiness or URL/network
safety failure. Preserve operation-specific authority and normal commitment,
retained-context and publication/display rights checks. No permission or content
is fabricated from a catalogue omission. This consumes existing #165 semantics
without changing #165 implementation or claiming its historical deployment.

An arbitrary URL in reviewer criticism cannot enter the eligible candidate set or
gain a source permit. A suggested URL is usable only if independently present in
the normal retained candidate set and admitted through existing authorization.
Unknown availability is not proof of feasibility: refresh normal capability/rights
observations before admission; unknown policy or missing permission refuses. Known
permission still cannot guarantee network success or useful evidence. Fetch failure
retains its typed outcome and consumes the appropriate ordinary allowance.

Before spending, require known call, step, tool and ordinary action headroom and
a credible finishing envelope for new synthesis and mandatory independent review.
Include pending selectors and enabled repair/downstream attempts once. Revalidate
owner, programme, source rights, flags, privacy and lifecycle on resume, dispatch,
content commitment and context release using existing guards. Revocation cannot be
overridden by a retained candidate or the remedy pin.

**Child B dependency:** [#169](https://github.com/suyog19/personalized-information-brief/issues/169)
owns the correction/review feasibility strategy, conservative bounds, tariffs and
false-refusal measurements. #168 must consume that approved feasibility check via
the existing gateway, without introducing a second ledger, reservation subsystem,
ceiling increase or hold release. Until that strategy can bound the recovery
finishing context, unknown or insufficient token/money/programme capacity refuses
acquisition. Positive remaining balance, nominal actions and free call slots are
insufficient. A preflight is not an atomic future spending guarantee; every request
still passes normal durable admission.

### Executable sequence: #168 first, acquisition activation after #169

Choose the **classification/inert-control-path sequence**, not an implied approved
financial implementation in #168:

1. **Now (Phase 1):** publish this corrected documentation and deterministic
   baseline evidence for owner GO/HOLD and independent contract/QA challenge.
   No production code changes are authorized by this document.
2. **#168 Phase 2A, only after explicit GO and Gate A:** implement the classifier,
   version reader and bounded checkpoint/closure paths with synthetic tests.
   Keep the new optional remedy pin absent from default/live admission snapshots.
   Existing admissions and retained-only production behavior remain exact. Test
   the PREMATURE representation repair through the new route using synthetic
   opt-in requests. Acquisition candidates terminate at the inert feasibility
   boundary with `FEASIBILITY_UNAVAILABLE`, zero new acquisition dispatch and the
   original veto. A missing feasibility implementation cannot become an ALLOW.
3. **#169, separately approved:** design and implement feasibility through the
   existing gateway, accounting for correction plus mandatory review and bounded
   acquisition finishing context. #169 consumes #168's declared route/context
   requirements; it does not require #168 acquisition to be enabled. No second
   ledger, arbitrary callback that can mint authority, reserve release or broad
   token ceiling increase is introduced.
4. **#168 Phase 2B:** bind only the approved, versioned #169 feasibility method to
   the dormant route. Its input binds the original run/programme, route/review,
   actual model/context/output ceilings, remaining action envelope, tariffs and
   consumed/reserved usage. Its result is feasible, refused, or unknown, with the
   authority/usage/version attribution needed for current revalidation. This
   describes required information, not a new financial-port implementation.
   Unknown/stale/refused results fail closed. Existing atomic request admission
   remains decisive. Run positive/negative acquisition, replay and integration QA;
   record the contract/QA gate before making the pin available for new admissions.
   Live configuration, paid experiments and deployment still need separate approval.

Phase 2A alone **does not complete #168** or prove positive acquisition recovery.
Keep #168 open through Phase 2B and its full acceptance matrix. This sequence lets
#168 classification work precede #169 without pretending nominal headroom proves
affordability or waiting for an acquisition path before designing its feasibility.

### Bounds, history and completion

For new-pin admissions, one post-review corrective opportunity may be selected:
retained-only correction OR bounded acquisition, never both in succession. Reuse
existing durable correction/pass counters and original-completion storage; persist
the selected route, original review fingerprint and eligible requirement identities
in the same checkpoint before returning to corrective execution. Decline consumes
the opportunity and cannot fall through to a different remedy on resume. A gap
pass already used for a qualified result also bars a subsequent retained correction
under this pin. Legacy multi-route behavior stays unchanged.

Acquisition uses at most `min(3, ordinary remaining allowance)` tool actions with
existing per-action request admission and duplicate keys. It cannot replenish any
run/programme limit. Invalid/stale references, duplicates and voluntary stop close
the pass under existing closure rules. Record whether tools were attempted,
evidence actually changed and a new judgment was attempted as separate facts.

Preserve the complete original proposal, review, disposition, evidence dependencies
and receipts. Derive v0.2-style review-bound target identities only for requirements
allowed by this remedy route; do not globally broaden `material_gaps()` or its
legacy reference projection. Resume must validate the new route and its original
fingerprint as well as the existing run/owner/counter/evidence bindings.

Zero acquisition with no fresh judgment may retain the exact original completion
only behind existing unchanged-evidence/no-prior-judgment/current-authority fences.
If that original completion is WITHHELD, it remains WITHHELD and cannot enter
composition. Tool attempts with no useful evidence must not be described as
successful gap closure; retain typed failures and either independently assess the
updated investigation or terminate safely if admission fails. Any new evidence
requires new synthesis and fresh complete independent review. No fallback to a
prior qualified completion after new evidence or an attempted new judgment.

A fresh review may accept, qualify or withhold. All ordinary review, Fidelity,
rights and publication gates apply. A repeated objection closes this opportunity;
no extra retained correction or second acquisition pass. Unknown/STARTED/ambiguous
operations retain existing replay fences; no new identity is created to retry them.
An unpaid predispatch refusal has no provider receipt/charge and remains distinct
from provider failure. Terminal predecessors remain immutable.

Extend existing admission/closure events with the route, fixed refusal reason,
original review reference/fingerprint, bounded target references and actual counts.
Full feedback stays in its current private boundary; do not copy URLs or private
report text into new public diagnostics. Do not relabel historical events.

## Capability–requirement–scenario–test–result–evidence matrix

This is change-specific traceability for existing Research sufficiency/recovery,
not a new functional baseline. Every proposed-route result below is **PLANNED**;
the baseline regression result is recorded separately. Synthetic fixtures establish
control flow, never source usefulness or real-model semantic quality.

| ID / requirement | Synthetic setup and sequence | Required result / prohibited outcome | Planned evidence |
| --- | --- | --- | --- |
| A1 Representation repair | Covered material requirements, supported retained observations, cited repairable representation omission; JUSTIFIED/LIMITED/PREMATURE variants; serialize/resume | RETAINED_ONLY even for PREMATURE; zero tools; fresh review; original veto retained; no fabricated support | Extend bounded-correction and correction-context unit fixtures; runtime correction cohort |
| A1n Genuine acquisition gap | Same PREMATURE label, but one material requirement UNANSWERED; no other hard veto | Never RETAINED_ONLY; ACQUISITION_CANDIDATE only if all acquisition conditions pass, otherwise blocked | Paired generic regression with A1; no historical/topic identifier |
| A2 Missing acquisition | Faithfully reported UNINSPECTED requirement, PREMATURE stop, useful findings, authorized retained lead and feasible capacity | One bounded pass; validated source receipt/observation; new synthesis and independent review determine final publication; original review unchanged | New route unit test plus gap-capacity fixture and real disposable Dapr/PostgreSQL workflow |
| A3 No authorized lead | Same audit, reviewer-only URL, foreign scope, disabled source, unavailable permission, or revoked grant | No unauthorized tool/content/context release and no fallback correction; WITHHELD | Tool authorization integration and route negatives, with #165 pin independently present/absent |
| A3a Unlisted public URL | Independently retained task-eligible candidate; `source_scopes` empty/NOT_ENUMERATED; current fetch/inspect/store public flags ON; no positive grant or matching restriction; policy ready | Candidate eligible through current ADMIN_PUBLIC operation permissions; no catalogue-membership denial; still requires #169 feasibility and all dispatch/commit/publication gates | Real permission adapter fixture plus new-route opt-in fixture |
| A3b Explicit restriction | A3a with matching active fetch or retention restriction, expiry/revocation or unavailable policy | Deny before content dispatch/commit as appropriate; public flags/catalogue omission cannot override; original veto preserved | Parameterized actual permission adapter and route negatives |
| A3c Reviewer-only URL | A3a permissions but URL occurs only in reviewer prose, absent from independently retained candidates | NO_AUTHORIZED_LEAD; no automatic candidate insertion or fetch despite global flags | Route fixture asserting no provider/tool dispatch |
| A4 Hard veto | CRITICAL, unknown category, privacy/rights/provenance failure, DUPLICATE/UNRESOLVED continuity | BLOCKED regardless of URL, budget or category elsewhere; no extra work | Parameterized routing and publication negatives |
| A5 No useful finding | Missing requirement but no retained supported finding | WITHHELD; no speculative extra research | Route fixture |
| A6 Capacity | Each exhausted inclusive limit; pending reservations; unknown wrapper/programme; insufficient pair tokens/money | Refuse before avoidable dispatch, accurate reason; no reserve release or fake receipt | Child B gateway tests and gap-capacity boundary tests |
| A7 Independent veto | New authorized evidence; fresh reviewer rejects or objects materially | WITHHELD; no composition/publication or second remedy | Gap-capacity fixture and terminal-history assertions |
| A8 Single pass/replay | Parallel searches, duplicate action, stale/foreign refs, crash before/after dispatch/checkpoint | At most three ordinary tool actions; one remedy; exact successful receipt reuse; ambiguous work not redispatched | Gap-reference checkpoint tests and real DurableModelGateway integration |
| A9 No progress | Model stop, denied/failed fetch, no useful evidence, admission refusal | Truthful closure; exact original WITHHELD stays withheld when reuse is valid; changed evidence/judgments never rolled back | Zero-acquisition and typed-failure fixtures |
| A10 Ambiguous remedy | Conflicted/unavailable material requirement, mixed support/coverage, limited stopping with missing facts | BLOCKED / AMBIGUOUS_REMEDY; no prose classifier or automatic text repair | Route classification truth table, including legitimate false-refusal examples |
| A11 Compatibility | Absent pin, legacy v0.1 and optional v0.2; fully supported/qualified ordinary result; focused child | Byte-exact existing requests and receipts, root envelope unchanged; no inherited new semantics | Admission-version, golden request, gap-runtime and focused-scope regressions |
| A12 Lifecycle and authority | Owner mismatch, consent/retention expiry, revoke between eligibility/dispatch/commit/review/publication | Current guard wins at each boundary; originals and charges remain attributable | Existing lifecycle integration with new-route checkpoint coverage |
| A13 #169 sequencing | Phase 2A synthetic opt-in candidate with no approved feasibility implementation; then Phase 2B with attributed feasible/refused/unknown/stale result | Missing/unknown/stale/refused feasibility causes zero acquisition; only approved feasible path can reach normal atomic dispatch; no default pin before readiness | Version/admission and gateway boundary fixtures; Phase 2A is not issue closure |

These are explicit fixture specifications for Phase 2, not implemented tests or
PASS claims. In A1 use a generic retained source passage and supported finding,
all material coverage ESTABLISHED, a MATERIAL `missing_recognition` issue citing
that observation/finding and PREMATURE stopping. Preserve the exact first review,
model-authored corrected representation, and fresh ACCEPT/REJECT review variants.
In A1n change one material row to UNANSWERED with no supporting observation and
use a MATERIAL `coverage` issue: PREMATURE must not route it to retained-only.
Missing citations, uninspected/foreign observation refs or original-authority loss
are separate negative variants, not evidence-sufficient repairs.

Independent QA must challenge both false acceptance and false refusal, including
reviewer-only URLs, qualified-to-gap-to-withheld chaining, zero-action closure and
failure after acquisition. Reviewer findings cannot confer source/spending authority.
Recommended review lanes: Research Intelligence; Evidence & Independent Evaluation;
Product & Platform for gateway/checkpoint changes. This draft has no independent
review verdict and must not be represented as Gate A PASS.

## Cost, risk and semantic acceptance plan

No mandatory extra model call. Retained-only uses the existing synthesis/review pair.
Acquisition adds up to three ordinary tools, bounded decision calls and a new
synthesis/review pair with configured selectors/repairs/downstream gates included
in admission. Exact cost and latency depend on actual bounded request sizes, tariffs,
provider outcomes and retained reservations; no numeric spending authority is
inferred. Local routing/serialization work is bounded by the existing audit limits
(40 requirements, 30 issues). No claim of cost savings is established.

Primary risks: wasted acquisition, no useful evidence, falsely blocked legitimate
repair, wrong semantic coverage judgments, stale rights, replay duplication and
unaffordable reassessment. Conservative classification and Child B preflight reduce
some risks but do not prove semantic correctness or guarantee completion.

After contract approval and deterministic/integration QA, prepare a separately
authorized Development-only paired study using new synthetic/general scenarios:
representation omission, genuinely inspectable missing evidence, unavailable lead,
mixed defect, hard veto and limited capacity. Pin baseline/candidate revisions,
models, prompts, schemas, source rights, prices and run/operation identities. Use
matched scope/source snapshots and equivalent bounded budgets. Do not access sealed
Validation/Holdout or replay historical paid operations. Preserve adverse results.

Measure independently verified material requirement coverage, new useful evidence,
final quality/disposition, correct withheld outcomes, false route admission/refusal,
avoided and wasted corrections, failed/unknown operations, model/tool calls, actual
tokens, settled cost plus unresolved exposure, latency and local admission work.
Capture first review, route/admission, action receipts, synthesis, fresh review,
Fidelity and final visible result. A baseline/candidate difference is not evidence
of causality without matching context. Owner study approval must set case count,
USD ceiling, prices, stop conditions and unknown-charge treatment before execution.

## Verification and decision requested

Unpaid baseline verification on this branch:

```powershell
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_evidence_gap_recovery.py tests/unit/test_gap_requirement_references.py tests/unit/test_evidence_gap_capacity.py tests/unit/test_bounded_research_correction.py tests/unit/test_research_reconciliation_revision.py tests/unit/test_gap_admission_versions.py -q --tb=short
```

Result: **114 passed in 6.31 seconds**. These unmodified tests verify existing
control paths only. No proposed-route fixture or production code has been added.

Follow-up offline reproduction: Python 3.11 through
`.venv-ci/Scripts/python.exe -`, using `pytest.MonkeyPatch.context()` and
`tests.unit.test_evidence_gap_recovery.configured(patch, 'finish',
capacity='v0.2', gap_version='v0.2')`. Verified both effective optional pins with
`component_versions()`. Wrapped the synthetic model's review output to set the
missing comparison to UNANSWERED, stopping to PREMATURE, and one MATERIAL
`coverage` issue, retaining QUALIFY. Ran two production `execution.step()` calls,
passing the first working state to the second. Assertions passed: first disposition
WITHHELD, no gap pass, no eligible material-gap references, retained correction
feedback present; second step performed exactly two model requests, fresh review,
zero tools, terminal WITHHELD and an unchanged original completion. This directly
reproduces the routing class under the effective v0.2 pins. It uses synthetic ports,
not the private historical journey, durable reservations or a provider. It cannot
establish historical affordability or semantic source usefulness.

The initial issue read had no comments. The later owner review records HOLD and
requests these revisions. Approval is still pending; neither the review's support
for the direction nor automated goal continuation is a contract approval.

`scripts/check_onboarding_readiness.py` passed across 5,157 tracked paths and
2,124 relative Markdown links, including this proposal. `git diff --check` passed.
After the owner-requested revisions, reran the same six test modules plus
`tests/unit/test_public_source_operation_permissions.py`,
`tests/unit/test_public_source_acquisition.py` and
`tests/unit/test_source_access_context.py`: **197 passed in 6.91 seconds** with
the same pytest command/options. The public-operation fixture exercises an unlisted
URL with no grants and each ADMIN_PUBLIC flag combination; matching restrictions
and expired authority are separately denied. These establish existing authorization
semantics, not the new route. The executable baseline pair below also passed:
PREMATURE plus established representation can finish QUALIFIED after fresh review;
PREMATURE plus missing material evidence remains WITHHELD. Both currently use zero
tools. Source and test files remain unchanged.
Full FAST, Ruff/mypy/frontend, disposable PostgreSQL/Dapr, browser and fresh-clone
checks were not run for this documentation-only proposal. No paid calls, hosted CI,
configuration changes, reserve release, deployment or merge occurred. Publication
of this documentation-only draft PR is requested by the owner's review comment;
it does not authorize production implementation or merge.

Owner decision: approve or revise the narrow classification, one shared corrective
opportunity, independently retained original veto, optional compatibility pin and
fail-closed Child B feasibility dependency. Approval of this draft alone does not
claim independent challenge or resolve the capacity readiness gap. Phase 2 begins
only after the protected contract decision and remaining Gate A gaps are resolved.

## Reproducible baseline evidence for the owner's regression pair

Run the following Python block through `.venv-ci/Scripts/python.exe -` from the
repository root. It invokes the unchanged production step with synthetic ports and
asserts both effective v0.2 pins. It demonstrates why PREMATURE alone cannot select
the remedy: both classes currently enter retained correction, although only the
first has established evidence. The proposed classification's rejection of
retained-only for the second class is a future regression requirement, not a
claim that the baseline already implements it. No provider, database or credentials
are used; pytest's monkeypatch restores all changes on exit.

```python
import asyncio

from pytest import MonkeyPatch

from pib.application.research_capabilities import component_versions
from pib.core.evidence_gap_recovery import material_gap_references, material_gaps
from pib.core.research_review import IndependentResearchReview
from tests.unit.test_evidence_gap_recovery import configured


async def exercise(representation_only):
    with MonkeyPatch.context() as patch:
        execution, record, sessions, model, tools = await configured(
            patch, "finish", capacity="v0.2", gap_version="v0.2"
        )
        versions = component_versions(sessions.value.start)
        assert versions["research-evidence-gap-recovery"] == "v0.2"
        assert versions["research-finishing-capacity"] == "v0.2"
        original_generate = model.generate

        async def generate(request, output_type):
            response = await original_generate(request, output_type)
            if "sufficiency" in response.output:
                audit = response.output["sufficiency"]
                if representation_only:
                    audit["requirements"].pop()  # Remove synthetic missing comparison.
                else:
                    audit["requirements"][-1]["status"] = "UNANSWERED"
                repaired = representation_only and model.reviews == 2
                audit["stopping"] = "JUSTIFIED" if repaired else "PREMATURE"
                audit["stopping_reason"] = "Inspect the retained representation objection."
                response.output["issues"] = (
                    []
                    if repaired
                    else [
                        {
                            "severity": "MATERIAL",
                            "category": "missing_recognition"
                            if representation_only
                            else "coverage",
                            "summary": "Retained representation omitted."
                            if representation_only
                            else "The comparison needs new inspected evidence.",
                            "finding_refs": [model.proposal.outcome.findings[0].finding_ref]
                            if representation_only
                            else [],
                            "observation_refs": [model.sources[0].observation_ref]
                            if representation_only
                            else [],
                        }
                    ]
                )
            return response

        model.generate = generate
        first = await execution.step(record)
        assert first.result_ref is None and not first.working_state.get("gap_recovery_used")
        original = first.working_state["correction_original"]
        review = IndependentResearchReview.model_validate(original["review"])
        assert review.verdict == "QUALIFY" and review.publication_disposition == "WITHHELD"
        assert review.sufficiency.stopping == "PREMATURE"
        if representation_only:
            assert all(r.status == "ESTABLISHED" for r in review.sufficiency.requirements)
        else:
            assert any(
                r.material and r.status == "UNANSWERED" for r in review.sufficiency.requirements
            )
        assert not material_gaps(review) and not any(material_gap_references(review))
        assert first.working_state["correction_feedback"]["issues"]
        before = len(model.calls)
        second = await execution.step(
            record.model_copy(update={"working_state": first.working_state})
        )
        assert second.result_ref and model.reviews == 2 and not tools
        assert len(model.calls) - before == 2
        assert second.working_state["correction_original"] == original
        assert sessions.finished.disposition == ("QUALIFIED" if representation_only else "WITHHELD")
        print(
            "PASS:",
            "PREMATURE + established representation"
            if representation_only
            else "PREMATURE + missing material evidence",
            "=> retained-only baseline, zero tools, fresh review",
        )


async def main():
    await exercise(True)
    await exercise(False)


asyncio.run(main())
```
