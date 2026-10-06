# PR #13 controlled rerun against calibrated evaluator

## Frozen implementation and interpretation limits

Measured HEAD: `d045c2d2675a99763aa3633cf8d27aa7625a76c2`.
This is a merge of original PR #13 final evidence HEAD
`f6a89a426245f60820025e6d8e38bc9040bd7830` and current main / PR #14 merge
`74db45025419ed1db888e62731844230bf5ba6ed`. No force push or new PR.

Git diff checks establish that `src/pib/agents`, `src/pib/core` and the focused
smoke runner are identical to original PR #13. Evaluator production code and
corpus v0.2 are identical to main. Integration resolves the add/add integrity
test conflict by keeping both suites, adds a live three-consumer equality test,
and removes an automatically merged duplicate TOML package-data entry.
No Agent behavior, grader, corpus, calibration label, schema, runtime or
canonicalization change was introduced.

Formation/Fidelity use prompt v0.2 / Agent semantic-v0.2; grader-v0.3.2 and
all model calls use gpt-6-sol; semantic contract remains v0.1.
The fixed calibration acceptance from PR #14 is 12/12 whole, 120/120 criteria
against human adjudication v0.3.3, only on that fixed sample. New broad judgments
are not human-adjudicated accuracy. No calibration, Luna or HOLDOUT calls.

The unchanged harness writes a stale `calibration_scope` naming v0.2.2.
Raw artifacts retain this field unchanged. `preflight-plan.json` supplies the
correct accepted fixed-sample scope and active prompt digests. Its raw
`human_calibrated=false` is retained: it correctly avoids claiming human
acceptance of the new broader results. Active grader identities are v0.3.2.

Exactly one full 35-case DEV run and one 12-case x 3-trial VAL run, serial
partitions, ten independent graders per record at concurrency 10, no semantic
retry, one clean HEAD and unchanged resource limits. Validation judgments were
not inspected until completion. No tuning or extra full run.

Comparisons with both older baselines change evaluator and sample stochastic
Agent outputs simultaneously. They are descriptive evidence, not a paired
causal experiment. We can diagnose observable defects and known specification
corrections but cannot assign every changed score to either the Agent or the
evaluator. No historical evidence has been regraded or relabeled here.

## Shared source and checks

| Identity | SHA256 (portable UTF-8/LF) |
|---|---|
| Normative contract source | eececc08127b4449fd5c9ed6525697819f240215b90b1ed5afb05b9f829bf211 |
| Extracted packaged fragment | 18e316990ad5808db4d0614fecae0b2c8e166e7c0def9f4057c19d92effbf928 |
| Shared instructions appended by all three consumers | 0e63e3fed7d6123fd768fd42c3a403506c07f47c9e0986b667cb44c944928364 |
| Composed Formation prompt | 0bac3b34fca3562c7c0ceffb5a1ec6ad71c58b4b89d6c9cdd1d813529c8661f9 |
| Composed Fidelity prompt | e309cf7ab728397c7a9a41501606f1029c6861f18e39b9cc689b4bd14d738cb9 |
| Composed evaluator prompt | 6aa6977db235a2fef611ddc1368901c01521e083f61604649a30abac8be40e32 |

All three consume the same packaged suffix exactly once. Role-specific composed
prompt digests appropriately differ. Package manifest matches exact canonical
source extraction. Built wheel contains contract, manifest and active prompts.
260 unit/integration tests pass, including contract/prompt integrity; Ruff
lint/format, mypy, sdist/wheel pass. Implementation Python 3.11/3.14 CI passes:
[Actions 37484759232](https://github.com/suyog19/personalized-information-brief/actions/runs/37484759232).

Focused real-model smoke: 10/10 typed strength/polarity assertions; 6/6 seeded
Fidelity drift catches with target and evidence refs. ALLOWED/PREFERRED/REQUIRED/
EXCLUSIVE remain distinct. Combined terminal check is 11/14, compared with old
12/14, because travel preference, direct-flight requirement and government-only
source fixtures ask clarification. All retain the correct tested enum. Smoke
is narrow evidence, not pooled with corpus metrics. No integration fix needed.

## Cost preflight

Full runs: 142 typical / 568 ceiling Agent calls, exactly 710 grader calls.
Smoke: 22 typical / 70 ceiling calls, no graders. Historical full-run token
usage is 7,886,814 input / 272,656 output, or $18.50 at the archived $2/M input
and $10/M output rates. The calibrated grader adds shared contract text, so
current input cost is expected to be higher. These are estimates, not billed
cost or a cap. Actual role-level usage, wall time, summed concurrent latency
and estimated USD appear in `usage-ledger.json`. Provider reported USD remains
unknown because the adapter does not record it; cache/tier/account adjustments
are unavailable. Pricing is the archived 2026-10-06 repository evidence, not a
new price verification.
