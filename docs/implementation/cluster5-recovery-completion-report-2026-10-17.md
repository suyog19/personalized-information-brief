# Cluster 5 bounded recovery completion report

17 October 2026. **NOT READY for formal Cluster 5 functional acceptance.**
Recovery established the original calibration-input correction and additional
real-model controls, but a distinct material research-review disagreement stopped
Gate C. Gate D was not dispatched. This is a bounded recovery report, not a claim
of engineering/functional completion or owner acceptance.

## Revisions and changes

Starting implementation: `a7c2d337e5a3ba06278645089ec2645a22b86341` on
`feat/cluster5-feedback-adaptation`. Paid recovery dispatch source:
`9ad3bdb367b020c2e59fcd5c1e089ee610dff1e0`.
Final append-only ACL implementation revision:
`996afc35853595d35d13de03e0cc577992d32730`.
Subsequent report-only revision is supplied with delivery.

The smallest justified semantic recovery changes only Development calibration
input and its independently reviewed execution snapshot. No production interpreter,
learner, research critic, model, prompt, output schema, canonical semantics or
accepted scenario was retuned. Six new controls replace an ambiguous positive for
new dispatch; original v0.1 corpus, expected ACCEPT and failed REVISE remain intact.
The other twenty controls retain substantive inputs/expectations. A separate
versioned runner preserves the original executable freeze, shares the original
ledger and uses immutable new operation/artifact identities.

The separate security correction is migration
`0035_lifecycle_execution_acl_upgrade.sql`: revoke unintended PUBLIC EXECUTE on
the four existing purge wrappers/predecessors for already-recorded older schema.
No historical migration, role membership, legitimate grant, owner, search path,
retention duration or evidence history changes. A dedicated PostgreSQL upgrade
regression retains its isolated synthetic database.

## Original failure and independent adjudication

The original expression explicitly prioritizes primary studies for future database
reliability reports **without excluding contrary reports**. Its nonexecuting
USER_LEARNING consideration says to retain other required evidence without
explicitly repeating that independent qualification. Original feedback survives
into the separately admitted learner; the effect text is not memory-write evidence.
Thus ACCEPT was defensible, but an ACCEPT-only clearly-valid calibration label was
not sufficiently separated from qualification loss. The evaluator's grounded
MATERIAL objection also introduced an unsupported “only.” Neither a definitive
critic defect nor an architectural/authority violation was established.

Separate reviewer `/root/independent_reviewer` grounded its assessment in the
repository, Clusters 1–5 contracts, actual source/effect projection and preserved
provider records. [Diagnosis](cluster5-recovery-independent-diagnosis-v0.1.md)
Major R1 is resolved by the versioned input clarification; the
[exact-bound approval](cluster5-recovery-calibration-review-v0.1.md) approves its
six expectations, negative/ambiguous/adversarial controls and shared-ledger stop
controls. No production prompt weakening was justified. Accepted specification
SHA-256 remains `c200223aaaecd10b392b914fb0df4d9097668c3ee1cd8ca863238d28fcb3d753`.

## Gate C result and distinct mandatory stop

Cycle 1: **20 matches / one mismatch / five NOT RUN**. All six recovery controls
matched: faithful explicit/paraphrased outcomes ACCEPT; exclusion, inversion and
authority-overreach outcomes REJECT; uncertainty-preserving abstention ACCEPT.
The four reviews of authored candidates using the production learning-proposal
contract also matched, including positive CREATE,
improper positive NO_CHANGE, local overlearning and justified ambiguous NO_CHANGE.

The twenty-first executed case, `research-review-valid`, returned REJECT against
frozen ACCEPT with two MATERIAL issues. The candidate declares SUFFICIENT with
empty limitations despite thin excerpt-only evidence; a reliability sentence says
IO saturation caused failures while disclaiming causal inference. Independent
[result audit](cluster5-recovery-result-independent-audit-v0.1.md) finds the
sufficiency/causality concerns grounded and the positive control inadequately
separated. Repeating a source assertion is not fabrication, but does not establish
broad sufficiency or resolve its internal causal qualification. Definitive false
rejection by the critic is not established.

Preserved preregistered error counts: **zero false acceptances observed; one false
rejection in recovery**, with the original mismatch/false-rejection label retained
separately. Unknown unexecuted negatives are not counted as detected. Gate C is
**NOT PASS / STOPPED**. Five unrun cases are research omission, research private
leak, local minimized positive, local minimized inversion and actual minimized
output fidelity. No second cycle, blind retry or model/prompt shopping occurred.
The original-class second cycle does not authorize this distinct failure; renewed
separately reviewed owner continuation is required before further paid execution.

