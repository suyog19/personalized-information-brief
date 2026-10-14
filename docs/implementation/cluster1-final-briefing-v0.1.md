# Cluster 1: gap analysis and minimum technical design v0.1

Baseline: `origin/sj-integrated`, `8a9fff9`, 14 October 2026. Development only.
Owner-approved scope: BRF-02, BRF-03, BRF-04 and the Cluster 1 ADM-02 extension.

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

Development only: ten cases (supported, partial, conflict, unavailable source,
strengthened conclusion, misleading summary, missing requirement, wrong citation,
valid uncertainty and composition failure). Up to four calls per case: compose,
fidelity, one revision, one fidelity recheck; maximum 40 calls. Maximum 48,000
input and 5,000 output tokens per call; aggregate 1,920,000 input/200,000 output.
Use the deployment-approved research model through ModelPort, independently
prompted fidelity. Exact model/prices and estimated cost must be recorded from
the approved tariff before requesting authorization; no price is guessed here.
Proposed spend ceiling: $10; lower actual model/tariff-derived ceiling prevails.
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
