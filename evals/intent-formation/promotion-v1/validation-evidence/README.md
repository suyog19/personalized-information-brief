# Fresh full Validation — Responsibility #1 final promotion

Decision: **DO_NOT_PROMOTE / BLOCK_PRE_HOLDOUT_GATE**. Holdout remains sealed and
unconsumed. See [complete analysis](validation-analysis.md) and
[bound gate decision](validation-gate.json).

All 12 v0.2 Validation scenarios × 3 trials completed from clean fixed execution
HEAD `6ff11a6ee21a7e632943e3a123d0f0711238a2fd`. Candidate/grader identities are in
[run.json](run.json); per-trial results in [results.jsonl](results.jsonl), with
[aggregation](aggregate.json), [completion](completion.json) and
[cost ledger](cost-ledger.jsonl).

[validation-full-evidence.zip](validation-full-evidence.zip) preserves every
original incremental artifact byte-for-byte: all per-trial Agent evidence,
semantic traces, independent/reconciled judgments, grader evidence, 433 individual
paid-call requests/responses, schemas, preflight, metadata, ledger, analysis and
decision. Compression keeps the PR manageable without omitting or changing the
original evidence. Metadata files beside the archive are identical review copies.

[artifact-sha256.json](artifact-sha256.json) binds the archive and every original
member. All member hashes and ZIP integrity were verified offline, without model
calls. Extract to a fresh directory with standard ZIP tools or
`python -m zipfile -e validation-full-evidence.zip <fresh-directory>`.
Paths in the analysis refer to the archive's original `validation/` tree.

Cost: 73 Agent and 360 grader calls; 4,633,161 input / 153,811 output tokens;
USD 10.804432 estimated at standard uncached prices. Provider-reported USD is
unavailable; USD 9.195568 remains under the amended USD 20 task cap. No Holdout
or extra exploratory call was made. Historical results remain unchanged; no
current-candidate completion claim is supported.
