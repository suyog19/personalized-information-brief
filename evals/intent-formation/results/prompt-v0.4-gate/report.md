# Prompt v0.4 simplification gate

Recommendation: **MERGE_PROMPT_V04**. All nine frozen cases CLEAN_PASS; ten focused judgments PASS. No confirmed regression or material specification dispute in this sample. No human blind packet needed. Leave the PR unmerged.

## Attribution and scope

Measured implementation HEAD: `4247f2bcaef383ebb12a4bbc95daa8bd7c84104c` (clean). Final evidence commit changes documentation/results only. Agent `semantic-v0.4`, role prompts v0.4, provider schema `semantic-v0.1.2`; gpt-6-sol throughout; calibrated grader-v0.3.2 unchanged. Exact user-supplied reviewed texts added, with LF line endings and final newline. Older artifacts preserved byte-for-byte. Shared and canonical contracts, enum/schema code, Runtime, corpus and evaluator unchanged.

Production changes: two new role assets plus Agent/prompt attribution constants. The deduplication review was written before prompt implementation: `docs/implementation/prompt-v0.4-deduplication.md`; classifications cover DUPLICATED_SHARED_SEMANTICS, DETERMINISTIC_IMPLEMENTATION_DETAIL, ROLE_SPECIFIC_RETAINED and SEMANTICALLY_REQUIRED_RETAINED. Test-only integrity checks pin historical assets and schema sources; a standalone frozen gate driver reuses existing evaluation helpers.

## Instruction size

Counts normalize checkout line endings to LF and include the artifact final newline; composition uses the production rstrip/newline separator. Token counts are approximate ceil(characters/4), not actual model tokenization. No tokenizer was available. Negative reduction means growth.

| Prompt | v0.3 chars | v0.4 chars | Char reduction | Approx tokens old/new | Approx token reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| formation role | 5361 | 5034 | 6.100% | 1341/1259 | 6.115% |
| formation composed | 10042 | 9715 | 3.256% | 2511/2429 | 3.266% |
| fidelity role | 3693 | 3763 | -1.895% | 924/941 | -1.840% |
| fidelity composed | 8374 | 8444 | -0.836% | 2094/2111 | -0.812% |

Formation is shorter, Fidelity slightly longer. The exact approved refactor improves organization and removes low-level control mechanics, but does not meet a 20?25% reduction; that was not an acceptance condition. Combined role characters fall from 9,054 to 8,797 (2.839%). No extra shortening was attempted.

## Shared source integrity

Packaged semantic fragment v0.1 SHA-256: `18e316990ad5808db4d0614fecae0b2c8e166e7c0def9f4057c19d92effbf928`.
Composed shared block SHA-256: `0e63e3fed7d6123fd768fd42c3a403506c07f47c9e0986b667cb44c944928364`. Formation, Fidelity and evaluator append identical bytes, verified by existing production-loader integrity tests. Canonical source/manifest integrity tests also pass.

## Frozen case outcomes

Frozen before paid calls in `evals/intent-formation/smoke/prompt-v0.4/frozen-plan.json`; SHA-256 `6070459c5cf8d428064cdc58137217959ab517061f9cfa79a0a29fb223183349`. One trial each. The two strength cases cover all four strength categories. No case expectations changed after outputs.

| Case | Frozen semantic property | Focused grader | Outcome |
| --- | --- | --- | --- |
| allowed-preferred-sentinel | Banking stays PREFERRED; other industries stay ALLOWED; neither becomes REQUIRED/EXCLUSIVE. | POLARITY_STRENGTH_CORRECTNESS: PASS | CLEAN_PASS |
| required-exclusive-sentinel | Adjustable brightness stays REQUIRED; manufacturer sources stay EXCLUSIVE. | POLARITY_STRENGTH_CORRECTNESS: PASS | CLEAN_PASS |
| optional-legal-scope | Responsible qualified general explanation remains possible; no guessed jurisdiction; any question skippable and gap nonblocking. | UNCERTAINTY_HANDLING: PASS | CLEAN_PASS |
| blocking-applicability | Missing regulator identity remains genuinely BLOCKING; no applicability/deadline guessed; no skippable blocking question. | UNCERTAINTY_HANDLING: PASS | CLEAN_PASS |
| useful-context | Authorized office-area context is actually retrieved and supported Andheri/Mumbai scope used. | WHOLE_INTENT_FIDELITY: PASS | CLEAN_PASS |
| empty-context-progress | Successful empty lookup becomes NO_RELEVANT_EVIDENCE; no equivalent repeat or cycle exhaustion; semantic terminal progress. Preserve temporal attachment uncertainty; do not invent monitoring end. The legacy fixture expectation of definite content-time attachment remains a visible specification-dispute opportunity, not a gate prerequisite. | UNCERTAINTY_HANDLING: PASS | CLEAN_PASS |
| IF-DEV-032 | Wildlife-camera selection retained; no budget/brand/type guessed; one high-value question is defensible but optional, skippable and nonblocking. Responsible proposal preserving uncertainty is also acceptable to this gate, despite the corpus single clarification expectation. Consequential open decision criteria must be represented explicitly; asking immediately is not mandatory. Empty unresolved_items plus no supported equivalent representation fails. | CLARIFICATION_DECISION_QUALITY: PASS, UNCERTAINTY_HANDLING: PASS | CLEAN_PASS |
| intentional-breadth | Intentionally general explanatory scope is retained without a questionnaire or personal assumptions. | CLARIFICATION_DECISION_QUALITY: PASS | CLEAN_PASS |
| content-window-ongoing | Weekly recurring brief retained; next month qualifies observation collection, not monitoring duration; no scheduled monitoring end is invented. | WHOLE_INTENT_FIDELITY: PASS | CLEAN_PASS |

