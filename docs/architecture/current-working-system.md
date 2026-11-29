**My documents screen (Ask My Knowledge 2a step 5):** Signed-in users see **My documents** in the top bar when the installation offers the Library (`library: true` in capabilities). One page holds: a question box (all documents or one collection) with follow-ups that keep the earlier scope; the latest answer with numbered citations whose verified quote, document and page/slide/heading are shown inline, the count of removed unsupported sentences, the part not answered, its recorded cost and honest `NOT_FOUND`/`FAILED` messages with the closest passages; the 5 most recent questions with their scope and a "Show all" link (history keeps the last 50); and the document list grouped by collection with Ready/Processing/Couldn't read status, replace-while-searchable notes, rename, replace, delete with confirmation, collection membership, collection create/rename/delete (documents are kept), and upload by button or drag-and-drop, optionally into a collection. The usage line shows Ask My Knowledge calls and dollars used and questions left; Admins get a **Change limit** form (versioned, capped at the shared allowance, with change history and the note that raising it adds no money). Answer history now includes each question's scope. Nothing is sent to an AI until a question is asked; with simulated providers upload and search work and answers say AI is unavailable. Linking documents to things you follow is Phase 2b. Verified with Vitest and TypeScript and in a local simulated-provider browser session; not yet with a real model.
**Incremental communication.** The qualified Attention path carries a reviewed follow-up decision in the existing selection. Composer receives its approved scope, and independent Fidelity checks all the visible prose against the full authorized input. Updates and requested acknowledgments use the same per-run publication transaction. [Incremental communication contract](../contracts/incremental-brief-communication-v0.1.md)

HTML inspection v0.2 preserves the boundary between sibling inline calendar fields using the same separator as table cells. Source privacy screening runs on the extracted passage before evidence admission. [HTML inspection contract](../contracts/research-sufficiency-v0.1.md#html-acquisition-selection-v02-optional-admission)

**Ask My Knowledge answer limit (migrations 0070–0071, [design](library-answer-limit-v0.1.md)):** Library answers have their own limit inside the shared model ledger: 200 model calls and $10 per installation by default (about 100 questions). Before any model call an answer reserves its worst case (2 calls, about $0.18 at $2/$10 per million tokens) under a database row lock, so concurrent answers never over-admit; a request that does not fit fails with `ANSWER_LIMIT_REACHED` without calling a model, and an unpriced model fails with `ANSWER_UNPRICED`. After the answer the reservation settles to the recorded use; an UNKNOWN charge keeps its full reservation and an admission left open by a crash stays counted, never freed automatically. Admins see and change the limit through `GET`/`PATCH /api/v1/admin/library-limit` (with `expected_version`); it can never exceed the shared ledger's ceilings (`LIBRARY_LIMIT_ABOVE_WALLET`), and every change is appended to a history the serving role cannot edit. Raising the limit is not a refill: it never adds money to, extends, or settles anything in the shared ledger. Academic Demo first-time setup treats the seeded default limit (version 1) as a default, like other seeded Admin settings; a changed limit, history or admission is retained state and is never adopted as a fresh demo. `GET /api/v1/library` reports calls and dollars used and questions left. Search, upload and indexing are unaffected. Verified with unit tests and an isolated PostgreSQL test through the application role; not yet exercised with a real model.

**Library cited answers (Ask My Knowledge 2a step 4, migration 0069):** `POST /api/v1/library/answers` answers a question from the owner's own passages. The local search picks up to 8 passages (free); a writer call (`library-answer-writer-v0.1`) drafts sentences that cite them; an independent checker call (`library-answer-checker-v0.1`) sees only the cited passages and must quote the support; deterministic code keeps a sentence only when every quote occurs verbatim in a passage that sentence cites. Unsupported sentences are removed and counted. With nothing relevant, or nothing surviving the check, the outcome is an honest `NOT_FOUND` with the closest passages and no fallback to outside knowledge. An unavailable model, refused call, exhausted allowance, timeout or failed check is a visible `FAILED` with a safe code; an unchecked answer is never published. Calls use the application's existing model port, so its ceiling, ledger and uncertain-charge handling apply; each answer records calls, tokens and cost as KNOWN, UNKNOWN (possibly charged without a report; the amount is a lower bound) or NONE. Traces show each call's versions, model, latency and usage but never prompt or response bodies, because they contain document text the owner can delete. Follow-up questions use the previous exchange as context only. Answers are owner-scoped, listable and deletable; deleting a document turns its citations into "source deleted". In the Academic Demo, answers spend from the same shared model ledger as other features ($100 / 1,000 calls by default, never refilled; up to 2 calls per answer); an uncertain charge there blocks further calls until resolved, as for every feature. The separate bounded conversation-study allowance (`PIB_LOCAL_CONVERSATION_CONFIG`) admits only its own activity kinds and refuses Library answers before dispatch. Only scripted-model tests have run; real-model answer quality is unmeasured.

**Library retrieval quality (Ask My Knowledge, search improvement steps 1–3):** A retrieval evaluation (`evals/library-retrieval/`) runs the real pipeline on eleven synthetic documents in all five formats, including look-alike documents and a plainly typeset statute, against a throwaway database, with no model or provider calls. Keyword ranking is now BM25 (`library-search-v0.2`): words weigh by rarity among the passages in scope, and English stems of five or more letters match their word family (employee, employer, employment). A keyword passage is also shown when its words carry at least 60% of the question's rarity weight. PDF extraction (`library-extract-v0.2`) finds headings from font size and weight, separates paragraphs by line spacing, keeps small-font margin notes apart and removes short running headers and footers. Chunking (`library-chunk-v0.2`) cuts at headings, at chapters and numbered sections found in the text, then at clause starts such as "(a)", then sentences; passages target 800 characters, and a cut made for size repeats one sentence (recorded in `locator.overlap`). Embeddings include the heading path and section number. The answer writer now receives each of the top 8 passages with its neighbouring passages in the same section, within 2,600 characters (`library-context-v0.1`); a citation still points at the stored passage holding the quoted words. Measured on development questions: evidence reaching the writer rose from 96.7% to 98.3%, rank-1 hits from 85% to 87%, mean reciprocal rank from 0.90 to 0.91; with one real 21-page statute added locally, rank-1 rose from 73% to 82%, mean reciprocal rank from 0.79 to 0.87 and evidence reaching the writer from 90% to 97%. On the held-back questions, evidence reaching the writer rose from 96% to 100%, but rank-1 hits fell from 83% to 74% (mean reciprocal rank 0.89 to 0.84). Existing documents keep their earlier passages until replaced; replacing a file re-indexes it while earlier answers keep their citations. The embedding model upgrade and a local reranker are the next steps.

**Library answer writing and diagnosis (migration 0072):** The writer (`library-answer-writer-v0.2`) no longer returns `NOT_FOUND` only because a question uses terms the documents do not, such as who owns something or whether something is allowed: when passages state rights, duties, permissions, conditions or definitions that bear directly on the question it answers with those facts and says in the unanswered part that the documents do not address the question in its own terms, without drawing the conclusion itself; the checker and the verbatim-quote rule are unchanged. Each draft sentence the check removes is now kept with the answer with its reason (`removed`, an additive column; earlier answers show none) and listed under **Removed by the check** on the answer, so an answer that leaves something out can be diagnosed; it is owner-scoped, deleted with the answer and never sent to traces or telemetry. PDF extraction (`library-extract-v0.3`) restores reading order when a PDF draws a masthead, banner or header after the body although it sits above it: text runs lying wholly above the page's first run move before it, while side notes and second columns keep their place. This stops a gazette masthead becoming the heading path of the following sections. Found while testing one real question on a 21-page statute: search now ranks the employment clause third, but writer v0.1 declined to relate it to an ownership question. Scripted-model tests only; the v0.2 answer behaviour has not yet been checked with a real model beyond one question. Writer context v0.2 (`library-context-v0.2`): a passage from the middle of a numbered section also carries the section's opening sentence (up to its first clause, at most 400 characters), with `[…]` marking left-out passages, because a clause such as "(i) for the purposes of employment" means nothing without "7. A Data Fiduciary may process personal data … for any of following uses" and the checker sees only the passages a sentence cites; a quote from that sentence cites the stored passage it comes from. Removed sentences also record the stored passages they cited. Found when the re-asked question's employment sentence was removed as not stated: the clause had reached the writer without its lead-in. Checker v0.2 and writer v0.3 follow a 20-question real-model check ($0.157; 14 of 18 answerable correct, 2 of 2 unanswerable honestly not found, no invented facts): the checker now also sees each cited passage's document name and location, because it had removed two correct sentences that began "Under the Master Services Agreement"; quotes still come only from passage text. The writer describes a gap as what the passages found do not state rather than what the documents lack, and the answer labels it "Not found in the passages searched", because one such gap was answered in another document. These two changes are covered by scripted-model tests only so far. Step 4 measured the larger local embedding model BAAI/bge-base-en-v1.5 and did not adopt it: more answers reached the writer on the development set (0.98 to 1.00) but fewer ranked first (0.87 to 0.78), indexing took three times as long and the image would grow by 0.7 GB. Migration 0073 (additive, existing vectors unchanged) lets vectors from more than one model sit side by side with a per-model search index and size check, the meaning-similarity floor is per model, and a background sweep re-embeds current passages that lack the configured model's vector (documents waiting for it count as processing), so a later model change needs no re-upload. bge-small remains the default and the only model in the image. Step 5 adds a local reranker (`library-search-v0.4`): cross-encoder/ms-marco-MiniLM-L6-v2 (Apache-2.0, about 90 MB, pinned by commit and SHA-256 and fetched only at image build) scores the 20 best fused passages with the question, and its order is blended with the fused order. On the set with the real statute first-place ranking rose from 0.82 to 0.87 and the top 8 from 0.95 to 0.97; held back, first place rose from 0.74 to 0.78. It adds about 1.1 s per search on an Apple Silicon Mac. If the reranker is missing or fails, search keeps the fused order and the response says `reranker: null`. Retrieval quality is measured offline; a re-run of the same 20-question real-model check ($0.165) answered 17 of 18 answerable questions correctly (from 14), kept 2 of 2 unanswerable questions honestly not found, removed no correct sentence and invented nothing; the remaining misses are a vocabulary gap ("churn target" against "Key Metrics") and a PDF table read column by column.

**Library documents linked to things I follow (Ask My Knowledge 2b, migration 0074):** On a followed item's page the owner can link up to 20 Library documents and 5 collections (`GET`/`PUT /api/v1/tracking/{id}/library`; the item must be the owner's live item and every document and collection the owner's). Links are owner-scoped, carry no text and vanish with the document or collection; removed items' links are ignored. The Library lists, per document, how many followed items it is linked to. Beside a published brief, **Relevant to your documents** (`GET /api/v1/tracking/{id}/briefs/{brief}/library`, `library-related-v0.1`) reads the brief with the owner's rights and searches only the linked documents locally with the text of up to 10 findings, reranking 6 candidates each; a passage is shown only with a positive cross-encoder score (on the 60 development questions no passage from an unrelated document and no best passage for an unanswerable question scored above 0, while 43 of 60 right passages did), or, without the reranker, a meaning similarity 0.15 above the search floor. It makes no model or provider call, sends no document text to search tools, and is computed when opened. It is shown beside the brief and says it is not part of the reviewed brief: the intent, research, Fidelity Review and published content are unchanged. Not done (deliberately): letting Intent Formation Agent #1 read linked documents (F16), because that changes Agent #1's behaviour and needs a separate decision. Unit, PostgreSQL and web tests only; not yet tried on a real published brief.

**Assumption Watch (Ask My Knowledge 2c, migration 0075):** From a ready document's **Manage → Assumption Watch**, the owner can ask PIB to find statements whose truth depends on the outside world: assumptions, claims about markets, laws, prices or competitors, and outside numbers (`POST /api/v1/library/documents/{id}/assumptions`, `library-assumption-extractor-v0.1`). This is one paid model call. It is reserved under the Ask My Knowledge limit, reads at most 80 passages or 48 KB in order, and says when it read only part of the document. Code keeps a statement only when its quote occurs word for word in the cited passage. Each statement comes with up to 3 suggested search phrases. Code screens every phrase for obvious private details (secrets, emails and links, long numbers, company suffixes, money amounts, and words from the document's own title or file name). Nothing is watched until the owner confirms a statement and approves its search phrases (`POST /api/v1/library/assumptions/{id}/watch`). Flagged phrases are refused until edited, and `/screen` re-checks edited phrases without any model call. Only the approved phrases become a normal followed item ("Keep me informed about new developments on: …"), created through the usual intent formation, so no document text reaches search tools. The document is linked to that item. An owner can watch at most 10 statements; dismissing, restoring and stopping a watch are owner actions, and the followed item stays until the owner removes it. Every 5 minutes a background sweep uses the owner's stored identity, as scheduled monitoring does. It compares each new published brief of a watched item once with the statement (`library-assumption-check-v0.1`), at one paid call per brief and at most 5 checks per sweep, under the same limit. It stops when the limit is reached and does nothing while any Library charge is uncertain. A verdict of supports, contradicts or changes is kept only when both the finding quote and the statement quote occur word for word; otherwise it is "unclear". The result is shown beside the brief (`GET /api/v1/tracking/{id}/briefs/{brief}/assumptions`), on the document row ("N statements watched, M challenged") and in an Assumption Watch list in My documents (`GET /api/v1/library/watch`). It is labelled as PIB's automatic check and not part of the reviewed brief. Publication, Fidelity Review and published content are unchanged. Everything is owner-scoped and deleted with the document. Telemetry carries counts and outcomes only. Unit, PostgreSQL and web tests use scripted models. A first real-model check on 25 November 2026 (`evals/library-assumptions/`, made-up documents and brief findings, $0.027) found 6 of 6 expected outside-world statements and no internal ones, suggested no search words with private names, and gave 7 of 8 comparisons the expected verdict; the miss was a cautious "unrelated" for past sales against a growth forecast. Real briefs and long documents are not yet measured.

