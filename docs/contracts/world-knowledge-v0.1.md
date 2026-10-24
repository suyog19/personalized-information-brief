# World Knowledge capability v0.1

### Installation availability (Epic #117, owner-authorized 24 October 2026)

`enable_world_knowledge` defaults OFF. ON permits supported eligible updates,
retrieval and research context without the redundant world feature approval.
OFF prevents new use/updates; retained revisions and historical source/owner
validation remain governed by their original permissions. No rebuild on ON.
Source eligibility, independent review, provenance, retention and programme funding
are unchanged. Runtime envelope identities remain stable; new component versions
are pinned in immutable research admission metadata. See the
[engineering continuation](../implementation/epic117-remaining-admin-controls.md).

### No-update and reusable reconciliation: review v0.7 (16 October 2026)

[The no-update clarification](world-no-update-semantics-v0.1.md) separates repeated
facts from materially missing reusable relationships. It requires no Signal revision
merely for repetition or audit acknowledgment. New independent review policy v0.7
uses v0.6 output fields; migration 0026 preserves earlier guards and data.

### Historical duplicate acknowledgment: review v0.6 (16 October 2026)

The [v0.6 continuity correction](signal-continuity-review-v0.6.md) separates exact
retained duplicate relationships from primary original-Signal continuation.
`ACKNOWLEDGED_DUPLICATE` plus `historical_duplicates` can support justified
continuity; new `DUPLICATE`, `UNRESOLVED` and independent material objections still
veto publication. Both identities, revisions, Event links and source lineage remain.
New admissions pin v0.6; historical v0.5 schemas, fingerprints and reviews remain
intact. Append-only migration 0025 admits v0.6. Unpaid checks establish representation
and controls only; provider/semantic acceptance remains pending. The v0.5 section
below describes the retained earlier contract, including its corrected limitation.


### Continuity context and review v0.5 (15 October 2026)

World continuity capability v0.1 assembles authorized candidates at research admission,
independently of optional agent retrieval. It uses up to three admitted Cluster 2 historical
runs to prioritize exact known Signal/Event identities and Event-to-Signal endpoints, then
supplements them with conservative lexical Signal discovery from the accepted goal (500
characters maximum). Selection uses existing owner, per-resource rights and retention checks.
It does not infer semantic identity. Both researcher and reviewer receive the same cumulative
exact revisions, bounded by the existing 12-record/50 KB limit; no candidate is silently evicted.
Each of two selections retains the 64-candidate/256-source-check limits, within a 60-second
assembly deadline. Inaccessible exact predecessors, exhaustion and inconsistent snapshots fail
closed. Lexical discovery does not prove global absence; adaptive additional retrieval remains.

Independent review v0.5 adds required `continuity_checks`: justified comparisons of every exact
Signal candidate against every proposed Signal, including distinctness and non-creation.
Comparisons group proposed refs by judgment (at most 24 concise entries), allowing continuation
and a genuinely distinct Signal in the same batch without conflating their judgments.
DUPLICATE/UNRESOLVED withholds the entire outcome regardless of verdict; missing/foreign coverage
is invalid. CONTINUES preserves the exact Signal identity. Semantic judgments remain independent;
neither narrative similarity nor shared terms deterministically authorizes a merge or promotion.
The new response schema requires provider acceptance; old response schemas/reviews remain intact.

An owner-scoped generation receipt binds selection to World commitment under the existing owner
lock. Concurrent World writes cause an atomic conflict with the existing publication fence,
including when the proposed new identity itself has no revision conflict. Replay preserves the
original outcome. Migration 0024 adds the receipt counter, selection index and v0.5 database guard;
it also records 0023's omitted migration marker without changing the historical migration file.
No IAM, retention, CanonicalIntent, Runtime orchestration or financial policy changes are made.
Fixture checks establish controls only; real-model continuity remains unaccepted after the
preserved duplicate-Signal evaluation failure.

### Independent omission review v0.4 (15 October 2026)

The trusted admitted World capability selects review v0.4 even when the researcher
proposes no updates. Review assesses material omissions of evidence-justified
Signals/developments against the accepted need, alongside existing fidelity checks.
Non-creation remains appropriate for one-off facts, repetition or inadequate support.
The review fingerprint binds this capability; Runtime-pinned v0.4 cannot accept an
older review. No additional model stage or forced promotion is introduced.
Legacy reviews remain readable and replayable under their original versions.
Append-only migration 0023 admits v0.4 alongside v0.3 at the existing database guard;
0022, immutable evidence, rights, revision and publication checks are unchanged.
The provider response schema is unchanged. Unpaid fixtures verify routing and veto,
not real-model recognition or functional acceptance.

### Model synthesis boundary v0.1 (15 October 2026)

