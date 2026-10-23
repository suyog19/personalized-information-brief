# Cluster 6 independent feedback and fulfilment architecture review v0.1

19 October 2026. Reviewer: separately executed Codex agent
`/root/c6_feedback_fulfilment_review`; independent from the primary document author.
This is an architecture challenge for the Relevance & Personalization and Ongoing
Fulfilment & Meaningful Change lanes in `CONTRIBUTING.md`. It is not human owner,
security-owner, merge, spending or implementation approval.

## Reviewed evidence and method

Read-only source baseline: `sj-integrated`
`50c993b770118c5124ed220497e159438381cc56`. Reviewed the exact documentation below,
then challenged all S01-S28 in the [scenario matrix](cluster6-gate-a-scenarios-v0.1.md)
against the actual boundaries, including compound requests, stale historical scope,
privacy loss, duplicate dispatch and partial outcomes. SHA-256 identifies reviewed
bytes, independently of the uncommitted documentation's eventual revision:

| Document | SHA-256 |
| --- | --- |
| [Contracts](../contracts/conversational-intelligence-v0.1.md) | `a00f656b210d31e86f75a7d2415f7f9b94bd039fbfd57bc198c56cdb44773c0c` |
| [Architecture](../architecture/cluster6-conversational-intelligence-v0.1.md) | `ee117ea189a32551a7a40c8854ade6808ce4708b39a2e5f4f58f89088326f4d9` |
| [Scenario matrix](cluster6-gate-a-scenarios-v0.1.md) | `fabefbad621e8e1badf8a6a27f60fbfd13457d9794e6a8250ac376748c69609e` |

Read `AGENTS.md`, `CONTRIBUTING.md`, the QA standard, Agent #1 contract,
personalization-consumption and recurring-fulfilment contracts, user-understanding
privacy/retention candidate, C5 design resolutions and owner-decision record.
Inspected `src/pib/core/feedback.py`,
`src/pib/agents/knowledge_learning/feedback.py`,
`src/pib/application/feedback.py`, `fulfilment.py`, `research_history.py`,
`knowledge_capability.py`, `personalization.py`, `user_knowledge_learning.py`,
`research_personalization.py`, `src/pib/bootstrap/feedback_execution.py`,
`feedback_learning.py`, `conversation_learning.py`, and final-brief/attention/
learning-evidence persistence boundaries. Source inspection establishes existing
control shape, not semantic reliability or runtime compliance of proposed behavior.

## Findings and resolution

These concerns were raised to the author from baseline inspection before draft
review. Their original substance is preserved here; resolution is in the reviewed
design, not an assertion of implemented correction.

| ID / severity | Original concern | Reviewed disposition and scenario coverage |
| --- | --- | --- |
| FF-01 Major | Conversational routing could reinterpret feedback, execute C5's unsupported effects, or dispatch the same fact check twice. | Resolved in design: contract section 4 delegates original expression to C5, consumes its reviewed effects, retains USER_LEARNING-only execution and shared turn/effect mapping. Unsupported effects need an existing separately admitted owner interface. S02/S15/S16. |
| FF-02 Major | Allowing old-brief investigation might refresh C5 origins and evade capture-OFF, stale canonical/edit bindings or deletion cutoff. | Resolved: historical research authority expressly does not make historical feedback learnable; no replacement origin or current-brief substitution. C5 STALE/ineligible/unsupported remains truthful. S07/S13/S14. |
| FF-03 Critical | Narrow child success could update parent latest/history, monitoring, fulfilment, exposure or World truth. | Resolved: distinct scope-bound research admission/review/completion; explicit exclusions from all those parent paths. Old need scope and current authorization fence both persist. S07/S09/S10/S27/S28. |
| FF-04 Major | Conversation history could implicitly become learned memory or revive deleted knowledge, or a changed personalization snapshot could trigger a paid refresh. | Resolved: no learning consent inferred from conversation; independent learning/usage controls, origin/generation/cutoff/restore fences; no automatic stale refresh. S11/S13/S19/S25. |
| FF-05 Major | A new transcript store could invent retention authority or preserve revoked evidence through answers and diagnostics. | Resolved: finite existing-policy mapping required before persistence/work; selected-brief and dependency deadlines bound private content. Missing mapping disables the capability. Known derivatives and replay are denied; privileged purge and restore barriers preserve existing authority. S11/S12/S25/S26. |
| FF-06 Major | Acknowledgment/status exemption could conceal factual or personal claims, while mandatory review of every receipt would add unnecessary calls. | Resolved: only application-enforced fixed forms/allowlisted receipts qualify; generated factual premises require independent review or withholding. Actual generated answer text and context are fingerprint-bound. S23/S24. |