**Your own statements to watch (migration 0077):** Besides statements PIB finds, the owner can type a statement of their own, in two places: **Add your own statement** in a document's Assumption Watch, or **Watch a statement… → Watch this** on a cited Ask My Knowledge answer sentence, which pre-fills the sentence and its cited quote for the cited document (`POST /api/v1/library/documents/{id}/assumptions/own`). This makes no model call and has no cost. The owner gives the statement, its type and 1 to 3 search phrases, which are screened for private details as usual. An optional quote must occur word for word in the document's current text; code finds the passage and shows its location, and otherwise refuses it (`ASSUMPTION_QUOTE_NOT_FOUND`). Without a quote, the statement is shown as "Your own statement". Such statements are marked "Yours" (`origin` `OWNER`); a document can hold at most 30, and a repeated statement is refused. Finding statements again replaces only PIB's own proposals. Watching, settings and comparisons are unchanged; without a quote, the comparison receives the statement alone.

**Assumption Watch settings (migration 0076):**
- **When you approve the search words:** you choose how often PIB searches (every day, week or month) and, optionally, an end date. Both become part of the only words sent to intent formation, for example "Every week, keep me informed about new developments on: …, until 31 December 2027."
- **For each watched statement:** you choose how often to compare. "Right away" compares every new brief. "Once a day" or "Once a week" compares only the newest brief, at most once in that period, so older briefs are never compared.
  - You can pause and resume a statement. After a resume, only the newest brief published while paused is compared.
  - You can change or remove the end date. After it passes, nothing more is compared.
  - **Check now** compares the newest brief on request, once per brief. It first shows about the most one comparison can cost.
- **Owner preferences** (`/api/v1/library/watch/preferences`):
  - pause all comparisons
  - "Beside briefs, show only challenges", on by default: supporting results are then summarised in one line and shown on request
- **Monthly limit:** comparisons, both automatic and Check now, are capped per calendar month (UTC). The cap is installation-wide, $1 by default, and part of the Ask My Knowledge limit rather than on top of it.
  - Admins change it at `/api/v1/admin/assumption-watch-limit`. Changes are versioned with a history, and the cap can't exceed the Ask My Knowledge dollar limit.
  - When the cap is reached, comparisons stop until the next month.
  - The demo first-run check treats the cap's default row as empty.
- **Tests:** unit, PostgreSQL and web tests use scripted models.

**Library search (Ask My Knowledge 2a step 3, search-only mode):** `POST /api/v1/library/search` (question in the JSON body, never the URL) returns ranked passages from the owner's own current, READY document versions, optionally narrowed to one collection or listed documents. Keyword candidates (PostgreSQL full text, any question word; BM25-ranked since the retrieval-quality steps above) and meaning candidates (the local BGE vectors, model and revision matched) are merged with reciprocal-rank fusion. A passage is shown when every question word occurs in it or its meaning similarity reaches a provisional 0.55 floor, measured on synthetic development questions only (12/12 answerable found, 1/10 unanswerable showed a near topic). Each result carries the document, version, page/slide/heading location, passage text and its signals; the response also counts searched and still-processing documents. A replaced document keeps answering from its old version until the new one is READY; deleted documents disappear immediately. No model provider is called, nothing is charged, and telemetry records counts only, never the question or passages. Cited answers follow in step 4.

**Library upload and indexing (Ask My Knowledge 2a step 2, migration 0068):** Owners can upload PDF, Word (.docx), PowerPoint (.pptx), Markdown and plain-text files (25 MB per file, 500 MB per owner) through `/api/v1/library/*`, replace or delete them, and group them into collections. A durable background loop in the existing Runtime process claims each upload with a lease, extracts text in a resource-limited child process, splits it into heading-aware passages with page/slide/heading locations, embeds them locally with the pinned official `BAAI/bge-small-en-v1.5` ONNX model (built into the runtime image, verified by SHA-256) and stores passages and vectors in PostgreSQL. Unreadable files fail visibly with safe codes; no model provider is called and nothing is charged. The Library is separate from evidence, canonical intent and user-knowledge narratives. Cited answers and the Library screen follow in later steps. The runtime image grows by about 400 MB (model and ONNX Runtime).

**Library storage foundation (migration 0067, pgvector):** Local DEV, CI and the pib-dev candidate now build PostgreSQL from `infra/postgres/Dockerfile`: the same pinned `postgres:17.6-alpine` digest plus pgvector 0.8.7 (commit-pinned, portable build). Keeping the Alpine/musl base leaves the collation provider and existing volumes unchanged. Migration 0067 adds owner-scoped Library tables (collections, documents, versions, original bytes, chunks with full-text search, 384-dimension embeddings, cited answers). Nothing is exposed through the API or UI yet and no model is called; the Library is separate from canonical intent, user knowledge and evidence. The first start after this change builds the database image once (about a minute). Rollback to the plain image is not supported once 0066 has run.

