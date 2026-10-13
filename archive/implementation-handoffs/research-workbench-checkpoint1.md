# Research Workbench checkpoint 1 — retained conversation and accepted intent

Recorded 2026-10-13 on draft PR #73. This is the read-only checkpoint of the
[Iteration 0 handoff](./integrated-research-workbench-iteration0.md), not a completed
Research Agent or user acceptance. Agent #1 semantics and prompts are unchanged.

## Implemented / missing / blocked inventory

| Area | Actual repository state | Checkpoint disposition |
| --- | --- | --- |
| Product API and React | Authenticated tracking CRUD, response commands, opaque URLs, ETags, derived saved presentations | Implemented: secondary owner Workbench in the existing app; ordinary Saved remains simple |
| Canonical state | Immutable owner/tenant-scoped `canonical_versions`; tracking stores accepted ref/version | Implemented: exact `get_version` read, scope/ref/version verification, edit-token fence; no latest-version substitution |
| User dialogue | `pii.evidence` contains original user text; answered `pii.interactions` links real clarification questions to response evidence | Implemented: bounded retained dialogue projection; exact persisted selected-choice response text; earlier retained edits are included |
| Historical fidelity | Clarification timestamps and complete historical choice controls are absent; unknown-age, expired, revoked or missing records cannot establish complete history | Missing: display is explicitly PARTIAL or UNAVAILABLE; omitted material is not reconstructed; no semantic changes or duplicate evidence store added |
| IAM and diagnostics | Platform DEV source currently admits `pii.context.read` and `pii.research.execute`; #757 is merged | Implemented: existing context-read IAM check plus independent server-configured DEV owner capability, exact resource ownership and post-read revocation check. Signed workload allow/deny and local activation not verified by this checkpoint |
| Research storage/Runtime | Research contracts, PostgreSQL admission/publication/lifecycle fences and generic durable model/tool operations exist | Missing: Product start/status/result routing, registered adaptive research execution, production provider adapters, persisted decision/evaluator projections |
| Research semantics/evaluation | Experimental #72 is separate; production researcher and independent source-claim evaluator are not wired | Missing: Workbench Activity, Result and Evaluation explicitly say Not researched yet; no seeded outcomes |
| Live testing | New integrated model/provider budget and user browser acceptance required by handoff | Blocked for paid dispatch: no integrated budget admitted; no paid calls made |

## Read contract and access

`GET /api/v1/capabilities` reports `research_workbench`; it does not admit a run.
`GET /api/v1/tracking/{id}/workbench` requires authenticated bearer identity and
the saved item's exact quoted `If-Match` ETag. Both responses use private/no-store.
Disabled or foreign/deleted items return a concealed 404; edits/supersession return
409. Reads neither start Runtime work nor generate presentations.

The process must have `PIB_DEPLOYMENT_ENVIRONMENT=DEV` and
`PIB_RESEARCH_WORKBENCH_DEV_OWNERS` containing comma-separated authenticated user
IDs, not emails or IDs supplied in a request. Absence disables diagnostics. Only
null-tenant configured owners are admitted; tenant isolation remains intact. The
existing `pii.context.read` eligibility action governs retained conversation reads;
this is not a research execution grant. Each real research start will still need
independent `pii.research.execute`, exact owner/version admission, rights and spend
checks. No external IAM action, grant or deployment is changed here.

The dialogue projection reads only original user expressions and the stored public
question field linked to an answered interaction. It never reads model operation
payloads, private reasoning, context-candidate bodies or credentials. It applies
the existing technical privacy guard, retention/revocation filters, a 200 user-turn
limit, a 32 KiB per-turn limit, and the accepted run's timestamp upper bound. Equal
user timestamps are explicitly marked as having unknown relative order. Question
times are unavailable, rather than inferred from answer times. Canonical JSON is
the accepted domain object, not working state or raw infrastructure rows.

## Verification

- Python units: 639 passed; Ruff lint/format and mypy passed.
- Existing isolated PostgreSQL/Dapr harness: 154 passed, including real tracking
  create/clarification/acceptance, retained revisions, stale ETags, foreign reads,
  deletion and evidence-expiry filtering. These are deterministic provider fixtures,
  not semantic-quality evidence.
- Final focused `scripts/test-local-dev.ps1 -Workbench`: 10 passed after the final
  retention, privacy and authorization changes.
- Web build and 45 component tests passed. Full Playwright suite: 14 passed,
  1 environment-gated local-consent test skipped. Workbench browser fixtures cover
  360/768/1440 px, keyboard focus/navigation, original utterance display, canonical
  JSON wrapping, empty research views and refresh/reauthentication. Screenshots
  inspected; browser tests are deterministic fixtures, not manual acceptance.
- The test harness now tolerates the expected initial sidecar connection refusal
  in Windows PowerShell; failures after readiness still fail the run. `-Workbench`
  selects focused real PostgreSQL/Dapr boundary checks.

General failure class addressed: **diagnostics substituting inferred dialogue,
derived presentation or a newer canonical version for the actual accepted evidence,
or exposing stale/private material through a client-only diagnostic gate**.

The next coherent increment remains real authorized research routing, shared
Runtime execution and durable decision/evidence/evaluation projections. Production
provider rights/retention and signed real workload checks remain necessary before
live dispatch. Integrated live research budget and explicit user browser acceptance
remain open; no milestone-complete claim is made.
