# Cluster 3 bounded semantic evaluation proposal

**Not authorized. No live evaluation, schema probe or paid CI has been executed.**
Prior Cluster 1/2 budgets and unresolved reservations cannot fund this work.

Proposed provider/model: OpenAI `gpt-6-sol`, Standard/default service tier,
`store=false`, through existing durable scoped model accounting. Use the same model
in separate proposing and independent-review operations, with separate instructions.
No hosted search, source-provider calls or external source acquisition: use only the
invented Development passages in `evals/world/development/longitudinal-v0.1.json`.
Exact tariff must be verified and pinned at approval time; historic prices are not
asserted to remain current. No provider reconnaissance is authorized by this proposal.

First tranche: exact provider schema probes for decision v0.4, research-publication
v0.2, independent review v0.3 and changed BriefInput/composition/fidelity envelopes:
at most **6 attempts**, USD **0.20 per attempt**, USD **1.20 aggregate**. Probe failures
stop the tranche; preserve response/error and charges. Local schemas alone do not
establish provider acceptance. No semantic tranche follows automatically.

Second tranche, separately approved after probes: the 12 Development cases, all
35 longitudinal occurrences (at most five per case) and two arms (history-only versus
knowledge-assisted). At most 4 provider operations per occurrence (bounded decision,
proposal, independent research review, independent corpus assessment). Maximum
**280 attempts**, **USD 0.10 per attempt**, **USD 4.00 per case**, **USD 28.00 total**.
At most 8,000 input and 2,000 output tokens per operation; reject oversized input
before dispatch. Using only the historical tariff recorded in the accepted Cluster 2 study
(USD 2/M input and USD 10/M output), the token-cap estimate is USD 0.036/call,
USD 10.08 for 280 calls and at most USD 1.20 for probes, or USD 11.28 total.
This is a planning estimate, not current-price verification; pin the current tariff
and exact input sizes at approval. Maximum proposed combined exposure is USD 29.20. These conservative ceilings are proposed limits, not an approval
or a provider-price claim. A narrower owner-approved sample may replace the tranche
before freezing the run manifest; do not silently omit difficult cases afterward.

Pre-dispatch reserve the worst case under the approved tariff, ensuring both call
and case ceilings fit the aggregate remaining budget. Stop on any authorization or
rights failure, unknown charge, tariff overrun, exhausted limit, malformed provider
schema, or hard semantic/privacy failure. Do not automatically retry external calls.
Write immutable request/operation identity, reservation, provider response identity,
usage, elapsed time, versions, digest and error to a new governed study ledger.
Unknown charges retain their full reserve and original receipt until independently
reconciled; no ledger reset or reserve release to create more room.

Human/cross-boundary review and full real-IAM product acceptance remain separate.
Hosted CI has no approval or runner-minute ceiling; prepare local review artifacts
without pushing to branches that automatically start hosted runs.
