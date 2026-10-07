# Archived Issue #29 bounded gate: NOT AUTHORIZED

Superseded by the final closure gate and [current estimate](issue-29-final-closure.md).
Do not execute the command below. Preserved only as planning history.

Prepared 2026-10-07 for draft PR #31. No paid execution is authorized or performed.
The updated issue policy supersedes the historical broad campaign.

## Frozen canonical Development regressions

| ID | Reason |
| --- | --- |
| IF-DEV-001 | Coding-agent package hallucinations: explicit one-shot need and lifecycle basis. |
| IF-DEV-003 | Unspecified Authority/reporting threshold: blocking identity gap stays unresolved. |
| IF-DEV-005 | Marathi theatre in Mumbai next month: geography and temporal scope. |
| IF-DEV-006 | Agent reliability research: allowed negative results and excluded launch announcements. |
| IF-DEV-007 | Pixel 10 prices: required Google Store versus allowed reliable sellers. |
| IF-DEV-009 | JWST announcements through December: bounded lifecycle/end, unspecified cadence. |
| IF-DEV-011 | Python courses: preferred hands-on, conditional allowed theory, optional gaps. |
| IF-DEV-012 | Kubernetes vulnerabilities: recurring monitoring and exclusive official advisory sources. |

IDs, reasons and selected scenario hashes are frozen in
[bounded-plan.json](../../evals/intent-formation/semantic-cleanliness-v0.1/bounded-plan.json).
No canonical Validation or HOLDOUT scenarios enter the gate.

## Counts and calls

Exactly 25 units, one trial each: six supplemental Development, eight canonical
Development regressions, four contaminated Fidelity/repair probes, one clean
control, then six supplemental Validation. There are 20 ordinary scenarios and
five probes. The four probes contaminate subject, cadence, source-requirement
meaning and lifecycle basis. The clean control retains world-facing
“confirmed safety recalls” wording.

| Category | Expected path | Hard maximum |
| --- | ---: | ---: |
| 20 ordinary scenarios | 39 calls: 19 Formation + Fidelity pairs, one blocking clarification | 80 |
| Four contaminated probes | 12: Fidelity, Formation revision, Fidelity per probe | 12 |
| Clean control | 1 Fidelity | 1 |
| **Total** | **52** | **93** |

The expected successful minimum is 52 under the frozen terminal expectations;
additional repair/context cycles can increase it up to 93. Early clarification,
failure or a stopped review can spend less, but does not establish successful
completion. The unconditional attempted-call range is 0–93.

Expected role accounting: 20 initial Formation, four Formation revisions,
28 Fidelity. Maximum: 20 initial Formation, up to 24 Formation revisions/context
continuations, up to 49 Fidelity = 93. Initial candidates for the five probes are
local fixtures, not paid Formation. No paid graders, baseline models, embeddings,
tools, retries or other provider operations remain. Context fixtures are local.

Ordinary cases allow two semantic cycles, at most four calls; contaminated probes
allow three provider calls; the clean control allows one. This bounds the evaluator
without changing the production Agent defaults or semantic-cleanliness architecture.

## Estimated worst-case OpenAI cost

The gate pins the existing runner model, gpt-6-sol, and existing 4096 output-token
limit. Each explicit Responses request body, including instructions, input and
JSON schema, is checked before sending against 32768 UTF-8 bytes.

Official standard short-context rates checked 2026-10-07:
[$2/million input, $10/million output](https://developers.openai.com/api/docs/models/gpt-6-sol).
Cached discounts are ignored. Estimate input conservatively at one token per
request byte, plus 2048 tokens per call for provider framing/schema processing.
At 93 calls this budgets 3,237,888 input and 380,928 output tokens:
input $6.475776 + output $3.809280 = **$10.29 estimated worst case at standard rates**.
Reasoning tokens are included in the output allowance.

This is a conservative estimate, not an enforceable dollar billing cap. Provider
framing/token accounting is not exposed exactly. The adapter does not request
fast mode or regional processing; account-level pricing settings are not verified.
The published fast multiplier (2x) and regional uplift (10%) would make a
combined contingency **$22.63**, before tax, if both applied.
[Official pricing](https://developers.openai.com/api/docs/pricing).
Neither caching nor unusually short outputs are assumed to reduce the estimate.
Actual input growth beyond the byte bound stops the gate rather than increasing
cost limits. A model/pricing change requires revisiting the estimate.

## Exact command, after explicit approval only

```powershell
.venv/Scripts/python.exe -m scripts.run_semantic_cleanliness --execute --max-provider-calls 93 --output evals/intent-formation/results/issue-29-bounded-v1
```

This command executes only the next frozen case, saves structured evidence and a
manual-review template, then returns. After recording an evidence-linked manual
PASS in CASE.review.json, the same command advances one case. Use the same output
directory throughout. Approval must cover this bounded gate, not an unrestricted
campaign. Running without --execute is offline and opens no provider.

The command cannot exceed 93 attempted provider calls across its invocations:
the ledger reserves each attempt before sending; its budget/HEAD/plan identity
cannot change on resume; per-case limits also apply; an exclusive lock blocks
concurrent invocations; the adapter disables SDK retries. Paid grader calls are
rejected by type. No automatic budget expansion or rerun exists.

Manual reviews record reviewer, exact artifact hash, conclusion and all seven
required dimensions with evidence notes/source references. Pending, FAIL,
REVIEW_REQUIRED or incomplete evidence blocks further calls. Validation is last;
a material Validation regression stops the gate and must be reported without
prompt tuning or automatic rerun. Provider/credit failures retain partial evidence
and stop as incomplete infrastructure observations, not semantic FAIL.

Remaining execution uncertainty: a needed context/repair may exhaust the two-cycle
case budget; output may exceed 4096 tokens or input may exceed the byte ceiling;
provider refusal or manual review may halt before completion. These can leave the
gate incomplete but cannot automatically increase its provider-call allowance.
The price/framing/account-tier assumptions above can affect dollars per call.
No final bounded semantic acceptance is claimed until this evidence is reviewed.
