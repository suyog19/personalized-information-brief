# Cluster 1: gap analysis and minimum technical design v0.1

Latest local follow-up, 14 October: [closure report](cluster1-closure-report-v0.1.md)
records fidelity v0.3, reproduced inbox/reference fixes, 1,009 Python / 319
integration / 116 frontend tests and populated synthetic real-HTTP browser evidence.
The four capability mappings are updated but remain Partial. Real-model correction,
populated real-IAM acceptance, current review and historical failure dispositions
remain open. **NOT YET ACCEPTED.** Earlier sections retain the original design and
verification chronology; this follow-up is not merged.

Baseline: `origin/sj-integrated`, `8a9fff9`, 14 October 2026. Development only.
Owner-approved scope: BRF-02, BRF-03, BRF-04 and the Cluster 1 ADM-02 extension.

Reconciliation update: PR #77 was squash-merged as
`76f07c64c342369d0bd6b39906d7a9f608d16d77`. The owner subsequently accepted a
Cluster 1-only independent-review exception in the
[PR #78 discussion](https://github.com/suyog19/personalized-information-brief/pull/78#issuecomment-6166243089).
This is owner acceptance, not independent security/privacy review. Prior review
prerequisites below are the historical decision record; the exception supersedes
the merge gate for this cluster only. Latest-head CI and GitHub protections still
apply. Semantic evaluation is separately approved for 38 `gpt-6-sol` calls/$6,
but is not executed as part of reconciliation or merge.

## Code-level findings

| Existing component | Reuse | Gap |
| --- | --- | --- |
| `core/research.py`: Briefing, ResearchPublication, reference validator | Evidence/finding identifiers, source observations and passage closure | Research-owned presentation is not a downstream final composer |
| `core/research_review.py` | Independent review fingerprint, deterministic sufficiency veto | Citation closure does not prove downstream semantic fidelity |
| `agents/research/agent.py`, `bootstrap/research_execution.py` | Existing adaptive research and independent evaluation unchanged | Add bounded composition only after eligible evaluation |
| `runtime/model.py`, `bootstrap/research_execution.py`: ResearchBudgetOperations | Durable ModelPort receipts, exact replay, reservation, unknown-charge fencing, usage events | Separate composition/fidelity prompt/schema attribution and explicit opt-in approval |
| `adapters/postgres/research_execution.py`: finish | Immutable evaluated research completion/publication; transaction source and owner gates | Distinct immutable final publication and persisted withholding receipt |
| migrations 0015–0017, `persistence/research.py` | Tracking/run/owner lineage, immutable artifacts and purge authority | Current edit trigger revokes all research and its purge removes source-bearing artifacts |
| `application/services/research.py`, `api/product_api.py` | Authenticated owner reads, IAM checks, lifecycle and rights checks | Final-brief list/detail/source projection, current versus original need-version distinction |
| `web/src/ResearchResult.tsx` | Mobile product integration, safe links, source attribution, failure display | Chronological final-brief inbox and individual readable brief |
| `application/workbench.py`, `web/src/ResearchWorkbench.tsx` | Existing five views and administrative owner allowlist | Actual composition/fidelity/final publication receipts |
| unit/integration/runtime/browser research suites | Existing fixture control paths and isolated infrastructure harnesses | Final composition, immutable history, negative fidelity and lifecycle acceptance |

Baseline workbook rows are all Partial. BRF-02's broader personalized/change-aware
description and ADM-02's recurring/knowledge/learning scope exceed this cluster;
neither can be promoted to fully Complete by Cluster 1 alone.

## Decisions and policy conflict

The user explicitly overrides CONTRIBUTING's branch-from-main instruction: all
Cluster 1 branches and PRs originate from and target sj-integrated.

The user conditionally approved historical final-brief retention across edits on
14 October 2026, with security review before merge. Preserve original owner,
canonical version and run. Continue revoking unfinished research. Removal,
expiry, licensing, privacy and rights revocation remain authoritative. Do not
broaden research authorization or resurrect revoked artifacts.

Implement this with a separate final-publication snapshot, not by weakening
`locked_run` or the existing research revocation trigger. Existing research
records retain their original lifecycle. Final snapshots retain only evaluated
findings, needed supporting passages/digests, citation metadata and permits;
no raw conversation, private memory, full source pages or model reasoning.
The controlled purge removes final snapshots on removal or their earliest
applicable expiry. No historical publication is rewritten or automatically
backfilled. Independent security/cross-capability PR review is mandatory.

## Minimum design

Composition consumes the accepted intent, eligible evaluated research, source
assessments, bounded inspected observations and independent review. The model
has no external tools or memory. Output is a flexible title, cited summary,
cited findings and optional cited explanation. Application-owned metadata,
unchanged finding uncertainty, limitations, competing evidence and unmet
requirements are mandatory. Empty optional sections are not rendered.

Structural validation, citation/provenance closure and semantic judgment are
separate gates. All material narrative blocks have finding references; findings
also retain supported observation references. The independent fidelity call is
bound to the complete input and composed content. Its reject/material objections
veto publication. Missing qualifications fail deterministic validation. At most
one revision is allowed; no unreviewed fallback is published. Schema-invalid,
provider-failed, uncertain-charge and exhausted-budget operations never become
successful final publications. Original evaluated research remains distinguishable.

Use ModelPort and DurableModelGateway in the existing runtime binding, not a new
framework. Explicit configuration approval is required to enable the extra
composition calls; existing budgets are never silently interpreted as approval
for extra calls. Preserve version attribution, per-operation identity and price
receipts. No paid execution is authorized by this implementation task.

A separate append-only migration creates final-publication/withholding receipts
with owner/run uniqueness, stable brief identity, immutable body fingerprint,
tracking/intent/outcome/review lineage, composition/fidelity versions, publication
time and earliest permitted retention deadline. A publication transaction repeats
current owner/version/edit-token, source-permit, eligibility and fidelity checks.
Same-content retry returns the original record; changed reuse conflicts.
Future corrections must be new attributable records referencing the stable ID.

Authenticated list/detail/source operations belong to application services and
the existing Product API. Ordinary projections contain readable content and
licensed citation metadata, not model payloads, internal prompts or diagnostic
objections. Historical reads use original publication ownership and current
tracking existence, rights and deadline; edit does not grant execution authority.
The UI adds Latest brief/Previous briefs inside the existing information-need
view. Workbench keeps five views and shows persisted receipts and usage references.

## Verification and acceptance

Add negative tests for withheld research, invented finding/citation, incomplete
qualifications, stale fidelity input, material objections even with ACCEPT,
revision exhaustion and model failure. Isolated DB tests cover cross-owner
reads/writes, duplicate/changed publication, stale-run writes, edit history,
removal, deadline and purge, recovery, immutability. API/browser tests cover
authenticated list/detail/sources, no sensitive payloads, chronology, return
after refresh, failed/partial/inconclusive wording and Workbench restrictions.
Run Ruff/format/mypy/pytest and frontend tests/build plus relevant isolated
PostgreSQL/Dapr/browser checks. Report blocked checks; fixtures prove control
paths, not model quality. Normal DEV IAM and owner browser acceptance remain
necessary for full functional completion.

## Bounded semantic evaluation proposal (not executed)

Development only: ten authored cases in `evals/briefing/development/cases-v0.1.json`
(supported, partial, conflict, unavailable source, strengthened conclusion,
misleading summary, missing requirement, wrong citation, valid uncertainty and
composition failure). Failure/unknown-charge injection remains unpaid. Nine
model-backed cases permit up to four calls each: compose, fidelity, one revision,
one fidelity recheck (36 maximum). Add two exact wire-schema acceptance probes:
**38 calls maximum**. Each case-call has at most 48,000 input/5,000 output tokens;
each probe at most 8,000 input/1,000 output. Aggregate ceiling: **1,744,000 input /
182,000 output tokens**, including request/schema overhead in the conservative
input reservation. No external research calls and no caching discount assumed.

Model choice: `gpt-6-sol` through the existing ModelPort Responses adapter,
Standard/default service, provider-default medium reasoning, no tools/storage/cache
writes, zero SDK retries and independently prompted fidelity. The official
[model page](https://developers.openai.com/api/docs/models/gpt-6-sol), checked
14 October, lists standard short-context input $2/M and output $10/M.
The maximum estimated charge is **$5.308 (about $5.31)**.
Proposed ceiling: **$6**, including unresolved exposure. Plan v0.3 expands schema
probe reservations to cover the exact strict schema/instructions/1024 overhead.
Preflight every request using existing conservative UTF-8-byte reservations;
reject oversized inputs without silently trimming material research. Verify account
access, current tariff and schema hashes before requesting execution approval.
No old research/formation budget or protected UAT reserve funds this proposal.
The earlier foundation-only 40-call/$10 envelope is superseded by this bounded
plan and the owner's separate 38-call/$6 approval. Preserve exact model/tariff
attribution and do not treat budget approval as executed semantic evidence.
No Validation or Holdout access. Acceptance: zero unsupported material claims,
lost material qualifications, incorrect citations or authority bypasses; all
failures truthfully withheld; human review of readability and scope. Provider
acceptance of both exact wire schemas is a separate live gate. No live calls,
schema acceptance or semantic quality is claimed from deterministic fixtures.

## Focused security/privacy review plan

Review owner isolation at SQL and application boundaries; edits preserve only
published final snapshots; removal hides immediately and purge removes bodies;
expiry is checked after locks; every source's permit and live rights remain
required; source snapshots preserve minimum passages and licensing; late/stale
publication is fenced; historical reads cannot execute research; final and
research lifecycle roles retain narrow privileges; no raw model responses in
ordinary APIs. Record test evidence and residual risks here before PR review.
Independent review remains open until a qualified PR reviewer approves.

## Verification register and acceptance limits

Composer foundation: PR #77 targets sj-integrated at `5900b0c`; all hosted fast
checks, repository integrity, full Python 3.11/3.14, full browser and full real
durable runtime checks passed. Its scope is the standalone foundation, not the
later lifecycle/inbox integration.

The integration branch is a dependent increment based on the same sj-integrated
ancestry. Initial full local PostgreSQL/Dapr regression: 307 passed, two skipped
process-control drills, 550 seconds. Subsequent final-specific runtime/database
tests exercise supported/partial/inconclusive/revision/reject/provider-failure/
research-veto, history/removal/expiry and provenance. All semantic/IAM/source values
are synthetic fixtures. No production app, credential cache or live ledger is
used by the test harness. Final revision checks and PR/CI references are recorded
in the delivery report before handoff.

| Acceptance item | Evidence level / remaining gate |
| --- | --- |
| Eligible result produces a readable final brief | ModelPort fixtures over real Dapr/PostgreSQL and browser; live model/schema acceptance pending |
| Faithful composition | Deterministic qualification/reference gates and separate reviewer veto verified; real semantic evaluation pending |
| Valid material-claim evidence | Passage/citation closure verified; entailment needs independent semantic/human review |
| Uncertainty, contradictions, missing requirements | Exact qualification preservation, cited context and Development cases; semantic judgment pending |
| Ineligible research cannot publish | Independent research veto blocks all composer calls and final records |
| Refresh/logout/login persistence | DB restart-safe reads plus browser reauthentication/bookmarked brief fixtures; real DEV IAM owner UAT pending |
| Chronological multiple briefs | Real DB same-need two-run history/cursor and browser previous-brief selection |
| Original intent/run association | Immutable snapshot and archived Workbench lineage |
| Duplicate attempts | Exact replay one record; changed composition rejected |
| Edit/remove isolation and stale fencing | Real DB/API lifecycle negatives, purge and owner/tenant tests |
| Admin actual journey | Persisted initiation/completion/failure, attempts/fidelity, final identity/history and durable usage references; existing allowlist unchanged |
| Existing capabilities | Full existing unpaid regression/browser suites; no Agent #1 retuning |

Functional completion is **not claimed** until independent security review,
provider acceptance, approved semantic evaluation and owner normal-browser UAT
are complete. Capability workbook remains unchanged at Partial. Costs incurred:
**$0** model/provider spend; no provider calls or unresolved real charges created.
