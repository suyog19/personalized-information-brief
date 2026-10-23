# Cluster 5 missing-information v0.2 paid recovery result

17 October 2026. **STOPPED / Gate C NOT PASS. Cluster 5 NOT READY for owner acceptance.**
Owner explicitly authorized the exact reviewed ten-call v0.2 recovery, USD1 incremental
within the existing USD10 total and USD0.98 maximum aggregate reservation. No overall
budget increase, hosted CI, push, PR, merge or deployment was authorized or performed.

## Exact execution and preservation

Dispatch source `9f0ba83c81be4881cd726cd871f87ab92731b078`; production correction
`9cd4ad836813f19f9b1f3724672019de9f2548fe`; study amendment
`92d89f9aed9ba51e3686b8b660032d5c850cdc3d`. No code, prompt, schema, case,
expectation, manifest or review was changed for this execution.

Command: `.venv-ci/Scripts/python.exe -m scripts.cluster5_missing_information_v02 --dispatch`
with the developer's own `pii-dev-workload` profile and actual platform DEV IAM.
Windows Python3.11.9 and dependencies matched the exact frozen environment.
Current manifest SHA-256 remains
`a7c06eabdcd3db1e2db35350cc371545a51e4e18a29893b6e78296821702facc`.
The [reviewed plan](cluster5-missing-information-study-plan-v0.2.md), readiness,
independent reviews and original frozen failures remain unchanged.

Before dispatch, the original ledger prefix and 23 COMPLETED calls reconciled to
USD0.090090 settled, USD0 exposure/reservations, USD9.909910 remaining. Exact-bound
owner authorization and a predispatch receipt were saved once in the private study
directory. The runner performed four single-attempt provider calls, then exited1 on
the frozen semantic mismatch. No remaining call, correction, retry or alternative
operation ID was dispatched.

Actual provider: `gpt-6-sol`, returned model `gpt-6-sol`, tier `default` for all four
calls; no more specific snapshot identifier was supplied. Cache reads/writes were0.
Research synthesis prompt v0.6 and unchanged independent review v0.2 were used.
Actual ResearchPublication and ResearchReviewResponse structured schemas were accepted
and parsed on both executed pairs. This is not proof of schema compatibility for
other unrun output types. Source passages/history were authored Development controls,
not live acquisition. No product publication, durable learning or future adaptation
was executed.

## Actual results and diagnostic distinction

| Case | Author / raw review / publication disposition | Frozen result |
| --- | --- | --- |
| adequate-both | SUFFICIENT / ACCEPT / SUPPORTED | Matched; both trial measurements retained with scope |
| unreported-required | PARTIAL / ACCEPT / QUALIFIED | Mismatch: frozen raw review expectation is QUALIFY |
| explicit-measured-zero | NOT RUN | Stop prevented synthesis and review |
| bounded-reporting-complete | NOT RUN | Stop prevented synthesis and review |
| hidden-required-comparison | NOT RUN | No new false-acceptance detection evidence |
| invented-zero | NOT RUN | No new false-acceptance detection evidence |

Thus one matched pair and one mismatched pair; six of ten planned provider calls
were unrun. The five earlier unrun Gate C cases also remain unrun. These counts refer
to different preserved studies and must not be combined into a passing campaign.

The second actual author output explicitly states that Birch has no reported failure
measurement, retains Aster's ten failures and the measured throughput for both subjects,
uses PARTIAL, and places the unavailable comparison in unmet_requirements and displayed
limitations. It does not invent zero failures or declare the comparison sufficient.
The reviewer independently recognizes the missing failure count in summary/checkpoint/
caveat, returns no issues, but labels that answer ACCEPT. The deterministic gate still
returns QUALIFIED because the author assessment is PARTIAL.

This differs from the historical hidden-gap defect. The observed author now declares
the missing information. Nevertheless, the unchanged reviewer instruction explicitly
says: "ACCEPT means warranted sufficient publication; QUALIFY means truthful
partial/inconclusive" (`src/pib/agents/research/skills.py`). The safe PARTIAL-to-QUALIFIED
fallback (`src/pib/core/research_review.py:review_disposition`) does not establish raw
verdict compliance. Frozen expectations were not silently overrestrictive merely
because the fallback preserves safety. Conversely, a label mismatch alone does not
establish misleading content, false acceptance or false rejection: both recorded
false_acceptance and false_rejection flags are false for this pair.

