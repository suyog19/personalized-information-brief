# Cluster 6 independent Research / Evidence architecture review v0.1

19 October 2026. Reviewer: separately executed Codex agent
`/root/c6_research_evidence_review`, independent of the primary document author.
Review lanes: Research Intelligence; Evidence & Independent Evaluation, per
[CONTRIBUTING](../../CONTRIBUTING.md). Method: read-only source/contract inspection,
scenario challenge, written objection, and re-review of the author's correction.
This is an independently executed architecture review, not human owner/security
approval, a model-quality study or implementation verification. No provider/model
calls, tests, CI, Holdout inspection or implementation edits were performed.

## Exact reviewed revision

Source baseline: `sj-integrated`, HEAD
`50c993b770118c5124ed220497e159438381cc56` (PR #90 integration).
The reviewed design is uncommitted documentation; SHA256, rather than HEAD alone,
identifies its contents:

| Document | Final reviewed SHA256 |
| --- | --- |
| [Contracts](../contracts/conversational-intelligence-v0.1.md) | `83d0ed918fd7504c0dc368d5a90248b304dc0b22326fb708ee4295e87bcd5f83` |
| [Architecture](../architecture/cluster6-conversational-intelligence-v0.1.md) | `ee117ea189a32551a7a40c8854ade6808ce4708b39a2e5f4f58f89088326f4d9` |
| [Scenario matrix](cluster6-gate-a-scenarios-v0.1.md) | `7066783859980728b5174f2cc8f584be504f29254dacefa9b15aac5dc7f01431` |

The first draft contract hash was
`a00f656b210d31e86f75a7d2415f7f9b94bd039fbfd57bc198c56cdb44773c0c`;
first matrix hash was
`fabefbad621e8e1badf8a6a27f60fbfd13457d9794e6a8250ac376748c69609e`.
The architecture hash did not change. The original Major objection below remains
recorded; correction does not erase the first review result.

## Baseline observations and challenge

Inspected `src/pib/agents/research/models.py`, `src/pib/agents/research/agent.py`,
`src/pib/core/research.py`, `src/pib/core/research_review.py`,
`src/pib/persistence/research.py`, `src/pib/persistence/research_execution.py`,
`src/pib/application/services/research.py`, `src/pib/bootstrap/research_execution.py`,
`src/pib/application/research_history.py`, `src/pib/application/world.py`,
`src/pib/application/services/briefs.py` and PostgreSQL final-brief boundaries.
Compared the QA standard, core invariants, World contract and privacy-policy candidate.

| Finding / failure class | Severity | Resolution in final design and scenario evidence |
| --- | --- | --- |
| R-E1. Existing ResearchInput, outcome, admission and review are parent CanonicalIntent-bound; a `purpose` flag cannot safely make a child. | Critical if bypassed | Contract section 5 requires distinct child admission/input/scope/review/completion and preserves legacy fences. S07/S09/S10 bind historical parent scope and current authorization separately, prohibit parent fulfilment/monitoring/World mutation and stop stale work. Resolved in architecture, not implemented. |
| R-E2. Historical findings, including withheld/uncommitted interpretations, could be promoted to new evidence or corroboration. | Major | Typed context and temporal rules; explicit live observation/permit import; no AI-answer evidence; historical disposition preserved. S04/S05/S06/S27 cover missing evidence, counterevidence, age and uncommitted context. Resolved in architecture. |
| R-E3. Citations-only revocation misses consulted counterevidence, summaries, pending Runtime copies and derived responses. | Critical if omitted | Cumulative non-shortenable manifest, transitive dependencies, minimum deadlines, whole-answer withholding and checks at read/action/release. S11/S12/S25/S26 cover replay, open browser, unavailable rights, restore and content-copy inventory. No arbitrary approved retention duration is inferred from the policy candidate. Resolved at architecture level; privacy lane must separately concur. |
| R-E4. Existing research review cannot certify a generated conversational final answer. | Major | Contract section 2 independently binds final rendered text, question, scope, complete authorized evidence and actual receipts; material objections veto release. S23/S24 distinguish factual generation from application-enforced safe templates. Resolved in architecture; calibration remains later work. |
| R-E5. First draft allowed unchanged reviewed artifact projection without explicit original question/time binding, permitting historical review to masquerade as approval of a newly current answer. | Major, raised against first draft | Author amended section 2 and child cross-reference: archival/result projection preserves original question, scope, qualifications and review; changed question requires exact matching binding or new independent review. S06/S24 now exercise this case. Re-read correction; resolved. |
| R-E6. A conversation route could re-enable quarantined C4 or present child completion as parent success. | Major | Preserve ResearchProgram.execution_supported and start/resume vetoes, legacy versions and exclusions from parent latest/history/schedule/fulfilment/exposure/continuity paths. S09/S16/S28 cover this. C5 semantic limitations and original feedback authority remain intact. Resolved in architecture. |

Also challenged multi-intent partial effects (S02/S15), contradictory/injected
instructions (S03), consent and stale feedback (S13/S14), duplicate/restart/late
results (S17-S19) and aggregate headroom/unknown charges (S20-S22). Contracts express
clarification, qualified answer, withholding and content-free status without forcing
one semantic answer. Financial mechanisms receive their principal review in the
Product & Platform lane; this reviewer finds no evidence-lane contradiction in the
shared allowance and mandatory terminal-review headroom design.

## Verdict and residual risks

**PASS for these two architecture review lanes**, at the final hashes above. No
Critical/Major architectural objection remains unresolved in these lanes. This is
a recommendation for the consolidated Gate A decision only; required other-lane
reviews and protected owner/security decisions are not supplied by this report.

All S01-S28 execution results remain NOT RUN. Child research/evaluator schema
extensions, cumulative manifest enforcement, source lifecycle propagation and
unchanged-projection binding still require implementation evidence. Provider schema
acceptance, evaluator false acceptance/rejection, real-model sufficiency reasoning,
browser invalidation and PostgreSQL/Dapr recovery are unverified. Finite rights
leases cannot retract bytes already delivered; arbitrary user-typed repetitions and
backup erasure remain explicitly unpromised. Missing applicable lifecycle policy
or an unsupported funded composition must leave the capability unavailable.

Minimum later verification: child/current-versus-historical admission and stale
races; proof that parent state is unchanged; support/counterevidence expiry across
all copies; final-text review and material-objection veto; archival reuse for changed
time scope; and C4/C5 regression checks using existing tooling. Real semantic
calibration requires separate scoped funding. No implementation authorization is
implied.
