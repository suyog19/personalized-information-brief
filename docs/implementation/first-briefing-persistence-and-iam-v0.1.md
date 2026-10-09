# First briefing: owner-scoped persistence and IAM evidence v0.1

**Scope:** dormant storage foundation under the accepted on-demand routing ADR. No Research Agent loop, provider calls, application route, Runtime registration or live research authorization is enabled. Read the existing prompt-first resilience principles with this design: narrative findings remain narrative; storage controls identity, provenance and lifecycle, not semantic reasoning.

**Verified follow-up:** [Security and Runtime foundation](first-briefing-runtime-security-foundation-v0.1.md) adds authorized cancellation/reconciliation, local worker provisioning and generic tool recovery proofs. Platform PR #757 implements the candidate execution action and passes CI; it remains open and undeployed. The pinned policy inspection below describes the earlier dev baseline.

## Actual Platform authority inspected

The authoritative implementation is in `suyog19/suyogjoshi-platform`, not this repository. Inspection on 2026-10-09 covered both main (`f55988a66910b36d2b2bc081a656ea793b1f0a37`) and dev (`ead6fd6fca5484fb93dc8a7e4ee335dea7c8b650`). Main did not contain the PII policy implementation. Dev includes merged Platform PRs #754 and #756.

- [Policy implementation at inspected dev commit](https://github.com/suyog19/suyogjoshi-platform/blob/ead6fd6fca5484fb93dc8a7e4ee335dea7c8b650/services/identity/src/pii_authorization.py)
- [Platform IAM API contract](https://github.com/suyog19/suyogjoshi-platform/blob/ead6fd6fca5484fb93dc8a7e4ee335dea7c8b650/docs/api-contracts/platform-iam.md)
- [Policy tests](https://github.com/suyog19/suyogjoshi-platform/blob/ead6fd6fca5484fb93dc8a7e4ee335dea7c8b650/services/identity/tests/test_pii_authorization.py)

The closed action set is `pii.runtime.start/status/resume/cancel/recover`, `pii.context.read`, `intent.canonicalize`, `pii.knowledge.manage/learn/retrieve` and `pii.evidence.expire`. **Neither `pii.research.execute` nor `pii.research.read` exists.** Unknown actions return `INVALID_REQUEST` before account lookup. A generic Runtime grant does not establish research product authorization.

The route is `POST /internal/authorization/pii-v0.1`, protected by AWS IAM. The handler additionally verifies the configured workload role, account, API, stage and route. Its closed request envelope limits body size, rejects duplicate keys, validates the subject and currently rejects non-null tenant identity. It requires an active profile and USER role using strongly consistent reads. This is user eligibility; PII still owns resource isolation and consent. Tenant-aware storage below does not imply Platform tenant authorization.

These are pinned **repository policy observations**, not proof of deployed DEV policy or a successful signed allow/deny exchange. Platform must resolve the research execution/read policy and verify its deployment before any live research entry point is composed. This task made no signed IAM request and changed no Platform policy.

## Storage and authority

`pib.persistence.research` supplies closed, versioned admission and publication envelopes and a provider-neutral repository port. Principal is supplied separately by trusted authenticated ingress; it is absent from browser/model admission data. The adapter derives the existing owner scope from tenant and user identity. Every query scopes that owner and run. PostgreSQL types remain inside the adapter.

| Record | Linkage and contents | Lifecycle |
| --- | --- | --- |
| `research_runs` | Owner, research run, tracking ID, conversation, exact canonical reference/version, edit token, Runtime run ID, idempotency key and command fingerprint | Immutable linkage; monotonic revocation and publication markers; retained non-content replay barrier |
| `research_observations` | Owner/run/observation identity, typed source content and immutable fingerprint | At most 100 observations per run; bounded existing SourceObservation content; controlled physical purge |
| `research_publications` | Owner/run, typed outcome, narrative briefing and evidence assessments | One immutable publication per run; controlled physical purge |
| `research_retention_audit` | Owner/operation, counts and timestamp | Immutable non-content receipt; no source excerpts or findings |

Composite foreign keys bind tracking and canonical versions to the same owner. Admission additionally checks the stored canonical reference and the tracking conversation/version/edit token. Runtime ID is a reserved immutable link, not a foreign key: admission precedes durable start. The existing Runtime revocation ledger closes delayed-start resurrection. Application authorization and cancel/reconcile integration remain mandatory before activation.

The repository revalidates incoming contract objects. Idempotency keys are scoped to owner/tracking; exact retries return the same admission only while live, changed retries conflict. Source and publication retries compare fingerprints. Publication loads observations from this owner's exact run and validates all references and passage provenance in the transaction. An observation from another run cannot satisfy closure. These controls do not establish factual truth, semantic entailment or independent fidelity approval.

## Edit, delete, expiry and concurrency

The transaction lock order is tracking row, then research run. Publication and owner reads require saved tracking, exact canonical reference/version/edit token, no deletion/revocation and an unexpired deadline. Database insert triggers repeat the lifecycle fence; a late writer cannot resurrect purged content through ordinary DML.

A tracking update that admits an edit, changes canonical linkage or tombstones the Intent revokes all existing research for that tracking record and records the reserved Runtime IDs as revoked in the same transaction. Revocation is irreversible, including if an edit later fails. An explicit new admission is necessary for the resulting saved Intent. Publication that wins a race may exist historically but becomes unreadable as soon as the mutation commits; publication that loses is rejected. Canonical Intent history remains unchanged.

Expiry uses the database wall clock **after acquiring locks**, including a request that began before expiry and waited beyond it. Source storage, publication and exact replay cannot extend the deadline. This is a current-result API; historical UI access would need a separately authorized design.

Owner isolation is enforced by trusted adapters and composite linkage, following existing repository conventions. This migration does not introduce row-level security or promise isolation from a compromised shared database credential or a superuser.

## Controlled retention

Migration 0015 reuses migration 0011's NOLOGIN `pii_evidence_lifecycle` role and immutable evidence guards. Its distinct `purge_research_artifacts` function is SECURITY DEFINER with a fixed search path and no PUBLIC EXECUTE grant. No application/worker EXECUTE grant or scheduled purge is added. Ordinary DML cannot delete research bodies, rewrite admission, clear revocation, delete replay barriers or forge retention receipts.

The retention adapter authorizes the **existing** `pii.evidence.expire` eligibility action for `evidence:owner`, then derives the owner internally. Denial/outage never touches persistence. Future composition must grant the narrow function only to the controlled worker and preserve this authorization boundary; a database function grant alone is not user authorization.

The dormant non-production deadline defaults to 30 days from admission, using the existing non-production retention direction as a conservative upper bound; it cannot be extended or exceed 30 days. Production durations and deployment policy are still an explicit gate. Revoked or expired results are immediately unavailable even before physical deletion.

Purge serializes with existing Runtime retention admission using the owner retention advisory lock, then locks tracking/research/Runtime rows. It installs revocation barriers before deleting bodies. If associated Runtime work is CREATED, RUNNING or WAITING_FOR_USER, purge returns a pending count and retains its bodies until cancellation/reconciliation establishes a terminal status. No Runtime status is forged by the purge function. A subsequent operation reference retries pending work; replaying the same reference returns its original receipt. Live unexpired research is preserved.

Canonical history, User Knowledge and existing Runtime ledgers are not erased by this function. Runtime ledger content cleanup follows its existing lifecycle; backups, restore suppression, metadata retention duration and deletion SLA require operational policy. No claim of complete erasure or production readiness is made.

## Verification and remaining activation gates

Deterministic integration tests use real PostgreSQL and synthetic owned canonical records. They cover concurrent duplicate admission/source/publication, changed replay conflicts, foreign users/tenants, cross-run evidence, stale versions/tokens, admission/publication racing edit/delete, late writes, expiry after lock wait, live-data preservation, authorization denial, immutable audit, restricted purge execution, purge replay and active-Runtime deferral. Unit tests cover IAM outage/denial and invalid operation references before persistence access. Exact results and commits are in the delivery progress register.

Cancellation/reconciliation, narrow local worker composition and generic tool crash windows now have deterministic verification in the follow-up. Activation still requires supported Platform DEV rollout and real workload allow/deny evidence; product launch/read and immutable start-command composition; concrete provider contracts/URL safety; full lifecycle/backup policy; independent semantic fidelity; approved research budget; and end-to-end browser acceptance. Stop at these gates before live execution.
