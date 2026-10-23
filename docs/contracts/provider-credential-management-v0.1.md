# Provider Credential Management v0.1 — implementation review contract

Owner scope: 23 October 2026, including the Provider Administration UI refinement.
Extends the accepted [Provider Administration v0.1](provider-administration-v0.1.md)
with encrypted local DEV credentials, whole-dollar new budget inputs and atomic
configuration patches. This version is submitted for owner implementation review;
actual DEV functional acceptance is pending. No canonical semantics, Agent/Runtime
ownership, ADMIN role or financial authorization changes are introduced.

Normative implementation decisions, API request/response shapes, error behavior,
durability and admitted-attempt boundaries are specified in
[Provider Credential Management architecture](../architecture/provider-credential-management-v0.1.md).
The contract version is `provider-credential-management-v0.1`; encrypted envelope
version is 1 and associated-data namespaces end in `v1`.

Mandatory boundaries: saved credentials are internal execution-only; metadata-only
ADMIN responses/audits; seven providers only; no automatic provider validity calls;
no environment fallback under encrypted mode; no secret authority over enablement,
model selection, tariffs, rights, spending or independent publication. Batch settings
are atomic in PostgreSQL; page-wide configuration/credential saves explicitly are
not atomic across stores. Unconfirmed outcomes must remain distinguishable from
confirmed successes and never cause blind secret replay.

The UI has two sections and one Save Changes action. Pending credentials remain
memory-only and clear upon submission/cancel/discard/session exit. Existing zero
budget is preserved; fractional/negative new submissions are rejected rather than
rounded. Legacy fractional values omitted from a patch remain unchanged.

Security review and isolated deterministic evidence support engineering review;
they do not grant paid calls, hosted CI, deployment, merge or functional acceptance.
