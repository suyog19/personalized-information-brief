# Bounded research correction — implementation plan v0.1

Status: IMPLEMENTED; independent implementation review found no remaining blockers.
The owner subsequently authorized implementation and deployment to existing local DEV.
See [implementation and verification](../implementation/bounded-research-correction-v0.1.md).
Paid execution remains a separate owner action; historical reservations are unchanged.

Prepared 25 October 2026 on `feat/research-e2e-diagnostic-profile`, HEAD/base
`945e18f429731919d0380eadcd7d21c28cc1e37f`, with existing uncommitted diagnostic
changes. Preserve that work and the unrelated pre-existing Microsoft integrity edit.
The running diagnostic image is `pib-dev-eb623b6bf9eb-runtime:diagnostic-v0.1`;
active programme `research-e2e-diagnostic-v0.1-500k-20261025-02` uses 20 model calls,
500,000 tokens, 12 tools, 30 steps, 20,000 output ceiling and 300-second model
timeout. USD 2/run remains subordinate to the carried aggregate allowance.

## Verified trigger and scope

Run `res_979a380b3915c06851b8063397641999` completed with research publication
WITHHELD after independent REJECT. It retained six observation windows from five
pages, used 14 model calls and 11 tools, consumed 227,610 tokens and settled USD
0.566628 with no new unresolved reservation. At the first finishing decision,
`remaining_actions=1`, `finishing_model_calls=8`. Its two substantive issues were
`missing_sampling_condition` and `missing_signal_recognition`, with an additional
generic `coverage` issue. The revision count stayed zero.

Two independent gates blocked correction: `remaining_actions > 1` and membership
of every issue category in a six-name repair allowlist. Neither substantive category
matched. The sampling qualification is present in retained evidence. The Signal
objection is the reviewer's application of existing recurring-need criteria, not
proof that a particular Signal must be created. Recurring dispatch OFF does not
change accepted intent semantics. No Attention/composer/fidelity call ran.

The objective is one bounded, model-authored semantic correction followed by fresh
independent review and the normal publication path. No new agent, framework,
service, canonical semantics, publication authority or financial ledger.

## Planned corrections

1. **Align repair-category vocabulary.** Define/document the existing canonical
   general classes jointly in reviewer guidance and application eligibility.
   Missing material qualifications belong to `support`; missing supported continuing
   situation recognition belongs to `missing_recognition`. Keep detailed prose and
   exact cited finding/observation references. Retain unknown categories for diagnosis
   and refuse automatic correction for unknown, critical, safety, privacy,
   authorization or integrity objections. Do not fuzzy-match labels or merely add
   incident-specific strings. Keep the free-text category field compatible; publish
   all six existing canonical repair classes in versioned reviewer guidance/schema
   description, retaining exact-match application admission and unknown rejection.
   Version changed guidance/repair policy and its envelope; preserve historical
   schemas/receipts and existing rejection decisions. Do not reclassify old reviews.

2. **Separate semantic eligibility from resource feasibility.** Replace use of the
   generic exploration count as a proxy for whether any correction is possible.
   First determine whether the objections qualify for the existing one-correction
   policy. Separately assess the current calls, steps, token reservations, run cost,
   programme exposure, rights and version/owner validity. A wording/proposal correction
   consumes zero external investigation tool calls in this increment; one or zero
   remaining tools must not by itself prohibit it. Preserve unresolved
   continuity/duplicate vetoes. The first route is retained-evidence-only: a need for
   new acquisition is an explicit inability to repair within this bound, not permission
   to add a new investigation loop.

3. **Budget for the complete enabled path.** Extend existing finishing arithmetic
   to include one retained-evidence correction opportunity, without raising current limits or silently
   reducing configured composition attempts. Count resynthesis/re-review, any paid
   decision/skill/privacy calls actually required (including specialization admission
   on forced finish), Attention proposal/review, and
   composer/fidelity for each permitted attempt. Recompute after first review using
   current persisted usage, not the pre-synthesis `remaining` value. Check known
   upcoming request reservations with the existing byte/schema/overhead calculation;
   distinguish three guarantees: (a) protected call/step headroom for the configured
   enabled path, (b) exact admission for requests already constructible, and (c)
   conditional continuation for future requests whose input size depends on generated
   content. Do not label (c) guaranteed or release funds on its basis. Stop truthfully
   if an actual later request fails admission. Reuse pure sizing only; do not activate
   `OutputCapacityPolicy.prepare` or its CONCISE prompt/output-ceiling changes.
   Preserve per-operation runtime/programme admission as final authority. Do not
   create overlapping financial reservations or use average usage as spending proof.

   In this incident six calls remained after review. Evidence-only correction (2),
   Attention (2), one composition/fidelity attempt (2) fits the call count, but the
   configured second composition attempt requires another two. An additional paid
   decision also needs explicit room. Therefore do not claim the retained run could
   have completed the entire configured path with its remaining resources. Preserve
   correction headroom earlier, or truthfully decline it when it cannot fit.

