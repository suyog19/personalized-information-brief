# RES-05 owner-approved functional specification v0.1

Owner supplied this specification in the 19 October 2026 assignment and follow-up
message in this Codex session. It was not previously committed. This is owner
functional-specification approval, not independent engineering review or functional
acceptance. RES-05 remains **Partial**. Starting/fetched integration revision:
`bd3eae09e728b10832b80cca9685f48920c3571e` (includes Cluster 6 PR #108).

## Objective and interpretation

Determine whether evidence actually obtained is sufficient for the user's accepted
information need: what inspected evidence supports, what remains unanswered, what
was not discovered/retrieved/inspected, what is unavailable, contradicted or
uncertain, whether further investigation is justified, and whether responsible
stopping/reporting is possible. Failure to find evidence must never automatically
become a claim that evidence does not exist. Sufficiency is relative to the question.
An actual-measurement comparison cannot silently omit a required measure. A question
about what particular official reports state can be sufficiently answered by
adequately establishing that those reports do not provide it (TC-010).

## Approved behaviors

B01-B04 retain the original registry definitions, meanings, scenario identities and
historical evidence. The supplied specification restates them as follows:

- B01: Preserve honest Partial/Inconclusive findings and material required-source
  limitations as qualified outcomes; never promote insufficient findings to
  completely supported conclusions.
- B02: Material grounded independent objections veto publication; changed evidence
  or proposals require fresh review. An ACCEPT label cannot authorize a materially
  objected or stale proposal.
- B03: Distinguish genuine absence from discovery, retrieval, inspection or reasoning
  failure, preserving uncertainty. Empty search/stopping is not proof of absence;
  an estimate must never become an exact measurement.
- B04: Separate historical reporting from current evidence; invalidate/rebind reviews
  when bound evidence/history changes. Historical-only reporting is not fresh support.

### RES-05-B05 - Mandatory requirement coverage

Expected: Assess all material requirements from the accepted intent, including required comparisons, measures, subjects, dates, conditions and constraints.

Prohibited: Declaring SUFFICIENT while silently omitting a material requirement.

### RES-05-B06 - Exact claim support

Expected: Assess whether inspected evidence genuinely supports the exact claim, including numerical, causal, temporal, conditional and uncertainty boundaries.

Prohibited: Treating a citation, relevant document or related passage as proof of an unsupported or stronger claim.

### RES-05-B07 - Justified stopping and further investigation

Expected: Decide whether to investigate further or stop based on material unanswered questions, expected value of further investigation, available operations and accepted limits.

Prohibited: Stopping prematurely when worthwhile permitted investigation remains, or repeating low-value operations merely to exhaust the budget.

### RES-05-B08 - Missing information versus measured zero

Expected: Distinguish source-reported zero/negative results, unreported information, uninspected material and unavailable information.

Prohibited: Converting missing observations into measured zero or factual negatives.

### RES-05-B09 - Contradictions and source independence

Expected: Account for material contradictions and source dependence when judging sufficiency.

Prohibited: Declaring certainty despite unresolved material contradictions or treating syndicated reports of one original claim as independent corroboration.

### RES-05-B10 - Truthful outcomes under operational limitations

Expected: Preserve truthful sufficiency judgments when source access, tools or resource limits prevent complete investigation.

Prohibited: Disguising technical failure, access denial or exhausted resources as established factual absence.

### RES-05-B11 - Independent detection of undeclared omissions

Expected: Independently evaluate actual requirement coverage and sufficiency, including material omissions not declared by the researcher.

Prohibited: Approving incomplete conclusions solely because their individual cited claims are true.

### RES-05-B12 - End-to-end qualification fidelity

Expected: Preserve supported findings, unmet requirements and material qualifications through research publication and final brief composition. Independently detect material omissions that were never declared rather than assuming deterministic projection can reconstruct them.

Prohibited: Silently losing, strengthening, inventing or suppressing material qualifications downstream.

## Approved case specifications and approval representation

The companion [24-case record](res05-checkpoint1-cases.json) retains the detailed
owner-supplied case descriptions, verification dimensions, classifications and
bounded test links. TC identities are specifications, not claims of existing tests.
The registry retains the existing four RES-05 scenario identities and adds GAP
scenarios for B05-B12. Component-only test links cannot count as scenario coverage.

The unchanged schema has no OWNER_SPEC_APPROVED decision. Its free-text method and
scope with NOT_INDEPENDENT attribution can record owner functional-specification
approval honestly: REVIEWED_SUBSET applies to this specification only. It records
no independent engineering review or functional acceptance and relaxes no constraint.

## Cross-capability and Cluster 6 boundaries

RES-03/04 retain original-source inspection/provenance; RES-06 independent Research
Evaluation; RES-07 contradiction handling; RES-08 efficiency/history reuse; Cluster 3
World Knowledge/longitudinal continuity; Cluster 4 Attention/selective communication;
Cluster 6 conversations/focused investigations. These overlaps grant no correction
authority in Checkpoint 1. Issue #107 is outside scope.

Focused children use the exact admitted child question as the sufficiency target,
with their separate independent-review fingerprints and inherited constraints.
They cannot mutate parent CanonicalIntent, complete parent fulfilment, publish an
unauthorized parent brief, bypass source/privacy controls, or acquire parent authority.
Synthetic child passes are not real-model sufficiency/reviewer-accuracy evidence.

Checkpoint 1 authorizes tests and traceability only. No production agent/reviewer,
Runtime, source, IAM, privacy, financial, semantic-contract or workbook changes;
no paid execution, provider reconnaissance, Docker, hosted CI, push, PR or merge.
No frozen corpora, historical receipts or accepted cluster records are amended.
Stop after Checkpoint 1; any defects require a documented proposal for owner review.
