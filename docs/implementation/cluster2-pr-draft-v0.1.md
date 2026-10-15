# PR draft: Recurring fulfilment with historical research context

Target: `sj-integrated`
Source branch: `feat/cluster2-recurring-fulfilment`
Status: prepared locally; no branch push or GitHub PR has been created.

Saved monitoring needs previously had no durable schedule or longitudinal context.
This change activates explicitly requested, feasible, approved recurring/bounded
needs, records their lifecycle/occurrences, and supplies authorized historical
context to investigations through the existing evaluated final-brief path.

The initial [architecture assessment](cluster2-recurring-fulfilment-v0.1.md)
selects a reusable fulfilment skill in a bounded mode of the existing Research
Runtime. Application code owns scheduling, authorization, exact intent versions,
recovery and persistence. The Research Agent retains adaptive investigation
authority. There is no dedicated planning agent or second workflow engine.

- Add versioned plan/schedule metadata, immutable occurrence identities and
  transitions, pause/resume/complete/reactivate, expiry/edit/removal fences,
  latest-only missed-occurrence recovery and bounded same-identity dispatch recovery.
- Reuse existing programme reservations, Runtime operation identities, evaluator,
  composer/fidelity, immutable briefs and Inbox; preserve on-demand admission identity.
- Assemble bounded same-owner history with findings/uncertainty, unmet questions,
  timestamps, source/licence attribution and permitted previous briefs. History is
  context, outside current-run evidence, and revalidated before use/publication.
- Extend saved-item monitoring, paged history/brief links, and the existing Workbench.

Migration `0020_recurring_fulfilment.sql` is additive. Trigger-only definer
functions bind their exact owned target tables and fixed search paths; temporary
table attachment is tested under an unprivileged test role. No IAM grants are
changed. Windows adds the pinned tzdata data package for standard-library zoneinfo.
Existing programme documents retain their original fingerprints and recurrence
stays disabled without a separate recurring approval and composition scope.

Validation and retained failures are recorded in the
[delivery report](cluster2-delivery-report-v0.1.md). Fixtures prove control paths,
not real-model semantics. Canonical/Agent #1 semantics, independent publication
authority, frozen corpora and the capability workbook are unchanged.

Review required: Ongoing Fulfilment, Research Intelligence, Evidence & Independent
Evaluation, and Product & Platform. Shared contract/migration/security changes need
cross-boundary review. The Cluster 1 owner exception is not a Cluster 2 review waiver.
Require the latest-head Foundation gate and an up-to-date target before merge.

Rollback: disable the new recurring programme and pause its subscriptions before
rolling back application code. Retain migration/control history, immutable briefs
and financial ledgers; no destructive SQL rollback or budget reset is proposed.

Stop boundary: obtain approval before the first push/ready-PR CI run. Estimated
hosted usage is 14–18 runner-minutes; proposed one-run ceiling is 35 runner-minutes.
No FULL dispatch or automatic reruns. Real-model execution is separately proposed
under a USD 5 ceiling in the [evaluation proposal](cluster2-semantic-evaluation-proposal-v0.1.md).
