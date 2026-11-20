# Attention obligation semantics v0.1

## Model-facing commitment authority, 19 November 2026

The retained Demo cases in issue #241 exposed a mismatch. The proposal schema
offered `CANCEL` and `SUPERSEDE`, so a response could pass schema validation and
receive an independent ACCEPT before `validate_attention()` rejected the action.

New Research admissions pin `attention-commitment-authority:v0.1` in the optional
capability snapshot. Enabled Attention paths suffix their proposal schema and both
prompt versions with `-commitment-authority-v0.1`. The qualified demo path uses
proposal schema `attention-v0.3-commitment-authority-v0.1`, proposal prompt
`attention-proposal-v0.8-commitment-authority-v0.1` and independent review prompt
`attention-review-v0.7-commitment-authority-v0.1`. The review output schema keeps
its existing version. The same proposal schema restriction carries through any
previously authorized bounded correction.

Every resolution must cover one admitted outstanding commitment and use
`RECONSIDER` with a bounded future time. A replacement must belong to the same
information need, continue the same obligation and remain eligible for delivery.
Independent review assesses semantic continuity. Application checks enforce
coverage, ownership, deadline and candidate disposition. Cancellation and
supersession remain application actions, and only actual publication fulfils the
obligation. An invalid action from a nonconforming transport fails parsing before
review.

An admission without the pin keeps its original instructions, schema, request
fingerprint and replay path. Both routes use the existing decision receipt and
reader. Runtime records the proposal schema version against the operation ref.
Local structured-schema tests cover the OpenAI schema and Anthropic projection.
Live provider schema acceptance and semantic effectiveness remain unverified.

## Reference ownership clarification, 17 October 2026

The owner-authorized closure correction makes the existing reference restriction
explicit; `validate_attention()` is unchanged. `NeedAttention.personalization_refs`
and `CandidateAttention.user_knowledge_refs` contain only currently authorized
User Understanding narrative IDs for that need. Scoped feedback uses its existing
`AttentionFeedback.feedback_ref` in general `basis_refs`. Publication associations,
feedback IDs and narrative IDs do not acquire one another's authority through prose.
With no authorized narratives, both personal-reference fields remain empty even
when scoped feedback legitimately informs the attention assessment.

The core reference definitions and opt-in shared instructions use one authoritative
reference guidance. Schema descriptions were deliberately left unchanged to preserve
historic durable-operation schema fingerprints; explicit guidance carries the rule.
Production semantic executions use proposal prompt v0.13 and
review prompt v0.12, with reference-ownership capability v0.1. Existing wire v0.4,
review policy v0.6, rights checks, consent/retention/deletion boundaries and legacy
prompts remain compatible. An independent reviewer must assess reference kind as
well as semantic support; a false ACCEPT still cannot waive deterministic admission.

The original frozen longitudinal scenario is within Cluster 4: its feedback explicitly
applies to the brief and information need, not durable global learning. No scenario
replacement or expectation relaxation is needed. The authoritative workbook defines
USR-08 as feedback capture; only history, scoped reassessment and continuity from
USR-10 are included here. USR-09 feedback-driven learning and broader USR-10 adaptation
remain with User Understanding/Cluster 5. No feedback-to-narrative write is introduced.

Earlier obligation correction and historical evidence follow.

17 October 2026. Clarifies existing states; no CanonicalIntent, permission, obligation
or deterministic publication policy is redefined. The nine approved principles hold.

| Responsibility | Existing representation and constraint |
| --- | --- |
| Authorized selection | Candidate SEND; need SEND; meaning READY. Exposure and fulfilment require actual publication. |
| Discretionary postponement | Candidate DEFER and bounded reconsideration; an existing OPEN/PENDING commitment is reconsidered, not cancelled. Currently protected findings cannot DEFER. |
| Justified inability | Need BLOCKED, meaning BLOCKED and protected candidate BLOCK, with evidence-backed private reason and bounded reconsideration. Obligation remains outstanding. |
| Legitimate exclusion | Candidate SUPPRESS only when no effective protection or outstanding commitment prevents it. Need BLOCKED never licenses protected SUPPRESS. |

`effective_attention_policy()` retains supplied protection under UNCHANGED, preserves
conservative protection for unresolved assessments, and allows independently reviewed
operational interpretation only within original CanonicalIntent. Permission denial
requires BLOCK regardless of importance. Future obligations can remain OPEN/PENDING
while discretionary information defers; this does not postpone a currently binding
communication occurrence or protected finding. Research gaps remain distinct from
unsent communication as specified in blocked-obligation semantics v0.1.

The failed calibration proposal deliberately changed every candidate to SUPPRESS
while retaining need/meaning BLOCKED. It was not generated by the Attention model.
The evaluator had complete protected refs/candidate_index but incorrectly asserted
that the protected finding was blocked. Existing guidance mixed inherited SEND
requirements, semantic BLOCK exceptions and requirement clarification across separate
paragraphs. This is an integration and attention-to-fields weakness, not missing
evidence or an ambiguous CanonicalIntent right to suppress the required finding.

The opt-in correction uses one shared `OBLIGATION_SEMANTICS_GUIDANCE` for proposer
and evaluator, removing inherited duplicate decision-state directives from those new
instruction variants. `obligation_review_input()` joins candidate_ref/finding_ref,
effective protection and the actual proposed candidate/need actions using the existing
policy function. It adds no verdict, scoring, new factual representation or authority.
The evaluator must independently review the interpretation against full canonical
requirements/evidence and cite candidate contradictions. Deterministic guards are
unchanged and remain final enforcement, even for an independent ACCEPT.

Production opt-in uses `AttentionIntelligence.evaluate(semantic_meaning=True)`;
the application chooses the requirement and obligation review flags together.
Neither calibration-only guidance nor a separate evaluator input is required.
`obligation_review_input()` is included in the actual production reviewer envelope.

For ASSESSED, `policy_basis_refs` contains exactly the one canonical_ref. Original
expression/evidence refs belong in general basis_refs, not in this authority field.
An extra ref is rejected, never silently stripped. Phase-one real calibration passed
all nine independent Attention comparisons; generated proposal then added an expression
evidence ref to this field and failed strict validation before review. That attempt
remains recorded. A reference-only clarification resumes only unfinished operations;
successful settled reviews are retained rather than repeatedly evaluated.

Versions: proposal prompt v0.12, review prompt v0.11, review policy v0.6. Phase-one
v0.11/v0.10 source is preserved at `381042d`. The existing
Attention proposal/review v0.4 wire shapes remain; legacy prompts/policies and frozen
failures are preserved. No application/SQL enablement is claimed until calibration
passes. Existing independent Fidelity remains a separate actual-content veto.


## Bounded correction implementation clarification, 26 October 2026

New admissions may pin `attention-correction:v0.1` through the existing optional
capability snapshot. Legacy snapshots do not inherit the new correction flag.
One cited, actionable MATERIAL scope/omission/obligation/relevance objection can
return to the same proposal skill with unchanged admitted context, followed by a
fresh independent review. The reviewer is not assumed correct; supported alternate
scope is permissible. Rejected or unreviewed proposals cannot proceed. Privacy,
CRITICAL objections, foreign/missing context and structural invalidity do not gain
repair authority. Resource refusal and final veto retain their genuine reasons in
existing operations/events. No new canonical authority, semantic criterion or
exception to protection/qualification/fidelity rules is introduced.
[Implementation, synthetic evidence and remaining review](../quality/reports/e2e-resilience-20261026.md).
