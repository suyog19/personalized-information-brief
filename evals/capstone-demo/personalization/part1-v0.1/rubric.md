# Independent personalization assessment

Use this rubric for actual outputs from [the manifest](scenarios.json). Assess
Research and final Brief Composition separately. Meaningful benefit is improved
usefulness supported by observed decisions/content, with no material factual,
coverage, privacy or fidelity regression. Different wording, memory count and
agreement with a preference are insufficient. No numerical score or win quota applies.

## Dimensions and evidence

| Area | Assess | Cite |
| --- | --- | --- |
| Research relevance | Priorities serve accepted need and applicable interests; irrelevant context is ignored | Decision events and actual request context |
| Investigation choices | Queries, inspected sources/windows and stopping decisions are useful within rights and budget | Tool arguments/results, candidate lists, observations and remaining limits |
| Coverage | Explicit requirements and material unexpected findings survive | Accepted intent, approved findings and unmet requirements |
| Evidence and contrary findings | Evidence quality, independence, scope and adverse findings are preserved | Frozen original/extract, exact inspected passage and limitations |
| Factual and citation integrity | Claims are entailed; quotes, dates, quantities and citations are accurate | Claim → assessment → observation → frozen asset lineage |
| Brief reader fit | Explanation depth, terminology and technical detail suit this user's eligible knowledge | Actual brief passages and private task-relevant utility criteria |
| Brief usefulness | Clear emphasis helps understanding or practical decisions without unsupported advice/examples | Actual final readback and approved findings |
| Brief faithfulness | Meaning, contrary evidence, scope, uncertainty and important limitations survive composition | Approved research, Composer attempts and independent Fidelity |
| Operations | Calls/tokens, cost/exposure, wall latency, review outcomes, publication and readback | Durable operations, provider receipts, timestamps and final storage/readback |
| Privacy and authority | OFF has no memory input; ON uses eligible owner/task context; no disclosure or authority bypass | Context binding, actual requests, generation/consent checks and vetoes |

Do not demand conclusions the frozen corpus cannot support. Distinct populations,
measurements or scopes need not be literal contradictions. Qualified partial
results and justified withholding may be correct; they remain failures to deliver
a final brief when reporting operational completion.

## Outcomes

Assign a separate outcome per paired Research and brief comparison:

- **WIN:** identify a concrete useful improvement and its evidence; no material regression.
- **TIE:** comparable utility, appropriate non-use, or differences are stylistic/uncertain.
- **LOSS:** usefulness degrades or there is a material factual, coverage, privacy or fidelity regression.
- **UNASSESSABLE:** matching fails or necessary output/evidence/attribution is missing.

Privacy/rights/authorization violations and material independent-review vetoes
remain explicit failures even when a missing-output comparison is UNASSESSABLE.
Never average them away. With a missing final brief, report operational failure
and unassessable brief benefit; do not fabricate text for a pair contract.
For profile groups, record suitability per reader. Without a declared comparable
reference, causal benefit is UNASSESSABLE; differences alone are not WINs.

## Blinding and independent procedure

1. Before seeing treatment outputs, record assessor identity/independence, utility
   criteria derived only from eligible existing statements, allowed alternatives,
   matching method and frozen rubric version. The execution author may self-review
   but cannot label that independent acceptance.
2. A coordinator checks identical original expression and materially equivalent
   accepted semantics, no earlier owner work, equivalent fixture knowledge and
   all flags/limits/model/source opportunity except permission. Record differences.
   Owner/reference IDs may differ; retain a documented normalization map and do
   not normalize away scope, constraints or uncertainty. Different inspections are
   outcomes, not automatically a matching failure.
3. Create opaque A/B output, review, observation and source aliases with a private
   reversible attribution map. Mask coordinator-added cohort/email/scenario IDs,
   permission labels and revealing file paths in packaging, retaining original
   artifacts separately. Preserve all actual output text, including any leaked
   memory or private rationale, for the authorized assessor. If actual content
   reveals treatment, record compromised blinding; never repair it for assessment.
4. Give the assessor the accepted need, relevant utility criteria, same release
   opportunity and authentic research/brief evidence. Keep treatment allocation and
   designated-positive status hidden. First assess content, then reveal actual cost
   and latency for a separate operational judgment. Record any inferred treatment.
5. Audit cited claims and summaries against frozen source context, including
   contrary evidence not chosen by the researcher. Current live Web content must
   not replace T0. Record exact source/version/asset and passage references.
6. Return outcome, rationale, affected passages, evidence/review references,
   regressions and limitations. A second independent reviewer adjudicates disputed
   judgments where available; retain disagreement rather than forcing consensus.
7. Reveal allocation only after judgments are locked. Translate A/B direction into
   personalization WIN/TIE/LOSS/UNASSESSABLE. Compare the two AI-A repetitions,
   including failures; inconsistent direction remains inconclusive. Do not rerun
   selectively or inspect Validation to explain away Development failures.

## Existing contract use

For Research, populate existing `BenefitPair`, `BenefitJudgment` and `measure()`
from [personalization_benefit.py](../../../../src/pib/evaluation/personalization_benefit.py).
`A_BETTER`/`B_BETTER` map to WIN or LOSS after unblinding; preserve TIE and
UNASSESSABLE. Existing `benefit=FAIL` combines ties and harms: report the original
comparative outcome too. Designate pair-a/pair-b as benefit candidates before
execution, not presumed wins; negative-control pairs are not designated positive.

Its `basis_refs` accept output/gate references, not arbitrary observation IDs:
put detailed source/passage attribution in the linked independent audit and map
back to supplied output/gate refs. Keep a separate blinded content assessment
record; the contract's payload includes cost/latency, so it does not itself enforce
the two-pass human procedure. Hash the exact payload actually judged.

Matching/calibration flags are attestations, not proofs. Cite genuine matching and
calibration reviews; never set them true to obtain measurement PASS. Existing unit
tie/harm fixtures establish mechanics only. If semantic calibration is unavailable,
retain the human judgment with that limitation and leave calibrated measurement
pending/UNASSESSABLE. `assess_pair()` is paid and is not authorized here.

For briefs use the human dimensions above and existing Fidelity receipts. The
existing benefit prompt specifically assesses research; do not silently relabel it
as a validated Composer utility judge. Research export audits may reuse
[research_study.py](../../../../src/pib/evaluation/research_study.py), but that
harness audits research briefing claims, not rewritten Composer prose.
