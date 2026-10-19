# Cluster 5 checkpoint 1 targeted re-review

17 October 2026. Independent reviewer `/root/system_reviewer`; no production code
modified. Reviewed `cluster5-design-resolution-v0.1.md` against the original
`cluster5-review-checkpoint1-v0.1.md`, actual source and accepted contracts.
Original findings remain intact. No paid execution or sealed Holdout inspection.

**Disposition: sufficiently resolved at design level to implement incrementally.**
No residual Critical/Major design blocker. This is permission under the existing
engineering scope to implement the specified controls, not evidence they work,
Gate B completion, semantic acceptance, financial authorization or merge approval.

| Original finding | Design disposition | Required implementation evidence |
| --- | --- | --- |
| B1-01 Major — origin lifecycle | Resolved in design: common mandatory predicate, exact association, bounded deadlines, all-signal commit checks, external-rights checks and local transaction fencing | Direct SQL/application commit races, source loss/expiry and original-feedback deletion; reflection, replay and dispatch negatives; logical denial and privileged purge across excerpts and dependent narratives/history |
| B1-02 Major — research derivatives | Resolved in design: explicit surface inventory, private operation/history bindings, late-write fences, opaque checkpoints, separate factual history and exact publication binding | Stale private read/replay denial, late acknowledgments with accounting preserved, private action/query/history purge, inherited-history projection, unchanged factual final snapshots, no personal World/final leakage and rejected stale publication |
| B1-03 Major — durable execution/review | Resolved in design: existing Runtime registry/Dapr and durable model gateway, persisted reference-only admission, stable event/effect/attempt identity, authoritative recovery, opt-in independent actual-learning review | Product composition reaches the path; missing approval stays unpaid; crash at reservation/start/knowledge-commit/projection boundaries; review of actual whole narrative proposal and correct NO_CHANGE; wrong refs/material veto and positive durable readback |
| B1-04 Moderate — capture generation | Resolved in design: immutable eligibility/cutoff/control attribution separated from current attempt snapshot; conservative conflict and explicit bounded reconsideration | Two independently eligible events across ordinary learning changes; no refresh over correction/deletion/control change or uncertain charge |
| B1-05 Observation — owner proposals | Retained: truthful unsupported/clarification outcomes allowed where actual owning command is not admitted | S35 receipts and unchanged canonical/schedule/occurrence/commitment/publication stores; no completion claim for an unsupported action |

The research separation is expressible under existing policy. Cluster 4 ADR
“Resolved D1: personal derivation lifecycle” expressly separates generation-bound
private reasons/reviews from immutable factual final briefs. Extending the same
narrow lifecycle mechanism to new research derivatives grants neither a new
retention exception nor new public deletion authority. No further owner decision
is required for that implementation direction. Broader IAM grants, retention
durations, owner selection APIs or historical rewriting would require escalation.

Two implementation cautions remain for checkpoint 2. First, apply the documented
lock order consistently to *all* touched paths: existing knowledge commit currently
locks a Runtime run before generation, while origin admission also locks tracking.
Avoid introducing a cycle between feedback capture, knowledge commit, research
publication, deletion and privileged purge. Second, source-grounded schema/citation
closure does not prove absence of personal leakage; separately instructed semantic
research/fidelity reviews and real adversarial evidence remain necessary. A fixture
showing a veto is enforced cannot establish semantic recognition.

Checkpoint 2 must inspect executable integration and negative evidence rather than
treat these promises as verified. Checkpoint 3 must still challenge complete
scenario coverage, longitudinal evidence, BM versus BE and completion claims.
