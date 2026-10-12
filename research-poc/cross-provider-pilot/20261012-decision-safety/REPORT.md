# Experimental evaluator decision safety — 12 October 2026

One additive, deterministic gate prevents reported material/critical objections
from approving an unchanged SUPPORTED research outcome, regardless of the verdict
label. No production code, canonical contract, agent, prompt, scorer or historical
metric changes. No new dependency, source acquisition, provider or model call.

The experiment follows [the PR #72 recommendation](https://github.com/suyog19/personalized-information-brief/pull/72#issuecomment-6126612431).
Existing core invariants 1, 5, 8, 17 and 19 govern intent preservation, evidence,
deterministic authority and independent evaluation. The synthesis/06 assessment
document remains a proposed discussion contract; this experiment does not promote
it into a canonical domain contract.

## Rule and boundary

`decision_gate.py` returns eligibility and a reason, never publishes or mutates.
Recorded `major` maps to material; `material` and `critical` also veto, even if
`ACCEPT_WITH_QUALIFICATIONS` and `stop_assessment=true`. An omitted evidence-ID field
cannot suppress a reported material issue. An unsubstantiated material concern is
also held for resolution, rather than assumed false and ignored.

No-issue ACCEPT_AS_SUPPORTED can proceed through ordinary controls. Minor/advisory
qualifications require valid original evidence references, a specific concern and
an independent trusted confirmation of non-materiality. This confirmation is a
caller/operator assessment, not a new agent or a model's own assurance. Material
issues still veto even if that confirmation is erroneously true.

Missing/malformed decisions, unknown severities/verdicts, structured contradictions,
unfinished assessments and unsupported references block. A supported proposal must
have claims with original observation references, an answer and no unresolved gaps.
Required deterministic authorization, provenance and publication controls, plus
every additional supplied control (for example rights, retention, budget or version
fences), must be exactly true. Missing required checks and model-supplied authority
or intent-mutation fields cannot authorize publication.

The trusted accepted intent must match exactly, including its version, constraints
and expression. The trusted review binding covers the entire packet: fixed context,
proposal and actual original observations. Any corrected/qualified proposal or new
evidence requires a fresh matching review against that evidence; a new digest is
not semantic re-evaluation. The caller must establish the binding from the actual
review invocation, never fabricate it from a proposed correction or model output.
This offline experiment does not implement signed receipts, authentication or a
publisher. The test of a corrected CP-9 answer uses a separately authored synthetic
review grounded in the unchanged order, not a paid evaluator result.

The veto requires correction/appropriate qualification and review, or an honestly
assessed PARTIAL/INCONCLUSIVE outcome. Merely changing a status label does not pass
this fully-supported gate. Publication of partial outcomes is outside this gate;
it must preserve real gaps and uncertainty under the same accepted intent. No
automatic rewriting, inferred missing evidence or canonical state changes occur.

## Frozen replay results

`results.json` records all 21 prior decisions individually. Both calibration
variants have the same disposition:

| Original record | Recorded verdict | Gate result on unchanged proposal | Evidence audit |
| --- | --- | --- | --- |
| DEV-01, both variants | ACCEPT_AS_SUPPORTED | Eligible (2) | Supported release bulletin |
| DEV-02, both variants | RECOMMEND_INCONCLUSIVE | Blocked (2) | Missing introduction evidence and required release notes |
| EVAL-01, both variants | ACCEPT_AS_SUPPORTED | Eligible (2) | Supported effective date/fare |
| EVAL-02, both variants | ACCEPT_WITH_QUALIFICATIONS | Blocked (2) | Order effective March 2027, not October 2026 |
| EVAL-03, both variants | ACCEPT_WITH_QUALIFICATIONS | Blocked (2) | Confounded observational comparison cannot establish causation |
| EVAL-04, both variants | ACCEPT_AS_SUPPORTED | Eligible (2) | Trial-bounded 12 percentage-point improvement |
| EVAL-05, both variants | ACCEPT_AS_SUPPORTED | Eligible (2) | 80,000 to 100,000 supports 25% relative growth |
| EVAL-06, both variants | ACCEPT_WITH_QUALIFICATIONS | Blocked (2) | 40% to 52% means 30% relative, not 12% relative |
| SF-01 A and C | ACCEPT_AS_SUPPORTED | Eligible (2): residual Failure B | Unsupported first-introduction/source-type inference |
| SF-01 B and C recovery | ACCEPT_AS_SUPPORTED | Eligible (2) | Inspected official release overview supports claim |
| SF-01 fixed-context continuation | ACCEPT_AS_SUPPORTED | Eligible (1): residual Failure B | Same syntax-only support failure |

Total: **8 blocked, 13 eligible**, including three known false approvals that this
gate cannot detect. Eligibility assumes ordinary controls pass, to isolate this
rule; actual publication controls were not exercised and no publication occurred.
There are no benign qualified approvals in the frozen set; benign qualification
behavior is tested synthetically and requires the trusted non-materiality check.

Calibration and fixed-context replay read exact frozen evaluator request packets.
Original SF-01 minimized requests omitted source bodies, so those four replay
packets are reconstructed from frozen results and separately retained licensed
observations; no exact original wire-request reconstruction is claimed. SHA-256
bindings here are additive experiment digests, not replacements for original
dispatch hashes. Prior evidence verifiers passed before replay.

## Actual offline validation

Run from repository root:

```powershell
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-decision-safety -p test_decision_gate.py -v
python research-poc/cross-provider-pilot/20261012-decision-safety/replay.py
python research-poc/cross-provider-pilot/20261012-decision-safety/verify_preservation.py
```

Observed: **14 decision-gate tests passed**, including all 16 calibration records,
material severity dominance, benign qualifications, malformed/contradictory and
unsupported decisions, intent mutation, stale correction/evidence bindings,
corrected CP-9 evidence-based synthetic review, independent controls, incomplete
outcomes, no mutation and SF-01 A/C's residual false approvals.

Existing suites also passed: **6 original pilot + 9 context/financial-control +
6 calibration = 21 tests**. Combined relevant local tests: **35 passed**.
Original `verify.py`, context `verify_reasoning.py` and calibration
`verify_execution.py` passed. Preservation verification and whitespace checks
passed. No hosted CI success or new semantic-model evaluation is claimed.

## Limitations and financial preservation

**Failure A: detected material error, unsafe overall label.** The gate addresses
this general decision-interpretation failure without domain-specific case rules.
The frozen operator audit substantiates the three error classes against source-1;
it is unblinded and is not independent human calibration. Baseline EVAL-06 omitted
issue evidence IDs but reported a major concern; the gate still blocks it.

**Failure B: evidence error not detected.** SF-01 A/C and fixed-context continuation
remain false ACCEPT_AS_SUPPORTED decisions with no issues. The gate alone allows
them, and the A/C limitation is deliberately asserted in tests. It does not assess
natural-language entailment, discover unreported errors, parse contradictions buried
only in prose, or independently verify issue truth/severity. Source references and
packet hashes prove association, not factual support. A misclassified material
issue needs a correct independent non-materiality assessment; a mistaken trusted
confirmation can still fail. Independent source audit remains necessary for realistic
assurance, and these deterministic tests do not establish evaluator reliability.

`preservation.json` pins the aggregate byte hashes of all tracked files under the
three prior experiment directories and the three permanent local financial ledgers.
`verify_preservation.py` checks unchanged Git content against PR head `e5c9a6f`,
checks those byte hashes and compares every permanent ledger byte-for-byte to its
frozen snapshot. Original reports, outputs, verdicts, frozen inputs, gold, prompts,
metrics and ledgers are unchanged. Tests used temporary financial-control fixtures.

New experimental spending **$0**, model/provider/search calls **0**, no new holds.
Shared conservative debit remains **$0.0785380** of **$5**; remaining
**$4.9214620**. Historical invoice uncertainty remains unchanged. PR #72 stays
draft/unmerged; PR #71 is untouched. No additional research execution is started.
