# Explicit final promotion execution

The original USD 15 preflight remains historical. On 7 October 2026 the user
approved USD 20 total. `preflight-20usd.json` reuses the same token evidence and
USD 19.634640 conservative projection; no semantic thresholds changed. Prior
task spend was USD 0. `policy-15usd.md` preserves the original policy bytes.

The semantic candidate remains merged main `37d9a663e809bb8881afb79d775e9eb9eb72166d`.
`semantic-source-sha256.json` additionally freezes every tracked production source
and asset outside evaluation. The committed harness execution HEAD will appear
in both runs. Ordinary evaluator commands continue rejecting Holdout.

From one clean committed HEAD, run:

```text
python -m pib.evaluation.milestone validation --execution-head <exact HEAD>
```

This fixes gpt-6-sol Agent/grader, grader-v0.3.2, full v0.2 Validation, three
trials, current 4096 output limits, four Agent cycles, no semantic retries and
six isolated concurrent graders. Results are exclusive/incremental beneath
`evals/intent-formation/results/responsibility-one-final-promotion-v1/validation`.
Progress logs contain completion counts and cumulative cost only; do not inspect
partial judgments or change implementation. Every paid response is independently
persisted before grader/Agent continuation; the fsynced task ledger reserves
full output ceiling and a UTF-8 input bound before I/O. Failed/uncertain calls
retain reservations. No budget increase, overwrite or resume is supported.

Only after all 36 trials finish, write `validation-analysis.md` and
`validation-gate.json` in that ignored task directory. The latter must bind the
exact execution HEAD, current policy SHA-256, full `validation/results.jsonl`
SHA-256, analysis SHA-256 and decision `PASS_PRE_HOLDOUT_GATE`. It is an explicit
source-based policy decision, not an automatic majority-vote result. Gate failures
stop the task without opening Holdout. Keep the worktree/HEAD unchanged between
partitions by writing these run artifacts into the ignored directory.

Then, and only then:

```text
python -m pib.evaluation.milestone holdout --execution-head <same exact HEAD>
```

The milestone verifies complete same-HEAD Validation, no hard findings or grader
errors, the bound recorded gate and remaining conservative cost. It writes
`holdout-consumed.json` before opening the frozen v0.1 Holdout partition. Exactly
ten unique HOLDOUT rows execute once each. No scenario/trial/corpus/output options
exist. The fixed Holdout output must be fresh; consumption blocks pristine reuse,
including after interruption. Inspect only after all ten cases finish. Preserve
both raw and reconciled grades, schemas, usage, hashes and the consumption marker
in the final evidence PR. No post-Holdout semantic tuning is part of this task.