All five submitted exact output schema versions were provider-accepted and typed
validated: FeedbackReview interpretation v0.1, FeedbackReview learning v0.1,
BenefitJudgment v0.1, PrivacyDecision v0.1 and ResearchReviewResponse v0.2.
Model `gpt-6-sol`, reported tier `default`, original production prompts/schema
hashes, request source SHA, usage and response identities remain attributable in
the preserved v0.2 manifest and private artifacts. The provider returned the
`gpt-6-sol` identifier, not an immutable dated model snapshot. This does not establish provider
compatibility for unsubmitted production schemas or complete evaluator competency.
Paid host: Python3.11.9, OpenAI SDK2.54.0, Pydantic2.14.1, httpx0.28.1,
botocore1.43.113; exact local execution-environment receipt is retained privately.

## Gate D, benefit and scenario coverage

| Required outcome | Actual evidence / disposition |
| --- | --- |
| L01 positive learning, restart, later research and changed preference | Historical scripted PostgreSQL journey only; real integrated sequence BLOCKED |
| L02 source distrust/factual correction/World history | Existing deterministic controls; real longitudinal sequence BLOCKED |
| L03 consent/deletion/replay/no retroactive learning | Existing privacy/lifecycle fixtures; real sequence BLOCKED |
| L04 multi-effect/immutable publication/duplicate recovery | Existing per-effect and recovery fixtures; real sequence BLOCKED |
| Correct learning/non-learning | Real learner-review calibration controls matched; no new actual real-model committed learning/readback outcome |
| Correct future adaptation and longitudinal consistency | NOT DEMONSTRATED by real-model integrated research |
| C5-BM | Real assessor correctly distinguished improvement/tie/degradation controls; integrated matched-study validity NOT ESTABLISHED |
| C5-BE | No real matched personalized/nonpersonalized future research pair; benefit NOT DEMONSTRATED |
| Acceptance families | All 35 retain existing full-family NOT RUN dispositions; no calibration-to-functional PASS promotion |
| Validation/sealed Holdout | Unrun; Holdout not inspected or tuned |

The [living matrix](cluster5-traceability-v0.1.md) remains the single coverage
register. Major R2's Gate D prerequisites remain unmet: freeze and review actual
licensed episode/source payloads, prove authentic authorized capture and durable
learning, then real future research with independent factual/coverage/privacy gates.
No synthetic validity flag or fixture result substitutes for these outcomes.

## Regression and PostgreSQL disposition

| Verification | Exact current evidence |
| --- | --- |
| Python | Python3.11.9 Windows; `scripts/verify.py fast --part python`: Ruff/format/mypy PASS, **1,525 unit/evaluation PASS**, 38.57s, two existing serializer warnings; Development corpus inspection PASS |
| Focused recovery contracts | `pytest tests/unit/test_cluster5_study.py tests/unit/test_cluster5_recovery_study.py tests/unit/test_feedback_adaptation.py -q`: **32 PASS**; independent rerun **32 PASS**, 2.00s |
| Frontend | `scripts/verify.py fast --part web`: **131 PASS**, TypeScript/Vite build PASS |
| Fresh ACL/lifecycle/feedback | `pytest tests/integration/test_evidence_lifecycle.py tests/integration/test_feedback_learning.py -q`: **14 PASS**, 68.04s, separate fresh `pii_c5_recovery_acl` |
| Historical-schema upgrade | Final root-source upgrade/lifecycle/feedback collection **15 PASS**, 75.14s, exit0; new upgrade test creates a separate retained database. Earlier staged precursor **1 PASS**, 6.27s, predates the added membership assertion |
| Broad PostgreSQL/Dapr | Fresh `pii_c5_recovery_fresh`; started at a7c2d337, unchanged production/integration/runtime/migration bytes at 9ad3bdb; `pytest tests/integration tests/runtime -q -p no:cacheprovider --basetemp=/tmp/c5-recovery-pytest`: **459 PASS, 2 SKIPPED**, 1493.58s; exit0 |
| Browser | Reuse satisfactorily verified original supported research HTTP/Dapr/PostgreSQL browser witness: **1 PASS**, 20.5s; fixture identity/model/source adapters; no new frontend behavior changed; authentic DEV IAM semantic browser journey remains unproved |