4. **Use the existing correction loop over retained evidence only.** Reuse
   `review_attempts`, evaluator objections, research history and durable iteration
   identities. Give the model the complete cited objections and actual available
   actions. It may correct/narrow/remove a finding or propose supported World
   recognition from retained evidence. Enforce zero new discovery/inspection/tool
   dispatches during correction in application admission, not only prompt guidance.
   Revalidation of current owner/rights/context remains mandatory. No new paid decision
   call is assumed unnecessary: account for it or use the existing forced-finish path
   with specialization admission counted. No automatic broad-search restart. If the
   model cannot correct responsibly within retained evidence and the actual allowance,
   retain a truthful withheld result. Never manufacture a Signal or force agreement
   with a reviewer's preferred representation; a supported non-creation explanation
   must be independently assessed under the same criteria.

   Deliver cited feedback through a narrow optional, versioned ResearchInput extension
   reusing the existing `ResearchReviewIssue` type: original assessment reference and
   fingerprint, plus all original issue category/severity/summary/finding/observation
   references (maximum 30). Preserve the legacy text field/serialization for existing
   callers. This is a bounded input extension, not a new persistence family. Validate
   complete feedback and request bounds before dispatch. If it cannot fit, decline
   correction with an explicit overflow reason; retain the full original review.
   Do not strip references, drop issues or replace them with a truncation marker.

5. **Preserve independent re-review and history.** The revised complete proposal
   gets new operation identities, fresh evidence/context fingerprints and fresh
   independent assessment. Keep the original proposal, REJECT, cited objections and
   costs. Review all revised claims/qualifications and current authority; do not only
   check that objections were mentioned. Only a passing current review can proceed
   to existing Attention, composition, independent fidelity and atomic publication.
   A second material rejection stops; no third correction. Ambiguous charged outcomes
   stop paid continuation, never become a semantic retry or zero settlement.

6. **Make correction decisions visible.** Use existing research events/Workbench to
   expose eligibility, admission/decline reason, extra work allowed, original/revised
   review links, phase usage and final disposition. Explain whether correction was
   unavailable because of issue class, resources, authority or repeated rejection.
   Keep private prompts/passages out of generic telemetry. No new dashboard.

## Expected files

- `src/pib/core/research_review.py`: semantic repair policy/vocabulary and version.
- `src/pib/agents/research/models.py`, `agent.py`, `skills.py`: narrow versioned
  structured-feedback input extension reusing the core issue type, repair guidance and
  reviewer category guidance; preserve full evidence and independent criteria.
- `src/pib/bootstrap/research_execution.py`: phase-aware headroom, existing loop,
  full cited feedback, durable identities and observability.
- Reuse `src/pib/runtime/model.py` / `model/capacity.py` reservation helpers. Extract
  a small pure sizing helper only if needed; no runtime semantic decision or change
  to authoritative admission/accounting. Additional fields, if necessary, stay in
  the existing working state rather than a new durable subsystem.
- Existing focused unit/PostgreSQL/Dapr tests and README/status/architecture/
  onboarding/relevant versioned contract notes as required by the final change.
- No change to current 500k profile, prices, dollar ceilings, source policy,
  retention, consent, IAM or Agent #1 behavior. No frontend change unless existing
  event projection cannot expose the required reason.

## Deterministic acceptance before any live proposal

1. General missing qualification/recognition cases use the canonical vocabulary;
   unknown and critical/safety cases remain withheld. No identifier-specific logic.
2. A repairable retained-evidence defect can reach corrected synthesis/review with
   zero tool allowance, provided the full enabled downstream envelope fits.
3. A case needing fresh evidence stops explicitly; the correction route cannot dispatch
   a new search, inspection, knowledge tool or tool batch. Model-authored narrowing,
   removal, supported recognition and justified non-creation remain possible.
4. Calls, tokens, steps, run money and aggregate programme exposure independently
   prevent dispatch when insufficient, including six remaining calls with the
   unchanged two-composition-attempt configuration. Test precise boundary values.
5. First REJECT -> corrected proposal -> independent ACCEPT/QUALIFY -> normal
   Attention/composition/fidelity -> authoritative history/inbox where eligible.
   Second REJECT, changed owner/version, rights expiry or privacy veto never publish.
6. Crash/recovery and exact replay reuse identities and receipts without a duplicate
   paid operation. Unknown charged operations keep reservations and stop.
   Include full 30-issue feedback, oversized feedback/request refusal, no hidden
   truncation, specialization/privacy overhead and unknown future size cases.
7. Run focused Ruff/format/mypy/pytest and isolated PostgreSQL/Dapr checks; frontend
   checks if touched. Preserve frozen Development/Validation/Holdout separation.
   Reproduce incident control conditions using synthetic/domain-general fixtures;
   retained private evidence only within its existing rights/retention boundary.

Implementation must be reviewed as one coherent increment. A later owner-approved
deployment and separately bounded live test remain separate steps. Do not retry
existing paid runs or settle the USD 0.155866 / USD 0.368622 historical reservations.

## Independent review

Independent agent `/root/review_correction_plan` reviewed the original draft against
code/tests/contracts on 25 October 2026. Verdict: sound direction, with amendments
before implementation. Its three high-priority findings were: defer extra tool work;
specify complete cited feedback/overflow; distinguish call headroom from future
token/cost feasibility. It also requested an explicit compatible category policy.
All four are incorporated above. The same independent reviewer re-read the revised
plan and confirmed: "Amended plan resolves my review blockers and is suitable for
bounded implementation." No remaining blocking ambiguity was identified at planning
level. Implementation review must verify that admission matches actual wrapped model
calls and that the optional structured field preserves legacy serialization when
absent. This is approval of the engineering plan only, not deployment, paid execution
or semantic-quality acceptance.

An agent review is engineering feedback, not owner acceptance, human security review
or merge/deployment authority. No production code, configuration, DB, budget or running
installation was changed during this planning/review phase.
