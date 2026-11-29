**29 November 2026 - search query refusal (opt-in, Academic Demo only):** `PIB_RESEARCH_QUERY_REFUSAL=1` pins `research-query-refusal` v0.1 on new demo runs. A search query refused by the privacy guard (secret, payment-like or principal identifiers) then becomes a declined search the agent can rephrase, instead of failing the whole run. Two refusals in a row finish the investigation with retained evidence. In the P4 rerun, the query "... trial 2023 2024 2025 2026 ..." formed a Luhn-valid 16-digit number and failed the run. The guard itself is unchanged, nothing refused is sent, and refused text is never retained. Unit-tested; real-model effect measured with the retrieval batch. [Design](../development/search-query-refusal.md).

**29 November 2026 - inspection host denials (opt-in, Academic Demo only):** `PIB_RESEARCH_INSPECTION_HOST_DENIALS=1` pins `research-inspection-host-denials` v0.1 on new demo runs. When a host's robots policy refuses every page, because it is unavailable, redirected or requires pacing, the denial guard now marks the host's other candidates as blocked (`HOST_PRE_WINDOW`) and declines reads on them without spending a call. A short versioned instruction tells the research agent that a new search from different publishers is usually more useful when everything left is blocked. In the pilot rerun, P4 spent all 5 reads on bmj.com, doi.org, PubMed and OUP pages that were bound to be refused, and never searched again. Robots compliance is not relaxed, and the agent's locked schemas are unchanged. Following robots redirects (doi.org) is left as a team decision. Unit-tested, including a scripted runtime run; real-model effect measured with the retrieval batch. [Design](../development/inspection-host-denials.md).

**29 November 2026 - inspection find (opt-in, Academic Demo only):** `PIB_RESEARCH_INSPECTION_FIND=1` pins `research-inspection-find` v0.1 on new demo runs. The research agent may then add a short phrase to a page read, such as "repo rate". The page reader places the ordinary 6,000-character window at the first literal match and reports where later matches start. In the pilot rerun, the agent saw only the first 15% of a 38,526-character backgrounder, and the passage it needed was further down. The model chooses the phrase and code only locates text, so the reader still does not judge relevance. Storage per read is unchanged. This adds a versioned decision type and guidance for the research agent; its locked base schemas are unchanged, and research-lane review is recommended. Locator misses no longer earn retry credit. Unit-tested, including a scripted runtime run; real-model effect measured with the retrieval batch. [Design](../development/inspection-find.md).

**28 November 2026 - access-challenge recognition (opt-in, Academic Demo only):** `PIB_RESEARCH_ACCESS_CHALLENGE=1` pins `research-access-challenge` v0.1 on new demo runs. A short page that is a CAPTCHA or bot check is then reported as an unavailable read, not as evidence; in the pilot rerun such a page was accepted as an "OK" read of an RBI press release. Nothing is bypassed. The research agent's locked input schema is unchanged. Unit-tested; real-model effect measured with the retrieval batch. [Design](../development/access-challenge-recognition.md).

**28 November 2026 - inspection retry allowance (opt-in, Academic Demo only):** `PIB_RESEARCH_INSPECTION_RETRY_ALLOWANCE=1` pins `research-inspection-retry-allowance` v0.1 on new demo runs. A page read refused by robots, unreachable or too large then draws on the 2 recovery calls, which the demo's sequence-feasibility profile never uses, instead of the 4 ordinary calls. A run like the pilot's RBI request can therefore try another page instead of ending with no evidence. The tool limit of 6, programme, capacity contract, budgets, source policy, review and publication are unchanged, and existing installations need no amendment. Verified with unit tests and a scripted PostgreSQL run; real-model effect not yet measured. [Design](../development/inspection-retry-allowance.md).

**28 November 2026 - quality check fix:** the first real check scored grounding 1 because the judge read page text from the published brief snapshot, which deliberately keeps none. The judge now reads each source's text from the run's retained observations, and the tab warns before a check when text is missing for some sources. Tests now use text-free snapshots like real ones.

**28 November 2026 - on-demand brief quality check (Academic Demo):** published briefs get a **Quality check** tab and a summary line on the Brief tab. On request, Claude Opus 5.5 scores the brief with the digest-locked rubric v0.2 against the evidence frozen with it; results, including invalid and failed checks, are kept as the owner's history (migrations 0078–0079). Calls use a separate Opus-priced budget that an Admin creates and tops up in the tab (owner-approved demo exception; dated entries, USD 1–20 per top-up, USD 100 total), through the existing `LocalAcceptanceBudget`, and an Anthropic-only port independent of the active research provider. Evaluation only: no publication authority. Verified with unit, PostgreSQL (CI) and web tests using scripted models; no real-model check yet. [Design](../development/brief-quality-check.md).

**27 November 2026 - Workbench evaluation excerpts (opt-in, DEV demo only):** `PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS=1` lets Research Workbench owners on a localhost Academic Demo read the retained source excerpts that the passage policy shows as withheld, in the diagnostic view only, so an external brief judge can assess grounding and citations. Default behaviour, ordinary reads and every other redaction are unchanged; the view carries a `workbench-evaluation-excerpts-v0.1` marker. [Design and gates](../development/workbench-evaluation-excerpts.md).