No unresolved Critical or Major architecture objection was identified in these two
lanes at the reviewed hashes. The design expresses permissible uncertainty,
clarification, partial success and withholding without inventing accepted effects.

## Readiness and residual limits

**Lane verdict: ready for Gate A aggregation.** This review alone does not declare
whole-Gate PASS: the independent research/evidence and product/platform reviews,
any protected authority decisions, and the final [Gate A record](cluster6-gate-a-v0.1.md)
remain authoritative for aggregation. No waiver of existing review lanes is implied.

Existing privacy/retention documentation is a development candidate, not a universal
production promise. Applicability of inherited finite policies to every new surface
must be demonstrated before enabling persistence; absence remains unavailable, not
a configuration override. No new duration or consent/IAM authority is approved here.
Parent factual publications retain their separate immutable history policy; private
derivative invalidation does not erase valid unrelated understanding or financial
receipts. Remote rights changes and already transmitted bytes retain existing limits.

C5 owner closure is supplied by the current owner instruction; the older 17 October
owner-decision record alone is not that final closure evidence. Closed scope does
not establish C5's missing semantic benefit/demonstration evidence. C4 quarantine
remains binding. Semantic evaluator accuracy, safe privacy minimization, actual
policy mappings, lifecycle race enforcement and aggregate accounting composition
remain Gate B/C/D evidence, not proven by this documentation review.

No production code, schema, migrations or prompts changed by this reviewer. No
tests, private records, Holdout inspection, provider calls, hosted CI, branch,
commit or deployment were performed. Only this review document was written.

## Independent re-review of final corrections

19 October 2026, same reviewer. Reread the complete final contract and matrix,
including the research/evidence review's archival-answer correction, explicit
thread/turn lifecycle states, close versus cancellation, and the authoritative
monetary charge owner. Architecture bytes are unchanged. Final reviewed SHA-256:

| Document | SHA-256 |
| --- | --- |
| Contracts | `83d0ed918fd7504c0dc368d5a90248b304dc0b22326fb708ee4295e87bcd5f83` |
| Architecture | `ee117ea189a32551a7a40c8854ade6808ce4708b39a2e5f4f58f89088326f4d9` |
| Scenario matrix | `7066783859980728b5174f2cc8f584be504f29254dacefa9b15aac5dc7f01431` |

The narrowed archival exemption now preserves the original question, time scope,
qualifications and review binding; a materially different answer scope requires
matching independent assurance or withholding. This strengthens FF-06 without
adding review calls to fixed statuses. S06/S24 expose the boundary.

Close now denies new turns/handoffs while admitted bounded work can reconcile;
cancellation separately fences remaining work and cannot undo committed sibling
learning or erase charges. Explicit thread/turn states avoid treating visibility,
business completion and financial settlement as one state. S18 includes late
completion after close/cancel. This remains compatible with FF-01/FF-03/FF-04.

One shared LocalAcceptanceBudget is the monetary charge owner; subordinate Runtime
and research receipts cannot be counted as additional external charges. No paid
non-model tool is admitted. This clarification preserves inclusive funding for C5
and child work without transferring old reserves or changing capability authority.

**Final lane verdict: ready for Gate A aggregation; no unresolved Critical/Major
objection in these two lanes at these final hashes.** Initial findings/hashes remain
above. All stated residual limits and authority exclusions still apply. No tests or
charge-bearing execution were performed in re-review.