World-enabled synthesis uses provider output `research-world-synthesis-v0.1`:
proposed updates plus the ordinary research outcome, briefing and assessments.
Trusted consulted revisions remain model input, never model-authored output.
The application attaches the complete bounded exact context to the existing
`WorldProposal` before validation and independent review. Null or empty updates
cannot erase consulted knowledge; output-supplied context is invalid. Existing
context authorization, version/evidence checks, fingerprints and publication
vetoes remain mandatory. Legacy non-World synthesis and persisted contracts are
unchanged. This wire version prevents redundant snapshot echo; the provider accepted it in
both subsequent A:2/A:4 investigations. The material A:4 semantic rejection remains.
World-only synthesis prompt/capability v0.2 requires material comparative conclusions
as exact assessed findings with explicit authorized historical attribution. Findings,
World narratives and briefing must preserve the same qualified meaning; missing
support requires an honest limitation, not fabricated evidence. It also clarifies
when an evidenced continuing situation warrants a Signal and a development an Event.
Persisted/output schemas and independent review criteria are unchanged; the new
prompt has unpaid control-path verification only, not semantic acceptance.

Implementation candidate for Cluster 3. Governing invariants and the accepted
CanonicalIntent, Research, Runtime, history and final-publication authorities remain
unchanged. See [decision](../architecture/adr-world-knowledge-v0.1.md).

`WorldUpdate` is a selective, narrative-first interpretation proposal, with stable
identity, expected revision, kind, current understanding, uncertainty, applicability,
reason, evolution, lifecycle state, temporal qualification, current evidence refs,
exact-version links and a revalidation deadline. Kind distinguishes knowledge,
entity identity, relationship, situation, development and change assessment. Aliases
are identity metadata, not automatic merge instructions. No atomic claim ontology,
required Signal for every finding, or personalized relevance score is introduced.

`WorldTime` separates effective intervals, planned time, source publication and source
correction. UNKNOWN retains uncertainty; PLANNED/CANCELLED cannot claim effective
intervals. Observed and recorded times belong to `WorldRevision`. Dates can remain
unknown with explicit narrative qualification. Date precision is not manufactured.

New identities are selected from opaque application-allocated slots. Semantic names
remain only in source-governed narrative/alias fields, never permanent replay barriers.

`WorldLink` distinguishes evidenced relationships and hypotheses, with exact target
identity/version and rationale. An EVENT has an evidenced PART_OF link to a SIGNAL.
Support, contradiction, qualification, contextual relationship, supersession,
identity equivalence/distinction and investigation hypotheses remain distinct.
Identity corrections revise relationships; they do not merge or delete records.

`WorldProposal` contains at most 12 updates and 12 exact retrieved revisions. An empty
update batch can bind consumed context for review without promoting any finding.
`ResearchPublication.world_knowledge` is optional and excluded from legacy serialized
artifacts when absent. Research Agent v0.5, prompt v0.5, decision schema v0.4 and
publication schema v0.2 implement the extension. Old artifacts remain readable;
neither legacy hashes nor accepted intent meaning are rewritten.

Research can choose `retrieve_knowledge` with a `WorldQuery` (text, identity, related
record, kind, effective/recorded time, history, freshness and limit). It is a local,
zero-cost `OWNER` tool on the existing durable operation ledger. `ToolRequest.OWNER`
adds a local data-boundary label; it grants no IAM rights and is not accepted by the
public source fetcher. The shared Runtime continues to enforce operations and cost,
and never interprets knowledge or continuity. Consumed context is untrusted derived
understanding, separate from current inspected evidence and Cluster 2 history.

Retrieval capability v0.3 retains v0.2 lexical semantics and treats text as a bounded lexical search, ranking overlapping
terms before recency. Additional investigatory words need not occur in every matching
record. PostgreSQL quotes normalized lexemes before building its disjunction; input
cannot supply query operators. Exact identity, type, relationship, time, owner and
rights filters remain conjunctive. Retrieved matches are candidates for semantic
inspection, not a conclusion of identity or relevance. Empty text permits bounded
filtered browsing; nonempty text with no searchable lexemes returns no match.

The application checks authenticated owner/tenant, `pii.context.read` on every
contributing tracking resource, exact retained source versions, source permits and
current rights configuration before release and again before model/tool dispatch,
replay and publication. Records are owner-bound even with PUBLIC citations. Reuse
across authorized needs/products for that owner is supported. Public/global and
organization membership-based reuse are not inferred or granted. Existing PUBLIC
source ingestion rejects organization-private observations. WLD-09's broader sharing
workflow is deferred pending a separate policy decision.

New updates require current inspected evidence refs. The independent Research
Reviewer uses separately versioned v0.3 knowledge criteria, seeing both prior
revisions and proposed updates; the complete envelope is fingerprint-bound. Material
semantic objections veto the whole proposal. Legacy no-knowledge review v0.2 keeps
its original instructions. Model schema/reference validity proves no entailment,
deduplication accuracy, correct identity or temporal quality.

