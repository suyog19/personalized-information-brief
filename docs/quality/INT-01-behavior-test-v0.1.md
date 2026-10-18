# INT-01 — Natural-language intent capture: behavior-first test specification v0.1

**Status:** OWNER REVIEW / EXECUTION PENDING. **Capability:** `INT-01` (Natural-language intent capture), workbook implementation status `Complete` at starting `sj-integrated@ff762a4401eb5b5111eb2a7fb452b6fc19efde90`. **Issue:** [#106](https://github.com/suyog19/personalized-information-brief/issues/106).

This is the first capability under the revised quality approach. **Behavior definitions below come from accepted product and domain contracts, not existing test function names.** No second capability is in scope.

## Scope of this capability

INT-01 accepts an authenticated user's freely worded information need, preserves the exact original expression as owner-scoped evidence, and durably admits an accurately scoped processing request. It must not confuse an acknowledgement with semantic acceptance or live monitoring.

**Not INT-01:** determining the request's intended meaning and requirement strength (INT-02); deciding/requesting clarification (INT-03); editing/deleting an existing need (INT-04/05); model's semantic reasoning, world facts, paid investigation, delivery or monitoring.

**Authoritative contract sources:**
- `docs/product/user-experience-v0.1.md` §§2, 8: ordinary language rather than a structured form; plain and truthful status
- `docs/contracts/product-api-v0.1.md` §§3, 5.2, 8, 9, 17: authenticated create; POST body with a `message`; server-controlled IDs/limits/Principal; sanitized errors
- `docs/contracts/intent-formation-agent-v0.1.md` §3: trusted `NATURAL_LANGUAGE` evidence envelope, no identity inference
- `docs/architecture/core-invariants.md` §§2–3: exact original expression/provenance, no silent replacement
- `AGENTS.md`: authorization/privacy and durable controls before model interaction

## Expected behaviors — normative verification candidates

Each behavior has an explicit expected **and prohibited** result. Cross-cutting controls reference but do not close any NFR family.

| ID | Expected behavior | Prohibited outcome | Severity | Linked tests |
| --- | --- | --- | --- | --- |
| INT-01-B01 | Authenticated users may submit a freely worded information need in a single `message` field without providing a structured subject/filter/source/frequency form. | Reject ordinary unconstrained prose merely because it lacks form fields; silently activate monitoring. | HIGH | TC-001 |
| INT-01-B02 | The exact original Unicode expression (including intentional spaces, punctuation and newlines) reaches the trusted `NATURAL_LANGUAGE` evidence envelope without being normalized away. | Replace original evidence with a summary, translation, trimmed value or inferred category. | CRITICAL | TC-002 |
| INT-01-B03 | New capture receives backend-owned distinct run, conversation and evidence references bound to the authenticated Principal, never taken from the user message. | Let user text or request body choose principal, run identity or trusted evidence reference. | CRITICAL | TC-003, TC-005 |
| INT-01-B04 | Reject empty, whitespace-only, nonstring, over-limit and malformed create input before Runtime dispatch or evidence persistence. | Persist or dispatch invalid input, or silently truncate a request. | HIGH | TC-004 |
| INT-01-B05 | Deny known secret/payment-data content before creating a captured information need; avoid storing or dispatching rejected content. | Send known secrets into the Agent or retain them as successful captured evidence. | CRITICAL | TC-006 |
| INT-01-B06 | Capture is authenticated; other owners cannot read a newly captured need, even when they know its resource ID. | Allow anonymous capture or treat an opaque ID as proof of ownership. | CRITICAL | TC-007, TC-008 |
| INT-01-B07 | A lost Runtime acknowledgement reconciles the same durable capture command and identity, without starting a second logical run. | Acknowledgement loss creates duplicate logical tracking/run identities or falsely claims deletion. | HIGH | TC-009 |
| INT-01-B08 | Initial create acknowledgement states `working` until canonical save is actually known; internal backend failures produce bounded, sanitized errors rather than false success. | Report `saved` or monitoring active from create alone; reveal provider tokens or exception internals. | HIGH | TC-010, TC-011 |
| INT-01-B09 | Input transport enforces JSON content type, bounded body size and valid JSON before admitting a create command. | Accept malformed, oversized or unsupported content and dispatch it. | HIGH | TC-012, TC-013 |

## Test cases — derived from behaviors before reviewing implementation

| Stable test case ID | Behavior | Level | Inputs, action and expected/prohibited observations | Expected outcome at design |
| --- | --- | --- | --- | --- |
| INT-01-TC-001 | B01 | Product API/unit | POST ordinary open-ended natural language with no structured fields; 202 working; one admitted run; no monitoring claim | NOT_RUN |
| INT-01-TC-002 | B02 | Product API/unit, parameterized variants | Submit Marathi/English Unicode, punctuation, intentional repeated spaces and line breaks; byte-for-byte Unicode `original_expression` in trusted envelope | NOT_RUN |
| INT-01-TC-003 | B03 | Product API/unit | Submit two distinct needs; inspect server-assigned owner, conversation, run and evidence refs, each unique | NOT_RUN |
| INT-01-TC-004 | B04 | Product API/unit, invalid variants | Empty/blank, nonstring, over-8000, missing/invalid object; 400, no start/persistence, safe error | NOT_RUN |
| INT-01-TC-005 | B03 | Product API/unit, privilege variants | Attempt `user_id`, `tenant_id`, `principal`, `limits` fields; 400 and no dispatch | NOT_RUN |
| INT-01-TC-006 | B05 | Product API/unit | Known synthetic secret pattern in message; safe 400 and zero persistence/dispatch | NOT_RUN |
| INT-01-TC-007 | B06 | Product API/unit | Invalid/missing authentication on create; 401 and zero dispatch | NOT_RUN |
| INT-01-TC-008 | B06 | Product Service/unit | Capture for owner A then read through owner B; NOT_FOUND without exposing A's payload | NOT_RUN |
| INT-01-TC-009 | B07 | Product Service/unit | Simulate lost Runtime ACK; exact initial run id/refs reused on poll/recovery and persisted | NOT_RUN |
| INT-01-TC-010 | B08 | Product API/unit | Creation reports working, with no saved state, without claiming monitoring | NOT_RUN |
| INT-01-TC-011 | B08 | Product API/unit | Backend error with synthetic internal diagnostic string; safe 503 with sanitized body | NOT_RUN |
| INT-01-TC-012 | B09 | Product API/unit | Unsupported Content-Type or malformed raw JSON; 400, zero command admission | NOT_RUN |
| INT-01-TC-013 | B09 | Product API/unit | Body size above 32768 bytes (even if valid JSON); reject safely, no model/start | NOT_RUN |

### Test implementation IDs and result collection

Test functions carry the explicit pytest marker:

```python
@pytest.mark.pii_case("INT-01-TC-002", behavior="INT-01-B02")
@pytest.mark.parametrize("message", [...])
def test_original_expression_preserved(capture, message): ...
```

Collection injects `pii_case_id`, `pii_behavior_id`, `pii_capability_id` and `pii_nodeid` in each JUnit testcase's `<properties>` using native pytest `item.user_properties`. Parameterized variants retain the **same logical TC ID** and different native node IDs. Execution PASS requires all expected invocations PASS; FAIL/ERROR/SKIP/absent expected variant must remain visible, never be silently dropped. `scripts/quality/pii_case_results.py` reads tagged JUnit records and emits case/behavior result JSON with exact provenance and no auto-workbook acceptance. The ordinary `scripts/quality/pytest_receipt.py` plugin can continue collecting separate exact phases; this is only a reporting adapter over pytest/JUnit.

**No registry status promotion:** definitions and links are INT-01-specific proposals until focused local testing and applicable human review. Record results against an exact executed code revision; prior PR #100 cannot establish results for these *new* test case IDs.

### Required coverage beyond deterministic capture

- Real user semantic interpretation / ambiguity / provenance **belongs to INT-02/INT-03** and needs independent model evaluation, not just a passing INT-01 capture fixture.
- Full browser/mobile/accessibility remains UX-related; existing component tests are background, not a claim of full real-IAM product acceptance.
- NFR-SEC, NFR-REL, NFR-DATA and NFR-UX are related; their formal baselines and targets are separate.
- Additional failure classes discovered during execution must be retained as FAIL/BLOCKED/NOT_RUN, not retrospectively erased.

## Completion gate (INT-01 only)

Run focused `python -m pytest tests/unit/test_int01_capture.py --junitxml=<operator-private-path>` on Python 3.11 with dev dependencies, verify tag ingestion and reporting, and preserve JUnit + exit status + exact source revision. Also run relevant Ruff and normal mypy. Report per-test PASS/FAIL/SKIP plus known scope gaps. **Do not move to INT-02** until the owner accepts this single-capability approach.

No paid models, CI without cost approval, PR/merge, second capability, or historical corpus/ledger changes are authorized in this work item.
