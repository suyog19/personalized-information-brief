# F03/F07 Correction 4: finishing-capacity accounting

Baseline: `ac4dd87e9925e6fddfccbd59e5cc9992476a2d0e`, consolidated feature branch.
Remote main verified `d3f6c2224d69ab272d438378fd45d6e090f2f35d` (PR #133 included).
This is engineering evidence, not browser acceptance or historical causal proof.

## Assessment and Gate A

Initial actions remain `min(30, max_steps - 2) - iteration`, further bounded by
remaining tool calls and model calls after enabled finishing reserves. Finishing
includes synthesis, independent Research Review, enabled reference/audit repair,
optional retained-evidence correction, composition/Fidelity attempts, Attention
and eligible specialization selection. Composition/Attention are configuration gated.
These conservative reserves prevent late-stage failure; no broad reserve release,
ceiling increase or speculative guidance change is justified.

Two defects were reproduced in production-step fixtures before correction:

1. Step-start specialization selections can complete during synthesis/review.
   Gap admission still reserves them, although current usage already charges them.
   With two completed selections, five calls used and a nine-call ceiling, it
   incorrectly declines the four-call minimum follow-up. Gap predispatch similarly
   retains consumed selections and adds a second reserve for the current selector.
2. At the hard research-action bound (30), independent review can admit recovery
   because Runtime steps, calls and tools remain. Research must then finish without
   acquiring anything and repeat synthesis/review: two avoidable calls, zero tools.

Independent read-only architecture challenge by `/root/capacity_review` confirmed
both defects, independently reproduced the second, and found no Critical/Major
objection to the bounded correction. Ownership is application admission/accounting;
Research retains semantic action selection and the evaluator retains judgment.

## Smallest correction and compatibility

New admissions pin the existing finishing-capacity component at v0.2. Gap admission
recounts currently pending specialization selections. Gap predispatch reuses the
existing retained-correction headroom formula, including current-selector detection,
completed stages and durable-operation early return. It does not alter Runtime claims,
financial reservations, operation IDs, paid receipts or model request serialization.
Gap admission declines known-zero remaining actions after the finishing decision.
Retained-evidence correction remains separately admitted; its reserves and rules
are unchanged. Genuine model-chosen zero-acquisition stopping remains acceptable.

Legacy absent/v0.1 pins preserve their accounting. No migrations, tables, dependencies,
prompts, evidence digests, extraction semantics, source permissions or recovery counters
change. Rollback must retain a v0.2 reader for admitted v0.2 runs; do not relabel old
checkpoints or replay ambiguous operations. Unloaded durable selection receipts remain
conservatively reserved until the existing binding loader restores them; this change
does not add asynchronous receipt hydration or guarantee optimal cold-start allowance.

## Scenario-to-evidence matrix

| Requirement | Controlled evidence | Prohibited outcome |
|---|---|---|
| Completed selections counted once | `test_evidence_gap_capacity.py`: real specialization sessions, used 5/max 9 | False decline or missing finishing reserve |
| Live dispatch reconciliation | Same file: newly eligible selectors, max 8 and 9 | Counting current/completed selector twice |
| Genuine insufficient headroom | Same file: used 5/max 8 | Admitting without four required calls |
| Exhausted acquisition | Same file: finish advances iteration 29 to 30, serialized continuation | Paid reassessment with no possible new action |
| New evidence changes coverage | Same file: bridge, cold-chain and acoustic fixtures; real HTTP adapter with mock transport, authorized source storage and fresh scripted independent audit | Candidate/metadata becoming evidence; bypassing review |
| Cold continuation | Same file: restored selector receipts and JSON state | Re-selection of paid operations |
| No useful source / duplicates / exhausted pass | Existing `test_evidence_gap_recovery.py` | New pass, reset counter, out-of-scope/repeated acquisition |
| Retained correction / interruption | Existing bounded-correction, reference-repair and Runtime resource suites | Paid ambiguous replay, ignored fresh veto, dropped reservation |
| Earlier corrections | Existing feedback/authority, HTML, PDF/provenance suites | Unbounded context or unauthorized source reuse |

Fixtures establish mechanisms, not semantic effectiveness. Model usage is synthetic:
no paid operation occurred. The positive coverage fixtures use nine calls including
two selections, one follow-up inspection, final synthesis and fresh independent review;
the ceiling stays nine. Zero-action decline saves two model calls and their full input/
output tokens and latency. Recounting live bindings adds only bounded local catalog
checks; zero extra mandatory calls, tool actions, model-context fields or storage.
Newly eligible recovery can consume previously unusable approved capacity; it is not
a claim of lower total spend. Actual token/cost/latency benefit requires browser-first
acceptance. Historical zero-acquisition traces cannot all be attributed to these bugs;
model-chosen stopping, rights/source limits and insufficient real budgets remain valid.

Measured cumulative serialized-input bounds (instructions, payload and schema, not
actual provider token counts): the three nine-call acquisition fixtures used
249,368 / 249,352 / 249,404 bytes. Exhausted-action legacy reassessment used five
calls and 149,023 bytes; v0.2 used three calls and 92,001 bytes, saving 57,022 bytes
in this small fixture. Dynamic timestamps can vary these measurements slightly.
No general per-journey token/cost savings are inferred from fixture size.

Verification and exact final review results are reported with the delivery revision.

## Final admission-boundary correction

The initial Correction 4 root-v0.2 pin prevented merged-main Runtime continuation,
even though the Research reader retained the v0.1 accounting branch. The root pin
is now v0.1; newly admitted optional snapshots explicitly carry capacity v0.2.
Absent optional capacity retains the recorded root behavior, independently of the
optional evidence-gap reference pin. No Runtime compatibility policy changes.
Historical root-v0.2 records are not migrated or relabeled. See the
[local inventory and support boundary](runtime-admission-compatibility-v0.2.md).