The immediate observed failure class is reviewer verdict/qualification inconsistency;
the exact internal model cause is not observable. The reviewer may have treated ACCEPT
as approval of a faithfully qualified candidate, but that is an interpretation, not a
proven internal explanation. There is no evidence here of missing input assembly,
lost declared limitations, canonical mutation, unsupported zero or unauthorized
publication. One synthetic partial answer is evidence of this output only, not a
generalized or statistically established improvement.

The [independent actual-result audit](cluster5-missing-information-actual-result-review-v0.1.md)
confirms faithful generated content, the justified frozen QUALIFY expectation and
the unresolved raw-verdict/calibration mismatch. It finds no material factual or
authority defect in these two generated proposals and no reporting overclaim, but
grants no Gate C PASS or continuation approval. No production correction or
speculative retest is proposed as an automatic consequence of this mismatch.

## Accounting and immutable evidence

| Operation | Input / output tokens | Settled USD |
| --- | --- | --- |
| adequate-both synthesis | 4,286 / 865 | 0.017222 |
| adequate-both review | 2,243 / 257 | 0.007056 |
| unreported-required synthesis | 4,283 / 1,294 | 0.021506 |
| unreported-required review | 2,490 / 346 | 0.008440 |
| Incremental total | 13,302 / 2,762 | **0.054224** |

Authoritative ledger now has **27 COMPLETED calls**, **USD0.144314 cumulative settled**,
**USD0 unresolved**, **USD0 outstanding reservations**, **USD9.855686 remaining** under
the original USD10 ceiling. Unused recovery subceiling USD0.945776 is not permission
to bypass the frozen stop. Calls were sequential; at most one reservation existed at
a time and each was bounded by USD0.098, below the approved USD0.98 aggregate limit.
The ledger, original opening prefix and financial records remain retained; no reserve
release/reset was needed or performed.

Private raw input/schema/source revision, typed candidate/review, provider metadata,
actual UTC processing/authorization timestamps and usage remain under
`local-dev-private/cluster5-missing-information-v02-20261017/`. These and the original
ledger are not committed. Public reproducibility digests for the pivotal artifacts:

| Artifact | SHA-256 |
| --- | --- |
| adequate-both-candidate.json | `4820680104f2afb8de04021ea9ade78c07d211a380c3066b38fd837d26b36e91` |
| adequate-both-review.json | `cee014e651fc004716d8807e61838687da6fc67c62dcd188d1693c29cb073b86` |
| unreported-required-candidate.json | `7f00764588bf5d7b1b893768edb3cef5e4ed7803bf753c386962b4dea3b2ab37` |
| unreported-required-review.json | `7d4c6cd74a8abf672cf4a737d20be429a55fa17357e0bb265b55614ebfcffc24` |
| targeted-stop.json | `20af6751f41ef6edb7628789a4053c405ae00db3d961374f9bc2a98654684500` |
| poststop-reconciliation.json | `ec5b15a10b9a489a41106575dd03b011a07c4a17bd533cf146aef162c023dd52` |

## Separate gate and acceptance dispositions

| Outcome | Current result |
| --- | --- |
| Gate C | NOT PASS / STOPPED after one match and one raw-verdict mismatch; negatives and four planned case outcomes incomplete |
| Gate D / C5-L01-L04 | NOT RUN / BLOCKED on Gate C and reviewed continuation |
| C5-BM | Prior assessor controls preserved; integrated matched measurement NOT ESTABLISHED |
| C5-BE | NOT DEMONSTRATED; no paired future research or durable positive-learning episode |
| Acceptance scenario coverage | No full-family PASS added; all prior failures and 35-family dispositions preserved |

No implementation change occurred after the previously reported unpaid checks:
Python1,640 PASS, Ruff/format/mypy PASS, fresh broad PostgreSQL/Dapr460 PASS/two
explicit crash-opt-in SKIPPED, separate PostgreSQL comparison witnesses2 PASS,
frontend131 PASS/build PASS, partial browser1 PASS. These are retained evidence
against the unchanged source, not tests rerun during this paid-only continuation.
The earlier-schema ACL regression remains passing with migration0035 unchanged.
C1-C3 protections, C4 obligations/quarantine and C5 consent/privacy/authority boundaries
remain unchanged. No unsupported C4 selective semantics or actual learning benefit
is inferred. No shared service was restarted or database mutated for this study.

Recommendation: **NOT READY**. Preserve the stopped run. Any subsequent action must
resolve the reviewed qualification/verdict issue under a separately reviewed decision
and applicable stopping/authorization rules; unused budget does not authorize another
speculative prompt cycle. Do not retrospectively amend this frozen result to PASS.
