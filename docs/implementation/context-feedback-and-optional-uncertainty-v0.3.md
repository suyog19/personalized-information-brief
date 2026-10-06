# Context progress and optional uncertainty: Agent v0.3

This is a bounded revision to PR #13, preserving its shared semantic contract v0.1
and permission/preference/requirement/exclusivity behavior. It does not modify the
evaluator, corpus, human labels, WorkingIntent, provider response schemas, Runtime
architecture, canonicalization or downstream responsibility.

## Capability feedback

`ContextLookupFeedback` is an Agent-owned input-only PII type. Its feedback ref, request,
outcome, returned refs, post-attempt available basis refs and truncation status
are supplied to both Formation and Fidelity. Outcomes distinguish returned
candidate evidence, successful empty (`NO_RELEVANT_EVIDENCE`), successful but
already supplied (`NO_NEW_EVIDENCE`), and suppression without capability I/O.
The model still assesses semantic relevance. Empty does not mean universal absence.

The existing MemoryPort and ContextResult are unchanged. PortError and invalid
capability results propagate as controlled errors before successful feedback;
no technical error becomes empty evidence or a semantic guess. Feedback cannot
be cited as user/world facts. Authorization and provenance validation are unchanged.
Fidelity findings can cite only actual supplied feedback refs in addition to user/context
evidence. Formation cannot cite feedback refs as WorkingIntent evidence; the two
support sets remain separate. This integration was checked deterministically after
the paid smoke exposed invented feedback citations in its direct seeded review.
The final citation integration has not received a second paid smoke.

The Agent keeps bounded feedback during one step, including initial conversation
lookup. It does not add durable state, persistence, retries or a generic Runtime
cache. Effective scope is context kind plus the sorted unique candidate-ref set;
an empty set means the full supplied ref scope. Changing revision, request wording,
ref order/duplicates or a nontruncated result bound cannot repeat that scope without
new received evidence refs. New evidence acquired elsewhere permits semantic
reassessment, and a previously truncated result can be expanded. Suppression
itself does not erase successful truncation history. A changed scope/new evidence
still needs a materially relevant semantic reason; the structural guard does not
claim to judge that relevance.

This conservative same-step rule prevents paraphrasing from causing duplicate
capability execution. Reinterpreting previously supplied evidence does not require
fetching the same bounded records again. Feedback is not persisted across steps;
a future durable integration must preserve attempted-capability history explicitly
if it requires cross-step guarantees. Existing generic cycle/call bounds remain;
a model that refuses semantic progress can still hit a resource limit rather than
being forced into a fabricated proposal or a falsely semantic inability outcome.

## Semantic uncertainty and clarification

Versioned Formation/Fidelity role prompts v0.3 append the exact original shared
fragment. Before calling a gap BLOCKING, Formation asks whether truthful,
responsible, explicitly qualified fulfilment can proceed in the affected scope.
Scope-dependence, relevance gains, ambiguity and useful questions alone are not
blocking grounds. Missing identity/applicability can still genuinely block a
specific claim/obligation. Optional uncertainty is preserved rather than guessed;
one consequential question can be skippable when safe, and preservation is
preferred when interruption is not justified. There is no jurisdiction-specific
routing, scenario counter or keyword rule, and no additional clarification call
path is introduced.

Fidelity narrowly challenges clearly nonblocking BLOCKING classifications and
semantic dependence on repeating unsuccessful context without a new basis. It
can emit REVISE findings (`UNCERTAINTY_CLASSIFICATION_DRIFT`,
`CONTEXT_FEEDBACK_IGNORED`) or CLARIFY for genuine missing authority. It does not
execute capabilities or become a control engine. Existing clarification actions
still return before review; seeded critic evidence therefore qualifies the critic,
not a claim that every intermediate clarification was reviewed.

## Verification and cost-controlled smoke

Deterministic tests cover actual lookup suppression, new basis/truncation,
authorized evidence propagation into both roles, decision/control preservation,
blocking waits and unknown-reference rejection, original PortError propagation,
and all four requirement strengths. They are plumbing evidence, not model quality.
Provider response schema hashes remain those of the accepted semantic-v0.1.2
schemas. No schema probe is required because no submitted response schema changes.

Seven independent end-to-end fixtures and one combined seeded Fidelity challenge,
one trial each, gpt-6-sol. Four isolated UNCERTAINTY_HANDLING calls reuse the
unchanged calibrated grader-v0.3.2 prompt/schema/validation; no ten-grader sweep,
calibration, Luna, full DEV, full VAL or HOLDOUT. The empty fixture supplies an
authorized prior-conversation reference whose bounded fixture lookup is empty,
so real Formation observes empty-success feedback before choosing its next path.
All scenarios are synthetic smoke fixtures, not new benchmark labels. The career
sentinel reuses the existing permission smoke expression. No corpus files are read
by the runner. Projected cost is recorded before any paid execution; a $5 check
and per-call reservation guard stop execution rather than exceeding the estimate.
The smoke and report will record actual normalized calls/tokens, elapsed time and
estimated USD, with billed cost unknown where not reported.
