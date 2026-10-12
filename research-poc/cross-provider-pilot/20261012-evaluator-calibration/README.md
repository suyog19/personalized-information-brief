# PII Independent Evaluator: small prompt comparison

**Purpose:** Test whether a **small change to the Evaluator's evidence-checking instructions** improves claim support checking. This is NOT another provider benchmark, a new Research Agent, a quality warranty, or a live end-to-end PII experiment.

**Status:** Executed once: 4 Development and 12 frozen holdout evaluator calls. See [observed results](REPORT.md). Both prompts tied on the prepared strict metrics; material qualified-acceptance concerns remain. Do not rerun the paid commands or operation IDs. Original SF-01 and context evidence remain unchanged.

## Test design

- **8 fixed examples** in `cases.json`: 2 development examples (1 supported, 1 unsupported) and 6 untouched holdouts (3 supported, 3 unsupported).
- Fictional evidence records authored for this test span *feature introduction, effective dates, causal inference, and absolute-versus-relative percentages*. These are synthetic logic tests, **not evidence about any actual town, study or company**.
- `adjudicator-only.json` contains expected supported/non-supported dispositions and short rationale. **The runner never loads this file, and it is not included in any model request.** It is a provisional single-author synthetic gold, not independently blinded human evaluation.
- **Baseline:** original `../20261012/evaluator.md` unchanged.
- **Candidate:** `evaluator-entailment-v1.md`, a compact explicit check that each material claim and each required source constraint follows from the provided inspected material. It does not mandate more citations or more model calls.
- Both variants use the same fixed PII-shaped `CanonicalIntent`/EMPTY `AdvisoryContext` generated using actual PII classes, the exact same proposal and fictional observation per case, the same pinned evaluator model `gpt-4.1-mini-2025-04-14`, and the same operational limits. Order alternates by case ID. Model calls receive no source-search tools or answer key.
- Deliberate limitation: evaluator-only prompt comparison says nothing about live provider capabilities, researcher tool decisions, contradictory external source acquisition or real-world reliability.

## Offline first — no money

From repository root with existing PII Python dependencies:

```powershell
python research-poc/cross-provider-pilot/20261012-evaluator-calibration/run_calibration.py validate
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-evaluator-calibration -p test_calibration.py -v
python research-poc/cross-provider-pilot/20261012-evaluator-calibration/analyze_calibration.py
```

The last command is read-only. It now shows all 16 completed reviews. For evidence/ledger closure, run `python research-poc/cross-provider-pilot/20261012-evaluator-calibration/verify_execution.py`. Before the completed execution the analyzer showed **0 completed**, which was not a zero-false-approval result.

## Codex live execution gate (no provider searches)

The user's existing shared **USD5 total** authorization applies. Cumulative conservative debit before this step: **USD0.0667028**, leaving **USD4.9332972**; invoices are unverified. Set a **USD0.50 additional stop** for these 16 planned model calls. No purchases, account changes, overage, managed research, tool-based fanout or automatic retries.

`admission.json` intentionally begins in `PREPARED_NOT_ADMITTED` with false account checks and no hashes; the runner must not dispatch until admitted. In the *local Codex environment*, inspect read-only signed-in prepaid balance and current applicable tariff for the pinned model, verify original and continuation ledger snapshots/holds, review rights (only authored synthetic source records; own generated outputs), hash and pin `cases.json`, original `evaluator.md`, `evaluator-entailment-v1.md`, `run_calibration.py` and fixed-context dependencies. Then record preflight evidence, populate exact SHA256 `pinned_files`, and switch admission to `ADMITTED_MODEL_ONLY`. A missing or differing pin or unavailable access is a blocker, not permission to bypass a gate. Never print credentials.

Execute once for development, then once for the frozen holdout, preserving exact matched context and prompts:

```powershell
python research-poc/cross-provider-pilot/20261012-evaluator-calibration/run_calibration.py execute --split development
python research-poc/cross-provider-pilot/20261012-evaluator-calibration/run_calibration.py execute --split holdout
python research-poc/cross-provider-pilot/20261012-evaluator-calibration/analyze_calibration.py
```

The runner uses the existing bounded OpenAI transport, reserves **USD0.43 maximum exposure per call**, reconciles actual usage at conservatively uncached token rates, fences any ambiguous operation and denies replay. It locks both previous ledgers, checks exact snapshot equality, carries their combined `0.0667028` debit as a floor, and enforces the additional USD0.50 stop and global USD5 cap. At most 16 evaluator calls; *zero web search/provider acquisitions*. If a stage fails after some paid calls, do **not** rerun it automatically: inspect ledger and result directory before determining a safe continuation path. This exercise must preserve all earlier artifacts and operation IDs.

## Reporting

Use `analyze_calibration.py` only to count:
- **Material false approvals:** baseline or candidate said `ACCEPT_AS_SUPPORTED` on a synthetic case with inadequate evidence.
- **False objections:** baseline/candidate rejected a case with complete evidence.
- **Correctly accepted/challenged** decisions.

**Operator must review each objection and explanation for correctness**; rejection for the wrong reason does not establish evaluator quality. Report development and holdout separately, exact number of completed calls, retained source/response evidence, total budget debit and operational limitations. Never tune on holdout outcomes and present the same examples as untouched validation.

If simple tuning reduces unsupported approvals **without excess false objections** on unseen cases, it is a candidate for further diverse validation, not production readiness. If not, consider one different evaluator model, with its own admission and budget, *then* decide whether a richer verification approach is warranted. Keep PR #72 draft and original SF-01 captures immutable; do not modify production code or automatically merge.

**Next research priority after this:** return to CP-01/CX-01 provider/tool-selection experiments with fixed non-provider PII context.
