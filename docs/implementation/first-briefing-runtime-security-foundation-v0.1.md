# First briefing security and Runtime foundation v0.1

**Scope:** prerequisites for the accepted adaptive, prompt-first Research Agent. No reasoning loop, fixed research stages, live provider, product research endpoint or research workflow registration is introduced. This is an enabling task for the first complete briefing journey, not a new user-visible vertical slice.

## Platform dependency and supported DEV route

[Platform PR #757](https://github.com/suyog19/suyogjoshi-platform/pull/757), head `134b2a680fbe498b5dea5a962ce4e812dea62e3f`, adds exactly `pii.research.execute` to the existing eligibility allowlist. It leaves workload identity, account/API/stage/role checks, ACTIVE USER eligibility, subject validation, null-tenant restriction and dependency failure handling unchanged. The near-match and denial cases include research. Local focused verification passed 126 policy tests; Product CI and Candidate Validation both passed at that exact head.

The policy still supplies eligibility, not PII resource ownership. Public acquisition does not make the private query, investigation or result globally shareable. PII binds every capability to the authenticated owner and exact research/Runtime linkage. Non-null tenant storage isolation tests do not imply Platform supports tenant authorization.

DEV branch remains `ead6fd6fca5484fb93dc8a7e4ee335dea7c8b650` at inspection. The supported [Deploy Dev workflow](https://github.com/suyog19/suyogjoshi-platform/blob/134b2a680fbe498b5dea5a962ce4e812dea62e3f/.github/workflows/deploy-dev.yml) accepts only the exact current dev head, verifies it twice, and uses the protected `dev` environment. Feature branches are excluded by the environment's deployment branch rules. [Trusted Dev Delivery](https://github.com/suyog19/suyogjoshi-platform/blob/134b2a680fbe498b5dea5a962ce4e812dea62e3f/.github/workflows/trusted-dev-delivery.yml) verifies candidate delivery evidence before invoking deployment; candidate validation alone does not deploy an open PR.

Platform [AGENTS.md](https://github.com/suyog19/suyogjoshi-platform/blob/134b2a680fbe498b5dea5a962ce4e812dea62e3f/AGENTS.md) classifies authorization as Protected and requires human dev merge plus its assurance/approval evidence. Added its required `status:no-auto-merge` label. No Platform code fix was necessary. This technical inspection and green CI do not supply a fresh formal Protected review or human merge approval. The user prohibits unapproved merges; no candidate deployment shortcut or direct Lambda update was attempted. Deployed research permission and real signed PII workload allow/deny remain **unverified** until the supported approved rollout completes.

## Resource gate and existing Runtime

`ResearchOperationGate` authorizes exact `pii.research.execute` eligibility and uses `ResearchRepository.require_live` to verify the owner's exact research run, reserved Runtime ID, saved canonical version/edit token, deadline and absence of revocation/publication. The gate does not reason about queries or source usefulness. Admission/read API composition remains a later increment; the storage port remains private to trusted callers.

`RuntimeTool` independently authorizes `pii.runtime.recover`. It runs the resource gate before reservation/replay and again immediately before dispatch. A changed permission or lifecycle between these points prevents dispatch. The existing generic operation repository also rejects any run in `retention_run_revocations`, before reserving a new operation; no research-specific semantics are added to the Runtime. Per-tool timeout cannot exceed the run ceiling, and non-finite reservations are rejected.

An edit/delete that commits after dispatch cannot guarantee remote cancellation. The publication fence remains authoritative; the receipt can settle usage in a cancelled run without publishing research. If controlled retention already removed the operation, a late finish fails `OPERATION_NOT_STARTED` and cannot recreate it. Unresolved reserved exposure remains in the terminal usage snapshot; it must not be described as a verified charge or released as free budget.

## Tool ledger and failure semantics

Provider-neutral `ToolRequest`, `ToolResponse`, `ToolPolicy`, `ToolProvider` and `ToolGate` use the existing Runtime operation repository. Both request and response are bounded to 64 KiB. The first acquisition boundary is PUBLIC; findings and source responses remain untrusted data, not semantic Evidence or execution instructions. No tool/provider catalog, fetch implementation or network safety guarantee is implied by these envelopes.

Logical operation identity derives from a durable step reference and logical action reference, never the retry attempt. Request fingerprints include the complete request, authenticated principal, version envelope and server policy; JSON object key order does not alter identity. A future agent execution adapter must checkpoint its chosen action identity/request before dispatch, rather than regenerate model choices on recovery. Do not create fresh operation IDs as a hidden retry of an ambiguous request.

The server supplies a finite maximum cost per attempt; the ledger atomically reserves that exposure and a tool call before any provider request. It enforces existing total cost/call budgets. Real pricing and the maximum external envelope must be verified before a provider adapter is enabled; this policy is not a live-spend approval.

| Failure window | Verified foundation behavior |
| --- | --- |
| Before durable reservation | No provider call; same logical request may recover |
| After reservation, before dispatch | STARTED is conservatively ambiguous; reserve retained, no blind replay |
| Timeout, provider error or invalid response | Bounded safe error; STARTED/reserved exposure retained; no automatic retry |
| Provider success before ledger settlement | Ambiguous on recovery; no second provider request |
| Ledger success before step checkpoint | Replay the recorded bounded result; no second provider request |
| Concurrent same operation | One dispatch; competitors either replay success or receive AMBIGUOUS_OPERATION |
| Changed request under same identity | IDEMPOTENCY_CONFLICT before provider access |
| Edit/delete or lost recovery eligibility | No new dispatch/publication; late receipt cannot revive the record |
| Purged ledger followed by late receipt | Settlement rejected; revocation and reserved exposure preserved |

There is no provider-enforced idempotency/status reconciliation yet, and no exactly-once external-call claim. Four real Dapr worker terminations exercise reservation/dispatch/settlement/checkpoint boundaries with a deterministic fake provider. Bounded telemetry records operation references and status events, excluding query arguments and response content. Arguments are not copied into redundant operation request snapshots. Response bodies remain owner-bound ledger content and require controlled retention.

## Cancellation, retention and local worker permission

`PostgresResearchLifecycle` reconciles committed revocations through authorized `AgentRuntimePort.status/cancel`. Principals are reconstructed only from authenticated tracking admissions and checked against owner scope. It uses current Runtime revisions and stable revision-bound cancel keys. Concurrent checkpoints, denied status/cancel or outages leave durable revocation for a later pass; pagination prevents the first denied owner page from starving subsequent owners. It never writes a forged terminal Runtime status.

The existing application reconciler calls this bounded cancellation pass, while the existing retention housekeeper performs authorized research expiry. Expiry uses separate `:fence` and `:settle` immutable receipts: the first revokes expired work and preserves active dependencies, then authorized Runtime cancellation is attempted, then the second purges only terminal/missing dependencies. Repeating an operation returns its original receipt; use a new reference to retry a historical pending purge. Return values distinguish purged artifact count, active dependencies and `backup_status=UNVERIFIED`.

The standard local capability composition supplies this lifecycle on the existing worker. Local migration provisioning grants only EXECUTE on `purge_research_artifacts` to the existing `pii_app` worker, alongside its existing evidence purge grant; it never grants lifecycle role membership. A temporary test worker verifies denied execution before the narrow grant, successful controlled purge after it, denied direct artifact DELETE and absence of lifecycle role membership. This is tested provisioning code, not a deployment to the user's data or a production privilege grant.

Research artifact purge is complemented by existing `PostgresEvidenceLifecycle`, which removes eligible terminal Runtime operation bodies/working state using the shared revocation ledger. Tests verify both artifact and operation cleanup and denial of late refill. Canonical history is preserved. Metadata duration, backup/restore propagation, provider-side retention and a production deletion SLA remain policy gates. Logical invisibility and verified removal of these local bodies do not establish complete erasure.

The local test script now mounts the current checkout read-only and installs existing test dependencies, so tests cannot silently run stale source from the container image. It supplies no model/API credentials. Two host-owned process-control drills require CI's explicitly disposable PostgreSQL container/owned sidecar process; the ordinary local harness correctly skips them.

## Remaining before live reasoning and browser acceptance

1. Protected Platform review/approval, human dev merge, supported DEV deploy, and real signed workload allow/deny.
2. Authorized product research launch/read and immutable Runtime start command composition, with the future execution definition/version registration and tests. No actual Research Agent is registered now.
3. Exact Exa tool identity/request/response, pricing, request-loss semantics, URL/redirect/address/content safety and provider retention acceptance. The generic ledger is verified; a concrete live provider is not.
4. Required/attempted/met/unmet/unknown coverage and independent semantic fidelity design; approved research evaluation/UAT budget.
5. Production/backup retention decisions before production enablement; no production change is deployed.

The next increment should close the external DEV gate and implement the bounded provider/application seams with unpaid contract tests. Implement the adaptive LLM loop only in its separately authorized increment. Real semantic evaluation and the user's normal-browser research-to-briefing testing and explicit acceptance remain final milestone gates. Exact commits and verification runs are recorded in the delivery progress register.
