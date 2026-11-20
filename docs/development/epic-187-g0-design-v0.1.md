# Epic #187 G0: Controlled Evidence & Evaluation Foundation

**Status: G0 accepted in principle by owner; minimal implementation authorized with
the refinements below. Pilot/semantic acceptance remains pending.**
Recorded 15 November 2026. Investigation baseline: `main`
`b9f584aea5aa5c21a1a30d6c772ffc5308e59dec`, independently confirmed against
GitHub's `main` branch. Feature branch: `docs/epic-187-g0-design`.
[Epic #187](https://github.com/suyog19/personalized-information-brief/issues/187)
was read in full, including the 15 November source-selector/release clarification;
its observed update was `2026-11-15T06:12:32Z`, with no comments at investigation.

This document records code inspection and a proposed minimum design. It creates
no source collection, account, skill, CLI, adapter, migration, configuration or
running service. No model/search/source-provider calls, deployment, DEV operations,
Validation/Holdout inspection or semantic evaluation were performed. GitHub reads
and local source inspection are the investigation evidence. Review method is
author self-challenge against the epic and contracts, **not independent review**.

## Owner-directed operational refinement, 15 November 2026

The owner accepted G0 in principle and authorized the minimal local implementation,
with these refinements superseding manual operational steps proposed below:

- Clean Academic Demo startup automatically installs the exact preapproved authored
  synthetic pilot and invokes existing empty-baseline enrollment followed by staged
  source-policy activation through the independent witness. There is no user policy,
  grant, configuration or authorization ceremony. Retained startup verifies; it does
  not repair, regrant, refill or replace prior installations.
- The eventual curation areas are AI-Assisted Software Engineering; Programming
  Languages & Runtime Evolution; and International Cricket. They are curator data,
  never routing categories. The first pilot uses three explicitly fictional Cedar
  runtime documents in Programming Languages & Runtime Evolution. No external source
  acquisition or third-party licensing claim is involved.
- Research source is the only new UI input. Ordinary Research again uses an internal
  predecessor-bound command; no extra request-ID input/storage or release UI is needed.
  Demo admission and launch commit atomically in the existing PostgreSQL transaction.
- Existing Task Privacy screening and independent Research/Fidelity vetoes remain.
  Paid calls, running pib-dev changes, hosted deployment/CI and external source
  acquisition remain unauthorized. A clean-install API/DB/Dapr witness plus switching
  without manual policy operations is required before acceptance.

The remainder preserves the original G0 proposal and its investigation attribution;
implementation deviations and actual evidence are recorded separately in
[the pilot report](../implementation/epic-187-snapshot-pilot-v0.1.md).

## 1. Recommendation and pilot boundary

Add a small filesystem library, a Python 3.11 curator CLI with a repository-owned
Codex skill, and two offline capabilities inside the existing application:
`SnapshotSearchAdapter` and `SnapshotInspector`. Reuse PIB's discovery/inspection
envelopes, source-policy service/witness, Research Agent, ModelPort, Runtime,
PostgreSQL evidence, independent Research review, Composer and Fidelity.

The existing local Academic Demo Research panel gets exactly one new input:
**Research source: Live Internet (default) / Snapshot Library**. It remains an
execution choice, separate from CanonicalIntent. Users enter ordinary language;
there is no topic, source-version, release, round or profile selector, and no
automatic evidence advancement. Display the admitted mode/release on each run.
Live mode describes actual configured tools, including unavailable discovery.

Start with one owner-agreed technical topic, 3–5 eligible documents/versions, two
synthetic ordinary PIB accounts, and one frozen release. Search all documents in
that release. Most comparisons keep it fixed. A developer may deliberately
activate a second immutable release before a later new run. Neither release
selection nor a change in prose establishes meaningful change or benefit.
World/Attention/recurring/feedback capability defaults remain as they are; this
epic supplies experimental controls for later capability work.

No vector store, embeddings, extra LLM, topic router, new agent, workflow engine,
web server for snapshots, database for the library, or additional rights store
is needed. Real models remain separately funded and authorized. Source mode,
authentication mode and model-provider simulation are independent dimensions;
`--providers simulated` must continue reporting unavailable AI execution.

## 2. Governing boundaries

Read [AGENTS.md](../../AGENTS.md), [CONTRIBUTING](../../CONTRIBUTING.md),
[current architecture](../architecture/current-working-system.md),
[core invariants](../architecture/core-invariants.md),
[canonical intent semantics](../contracts/canonical-intent-semantics-v0.1.md),
[Agent #1 contract](../contracts/intent-formation-agent-v0.1.md),
[application orchestration](../architecture/application-orchestration-product-boundary-v0.1.md),
[Runtime capability contract](../architecture/pii-agent-runtime-capability-contract-v0.1.md)
and [accepted Dapr ADR](../architecture/adr-pii-agent-runtime-framework-selection-v1.md).
Models continue interpreting meaning and selecting semantic actions; application
services own admission/commitment and Runtime owns durable execution.

The relevant constraints also include [discovery/reuse](../contracts/research-discovery-reuse-v0.1.md),
[source-policy lifecycle](../contracts/source-policy-lifecycle-v0.1.md),
[Task Privacy](../contracts/task-privacy-v0.2.md),
[research sufficiency](../contracts/research-sufficiency-v0.1.md),
[final briefing](../contracts/final-briefing-v0.1.md),
[Academic Demo Mode](../architecture/academic-demo-mode-v0.1.md),
[teammate setup](teammate-demo-setup.md) and the
[QA standard](capability-development-qa-standard.md).
This proposal does not amend any accepted contract. The narrowly proposed
admission and replay semantics below require review before implementation.

## 3. Existing source-to-brief path and reuse findings

Paths below refer to the pinned baseline; named functions are inspection anchors.

| Stage / current implementation | Reuse and gap |
| --- | --- |
| `web/src/App.tsx`, `ResearchResult.tsx`, `research-api.ts` | Combined demo UI already distinguishes academic login and provider simulation. Research POST sends `{}` or `rerun_of`, with ETag, polling and historical display. Add one demo-only selector and attribution here, not a new evaluation screen or independent Consumer/Admin feature. |
| `src/pib/api/product_api.py`, Research route | Strictly accepts current request shapes; execution readiness checks provider configuration. A demo extension needs explicit ingress validation and server eligibility, not just a Vite flag. Ordinary routes must reject snapshot/unknown fields. |
| `src/pib/application/services/research.py`, `start`, `research_start_fingerprint` | Owner, saved canonical version, edit token, availability, funding and explicit rerun checks precede immutable admission. Ordinary repeated starts return the prior run; current reruns are eligibility/version-recovery oriented. A distinct controlled new-run command is needed for release/mode and repeated comparisons. |
| `ResearchLaunch` in `persistence/research_execution.py`; `PostgresResearchSessions.admit` in `adapters/postgres/research_execution.py` | Full launch JSON is fingerprinted and retained alongside `ResearchAdmission`, with changed-command conflicts. Extend the application input/validation for an immutable source binding; do not add a second execution store. Admission and launch writes are currently separate operations, so restart recovery must cover the interval between them. |
| `bootstrap/research.py`, `compose_research` / `AuthorizedResearchTools` | Local Research requires live providers and Platform DEV or the explicit isolated academic exception; DEV configuration/program/model must match. Funded/personalized shared-model paths require discovery DISABLED and skip paid discovery adapters. `discovery_catalog()` admits only `LIVE_ADAPTER`, then provider eligibility. `execute()` also requires live provider controls. An offline adapter alone cannot pass these gates. |
| `AuthorizedResearchTools._policy_ready`; `bootstrap/cloud_live.py` | With live providers, non-`INDEPENDENT_ORIGINAL` policy grants are rejected. Cloud also rejects controlled authority. Add only a reviewed academic/TEST replay exception; keep cloud and ordinary DEV rejection. |
| `tools/discovery.py`; `agents/research/discovery.py`, `discovery_request(s)` | Already define `DiscoveryAdapter`, `DiscoveryCapability`, `DiscoveryChoice`, `SearchResult`, stable tool binding and bounded parallel choices. Use `metadata-query-v0.1` with a distinct snapshot capability/provider/tool identity; no registry collection or topic options. |
| `adapters/research_tools/simulated.py`, `SimulatedRegistryAdapter` | Useful patterns for TEST-only construction, revocable discovery grants, bounds, zero-cost outcomes and cached-rights validation. Its authored `terms`/collection/kind matching is not document search. Reuse the contract/pattern, not its record-routing algorithm. |
| `agents/research/agent.py`; `bootstrap/research_execution.py` | Actual model chooses query, search/parallel search, inspection, continuation and finish. Existing loop builds candidate/window history, obtains durable tools and stores observation + `SourcePermit`. Keep these semantic choices and budgets. Bind the tool facade to the admitted run before building context or executing an action. |
| `adapters/research_tools/http.py`, `ResearchToolProvider` / `PublicSourceInspector` | Provider dispatch, candidate screening, operation permissions, bounded extraction, offsets, navigation and lineage are reusable concepts. Live inspection validates HTTPS, public DNS, robots, redirects, rights and response bounds. Replay validation also calls robots via HTTP. A MockTransport alone neither eliminates DNS nor provides truthful replay provenance. |
| `core/research.py`; `tools/research.py`; `persistence/research_execution.py` | Observations have an excerpt hash, URL, retrieval time and operation identity. Inspection/permits distinguish `INDEPENDENT_ORIGINAL` and `CONTROLLED_FIXTURE` with licence, mapping URL, lineage and expiry. They lack typed library release/version/full-asset provenance. Add optional, versioned replay metadata, preserving legacy serialized fingerprints. |
| `adapters/postgres/research_content.py`; `AuthorizedResearchTools.check_source_admission`, retained-source/brief checks | Existing transaction and independent witness checks validate exact permissions and source lineage. Preserve them, including reads/publication after source withdrawal; extend exact replay identity checking rather than bypassing these checks. |
| `memory/task_privacy.py`, `public_research_boundary`; `adapters/model/local_knowledge_privacy.py` | Controlled fixtures do not acquire `PUBLIC_RESEARCH / ADMITTED_INTERNET_SOURCE`; they remain UNKNOWN narrative under existing independent privacy screening. Preserve this conservative behavior for the pilot. A fixture label, public URL or curator approval must not manufacture a public-data exemption. |
| `core/research_review.py`, sufficiency checks; `persistence/final_briefs.py` | Independent review fingerprints inputs and cited objections; deterministic gates veto publication. Final briefs retain observations/permits. Carry replay attribution through those existing records and source projection; Composer/Fidelity remain actual independently accounted model decisions. |
| `source_directory`, [directory v0.2](../architecture/curated-source-directory-v0.2.md) | Pinned metadata guidance, not archived bytes or a search index. Leave optional directory settings unchanged; in snapshot runs suppress out-of-release locator hints and never turn them into acquisition access. |
| `evaluation/research_study.py`, `research_live_study.py`, `personalization_benefit.py`; [controlled witness](../quality/reports/source-directory-controlled-acceptance-2026-10-21.md) | Reuse export binding, source/summary audits, paired-opportunity fingerprints and isolated HTTP/DB/Dapr/browser patterns. The witness and `tests/academic_demo_fixture.py` use scripted model outputs; they are control-path evidence only. Existing original-source audit booleans cannot certify replay unless an actual check supports that claim. |

### Alternatives assessed

| Option | Decision |
| --- | --- |
| Register `SimulatedRegistryAdapter` unchanged | Reject: TEST-only gates, mandatory collection/kind and authored terms do not satisfy arbitrary-query content retrieval. |
| Simple snapshot-backed lexical adapter + bounded local inspector | Recommend: smallest honest general search/replay capability; reuses existing tool/result and rights contracts. |
| Inject file responses into the live `PublicSourceInspector` | Keep for explicit engineering fixtures only. Its DNS/robots/replay path and original-origin defaults make it unsafe as the genuine demo design without material changes. Never fabricate DNS or live HTTP acquisition. |
| Serve snapshots on localhost over HTTP | Reject: conflicts with current public HTTPS/permit requirements and adds a server/TLS workaround with no demo value. |
| Embeddings or LLM retrieval | Defer unless frozen Development tests demonstrate a necessary lexical retrieval failure and the owner approves the dependency/cost. |

## 4. Library, curator CLI and release identity

Proposed home is `evals/capstone-demo/`: versioned schemas, draft metadata,
permitted small assets and frozen release manifests; Development scenario inputs
and external scoring rubrics stay separate. Use `.agents/skills/pib-snapshot-manager/SKILL.md`
and one `scripts/pib_snapshot.py` CLI with a small reusable Python module. There is
no repository-owned skill installation to reuse today. Apply the skill-creation
workflow when G1 is authorized; this G0 does not create a skill.

A source version records stable document/version IDs, publisher/title/original URL,
kind (`captured_original`, `authorized_excerpt`, `synthetic_fixture`), actual
publication/revision/effective dates with precision/unknowns, actual capture time,
capture/redirect lineage and method, supersession, content type/byte length,
SHA-256, derivation/extraction version if applicable, immutable asset reference,
attribution/licence/restrictions, expiry and operational grant reference(s).
Externally supplied extracts retain their supplied capture provenance; missing
original capture dates remain unknown. Registration time is never substituted
for original capture time. A derived extract retains both parent and extract hash.
Synthetic sources identify their actual author and fixture status; an absent real
publisher/original URL stays absent rather than being invented.

A frozen release content-addresses schema/retrieval versions and the ordered
eligible document-version metadata/asset hashes. Freeze computes canonical JSON
with explicit encoding/sorting rules and excludes its own digest; mutable draft
paths and host-specific absolute paths are not identities. The index is derived,
rebuildable and pinned to these inputs. For v1, allow one visible version per
original document URL in a release; retain superseded versions in other releases.
Conflicting sources can still coexist. Reject duplicate/ambiguous URL aliases.

Use bounded metadata and existing inspection byte/window limits; start with at
most ten visible documents in the pilot, not a general archive. Keep large or
restricted assets outside Git under installation-owned read-only access; manifests
use content-addressed relative references, not arbitrary filesystem paths. Resolve
inside the approved asset root; reject traversal, symlink/junction escape, wrong
size/hash, unsupported types and partially written files. Admit only non-sensitive
material permitted for the actual model-processing audience. No private connector
or sensitive-data processing facility is added.

CLI operations are `create`, `read`, `update`, `delete`, `list`, `validate`, `freeze`:
draft creation from supplied local assets, draft-only edits, retirement from future
membership, filtering/inspection, validation and immutable freeze. The skill helps
review source provenance/rights; deterministic code enforces schema, identity,
hashes, bounds and immutability. Acquisition/crawling is not part of v1. Explicit
review of proposed candidates precedes release admission; neither skill nor CLI
approves source rights. `delete` does not remove frozen history or claim Git erasure.
Rights-required erasure uses the existing reviewed retention/remediation procedure;
affected frozen releases become unavailable rather than silently changing hash.

One small developer-only `activate-release` operation validates the frozen release
and references to already authorized grants, then atomically replaces a local
active-release reference for future runs. Use a retained stable lock, expected old
digest and atomic rename; a repeated identical activation is idempotent, while a
stale comparison or missing/corrupt pin fails clearly. No partial release is served.
Keep this selection file separate from the independent rights witness: it can only
narrow available evidence, never grant rights. The serving app reads it at new-run
admission, so selecting modes or activating a ready release requires no restart.
No automatic activation, startup repair, funding initialization or expiry extension.

`validate`/read-only diagnostics report schema/hash/assets/release, current rights
readiness, source mode and actual model/live-search readiness without network or
model calls. A clean checkout plus separately supplied permitted assets must
reproduce exactly the same release digest and search ordering.

## 5. Snapshot search and authorized inspection

### Retrieval

`SnapshotSearchAdapter` implements `DiscoveryAdapter`, advertises
`CONTROLLED_SIMULATION`, zero external tool cost and a maximum of seven results
(within existing ten-result contracts), and uses ordinary query/result-limit input.
It searches every currently eligible member of the admitted release. Descriptions
state that these are replay locators, not live search, current Internet coverage
or inspected evidence. Local discovery still requires a current attributable
`DiscoveryRightsGrant` for query/metadata use, rather than vendor credentials.

Begin with case-folded tokenization and a small deterministic TF/IDF-style lexical
score over permitted content and title; fixed weights and stable document/version
tie order are versioned. Tags may support curator listing but are excluded from
provider routing. Do not add topic names, scenario IDs, profiles, expected findings
or per-query rules to ranking. Ignore generic stop terms with a pinned list; require
a positive informative match. Return zero candidates for unrelated queries.
Test paraphrases with shared concepts and document vocabulary; purely semantic
synonyms may miss. Report those misses, rather than padding results. A necessary
general synonym policy can be reviewed/versioned after measured Development
failure; no corpus-answer-specific synonym map.

Return only bounded candidate metadata, not full source text, authored answers or
evidence assertions. PIB decides whether to inspect. Every later use rechecks
release membership, hash and current rights; an advertised candidate grants nothing.

### Locator mapping and replay inspector

Use concrete, non-routable HTTPS-shaped replay identities, for example
`https://pib-snapshot.invalid/releases/<digest>/documents/<version-id>`.
They are identifiers consumed by the offline adapter, not hosted pages or a claim
of public origin. Exact replay-path grants use the existing source-policy service,
`SOURCE_RIGHTS` operation permissions and independent witness, with
`acquisition_origin=CONTROLLED_FIXTURE`. Keep the real publisher URL in
`source_mapping_url` and explicit original-source metadata, never as a fabricated
successful network response. Existing `HttpUrl`/HTTPS operation-permission shapes
can represent these identities; existing public DNS acquisition cannot.

**Contract review point:** authorize local materialization of an approved replay
locator as distinct from Internet acquisition, with the exact existing fetch,
inspect, store, display, retention and restriction checks still applied. A manifest
licence field is documentation, not a grant. Stage/activate any required exact
grants through the existing source-policy operator/service/witness, with actual
source authority; no CLI-created permits, raw DB edits or ADMIN_PUBLIC fallback.
Captured material remains replay even where the underlying original is genuine.

`SnapshotInspector` reads only the matching hashed local bytes. Reuse/extract pure
bounded HTML/text selection, section/window and navigation helpers; retain the
existing `research.inspect` request/result contract and offset semantics. Start
with permitted plain text/HTML/extracts; reject unsupported PDF capture/replay
rather than add new PDF machinery to the first pilot. Do not duplicate the live
HTTP inspector or weaken its DNS/HTTPS/SSRF/robots/redirect behavior. A file read
performs no DNS, HTTP or robots fetch. Capture provenance preserves whatever real
robots/redirect evidence was actually obtained; no synthetic robots permission is
asserted. Missing replay authorization is a denial, not permission to fetch the web.

Original URLs supplied directly by the model/user may resolve only through an
exact unambiguous alias in the pinned release; otherwise deny/unavailable. No fuzzy
URL resolution. All navigation/continuation is resolved to pinned replay locators;
out-of-release links are not executable candidates. Canonicalize and validate
scheme/host/path/credentials before alias lookup; reject alternate ports, encoded
traversal, local addresses and foreign release paths. `file:` and arbitrary paths
are never tool inputs. Preserve original link lineage as metadata without following
it. Unsupported redirects or aliases produce gaps, never substitutions.

Add one optional versioned replay-provenance value to inspection/observation/permit
projections, retaining equality through storage, review and final snapshots:
release digest, document/version ID, asset and derived-content hashes, original URL,
capture/known publication dates, content kind and extractor version. The existing
observation `content_sha256` remains the inspected excerpt hash, **not** the full
asset hash. `retrieved_at` is the actual local replay time, never a backdated capture.
Bound new metadata and omit absent fields on legacy serialization.

Propagate this source metadata to researcher, independent reviewer, Composer,
Fidelity and user-facing citations; freeze their versioned projections. Context
states that replay time proves neither freshness nor the current Internet state.
Use an internal permitted source-details view or plain replay reference in the UI,
with a separately labelled original publisher link; do not send browser clicks to
the `.invalid` identity or fetch external content to render a citation. A user-opened
original link is outside PIB research and must not become a hidden evidence fetch.

The current Task Privacy UNKNOWN path remains in force for controlled content;
continue full technical/semantic screening, consent checks and exact attribution.
Do not relabel replay `INDEPENDENT_ORIGINAL` to gain public-source treatment. If
genuine privacy review blocks otherwise intended replay, preserve that observation
and seek a separately reviewed narrow provenance extension; do not promise a
favourable review or silently change the privacy contract.

## 6. Admission, switching, retries and restart

Introduce a small application-owned `ResearchSourceBinding` (proposed v0.1): mode,
release digest only for snapshots, and retrieval/inspection contract versions.
Store it in immutable `ResearchLaunch.start.input`; validate it at admission and
execution and expose it on readback. Keep the release digest as run input, not a
changing deployed Runtime version: Runtime currently compares complete version
envelopes exactly. Use stable optional capability versions for the implementation;
do not relax generic Runtime compatibility or put source semantics in Dapr.

1. Server eligibility requires the existing isolated academic composition
   (`DEV`, launcher, simulated-email academic identity, no cloud workload/live),
   or explicit TEST constructor injection. A browser build flag alone is insufficient.
   Ordinary/public/non-demo ingress rejects snapshot commands and does not expose
   the selector. Academic mode offers both choices even when model execution is
   unavailable, and reports why actual Research cannot start.
2. Demo-only commands add `source_mode` plus an opaque request identity generated
   by the client, not an extra visible control. No client-supplied release/rights.
   Omitting the extension preserves the legacy live command path. A deliberate
   new action on a terminal predecessor uses the same existing Research again
   affordance with a new request identity and predecessor reference; it does not
   reuse the old technical-recovery `rerun_of` authority.
3. Derive the demo run identity from owner/tenant, tracking, canonical version,
   edit token and request identity. Resolve an existing command **before** reading
   today's active release; recover its original binding/START acknowledgement.
   Reusing that request identity with a changed mode/predecessor is a conflict.
   For a new request, validate and snapshot the active release once, then persist
   the first binding. Concurrent identical admissions recover the winner's pin;
   they must never reinterpret a release change as permission for a second run.
4. Persist the small source binding itself (including release digest and versions),
   its fingerprint, request identity and predecessor reference in `ResearchAdmission`
   as well as launch input, with exact cross-validation. This covers a crash after
   admission but before launch persistence: complete only from the saved immutable binding,
   never from a new active-release pointer. Existing admission/idempotency conflict
   checks remain; no separate command database is introduced.
5. A new demo run requires normal owner/version/consent/expiry/program checks,
   no active predecessor, and existing global unresolved-exposure and budget fences.
   Serialize predecessor/new-run admission under the existing per-item database
   authority lock so two requests cannot create concurrent successors. Repeated
   comparisons are explicit newly charged work; a changed
   mode/release is not authorization to retry an uncertain paid operation.
6. Resolve a run-bound tool facade from that saved binding for decision context,
   every tool dispatch/replay, storage, re-review and finishing path. Never mutate
   a process-global provider when a user changes the selector. Historical read
   guards dispatch from the stored permit/binding, not the current dropdown or
   active release. Bind checkpoint/tool validation to that same source identity.
7. Active release B affects new requests only. Existing run A keeps A after retry,
   restart or selection changes; missing/corrupt A stops it. Source revocation and
   original retention deadlines still apply immediately. Retirement from new
   releases is not retroactive rights withdrawal.

The UI retains an outstanding request identity until acknowledged/reconciled and
queries the retained run after ambiguous submission. Owner-scoped demo readback
must include admitted commands whose launch/START acknowledgement is incomplete,
so refresh can recover the saved request identity before offering another start.
It must not mint a new request on a timeout or browser refresh.
Disable another start while the current item has active/unresolved work. No bearer,
source copy or private profile is stored in browser storage for this feature.

### No-network boundary and source-mode gates

| Path | Required snapshot behavior |
| --- | --- |
| Catalog, sequential/parallel search | Offer only the snapshot adapter; add the explicit demo-only admission exception to `LIVE_ADAPTER`/vendor-credential checks. Do not register live fallback adapters for this run. Existing DISABLED paid discovery remains disabled. |
| Direct inspect, navigation, section/offset continuation, review-bound recovery | Route through the same pinned local inspector; any unmatched locator fails. No HTTP inspector reachable through alternate actions. |
| Successful tool replay / rights revalidation | Validate local hashes/membership/current source policy and deadlines. Do not call the live provider's robots revalidation. |
| Historical live candidates, prior briefs, optional directory | Keep prior information labelled historical; filter executable leads to this release. Never reuse cached live discovery as snapshot discovery or treat historical claims as newly inspected evidence. |
| Stored evidence, final briefs, trace artifacts | Preserve original source binding and current permit guards; no lookup against the active release and no live refetch to fill missing provenance. |
| Empty results, missing bytes, rights denial, corrupt release, timeout | Accurate zero/denied/unavailable result or integrity stop; never switch mode/provider/release. |
| Model calls | Genuine separately authorized ModelPort calls may still use their configured network. The zero-network guarantee concerns source search/inspection; it does not describe funded LLM inference as offline. |

Keep vendor controls mandatory for live mode. The offline exception verifies local
release/discovery/source authority instead of pretending a vendor API key exists.
In academic composition only, permit approved controlled replay grants to coexist
with original grants, while live tool scopes/dispatch exclude replay grants. Cloud
and normal DEV retain rejection. Snapshot mode must not advertise global public
source availability merely because the Admin public-operation flags are ON.

## 7. Compatibility and implementation footprint

Prefer additive optional fields in existing JSON records: source binding on
admission/launch, replay provenance on observations/results/permits and source
read models. Extend constructors and validators at those ownership boundaries.
Existing final briefs already retain permits; propagate the metadata instead of
building another publication store. New fields must be absent for legacy records
so historic digests/reviews and ordinary live requests remain unchanged.

No SQL migration is expected for source/release metadata because these records
already store JSON. Validate this assumption in G1, especially concurrent successor
admission and retention/source-dependency projection. If an index/constraint is
actually needed, propose one append-only migration before implementation; never
rewrite historic SQL or financial tables. Legacy runs without the new binding mean
legacy live semantics; a malformed or partially present snapshot binding is an
error, not a reason to default live. An active release change is not a model,
programme, source-policy witness, allowance or deployed-version change.

Operator work uses a separate developer checkout and isolated disposable TEST/demo
resources. Initial demo defaults remain in their current authoritative initializer.
No edits to managed checkout metadata, retained stores or running DEV configuration.
Existing retained installations do not automatically acquire snapshot authority;
any later enablement follows separately reviewed operator/source-policy procedures.
Rollback stops new snapshot admission and retains historical pins, permits and
financial records; it must not require downgrading parsers over new retained data.

## 8. Shared evaluation packet and handoff

Coordinate with [open #101](https://github.com/suyog19/personalized-information-brief/issues/101),
whose source-visibility/blame and human-calibration design already covers the
evaluation oracle. No matching Phase 4 plan/oracle artifact was found in current
`docs/quality`; reuse its concepts and current evaluation helpers, without importing
its sixteen-case/eight-user scope or changing its frozen/historical work.

Freeze a small Development packet before observing output: original expressions,
accepted canonical bindings when available, synthetic profile/consent/knowledge
states, release/retrieval versions and effective visible membership, optional flags,
history prerequisites, external rubric and legitimate/prohibited alternatives.
Do not send case IDs, rubric, expected answers or later releases to the agent.
Source dates/attribution and necessary capture limitations are model-facing facts,
not concealed experimental hints. Keep separate Validation for later generalization;
sealed Holdout remains untouched.

| Later focus | Foundation experiment / limitation |
| --- | --- |
| Personal relevance | Two ordinary users, same expression and release; inspect actual canonical differences. For a causal pair, hold canonical meaning/code/opportunity fixed and vary only authorized personalization/knowledge. A same-user OFF/ON pair may isolate treatment better than two different profiles. Differences alone do not prove utility. |
| Meaningful change | Same user/need, retained prior brief/history, later new release with genuinely supported change; also repetition/no material change and contrary/uncertain evidence. Do not enable World/Attention automatically or claim those capabilities pass. |
| Feedback adaptation | Define fixed-evidence feedback -> independently admitted knowledge -> later-use observation, using ordinary consent/learning. Saving feedback is insufficient. Advanced feedback may remain BLOCKED under current demo defaults until its own authorized work. |
| Composition | Same independently eligible findings and sources, compare communication and Fidelity. New factual support or relaxed review is not an allowable composition treatment. |

Reuse `ResearchStudyExport` and source/summary audit binding, with a small versioned
snapshot-opportunity attachment rather than a new evaluator framework. Its source
audits currently assert originals checked: distinguish checking captured bytes from
independently verifying capture against the original. Never set an original-check
boolean just to satisfy a report. Use existing blinded `BenefitPair` concepts and
human scoring first; an extra model grader requires separate spend approval.

Retain each run's main/feature SHA, mode/release and exact eligible opportunity,
source/retrieval/extraction hashes, model/prompt/schema/config versions, profile and
consent/knowledge state, actual queries/ranks/candidates, inspections, prior context,
reviews, final output, times/latency/tokens/known costs/unknown reservations and all
failures. A matching release alone does not prove matching opportunity if rights
changed; record that difference and invalidate the pair where material. Keep raw
outputs/private receipts in approved retained locations, synthetic metadata and
privacy-safe diagnostics in Git. Classify source unavailable, discovery miss,
inspection failure, synthesis/review/fidelity failure, policy/control failure or
UNKNOWN only with supporting visibility evidence.

Report separately: deterministic control-path pass; real-model observation;
independent/human semantic score; actual user-visible demonstration. Accuracy,
citation entailment, relevance, useful change, repetition, uncertainty and benefit
are external criteria. Withholding, partial/inconclusive outcomes and valid
alternatives are allowed. No semantic acceptance or favourable paid run is promised.

## 9. Planned acceptance matrix

All rows are **NOT RUN / proposed**, not delivered tests. Implement reusable
negative/boundary coverage; do not tune frozen cases or special-case source IDs.

| ID | Setup / required observation | Prohibited result / verification |
| --- | --- | --- |
| A01 Library | Create/read/update/list; freeze, reload from clean checkout + permitted external assets | Changed frozen fields/bytes accepted, false capture dates or rights invention. CLI unit/temporary-directory checks. |
| A02 Lifecycle | Supersede drafts into new versions; retire from future releases; revoke/expire exact grants | Rewrite old release/permit, restore withdrawn bytes, extend retention or claim Git erasure. CLI + source-policy integration. |
| A03 Integrity | Tamper manifest/hash/size, missing asset, traversal/junction, duplicate URL/version, unsupported type | Silent repair, arbitrary file read, partial release or positive fallback. Filesystem negatives on supported platforms. |
| A04 Search | Exact term, shared-vocabulary paraphrase, synonym miss, different/multi-topic, ties, contradictory documents, unrelated query | Topic routing, expected-answer injection, forced hits or source text promoted to evidence. Golden ranking/zero-result tests independent of study answers. |
| A05 Source authority | Current explicit replay grants/witness, mixed original/replay policy; absent/expired/revoked rights and public flags ON | Manifest or ADMIN_PUBLIC upgrades replay rights; ordinary/cloud controlled admission. Real isolated source-policy transactions. |
| A06 Inspection | Chosen candidate, exact bytes, sections/window continuation, capture/derivation metadata, excerpt hash | Fake original retrieval, wrong full/excerpt hash, inferred date, navigation beyond release. Inspector + persistence checks. |
| A07 Escape | Manual URL, foreign release, original alias ambiguity, redirects, parallel discovery, recovery and replay | Any live DNS/HTTP/search/robots call. Fail-fast injected network factories/resolvers plus egress-denied source execution where feasible; test each path. |
| A08 Binding | Start A; activate B; restart/retry A; new request B; switch mode | A rebound to B/live, mutated historical brief or cached live candidate admitted. Actual PostgreSQL/Dapr restart/readback. |
| A09 Idempotency | Lost START acknowledgement, crash between admission/launch, duplicate same request after release change; changed body | Duplicate run/charge, default to current release or silent rebinding. Crash/concurrency tests around persisted admission. |
| A10 New runs | Completed predecessor then deliberate new demo request; simultaneous successors; active/unknown-charge predecessor | Changed mode resets execution, new request bypasses unresolved exposure, duplicate successor or altered ordinary rerun eligibility. Application/API + ledger checks. |
| A11 Isolation/UI | Academic API/browser shows one source selector; default Live; ordinary/public/persona paths reject snapshot ingress | Topic/round/profile UI, extra Admin policy, Vite-only protection. Vitest/API negatives + actual browser. |
| A12 Readiness | Live discovery DISABLED/missing credentials; snapshot missing release; simulated models | Auto-enabled provider or fabricated AI success. Existing readiness path and browser diagnostics. |
| A13 Ownership/consent | Two users same release, foreign IDs, OFF/ON consent, revoked knowledge generation | Cross-owner access or consent-free personalization. Existing owner/knowledge services + API integration. |
| A14 Privacy/retention | Controlled source stays UNKNOWN; content veto, expiry/withdrawal during run, after publication and on retained trace/source reads | Public relabelling, privacy retry, retained content resurrected or erased outside approved procedure. Privacy/lifecycle integration. |
| A15 Review/publication | Deliberately unsupported finding/summary or wrong source binding; actual independent review + Fidelity | Search candidate used as evidence, material veto ignored, forged acceptance or source attribution stripped from final snapshot. Existing review/finishing tests extended. |
| A16 Accounting | Zero-cost source tools still consume bounded tool operations; known LLM cost; ambiguous prior charge | Free-source mode releases unknown LLM reserves or increases budgets. Existing Runtime/financial fixtures. |
| A17 Pilot | Natural intent -> generated query -> ranked candidates -> model-chosen inspection -> review -> Composer/Fidelity -> user result | Scripted choices presented as semantic quality. Isolated API/HTTP/PostgreSQL/Dapr/browser with labelled fixtures, then separately authorized real models. |
| A18 Comparisons | Two users/same release, future-run release B, fixed-evidence feedback plan, equal-finding composition | Mandatory rounds, prior-history rewrite, changed opportunity called a matched pair or saved feedback called learning. Frozen packet + external audits. |
| A19 Live regression | Switch back to Live without restart; retained snapshot A readable under its own binding | Snapshot bridge alters ordinary live safety, credentials, source controls or Agent #1. MockTransport regression; real live/provider checks remain separately gated. |
| A20 Reproduction | Teammate doctor/activation/runbook, clean asset mount and restart; failed/pending activation | Auto-repair, reset stores/ledgers, uncontrolled upgrade or claim of untested Mac hardware acceptance. Fresh isolated environment evidence. |

## 10. Delivery sequence, dependencies and effort

Estimates are engineering effort for one contributor familiar with PIB, including
focused tests/docs; not commitments or estimates of semantic success. Owner/source
licence review, independent review, hardware availability and paid-study decisions
add calendar time. No child issues/PRs are opened during G0.

| Gate / focused change | Dependency and output | Complexity / effort |
| --- | --- | --- |
| G0 review | Owner decides points below; recommended cross-boundary challenge in Product/Platform and Evidence/Evaluation lanes | This proposal only; independent challenge still pending |
| G1a library + curator tooling | Approved source metadata/rights model; deterministic CRUD/validation/freeze, skill, local release activation and search rankings | Low–medium, 2–3 days |
| G1b replay bridge | Reviewed locator/rights exception and source binding; offline inspector, provenance, catalog/replay guards, exact-policy tests | Medium–high, 2–3 days; depends on G1a |
| G2a integration + selector | G1 bridge; safe deliberate new-run/idempotency handling, application-bound tools, readback/citations; isolated DB/Dapr/browser/negative tests | High relative to corpus tooling, 3–5 days |
| G2b real-model Development pilot | All critical controls pass, sources admitted, exact versions/prices + explicit scope/ceiling/stop rules approved separately | Observation UNKNOWN/BLOCKED until authorized; no spend estimate authorized here |
| G3 handoff | Pilot boundary reviewed; frozen comparisons, source-visibility/audit attachment, runbook/teammate reproduction; expand topics only after owner accepts pilot | Low–medium, 1–2 days |

Total unpaid implementation estimate: **8–13 engineer-days**, primarily admission,
rights/replay integration and negative testing. No new package dependency is
expected: standard-library hashing/JSON/filesystem/tokenization plus repository
Pydantic/inspection tools. Python 3.11, current application dependencies and isolated
PostgreSQL/Dapr/browser prerequisites already exist. Later checks should follow
[CI policy](ci-execution-policy.md): Ruff/format/mypy/pytest, frontend
Vitest/TypeScript, relevant Runtime/integration/browser, source-policy witness and
fresh-checkout evidence. Record commands/revisions/skips; hosted workflows and
real providers remain outside unpaid local authorization.

## 11. Self-challenge, risks and owner decisions

| Risk / objection | Minimum resolution / remaining limit |
| --- | --- |
| Offline provider is mistaken for a live provider | Separate capability + typed provenance and explicit demo-only catalog/control exception; retain every ordinary/cloud veto. |
| Live inspector can reach network during replay | Dedicated local inspector and run-bound dispatch, including replay/finishing checks. Live HTTP transport injection alone is rejected. |
| Replay URLs satisfy schema but lack authorized semantics | Review the concrete `.invalid` mapping/materialization proposal before G1b. It represents no public DNS/HTTPS acquisition; current live rules are unchanged. |
| Existing Task Privacy does not recognize replay as public | Keep UNKNOWN screening and non-sensitive licensed pilot assets. A necessary future public-replay context amendment is a separate decision, not an implicit fix. |
| Source rights/witness activation is heavier than the corpus | Reuse current service/operator coordination and stage exact grants as a bounded batch. Do not replace it with a second permit store or enable public rights for convenience. |
| Restart loses release binding or second research silently reuses history | Persist binding in admission + launch, stable explicit request identity, first-pin concurrency rule and settled-predecessor checks. This is the most important integration acceptance risk. |
| Lexical search misses relevant paraphrases | Measure and disclose recall limits on frozen Development queries; zero hits is legitimate. Improve general retrieval only with evidence and review. |
| Curated sources preordain conclusions / dates mislead | Include conflict/uncertainty where genuinely supported, expose capture age, keep expectations outside inference and permit abstention. A small library is not the historical Internet. |
| Later intelligence capability is currently disabled/incomplete | Hand off versioned scenarios; mark actual effect NOT RUN/BLOCKED rather than expand G0 or fake success. |

Requested owner decisions, before G1–G3 work:

1. Accept this minimum library + lexical search + local replay inspector design and
   one-topic/3–5-document/two-user pilot. Agree the first topic and lawful source
   candidates during G1 curation; Python is an illustration, not a selected dataset.
2. Accept the **narrow academic/TEST admission amendment**: approved controlled
   discovery/inspection despite live model-provider selection, with concrete replay
   locators and current source-policy/witness authority. Normal DEV/cloud remain
   unchanged. If this replay interpretation is unacceptable, G1 tooling can remain
   offline-only; genuine integrated replay stays blocked pending an approved mapping.
3. Accept the demo-only explicit new-run command semantics needed for same-item
   comparisons, including immutable pinning, crash recovery and no uncertain-charge
   bypass. No canonical/Agent #1 or generic Runtime policy change is proposed.
4. Confirm G1–G3 implementation scope after review. Paid real-model experiments,
   source acquisition, retained-installation activation, deployments and hosted
   charge-bearing verification need their own explicit authorization and ceiling.

G0 finding: a small integrated solution is feasible, but merely registering a TEST
adapter is insufficient. **Ready for owner design review; not Gate A PASS and not
Epic acceptance.** Source-admission/locator semantics and new-run identity need
review; independent architecture challenge and actual implementation evidence remain
outstanding. No owner acceptance has been recorded.

## 12. G0 verification record

Read-only investigation of the baseline paths above; GitHub main/epic reads.
`py -3.11 scripts/check_onboarding_readiness.py` passed (5,208 tracked paths,
2,232 relative Markdown links); Python reported 3.11.9 on Windows. The first staged
whitespace check caught an accidental CRLF conversion in the status file; restored
its LF format and kept its historical text intact. Final `git diff --cached --check`
and a repeated onboarding scan passed. A byte comparison confirmed the status
entry preserves all prior file bytes; exactly two documentation files are staged.
No code behavior changed, so application lint/type/unit/integration/browser/model
suites were not run for G0. This is Windows source/documentation evidence only;
it establishes no Linux/macOS execution, replay safety or semantic quality.

Epic coverage: D0 is this proposed trace/design; D1 and D2 are specified in section 4;
D3 in sections 5–7; D4 in section 8; D5 in sections 8–10. A01–A20 are the planned
acceptance/evidence mapping, not a duplicate functional baseline. The next action
is owner review of the concrete decisions above, then focused implementation work.
