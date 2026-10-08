# Four-case closure gate review — stopped, acceptance not satisfied

Executed 8 October 2026 against approved prompt `knowledge-learning-v0.2`, using
`gpt-4.1-mini-2025-04-14` through the existing ModelPort runner. Prompt, production
schema and semantic implementation were unchanged. Reviewer: Codex, with no paid
grader or independent human output adjudication. All inputs are synthetic DEV.

The conservative preflight reservation was $0.0300828 for four cases, under the
additional $0.05 and remaining aggregate $2 caps. Actual execution stopped after
two calls, one per attempted case. No retries, prompt iteration, grader calls,
HOLDOUT/Validation access or production knowledge commits occurred.

| Case | Outcome | Input tokens | Output tokens | Calculated USD | Latency ms |
| --- | --- | ---: | ---: | ---: | ---: |
| MERGE | PASS on Codex output review | 1517 | 189 | 0.0009092 | 4536 |
| SPLIT | REJECTED: LEARNING_IDENTITY_INVALID | 1450 | 198 | 0.0008968 | 2605 |
| RETIRE | NOT RUN: batch stopped | — | — | 0 | — |
| CONTRADICTION / SCOPE | NOT RUN: batch stopped | — | — | 0 | — |
| Total additional | 2 real calls | 2967 | 387 | 0.0018060 | — |

Including prior evidence: **9 real calls, calculated $0.0069892 total**. Costs are
computed from provider-reported tokens at the recorded standard rates, without
cached-input discounts; they are not independently reconciled provider invoices.

## MERGE actual output and review

Returned operation: `MERGE`; affected refs exactly `N1 v2`, `N2 v1`. Output ID was
null, permitting platform allocation. Supporting fresh ref: `new:CLOSURE-MERGE`.
Output provenance includes `prior:N1`, `prior:N2` and `new:CLOSURE-MERGE`.

Actual narrative:

> The user integrates interests in AI-assisted software development with established software engineering discipline, particularly combining agentic workflows and mature reliability practices when introducing code assistants.

Basis `EXPLICIT`; applicability `Software development interests`. Model fidelity
outcome `PASS`, all five review checks true, findings `NO_DEFECT`. Codex review
finds both supplied themes preserved, including agentic workflows and reliability
practices for code assistants. There is no exclusivity, invented employment,
location, sensitive trait or unrelated qualification. The sentence connects the
stated interests rather than claiming professional employment. Grounding, meaning,
scope and certainty pass against the gate's supplied evidence. Rationale category
`SUPERSEDED` is less descriptive than reorganization, but does not change the
returned MERGE or narrative meaning.

## SPLIT rejection and evidence limitation

The real response passed provider structured-output handling but failed the
production identity check at `proposals_from_response`: a non-REFINE operation
contained a draft with a non-null ID. The new narrative ID must be null so the
platform can allocate it. This is a general **model-authored replacement identity**
failure, not permission to relax identity/version safeguards. No proposal was
accepted and no knowledge was written.

The initial runner's exception path retained the provider response reference,
tokens, latency and `LEARNING_IDENTITY_INVALID`, but not the rejected payload.
The process exited with provider storage disabled. Exact operation/prose,
affected/supporting refs and fidelity findings cannot be recovered from these
artifacts, so they are explicitly marked unavailable, not reconstructed or
reported as passing. No extra model/provider call was made to recover them.

The runner now captures safe categorical structural diagnostics on local
validation failures, while omitting rejected prose and unauthorized IDs/refs.
Offline regression tests cover this capture path and both spending caps. This
plumbing fix was made after the failed run and does not manufacture missing
evidence or alter the prompt/production validator.

## Acceptance and proposed remediation

**The closure gate fails. Phase 4 acceptance is not satisfied.** It requires all
four expected outcomes with no major defect; one case passed, one was rejected,
and two were deliberately not run. Infrastructure CI success cannot override this.

Proposed next change, not implemented here: tighten the versioned response schema
by operation so CREATE/MERGE/SPLIT output IDs are constrained to null, while REFINE
retains its supplied-identity rule. Keep platform allocation and all protected
commit controls. Establish exact new-schema provider acceptance, then request a
fresh bounded four-case gate with prompt v0.2. The current four-case worst-case
reservation is about $0.0301; a proposed new additional ceiling of $0.05 would need
preflight recalculation for the revised schema, including any acceptance call.
No additional call is authorized or performed after this stop. No separate critic,
new framework or semantic heuristic is proposed.

Production privacy dependencies and broader semantic generalization/Validation
remain unresolved as documented in the Phase 4 implementation report. Keep PR #38
draft and unmerged.
