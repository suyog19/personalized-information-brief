# Specialization v0.3 privacy projection delta review

Date: 2026-10-20. Independent source review of the working privacy correction at
HEAD `857cf125d74f43c79fb6ad2b20089653f516670b`, identified by exact file hashes below. Production source was held
unchanged by this reviewer during the integration worker's final follow-up capture.
This is additive to the earlier cross-boundary review; prior hashes/results remain
historical and are not rewritten as verification of this later delta.

## Independence and scope

The specialization/catalog worker reviewed the separate implementation worker's
Research privacy projection correction. This reviewer did not author that privacy
change or its new privacy tests. Read the complete research privacy guard, unchanged
underlying technical privacy scanner, new tests, and the callers that construct
review/history context. No model/provider call or source fetch occurred. External
API/model expenditure: USD 0. No privacy/consent, owner/retention or publication
boundary is amended by this correction.

The integrated worker retained a real local PostgreSQL/Dapr failure in which a
software-generated checkpoint action identity contained a payment-like digit segment.
The correction handles the generic omitted technical-field class, with no run,
scenario or provider-identifier special case. The original failed integration receipt
belongs to the coordinator's execution record; this review does not replace it.

## Findings and disposition

**No blocking defect found in the inspected correction.**

- `action_ref` joins the existing typed opaque-hex projection. Only bounded hexadecimal
  segments in that known technical reference field are masked for the scanner. This
  does not exempt its entire value: literal cards, credential assignments and remaining
  prose still undergo the existing strict scan. Existing source URL, query, excerpt,
  summary, claim and unknown-field handling is unchanged.
- `investigation_fingerprint` and `personalization_context_fingerprint` are computed
  by the owning Research review code, not accepted as model-authored proof. The new
  digest projection requires the entire value to match 64 lowercase hexadecimal
  characters. Added prefixes, suffixes, URLs and malformed values retain the ordinary
  scan; these fields do not create a general narrative exception.
- The privacy guard does not authenticate an identifier or establish factual support.
  Owning schema/resource checks and exact reviewed-context binding remain necessary.
  Source text remains narrative even if it contains reference-looking strings; callers
  must not relabel arbitrary prose as trusted technical context. The new change does
  not replace those checks with a field-name claim or bypass IAM/source rights.
- Masking operates on a separate candidate/preview. Original inspected content,
  generated references, full digests, immutable evidence and financial history remain
  unchanged. No frozen scenario or historical semantic mismatch was rewritten.

## Executed focused verification

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_research_privacy.py tests/unit/test_res05_foundation.py tests/unit/test_user_knowledge_technical_privacy.py -q
69 passed in 1.57s

.venv-ci/Scripts/python.exe -m ruff check src/pib/memory/research_privacy.py tests/unit/test_research_privacy.py
All checks passed

.venv-ci/Scripts/python.exe -m mypy src/pib/memory/research_privacy.py
Success: no issues found in 1 source file
```

Tests retain card/credential/narrative denials, malformed-digest checks and exact
nested checkpoint identity preservation. They are deterministic privacy control
checks, not real-model semantic privacy assurance. The actual previously failing
Dapr journey and final integrated reruns are recorded by the integration worker.

## Later material-evaluator context requirement

A later requirement read found that non-Research material critics did not receive
the exact actor-selected domain/applicability attribution visible to their selector.
The material-critic correction is implemented in `7b87fb2`, with the optional shared
ModelRequest field and Runtime attribution copy supplied separately by the coordinator.
This reviewer authored the wrapper correction/tests and therefore does **not** claim
independent approval of it. The independent implementation worker's separate addendum
reviews that correction, exact durable metadata and replay. Generic requests remain
unchanged when there is no selected actor context; no new model call is introduced.

The new actual Intent/Brief tests initially recorded **4 failed, 4 passed in 2.81s**
for the missing material-context field before implementation. After the correction,
the new nine cases plus 43 retained consumption/semantic-caller cases recorded
**52 passed in 2.53s**. This preserves the red/green engineering history without
claiming real-model applicability judgment or functional owner acceptance.

## Inspected implementation identities

Raw-byte SHA-256. Line-ending-only normalization changes these hashes and must be
reported separately from behavioral changes.

| File | SHA-256 |
| --- | --- |
| `src/pib/memory/research_privacy.py` | `024f0e77985e2352cdae30ffa3f33e313ec5896a7530e0a06dbccd2a7833a27c` |
| `src/pib/memory/technical_privacy.py` | `1ef3c622d48101d15b3b14314a0e9cbfe8cf694f45d7ba0f90b7bed7df9dc2f6` |
| `tests/unit/test_research_privacy.py` | `49c8d6f4d8edcea94e90d5b899357ae7e2b1305c53b5bc7214f668dd56ef9459` |
| `src/pib/agents/research/agent.py` | `76c775554c19c17f81231797428ccea538698bf3041fde73152f4c43d5a3ec96` |
| `src/pib/core/research_review.py` | `46a145196c13e242e61c1f913c5993345381a2e278417fe638990a33acc51d33` |
| `src/pib/bootstrap/research_execution.py` | `e9f1c800e44085a107002c4a526f1fa2566e5d623807cef43471f1ef2b9df3ee` |