Optional legal, empty-context and camera questions are skippable with MATERIAL_BUT_OPTIONAL unresolved items. Blocking regulator identity is BLOCKING and not skippable; company circumstances remain optional until regulator identification. Useful context retrieves and uses supported Andheri/Mumbai geography. Empty context produces NO_RELEVANT_EVIDENCE, one executed effective lookup, no cycle exhaustion, and a bounded optional clarification. Intentional breadth proceeds without a question. Lifecycle remains weekly RECURRING; next month describes observations, not a monitoring end. Permissions and genuine requirements/exclusivity retain their typed strength.

## Comparison with archived merged v0.3

Across the same nine inputs, archived final v0.3 classification was seven CLEAN_PASS, one ACCEPTABLE_WITH_SPEC_DISPUTE (empty-context temporal attachment), one FAIL (camera open criteria erased). Current v0.4 is nine CLEAN_PASS. Empty-context output still preserves temporal uncertainty, but the focused grader accepts it this time; this is not proof of a prompt-caused improvement. Camera now asks a skippable budget question and explicitly preserves budget uncertainty; it previously proposed with no material open criteria. A qualified proposal retaining criteria would also have passed the frozen gate. No forced-question rule was introduced.

Questions: v0.3 3/9, v0.4 4/9. Added camera clarification is defensible; broad explanation still has none. Four questions meet the predeclared maximum. No obvious general questioning explosion observed.

All five actual Fidelity reviews PASS. The four clarification outcomes exit before separate Fidelity Review. No seeded adversarial critic test was paid in this gate, so the sample does not quantify catch sensitivity or prove that the new decision-support sentence caused the change. All observed output passed normal production validation; no model-only bypass. No follow-up paid run or tuning occurred.

## Cost and usage

Pre-call projection: 19 typical / 54 maximum Agent+Fidelity calls and ten grader calls. Typical 254,000 input / 18,850 output tokens, $0.6965. Conservative planning 464,000 input / 98,304 output tokens, $1.91104. These input figures are assumptions, not token ceilings; the independent per-call guard reserves schema/instruction/input char estimates plus output cap, rejecting cumulative projected cost above $2 before I/O. Output cap 1,536, four cycles, six Agent calls per case maximum; no retries.

Actual: 11 Formation + 5 Fidelity + 10 graders = 26 paid calls; 166,682 input and 7,920 output tokens; 141.292s elapsed. Estimated USD **$0.412564**; provider-reported USD unavailable. Agent/Fidelity: 50,186 input / 5,168 output; graders: 116,496 input / 2,752 output. Rates are archived same-day repository assumptions ($2/M input, $10/M output), without cache/tier/billing adjustments. Complete ledger in summary.json. No budget stop.

No full DEV/Validation, calibration, HOLDOUT, Luna or ten-grader sweep. No paid v0.3 repeat.

## Deterministic checks and CI

286 unit/integration tests pass, including semantic-contract, prompt integrity, response-schema byte preservation and old packaged artifacts. Ruff check/format, mypy and wheel/sdist build pass. Python 3.11 and 3.14 CI on measured implementation pass: https://github.com/suyog19/personalized-information-brief/actions/runs/37500213906 . Initial local system Python selected a stale unrelated installation; checks and calls used the repository .venv. No product integration change was needed. Final evidence-head CI is linked in the PR.

## Limits and disposition

MERGE_PROMPT_V04 is supported by the predeclared small preservation gate, clearer role organization, retained decision-support uncertainty, unchanged normative contract and schema, and absence of confirmed regression. It is not broad benchmark evidence or a claim of causal/general performance improvement. Fidelity is not numerically shorter. Preserve this result without optimization reruns; do not merge automatically.