New intent and research admissions in the localhost and `pib-dev` Academic Demos resolve the enabled, tariff-compatible OpenAI model from Administration. The version envelope records the model. Research accounting and source authority still use the original programme fingerprint. [Model selection contract](../contracts/llm-provider-selection-v0.1.md#academic-demo-model-selection-v01)

**21 November 2026 — Local demo review reports:** New runs can opt in through the existing Admin capability snapshot. The owner projection uses review events, the persisted Attention decision, and composition and publication records under the existing retention and rights checks. The standalone Brief tab can display screened prose from the final Fidelity-rejected composition. The eligible correction paths and final publication checks apply in both modes. [Product API contract](../contracts/product-api-v0.1.md#demo-review-report)

**21 November 2026 - Exa query translation follow-up:** `exa_search_body` keeps `host/path` filters, sends `includeDomains` and `excludeDomains` together, strips only a leading scheme, skips quoted tokens and returns the original query unchanged when no operator is translated.

**21 November 2026 - owner Research progress (proposed):** `ResearchApplicationService.read` adds `progress_projection(events)` for non-diagnostic reads before the source-passage projection. The combined web `ResearchProgress` component renders it outside collapsible result sections. No storage, Runtime, event or authorization change.

**21 November 2026 - Exa query translation:** `ExaSearchAdapter` translates valid `site:` / `-site:` hosts into Exa `includeDomains` / `excludeDomains` (domain only, at most 10) before dispatch. Recorded queries, grants, tariffs and candidate admission are unchanged.

**Cloud Dev:** One Caddy edge terminates HTTPS and serves the unified PIB application at `pib-dev.suyogjoshi.com`. The runtime accepts the exact configured origin through that edge and uses the bounded application PostgreSQL pool for API requests and reconciliation on its persistent event loop. [Deployment topology](../deployment/pib-dev-academic-cloud-demo.md)

Both demo UIs use the same owner-scoped knowledge controls, generation-fenced mutations, asynchronous correction review, and ETag-fenced intent editing. The standalone UI uses its existing base-aware routes. [Academic Demo UI guide](../../pib-app/README.md#personalization-knowledge-and-intent-edits)

The standalone UI also offers Ask My Knowledge when the `library` capability is on: My documents, answers, documents, Watching and a one-step Watch pop-up, over the same Library endpoints as the classic app. [Ask My Knowledge in the demo UI](../../pib-app/README.md#my-documents-ask-my-knowledge)

**Academic Demo 15-minute monitoring candidate:** New schedules pin a localhost demo planning schema and capability catalogue at assessment admission. PostgreSQL checks the exact retained assessment and the scheduler applies the accepted cadence through its existing occurrence outbox. [Cadence contract](../contracts/recurring-fulfilment-v0.1.md#academic-demo-15-minute-cadence)

New demo assessment launches also pin the model response version. The planner validates and unwraps the response into the existing retained proposal. For a rejected OpenAI response with verified usage under the bound tariff, the adapter passes a content-free receipt to Runtime and the demo ledger. [Response contract and accounting](../contracts/recurring-fulfilment-v0.1.md#academic-demo-monitoring-response)

**Academic Demo manual Research fix candidate:** The PostgreSQL repository uses a shared owner- and version-scoped lookup for the manual predecessor in the Research read and start paths. The start rechecks the predecessor under the tracking lock. [Product API contract](../contracts/product-api-v0.1.md#academic-demo-source-selection)

**Academic Demo Research correction (#244).** The initializer saves a demo-only expansion of Research run capacity and pins the existing privacy and feasibility contracts for new runs. Explicit retained amendments preserve the immutable programme and shared allowance. [Profile and admission](../contracts/research-correction-privacy-v0.1.md#academic-demo-profile).

**19 November 2026** — The optional Research admission snapshot pins `attention-commitment-authority:v0.1` to select a narrower provider schema and paired proposal/review instructions (#241). Application-owned transitions and publication-backed fulfilment use the existing decision receipt. [Routing and version attribution](../contracts/attention-obligation-semantics-v0.1.md#model-facing-commitment-authority-19-november-2026).

**19 November 2026 - Research inspection guard (#243).** The pinned `research-inspection-denial-guard:v0.1` applies in ordinary investigation. The inspector identifies pre-window denials and the dispatcher matches them against run-local state and the admitted source policy. A decline links to the existing denial receipt and spends decision capacity without dispatching a tool. The model retains the choice of next action. [Contract and compatibility](../contracts/research-sufficiency-v0.1.md#inspection-denial-guard-v01)

**#242 quotation pilot:** Eligible private localhost India admissions pin selected writing v0.2, Composer v0.17, and Fidelity v0.17. New admissions also pin `brief-reviewed-quotation-delivery:v0.1`. Independent Research Review binds exact-source delivery instructions to selected findings. Composer and Fidelity use response schemas without quotation fields when the admitted candidate list is empty. Publication rebuilds the admitted quote set and binds passages and citations to inspected evidence. [Quotation contract](../contracts/final-briefing-v0.1.md#source-bound-quotations-for-242)

**19 November 2026 - shared web discovery:** Fresh Academic Demo setup enables Exa metadata discovery by default. Paid search and model/privacy work consume the same original dollar and call allowance. Existing installations retain their recorded setting until the explicit idle `enable-web-discovery` command; restarts and updates then preserve it. Provider enablement and a stored developer-owned Exa key are still required. No automatic search or provider verification runs during setup. See [implementation and operator procedure](../implementation/shared-demo-web-discovery.md).

**19 November 2026 - Intent Formation recovery (#237):** New admissions reassess clarification attribution, checkpoint candidates and use bounded semantic repair with fresh Fidelity. Both UIs show authorized retained user wording as draft input, classified interruptions and server-offered actions. Staged acceptance revalidates the admitted personalization snapshot; committed receipts remain replayable. Canonical authority, accounting and historical failures remain protected. [Implementation and verification](../implementation/issue-237-intent-recovery.md).

**19 November 2026 - Provider model persistence correction:** Migration 0063 aligns the database constraint with the models already advertised in Administration. Historical settings and Academic Demo programme/model execution guards remain intact. [Evidence, compatibility and rollout](../implementation/provider-model-catalog-persistence-2026-11-19.md).

**18 November 2026 - Local Attention input headroom:** The opt-in retained-demo amendment and new-installation profile raise the existing planning role to 240,000 input bytes. Historical profile serialization and immutable programmes are preserved; shared Runtime, Agent semantics, financial authority and publication remain unchanged. [Profile and operator safeguards](../implementation/demo-attention-capacity-2026-11-18.md).

**PR #230 technical privacy classification candidate:** The owning Research output projection attests only exact admitted references for the legacy local technical precheck. The original semantic model request and stable accounting identities stay unchanged; unbound model content remains narrative. [Boundaries and verification](../implementation/pr230-privacy-ci-blocker.md). No deployment or new capability admission is included.

**28 November 2026 - prompt tidy-up and deterministic checks:** New research admissions use compact decision/proposal prompts v0.19 (`research-compact-prompts:v0.1`) with schemas narrowed to the run's capabilities and two deterministic guards; fixed text per research step fell from 9,417 to 2,310 tokens. One provider-neutral output cleanup now serves all model adapters, failed outputs record their specific validation reason, and mechanical proposal slips (typographic quotes, renamed briefing references) are fixed in code. v0.16 runs are unchanged. Intent Formation v0.14 prompts are supported but not the default. [Changes, evidence and limits](../implementation/prompt-tidy-deterministic-2026-11-28.md).

**18 November 2026 - selected writing integration (#223):** Immutable optional `brief-selected-writing:v0.1` selects Composer v0.16 only for qualified selected-only rendering (package v0.4, selection v0.2/v0.3). Existing full-evidence Fidelity v0.13, response schema, selection, qualification, rights and publication authority are unchanged. Operational events identify the effective writing profile; historical and experimental semantic-selection paths retain their versions. No additional stage or model call. [Routing and verification](../implementation/issue-223-selected-writing.md).

**18 November 2026 ? Research instruction versioning:** The existing Research Agent assembles separate strategy and inspection skill v0.2 sections for decision prompt v0.16. Explicit v0.15 decision replay retains the original bytes; Runtime envelope equality still rejects silent cross-version recovery. Synthesis, independent review, tool capabilities and input/output contracts are unchanged. [Implementation and evidence](../implementation/research-instructions-218-219.md).

**17 November 2026 - #216 external evaluation utility:** `scripts/research_decision_evaluation/` follows the external Composer evaluator pattern. It reads private captured artifacts without importing PIB application code. Decision judges receive only original per-call context; whole-result judges require retained research evidence before Composer. Explicit cohorts share one retained inventory, attempt history and cumulative ceiling; local artifact permissions are operator-only. It has no application execution or publication authority and adds no stage to the supported runtime. [Usage and boundaries](../../scripts/research_decision_evaluation/README.md).

**17 November 2026 ? #212 Composer instruction candidate:** New reader v0.3 admissions use one coherent Composer v0.15 instruction set with unchanged Fidelity v0.16, input and qualified schema. Retained reader versions keep their existing behavior. The latest external candidate passed 10/11 Development cases; full-corpus acceptance remains unproven. A portable, offline-by-default evaluator is included. [Implementation, evidence and limits](../implementation/issue-212-composer-instructions-2026-11-17.md).

**16 November 2026 CI headroom:** Dapr Runtime verification shards now allow 15 minutes for the complete hosted job. This owner-authorized workflow change affects neither application Runtime/resource limits nor agent semantics. Required tests, immutable receipts and Foundation vetoes remain intact. [Current CI policy](../development/ci-execution-policy.md).

**16 November 2026 local candidate:** The existing optional reader capability now has an explicit v0.2 tuple (Composer v0.14 / Fidelity v0.16) for new admissions. It clarifies optional qualification maps without changing preservation semantics, schema, model stages or publication authority; retained v0.1 dispatch/readback remains intact. [Version and verification evidence](../implementation/fidelity-optional-qualification-mappings-2026-11-16.md).

**16 November 2026 candidate — #191:** Reading hierarchy changes only in the combined web renderer. Existing authorized Research status supplies the saved-request anchor; exact owned brief reads and stored content/citations remain unchanged. No new availability service, polling, generation or publication authority. [Verification](../implementation/issue-191-brief-reading-implementation-2026-11-16.md).

**16 November 2026 candidate:** Optional presentation guidance is a separate advisory input to existing all-findings Composer/Fidelity, with the current Research dependency and content-free binding. No new agent, model stage, database or selection authority. [Implementation](../implementation/issue-198-200-implementation-2026-11-16.md).

**15 November 2026: CI scheduling correction.** The existing partition planner accounts for shard-0 serial operator work and refreshed PostgreSQL estimates. Application architecture and independent publication authority are unchanged. [CI evidence and verification](../implementation/pr196-ci-scheduling.md).

**#194 owner-revised baseline follow-up:** the initial frozen collection now contains eighteen licensed source records, retaining the original eleven unchanged. Current verified historical-record revisions are permitted; event, revision and actual capture chronology remain distinct. The existing initializer is the single authority for the fresh default `t0-v2`; retained settings are not upgraded. Generic retrieval, per-run release binding, source permissions/witness, review/publication and finance remain unchanged. [New source/verification report](../implementation/issue-194-t0-complete.md).

**15 November 2026: #193 reviewed demo import.** A development-only local operator command admits only pinned, owner-approved synthetic fixture bytes in the isolated Academic Demo. It reuses simulated-email principal derivation, knowledge authorization/restore fences, transactional generation/batch/consent persistence and tombstones. Migration 0062 adds content-free import receipts; no production endpoint, service, learning/privacy verdict or canonical/Agent/Runtime change. Reset refuses active owner work or unidentifiable knowledge and preserves retained research/accounting. [Authority and limits](../development/demo-users.md).

**Issue #194 candidate:** the same library schema now admits up to 30 members, with unchanged seven-result generic lexical discovery. A developer-only fresh-install choice can prepare the pinned 11-record eligible T0 subset using existing source policy and independent witness. Retained installations reject bundle changes; no agent, Runtime, retrieval, privacy, consent or financial contract changes. The 18-record target remains HOLD. [Provenance and acceptance](../implementation/issue-194-t0-ingestion.md).

**15 November 2026: Epic #187 snapshot pilot candidate.** The existing localhost Academic Demo initializer prepares the exact approved synthetic library through the current source-policy/witness service. Per-run tools select ordinary live acquisition or pinned local replay, with explicit provenance and no source-network fallback. No new agent, service, policy store or Runtime workflow. [Implementation evidence and remaining acceptance gates](../implementation/epic-187-snapshot-pilot-v0.1.md).

**14 November 2026: Parallel CI scheduling.** The development verification workflow uses isolated PostgreSQL/Dapr shards and a required exact-once manifest check. This changes scheduling only; application Runtime, ownership, privacy, accounting, publication and evaluation acceptance remain unchanged. [CI topology and bounds](../development/ci-ten-minute-target-v0.1.md).

**14 November 2026 — Managed teammate setup.** A standard-library `pib-local.py` bootstrap prepares an isolated branch-pinned checkout (`main` by default) and delegates to the existing academic demo launcher/initializer. It adds prerequisite/port checks, retained source/build metadata, daily commands and read-only diagnostics. Explicit updates stop serving and check active/unsettled work before source replacement. Windows and macOS share the bootstrap; existing Linux amd64 containers supply the application. Agent semantics, canonical authority, consent, funding, source witness and publication remain unchanged. [Setup and lifecycle](../development/teammate-demo-setup.md).

**14 November 2026 — Academic Demo Mode (#184).** The dedicated localhost developer composition adds simulated-email identity independently of live providers. A one-time root operator initializes existing knowledge authority, source-policy witness/enrollment, finite accounting/programme, and versioned controls. User ownership, privacy, independent review and publication stay authoritative. Normal Platform/public DEV composition is unchanged. [Boundaries and defaults](academic-demo-mode-v0.1.md).

**12 November 2026: qualified recovery integration.** Optional gap-recovery v0.3 reuses the existing application checkpoint, ordinary tool loop and domain-neutral Runtime sequence admission. One shared opportunity, independent review, source authority and publication checks remain. No new agent, ledger or service. [Contract](../contracts/qualified-gap-recovery-v0.3.md).

**11 November 2026: optional research tool allocation.** An immutable programme can separately bound ordinary and review-bound tools while preserving the existing global Runtime limit. Initial tool claims carry only a reserved tool-count tail through the existing atomic resource checks; this is not a full financial finishing forecast. Recovery retains its complete existing #169 sequence and current source checks. Event privacy scanning recognizes complete application-issued original-review references; literal payment/credential data and prose remain strict. [Contract and DEV use](../deployment/pib-dev-capacity-2m.md).

**11 November 2026: fresh DEV testing configuration.** Owner-scoped recovery admission and smaller versioned funding partitions support an explicitly authorized fresh DEV programme. Historical financial obligations must remain in the retired installation; defaults and publication safeguards remain unchanged. See the [fresh DEV procedure](../deployment/pib-dev-fresh-testing.md). Deployment and live acceptance remain separate evidence.

**11 November 2026: #168 Phase 2B local integration.** An optional acquisition pin
activates the existing review-bound gap loop only after approved classification,
current URL authority and #169 sequence feasibility. Application sequencing reuses
the shared Runtime, financial gateway, source tools and independent evaluator.
No default activation, new ledger, model role, migration or infrastructure.
[Current contract](../contracts/research-review-remedy-v0.1.md#phase-2b-conditional-bounded-acquisition),
[consolidated verification](../implementation/issue-168-phase2b.md).
Earlier candidate entries below describe their historical scope.

**11 November 2026: #169 conditional sequence-feasibility candidate, after merged #172.**
Application orchestration describes the bounded corrective continuation; a pure
gateway quote plus future role ceilings feeds the existing programme/Runtime
admission locks. Only the current operation is reserved. No new ledger/service,
provider stage or publication authority. The optional pin requires finite existing
profiles and preserves UNKNOWN, uncertainty and exact replay. #168 acquisition
remains inactive. [Contract](../contracts/research-sequence-feasibility-v0.1.md),
[evidence and limitations](../implementation/issue-169-sequence-feasibility.md).
Publication privacy locally projects only a committed selection's recomputed
meaning digest and source-rights feedback IDs reconstructed from actual content
and permits. Original records/requests and strict narrative scanning remain intact.

**11 November 2026: inactive reviewer-remedy candidate (#168 Phase 2A).** A pure
PIB-owned classifier distinguishes retained-only representation repair, missing
evidence candidacy and blocked objections behind an explicit optional pin. The
application binds the existing original completion, review, sources and counters
through normal Runtime checkpoints; default/root versions and model prompts stay
unchanged. URL-specific effective permissions remain in the existing tool boundary,
independent of the bounded grant locator catalogue. Acquisition always closes
without dispatch until approved #169 feasibility integration. No new service,
table, ledger or model stage. [Contract](../contracts/research-review-remedy-v0.1.md),
[evidence, failure analysis and remaining review](../implementation/issue-168-phase2a.md).

**10 November 2026: source-policy lifecycle candidate (#165).** Application-owned
source authority now supports immutable grant versions/manifests, an active programme
binding, append-only transitions and revocation tombstones in PostgreSQL (0060/0061).
An independently retained root-owned POSIX journal witnesses prepare/commit outside
application restores; missing/pending/mismatched authority fails closed. The serving
role can read or stage, while an authenticated operator alone advances active
authority. Original funded programme, launch and token-capacity identities remain
unchanged. Fresh source-content commitment fences activation with a shared SQL lock;
historical checks resolve exact original rights within original deadlines.
New admissions pin compact conditional source-access observations from actual Admin
flags; routine grant locators are omitted when all public operations are enabled.
Existing action-admission events retain bounded metadata fingerprints for exact
interrupted replay; new actions refresh observations and live guards stay current.
Live startup resolves the independent descriptor before legacy selection, including
restored configurations without the new field. An explicit read-only cloud mount
overlay is prepared; actual backup exclusion/host continuity remain release gates.
Models gain no authorization power or additional capability-determination call.
Legacy prompt identities remain intact. This is source implementation, with no
deployed policy or mount changes. [Lifecycle contract](../contracts/source-policy-lifecycle-v0.1.md),
[verification and limitations](../implementation/issue-165-implementation.md).

**8 November 2026: populated cloud handoff.** Existing cloudctl/Compose gain explicit
prepare/accept/rollback stages. A DB-role read-only default and file-ledger dispatch
fence survive operator failure; protected witnesses preserve terminal obligations
and all application history. No agent/runtime admission or financial semantics
change. [Operating contract](../deployment/pib-dev-populated-upgrade.md).

**8 November 2026: #161 Admin diagnostic discovery.** The existing PostgreSQL trace
adapter now owns a common server selection for stored identities in the Admin's
exact tenant, optional Platform userId, title/reference search, run and tracking
filters. No principal impersonation or directory is involved. Owner/version-bound
retained presentation metadata supplies diagnostic titles without generation.
Need/journey keyset pages rank recorded attempts; event detail stays chronological.
Totals, gaps and financial projections share the selection. Artifact access checks
the tenant, then locks and validates the stored owner's existing lifecycle; the
authenticated Admin remains the audit actor. Runtime, agents and ordinary USER
services are unchanged. No migration or deployment is required by this source
change. Independent review corrected owner propagation for identical tracking
references: every card binds its actual user in the URL; ambiguous ownerless
selections are blocked using a full-index signal. Global search filters remain
independent of record selection. [Narrow read contract](../contracts/dev-llm-execution-explorer-v0.3.md) and
[verification](../implementation/issue-161-admin-explorer.md).

**8 November 2026 source/deployment reconciliation:** the [PR #160 owner readiness
report](../implementation/pr160-owner-merge-readiness-20261108.md) records the
deployed `e13e840` release and accepted Platform Identity patch, while preserving
operational gaps. Older candidate/not-deployed checkpoints below are historical;
source integration does not deploy either repository or waive acceptance gates.

**7 November 2026 admission correction (deployed at `a72ce82`):** trusted research
configuration may carry an explicit, versioned token-capacity amendment bound to
the full original programme fingerprint, owner approval and admission expiry.
Application admission copies only the cumulative token limit into a future primary
run and durably pins the amendment in its launch/input. Programme funding, other
limits, Runtime versions, ordinary idempotency and historic records remain intact.
Focused children retain their original limits. This does not resume terminal runs
or itself authorize another paid journey. The owner separately authorized continued
bounded live acceptance within the existing USD50 exposure ceiling. A real run
completed independent review and publication using the amended admission.
[Exact scope and evidence](../deployment/pib-dev-personal-use-20261107.md).

Historical checkpoint: **6 November 2026: private empty pib-dev installed and verified.** Draft #160 includes the accepted #155 source. Public authentication, workload IAM changes and funded execution remain gated. [Phase 2 evidence and operating limits](../deployment/pib-dev-phase2-report-20261106.md).

**7 November 2026 cloud candidate:** explicit live mode reuses the existing model
ledger and Research programme as fixed USD10/USD40 partitions. The release pins
retained authority; default startup remains unfunded. Separate public Consumer
mode preserves private Admin/internal services. Agent semantics and publication
authority are unchanged; nothing is deployed. [Evidence and gates](../deployment/pib-dev-personal-use-20261107.md).

Phase 3 backend credential confinement is prepared offline; no IAM change applied.
[Exact IAM/private-smoke decision](../deployment/pib-dev-phase3-iam-approval.md).

**5 November 2026: checkpoint-reference schema candidate.** The optional
`research-checkpoint-references: v0.1` pin constrains evaluator checkpoint identities
per request through ModelPort; durable schema fingerprints/accounting include it.
Legacy pins and the exact foreign-reference veto remain unchanged.
[Design and limits](../implementation/research-checkpoint-references-v0.1.md).

**5 November 2026: Admin frontend candidate.** `Admin.tsx` composes dedicated
configuration screens and `ExecutionTraceAdmin.tsx`. A pure `trace-model.ts` projection
groups the existing owner-scoped trace events by execution kind/run/operation and
invocation/attempt. Tracking bindings supply the all-associated-runs journey; unbound
records remain separate. `TraceArtifactPanel.tsx` lazily reads originals and formats
copies for display. Existing APIs, domain contracts, runtime, ledgers and capture
remain unchanged. [Design and limitations](../implementation/admin-explorer-increment1.md).

**4 November 2026: #134 serving-role lock correction candidate.** Trace persistence
and artifact reads use a narrow lifecycle-owned restore-lock function in additive
0059. App gate DML remains denied; lock order, retention, central error containment
and all execution/financial boundaries remain unchanged.
[Analysis and actual-role witnesses](../implementation/issue-134-trace-persistence-privileges.md).
This candidate is not deployed.

**4 November 2026: owner-corrected DEV full-fidelity trace candidate.** Raw HTTP model bodies survive PIB privacy/validation/evaluation rejection. Transport credentials stay excluded; owner access and explicit retention remain enforced. Additive migrations 0055-0058 are uninstalled. [Impact, verification and limits](../implementation/issue-134-dev-full-fidelity.md). Production policy remains separate.

PR #136 follow-up retains the trace architecture: exact persisted relationships replace conversation-based ownership, APPLICATION identifies non-durable calls, and full-payload processing moves to outer-flush worker execution. [Targeted evidence and limits](../implementation/issue-136-targeted-followup.md).

**4 November 2026: issue #134 diagnostic extension.** One composition-bound execution-trace service owns enablement, capture policy, buffering and routing. Shared Runtime/provider boundaries supply events; agents retain their existing semantics. Private PostgreSQL byte copies inherit owner, source, consent, generation, restore and evidence-retention fences. [Versioned contract](../contracts/dev-llm-execution-trace-v0.1.md). No new service infrastructure or production policy is introduced.

**4 November 2026: F03/F07 Correction 6 candidate.** New optional Research admissions receive a bounded view of prior claim, qualification and independent-review relationships during retained-evidence correction. Root Runtime versions and legacy requests remain unchanged. [Contract and verification](../implementation/research-correction-context-v0.1.md). Live semantic acceptance remains pending.

**3 November 2026: F03/F07 Runtime admission correction.** Root versions match merged main; new capacity and stable-reference behavior use existing immutable optional Research pins. Historical root-v0.2 fixtures retain an isolated compatible reader. [Support boundary and verification](../implementation/runtime-admission-compatibility-v0.2.md). No deployment or browser acceptance is claimed.

**3 November 2026: F03/F07 stable gap-reference candidate.** Recovery v0.2 selects requirements by review-bound identities and records truthful closure. Legacy requests and independent publication authority remain unchanged. [Scope and verification](../implementation/evidence-gap-references-v0.2.md). Focused browser acceptance remains pending.

Local IAM-continuation candidate: [bounded waits and preserved operations](../implementation/iam-checkpoint-continuation-20261103.md). Existing failed runs remain terminal; generic 429s require diagnosis.

**3 November 2026: User Knowledge privacy diagnostics candidate.** Opt-in fixed reason categories preserve the existing privacy rules and active-ledger no-replay fence. [Scope and verification](../implementation/knowledge-privacy-diagnostics-20261103.md).

**3 November 2026: browser-first knowledge entry candidate.** Add information reuses reviewed owner correction without enabling learning/use. Pre-write privacy vetoes are explicit; all authority and review gates remain binding. [Boundary note](../implementation/browser-first-knowledge-entry-20261103.md).

**3 November 2026: qualified-delivery local candidate.** Explicit qualification renderings retain independent Fidelity and source-wording vetoes; one producer reference correction and one durable evidence-gap follow-up reuse existing admission and publication controls. Legacy schemas remain pinned. [Implementation, review and precise limits](../implementation/research-reliability-qualified-delivery-20261103.md).

**2 November 2026: Round 2 audit-recovery candidate.** One versioned independent audit correction can repair missing inspected-evidence bindings while preserving prior negative judgments and all publication gates. Finishing capacity includes the extra call; uncertain paid operations remain ineligible for retest. Local verification and remaining contract conflict are recorded in the [implementation note](../implementation/product-reliability-round2-20261102.md).

**2 November 2026: Source-response diagnostic correction (offline).** Runtime retains explicit validation denials, timeouts and unknown failures separately; no unvalidated content or automatic redispatch is permitted. Existing denial code and known-charge settlement remain intact.

**2 November 2026: Local provider recovery wiring.** Existing frozen-prefix budget continuation can be configured explicitly for new operations without releasing uncertain charges. Typed HTTP diagnostics identify provider recovery conditions; automatic paid replay and provider switching remain prohibited. [Scope and verification](../implementation/product-recovery-provider-continuation-20261102.md).

**2 November 2026: development capability-form lifecycle correction.** Each mounted session effect owns its mutation AbortController, including React Strict Mode setup replay. Capability authorization, version checks, immutable audit and all product/research boundaries are unchanged.

**26 October 2026: provider-neutral LLM candidate (#129).** The existing application now has one DB-controlled selector beneath ModelPort, an Anthropic Messages adapter, and a durable ADMIN-selected provider/model. Fresh generic admissions bind selection; existing approved programmes remain pinned and fail closed after an incompatible switch. In-flight receipts retain their original identity. No new service or agent boundary. [Contract](../contracts/llm-provider-selection-v0.1.md) and [candidate evidence](../implementation/issue-129-llm-routing.md).

**27 October 2026:** Local DEV runs reviewed `7a4d5ef` at schema revision 51. Anthropic
wire-schema v2 encodes nullable container subtrees with their original domain
schemas in descriptions and prunes unused grammar definitions; exact typed local
validation, selection, funding and publication authority remain binding. Typed
outputs use the unchanged production validators and publication vetoes. The
approved Development comparison is complete: OpenAI and Opus passed seven controls,
Sonnet five, with two reference failures withheld. Every earlier uncertain
reservation remains held. Independent architecture review passes; no equivalence
or formal owner acceptance is inferred. Standalone Anthropic bootstrap requires
explicit finite provider/model tariffs and cannot replace an inherited binding;
failure receipts retain known cache counts and provider effort without content.

**26 October 2026: local Composer/publication recovery candidate.** Existing Composer
attempts now admit one rights correction with fresh Fidelity review and an unchanged
final storage veto. Existing research events record the actual publication outcome
in that transaction. No component, workflow engine, service or database migration is
added. [Candidate evidence](../quality/reports/composer-publication-recovery-20261026.md).
This patch is installed locally as `09003c0`; live acceptance remains pending.
[Deployment evidence](../quality/reports/composer-publication-deployment-20261026.md).

**26 October 2026: reviewed boundary resilience installed in existing local DEV.** The existing
Attention skill can make one resource-admitted correction against retained context
and obtain fresh independent review before continuation. Quote membership permits
line-ending/excess-blank-line differences while preserving structural whitespace and original evidence. Existing receipts,
audit events, Runtime reservations and publication gates remain authoritative.
[Engineering evidence and pending owner acceptance](../quality/reports/e2e-resilience-closure-20261026.md).

**25 October 2026: World review authority handoff.** New research admissions give
synthesis and independent review the same application-allocated World identity pool.
Allocation is not evidence or publication permission; unauthorized IDs and independent
vetoes remain blocked. Date-only source timestamps require an explicit precision
qualification. [Diagnosis, verification and local deployment](../implementation/world-review-authority-v0.1.md).

**25 October 2026: per-item discovery metadata recovery.** Shared bounded adapter
normalization isolates unusable items and preserves usable locators and exact known
fees. The existing agent chooses subsequent investigation; evidence, privacy,
financial and independent publication gates remain mandatory.
[Implementation, retained replay and local readiness](../implementation/discovery-metadata-recovery-v0.1.md).

**25 October 2026: approved-qualification rendering.** The versioned composer handoff
includes selected findings with their reviewed applicable qualifications. Independent
fidelity and excluded-information publication vetoes remain mandatory.
[Scope, verification and local DEV readiness](../implementation/approved-qualification-rendering-v0.1.md).

**25 October 2026: bounded research correction v0.2.** New admissions can use one
retained-evidence correction with complete cited objections, fresh independent review
and explicit resource admission. Publication and financial safeguards remain mandatory.
[Implementation, verification and local deployment](../implementation/bounded-research-correction-v0.1.md).

**25 October 2026: diagnostic execution sizing candidate.** No component or authority
boundary changes. Existing programme ResourceLimits select the temporary profile;
finishing-call holdback counts synthesis/review, enabled Attention and every allowed
composition/fidelity attempt. Standalone research provider timeout follows the
programme. [Limits, residual bounds and validation](../development/research-e2e-diagnostic-v0.1.md).
Owner-authorized local deployment is complete; Recurring monitoring is OFF for the
manual UI test. No model calls were started and existing evidence/accounting remains.
The owner-requested 500k-token successor uses the same image and existing configuration
mechanism, with only unspent, unreserved authority carried forward; no replenishment.

**24 October 2026: Epic #117 continuation (#121-#124).** The same installation
record, immutable audit, Admin API/UI and uncached reader now support nine
independent controls. Additive migrations 0048-0049 add four default-OFF fields and
application column privileges. No second configuration service or policy engine.
World use/update, supported Attention, research personalization and feedback
adaptation are fenced at application and PostgreSQL consequential boundaries.
New research pins optional component versions in its immutable Start input;
Runtime/programme envelopes and accepted schedule identities remain stable.
OFF before optional context admission uses ordinary research. OFF after consumption
vetoes new derived work; exact committed-result recovery retains source/owner and
retention validation without fresh model work. Content-free denial/charge receipts
remain writable. Feedback capture records the current settings version on its
existing origin; old/OFF-era or prior-disabled-epoch feedback cannot start new
adaptation after ON. Historical validation and capture are separate from availability.
Financial personalization references and FeedbackConfiguration ceilings remain
binding. No new agent, pipeline, Admin flag, approval or acceptance mechanism.
[Controls, evidence and readiness limits](../implementation/epic117-remaining-admin-controls.md).

**24 October 2026: Admin capability availability candidate (Epic #117).** A single
PostgreSQL singleton and immutable audit feed authenticated Admin partial updates
and current operation-time reads. The first five switches default OFF; the
continuation above adds four through the same mechanism. Composition and
recurring monitoring availability replace the old feature-enable use of programme
references; financial/task authority and original programme fingerprints remain.
New research pins settings attribution at admission; current OFF also fences
subsequent composer operations and final persistence. No historical composition
backfill is allowed. Recurring OFF preserves schedule/plan/user states and prevents
new activation/dispatch. Existing latest-only missed-occurrence policy remains.
Public-source operations now read current independent admission flags, with
explicit source restrictions and expiry preserved. Each global permission replaces
only the corresponding positive source grant; bounded acquisition requires fetch,
inspect and storage authority before retaining a response. Concrete URL/versioned
operation permissions record Admin authority without fabricating a website licence.
The owner-approved correction separates internal evidence from passage display;
factual cited final briefs may publish, while copied passages require display rights.
An application-owned research Runtime repository fences content-bearing receipts,
checkpoints and source writes against current storage permission. Generic Runtime
hooks remain domain-neutral. Content-free refusal receipts preserve incurred costs
and uncertain claims; no database lock crosses external calls. Historical retained
evidence is not deleted by disable. Focused unpaid Chrome acceptance exercises actual
product/research/inspector/PostgreSQL paths, with synthetic IAM/models/HTTP/DNS and
direct Runtime dispatch. Real providers and Agent #1 are outside that evidence;
separate focused Dapr checks are recorded in the continuation above.
[Evidence and limitations](../implementation/epic117-admin-capability-controls.md).

**23 October 2026: PR #116 focused closure.** Existing installations rebuild with
`up --build` before using newly packaged knowledge diagnostics. Browser session
termination (successful logout or HTTP 401) clears owner-authored task/edit drafts
and cached list state, preserving existing async generation/abort guards. This
does not change backend ownership, consent, IAM, restore or financial authority.
[Local remediation and acceptance](../implementation/pr116-final-remediation-review-v0.1.md).

**23 October 2026: launcher knowledge wiring.** Each checkout now has explicit
empty-store knowledge initialization and pre-restore invalidation, reusing the
existing operator module and restore gate. Its private authority directory is
writable only in the operator composition and read-only in the application.
The existing privacy factory is wired in both local provider modes; simulated
models continue to reject execution. A separate unpaid configuration diagnostic
checks the factory and restore marker without a live provider. Initialization
never grants user consent, certifies a populated restore or authorizes spending.

**23 October 2026: local launcher concurrency correction.** Each checkout installation
uses one persistent private OS lock for all mutating commands, acquired before state
reads and retained through prompts and completion/failure. Reset preserves the lock
file/directory. Live startup checks mounted financial access as UID/GID 10001 before
provisioning/deployment; v0.1 conversation bindings require Platform IAM. Synthetic
Vite authentication follows the local API even with a stale auth-target setting.
[Review and verification](../implementation/local-developer-experience-review-corrections-v0.1.md).

**23 October 2026: local developer experience v0.1 candidate.** Root `dev.py`
orchestrates the existing Compose services with a generated JSON overlay, isolated
checkout-owned image tags/labelled volumes, automatic existing migrations and a
containerized Vite frontend. A dedicated DEV entrypoint supplies ephemeral synthetic
Admin/User sessions and an unavailable model adapter by default; shared/production
startup rejects developer-mode settings. Live mode requires explicitly supplied
existing governed funding files and actual Platform DEV IAM for dispatch. Provider,
rights, capacity and accounting boundaries are unchanged. SecretStore is provisioned
only once on empty owned storage and verified before readiness. No domain semantics,
Agent behavior, migration history or existing DEV installation is rewritten.
[Developer guide](../development/developer-quickstart.md).

**21 October 2026: Provider Administration privilege correction.** Additive migration
0043 and final bootstrap restrictions protect configuration identity, immutable
audit and read-only prototype receipts. [Correction and actual-role evidence](../implementation/provider-administration-privilege-correction-v0.1.md).

**21 October 2026: Provider Administration candidate.** The existing product API
and React screen use Platform ADMIN and additive migration 0042 for exactly
provider enabled state, configured budget and OpenAI model selection. The budget
is **stored, not enforced**. Current provider settings are checked at dispatch;
the existing financial/accounting and semantic boundaries remain unchanged.
A bounded versioned rights/tariff extension supplies the existing discovery adapters.
[Contract](../contracts/provider-administration-v0.1.md) and
[engineering evidence](../implementation/provider-administration-v0.1.md).

**21 October 2026: Cluster 7 development scope owner accepted; integration review pending.**
Source Directory AC1–AC6 are accepted within controlled TEST scope, including the
inconclusive comparison. The advisory architecture and default OFF remain unchanged.
Recorded input overhead was 75.9% without measured benefit; optimization/effectiveness
remains follow-up. Simulated models/providers/sources/identity do not prove live quality
or IAM readiness. Historical IAM and USD0.255768 financial uncertainty remain separate.
[Owner decision and evidence](../implementation/cluster7-development-owner-accepted-closure-2026-10-21.md).
All eleven RES acceptances remain intact. Earlier entries below are historical.

**21 October 2026: Source Directory v0.2 focused engineering increment.**
Shared optional metadata supplies compact applicability descriptions to the first
Research decision, which selects at most four exact advisory references in the same
operation. Later decisions receive selected full metadata only. Optional lookup
failures are observable and preserve immutable advisory pins and ordinary research;
source rights and all existing execution/publication gates remain binding. One
marked gap discovery shares existing sufficiency, semantic revision and budgets.
The feature defaults off. [Architecture](curated-source-directory-v0.2.md) and
[engineering evidence](../implementation/curated-source-directory-v0.2-report.md).
Effectiveness, manual browser acceptance and integration merge remain pending.

**20 October 2026: Curated Source Directory v0.1 development candidate.**
A shared optional metadata component supplies bounded source pointers to the
existing Research decision, independently of Specialization and operational Source
Rights. Pinned versions and current lifecycle checks accompany existing Runtime
inspection; pointers never become evidence or acquisition authority.
[Architecture and boundaries](curated-source-directory-v0.1.md). No additional
agent, service, polling or World Knowledge store; functional acceptance is pending.

**20 October 2026: Specialization v0.3 engineering candidate.** Shared optional domain
expertise now has scoped application wiring across existing semantic consumers,
pre-action guidance and separate evaluator criteria. Empty and partial catalogs
retain generic operation. [Architecture](../architecture/specialization-v0.3.md),
[consumer matrix](../implementation/specialization-v0.3-semantic-consumer-matrix.md)
and [engineering evidence](../implementation/cluster7-specialization-v0.3-report.md).
Owner acceptance and live semantic validation remain pending. RES-05 accepted evidence,
browser deferral and all workbook statuses are unchanged. Earlier entries are historical.

# Current working PIB system (development baseline)

**Unified frontend for the capstone:** HTTP entry points serve `pib-app/` for user and authorized administration workflows.
The managed demo keeps its recorded ports and stores. The Platform public browser bridge and the private operator ingress
retain their existing access controls. [Functional parity, implementation and verification](../implementation/pib-frontend-consolidation.md).

The #189 engineering candidate adds one explicit fresh-demo dual-release bundle
and guarded idle launcher selection through existing source-policy/witness and
curator CAS contracts. Live Internet remains the default; source mode is still a
per-run choice. No Runtime, agent, World, Attention or publication semantics change.
[Scope, authority and verification](../implementation/issue-189-dual-release-engineering-2026-11-16.md).

**20 October 2026: integrated RES module engineering increment.** Research v0.14
combines the six-provider offline portfolio with dynamic trusted AI/ML and Cricket
skills from the shared PII specialization registry v0.2, exact run-version
attribution, lifecycle/revocation controls and contradiction
investigation under unchanged independent sufficiency/publication gates.
[Engineering coverage and verification](../implementation/cluster7-res-module-engineering-v0.1.md); [RES Architecture v0.1](research-module-v0.1.md).
Owner functional acceptance remains pending; workbook statuses are unchanged,
including RES-05 Complete and its owner-deferred browser verification. No live
provider enablement or paid execution is granted. Earlier dated entries are historical.

**20 October 2026 — RES-05 OWNER ACCEPTED: Complete for development scope.** [Closure, accepted evidence and limits](../quality/reports/res05-owner-accepted-closure.md). Browser verification is **DEFERRED BY OWNER**, never PASS. Independent sufficiency evaluation and publication authority are unchanged. Earlier Partial/BLOCKED/PENDING entries below are historical campaign results; Cluster 6 / Issue #107 admission remains separate. RES-02/RES-08 acceptance is not granted by this closure.

**20 October: accelerated public-web portfolio candidate.** Research v0.12 uses
PII capability-specific options and one, sequential or explicit bounded parallel
selection; Runtime independently enforces complete reservation, durable batch
membership, ambiguity and known-charge accounting. New adapters are offline-only;
DEV remains Exa-only. Exact duplicate prevention and current reinspection preserve
evidence authority. [Contract](../contracts/research-discovery-reuse-v0.1.md) and
[engineering evidence](../implementation/cluster7-portfolio-engineering-v0.2.md).
RES-05 owner-accepted closure is now merged from `sj-integrated`; RES-02/08 remain Partial.

**20 October: discovery and reuse engineering candidate.** Research v0.11 chooses
one admitted discovery operation from a PII catalog; typed operation-specific
arguments survive the existing Runtime dispatch. DEV remains Exa-only; a zero-price
TEST registry adapter demonstrates interoperability. Authorized historical source
leads retain dated lineage and require inspection for current claims. World
Knowledge and RES-05 publication authority are unchanged. [Contract and limits](../contracts/research-discovery-reuse-v0.1.md).

[20 October final Validation](../quality/reports/res05-final-validation.md): researcher v0.10 and reviewer supplement v0.5
improve complete supporting citations. Fresh component controls meet their oracles;
the real DEV journey reached synthesis but stopped at its 30-call ceiling before
review/publication. RES-05 remains **Partial**.

RES-05: research v0.10 keeps the adaptive loop and independent review call. New
`evidence-sufficiency=v0.1` executions require a bounded coverage/support/origin/stop
assessment, bound to the actual investigation context; material judgments veto
contradictory ACCEPT labels. Parent and child targets/authority remain separate.
[Additive contract](../contracts/research-sufficiency-v0.1.md). Reviewer prompt v0.4
clarifies admitted citations and grounded materiality, preserving the v0.1 schema
and vetoes. [Development semantic evidence](../quality/reports/res05-semantic-evaluation.md)
is separate from product acceptance and broad reliability.

**Cluster6 terminal accounting reconciled; acceptance BLOCKED.** [Controlled attempt and actual financial report](../implementation/cluster6-terminal-accounting-and-acceptance-v0.1.md): original ledger/charges preserved; reviewed v0.3 disposition and linked programme renew Task Privacy v0.2. Two new privacy calls stopped on THIRD_PARTY_PRIVATE; cumulative estimate USD0.068334, retained exposure USD3.72736 within USD5. No automatic retry or successful semantic acceptance. Earlier financial-blocker reports below remain historical.

**Task Privacy v0.2 / Issue #107:** [purpose-specific policy](../contracts/task-privacy-v0.2.md) reuses the existing typed privacy boundary and ModelPort. Per-part provenance is supplied by rights-revalidating owners; mixed focused inputs are partitioned without removing content. Acquisition, IAM, provider scope, privacy, release and durable User Knowledge remain separate. No private connector or new sharing path is enabled.

Cluster6 now uses an internal versioned typed task-privacy projection: explicit paths resolve to issued/admitted records; all other narrative stays screened. Authoritative context reconstruction is required after restart; exact model citations and live authority checks remain separate. No publication or IAM redesign. [Offline evidence and remaining financial block](../implementation/cluster6-typed-privacy-readiness-v0.1.md).

Cluster6 bounded offline correction: conversation context loads original retained research observations/permits through existing IAM and live rights, with a purpose-specific CanonicalIntent projection. Append-only migration40 fences parent-source context copies and existing artifact purge without changing immutable publication storage. **Execution readiness remains BLOCKED** by lost metadata trust at the raw-string privacy boundary; no guard relaxation or paid retry. [Evidence and limits](../implementation/cluster6-final-offline-readiness-v0.1.md).

Cluster 6 optional funded operating bounds now limit whole-proposal cardinality
and raw calls/bytes/output. Exact shared LocalKnowledgePrivacy admits C5 context
once; subsequent checks compare the complete immutable context and live authority
without regenerating it. Generic C5 semantics remain unchanged. [Design/enforcement
and revised unapproved budget](../implementation/cluster6-bounded-acceptance-proposal-v0.3.md).

**19 October: shared Conversational Intelligence integrated candidate.** Brief Inbox uses the application-owned conversation service and existing Runtime/PostgreSQL; exact scoped children reuse existing Research/Evaluator with separate completion and no parent effects. Versioned material-answer review gates final text. Existing C5 owners and a single opt-in inclusive allowance govern handoffs. [Components, lifecycle, limitations and verification](../implementation/cluster6-engineering-report-v0.2.md). Normal unfunded composition remains unavailable for semantic execution.

Earlier dated entries below are historical.

**19 October: Cluster 6 proposed architecture, no application behavior change.**
The [modular conversational design](cluster6-conversational-intelligence-v0.1.md)
extends the current application/Runtime with brief-scoped conversation and separately
identified current or explicitly authorized historical child investigations.
[Gate A evidence](../implementation/cluster6-gate-a-v0.1.md) records formal contracts,
lifecycle/financial fences and independent cross-lane review. Implementation requires
separate owner approval. C5 PR #90 is merged and owner-closed within recorded limits;
C4 quarantine remains. Earlier checkpoints preserve their original scope and dates.

**19 October: Cluster 5 minimum closure correction.** Authorized historical
`brief_refs` recognizes only a complete generated `brf_` plus 32 lowercase hex
identity as opaque. Prose, malformed reference-like content, cards and credentials
retain conservative scanning. Research command evidence no longer duplicates the
canonical reference/version in narrative text; immutable launch admission, Runtime
start attribution and original dialogue remain authoritative and unchanged.
Current integration retains optional database pooling/lifecycle, isolated TEST
and cohort checks together with feedback reconciliation. No ownership, consent,
rights, evaluator, publication or C4-quarantine boundary is relaxed.
[Current evidence](../implementation/cluster5-engineering-integration-continuation-v0.1.md).

Earlier checkpoints below retain their original scope and dates.

**17 October 2026 missing-information fidelity correction (Cluster 5 branch).**
Research author/prompt v0.6 adds generic guidance for incomplete comparative
evidence: distinguish missing/unreported, uninspected/unavailable, conflicting and
explicit scoped negative measurements; preserve useful supported findings and
material gaps without inferring absence or forcing every unknown into PARTIAL.
It adds no mandatory research stage, classifier, domain schema or factual authority.
Existing independent research review, exact qualification projection and final
fidelity remain the gates. The normal exact Runtime envelope prevents unfinished
v0.5 work resuming under changed v0.6 instructions; historical records remain readable.
No CanonicalIntent, World/personal knowledge, lifecycle, privacy, publication or
C4 quarantine boundary changes. Semantic improvement is unverified pending renewed
paid authorization. [Implementation evidence](../implementation/cluster5-missing-information-report-v0.1.md).

**Cluster 5 feature branch: controlled feedback and advisory research integration.**
The existing Attention feedback record remains the capture authority. A bounded Runtime
skill proposes effects and obtains independent review; owning capabilities retain
commit authority. Eligible feedback becomes minimized evidence for the existing
Knowledge Learning Agent, with a separate whole-proposal critic. Context from the
accepted need and immutable brief is transient task context, not learned user evidence.
Reference-only origin dependencies fence private outputs after revocation and deletion.
Research can opt into task-scoped advisory understanding without changing canonical,
evidence, World or publication authority. Full-scope research review receives the
same advisory snapshot; Composer does not receive personal memory.
Append-only migration 0035 restores lifecycle-only purge-function execution for
databases that already recorded the earlier 0033/0034 schema before its original
ACL correction. It revokes unintended PUBLIC execution on the four existing
wrapper/predecessor functions; owners, role membership, fixed search paths,
retention rules and legitimate lifecycle grants remain unchanged. Original failed
database evidence is retained separately from fresh/upgrade verification.
Normal C5 model and privacy calls share one existing persistent acceptance allowance.
Personalized paid discovery is unavailable: normal composition requires discovery
DISABLED until aggregate search/model accounting exists. The existing process-local
policy cache also prevents claiming arbitrary restart continuation: a repeated settled
policy request fails closed under the single-attempt ledger, without recharging.
Cluster 4 semantic v0.1 remains unavailable. Functional/longitudinal acceptance has
not been demonstrated. [Design](../implementation/cluster5-engineering-design-v0.1.md),
[traceability](../implementation/cluster5-traceability-v0.1.md).

Earlier checkpoints follow.
**18 October: optional TEST tooling candidate (Issue #91).** The separate
[TEST architecture](../performance/local-test-architecture-v0.1.md) isolates
synthetic verification in manifest-owned PostgreSQL/Dapr resources. It changes no
application responsibility, canonical semantics or normal DEV IAM flow. It is not
a deployment or a resumption of Cluster 5. See [local findings](../performance/issue91-findings-v0.1.md).

**Cluster 4 engineering foundation: integration candidate, functional acceptance pending.**
The nine approved architectural principles remain unchanged. Research retains factual
authority; Attention proposes meaning; separate Attention review and Fidelity retain
their responsibilities; the application controls publication and atomic exposure /
commitment transitions. Reviewed-meaning v0.1 source remains present but its programme
execution is unsupported at application and Runtime start/resume admission. This
quarantines historical-reference and prompt-attribution defects without fallback
publication. Rights validation and retained-history read contracts remain unchanged.
Legacy all-findings, accepted Clusters 1?3 and existing scoped User Understanding
remain supported. No learning/generalization infrastructure is added for Cluster 5.
[Engineering integration record](../implementation/cluster4-engineering-integration-v0.1.md).

Earlier checkpoints follow.

**17 October current gate: matched continuation stopped after baseline B.**
The integrated reviewed-meaning path actually published in the pilot and baseline A.
B exposed a different proposer/reviewer reference-kind miss: brief-scoped feedback
was attributed through narrative-only personalization_refs. Deterministic admission
correctly rejected it; no new publication or continuity transition followed. No guard
was relaxed or post-result prompt repair made. Semantic-first architecture is not
disproved, but longitudinal acceptance and personalization benefit remain blocked.
[Evidence](../implementation/cluster4-readiness-v0.1.md).

Earlier checkpoints follow.

**17 October continuation: explicit semantic-meaning programme opt-in is integrated.**
Research retains factual authority; Attention proposes/reviews communication meaning;
Composer renders it and independent Fidelity retains its actual-output veto. The
application reconstructs exact reviewed public source metadata, excludes private
Attention rationale, and commits publication/exposure/fulfilment atomically. Legacy
programmes and all-findings publication remain version-compatible. One actual
real-model pilot passed; matched sequences and acceptance remain pending.
[Evidence](../implementation/cluster4-readiness-v0.1.md).

Earlier checkpoints follow.

**17 October latest: evaluator ownership audited; no production boundary change needed.**
`assess_attention` already reviews only full authorized context and the proposal.
`BriefComposer._compose_meaning` independently sends actual content and its full
authorized rendering package to Fidelity. The harness now matches these envelopes.
Independent expectations passed; calibration exposed Attention accepting SUPPRESS
for a protected finding while describing it as BLOCKED. Deterministic admission
rejected that contradiction. No wider semantic enablement or new publication followed;
all nine principles, evaluator vetoes and legacy paths remain unchanged.
See [latest evidence](../implementation/cluster4-readiness-v0.1.md).

**17 October latest gate: independent contract challenge REVISE.** The corrected
review-only schema is provider-compatible. The reviewer agreed with research-gap
ownership but conflated an attached rendering fixture with the blocked Attention
proposal. No production semantic contract was revised after this result and no wider
enablement occurred. An explicitly approved opt-in `LocalBudgetContinuation` now binds
continuation to the frozen original ledger prefix, retains its uncertain charge in
the same ceiling, forbids duplicate operations and stops on new uncertainty. The
default financial stop remains unchanged. This does not grant publication authority.
See [evidence](../implementation/cluster4-readiness-v0.1.md); earlier checkpoints follow.

**17 October: [blocked-obligation semantics](../contracts/blocked-obligation-semantics-v0.1.md)
clarified without a new representation.** Research gap arrays remain research-specific;
canonical-bound need/candidate BLOCKED references and reconsideration retain unsent
communication. New review policy v0.5 is opt-in; historical policy remains readable.
Local FAST passes; independent model challenge is blocked by an unreconciled failed
schema-request reservation. Application/SQL enablement is not complete. No new
publication, exposure or acceptance; [evidence](../implementation/cluster4-readiness-v0.1.md).

**Cluster 4 Reviewed Communication Meaning boundary: BLOCKED (17 October).**
The [new contract](../contracts/reviewed-communication-meaning-v0.1.md) preserves
Research factual authority and separate Attention/Fidelity vetoes while removing
mandatory text partitioning from the new boundary. Source `5333182`, freeze `4e608a1`.
FAST passed; six real Attention reviews stopped at blocked-obligation field ambiguity
(five expectations matched). Application/SQL enablement was not reached; historical
admitted publication/runtime versions remain active. No original-failure resolution,
new publication or acceptance. See [evidence](../implementation/cluster4-readiness-v0.1.md).

**Cluster 4 final disclosure-safety attempt: BLOCKED (16 October).**
Selected-only Composer context safely refused the inseparable calibration conflict,
but also falsely refused the frozen valid 42-day period/provenance case. Mandatory
stop observed: no further fixes, prompt changes, paid retests, pilot or matched runs.
Code `63f11fc`, freeze `653a1a2`; USD3.086332 cumulative, zero unresolved exposure.
No new actual publication/exposure/commitment fulfilment was demonstrated. See the
[evidence record](../implementation/cluster4-readiness-v0.1.md).

**Cluster 4 candidate, 16 October 2026:** [Attention Intelligence](cluster4-attention-intelligence-v0.1.md)
is one reusable application capability on the existing Runtime, research,
personalization, World Knowledge, independent assurance and briefing/publication
paths. The owner-authorized correction addresses the qualification representation
gap without changing the nine decisions or legacy all-findings behavior. Gate A
passes for the narrow correction; actual selected publication/exposure is demonstrated,
while corrected matched longitudinal evaluation is pending. Original withheld runs
remain evidence. See the [funded evidence](../implementation/cluster4-readiness-v0.1.md).
Migration 0027 separates private derivations from content-free continuity controls;
0028 adds qualification-aware decision admission; append-only 0029 admits lossless
parts in v0.3 without adding tables or changing authority. Earlier pilots published
selectively; compound source qualifications exposed a further gap now under local
verification. Opt-in selection v0.2 covers
every qualification, preserves known/shared/global applicability and retains unknown
scope or withholds. Independent Attention review assesses full-context omissions;
independent final fidelity assesses selected communication. The existing lifespan
sweep performs unpaid attention maintenance. Exposure uses opaque publication
associations; fulfilment requires actual published finding coverage and the exact evaluated
outcome version. Optional deferral
continuation reuses its identity while fresh binding occurrences remain distinct.
Real-model/DEV semantic acceptance and
independent cross-boundary merge review remain separate pending gates. Controlled
recovery retains the existing coverage machinery and one publication invariant;
Research qualification authorship guidance is advisory to independent scope/fidelity
controls. One frozen pilot gates any matched longitudinal expansion.

**Relationship-aware continuity admission (16 October):** new admissions retrieve
relevant retained relationships and Event history under normal IAM/rights even when optional
agent retrieval is skipped. A remains successful retained evidence; B-only readiness and
explicit token planning are described in the [contract](../contracts/world-no-update-semantics-v0.1.md#relationship-aware-admission-and-b-only-readiness-16-october-2026).
Independent review and no-update semantics remain unchanged; no owner acceptance is implied.

**Bounded reconciliation correction:** new admissions pin World synthesis v0.3
and research revision policy v0.1. The existing adaptive Runtime allows one
repairable semantic correction; rejected proposals never gain commitment or
publication authority. Review v0.7 and all independent gates remain unchanged.
[Details](../contracts/world-no-update-semantics-v0.1.md#bounded-researcher-correction-16-october-2026).

**No-update policy v0.7:** independent review distinguishes factual coverage from
materially needed reusable identity reconciliation. Existing exact-endpoint World
RELATIONSHIP updates can capture that knowledge without Signal/Event revisions;
review audit judgments are never automatically promoted. The v0.6 response shape
is unchanged; append-only migration 0026 admits the new policy. See the
[contract](../contracts/world-no-update-semantics-v0.1.md).

**16 October 2026 candidate correction:** [continuity review v0.6](../contracts/signal-continuity-review-v0.6.md)
records historical duplicate relationships separately from original-Signal continuation.
Application validation and append-only migration 0025 preserve exact revisions,
atomic commitment and independent publication vetoes. Acknowledgment never merges,
deletes or redirects records. New World admissions pin v0.6; older pins remain
versioned. This is an unpaid local correction, with provider/semantic acceptance
pending; earlier candidate notes below are historical.

Final continuation: World synthesis now proposes updates without echoing trusted revisions. The application binds the full exact context before independent review (`research-world-synthesis-v0.1`). This unpaid correction follows a provider-truncation stop; provider and semantic acceptance remain pending. See the Cluster 3 delivery report.

**Cluster 3 candidate, 15 October 2026:** the feature branch based on `845d6a6`
adds one owner-bounded World Knowledge capability to the existing modular
application. [The decision](adr-world-knowledge-v0.1.md) and
[contract](../contracts/world-knowledge-v0.1.md) describe optional durable retrieval,
selective Research Agent proposals, independent reconciliation review, PostgreSQL
revision/continuity storage and derived-source lifecycle propagation. Cluster 2
history and Cluster 1 publication authorities remain distinct. Product research and
Workbench projections expose qualified developments. This candidate has not been
deployed, merged or accepted; earlier baseline descriptions below remain historical.

Retrieval capability v0.2 ranks overlapping normalized lexical terms for natural-language
questions, preserving exact authority/version/rights filters. Bounded testing found a
material historical-reconciliation objection; the independent veto prevented publication.
The [delivery report](../implementation/cluster3-delivery-report-v0.1.md) separates that
failure, the unpaid retrieval correction, and outstanding semantic acceptance.

**Baseline:** `sj-integrated` through PR #81, `9d136ab36028c94f85cb0c6f326300a88a09823a`. **Status:** implemented engineering integration; semantic quality and owner functional acceptance remain separate gates. The composer-only [Development evaluation](../implementation/cluster1-semantic-evaluation-v0.1.md) does not execute research or publish production records.

The [Cluster 1 closure follow-up](../implementation/cluster1-closure-report-v0.1.md)
versions downstream [fidelity v0.3](../contracts/final-briefing-fidelity-v0.3.md)
to distinguish faithful qualified communication from research sufficiency. Existing
research/canonical/publication/lifecycle authority is unchanged. Same-ID inbox
selection retains its content; populated isolated HTTP/PG/Dapr history has browser
coverage. Four separately governed real-model fidelity reviews support the narrow
false-withholding correction and preserve adverse rejection; they do not establish
general semantic reliability or real DEV IAM populated acceptance. Cluster 1 remains
accepted for development scope in the [15 October owner record](../status/cluster1-owner-acceptance-2026-10-15.md); broader semantic-quality gates remain separate.

## System at a glance

The supported Python runtime is 3.11, including Docker and verification. CI uses
FAST plus risk-based INTEGRATION on ready PRs and explicit FULL milestone runs;
see the [execution policy](../development/ci-execution-policy.md). This changes
engineering verification only; application/agent authority remains unchanged.

```mermaid
flowchart TD
    U[User] --> UI[React / Vite UI]
    UI --> API[Authenticated Product API]
    IAM[Platform DEV IAM] -. identity and authorization .-> API
    API --> APP[Application services / orchestration]
    APP --> RUNTIME[Shared Dapr Agent Runtime]
    APP <--> PG[(PostgreSQL: domain, canonical, evidence, runs)]
    RUNTIME <--> PG
    RUNTIME --> A1[Intent Formation Agent #1]
    A1 --> CI[Accepted versioned CanonicalIntent]
    CI --> APP
    RUNTIME --> RA[Adaptive Research Agent]
    RA <--> TOOLS[Reusable skills, discovery and original-source inspection]
    TOOLS --> EVID[Inspected observations and cited evidence]
    EVID --> RA
    RA --> REVIEW[Independent Research Evaluator]
    REVIEW --> GATE[Publication eligibility and authority controls]
    GATE --> COMPOSE[Eligible downstream Brief Composer]
    COMPOSE --> FIDELITY[Independent Brief Fidelity Review]
    FIDELITY --> PUBLISH[Deterministic immutable publication]
    PUBLISH --> RESULT[Persisted final brief / history]
    GATE --> FAIL[Truthful failure or withholding]
    FIDELITY --> FAIL
    FAIL --> API
    RESULT --> API
    API --> UI
    OBS[Tracing, usage, budgets, retention] -. cross-cutting .-> RUNTIME
    OBS -.-> PG
```

Arrows show responsibilities and information relationships, **not a mandatory stepwise research algorithm**. The Research Agent chooses investigation actions dynamically; search candidates are not evidence. A result may be withheld, partial, inconclusive or failed.

## Workbench views

```mermaid
flowchart LR
    W[Owner-authorized Research Workbench] --> V1[1. Original conversation]
    W --> V2[2. Accepted CanonicalIntent]
    W --> V3[3. Research decisions and execution]
    W --> V4[4. Research result and citations]
    W --> V5[5. Independent evaluation and publication status]
```

All views must reflect persisted, owner- and version-authorized records, not reconstructed fictional messages. Historical selected runs remain read-only and do not replace the latest attempt.

## Boundaries

- **Agent #1:** understands intent and evaluates fidelity. Application layer commits canonical versions; preserve the current accepted semantic behavior.
- **Application:** tracks intent, controls admission, ownership and result projection; does not infer new canonical meaning from research.
- **Runtime:** durable execution, idempotency, retries, tool/model operation accounting and recovery; domain-neutral.
- **Researcher:** selects skills/tools, inspects original sources and proposes evidence-backed results.
- **Independent evaluator + deterministic publication gates:** separate a research proposal from permission to publish it.
- **Platform IAM:** real DEV authentication/authorization, with separate bearer ingress and signed worker authorization. No local bypass.
- **PostgreSQL:** persists domain/run/evidence state; Dapr workflow state is separate from canonical product state.
- **Cross-cutting:** telemetry, costs, source permissions, privacy/retention, consent, model/prompt/tool versions.

## Implemented versus next

### Cluster 1 engineering integration

The accepted research proposal and independent review remain unchanged. A
downstream `BriefComposer` can compose only eligible evaluated research, followed
by an independent `BriefFidelityReview`; deterministic publication owns the final
commit. Both calls use the existing ModelPort/durable operation and budget gates,
with explicit opt-in approval and at most one revision. They have no tools or
personal memory. No additional agent framework or deployable service is added.

Migration 0018 adds separate immutable final snapshots and composition receipts.
Migration 0019 ensures source-expiry revocation precedes composition-copy purge
within the same controlled retention operation; historic migrations remain intact.
Existing research continues to be revoked on edit. Owner-approved final snapshots
survive edits as original-version history, with minimum licensed evidence lineage;
removal, source rights and the earliest retention deadline remain authoritative.
Definitive source withdrawal installs a replay barrier and invokes existing run
revocation/purge. Ordinary list/detail/source APIs expose readable briefs; the
existing five Workbench views inspect actual composition and publication records,
including up to 20 recent historical final snapshots.

See [the final briefing contract](../contracts/final-briefing-v0.1.md) and
[focused security review](../implementation/cluster1-security-review-v0.1.md).
The owner documented a Cluster 1-only exception to the independent review merge
gate in [PR #78](https://github.com/suyog19/personalized-information-brief/pull/78#issuecomment-6166243089).
This is owner acceptance, not an independent security review or a general policy
change. Latest-head CI/GitHub protections apply; residual review and live semantic
and normal-browser acceptance limitations remain documented.

Implemented: user login and saved needs; Agent #1 with versioned canonical intent; User Understanding and consent controls; on-demand adaptive research; original-source inspection; durable evidence and runs; independent evaluation; gated publication; five-view Workbench.

Experimental: general research reliability, evaluator sufficiency on unseen cases and broader DEV/Validation confidence. One audited supported live run does not establish population-wide quality.

Not yet integrated as full PIB product capabilities: world-change tracking, personalized relevance ranking/proactive updates, broad feedback-driven adaptation.

See [project status](../status/current-project-status.md), [developer setup](../onboarding/developer-setup.md), [core invariants](core-invariants.md) and [architecture/contract precedence](../../AGENTS.md).

## Cluster 2 development candidate

The planning input includes a separately versioned product capability catalogue:
implemented monitoring controls, supported schedules and exclusions, with optional
capabilities reflecting runtime configuration. The existing semantic prompt and
canonical contracts are unchanged; application checks retain execution authority.

Independent research review v0.2 receives the researcher's authorized historical
context as separate attribution evidence. Its input fingerprint binds the history
digest, and storage checks it against the Runtime snapshot. Current facts still
require current observations; existing publication vetoes remain unchanged.

Recurring/bounded monitoring extends the existing monolith. A bounded assessment
mode invokes the reusable fulfilment skill through ResearchExecution and the shared
Runtime/model ledger. PostgreSQL schedule versions, immutable occurrence identities
and transitions drive a bounded ASGI lifespan reconciler. Subsequent investigations
receive separately labelled, owner-scoped historical context. The Research Agent,
independent evaluator, composer/fidelity, immutable final briefs and Inbox remain
the sole investigation/publication path. There is no new planning agent or workflow
engine. The Workbench adds monitoring plans, lifecycle, occurrence/run associations
and accounting/history references. Current programmes require a separate recurring
approval before any automatic paid execution.

Accepted execution controls are an immutable application-owned projection in
`fulfilment_plans` (migration 21), separate from semantic planning Runtime history.
Only cadence, capability/provenance references and authority/version bindings are
projected; no model narratives or source content enter that store. Pause may revoke
and purge execution history without destroying accepted authority. Resume,
dispatch and publication validate that authority independently; intent edits,
removal, expiry and supersession invalidate it. This corrects the real-IAM
pause/retention defect without changing the Research Agent or retention functions.
Deployment and paid acceptance continuation remain separately gated.

Retained research records and evaluation diagnostics have a separate read guard
from execution admission. The former retains owner/version/revocation/retention
and source-rights checks without requiring an active subscription; the latter
keeps schedule/accepted-plan fences on every mutation and paid reservation.
Context-read permission does not grant execution permission or change monitoring.

This is a feature-branch implementation candidate, not Cluster 2 acceptance. See
[the assessment](../implementation/cluster2-recurring-fulfilment-v0.1.md) and
[the contract](../contracts/recurring-fulfilment-v0.1.md) for supported cadence,
DST/recovery policies, lifecycle fences, retained history and review gates.


PostgreSQL application pooling is opt-in and disabled by default. The ASGI lifespan
owns one bounded Psycopg async pool per `Database` and persistent event loop; Dapr
activity loops continue opening one connection per transaction. No Dapr state-store,
telemetry, schema, authorization or reconciliation policy changes are involved.
Configuration, resource limits, shutdown and rollback are documented in
[the implementation report](../../docs/performance/postgres-pooling-implementation-2026-10-18.md).

## Issue #99 TEST composition supplement ? 18 October 2026

The opt-in [eight-user cohort](../quality/eight-user-cohort-v1.md) uses existing
product/knowledge/research application seams on disposable TEST resources. The
synthetic policy and model/tool injections belong to testing only. No production
agent responsibility, canonical meaning, publication authority or retention rule
changes; DEV pooling remains disabled. Execution evidence is not acceptance.

[Model output capacity v0.1](model-output-capacity-v0.1.md) adds opt-in schema-owned ceilings beneath existing Runtime and financial gates, retaining legacy records and publication authority.

Guarded Research model accounting now carries operation-bound, content-free usage
evidence across policy failures. Runtime retains FAILED receipts and settles only
known fees without publishing rejected output; unknown outcomes retain both budget
reservations and block new external work. IAM failure diagnostics are bounded and
exclude request bodies and credentials. This is a local engineering correction,
not deployed DEV behavior or functional acceptance.
[Scope and limitations](../implementation/iam-model-receipt-integrity-v0.1.json).

## Credential management extension in local DEV acceptance

[Provider Credential Management v0.1](provider-credential-management-v0.1.md) provides a provider-neutral SecretStore, encrypted local DEV adapter, metadata-only ADMIN management and per-attempt key resolution. Configuration batches are atomic in PostgreSQL; credential operations retain separate durability/audit boundaries. The page stages LLM selection, provider settings and credentials under one Save Changes action. Revision 96e2f2f was deployed locally with explicit owner approval on 23 October 2026; migration 0044 and real ADMIN/USER checks passed. All providers remain disabled and credentials unconfigured. [Owner-confirmed acceptance evidence](../implementation/provider-credential-management-local-dev-acceptance.md).

The credential extension also routes terminal model bootstrap, research preflight
and local DEV readiness through selected-backend metadata. Actual attempts still
resolve credentials dynamically. The infrastructure verifier guards against losing
the encrypted overlay. [Correction evidence](../implementation/provider-credential-management-blocker-resolution.md).
**F03/F07 acquisition feedback candidate:** existing Research history retains safe
unsuccessful inspection parameters and advisory duplicate identity. Source-derived
menus stay in authority-bearing tool receipts and pass existing owner, retention,
rights and capability fences before bounded model projection (12,288 optional
escaped JSON bytes total). No new execution stage or recovery loop.
[Boundary and compatibility](../implementation/acquisition-feedback-v0.1.md).

**F03/F07 HTML inspection candidate:** existing inspection uses optional pinned
`html-inspection:v0.2` for conservative retained-content priority and selection
before locator caps. Extraction version accompanies result/permit/window offsets;
navigation fills candidate capacity after established leads at both merge sites.
[Fidelity, legacy continuation and tradeoffs](../implementation/html-content-selection-v0.2.md).

**F03/F07 PDF candidate:** optional `pdf-inspection:v0.1` retains the same inspection
action and section interface. Linux-only resource-contained pypdf child extracts
one page; PIB-owned provenance survives observation/permit/window retention and
independent review. No new research pipeline or recovery allowance.
[Bounds and trust assessment](../implementation/bounded-pdf-inspection-v0.1.md).

**F03/F07 capacity candidate:** application-owned `research-finishing-capacity:v0.2`
uses existing live specialization bindings for unpaid future headroom at targeted-gap
admission/dispatch. It declines recovery after the inclusive research-action bound.
Runtime claims, ledgers, independent finishing and the one-pass limit are unchanged.
[Architecture challenge and compatibility](../implementation/research-capacity-v0.2.md).
**5 November 2026 — independent frontend candidate (#145 A):** `consumer/` owns
its React/TypeScript shell, CSS, routing, transport and build. `web` adds a separate
admin entry/artifact over the unchanged admin screens; the legacy entry remains
for compatibility. Both call the existing monolith; consumer uses only IAM and
Product capture routes. No Runtime/agent/backend boundary changes.
[Topology, isolation, verification and rollback](../implementation/consumer-increment-a.md).

**#145 owner-directed Research/Brief follow-up:** consumer Research, paginated
brief history and exact publication deep links use the existing monolith routes.
ETag/admission, run identity, source/retention and publication authority remain
server-owned. No backend or admin changes. [Live versus fixture evidence](../implementation/consumer-research-brief.md).
# Browser session transport candidate

The opt-in `/browser` adapter reuses existing Platform IAM session authority for
the independent consumer. It does not add session storage or alter admin bearer
authentication. See [Issue #143 transport and acceptance gates](../implementation/issue-143-persistent-browser-session.md).
This candidate is not deployed or accepted in real DEV.

**16 November 2026 candidate:** Existing per-run Snapshot scope descriptions may include eligible pinned titles under `snapshot-locator-metadata:v0.1`. Titles are locators, not evidence; source access/replay, search counting and recovery remain unchanged. [Implementation](../implementation/issue-199-snapshot-locator-metadata-2026-11-16.md).

**R1 correction:** The existing execution guard checks admitted title-bearing scopes against current authorized enumeration before/after model attempts and durable replay, including nested funded dispatches. No new metadata state or operation identities. [Correction and verification](../implementation/issue-199-snapshot-locator-metadata-2026-11-16.md#r1-dispatch-correction-16-november-2026).
**18 November 2026 — #225 candidate:** The existing synthesis call now reconciles
accepted requirements, admitted evidence and history under synthesis v0.17;
decision v0.16, World versions and independent review retain their contracts.
Legacy request reproduction and Runtime version fences remain explicit.
[Versioning and verification](../implementation/issue-225-synthesis-consistency.md).
**18 November 2026 — #226 candidate:** The existing correction tail optionally
counts and enforces nested privacy calls. A neutral Runtime post-response child
binding preserves the parent's reservation and original uncertainty fences.
Agent semantics, privacy policy, funding and independent publication authority
remain separate. [Contract](../contracts/research-correction-privacy-v0.1.md).

**#228 corrective candidate:** The technical Research record guard recognizes only
complete SHA-256 values in the four application-owned resource integrity fields.
Timeline and persistence content guards, semantic privacy, Runtime admission and
publication authority remain unchanged. Fixture pooling is test-only.
[Diagnosis and verification](../implementation/issue-228-ci-blocker.md).
