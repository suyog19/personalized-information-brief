# SF-01 fixed PII research context — validated input and model-only check

**Purpose:** Make the next provider/tool-selection experiment production-*representative* while holding all **non-provider context** constant. **Not** a production integration or a claim of having executed actual Intent Formation for this synthetic user.

## Source of truth

- `context-sf01-v0.1.json`: a **synthetic, contract-shaped** `CanonicalIntent` with source constraints and provenance, honest `EMPTY` `AdvisoryContext`, absent on-demand fulfilment plan, **not implemented** World Knowledge, empty prior/current research state, fixed research skill and evaluator references, synthetic trusted metadata.
- `validate_context.py`: validates against the real repository `pib.core.canonicalization.CanonicalIntent` and `pib.memory.personalization.AdvisoryContext` classes, checks required source semantics and skill hashes, builds a **model-safe research input projection** with no principal or secrets, and prints a digest/status. No network/provider/model calls.
- `test_context_fixture.py`: unpaid baseline, isolation, schema/version, required-source downgrade and invented-memory tests.

Run from the **repository root** in the usual Python environment:

```powershell
python research-poc/cross-provider-pilot/20261012-context/validate_context.py
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-context -p 'test_context_fixture.py' -v
```

Observed on 2026-10-12 in the full PII checkout: `OFFLINE_VALIDATED` using the actual `CanonicalIntent` and `AdvisoryContext` classes, **0 provider/model calls during validation**, and all five original tests passing. A mutable-projection alias defect was then corrected with a deep copy and a sixth regression test; the model-facing projection digest remained `17f9683e643d93caa16ccc5113e38d5240286d949cd3d9e29503cd30a66e8bb3`.

## Provenance and trust limitations

- The fixture uses the exact existing `CanonicalIntent` field names, including the v0.1 semantic payload, requirement strength/polarity, original expression reference, source requirement, ONE_SHOT lifecycle, formation attribution and canonical version. It does **not** fabricate a CanonicalizationService receipt or falsely claim actual database acceptance. Contract-schema validation is not evidence/provenance-repository validation; a later integration test must construct/resolve an actual accepted record through the trusted PII boundary.
- This question legitimately needs **no personal memory**. The fixture explicitly represents `AdvisoryContext(outcome='EMPTY')`, not `DISABLED` or a fabricated personal narrative. `World Knowledge` is marked `NOT_IMPLEMENTED_IN_THIS_PILOT`, **not** globally empty; #2 plan is not fabricated because first-slice on-demand research can run without it.
- Model-facing projection includes only the accepted-intent semantic payload, necessary original expression/evidence attribution, source status, fixed relevant context and skill. **Synthetic user identity, committed_by and operation identity stay outside model input.** Actual runtime must continue revalidating authorization, consent, revocation, safe tool operation and the shared $5 budget. Snapshot controls in a fixture never grant paid-dispatch authority.
- Exact frozen SF-01 **original PR #72 runs and ledgers remain unchanged**. No results, source observations or evaluator verdicts were rewritten.

## Use in the next comparison

1. Use the **same** validated model projection as the fixed base input for A, B and C. Freeze the model, skill, Independent Evaluator, evidence policy and relevant date context too.
2. For provider-integration evaluation, vary **only the admitted implementation/mode** behind a selected tool and record provider-specific metadata and real source acquisition.
3. For research/tool-selection logic, keep **the eligible tool catalog** consistent where possible, vary the research policy/choice mechanism and optionally replay the same **legally permitted** source observations. Never inject adjudicator-only answer seeds.
4. For end-to-end validation, let actual tool responses and research scratch state evolve, but preserve the same initial context and evaluator. The original A/B/C experiment varied catalogs; acknowledge that separately.
5. **Do not call paid providers or models** solely because the fixture validates. Any later run needs fresh admission, specific budget exposure under the existing global $5 approval and permitted evidence handling.

Additional context inventory and controlled-test analysis: [Synthesis context plan](../../../docs/research/search-provider-atlas/synthesis/10-research-context-inventory-and-controlled-comparison-v0.1.md).

## Completed continuation

See [actual reasoning-check report](REPORT.md). After offline validation and fresh
financial/retention admission, one researcher/evaluator pair used the fixed context
and the original licensed syntax-manual observation. Both repeated the unsupported
first-introduction approval. Two model calls; no search or new source acquisition.
This does not establish canonical database acceptance or autonomous reliability.

```powershell
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-context -p 'test_*.py' -v
python research-poc/cross-provider-pilot/20261012-context/verify_reasoning.py
```

Observed: **9 passing tests** (6 context, 3 financial controls) and the additive
evidence/ledger audit passing. `reasoning_check.py` is the already executed live
entry point; do not replay it. Its fixed run directory and operation IDs deny replay.
The fresh follow-up ledger carries the original experiment's conservative debit
as an immutable floor. Original `20261012/` files and persistent ledger remain
byte-for-byte unchanged. No production code changed.