The initial recovery broad launcher exited before pytest because the image
entrypoint interpreted `sh` as an application command; its container/log is retained,
and no test pass is credited. The corrected v2 launcher supplies the explicit shell
entrypoint. A prefreeze stale-manifest test failure is preserved in the independent
calibration review and was resolved before approval/dispatch.

Original broad failure (456 PASS / one ACL FAIL / two SKIPPED) and failed database
remain intact. Fresh read-only catalog inspection independently confirms all four
functions have lifecycle owner, fixed `pg_catalog, pii` path and no app/read-all
execution; app has no lifecycle membership. Fresh-only correctness did not resolve
version-recorded upgrades. Migration 0035 closes that path; its
[cross-boundary review](cluster5-recovery-acl-upgrade-independent-review-v0.1.md)
approves only the exact intended revocations. No original failed database is repaired
or deleted in place. PostgreSQL17.11; Runtime image
`sha256:86f1d7f2710df7cbc9c9c9cccb80fca90500a609655e0f08c89e796c8067824d`.

No Agent #1 or Cluster 1–3 semantic contract changed. Relevant existing regression
evidence protects immutable brief history, canonical/lifecycle authority and World
evidence/publication. C4 semantic v0.1 quarantine remains unchanged; unsupported
selective execution/publication is never used as a fallback. Broad final results
and their opt-in skips are reported separately from earlier focused passes. The
broad runner started 25 seconds before the recovery-only 9ad3bdb commit; `git diff
a7c2d337 9ad3bdb -- src migrations tests/integration tests/runtime` is empty.
The two skips are `test_dapr_runtime.py:558` (explicit disposable PostgreSQL
container stop) and `:646` (explicit owned sidecar process). They were neither
executed nor credited as PASS. The container runner lacked those control opt-ins.
Those executable files remained unchanged for the entire broad run; migration
0035 and its new test were staged outside the root until the run completed.

The full broad sweep predates 0035; it is not represented as a full post-0035
rerun. Final source received Python FAST and the fresh 15-case affected collection.
Earlier full-source fresh-clone/browser evidence remains narrower reused evidence;
no new fresh clone or authentic DEV IAM positive browser journey was run.

## Finance, limits and next owner decision

Original shared allowance `owner-cluster5-2026-10-17-usd10`, absolute USD10/100 calls.
Opening USD0.003168 settled, zero unknown. Recovery 21 calls **USD0.072188**;
cumulative 22 COMPLETED calls, **USD0.075356 settled**, **USD0 unresolved**,
**USD9.924644 remaining**. No search, hosted CI, cloud deployment, push or PR charges.
No original ledger reset, uncertain reserve release or duplicate operation retry.
Provider artifacts, stop/error, ledger and failed outputs remain private and retained.

Further work depends on a separately reviewed owner decision for the newly observed
research-review sufficiency/causal-qualification failure class. Existing unused funds
do not waive that semantic stop. After a justified new study amendment/calibration,
Gate D still needs actual reviewed episode freezes and supported positive journeys.
Non-learning effects retain truthful UNSUPPORTED/CLARIFICATION_REQUIRED outcomes;
no successful free-text owner pause/cancel/cadence amendment is demonstrated.
Normal personalized paid discovery remains unavailable pending inclusive search/model
accounting. Identical postrestart privacy requests fail closed when the process-local
receipt cache is lost; arbitrary restart recovery is not established. No text/ID
variation or ledger reset is a permitted workaround. C4 selective/exposure-aware
extensions remain BLOCKED-ON-C4 and require their own accepted correction.

Recommendation: **NOT READY**. Preserve the failed controls, complete the newly gated
semantic work and longitudinal/benefit evidence before presenting Cluster 5 as
READY FOR OWNER ACCEPTANCE. No owner functional acceptance, merge or deployment
is inferred from this engineering record.

The [closing independent system review](cluster5-recovery-system-independent-review-v0.1.md)
reconciles the final source, actual logs, upgraded database ACLs, finance and report.
It identifies no unresolved Critical/Major code finding in the bounded reviewed
changes, while retaining the Major semantic blocker and unmet Gate D prerequisites.
The four owned C5 PostgreSQL/Dapr services started for verification were returned
to their original stopped state; original/new containers, databases, volumes and
failure evidence remain retained. Shared DEV/C4 services were not altered. The
preexisting unrelated atlas integrity modification remains excluded from commits.
Final staged documentation scan passed: 4,315 tracked paths / 1,128 relative links;
five reviewed non-secret patterns / 31 copied-source links. This is a working-tree
check, not privacy or Git-history clearance. Staged diff whitespace check passed.