Research completion and a non-withheld knowledge batch commit in one transaction.
The owner-scoped advisory lock and immutable version identities fence concurrent
updates. All expected revisions are checked before any insertion. One conflict
records CONFLICT and commits no knowledge updates. World publication capability v0.2
preserves the exact evaluated research and independently judged composition attempt,
but withholds application research publication and the final brief unless the World
batch is COMMITTED. Independent research acceptance is not a successful knowledge
commit or permission to publish a conflicted interpretation. The ordinary product
retains a truthful reconciliation-required explanation; it does not silently fulfill
or cancel an accepted communication obligation. A later authorized investigation
must reconcile against the actual latest revision. Identical completion replay
returns the original outcome; changed replay conflicts. Immutable, content-free
version barriers remain after permitted content cleanup to prevent resurrection.

`WorldRevision` preserves the complete permitted interpretation, source locators,
observation times, origin/rights refs, attribution, review identity and flattened
source-run lineage. No source excerpts, embeddings or private reasoning are copied
into the knowledge store. Current retrieval selects the latest recorded revision;
withdrawal cannot silently expose an older revision as current. Historical queries
return only permitted revisions. Freshness filtering excludes aged, disputed,
invalid and superseded records; stale records may guide explicit source revalidation.

Knowledge lifetime cannot exceed any contributing run, source permit, programme or
consumed-context deadline. Consumption creates immutable provenance dependencies
before retaining context in Runtime. Reads and operations fail closed on expiry or
revocation. Committed source revocation propagates to consuming research and dependent
final snapshots. The existing privileged lifecycle worker purges knowledge narratives,
dependent research/Runtime copies and revoked final copies using append-only migration
0022. No financial ledger or unresolved reservation is removed. This does not establish
backup erasure or automatic external-provider rights notification delivery.

The existing research API adds `developments` and `knowledge_commit`; owner-authorized
Workbench diagnostics additionally include `knowledge_proposal` with exact prior
context, links and evidence lineage. The product displays ordinary change descriptions,
previous and historically recorded understanding, uncertainty, applicability, time and
sources. A committed investigation's projection is historical, not a fresh query of
current authoritative knowledge. A conflict exposes no ordinary rejected narrative;
owner-authorized diagnostics label it uncommitted, with no `current` value. The API,
publication markers, final-brief reads (including earlier conflicted snapshots), and
UI all enforce the failed-commit distinction. Revoked reads clear the new
fields with the existing source-bearing projections.

The final composer receives qualified change context while current citations and
approved findings remain authoritative. World-aware composition uses prompt v0.2 and
independent brief fidelity v0.4, retaining the existing output content schema and vetoes.
Material uncertainty, temporal qualification and applicability remain required. Legacy
no-knowledge composition/fidelity versions are unchanged. Knowledge revisions never
rewrite a historical published briefing, and no-change never suppresses an accepted
every-occurrence communication requirement.


### Bounded retrieval and consulted context (review remediation)

The effective query limit (at most 12) applies after per-resource IAM and source-rights
selection. One deterministic ranked SQL snapshot supplies at most 65 candidates:
at most 64 are examined, with the last used only as a private exhaustion sentinel.
Selection, including selected-result revalidation, permits at most 256 contributing
source checks and 30 seconds. Explicit access/lifecycle denial skips a candidate;
configuration, authorization-service and persistence failures fail closed. If fewer
eligible results are found while further candidates remain beyond the bound, fail
with a content-free resource-limit error; do not return a misleading partial/empty
answer. Candidate identities, ranking, denial counts and existence are never returned.
This conservative horizon may stop an investigation; it does not search indefinitely.

Consulted-context capability v0.2 retains a cumulative first-seen ordered set of exact
(identity, revision) snapshots in durable Runtime working state. Repeated identical
retrievals deduplicate; different revisions remain distinct; a changed snapshot for
the same exact version fails closed. An empty later lookup cannot erase prior context.
The total is bounded to 12 revisions and 50,000 UTF-8 bytes of serialized revision
content. Exceeding either bound stops the investigation before further semantic work;
no silent eviction, summarization, or automatic extra model call is authorized.

All retained context and its flattened source dependencies retain authorization,
rights, temporal/retention and replay checks. The independent review fingerprint
covers the complete cumulative proposal context. Completion additionally compares
that context to trusted Runtime state: matching a forged shortened review envelope
cannot promote an interpretation based on omitted consulted knowledge. Legacy state
without a context checkpoint remains compatible; new capability versions identify
the stronger checkpoint requirement. Narrative/output JSON schemas remain v0.1;
these changes version retrieval, context and publication enforcement independently.

Provider acceptance of changed schemas, real-model longitudinal quality, five-lane
cross-boundary review and owner functional acceptance remain distinct pending gates.
