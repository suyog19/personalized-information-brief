# E2E resilience closure and owner manual acceptance — 26 October 2026

Implementation closure for [the original engineering report](e2e-resilience-20261026.md),
under existing QE [#102](https://github.com/suyog19/personalized-information-brief/issues/102),
[#104](https://github.com/suyog19/personalized-information-brief/issues/104) and Project #4.
All 11 NFRs remain PROPOSED / NOT_RUN for formal acceptance. No owner functional
acceptance, real-model quality or production readiness is claimed.

## Reviewed implementation

Base `58b09f1b5658c19df47fb88d3a8f5064df6dea6e`, branch
`fix/e2e-boundary-resilience`. The [closure source manifest](e2e-resilience-closure-20261026-source.json)
records final code/test hashes; source commits and deployed OCI revision are
recorded in the operational closure below after the local installation update.

[Independent review](e2e-resilience-closure-20261026-independent-review.md) used a
separate Codex reviewer. Its Major finding showed that the earlier all-ASCII
whitespace comparison could accept changed code indentation. The final v0.2
comparison only normalizes CRLF to LF and caps three-or-more LF at two LF. It
preserves horizontal whitespace, indentation, and single/paragraph boundaries.
The retained quote had SPACE + 13 LF where its source had SPACE + 17 LF.
Original source, quote, digests and provenance are preserved.

Layout membership is not semantic equivalence. Literal/structured data can have
meaningful blank-line counts. The new opt-in `quote-layout-v0.2` reviewer supplement
requires checking originals and retaining material unsupported-evidence vetoes;
legacy instructions are unchanged. Request-capture and literal-data veto tests
verify that boundary, not real-model detection quality.

The Minor finding concerned a correction-started event emitted before feedback
size admission. Overflow now emits requested/declined without a misleading started
event or correction dispatch. Its new regression checks that exact sequence.

Final independent disposition: **no remaining Critical/Major or blocking
documentation findings**. This is engineering review, separate from the five
human review lanes and owner semantic/browser acceptance.

The single Attention correction remains bound to unchanged admitted context,
current rights/authorization, existing Runtime reservations, and a fresh complete
independent review. Failed/unreviewed correction cannot publish. Composer-date,
optional title and application-allocated World authority fixes remain unchanged.
No Agent #1 semantics, canonical authority, framework, migration, privacy rule or
historical financial record changed.

## Final deterministic verification

| Check | Actual outcome |
| --- | --- |
| Independent review's eight-module focused set | 162 PASS |
| Final affected unit set: Attention correction, quote, Research reviewer/agent/wire, capability admission, product, three earlier fixes, frozen-study admission and bounded correction | 285 PASS, 0 FAIL/SKIP |
| Native Dapr/PostgreSQL final-brief workflow: Attention modes, partial, inconclusive, research veto | 10 PASS, 9 deselected |
| PostgreSQL Attention, final briefs and bounded correction resources | 48 PASS |
| All 67 exact selectors previously skipped on Windows | 67 PASS, 0 SKIP on isolated root Linux with ACL support |
| ResearchResult frontend unit module | 46 PASS |
| Chrome research browser cases, including 360/1440px and downstream rejection wording | 3 PASS |
| TypeScript/Vite build; Ruff check/format; Linux-target mypy | PASS; mypy 278 source files |

The prior 3,027-PASS full Windows suite and 162-PASS frontend suite remain retained
baseline evidence; only affected sets were rerun after the independent findings.
No unnecessary complete-suite or hosted-CI repetition was performed. The original
Attention review is unavailable; the six-finding/two-shared-performance-caveat
fixture is explicitly constructed from the owner's description, not an exact replay.

The native cases cover the complete Research → independent Review → World/Attention
→ bounded correction/re-review → Composer/Fidelity → durable publication → inbox
path, persistent veto, explicit remaining-resource refusal, and no-change versus
insufficient evidence. All five historical failure classes have current regressions.

Windows skip reasons were expected platform prerequisites: encrypted backend (16),
Linux filesystem contracts (23), root UID/GID switching (7), native Bash/Foundation
partition gate (16), ACL lifecycle (1), and four POSIX permission/race cases (4).
Their exact selectors were extracted from the original JUnit receipt and executed
without networking in a disposable Linux container. These are not hidden failures.

Receipts remain private in `local-dev-private/resilience-closure-20261026/`:
`focused-unit.xml`, `linux-skips.xml`, `native.xml`, `integration.xml`, and frontend,
browser, build and IAM logs. No private user record, credential or raw research
export is added to Git. The native source snapshot is immutable during execution.

## Existing DEV and financial preparation

Target only the existing project `pib-dev-eb623b6bf9eb`, database `pii_dev`, at
`C:/Users/ADMIN/repositories/pib-dev-main-fresh-20261024`. Preserve its PostgreSQL,
provider credential/key, scheduler and other existing volumes. No migrations are
needed. Runtime/web image updates use a separate explicit deployment override;
original launcher/private configuration files remain intact for rollback.

Preflight found zero active Runtime executions and zero undelivered outbox entries.
Recurring monitoring remains OFF. OpenAI (`gpt-6-sol`) and Exa remain enabled and
their encrypted credential metadata is configured. No provider request or external
credential probe was made. The developer refreshed SSO through `platform-dev-sso`,
the actual source of the `pii-dev-workload` assumed role. Fresh signed Platform IAM
checks for the existing saved-item owner allowed context read and research execute;
no principal/session or credentials were fabricated.

The previous active programme expired at 09:40:01 IST on 26 October. It had
USD 8.094324 unspent/unreserved. The owner authorized that unused funding for today.
The first whole manual experiment stays within USD 3:

| Authority | Remaining/allocated maximum |
| --- | ---: |
| Existing unchanged Agent #1 formation ledger | USD 0.895770 |
| New research successor, aggregate and per run | USD 2.104230 |
| Whole experiment total | USD 3.000000 |
| Source research authority left unallocated | USD 5.990094 |

Successor identity: `research-e2e-resilience-manual-20261026-01`, approval reference
`owner-chat-20261026-unused-budget-today-manual-total-usd3`, expiry
**26 October 2026 23:59:59 IST** (`18:29:59Z`). This carries existing unused
authority; it adds no money and rewrites no immutable programme. Existing discovery
rights already remain valid through 27 October; no grant/retention extension is
required. Other limits remain 20 model calls, 500,000 total tokens, 20,000 output,
12 tools, 30 steps, 300-second operation timeout and one attempt per operation.
Future request-size reservations remain conditional; a smaller financial ceiling
can legitimately refuse work and must not be widened automatically.

Historical unsettled reservations **USD 0.155866** and **USD 0.368622** remain in
their original programmes and audit trail. They are neither settled/released nor
transferred as new funding. The old programme/configuration and formation ledger
are preserved. Private before/after receipts verify historical financial rows.

## Owner manual test guide

**A. URL:** open **http://127.0.0.1:5174**. API health is
http://127.0.0.1:8124/healthz. Use the existing Platform DEV email/OTP account that
owns the saved intent; do not use synthetic credentials.

**B. Test identity and retained intent:** preserve the existing saved item/history.
Its failed predecessor's per-run source permits expired this morning. The accepted
[settled-retest ADR](../../architecture/adr-explicit-settled-research-retest-v1.md)
requires current retained-source rights for that unchanged `rerun_of`; funding
renewal does not renew old permits. Create a **fresh saved need** using the normal
UI (or make a genuine revision through Agent #1). A no-op save is not a new version.
Codex does not manufacture an edit, submit a need, or launch research.

**C. Actions:** sign in, use the following list / **Follow something else**, enter
your real information need and complete any clarification until Saved. Formation
uses the existing remaining allowance above. Choose **Research now once**. Observe
progress; use **View research details** to inspect stages. Do not start a second
research run or retry on a failure. Remain within this one experiment and stop if
the allowance is refused.

**D. Expected outcome:** when evidence establishes relevant developments, look for
an independently reviewed brief in the inbox explaining what was found, what is
actually new, why it matters to your need, qualifications and source citations.
A sufficiently investigated no-change result or genuine insufficiency is valid
only when explicitly explained. Technical or review failure must not appear as
absence of news. Correction need not occur if the original proposal passes; record
that live mechanism as NOT_EXERCISED rather than manufacturing an objection.

**E. Acceptance checks:** review research and independent assessment; any Attention
correction and fresh review; Composer/Fidelity; durable final publication; history
and inbox retrieval after reload; relevance and qualification fidelity; actual fees,
remaining authority and unresolved/reserved exposure. Confirm no duplicate charge
or publication. Old rights-expired material remains inaccessible under its original
rules rather than being silently reauthorized. Only the owner declares acceptance.

**F. If it fails:** retain the exact `res_…` run ID, tracking ID and canonical version,
last completed/stopped stage, reviewer verdict/material categories, correction
requested/started/completed/declined events and reason, operation references,
calls/tokens/actual and reserved cost, programme identity, and authoritative Runtime
error code/category. Use the existing research workbench/authorized diagnostics;
never paste bearer tokens, OTPs or raw restricted evidence into reports. Preserve
the original failure and stop before any new paid attempt.

## Operational closure

Deployment results, exact implementation/image revisions, service health and
post-update financial preservation will be appended after the reviewed local
commit is installed. Until that record exists, this file is preparation evidence,
not a declaration that DEV is ready or that the owner has accepted it.