**22 November 2026 - brief judge rubric v0.2 (unpaid):** an 8-request human-scored pilot on main showed v0.1 scored the same empty "cannot answer" brief inconsistently. New `rubric-v0.2.json` (v0.1 kept, digest-locked): N/A for grounding and citations when there are no findings and for recency when no page was read, enforced in code; over-hedging penalized under uncertainty honesty; repeated caveats named under clarity; page-read attempts and outcomes in judge input; optional unverified reference answer (for example a public LLM's answer) used only to spot coverage gaps, with a two-sided comparison. No provider call has been made; judge quality is not yet established. [Tool README](../../scripts/brief_judge_evaluation/README.md).

**21 November 2026 - cross-model brief judge, Phase 1 steps 1 to 5 (unpaid):** `scripts/brief_judge_evaluation/` adds a standalone Claude judge tool: localhost Workbench export, deterministic source and citation metrics, digest-locked rubric v0.1 (eight dimensions, failure-source label), offline request preparation with cost estimates, and a guarded paid `run` (approval reference, ceiling, single attempt, ledger). PIB's own review verdicts are excluded from judge input. No provider call has been made; judge quality is not yet established. [Tool README](../../scripts/brief_judge_evaluation/README.md).

**My documents screen (Ask My Knowledge 2a step 5):** Signed-in users see **My documents** in the top bar when the installation offers the Library (`library: true` in capabilities). One page holds: a question box (all documents or one collection) with follow-ups that keep the earlier scope; the latest answer with numbered citations whose verified quote, document and page/slide/heading are shown inline, the count of removed unsupported sentences, the part not answered, its recorded cost and honest `NOT_FOUND`/`FAILED` messages with the closest passages; the 5 most recent questions with their scope and a "Show all" link (history keeps the last 50); and the document list grouped by collection with Ready/Processing/Couldn't read status, replace-while-searchable notes, rename, replace, delete with confirmation, collection membership, collection create/rename/delete (documents are kept), and upload by button or drag-and-drop, optionally into a collection. The usage line shows Ask My Knowledge calls and dollars used and questions left; Admins get a **Change limit** form (versioned, capped at the shared allowance, with change history and the note that raising it adds no money). Answer history now includes each question's scope. Nothing is sent to an AI until a question is asked; with simulated providers upload and search work and answers say AI is unavailable. Linking documents to things you follow is Phase 2b. Verified with Vitest and TypeScript and in a local simulated-provider browser session; not yet with a real model.
**27 November 2026 candidate.** The qualified Attention path aligns selection, qualification partitioning and Fidelity for incremental updates. A requested no-change or uncertainty acknowledgment can go through ordinary publication with zero displayed findings. The controlled experiment remains Development evidence and real-model validation of the revised prompts is pending. [Root cause, evidence and limitations](../contracts/incremental-brief-communication-v0.1.md)

**PR #270 HTML inspection fix.** Adjacent dates in the Python.org release table reproduced a payment-card false positive. The extractor now preserves the calendar field boundary, and the same inspection window passes the privacy filter on a fresh fetch. A subsequent real-model Research run remains unverified. [HTML inspection contract](../contracts/research-sufficiency-v0.1.md#html-acquisition-selection-v02-optional-admission)

**Ask My Knowledge answer limit (migrations 0070–0071, [design](../architecture/library-answer-limit-v0.1.md)):** Library answers have their own limit inside the shared model ledger: 200 model calls and $10 per installation by default (about 100 questions). Before any model call an answer reserves its worst case (2 calls, about $0.18 at $2/$10 per million tokens) under a database row lock, so concurrent answers never over-admit; a request that does not fit fails with `ANSWER_LIMIT_REACHED` without calling a model, and an unpriced model fails with `ANSWER_UNPRICED`. After the answer the reservation settles to the recorded use; an UNKNOWN charge keeps its full reservation and an admission left open by a crash stays counted, never freed automatically. Admins see and change the limit through `GET`/`PATCH /api/v1/admin/library-limit` (with `expected_version`); it can never exceed the shared ledger's ceilings (`LIBRARY_LIMIT_ABOVE_WALLET`), and every change is appended to a history the serving role cannot edit. Raising the limit is not a refill: it never adds money to, extends, or settles anything in the shared ledger. Academic Demo first-time setup treats the seeded default limit (version 1) as a default, like other seeded Admin settings; a changed limit, history or admission is retained state and is never adopted as a fresh demo. `GET /api/v1/library` reports calls and dollars used and questions left. Search, upload and indexing are unaffected. Verified with unit tests and an isolated PostgreSQL test through the application role; not yet exercised with a real model.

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

**22 November 2026 — Academic Demo model selection.** Administration supplies the OpenAI model for new localhost and `pib-dev` Academic Demo intent and research admissions within the existing tariff ceilings. Retained runs keep their model and the original programme continues to govern expiry and accounting. [Contract and scope](../contracts/llm-provider-selection-v0.1.md#academic-demo-model-selection-v01)

**21 November 2026 — Local demo review report candidate:** The localhost Admin toggle starts off. Opted-in runs show structured review findings, outcomes of recorded revisions, and the final release decision in both demo UIs. The standalone Brief tab can show an eligible Fidelity-rejected draft. [Setup and scope](../development/teammate-demo-setup.md)

**21 November 2026 - Exa site: follow-up (#256 review):** Filters now keep path prefixes (`-site:docs.python.org/2/` excludes only that path), include and exclude filters are sent together, hosts are read only from the start of the operand (a URL inside a query parameter is ignored), quoted operators are left alone, and queries without operators are forwarded verbatim. A manual paid check (USD 0.014) confirmed Exa accepts both filters in one request, honours an exclusion that overlaps an inclusion, and applies path-prefix exclusion.

**21 November 2026 - owner Research progress (proposed):** Ordinary owner Research reads add an allow-listed `progress` timeline (step kind, actor, summary, time; finishing model steps as `propose`/`review`/`brief:compose:N`/`brief:fidelity:N` with latency). Event payloads, queries, identities, prompts, usage and cost are not exposed; restricted source wording is redacted by the existing passage projection. The web Research panel shows always-visible "Research steps" and "Brief writing steps" lists that update with the existing 5-second poll. Workbench diagnostics are unchanged. Needs owner agreement because it widens the ordinary owner projection. [API contract](../contracts/product-api-v0.1.md#owner-research-progress-21-november-2026-proposed).

**21 November 2026 - Exa site: operator fix:** Exa does not interpret Google-style `site:` operators, so a researcher query such as `site:docs.python.org/3.13/whatsnew/3.13.html Python 3.13 ...` returned no candidates. The Exa adapter now maps valid `site:` / `-site:` hosts to `includeDomains` / `excludeDomains` and removes them from the query text; other text is unchanged. The recorded tool query, discovery rights, accounting and the locator-not-evidence rule are unchanged. A manual paid check (USD 0.007) returned 0 results for the original query and 10 `docs.python.org` results after translation.

**27 November 2026 — Cloud Dev:** The hosted `pib-dev` installation serves the unified PIB application. The Cloud Dev launcher enables PostgreSQL connection pooling on every deployment. [Cloud Dev runbook](../deployment/pib-dev-academic-cloud-demo.md)

**Academic Demo UI account features:** The standalone UI adds personalization consent and independent settings, knowledge review and removal, and saved intent edits through the existing product API. [User flows and verification](../../pib-app/README.md#personalization-knowledge-and-intent-edits)

**26 November 2026 — Ask My Knowledge in the Academic Demo UI (branch candidate):** The standalone UI adds My documents, an answer page, a document page and one Watching page, plus a one-step Watch pop-up and the brief checks, using the existing Library endpoints without backend change. Unit-tested with fixtures and checked in a browser against a live-provider demo without a provider key; no paid answer, extraction or comparison was run. [Screens and rules](../../pib-app/README.md#my-documents-ask-my-knowledge)

**Academic Demo 15-minute monitoring candidate:** New local schedules pin the demo planning version and accept intervals down to 15 minutes. Previously saved schedule versions retain their assessment. [Cadence contract](../contracts/recurring-fulfilment-v0.1.md#academic-demo-15-minute-cadence)

**28 November 2026 — Demo monitoring response.** New demo assessments pin a provider schema that requires a recurrence for `FEASIBLE`. The OpenAI adapter carries a priced receipt for a rejected structured response when both usage counts and the dispatch tariff are verified. The existing demo ledger settles that usage while retaining the failed operation. [Contract and offline verification](../contracts/recurring-fulfilment-v0.1.md#academic-demo-monitoring-response)

**Academic Demo manual Research fix candidate:** A completed monitoring assessment could cause Start Research to return a conflict before admitting a manual run. The read and admission paths now use the same manual predecessor lookup, and both UIs submit that predecessor for source-selected starts. [Product API contract](../contracts/product-api-v0.1.md#academic-demo-source-selection)

**Academic Demo Research correction (#244).** A saved, versioned profile admits privacy-screened retained-evidence correction for eligible new runs. The full finishing sequence must fit the per-run and existing shared allowances before dispatch. [Admission and limits](../contracts/research-correction-privacy-v0.1.md#academic-demo-profile).

**19 November 2026** — The Attention contract candidate for #241 permits RECONSIDER for new model proposals. The retained demo report identified cancellation and supersession choices that application validation rejected. Offline schema and scripted workflow evidence cover the control path. Live provider schema acceptance is pending. [Contract and replay behavior](../contracts/attention-obligation-semantics-v0.1.md#model-facing-commitment-authority-19-november-2026).

**19 November 2026 - Research inspection guard candidate (#243).** Ordinary acquisition checks retained denials before dispatch. A versioned feedback projection links safe candidates to denial scope. Scripted decisions and simulated sources exercise the guard, legitimate follow-on windows, and bounded revalidation. Live semantic acceptance remains pending. [Contract and verification](../contracts/research-sufficiency-v0.1.md#inspection-denial-guard-v01)

**#242 quotation pilot:** A live local explanation request exposed an optional source quote that Fidelity correctly withheld. The follow-up pins reviewed exact-source delivery for new pilot admissions. Ordinary working examples can proceed through cited composition and Fidelity with no quotation fields in the model response schemas. [Policy and verification scope](../contracts/final-briefing-v0.1.md#source-bound-quotations-for-242)

**19 November 2026 - shared web discovery:** Fresh Academic Demo setup enables Exa metadata discovery by default. Paid search and model/privacy work consume the same original dollar and call allowance. Existing installations retain their recorded setting until the explicit idle `enable-web-discovery` command; restarts and updates then preserve it. Provider enablement and a stored developer-owned Exa key are still required. No automatic search or provider verification runs during setup. See [implementation and operator procedure](../implementation/shared-demo-web-discovery.md).

**19 November 2026 - Intent Formation recovery (#237):** New admissions reassess clarification attribution, checkpoint candidates and use bounded semantic repair with fresh Fidelity. Both UIs show authorized retained user wording as draft input, classified interruptions and server-offered actions. Staged acceptance revalidates the admitted personalization snapshot; committed receipts remain replayable. Canonical authority, accounting and historical failures remain protected. [Implementation and verification](../implementation/issue-237-intent-recovery.md).

**19 November 2026 - Provider model persistence correction:** Migration 0063 aligns the database constraint with the models already advertised in Administration. Historical settings and Academic Demo programme/model execution guards remain intact. [Evidence, compatibility and rollout](../implementation/provider-model-catalog-persistence-2026-11-19.md).

**18 November 2026 - Local Attention capacity:** The versioned Academic Demo profile raises planning input to 240,000 bytes. Historical profiles remain valid; an explicit protected amendment applies to future admissions. Other limits and all financial/publication controls remain unchanged. [Scope and verification](../implementation/demo-attention-capacity-2026-11-18.md).

**PR #230 privacy CI blocker:** A deterministic admitted-reference collision reproduces the legacy task-output denial. The review candidate changes only technical metadata classification, preserving the original semantic request and every privacy/accounting/publication veto. [Failure, tests and limitations](../implementation/pr230-privacy-ci-blocker.md). The demo remains unchanged.

**28 November 2026 - prompt tidy-up and deterministic checks:** New research admissions use compact decision/proposal prompts v0.19 (`research-compact-prompts:v0.1`) with schemas narrowed to the run's capabilities and two deterministic guards; fixed text per research step fell from 9,417 to 2,310 tokens. One provider-neutral output cleanup now serves all model adapters, failed outputs record their specific validation reason, and mechanical proposal slips (typographic quotes, renamed briefing references) are fixed in code. v0.16 runs are unchanged. Intent Formation v0.14 prompts are supported but not the default. [Changes, evidence and limits](../implementation/prompt-tidy-deterministic-2026-11-28.md).

**18 November 2026 - #223 selected writing candidate:** New qualified Attention-selected briefs use the separately pinned selected-writing v0.1 / Composer v0.16 profile with unchanged Fidelity v0.13 and rendering schema. Exact SEND coverage, qualification arrays, private disclosure boundaries and publication checks remain binding. Effective writing profile is recorded in composition events; historical pins and Attention OFF reader v0.3 remain unchanged. Real-model quality is not established by scripted tests. [Routing and limits](../implementation/issue-223-selected-writing.md).

**18 November 2026 ? #218/#219 integration candidate:** Research decisions pin agent/prompt v0.16 and strategy/inspection skill v0.2. Accepted guidance is hash-verified; v0.15 replay and existing synthesis/review contracts remain unchanged. The offline L11 resource-score uncertainty is retained; hosted verification and independent review are separate gates. [Implementation record](../implementation/research-instructions-218-219.md).

**17 November 2026 - #216 external Research evaluation:** The standalone utility supports individual decisions and retained whole-research results with separate mechanical checks, evidence-cited ordinal scores, private receipts and reproducible comparisons. Explicit cohorts preserve campaign coverage and prevent repeat attempts; owner-only local permissions protect output artifacts. Stabilization leaves the completed private November baseline and judging protocol unchanged. Offline preparation and mocked tests do not establish judge calibration or semantic acceptance. No PIB execution, deployment or paid judging is included in stabilization. [Run instructions and limits](../../scripts/research_decision_evaluation/README.md).

**17 November 2026 ? #212 Composer instruction candidate:** New reader v0.3 admissions use one coherent Composer v0.15 instruction set with unchanged Fidelity v0.16, input and qualified schema. Retained reader versions keep their existing behavior. The latest external candidate passed 10/11 Development cases; full-corpus acceptance remains unproven. A portable, offline-by-default evaluator is included. [Implementation, evidence and limits](../implementation/issue-212-composer-instructions-2026-11-17.md).

**16 November 2026 CI headroom:** The owner authorized 15-minute Dapr Runtime shard timeouts after PR #207's shard 2 passed 50 tests but exceeded its former whole-job deadline. Tests, required checks and application behavior are unchanged. The two Fidelity fixture failures and inherited #206 recovery defect remain separate blockers. [Current CI policy](../development/ci-execution-policy.md).

**16 November 2026 local candidate:** The #205 mapping clarification uses reader v0.2 / Composer v0.14 / Fidelity v0.16 for new admissions, preserving qualified schema v0.2, legacy requests and all independent publication vetoes. Local engineering evidence is separate from pending real-model calibration. [Scope, checks and limits](../implementation/fidelity-optional-qualification-mappings-2026-11-16.md).

**16 November 2026 candidate — #191:** The combined web application exposes an authorized “Read published brief” link, labels the unchanged summary and moves complete uncertainty/unanswered sections before findings. Scripted desktop/mobile verification is distinct from the pending combined real-model evaluation. [Implementation receipt](../implementation/issue-191-brief-reading-implementation-2026-11-16.md).

**16 November 2026 candidate ? #198/#200:** The versioned all-findings Composer/Fidelity path accepts optional authorized presentation guidance on already-bound Research runs. Consent, replay, publication and qualification guards remain binding; real-model benefit is pending. [Implementation](../implementation/issue-198-200-implementation-2026-11-16.md).

**15 November 2026: PR #196 CI scheduling correction.** Two shard-0 deadline cancellations exposed stale duration estimates and unbudgeted serial operator work. A CI-only correction refreshes module estimates and reserves operator capacity; tests, receipts, gates and runner limits remain mandatory. #196 still needs its own latest-head Foundation pass. [Evidence and remaining gates](../implementation/pr196-ci-scheduling.md).

**15 November 2026: #194 complete initial-baseline follow-up.** Owner-revised T0 means the initial frozen evidence opportunity, with truthful mixed publication/revision/capture dates. A new immutable release contains all 18 selected sources (6/6/6), preserving the original eleven-source release and Cedar. Fresh setup selects the complete release automatically; retained installations keep their existing authority and settings. No retrieval algorithm, Agent or Runtime change. [New ingestion, verification and setup report](../implementation/issue-194-t0-complete.md).

**15 November 2026: Issue #194 partial T0 baseline ? HOLD.** Eleven of 18 selected sources are licensed, historically pinned and frozen (6 Python, 5 AI, 0 cricket). AI-04 and six amended cricket records remain blocked. Dedicated fresh-demo setup can prepare this exact subset through existing source-policy/witness services; no retained demo is upgraded. Engineering checks do not establish semantic quality or complete three-area acceptance. [Source ledger, release hashes and verification](../implementation/issue-194-t0-ingestion.md).

**15 November 2026: #193 ten-user foundation candidate on draft #192.** Exact reviewed synthetic profiles import through the existing owner/consent/generation store without model dispatch; persisted verification and safe reset retain independent receipts and tombstones. Optional matched consent and interest copies remain separate. Combined engineering evidence is recorded in the [acceptance report](../implementation/issue-193-combined-demo-verification.md); no semantic effectiveness or Epics #188–#191 implementation is claimed.

**15 November 2026: Epic #187 pre-merge engineering review.** [Draft PR #192](https://github.com/suyog19/personalized-information-brief/pull/192) contains the local snapshot pilot and the reproduced evidence-read race repair. Additional critical SQL recovery/isolation/source-policy tests and post-fix clean-demo/browser journeys passed. [Engineering assessment, skip audit and recommendation](../implementation/epic-187-premerge-engineering-review-v0.1.md). Genuine-model acceptance and the ten-user seeding extension remain separate; no merge or deployment occurred. [Original pilot evidence and deviations](../implementation/epic-187-snapshot-pilot-v0.1.md).

**15 November 2026: Epic #187 G0 proposal.** Read-only investigation and a minimum
snapshot-library/search/replay design are recorded for owner review. No capability,
source admission, running DEV configuration or acceptance status changed.
[Findings, proposed design and review decisions](../development/epic-187-g0-design-v0.1.md).

**14 November 2026: CI ten-minute target candidate.** Verification is partitioned into six PostgreSQL and three Runtime shards with separate browser/recurring/cohort jobs, all required by Foundation. Exact-once manifests preserve every current test and retained attempts. Peak parallelism is 14 and the configured Foundation ceiling is 111 runner-minutes (previously 119). Hosted elapsed-time verification remains pending. [Design and evidence](../development/ci-ten-minute-target-v0.1.md).

**14 November 2026 — Teammate setup candidate.** `pib-local.py setup` prepares `main` by default, starts the existing demo and reports credential readiness without provider calls. Windows/macOS instructions, retained settings, explicit branch/update behavior and failure safeguards are implemented. [Guide](../development/teammate-demo-setup.md) · [verification and platform limits](../implementation/teammate-demo-setup.md). This source candidate is not yet published on `main`.

**14 November 2026 — #184 academic demo implementation candidate.** `python dev.py up --demo` initializes an empty isolated localhost installation and enables email-only USER/ADMIN login with live providers. Existing privacy, Research review, publication and inclusive accounting remain. The owner reported successful manual testing and authorized a ready PR; merge and deployment remain separate. [Design](../architecture/academic-demo-mode-v0.1.md) and [verification evidence and limits](../implementation/academic-demo-mode-verification.md). Earlier entries below describe historical baselines.

**12 November 2026: unpaid local recovery extension.** Eligible qualified partials can opt into gap-recovery v0.3 with existing bounded acquisition/sequence dependencies. Source-neutral locator guidance is separately pinned. [Implementation and verification](../implementation/qualified-gap-locator-v0.3.md); hosted verification, deployment and paid acceptance remain unauthorized.

**11 November 2026: DEV capacity update candidate.** Versioned USD4 cloud authority and optional programme-bound initial/recovery tool quotas support the owner's separately approved 2M token amendment. A deterministic PostgreSQL regression also corrects a false privacy rejection of complete generated original-review references, preserving content checks and financial refusals. No recovery result or deployment acceptance is implied by configuration. [Scope and checks](../deployment/pib-dev-capacity-2m.md).

**11 November 2026: fresh DEV testing configuration.** Owner-scoped recovery admission and smaller versioned funding partitions support an explicitly authorized fresh DEV programme. Historical financial obligations must remain in the retired installation; defaults and publication safeguards remain unchanged. See the [fresh DEV procedure](../deployment/pib-dev-fresh-testing.md). Deployment and live acceptance remain separate evidence.

**11 November 2026: #168 Phase 2B local candidate on merged #172/#173 main.**
Reviewer-driven bounded acquisition now integrates the existing optional remedy
and sequence-feasibility contracts. Default/live admissions remain inactive;
#168 stays open. Unpaid local verification, exact revision, remaining limitations
and the hosted/merge recommendation are recorded in the
[consolidated report](../implementation/issue-168-phase2b.md).
Publishing a charge-bearing PR requires fresh monitored CI authorization.
Earlier entries below are historical checkpoints, including #173's initial failure.

**11 November 2026: #169 approved conditional-lookahead implementation candidate.**
#172 Phase 2A merged into main at `6e5c2e8`; this work builds on that revision.
The new optional sequence pin reuses gateway quotes and both existing financial
boundaries. It refuses unaffordable/unknown optional starts while retaining exact
receipts and the independent veto. It holds no future funds. Profile prerequisites,
measured synthetic false refusals, real PostgreSQL/Dapr evidence and adverse runs
are in the [implementation record](../implementation/issue-169-sequence-feasibility.md).
Defaults/live configuration and acquisition remain unchanged. Independent QA,
exact-head hosted Foundation and merge remain separately gated; #169/#168 stay open.
PR #173's first hosted Foundation run failed. Local corrections bind generated
privacy metadata to actual content/authority; they do not relax the general scan.
The latest local evidence and clock instability are in the implementation record.
No corrected head has been pushed. Earlier entries below are historical checkpoints.

**11 November 2026: #168 Phase 2A source candidate.** The owner recorded design GO
at proposal `e4d8230` for an inactive opt-in classifier, route/checkpoint plumbing
and synthetic validation. Implementation preserves PREMATURE evidence-sufficient
representation repair, current URL permissions and one shared opportunity.
Permitted missing-evidence leads still close FEASIBILITY_UNAVAILABLE: #169
integration and independent implementation QA remain required before activation.
The default pin remains absent; #168 remains open.
[Source contract and verification limits](../implementation/issue-168-phase2a.md).
No live calls, configuration, deployment, merge or paid acceptance.

Historical **11 November 2026: #168 recovery routing proposal; implementation gated.** The
[owner decision packet](../implementation/issue-168-recovery-routing-proposal.md)
maps actual optional-v0.2 routing and proposes separate retained-only, bounded
acquisition and blocked outcomes. Owner HOLD comments are addressed in a revised
proposal: PREMATURE representation repair, URL-specific ADMIN_PUBLIC authority
without exhaustive locator membership, and inert #168 control paths before #169
feasibility integration. The 197 focused baseline tests and executable regression
pair pass; new routing is not implemented. Gate A awaits owner contract approval,
independent challenge and the #169 feasibility decision. Documentation-only draft
publication is owner-requested. No live calls, DEV changes or deployment.

**11 November 2026: #165 engineering validation.** ACTIVATE now requires an exact
already-staged revision; ENROLL retains its explicit baseline import. Positive and
negative tests, restored release-entrypoint checks, clock diagnostics and unchanged
baseline comparisons are recorded in the [validation follow-up](../implementation/issue-165-validation.md).
The latest actual Foundation jobs and owner review determine code merge readiness;
cloud backup/control-store continuity remains required before live activation.
No merge, deployment, source-policy activation or paid evaluation occurred.

**10 November 2026: #165 Phase 2 source implementation.** The revised design was
approved at `1c291d6`; additive migrations 0060/0061, immutable grant/policy versions,
explicit operator activation, retirement versus revocation and independent restore
witness checks are implemented on the feature branch. New research contexts reflect
the three actual public-source flags and omit routine locators when all are ON.
The implementation preserves original programme/launch/capacity and accounting
records. [Actual tests, measurements and release gaps](../implementation/issue-165-implementation.md)
remain distinct from deployed behavior and semantic acceptance. No merge, rollout,
NOAA retirement, live configuration/flag change or paid evaluation was authorized.

**8 November 2026: approved deployment stopped before fencing.** The reviewed
tool falsely classified the approved frontend unit test as production. Source
hashes match; no image build, service handoff or financial mutation occurred.
The classifier correction preserves exact archive verification and requires a new
approved tool revision. [Execution detail](../deployment/pib-dev-populated-upgrade.md).

**8 November 2026: populated cloud upgrade preparation.** PR #163 now integrates
the assessment with an [operational DB/file fence, drain and rollback procedure](../deployment/pib-dev-populated-upgrade.md).
The USD0.255726 terminal obligation remains unchanged. No live deployment or
financial mutation occurred; execution awaits owner approval and final CI/review.

**8 November 2026: #161 Admin discovery source implementation.** Admin diagnostics
can select all eligible owners in the exact authenticated tenant, or an exact
Platform userId, with independent server title/reference search. Bounded need and
journey discovery orders by recorded attempt start, with disclosed recorded-time
fallbacks. Chronological events, capture gaps and separate accounting remain.
Original reads audit the actual Admin and enforce the record owner's existing
retention, erasure, consent, rights and restore gates. Ordinary USER access stays
owner-only. No migration, IAM change, provider call or deployment accompanies this
source work. The older deployed-scope observations below remain historical.
[Contract](../contracts/dev-llm-execution-explorer-v0.3.md) and
[verification matrix](../implementation/issue-161-admin-explorer.md). PR #162
independent agent reviews identified and corrected same-reference owner selection
and journey-title defects; see the [review disposition](../implementation/issue-161-independent-review.md).

**8 November 2026: PR #160 source integration under final review.** See the
[owner readiness report](../implementation/pr160-owner-merge-readiness-20261108.md)
for deployed/candidate revisions, actual Platform patch, later regular User
acceptance and source versus operational gates. No new deployment or paid
acceptance is part of this review. Dated findings/balances below are historical.

**7 November 2026: capacity correction deployed at `e13e840`; paid providers re-enabled.**
The existing ten-second health command imported much of PIB afresh, consuming
11.184 CPU-seconds in one measurement versus 0.350 for the final standard-library
probe. The reviewed backend-only handoff preserved every image ID, the other six
service processes and financial/secret/settings witnesses. All seven services are
healthy; credits rose from 0.104380 to 0.582344. Only OpenAI/Exa were re-enabled.
No resize or surplus-credit billing was used. Real Admin Consumer access to the
regular User's brief was denied; the User's session/brief restored after refresh.
Admin-owned monitoring and request/response original inspection now work. A broader
real run completed using 229,754 tokens and settled USD0.626052, with no new hold.
It was withheld because review required an inspected-source binding for the
educational/non-advisory presentation requirement, despite recognizing the proposal
met that requirement. This conservative review limitation was not bypassed.
Final Admin index: 87 lifecycle events, GAPS_PRESENT, 17 process capture failures;
complete diagnostic capture remains PARTIAL. Durable outcome/accounting is retained.
Current provider totals: USD1.237950 settled plus USD0.313044 historical holds,
USD1.550994 inclusive exposure. Earlier amounts below are historical checkpoints.

**7 November 2026: the personal-use journey passes; operations remain PARTIAL.**
At the `a72ce82` publication checkpoint, real Admin/User login, encrypted credentials, OpenAI calls,
Exa discovery and original-source inspection produced a validated SUPPORTED
completion, independent review, composition/fidelity checks and a published brief.
Consumer navigation away and reopening succeeded. The 500,000-token amendment is
live. Two earlier TOKEN_LIMIT failures and USD0.313044 holds remain retained;
total provider settled cost is USD0.567976 (USD0.881020 inclusive exposure).
Natural expiry is owner-deferred; populated cold restoration remains unproven.
Current database readback proves tracing is enabled: 26 invocations, 143 lifecycle
events and 44 retained payloads. The Admin trace index is owner-scoped; an empty
view for a different account does not imply capture is disabled. A known Admin
accounting presentation discrepancy remains; durable ledgers are authoritative.
[Current scope](../deployment/pib-dev-personal-use-20261107.md).

Historical checkpoint: **6 November 2026: private empty pib-dev installed and verified.** Draft #160 includes the accepted #155 source. Public authentication, workload IAM changes and funded execution remain gated. [Phase 2 evidence and operating limits](../deployment/pib-dev-phase2-report-20261106.md).

**7 November 2026: personal-use preparation, not acceptance.** Existing host health,
retained state and encrypted off-instance backup pass; EC2 safely stopped. Actual
Identity-only Platform preview is ready/unexecuted. Narrower IAM, governed live
activation and public Consumer source are candidates, with real IAM/provider/user
acceptance pending. [Exact evidence and decision](../deployment/pib-dev-personal-use-20261107.md).

Phase 3 backend credential confinement is prepared offline; no IAM change applied.
[Exact IAM/private-smoke decision](../deployment/pib-dev-phase3-iam-approval.md).

**5 November 2026: evaluator checkpoint-reference candidate.** New optional Research
admissions constrain checkpoint identities to offered observed actions; legacy pins
retain the previous schema and independent publication vetoes remain unchanged.
[Scope, versioning and verification limits](../implementation/research-checkpoint-references-v0.1.md).
No paid retest, deployment or consumer acceptance is claimed.

**5 November 2026: Admin UX modernization Increment 1 candidate.** The frontend
separates LLM Providers, Capabilities and Trace Settings from the execution explorer.
Tracking-bound and unbound execution views retain exact attempts, pagination limits,
raw artifact fidelity and existing authorization. Financial totals remain incomplete;
no accounting correction or #134/#137 acceptance is implied. Owner review and rollout
remain pending. [Implementation and deterministic evidence](../implementation/admin-explorer-increment1.md).

**4 November 2026: #134 persistence correction pending review.** Fresh DEV acceptance
published three briefs but captured no raw trace bytes under the serving login.
The targeted 0059 lock-only correction preserves restore authority and adds actual
app-role coverage. [Evidence and limits](../implementation/issue-134-trace-persistence-privileges.md).
No rollout or paid retest has occurred; #134 live acceptance remains HOLD.

**4 November 2026: owner-corrected DEV full-fidelity trace candidate.** Raw HTTP model bodies survive PIB privacy/validation/evaluation rejection. Transport credentials stay excluded; owner access and explicit retention remain enforced. Additive migrations 0055-0058 are uninstalled. [Impact, verification and limits](../implementation/issue-134-dev-full-fidelity.md). Production policy remains separate.

PR #136 targeted follow-up corrects shared-conversation financial fanout, non-durable capture eligibility and payload CPU timeout coupling. Diagnostic faults remain isolated from PIB execution. [Findings, deterministic evidence and limits](../implementation/issue-136-targeted-followup.md). No deployment or owner acceptance.

**4 November 2026: issue #134 engineering candidate.** DEV execution tracing captures final provider arguments and original response bytes under centralized whole-artifact privacy and retention controls. Dedicated Admin views expose chronology, gaps and authoritative financial projections. Deployment, real-IAM/provider acceptance and merge remain unrun. [Evidence and limitations](../implementation/issue-134-execution-trace.md).

**4 November 2026: F03/F07 Correction 6 candidate.** New optional Research admissions receive a bounded view of prior claim, qualification and independent-review relationships during retained-evidence correction. Root Runtime versions and legacy requests remain unchanged. [Contract and verification](../implementation/research-correction-context-v0.1.md). Live semantic acceptance remains pending.

**3 November 2026: F03/F07 Runtime admission correction.** Root versions match merged main; new capacity and stable-reference behavior use existing immutable optional Research pins. Historical root-v0.2 fixtures retain an isolated compatible reader. [Support boundary and verification](../implementation/runtime-admission-compatibility-v0.2.md). No deployment or browser acceptance is claimed.

**3 November 2026: F03/F07 stable gap-reference candidate.** Recovery v0.2 selects requirements by review-bound identities and records truthful closure. Legacy requests and independent publication authority remain unchanged. [Scope and verification](../implementation/evidence-gap-references-v0.2.md). Focused browser acceptance remains pending.

**3 November 2026: Product Track consolidation.** The source-matched browser A/B pair
published both supported briefs with Research Review/Fidelity acceptance and saved
readback after reauthentication. No demonstrated personalization benefit; unequal
correction paths prevent causal attribution. The canonical
[product follow-up register](../product/product-reliability-and-personalization-followups-2026-11-03.md)
records F01-F07 as post-merge work, with evidence, limits and acceptance criteria.
Integration review and current-head CI remain separate gates; no merge is claimed.

3 November 2026 local acceptance: bounded IAM recovery verified; two qualified partial A/B publications survived reauthentication. Personalization benefit remains inconclusive because Ray evidence was unavailable and execution paths differed. See [implementation evidence](../implementation/iam-checkpoint-continuation-20261103.md).

Local IAM-continuation candidate: [bounded waits and preserved operations](../implementation/iam-checkpoint-continuation-20261103.md). Existing failed runs remain terminal; generic 429s require diagnosis.

**3 November 2026: User Knowledge privacy diagnostics candidate.** Opt-in fixed reason categories preserve the existing privacy rules and active-ledger no-replay fence. [Scope and verification](../implementation/knowledge-privacy-diagnostics-20261103.md).

**3 November 2026: browser-first knowledge entry candidate.** Add information reuses reviewed owner correction without enabling learning/use. Pre-write privacy vetoes are explicit; all authority and review gates remain binding. [Boundary note](../implementation/browser-first-knowledge-entry-20261103.md).

**3 November 2026: qualified-delivery local candidate.** Explicit qualification renderings retain independent Fidelity and source-wording vetoes; one producer reference correction and one durable evidence-gap follow-up reuse existing admission and publication controls. Legacy schemas remain pinned. [Implementation, review and precise limits](../implementation/research-reliability-qualified-delivery-20261103.md).

**2 November 2026: Round 2 audit-recovery candidate.** One versioned independent audit correction can repair missing inspected-evidence bindings while preserving prior negative judgments and all publication gates. Finishing capacity includes the extra call; uncertain paid operations remain ineligible for retest. Local verification and remaining contract conflict are recorded in the [implementation note](../implementation/product-reliability-round2-20261102.md).

**2 November 2026: Source-response diagnostic correction (offline).** Runtime retains explicit validation denials, timeouts and unknown failures separately; no unvalidated content or automatic redispatch is permitted. Existing denial code and known-charge settlement remain intact.

**2 November 2026: Product recovery continuation candidate.** Existing frozen-prefix budget continuation can be configured explicitly for new operations without releasing uncertain charges. Typed HTTP diagnostics identify provider recovery conditions; automatic paid replay and provider switching remain prohibited. [Scope and verification](../implementation/product-recovery-provider-continuation-20261102.md).

**2 November 2026: Product Track capability-save correction (local candidate).** A Strict Mode regression reproduced the capability form remaining disabled without sending its save. Request controllers now belong to each effect setup; session changes still abort outstanding saves and ignore late responses. The focused regression and a Chrome/Vite development-browser witness pass. Integrated live brief delivery and independent code review remain unverified; no remote promotion is claimed.

**27 October 2026: LLM provider selection (#129) implemented and verified locally.** Reviewed runtime `7a4d5ef` is installed at schema revision 51. Independent Gate A PASS; 3,141 Python tests pass, with relevant PostgreSQL/Dapr/UI/browser evidence recorded. Real authenticated Admin switching and the approved three-model comparison are complete: 26 attempts, USD 0.787890 completed-call settled + USD 0.354310 held. OpenAI and Opus passed 7/7 controls; Sonnet passed 5/7, with two production-reference failures withheld. A further USD 0.071262 usage-implied failed fee is nested within the holds, pending reconciliation. OpenAI is restored; all prior reservations remain held. Formal owner acceptance, latest-head hosted CI and merge are separate and unclaimed. [Acceptance matrix, revisions, costs and limits](../implementation/issue-129-llm-routing.md).

**26 October 2026: capstone integration candidate.** Consolidate completed, validated
boundary resilience on current `origin/main`; defer new productization, agents,
architecture and supervisory intelligence. Owner merge approval and hosted checks
remain outstanding. A reported delivered brief is not recorded live acceptance.
[Exact reconciliation and verification](../quality/reports/capstone-integration-20261026.md).

**26 October 2026: team PR policy.** All five collaborators can create, review
and merge PRs. `main` requires a PR and the latest-head Foundation gate, including
for administrators; approvals are optional. `.github/CODEOWNERS` requests all five
collaborators for ready PRs. See [contribution policy](../../CONTRIBUTING.md).

**26 October 2026: subsequent Composer/publication recovery candidate.** Live run
`res_14662a8447dea7a317c4b998f2747ad9` passed semantic reviews but final publication
was withheld by source-passage rights. A local candidate adds bounded rewording and
fresh Fidelity review while retaining the authoritative veto and atomic final outcome.
[Source, verification and limits](../quality/reports/composer-publication-recovery-20261026.md).
Installed in local DEV as `09003c0` by owner authorization; no paid rerun, live
acceptance or NFR promotion. [Deployment checks](../quality/reports/composer-publication-deployment-20261026.md).

**26 October 2026: research-to-brief resilience reviewed and installed locally.** Focused corrections
and deterministic regression evidence are recorded under the existing QE plan.
Existing DEV is ready for owner fresh-need testing; no live semantic/manual
acceptance, NFR promotion, merge or push. Existing expiry cleanup purged expired
source content during restart; financial/canonical/World records were preserved.
[Exact revision, preservation exception and manual guide](../quality/reports/e2e-resilience-closure-20261026.md).

**25 October 2026: World review authority handoff.** New research admissions give
synthesis and independent review the same application-allocated World identity pool.
Allocation is not evidence or publication permission; unauthorized IDs and independent
vetoes remain blocked. Date-only source timestamps require an explicit precision
qualification. [Diagnosis, verification and local deployment](../implementation/world-review-authority-v0.1.md).

**25 October 2026: discovery metadata recovery.** Optional metadata problems and
malformed individual search results are isolated so usable candidates can continue
through normal research. No charge replay or new live research is triggered.
[Scope, tests and local DEV deployment](../implementation/discovery-metadata-recovery-v0.1.md).

**25 October 2026: approved-qualification rendering.** The versioned composer handoff
includes selected findings with their reviewed applicable qualifications. Independent
fidelity and excluded-information publication vetoes remain mandatory.
[Scope, verification and local DEV readiness](../implementation/approved-qualification-rendering-v0.1.md).
Existing local DEV is healthy and ready for the owner UI test. Active aggregate
authority is USD 9.769042 at USD 3/run; recurring monitoring remains OFF. No paid
research was started by this deployment.

**25 October 2026: owner-approved funding successor active in local DEV.**
USD 5 additional authority plus USD 0.390274 carried balance provides USD 5.390274;
per-run ceiling is now USD 3. Other diagnostic limits stay unchanged, historical
reservations remain held, and recurring monitoring stays OFF. No paid run started
by activation. [Exact scope and verification](../implementation/bounded-research-correction-v0.1.md#additional-owner-funding-and-usd-3run-25-october-2026).

**25 October 2026: bounded research correction v0.2.** New admissions can use one
retained-evidence correction with complete cited objections, fresh independent review
and explicit resource admission. Publication and financial safeguards remain mandatory.
[Implementation, verification and local deployment](../implementation/bounded-research-correction-v0.1.md).

**25 October 2026: research diagnostic profile locally deployed by owner request.** Existing ResourceLimits
provide a temporary 20-call/500k-token envelope at unchanged USD 2/run. Finishing
headroom now covers enabled composition attempts and research provider timeout
follows configuration. [Validation and owner authorization boundary](../development/research-e2e-diagnostic-v0.1.md).
All six DEV services are healthy. The owner saved Recurring monitoring OFF and will
trigger the UI test; no live outcome or final browser acceptance is claimed.
Historical charges and the unresolved October 24 reservation are unchanged.
The first live diagnostic run failed TOKEN_LIMIT before synthesis, with four retained
observations, USD 0.258460 settled and USD 0.368622 unsettled. Owner requested the
500k successor; only USD 1.372918 of the same USD 2 authority is carried forward.
No paid retry was triggered by the token update.

**24 October 2026: PR #125 integration remediation is locally clean; HOLD hosted timing.**
All 27 reported failures and 11 previously unfinished cases pass. The full local
PostgreSQL/Dapr suite completed 626 PASS / 1 opt-in SKIP in 38m17.50s, with no unknown
outcomes. No production code, migration or workflow changed. The measured local
runtime does not establish margin for the existing 30-minute hosted job; any
workflow partition or further hosted cycle needs separate owner authorization.
Experimental Attention remains quarantined and Feedback effectiveness unproven.
[Local correction and timing evidence](../implementation/epic117-pr125-integration-remediation.md).

**24 October 2026: Epic #117 remaining Admin controls, local engineering checkpoint.**
Stories #121-#124 extend the existing facility to nine default-OFF controls.
Supported World/Attention paths, consent-bound personalization and feedback
adaptation have current backend admission/use/write fences. Historical records,
feedback capture, actual financial receipts and optional-feature-independent
research are preserved. Targeted real Dapr recurrence/restart and fresh/pre-epic
PostgreSQL checks are included. Experimental Attention v0.1 is still quarantined;
Cluster 5 benefit/functional limitations remain. No real-model acceptance, owner
acceptance, deployment or merge readiness is inferred.
[Current engineering evidence](../implementation/epic117-remaining-admin-controls.md).

**24 October 2026: Epic #117 local implementation and unpaid acceptance.** Shared PostgreSQL/API/UI
settings and #119/#120 execution gates are implemented locally. #118 now includes
global-only bounded acquisition, all-eight-combination API/DB tests and current
PostgreSQL content-write fences. Focused Chrome acceptance covers source ON/OFF,
factual composition, scheduled completion and preservation of owner lifecycle states.
The owner approved separate internal retention and passage display; retained
evidence supports factual cited briefs with copied-passage withholding. This is a
local candidate for owner review. Synthetic engineering fixtures
and browser checks do not constitute real-model acceptance. No PR, hosted CI, push, merge or deployment.
[Scope, tests and remaining work](../implementation/epic117-admin-capability-controls.md).

**23 October 2026: PR #116 final local remediation; HOLD MERGE.** Existing-installation
upgrades now require `up --build`. Independent platform and security agent reviews
and actual synthetic browser acceptance identified and corrected a pre-existing
cross-session unsent-draft disclosure, with owner approval. Final candidate hosted
CI remains unauthorized/unrun; the earlier integration timeout remains unresolved.
[Final engineering report and evidence](../implementation/pr116-final-remediation-review-v0.1.md).

**23 October 2026: launcher personalization setup increment (local work).** Explicit
installation-scoped knowledge initialization, invalidation and unpaid wiring checks
extend the existing launcher. User consent remains separate from model execution;
privacy, restore, IAM and financial contracts are unchanged. This increment is not
a new semantic acceptance or authorization for paid calls. See the
[setup procedure](../development/developer-quickstart.md#personalization-setup-no-paid-calls).

**23 October 2026: local developer experience v0.1 OWNER FUNCTIONALLY ACCEPTED.**
The owner accepted implementation `14fdaf9e41e1a29522e96e4a3b3c5106ee4c9115`
and authorized publication plus one latest-head Foundation/Onboarding cycle up to
USD 0.45. [Accepted scope, witnessed verification and preserved limitations](local-developer-experience-owner-acceptance-2026-10-23.md).
Implementation behavior is unchanged; hosted verification and separate merge review
remain pending. Earlier pending-owner entries below are historical.

**23 October 2026: local developer review corrections, owner acceptance pending.**
The reset/up race is locked across prompts and Docker work; UID/GID 10001 accounting
preflight, compatibility rejection and actual frontend proxy smoke are implemented.
[Independent review, executed platform coverage and acceptance procedure](../implementation/local-developer-experience-review-corrections-v0.1.md). No push, merge or owner DEV change.

**23 October 2026: local developer experience v0.1 candidate; owner acceptance pending.**
`python dev.py up` reuses the existing stack in a separately owned local Compose
project and serves synthetic Admin/User login plus provider administration without
AWS or keys. Vite runs in Docker with source hot reload. Model-backed workflows are
explicitly unavailable in simulation. Existing encrypted SecretStore provisioning,
migrations, durable accounting and real IAM/provider controls remain authoritative.
[Quickstart](../development/developer-quickstart.md).

**21 October 2026: Provider Administration privilege correction.** Additive migration
0043 and final bootstrap restrictions protect configuration identity, immutable
audit and read-only prototype receipts. [Correction and actual-role evidence](../implementation/provider-administration-privilege-correction-v0.1.md).

**21 October 2026: minimal Provider Administration engineering candidate.**
PostgreSQL governs provider enablement and OpenAI model selection without redeploy.
The configured budget is persisted but **not yet enforced**, per owner decision.
Existing financial mechanisms, publication and source-rights controls remain intact.
[Implementation and verification](../implementation/provider-administration-v0.1.md).
No new capability ID/status promotion, paid provider run, DEV deployment or merge.

**21 October 2026: Cluster 7 development scope OWNER ACCEPTED; integration review pending.**
Source Directory AC1–AC6 are explicitly owner accepted within controlled TEST scope,
including inconclusive effectiveness. All eleven RES acceptances remain unchanged.
Default directory enablement stays OFF. Recorded input overhead of 75.9% with no
measured benefit remains a future optimization/effectiveness follow-up. Simulated
models/providers/sources/identity limit the evidence. Historical USD0.255768 financial
uncertainty and the unproven IAM incident cause remain separate and unresolved.
Workbook reconciliation requires no change: 78 existing capabilities, 46 Complete,
22 Partial, 10 Not Started; all eleven RES already Complete, no directory capability ID.
[Owner closure and integration stop](../implementation/cluster7-development-owner-accepted-closure-2026-10-21.md).
No paid execution, hosted CI, deployment, push or merge. Earlier entries are historical.

**21 October 2026: Source Directory controlled acceptance evidence; owner review pending.**
AC5 controlled observations and AC6 interactive browser witness passed in a USD0
matched TEST comparison. Both arms had equal coverage, citations and operations;
enabled guidance increased recorded input context. Effectiveness is inconclusive,
default remains OFF, and owner review/final closure are pending. The authoritative
workbook and existing RES acceptances are unchanged.
[Report](../quality/reports/source-directory-controlled-acceptance-2026-10-21.md).
Earlier dated entries below are historical.

**21 October 2026: RES-02/07/08/10/11 formally OWNER ACCEPTED: Complete.**
Acceptance is limited to the approved controlled development scope, using the actual
TEST browser witness and supporting integration evidence. Models/providers/sources/
identity were simulated; live semantic effectiveness remains unmeasured. Workbook:
46 Complete, 22 Partial, 10 Not Started (78); Research & Evidence: 11 Complete.
[Owner decision, accepted limitations and exact workbook reconciliation](../implementation/cluster7-res-owner-accepted-closure-2026-10-21.md).
Source Directory AC5 effectiveness and AC6 manual directory browser demonstration
remain independently outstanding; default enablement remains off. Historical
USD0.255768 reservation/IAM incident and unrelated capability statuses are unchanged.
This acceptance authorizes a local commit, not paid execution, push, merge or deployment.
Earlier dated entries retain their original engineering/acceptance state.

**21 October 2026: Cluster 7 RES controlled browser witness passed; owner review pending.**
An isolated TEST browser journey and eligible same-item repeat retained both original
scorecard accounts, corrected 10-run result, citations, independent evaluation, fresh
inspection lineage and exact historical specialization attribution. Models/providers,
identity and monetary receipts were simulated; external spend USD0. All five RES
capabilities are recommended Complete for owner review within that bounded scope;
the workbook remains Partial and formal closure is not declared. Source Directory
AC5/AC6 remain separately outstanding.
[Actual results, limitations and evidence](../quality/reports/cluster7-res-controlled-browser-v0.1.md).

**21 October 2026: Cluster 7 bounded engineering implementation OWNER ACCEPTED.**
RES-02/07/08 remain Partial; RES-10/11 move from Not Started to Partial. Source
Directory is engineering-verified, with AC5 effectiveness and AC6 mandatory manual
browser verification still outstanding. No capability is promoted to Complete.
[Acceptance scope, revision, evidence and remaining gates](../implementation/cluster7-engineering-acceptance-2026-10-21.md).
Workbook totals: 41 Complete, 27 Partial, 10 Not Started (78). Historical IAM incident
and USD0.255768 unresolved reservation remain separate, unchanged risks. Engineering
acceptance does not authorize functional acceptance, execution or integration.

**21 October 2026: IAM/model receipt integrity correction prepared locally.**
Known provider usage survives post-response authorization/privacy failure without
retaining rejected output. Ambiguous outcomes remain held and non-retryable; safe
IAM diagnostics identify action, phase and correlation.
[Engineering report](../implementation/iam-model-receipt-integrity-v0.1.json).
No paid execution or deployment. Incident actual USD0.167968 and unresolved
reservation USD0.255768 remain unchanged; original IAM cause remains unproven.

**21 October 2026: Source Directory Blocker 1 recovery stopped at binding prerequisite.**

The executed unexpired RES-05 conversation binding fails supported read-only
preflight with ACTIVITY_BUSY and belongs to a stopped campaign; historical Cluster 6
bindings are expired. Approved workload-profile validation reports expired/unavailable
SSO. No overrides, grants, accounting or credentials were changed, and no replacement
image was built. Existing application remains stopped; new metered expenditure USD0.
[Recovery inspection and precise prerequisites](../implementation/curated-source-directory-v0.2-startup-diagnosis.md#authorized-recovery-inspection-existing-bindings-and-provisioning).

**21 October 2026: Source Directory preflight Blocker 1 diagnosed, unresolved.**
The exited application selects an expired historical Cluster 6 program and
conversation binding. The existing composition guard rejects the missing Research
service. Its installed image predates and lacks Source Directory code. PostgreSQL
and Dapr health pass. No safe correction within the financial/IAM exclusions was
applied; the application remains stopped, with zero paid operations.
[Diagnosis and verification](../implementation/curated-source-directory-v0.2-startup-diagnosis.md).
Other preflight blockers, AC5/AC6 and owner acceptance remain pending.

**21 October 2026: Source Directory A/B/browser preflight stopped.**
Owner authorized at most USD12 and six research runs, conditional on non-paid
preflight. The local application is exited, the existing tariff/token-plan guard
fails, and experiment-specific aggregate accounting is not established. No paid
operations or research runs started (USD0.00). AC5/AC6 remain NOT RUN; default
enablement stays off. [Preflight evidence and remaining work](../implementation/curated-source-directory-v0.2-preflight.md).
No functional acceptance, cluster closure or merge is claimed.

**21 October 2026: Source Directory v0.2 local engineering increment.**
Bounded selection now shares the existing Research decision; optional lookup failures
are observable, with immutable advisory pins and strict independent acquisition gates.
Existing sufficiency/revision supports at most one marked directory gap search within
ordinary budgets. The feature defaults off. [Report and local verification](../implementation/curated-source-directory-v0.2-report.md).
Semantic relevance/effectiveness and manual browser AC6 remain NOT RUN; no functional
acceptance, workbook promotion, hosted CI or merge is claimed. RES-05's owner-deferred
browser status and Issue #107 are unchanged.

**20 October 2026: Curated Source Directory v0.1 local engineering candidate.**
All 28 candidate pointers (six feeds) have independent metadata attribution and
optional generic/specialized Research integration. Rights remain REVIEW_REQUIRED;
ingestion is disabled. [Report](../implementation/curated-source-directory-v0.1-report.md).
RES-02, RES-07, RES-08, RES-10 and RES-11 await consolidated functional acceptance,
workbook reconciliation and owner-approved integration. No status is promoted to
Complete. RES-05's owner-deferred browser status and Issue #107 are unchanged.

**20 October 2026: Specialization v0.3 engineering candidate.** Shared optional domain
expertise now has scoped application wiring across existing semantic consumers,
pre-action guidance and separate evaluator criteria. Empty and partial catalogs
retain generic operation. [Architecture](../architecture/specialization-v0.3.md),
[consumer matrix](../implementation/specialization-v0.3-semantic-consumer-matrix.md)
and [engineering evidence](../implementation/cluster7-specialization-v0.3-report.md).
Owner acceptance and live semantic validation remain pending. RES-05 accepted evidence,
browser deferral and all workbook statuses are unchanged. Earlier entries are historical.

**20 October 2026: integrated RES module engineering increment.** Research v0.14
combines the six-provider offline portfolio with dynamic trusted AI/ML and Cricket
skills from the shared PII specialization registry v0.2, exact run-version
attribution, lifecycle/revocation controls and contradiction
investigation under unchanged independent sufficiency/publication gates.
[Engineering coverage and verification](../implementation/cluster7-res-module-engineering-v0.1.md); [RES Architecture v0.1](../architecture/research-module-v0.1.md).
Owner functional acceptance remains pending; workbook statuses are unchanged,
including RES-05 Complete and its owner-deferred browser verification. No live
provider enablement or paid execution is granted. Earlier dated entries are historical.

**20 October 2026 — RES-05 OWNER ACCEPTED: Complete for development scope.** [Closure, accepted evidence and limits](../quality/reports/res05-owner-accepted-closure.md). Browser verification is **DEFERRED BY OWNER**, never PASS. Independent sufficiency evaluation and publication authority are unchanged. Earlier Partial/BLOCKED/PENDING entries below are historical campaign results; Cluster 6 / Issue #107 admission remains separate. RES-02/RES-08 acceptance is not granted by this closure.

**20 October: coordinated RES-02/08 portfolio engineering candidate.** Both v0.1
behavior baselines are owner-approved for development; final acceptance remains
pending. Six provider families, bounded parallel Runtime controls and measured
current-evidence reuse are implemented offline. [Consolidated evidence](../implementation/cluster7-portfolio-engineering-v0.2.md).
RES-05 owner-accepted Complete workbook/B04/documentation closure is now merged
from `sj-integrated`, browser OWNER-DEFERRED. RES-02/08 workbook statuses remain
Partial pending owner acceptance.

**20 October: RES-02 / RES-08 bounded engineering candidate, owner review pending.**
A versioned discovery catalog, Exa reuse, TEST-only structured registry and dated
authorized history leads use the existing Research Agent/Runtime. Separate behavior
traceability and fixture operation counts are recorded in the [increment report](../implementation/cluster7-increment2-report-v0.1.md).
This earlier increment did not promote the workbook or close RES-05 and used no
paid provider/model calls or hosted CI; RES-05 closure is now merged above.

**19 October 2026 — Cluster 6 development-stage engineering closure: OWNER ACCEPTED.** [PR #108](https://github.com/suyog19/personalized-information-brief/pull/108) merged into `sj-integrated` at `698eb014669afbbbabad7f37be21a4d672d8dd34` following successful latest-head Foundation/Onboarding. [Authoritative closure record](../implementation/cluster6-development-stage-engineering-closure-2026-10-19.md). This is engineering-only acceptance: real-model conversational answers and child investigations remain undemonstrated; Task Privacy `THIRD_PARTY_PRIVATE` is unresolved, [Issue #107](https://github.com/suyog19/personalized-information-brief/issues/107) stays open; UX-04/UX-05 and RES-05/07/08 stay Partial. Earlier BLOCKED/NOT RUN entries below are historical campaign results, not the current integration status.

[20 October product acceptance attempt](../quality/reports/res05-product-acceptance.md): **BLOCKED**. Real parent review
returned `provider_incomplete` with a retained uncertain charge; no brief was published.
Child composition rejected the unresolved allowance, and its complete reserve exceeds
USD2. No retry or production change; RES-05 remains Partial.

[20 October final Validation](../quality/reports/res05-final-validation.md): researcher v0.10 and reviewer supplement v0.5
improve complete supporting citations. Fresh component controls meet their oracles;
the real DEV journey reached synthesis but stopped at its 30-call ceiling before
review/publication. RES-05 remains **Partial**.

# PIB development status

**Unified frontend for the capstone:** HTTP entry points serve `pib-app/` for user and authorized administration workflows.
The managed demo keeps its recorded ports and stores. The Platform public browser bridge and the private operator ingress
retain their existing access controls. [Functional parity, implementation and verification](../implementation/pib-frontend-consolidation.md).

**16 November 2026 — #189 engineering candidate:** opt-in fresh dual-release demo
preparation uses 19 assets/two manifests/37 witnessed grants, initially R0. Existing
Live default and per-run mode selection remain unchanged. Local deterministic
verification is distinct from source/rubric freeze and real-model acceptance.
[Engineering receipt](../implementation/issue-189-dual-release-engineering-2026-11-16.md).

RES-05 functional implementation candidate: research v0.10 and sufficiency review
v0.1 add coverage/support/stopping guards and controlled-source tests.
[Current evidence and limits](../quality/reports/res05-functional-implementation.md).
RES-05 remains Partial; the accepted Checkpoint 1 evidence remains historical.
[Real-model Development evaluation](../quality/reports/res05-semantic-evaluation.md)
records actual failures, prompt v0.4 corrections and bounded reevaluation; it does
not establish general reliability or product acceptance.

**Cluster6 terminal accounting reconciled; acceptance BLOCKED.** [Controlled attempt and actual financial report](../implementation/cluster6-terminal-accounting-and-acceptance-v0.1.md): original ledger/charges preserved; reviewed v0.3 disposition and linked programme renew Task Privacy v0.2. Two new privacy calls stopped on THIRD_PARTY_PRIVATE; cumulative estimate USD0.068334, retained exposure USD3.72736 within USD5. No automatic retry or successful semantic acceptance. Earlier financial-blocker reports below remain historical.

**Issue #107:** [Offline completion and review](../implementation/issue107-task-privacy-v0.2.md). Task Privacy v0.2 distinguishes admitted public research, owned non-sensitive task records and source-admitted shared context, retaining independent vetoes and conservative User Knowledge. [Versioned contract](../contracts/task-privacy-v0.2.md). Offline verification is separate from pending real-model calibration; stopped financial records remain unchanged.

**Cluster6 completion campaign: acceptance BLOCKED.** [Consolidated actual results](../implementation/cluster6-completion-report-v0.3.md): reviewed same-ledger continuation and structured evidence correction;140 targeted units and7 scoped PostgreSQL cases PASS. Real DEV IAM/browser briefing/history/closure verified. Real context privacy DENY stopped before conversational/research semantics;4 cumulative privacy calls, USD0.042278 metered estimate, USD4.89216 retained exposure within USD5. No paid retry, push, CI, merge or formal acceptance.

**Cluster6 typed privacy correction, paid readiness BLOCKED.** [Implementation, offline verification and independent reviews](../implementation/cluster6-typed-privacy-readiness-v0.1.md). Conversation/child input and output projections use exact authoritative records; nested narrative, URLs and vetoes remain protected. Original ledger continuation is independently BLOCKED and unchanged. No semantic DENY explanation, paid call or formal acceptance. Earlier assessments remain preserved.

**Cluster6 latest: BLOCKED, paid pause.** [Final offline assessment](../implementation/cluster6-final-offline-readiness-v0.1.md): original research passages now read through existing authorization/rights; minimized conversational context and migration40 protect retained copies. A confirmed opaque-reference/card false positive at the unstructured privacy boundary blocks reliable execution. Final integration10 PASS/2 FAIL; units160 PASS; lifecycle2 PASS. No new paid calls, browser run or formal acceptance. Earlier dated entries remain historical.

Cluster 6 [offline privacy diagnosis](../implementation/cluster6-offline-privacy-diagnosis-v0.1.md):
paid execution explicitly paused; the specific cause of the prior context DENY
cannot be confirmed from retained evidence. Independent downstream findings and
150 passing focused offline tests are recorded. Initial IAM ordering is corrected;
retained source-passage hydration and other readiness gaps remain unresolved.
One further attempt is conditionally
permitted but unused; readiness gates and safe continuation are not complete.
Original $0.01764 metered estimate/ledger and $5 aggregate ceiling are unchanged.

Latest Cluster 6 execution: [owner-authorized $5 study](../implementation/cluster6-five-dollar-study-v0.1.md)
stopped at context privacy denial after two real privacy calls ($0.01764 metered
estimate; $0 unknown provider reservation). Downstream conversational/research
semantics and real browser acceptance remain NOT RUN. No paid retry or policy
relaxation; preserved ledger and active admission barrier. Earlier proposals below
are historical and do not authorize spending above $5.

Cluster 6 bounded financial continuation: the [new $45/max170-call proposal](../implementation/cluster6-bounded-acceptance-proposal-v0.3.md)
supersedes the rejected $4,000 plan. Targeted offline enforcement/testing and
independent review only; paid evaluation, real-IAM demonstration and owner acceptance NOT RUN.

**19 October: Cluster 6 integrated engineering candidate, acceptance pending.** The [continuation report](../implementation/cluster6-engineering-report-v0.2.md) supersedes the dormant foundation checkpoint. API/UI, existing Runtime, actual-text review, independent child research, C5 reuse and aggregate accounting are implemented; unpaid local integration/browser evidence is separate from unrun real-model and owner acceptance. Workbook capability statuses remain unchanged.

Earlier dated entries below are historical.

**19 October: Cluster 6 documentation and architecture only.** The owner accepts
modular Shared Conversational Intelligence; formal contracts and critical scenarios
are in the [Gate A record](../implementation/cluster6-gate-a-v0.1.md), with separately
authored cross-boundary reviews and the exact verdict. No implementation is authorized.
Cluster 5 PR #90 merged as `50c993b770118c5124ed220497e159438381cc56` and the owner
has closed its bounded scope, retaining incomplete demonstration, semantic limitations
and unresolved-charge history. Older pending-merge wording below is historical.
Cluster 4 semantic quarantine remains unchanged.

Earlier checkpoints below retain their original scope and dates.

**19 October: Cluster 5 minimum demo-scope closure in progress.** The owner
resumed unpaid implementation, reconciliation, focused verification and independent
review. Historical failures and stopped evaluation campaigns remain preserved.
The two technical-reference corrections and target reconciliation pass local
FAST, complete 468-case integration/runtime, browser, clean-clone and required
eight-user cohort checks. PR #90 awaits authorized push/latest-head hosted checks,
controlled real-model demonstration and final owner acceptance. Gate C is NOT PASS;
Gate D/L01-L04 remain unrun/blocked;
C5-BM is NOT ESTABLISHED and C5-BE NOT DEMONSTRATED. C4 stays quarantined.
[Current closure record](../implementation/cluster5-engineering-integration-continuation-v0.1.md).

Earlier checkpoints below retain their original scope and dates.

**PR90 corrections paused by owner; implementation remains stopped.** The owner
subsequently requested a local branch checkpoint preserving the existing changes.
That preservation commit does not resume development or verification, clear the
failed integration gate, or authorize push/hosted CI/merge. The owner
declined the proposed privacy corrections while reassessing the platform-wide
local environment, performance, test infrastructure and testing strategy. Preserve
all implementation/local changes and evidence; run no additional tests, make no
code changes, and do not push, trigger hosted CI or merge. PR #90 remains
OPEN at remote head `2f731f39`; its existing integration and Foundation gate checks
remain failed. The checkpoint preserves the local work based on `9bb51a6`.

The two
latest exact-dependency failures have independently reproduced technical privacy
causes: a generated brief reference under `brief_refs`, and a canonical reference
embedded in generated research-command prose. The latter raises
`EVIDENCE_TECHNICAL_PRIVACY_DENIED`, rolls back runtime creation and maps to 503
before Dapr dispatch or veto evaluation. No production privacy change, fixture-ID
workaround or new suite run is made. Confirmed causes, potential consequences,
unconfirmed environment hypotheses, unimplemented recommendations and exact
blockers are recorded in the [findings](../implementation/cluster5-integration-stabilization-findings-v0.1.md).
**Engineering integration pending; functional acceptance pending.** Prior failed
evidence and semantic limitations remain; no commit, push, hosted CI or merge.

**Latest PR90 engineering recovery:** the disposable PostgreSQL role precondition is
corrected without widening application privileges. The original partial-research
launch 503 remains unresolved; passing local reruns do not establish its cause.
The [independently reviewed A6 harness correction](../implementation/cluster5-a6-harness-recovery-v0.1.md)
passes focused, adjacent and ordered checks. Complete exact-dependency verification
is nevertheless NOT PASS: 462 PASS / 2 FAIL, zero skips (Attention privacy rejection
and research-veto launch 503). Both new failures and prior failed evidence are
retained. No new commit, push or hosted cycle is prepared; further fixes require a
separate scope decision. See the [historical recovery record](../implementation/cluster5-ci-recovery-report-v0.1.md).
Engineering merge remains blocked; all existing semantic limitations remain.

**Cluster 5 integration continuation authorized:** exact eight-path byte-preserving
attributes correction and separate USD0.50 one-cycle hosted CI. The local full-diff
formatting blocker is corrected without changing frozen bytes; independent review,
repository preflight and latest-head hosted checks remain required before merge.
No semantic/acceptance status changes. See the
[continuation record](../implementation/cluster5-engineering-integration-continuation-v0.1.md).

**Cluster 5 engineering-only integration requested; merge pending.** Owner permits
development integration despite functional gaps. Target matches the feature base;
semantic/source fixes and paid evaluation are excluded. Full base-to-head onboarding
diff check currently fails on eight frozen CRLF JSON artifacts, and hosted CI lacks
a separate spending ceiling. No check is bypassed; no acceptance/workbook promotion.
[Integration record](../implementation/cluster5-engineering-integration-v0.1.md).

**Latest Cluster 5 checkpoint: authorized v0.2 recovery STOPPED; NOT READY.**
Exact frozen study at `9f0ba83` completed four calls under owner USD1 approval.
Adequate comparison matched SUFFICIENT/ACCEPT. Required missing-measurement answer
faithfully declared PARTIAL, but reviewer raw ACCEPT mismatched frozen QUALIFY;
publication disposition remained QUALIFIED. Stop preserved; no prompt/case changes
or retest. Gate C NOT PASS; six planned calls plus five old cases unrun. Gate D
blocked; integrated BM unestablished; BE undemonstrated. New spend USD0.054224;
cumulative USD0.144314, unresolved/reserved USD0, remaining USD9.855686.
[Actual-result report](../implementation/cluster5-missing-information-paid-result-v0.2.md).
The unpaid checks and previous financial/preparation checkpoints below remain history.

**Latest Cluster 5 checkpoint: unpaid missing-information correction; NOT READY.**
Implementation `9cd4ad8` versions generic research author guidance to distinguish
missing/unreported/unavailable evidence from scoped measured zero, retaining useful
partial and bounded sufficient answers. Historical failed candidate was authored;
no executed ResearchAgent synthesis or declared-qualification handoff defect was
established. Independent research/final fidelity and publication gates are unchanged.
Committed `92d89f9` Python3.11.9 FAST1,640/Ruff/format/mypy210 PASS; clean Linux3.11.17
checkout also FAST1,640 PASS; new PostgreSQL comparison
witness2 PASS and partial HTTP/Dapr/PostgreSQL browser1 PASS use fixture semantics/
IAM. Real-model improvement remains unverified. Fresh broad PostgreSQL/Dapr:
460 PASS/two explicit crash-opt-in SKIPPED
(1751.93s); the two new PG witnesses ran separately. Earlier-schema ACL upgrade
regression passes; no SQL/grant change. A hash-bound ten-call study is
reviewed for requesting renewed USD1 authorization only, not paid dispatch. Current
study v0.2 separates actual execution timestamps from frozen observation time;
the v0.1 preparation and every historical failed evaluation remain preserved.
Gate C NOT PASS, Gate D/L01–L04 blocked, integrated BM not established, BE not
demonstrated. Ledger23 COMPLETED: USD0.090090 settled, USD0 unresolved, USD9.909910
remaining; new spend USD0. C4 quarantine and prior failures remain intact.
[Current report](../implementation/cluster5-missing-information-report-v0.1.md).
Earlier checkpoints below are historical.

**Latest Cluster 5 Research Review recovery: STOPPED; NOT READY.** Owner approved
USD1 additional within USD10 total. Independently reviewed new Development controls
at `e77d756` changed no production prompts/contracts or historical expectations.
The first targeted positive was rejected for an undisclosed missing C failure
comparand; independent adjudication finds the gap grounded, not a definitive
critic error. Both author and predispatch review missed it. Zero matches / one
mismatch / nine total NOT RUN in this continuation. Gate C remains NOT PASS;
Gate D/L01–L04 blocked, integrated BM not established, BE not demonstrated.
Python3.11.9 FAST1,544/Ruff/format/mypy210 PASS; existing satisfactory PG/Dapr,
ACL/frontend/browser evidence retained with original limits. Ledger23 COMPLETED:
USD0.090090 settled, USD0 unresolved, USD9.909910 remaining; this attempt USD0.014734.
No speculative repeat followed. [Report](../implementation/cluster5-research-recovery-report-v0.1.md),
[independent audit](../implementation/cluster5-research-targeted-result-review-v0.1.md).
Earlier checkpoints below remain historical.

**Cluster 5 recovery stopped at a distinct research-review mismatch; NOT READY.**
The independently reviewed feedback calibration-input clarification passed its six
new real-model controls. Recovery then stopped on research sufficiency/causal
qualification: 20 controls matched, one mismatch, five NOT RUN. The original failed
case/result remains unchanged. Gate D and real L01-L04 remain blocked; synthetic
benefit controls distinguish gain/tie/harm, but integrated BM is not established
and BE is not demonstrated. Cumulative USD0.075356 settled; unresolved USD0;
USD9.924644 remains subject to the new semantic stop.
[Independent recovery audit](../implementation/cluster5-recovery-result-independent-audit-v0.1.md).

**Cluster 5: implementation on a dedicated feature branch; acceptance pending.**
Feedback interpretation, existing-learner handoff with independent proposal review,
source-dependent privacy lifecycle, opt-in research advisory use and paired-benefit
measurement contracts are implemented. Python FAST passes 1,525 tests; local positive
feedback-to-future-research on/off paths pass with scripted semantic outputs. These
are control evidence. Development calibration has independent review approval but
stopped on a distinct research-review mismatch after controlled recovery; real semantic usefulness, longitudinal benefit and owner acceptance
remain unproven. Original broad PostgreSQL/Dapr regression: 456 passed, one purge-ACL failure
on its earlier schema, two opt-in recovery tests skipped. Fresh corrected ACL and
focused regression pass; the original failure remains recorded. Latest fresh broad
PostgreSQL/Dapr sweep: 459 passed, two explicit failure-injection opt-ins skipped
(1493.58s); unchanged executable tree a7c2d337/9ad3bdb. Append-only 0035 protects
already-recorded older schema; final source 996afc3 Python FAST 1,525 passes and
fresh affected upgrade/lifecycle/feedback collection 15 passes (75.14s). The broad
sweep predates 0035; its evidence is not a full post-0035 rerun. Normal personalized
paid discovery is unavailable pending aggregate search/model accounting. Shared
model/privacy accounting is enforced; arbitrary post-restart policy replay remains
unestablished. The owner
authorized at most USD10 for C5 evaluations, excluding hosted CI.
[Living matrix](../implementation/cluster5-traceability-v0.1.md).

Earlier checkpoints follow.
**18 October: Issue #91 local TEST tooling candidate, not merged.** Dedicated
manifest-owned resources, synthetic fixtures and timing observers are implemented
on `feat/issue91-isolated-test-diagnostics`. Focused local evidence is recorded in
[findings](../performance/issue91-findings-v0.1.md). Persistent DEV, paused PR #90,
semantic acceptance and hosted check state are unchanged. Broader regressions and
WSL environment comparison remain unrun.

**Cluster 4: engineering integration approved; local candidate prepared.**
Designation upon merge: **integrated for development, functional acceptance pending**.
Target `sj-integrated` at `93e1dcc` is already an ancestor. Source `7a0aa36` quarantines
semantic v0.1 through existing programme/start/resume admission without changing wire
schemas or source-rights validation. Legacy accepted Clusters 1?3 remain supported.
Actual selective publication/exposure evidence is retained. Historical reference
admission, prompt attribution and longitudinal acceptance remain incomplete;
personalization benefit is unverified. Cluster 5 learning remains deferred.
The workbook keeps incomplete capabilities Partial. No new models or hosted CI ran.
[Integration evidence and review boundary](../implementation/cluster4-engineering-integration-v0.1.md).

Earlier checkpoints follow.

**17 October current: actual publication recovered; longitudinal acceptance blocked.**
The protected SUPPRESS conflict did not recur. Pilot and matched baseline A each
published one faithful briefing with exact exposure and selective fulfilment. Baseline
B failed a separate reference-authority boundary: scoped feedback appeared in
narrative-only personalization_refs, independent Attention ACCEPTed, and the guard
vetoed. No B publication, exposure or commitment transition. Other matched stages
were not dispatched. Benefit is unmeasured; not ready for completion PR review.
Settled USD4.231168, unresolved USD0.292604, remaining USD5.476228.
[Evidence](../implementation/cluster4-readiness-v0.1.md).

Earlier checkpoints follow.

**17 October latest: semantic-first pilot actually published.**
Affected Attention calibration and independent Composer/Fidelity boundary checks
passed. The opted-in integrated application published one qualified period briefing
with exact exposure and publication-backed fulfilment, retaining the deferred
calibration commitment. Matched longitudinal evidence and personalization benefit
remain pending; final acceptance and completion PR readiness are not claimed.
[Evidence](../implementation/cluster4-readiness-v0.1.md).

Earlier checkpoints follow.

**17 October latest: ownership correction verified; genuine reviewer miss stops calibration.**
Attention production input is evidence/proposal only; Fidelity independently receives
the actual content and full rendering package. Corrected versioned fixtures preserve
the original proposal and defective sample. Independent expectations passed 10/10;
two valid blocked cases passed real Attention review. The next invalid case was falsely
accepted despite SUPPRESS on the protected candidate. The application validator vetoed
it before admission/publication. No prompt/contract repair cycle followed. Focused
37 tests and Ruff/format/runner mypy pass; no unnecessary complete regression rerun.
Real Fidelity calibration, integration, pilot, matched sequences and personalization
benefit remain unverified. Settled USD3.442732, unresolved USD0.292604 retained,
remaining USD6.264664. Not functionally accepted or ready for completion PR review.
[Evidence](../implementation/cluster4-readiness-v0.1.md).

**17 October continuation: contract challenge REVISE; paid execution stopped.**
The provider accepted the corrected strict schema; the independent reviewer accepted
the research/communication distinction but treated a sample final briefing as part of
the blocked Attention proposal's acceptance criteria. Eight of nine labels matched;
this is a failed challenge, not a passing Attention or Fidelity calibration. The
minimum proposed correction is to scope expectation review to each evaluator's actual
input and retain the missing-gap briefing as a separate Fidelity negative. It has not
been applied or retested. No wider integration, actual publication/commitment transition,
matched sequence or personalization benefit was demonstrated. Not ready for completion
PR review. Owner-approved bounded financial continuation preserves all original entries:
settled USD3.281802, unresolved USD0.292604, inclusive remaining USD6.425594.
[Detailed evidence](../implementation/cluster4-readiness-v0.1.md).

Earlier checkpoints follow.

**17 October: blocked-obligation distinction locally verified, independent review pending.**
The [clarification](../contracts/blocked-obligation-semantics-v0.1.md) retains research
gap fields for unanswered research and explicit referenced BLOCKED obligations for
unsent communication. Source `863af3d`, review-schema fix `8bb9bbd`; 1,410 Python/131
Vitest FAST PASS. Provider rejected the initial review-only schema; corrected request
was locally blocked by the original unsettled reservation. No new semantic results.
Settled USD3.194416, unresolved USD0.292604, inclusive remaining USD6.512980. Independent
annotation/final freeze, integration, pilot and both matched sequences remain pending.
No functional acceptance; [evidence](../implementation/cluster4-readiness-v0.1.md).

**Cluster 4 semantic-meaning boundary: calibration BLOCKED (17 October).**
Source `5333182`, freeze `4e608a1`; complete FAST passed (1,397 Python, 131 Vitest).
Real Attention review accepted two valid formulations and rejected three deliberate
defects, then disagreed with B's frozen ACCEPT label over empty outstanding requirements.
This is not a confirmed model false rejection. No post-result patch/retest or wider
enablement. Composer/Fidelity/pilot/matched sequences unrun; benefit unassessed.
USD3.194416 cumulative, unresolved USD0, remaining USD6.805584. See
[evidence](../implementation/cluster4-readiness-v0.1.md).

**Cluster 4 final disclosure-safety attempt: BLOCKED (16 October).**
Selected-only Composer context safely refused the inseparable calibration conflict,
but also falsely refused the frozen valid 42-day period/provenance case. Mandatory
stop observed: no further fixes, prompt changes, paid retests, pilot or matched runs.
Code `63f11fc`, freeze `653a1a2`; USD3.086332 cumulative, zero unresolved exposure.
No new actual publication/exposure/commitment fulfilment was demonstrated. See the
[evidence record](../implementation/cluster4-readiness-v0.1.md).

**Cluster 4 funded Development study, 16 October 2026:** the nine approved
[architecture decisions](../architecture/cluster4-attention-intelligence-v0.1.md)
remain unchanged. Real-model calibration and integrated pilots found defects;
bounded citation, prompt and settled-recovery corrections retain original failures.
The owner-authorized versioned qualification correction addresses the representation
gap: selected/shared/global qualifications remain binding, deferred-only material
stays traceable, and legacy all-findings behavior remains intact. **Gate A passes
for the narrow correction; actual publication/exposure is demonstrated. Corrected
a later compound-qualification gap requires lossless-part coverage, currently under
local verification. Matched longitudinal evaluation and final functional acceptance
remain pending. Controlled recovery requires one stable regression and one pilot;
recurring qualification failure stops further automatic correction.**
The [single capability/scenario/evidence record](../implementation/cluster4-readiness-v0.1.md#funded-development-semantic-evaluation-16-october-2026)
separates measured calibration, failed pilots, pending matched longitudinal
conditions, local regressions and financial accounting. USD 10 is authorized for
this study only; no hosted CI, paid search, push, merge or deployment. No formal
acceptance or personalization benefit is claimed. Cluster 3 remains owner-closed at
accepted integration baseline `93e1dcc`; older candidate notes below are historical.


Final Cluster 3 CI closure: owner authorized one additional push-triggered
Foundation/Onboarding cycle for the verified `5a011b5` corrections, within USD 0.25
incremental exposure inside the existing reserves. No model evaluation is repeated.
The [formal owner record](../implementation/cluster3-capability-traceability-v0.1.md#final-ci-closure-candidate)
uses the required latest-head PR checks for the final integration condition. Earlier
CI outcomes below remain historical evidence. Owner acceptance and merge remain pending.


Latest Cluster 3 integration outcome (16 October 2026): **NOT READY for owner acceptance**.
B's qualified reuse/no-update and faithful publication remain successful; A was not rerun.
The additional authorized Foundation run at `44a65a5` failed three integration cases
(401 passed), while onboarding, fast web and 1,167 fast Python cases passed. Local
freshness-fixture and pre-launch diagnostics corrections pass five focused PostgreSQL
and three diagnostic cases, but are unpushed/unverified by hosted CI; both authorized
CI attempts are consumed. No third attempt, model rerun, acceptance or merge was started.
See the [prepared acceptance evidence](../implementation/cluster3-capability-traceability-v0.1.md#owner-acceptance-record-prepared-16-october-2026).

**Cluster 3 final B semantic result, 16 October:** A's accepted evaluation was
preserved. Fresh B retrieved and reused its durable relationship, independently QUALIFY
with no issues, fidelity ACCEPT, and published/read back a faithful no-update briefing.
No World revision or duplicate Event was introduced. The [prepared WLD-01?08 owner record](../implementation/cluster3-capability-traceability-v0.1.md#owner-acceptance-record-prepared-16-october-2026)
records exact identities, scope and accounting. Latest-head CI and owner acceptance
remain separate; no acceptance or merge is recorded here.

**Relationship-aware continuity admission (16 October):** new admissions retrieve
relevant retained relationships and Event history under normal IAM/rights even when optional
agent retrieval is skipped. A remains successful retained evidence; B-only readiness and
explicit token planning are described in the [contract](../contracts/world-no-update-semantics-v0.1.md#relationship-aware-admission-and-b-only-readiness-16-october-2026).
Independent review and no-update semantics remain unchanged; no owner acceptance is implied.

**Latest Cluster 3 result and unpaid correction, 16 October:** v0.7 correctly
rejected a missing reusable relationship. The study supervisor cancelled an
already checkpointed correction opportunity. Synthesis v0.3 now addresses the
researcher/reviewer guidance gap; the existing single-correction path admits only
known repairable semantic issues, with fresh review and unchanged vetoes.
[Root cause, focused evidence and unexecuted validation plan](../contracts/world-no-update-semantics-v0.1.md#bounded-researcher-correction-16-october-2026).
No paid calls/hosted CI ran for this correction; owner acceptance remains pending.

**No-update assessment, 16 October:** the latest T1 facts were already represented.
The duplicate judgment was stored in review history, but not as a reusable World
relationship. Absence of an original-Signal revision alone does not prove a material
semantic omission. [Assessment and focused verification](../implementation/cluster3-no-update-assessment-2026-10-16.md)
preserve the frozen case failure and all ledgers; no acceptance is promoted.

**Latest Cluster 3 correction, 16 October 2026:** review v0.6 separates original
continuation from acknowledgment of a retained duplicate. New duplicate/unresolved
identity and independent material objections retain the publication veto. See the
[unpaid correction report](../implementation/cluster3-signal-continuity-correction-2026-10-16.md).
One minimal continuation is prepared only; provider and semantic acceptance remain
pending. Earlier continuation summaries below are historical; no acceptance is promoted.

Final authorized continuation, 15 October: four model attempts; A:2 retrieved prior knowledge, then provider truncation stopped execution before review or publication. The unpaid synthesis wire correction has pending provider acceptance. No paid retry, normal DEV demonstration or latest-head hosted CI has run; see the delivery report for costs and blockers.

Cluster 3 candidate, 15 October 2026: World Knowledge and meaningful-change
implementation is on `feat/cluster3-world-knowledge`, based on integration revision
`845d6a6`. [Traceability](../implementation/cluster3-capability-traceability-v0.1.md)
covers WLD-01â€“08 and bounded adjacent scope. No capability workbook status is promoted.
Four provider schemas and the candidate's optimized hosted CI passed bounded testing.
One real-model accumulation occurrence completed; a subsequent material historical
reconciliation objection stopped paid testing. Retrieval v0.2 corrects the generic
long-query recall defect with unpaid PostgreSQL evidence; semantic reconciliation
and Signal continuity remain acceptance blockers. See [PR #88](https://github.com/suyog19/personalized-information-brief/pull/88)
and the [delivery report](../implementation/cluster3-delivery-report-v0.1.md).
Independent cross-boundary review and owner functional acceptance remain pending.
Cross-user/global WLD-09 sharing remains deferred. No deployment is authorized.

**Cluster 2 owner acceptance (15 October 2026):** all eight Cluster 2 capabilities
are accepted for development-stage functional scope. The owner approved PR #86
HEAD `eb3d2e2` and the documented check/human-review exception. PR #86 is merged
into `sj-integrated` at `651842d3b8d127b61786911a32f04d3c74d69c74`.
The baseline's eight Cluster 2 entries reflect the accepted development scope.
No new DEV deployment or real-IAM retest is claimed. One real automatic occurrence and qualified
brief are verified; cross-occurrence history relies on Development/integration
evidence. The PR #85 timeout and USD 0.105736 unresolved reservation remain open.
See the [owner acceptance record](cluster2-owner-acceptance-2026-10-15.md).
The earlier pending-acceptance entries below are historical and superseded by
this owner decision; they do not describe current integration status.

**Retained-history closure correction (local, 15 October 2026):** the real-IAM
14:25 IST automatic investigation completed and published a qualified final brief.
The owner stopped the demonstration after one occurrence. Pause exposed a separate
Workbench read/execution coupling; a focused local correction now preserves
authorized published history reads while keeping execution fenced. It is not
pushed or deployed. No further paid run or hosted CI occurred. Owner acceptance
and the capability workbook remain unchanged. See the [correction report](../implementation/cluster2-retained-history-read-correction-v0.1.md).

**Cluster 2 lifecycle correction (local, 15 October 2026):** accepted execution
controls now survive planning Runtime retention independently of source/model
history. Resume, dispatch and publication require current valid plan authority;
edits/removal/expiry retain cancellation fences. Migration 0021 and focused unpaid
PostgreSQL/Dapr tests are prepared, but normal DEV remains on its prior code/schema.
No new paid execution, push or hosted CI is authorized. Real-IAM continuation and
owner acceptance remain pending. See the [correction report](../implementation/cluster2-plan-lifecycle-correction-v0.1.md).

**CI optimization integrated:** Python 3.11 is the sole supported baseline. Local
FAST/INTEGRATION/FULL profiles and conservative PR routing replace routine dual
version regression; FULL is dispatch-only. PR #81 merged at `9d136ab` after all
latest-head checks passed, using 11 rounded hosted runner-minutes including onboarding.
See the [assessment](../development/ci-cost-and-speed-assessment-2026-10-14.md).

**As of 14 October 2026.** Integrated baseline through PR #81:
`9d136ab36028c94f85cb0c6f326300a88a09823a`.

**Cluster 1 closure follow-up:** fidelity v0.3 separates representation from
approved research insufficiency; a reproduced same-brief selection defect is fixed;
PR #80's typed-reference correction and full synthetic source digests are verified
locally. 1,009 Python tests, 319 integration/runtime tests, 116 frontend tests and
isolated real-HTTP populated history/consent browser journeys pass. These use
synthetic IAM/model adapters and are not real-IAM acceptance. The DEV dataset has
zero final briefs and no composition-enabled programme. Four separately approved
real-model reviews accept the faithful recorded partial/additional control and
materially reject both adverse controls: $0.015274, zero unresolved exposure.
One normal CI attempt/integration is authorized under the renewed Cluster 1
owner-review exception and applicable GitHub protections; receipts belong in the
consolidated PR. Populated real-IAM Aâ€“F and insufficient historical failure
dispositions remain open. **Historical 14 October status: NOT YET ACCEPTED. Superseded by the 15 October owner acceptance below.**
See the [closure report](../implementation/cluster1-closure-report-v0.1.md).

| Capability | Implemented? | Confidence / qualification |
| --- | --- | --- |
| Authenticated saved information needs, editing/deletion | Yes | Integrated product |
| Intent Formation Agent and versioned CanonicalIntent | Yes | Existing semantics preserved; historical formal promotion tests are separate |
| PostgreSQL, Dapr, recovery and operation accounting | Yes | Development deployment; new-developer fresh clone not yet proven |
| Consent, User Understanding and personalization controls | Yes | DEV integration with separate settings |
| On-demand adaptive Research Agent, inspected sources and provenance | Yes | Research quality experimental |
| Independent research evaluator and publication gate | Yes | Deterministic safety checks; independent semantic judgment requires further Validation |
| Five-view Research Workbench | Yes | Existing owner-authorized historical run demonstrated |
| Recurrence and ongoing fulfilment | Feature-branch candidate | Cluster 2 functional/semantic acceptance pending |
| World-change intelligence and proactive delivery | No full PIB integration | Planned |
| Personalized relevance and downstream learning | Partial foundations | Not complete end-to-end PII fulfilment |

## Evidence and limitations

PR #73 recorded one independently audited supported research publication, four publication failures and one IAM outage in the first six-intent Development baseline; further retesting/Validation and formal owner quality acceptance remain pending. The successful historical result used an earlier research prompt revision. No HOLDOUT quality claim.

Historical Agent #1 promotion gate: [Responsibility #1 status](responsibility-one-promotion-status-v1.md). Distinguish frozen historical candidates from current engineering integration.

## Immediate priorities

Cluster 1 engineering integration, 14 October 2026: dedicated final composition/fidelity,
immutable final snapshots/history APIs, a product inbox and Workbench extension.
The [implementation register](../implementation/cluster1-final-briefing-v0.1.md)
records deterministic evidence and remaining gates. PR #77 merged as `76f07c6`;
PR #78 is merged under the documented owner review exception with green integration
CI. Independent security review is unperformed. The governed Development evaluation
completed 25 gpt-6-sol calls at USD 0.093374 usage-priced cost, zero unresolved
exposure: eight faithful accepted outputs and one false withholding. Normal DEV
login/inbox/Workbench work, but the database has no final briefs and the existing
programme has no composition approval. Full browser functional acceptance remains
blocked. See the [evaluation report](../implementation/cluster1-semantic-evaluation-v0.1.md). BRF-02,
BRF-03, BRF-04 and ADM-02 remain Partial in the capability workbook; broader
personalized/change-aware and complete recurring-journey scope remains outside
Cluster 1. No workbook promotion is justified by fixture success alone.

1. Team onboarding: stable docs and credentials, independent local setup, contributor workflow and CI checks.
2. After separate authorization: improve generic Research Agent failure classes with DEV/Validation discipline.
3. Plan later PII responsibilities around shared contracts/runtime/identity/persistence; defer Cluster 2 implementation until the mandatory Cluster 1 acceptance gates and owner decision are satisfied.

**Do not mistake a merged engineering baseline for a production deployment or semantic-quality promotion.**

## Cluster 2 candidate ? 15 October 2026

Cluster 1 was [accepted by the owner](cluster1-owner-acceptance-2026-10-15.md) for
development-stage functional scope on 15 October. The earlier closure status
above is historical and does not override that acceptance.

Cluster 2 is implemented on `feat/cluster2-recurring-fulfilment`, based on
`sj-integrated` at `d28b3ef9a0e48f419a72c153ade2a42f7b1f2aec`. It remains an
unmerged development candidate. The eight capability statuses are not promoted to
Complete; the workbook remains unchanged pending functional acceptance.

See [implementation/decisions](../implementation/cluster2-recurring-fulfilment-v0.1.md),
[the execution contract](../contracts/recurring-fulfilment-v0.1.md) and
[the separate proposed evaluation](../implementation/cluster2-semantic-evaluation-proposal-v0.1.md).
The original implementation stop preceded push/CI/semantic authorization. Subsequent
owner approval produced PR #84 at `bbb68d1`, with one green optimized CI attempt.
The first Development semantic study stopped on a false unsupported pause/resume
decision (12 calls, USD 0.123086, no unresolved exposure); see the retained
[evaluation and review](../implementation/cluster2-semantic-evaluation-and-review-2026-10-15.md).
The owner has authorized a focused catalogue correction and bounded continuation
within the existing USD 5 ceiling. The correction preserves planner prompts and
canonical semantics. No further push, hosted CI or merge is authorized.

The [catalogue correction and continuation](../implementation/cluster2-catalogue-correction-and-continuation-2026-10-15.md)
at `953ac65` passes the planning retest and local checks. One longitudinal occurrence
published; the second was withheld because independent review lacked historical
context supplied to research. Evaluation stopped with four occurrences unrun:
cumulative USD 0.233738, zero unresolved exposure. Keep PR #84 unmerged pending
correction and verification of that review-input boundary.

The subsequent [historical review correction and evaluation](../implementation/cluster2-historical-review-correction-and-evaluation-2026-10-15.md)
at `38c6515` supplies the same authorized historical context to independent review,
with v0.2 digest/commit binding and unchanged material vetoes. All five outstanding
Development longitudinal cases passed through final-brief persistence: 30 new
calls / USD 0.249058; cumulative 53 calls / USD 0.482796, zero unresolved exposure.
Prior failures remain intact. Local FAST and focused integration regressions pass;
independent human review, owner acceptance and latest-head hosted verification
remain outstanding. PR #84 stays unmerged; no push or hosted CI is authorized.


## Cluster 2 real-IAM demonstration ? stopped before investigations

PR #84 is merged at `3e3e16b6a55a38b03bd7cf4905f4dee796f0bd45`; the earlier
unmerged/verification statements above record prior milestones.

The 15 October 2026 owner-approved demonstration captured an exact bounded hourly
intent and FEASIBLE plan, then exposed a completed-plan lifecycle defect during
normal pause/resume: pause revokes the completed planning run and the retention
worker purges its detailed evidence, while resume keeps the schedule active.
Paid execution stopped before either planned investigation. No recurring brief
was produced. Original configuration and personal monitoring states were restored.
See the [demonstration report](../implementation/cluster2-real-iam-demonstration-2026-10-15.md)
for the six-call accounting, retained uncertainty and required correction.
Cluster 2 remains **not functionally accepted**; the workbook is unchanged.


PostgreSQL application pooling is opt-in and disabled by default. The ASGI lifespan
owns one bounded Psycopg async pool per `Database` and persistent event loop; Dapr
activity loops continue opening one connection per transaction. No Dapr state-store,
telemetry, schema, authorization or reconciliation policy changes are involved.
Configuration, resource limits, shutdown and rollback are documented in
[the implementation report](../../docs/performance/postgres-pooling-implementation-2026-10-18.md).

## Issue #99 local eight-user cohort ? 18 October 2026

The [cohort report](../quality/eight-user-cohort-v1.md) records the bounded local
execution and gaps on `feat/issue99-eight-user-cohort`, carrying forward Issue #98
without rewriting its evidence. This is unpushed TEST tooling and evidence, not
functional/semantic acceptance or authorization for hosted CI.

Platform output-capacity correction: operation-specific headroom, same-ledger conservative activity bounds and retained provider failure diagnostics are implemented for unpaid verification. [Policy and limits](../architecture/model-output-capacity-v0.1.md). No new real-model or product-acceptance evidence; RES-05 remains Partial.

## Provider Credential Management v0.1 ? pending owner implementation review (23 October 2026)

Prepared on `feat/provider-credential-management` from PR #112 merge `ef3245f`. Includes provider-neutral encrypted local DEV/TEST stores, ADMIN metadata-only credential APIs, per-attempt runtime resolution, atomic settings batches and the combined staged administration page. See [engineering evidence and remaining gates](../implementation/provider-credential-management-v0.1-report.md). No existing DEV deployment, hosted CI, paid provider calls, push, PR or merge is included. Actual Platform DEV browser acceptance remains pending.

**23 October 2026: credential bootstrap owner-review blockers resolved locally.**
READY FOR LOCAL DEV ACCEPTANCE after focused encrypted-only CLI/preflight/readiness
and PostgreSQL/Dapr verification plus independent review. No DEV deployment or
real-session functional acceptance yet. [Evidence and pending owner steps](../implementation/provider-credential-management-blocker-resolution.md).
**23 October 2026: owner-approved local credential deployment completed.**
Revision 96e2f2f applied additive migration 0044 after verified cold and logical
restore backups. Real ADMIN/USER checks passed, including rotation/removal across
restarts, atomic stale-batch denial and truthful mixed-save failure. Baseline
settings are restored, all providers disabled and all credentials unconfigured.
Owner confirmed functional acceptance of the real browser checks and documented limitation; no paid call, push, PR, CI or merge.
[Acceptance record](../implementation/provider-credential-management-local-dev-acceptance.md).
**F03/F07 Correction 1 candidate:** versioned failed-inspection feedback and advisory
attempt tracking, cumulatively bounded model projection and failed-menu
source-authority fences implemented for engineering verification; no live acceptance or
deployment. [Evidence and limits](../implementation/acquisition-feedback-v0.1.md).

**Consolidated F03/F07 — Correction 2 candidate:** based on PR #133 merge
`d3f6c22`, deterministic HTML content/locator priority is under engineering
verification on `fix/f03-f07-product-improvements`. No individual PR, deployment
or live product acceptance. [Assessment](../implementation/html-content-selection-v0.2.md).

**Consolidated F03/F07 — Correction 3 candidate:** bounded Linux text-PDF inspection
on the same feature branch, without OCR, semantic table reconstruction, extra model
calls or action allowances. No PR/deployment/live acceptance.
[Security, fidelity and verification](../implementation/bounded-pdf-inspection-v0.1.md).

**Consolidated F03/F07 — Correction 4 candidate:** `research-finishing-capacity:v0.2`
reconciles completed specialization selections at gap admission/dispatch and declines
known-zero acquisition headroom. No increased ceilings, mandatory calls, prompt tuning,
PR, deployment or live acceptance. [Assessment](../implementation/research-capacity-v0.2.md).
**5 November 2026 — #145 Increment A candidate:** independent consumer source/build
and admin entry preserve the existing monolith/Product API and Platform OTP flow.
Consumer Home, capture, exact-resource clarification/review and navigation are
implemented with deterministic/browser fixtures. Live IAM, paid semantic capture,
separate-host ingress and persistent sessions remain unverified/gated. No deployment,
merge or Increment B/C is included. [Assessment and evidence](../implementation/consumer-increment-a.md).

**5 November 2026 — #145 owner-directed vertical slice:** a stacked consumer
candidate adds existing Research and exact published-Brief journeys immediately.
Nonintercepted endpoint checks pass; the owner reports real OTP sign-in reaching
empty Home. No paid capture/research or publication was attempted without a cap.
Live end-to-end acceptance is BLOCKED; [evidence and limits](../implementation/consumer-research-brief.md).
# Issue #143 implementation candidate

Persistent consumer sign-in is implemented behind an opt-in trusted HTTPS
bridge. Platform authority freshness/logout integration, final independent
review, repository checks and real DEV acceptance remain gates. See
[the delivery note](../implementation/issue-143-persistent-browser-session.md).
Issue #143 remains open; no deployment was performed.

**16 November 2026 candidate ? #199:** Snapshot-only title metadata is version-pinned and rights-checked through existing source projections/replay. Actual Research coverage benefit remains pending; no planning/recovery/limit change. [Implementation](../implementation/issue-199-snapshot-locator-metadata-2026-11-16.md).

**R1 correction:** Owner-approved title-dependency checks now fence model attempts and cached replay while retaining operation/accounting history. Focused independent re-review and latest-head Foundation remain merge conditions; semantic benefit is still pending. [Details](../implementation/issue-199-snapshot-locator-metadata-2026-11-16.md#r1-dispatch-correction-16-november-2026).
**18 November 2026 — #225 candidate:** Research synthesis v0.17 adds explicit
accepted-requirement reconciliation without a new stage. Earlier genuinely closed
gaps can remain SUFFICIENT; unresolved material requirements must remain explicit.
Independent review and publication vetoes are unchanged. Deterministic verification
does not establish semantic quality. [Mapping and evidence](../implementation/issue-225-synthesis-consistency.md).
**18 November 2026 — #226 candidate:** Explicit retained-correction privacy v0.1
adds complete call/token/cost admission and durable nested screening through the
existing Runtime and financial stores. Fresh independent review and publication
vetoes remain; unbounded sibling paths stay refused. No live configuration change.
[Version mapping and verification](../implementation/issue-226-privacy-correction.md).

**18 November 2026 — #228 CI correction candidate:** A deterministic false-positive
regression covers computed correction-envelope digests; event content guards stay
enabled. New isolated journey fixtures reuse bounded, properly closed PostgreSQL
pools without removing checks or increasing CI limits. Merge/deployment remain
outside this follow-up's scope. [Evidence](../implementation/issue-228-ci-blocker.md).
