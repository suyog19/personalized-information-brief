# Issue #191 — brief clarity and reading analysis

16 November 2026. **Analysis/design only; proposed scope needs owner approval.**
Inspected application revision: `8b88e9f9d788c40f333d8a61fc2f61b7af9716bb`.
No application, prompt, configuration, installation or frozen evaluation asset changed;
no paid model/search calls, deployment or merge occurred.

## 1. Executive assessment

**Qualified GO for Option B: a narrow Academic Demo reading-surface improvement.**
Reuse the existing cited `summary`; leave Composer/Fidelity instructions unchanged
for the planned combined Development campaign. Give readers a direct way to reach
the published article, identify its opening, and see recorded unanswered questions
and uncertainties before the detailed findings. Keep all qualifications and citations.

The premise that PIB lacks an effective summary is too broad. Direct inspection of
all **14 retained historical summary fields** found substantive answers/results,
not merely descriptions of topics. Openings were roughly 32–68 whitespace-delimited
words. They often already communicate adverse findings and evidence boundaries.
This is this analyst's descriptive inspection, not a new blinded utility assessment.
The earlier baseline did **not** specifically evaluate executive summaries.

There are concrete residual weaknesses: important gaps sometimes appear only later;
two AI openings expose internal finding labels; novice terminology and practical
significance are uneven. PR #202 already targets reader explanation, editorial
organization and bookkeeping language, but its genuine-model effect is unknown.
Adding another general writing instruction before measuring that change is not yet
the smallest evidence-backed choice. The new guidance does **not explicitly specify
an answer-first executive summary**; absence of that instruction is not proof that
the model fails to produce one.

The Academic Demo has a separate, source-confirmed presentation problem: the saved
request, consent and monitoring precede the brief; within the article the summary
is an ordinary unlabeled paragraph. Findings and optional explanation precede the
explicit uncertainty/unanswered sections. Actual current desktop/mobile appearance
remains **UNASSESSED** because computer use was blocked. Do not close #191 or claim
first-screen comprehension from this report.

## 2. Evidence and attribution

Reviewed [#191](https://github.com/suyog19/personalized-information-brief/issues/191),
[parent #188](https://github.com/suyog19/personalized-information-brief/issues/188),
[#198](https://github.com/suyog19/personalized-information-brief/issues/198),
[#199](https://github.com/suyog19/personalized-information-brief/issues/199),
[#200](https://github.com/suyog19/personalized-information-brief/issues/200), their
available issue comments, contracts, current source and relevant tests. #191 had no
comments at inspection. Acceptance still requires genuine supported/partial/
inconclusive examples, independent judgment and desktop/mobile review.

| Evidence | Attribution and limits |
| --- | --- |
| [14-journey baseline](issue-188-personalization-baseline-2026-11-15.md) | Application `6a153be6e97ace1f0d15b30edea54501866cea68`; report history `01b4a3c5971bc1070d3e3cfe3c89dfcabef9534d`; OpenAI `gpt-6-sol`; composition v0.12/Fidelity v0.14, qualified content v0.2. Eight AI PARTIAL, three Python SUFFICIENT, three Cricket PARTIAL; 14 Fidelity ACCEPT. |
| [PR #201](https://github.com/suyog19/personalized-information-brief/pull/201) | Head `6b5cec32ae4b89dd5be4c9d55e89b9b361797690`, merge `5d4ed5cd4bb0847d88dd3001dceacde66eb0dabb`. `snapshot-locator-metadata:v0.1` supplies eligible titles, not evidence. Research prompts and action ceilings unchanged; coverage benefit pending. |
| [PR #202](https://github.com/suyog19/personalized-information-brief/pull/202) | Head `575cf9d2c836077e6c5bec8c240c245108cb8042`, merge/inspected main `8b88e9f…`. `brief-reader-composition:v0.1`, `brief-composition-v0.13`, `brief-fidelity-v0.15`; `final-brief-content-v0.2` unchanged. Engineering evidence is not semantic acceptance. |
| Preserved designs | Initial `769dcdf`, consolidated `d12f714`; [initial design](issue-188-composer-design-2026-11-16.md), [superseding combined design](issue-188-combined-improvement-design-2026-11-16.md), [implementation receipt](issue-198-200-implementation-2026-11-16.md). Current source was checked; initial proposals for raw instruction evidence and changed operation suffixes are not the implemented design. |
| Authentic retained publications | Existing private owner handoff identified all 14 original `*-final-brief.json` exports. Inspected all titles/summaries, inventories and citation-reference closure; additionally read complete published content for A-01, B-01, B-05, XD-PY-01 and XD-CR-03. No original bodies were reconstructed. Representative byte digests below identify the actual exports. |
| Authentic assessments | Read the sanitized baseline, private locked beginner continuation assessment and Python descriptive synthesis. Their reader-fit findings are reported observations, not a new independent reassessment by this author. |
| Visual evidence | Inspected the existing [360px Consumer screenshot](evidence/consumer-research-brief/synthetic-published-brief-360.png), attributed by the [historical implementation report](consumer-research-brief.md). It is a **scripted fixture**, not an authentic publication or current-main acceptance. No new screenshot was captured. |

All historical comparisons use the pinned 18-source T0 release
`f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9`.
Source examples below describe that frozen evidence, not freshly verified live facts.
The exported briefs and private assessments remain outside Git; this report contains
sanitized paraphrases, no private narratives or provider request/response originals.
The owner handoff retains exact paths and the remaining publication inventory.

| Inspected published export | SHA256 of retained bytes |
| --- | --- |
| A-01 | `a5d3f4c206101b5b3dc838249335a94a8cf9112214b9e812efe461ba07032c8b` |
| B-01 | `0d7322c56d1441bd2131ae8633859b74b891c0ef4b6f7ad9370372a3ebe06b2b` |
| B-05 | `538c76177e6789d30a5c6a6342c43e39cf13e6f66c14bdca3a337d3ded8b56ea` |
| XD-PY-01 | `a86edc47648b8bbcbfd912cac2378b3336ac1ebc64694dff9efcd474bc2fd45b` |
| XD-CR-03 | `52cbd167a78dba13612472c274ede18c37836d5a6cfa1f8c0f7ddd8e61009e09` |

Read authorization is not permission to reuse artifacts in new paid compositions.
Existing source/consent/deletion/restore fences and earlier deadlines still apply;
download deadlines are no later than 15 December 2026, 20:20:48 IST for AI and
22:57:36.683936 IST for the cross-domain study. Eight diagnostic originals across
two journeys remain missing. Available published content does not repair those
gaps or establish a complete historical privacy audit. Capture repair stays deferred.

## 3. Actual publication and reading path

1. Independently reviewed eligible Research becomes `BriefInput` through
   `composition_input` in [final_brief.py](../../src/pib/core/final_brief.py).
   It carries accepted requirements, outcome/findings, assessments, inspected
   observations, review caveats, lineage and cutoff. Search candidates are not support.
2. [research_execution.py](../../src/pib/bootstrap/research_execution.py) invokes
   the existing [BriefComposer](../../src/pib/agents/brief_composer.py).
   New all-findings admissions with the reader pin use v0.13/v0.15 even without
   available personal guidance. Guidance, when permitted, is a sibling of factual
   Research in both existing calls, with the same complete bound Research dependency
   and only purpose changed to `presentation`. Accepted requirements take precedence.
3. Structural/citation/qualification validation precedes independent Fidelity.
   The reviewer receives the actual proposed content, full approved Research,
   qualification catalog/renderings and the same optional advisory. It checks title,
   summary, findings, explanations and qualifications, including scope, dates,
   population, adverse evidence, attribution and misleading emphasis. ACCEPT with a
   material/critical objection still withholds. Rights checks can veto after ACCEPT.
4. Composer's `PUBLISHED` disposition is not publication authority.
   [PostgreSQL storage](../../src/pib/adapters/postgres/final_briefs.py) reconstructs
   the input and verifies fingerprints, versions, current binding, privacy, rights,
   eligibility and transactional publication. [PublishedBrief](../../src/pib/persistence/final_briefs.py)
   binds immutable content to the accepted attempt and review.
5. [BriefApplicationService](../../src/pib/application/services/briefs.py) checks
   owner/access, expiry and current rights before projecting content, assessment,
   cutoff and public source metadata. [Product API](../../src/pib/api/product_api.py)
   exposes owned list/detail/source GET routes; it does not generate another summary.
6. [ResearchResult](https://github.com/suyog19/personalized-information-brief/blob/8b88e9f9d788c40f333d8a61fc2f61b7af9716bb/web/src/ResearchResult.tsx) places `BriefInbox` before
   Research controls and collapses the published Research result. The enclosing
   [App](https://github.com/suyog19/personalized-information-brief/blob/8b88e9f9d788c40f333d8a61fc2f61b7af9716bb/web/src/App.tsx) still places consent, the Saved heading/request details
   and Monitoring earlier. [BriefInbox](https://github.com/suyog19/personalized-information-brief/blob/8b88e9f9d788c40f333d8a61fc2f61b7af9716bb/web/src/BriefInbox.tsx) resolves summary
   finding references to observation/source links and renders the stored text.

Legacy behavior matters: without the reader pin the qualification-rendering path
remains v0.12/v0.14. Earlier all-findings v0.1/v0.3 (World v0.2/v0.4) and separately
versioned selected/rendering paths retain their contracts. PR #202 supplies no new
personal context to selected Attention paths. The reviewed-meaning path is not a
newly enabled capstone capability. An old publication is read, not silently recomposed.

## 4. Executive-summary quality

`FinalBriefContent.summary` is structurally sufficient: one `BriefBlock` contains
text (up to 8,000 characters) and up to 30 approved finding references. Multiple
sentences or short paragraphs can carry approximately two to four useful takeaways
when warranted. No extra field, role or fixed takeaway count is needed. Existing
inconclusive handling permits an honest inability to answer without invented facts.
Reference validation establishes closure, not semantic entailment or good ordering.

| Directly inspected example (sanitized paraphrase) | What works | Residual issue and interpretation |
| --- | --- | --- |
| A-01, AI | Opens with the scoped trial slowdown, then vendor checking guidance and the absence of an established benefit comparison. This is an answer, not an introduction. | Practical meaning and beginner vocabulary remain limited; more explanation cannot supply missing benefit evidence. |
| B-01, AI | Leads with absence of a general productivity benefit, then sampled security weaknesses, conditional repair and the guidance/effectiveness distinction. Negative evidence is prominent. | Literal finding codes appear in prose; six referenced findings in one paragraph increase density. #202 already instructs plain expression; current incidence is unmeasured. |
| B-05, AI | Trial result is population/tool scoped, and checking advice is explicitly vendor guidance rather than proof of sufficiency. | The missing benefits comparison is explicit only in unresolved requirements. The summary also does not mention the separately retained experimental-artifact caution. Whether each omission misleads needs materiality judgment, not automatic duplication of every caveat. |
| XD-PY-01 | Optional build, potential parallel benefit, nonautomatic gains and compatibility/synchronization/overhead appear immediately. | GIL is unexplained in the opening; the full brief expands the name without an intuitive model. #198 directly targets this; source-supported explanation must be assessed. |
| XD-CR-03 | Reports three recorded wins and absence of individual player statistics; it does not invent tactical explanations. | The uninspected requested men's semifinal is explicit only later, in unanswered requirements. This is a confirmed opening-coverage weakness, although the complete brief preserves it. |

Summary references and finding-to-public-source references resolved in all 14
exports checked. This is **structural closure only**; this task did not redo a
full independent audit against every source passage. The earlier independent
assessments and actual Fidelity verdicts remain separate evidence. Relevant frozen
source mappings include the [productivity study](https://arxiv.org/abs/2507.09089v2),
[GitHub checking guidance](https://docs.github.com/en/copilot/tutorials/review-ai-generated-code),
[Python free-threading HOWTO](https://docs.python.org/3.14/howto/free-threading-python.html),
[PEP 779](https://peps.python.org/pep-0779/), and Cricsheet's
[men's final](https://cricsheet.org/downloads/2024_male_json.zip#1415755.json),
[women's semifinal](https://cricsheet.org/downloads/2025_female_json.zip#1490442.json)
and [women's final](https://cricsheet.org/downloads/2025_female_json.zip#1490443.json)
archive mappings. These links identify provenance; new live
versions cannot replace the retained inspected windows.

The opening should communicate supported conclusions, their significance and any
qualification that changes their interpretation. It need not repeat every detail.
A truthful PARTIAL result may principally say which answer is supported and which
question remains open. For Cricket, match records do not warrant manufactured
adoption-style advice; for AI, vendor checking recommendations are not measured
proof of effectiveness. Editorial ordering is allowed, SEND/DEFER/SUPPRESS is not
Composer authority. Full required coverage and independent Fidelity remain binding.

## 5. Reading experience and overlap

Current Academic Demo article order is **status → old-version notice → title →
publication date → optional Attention rationale → summary/citations → findings →
optional explanation → uncertainties → limitations → unanswered requirements →
cutoff → sources**. Summary placement before findings is correct, but it has no
heading or distinct styling. Latest-title selection repeats the article title.
The meaningful PARTIAL/INCONCLUSIVE labels already avoid claiming completion.

The [web stylesheet](https://github.com/suyog19/personalized-information-brief/blob/8b88e9f9d788c40f333d8a61fc2f61b7af9716bb/web/src/style.css) provides a 620px reading column,
1.6 line height, wrapping for prose/source lists, a small-screen shell adjustment
and visible focus outlines. Article title/subheadings use h3/h4 beneath the inbox h2.
Long titles and source names can wrap; summary/finding citations are repeated source
lists, not inline claim annotations. Global list arrows/borders and per-item padding
may add noise and height; their actual accessibility/visual effect is unverified.
Optional empty explanation is already omitted. Large limitation lists remain fully
expanded; the Python specialist has 14 and all 14 briefs have empty explanations.
The latter is a content observation, not a request to force filler sections.

The [Consumer renderer](https://github.com/suyog19/personalized-information-brief/blob/8b88e9f9d788c40f333d8a61fc2f61b7af9716bb/consumer/src/Briefs.tsx) has a dedicated brief route,
back link, h1 title, h2 sections, title focus and a different
[stylesheet](https://github.com/suyog19/personalized-information-brief/blob/8b88e9f9d788c40f333d8a61fc2f61b7af9716bb/consumer/src/style.css). It also puts an unlabeled summary first;
the historical 360px fixture visibly shows that order. It always renders the Key
findings heading, even with no findings, whereas web omits an empty findings section.
Consumer detail revalidates on focus/visibility and at most 15-second intervals
bounded by retention; web refreshes on its dependencies/reselection/reload rather
than the same lease. Server read guards remain authoritative in both. This source
difference is not a newly verified live revocation result or scope to alter retention.

Snapshot attribution differs materially: web rejects navigation to
`pib-snapshot.invalid`, labels local replay and displays mapping URLs as attribution
text; Consumer's HTTP(S) sanitizer lacks that hostname exclusion and its renderer
does not provide the same replay fallback. Prioritize web for the capstone; do not
claim the two experiences are equivalent or broaden #191 into a Consumer rewrite.
Preserve existing safe URL checks, no credential-bearing links, `noopener noreferrer`,
source licences/attribution, owner reads and unavailable-content handling.

**Visual limitation:** a temporary ignored harness bundled current `App` and
scripted fixtures without backend/provider access. Browser inventory returned
“browser access host is unavailable”; native access then stopped because the guard
could not determine the current browser URL confidently. No bypass or browser-test
fallback was used. The harness was not visually inspected and its server was stopped.
No retained installation was started, signed into or modified. Long-title, many-source,
many-limitation, inconclusive, historical, expired and unavailable current desktop/
mobile layouts remain to be visually checked. No screen-reader, zoom or contrast
acceptance is claimed. The existing historical Consumer image is the only screenshot
inspected; it cannot establish current Academic Demo behavior.

| Concern | Already implemented by #202 | Distinct #191 question |
| --- | --- | --- |
| #198 reader adaptation | Authorized terminology/definitions, depth, supported practical explanation, preferences and editorial ordering; explicit requests override remembered expertise. Applies neutral defaults without guidance. | Does the reader understand the answer and significance immediately? A personalized explanation alone does not establish that. |
| #200 qualification clarity | Same-call plain wording; scientific uncertainty distinguished from missing evidence/bookkeeping; equivalent renderings may share text while every original mapping/condition survives. | Can the reader find the major open question before traversing all findings? Do not solve repetition by hiding qualifications. |
| #191 executive opening | General readability and citation obligations pre-exist. `READER_GUIDANCE` has no explicit main-answer/importance/2–4-takeaway instruction. | Reliability of opening usefulness remains an evaluation gap; historical openings already provide positive evidence. |

`READER_FIDELITY_GUIDANCE` rejects unsupported explanations, leaked narratives,
distorted scope/qualifications and misleading emphasis. It explicitly avoids rejection
solely for style. `QualificationRendering` retains original IDs and original visible
arrays; shared wording is not permission to merge distinct conditions. These are
useful existing boundaries, not a reason for another style publication gate.

## 6. Root-cause and correction matrix

| Problem | Evidence | Root cause confidence | Already addressed? | Minimal correction | Verification |
| --- | --- | --- | --- | --- | --- |
| Missing summary field | Current contract, all 14 exports and both renderers have one | Confirmed absent as a defect | Existing contract sufficient | None | Contract/reference regression |
| Generic introduction instead of answer | Direct historical summaries mostly contradict this concern | Unverified general failure; new-path reliability unknown | Existing readable-composition guidance | Measure before retuning | Fixed-input opening rubric |
| Main missing question late | XD-CR-03 semifinal and B-05 benefit gap occur in later unanswered arrays | Confirmed historical placement; current generation unknown | Content preserved, not made prominent | Surface existing unanswered requirements near opening | Exact-text/order tests plus reader task |
| Hard-to-reach/unlabeled opening | App/ResearchResult/BriefInbox order and CSS | Confirmed structure; visual magnitude unknown | Summary already precedes findings | Direct article anchor and named summary region | Browser focus/scroll/reflow inspection |
| Beginner vocabulary/practical meaning | Baseline assessments; XD-PY-01 direct content | Confirmed historical; mixed evidence/writing causes | #198 instructions/wiring implemented, benefit pending | Evaluate existing guidance | Same Research, suitable readers/explicit override |
| Repetition/internal IDs | B-01/B-04 summary IDs; 5–14 limitations in exports; assessment reports | Confirmed historical; some distinct caveats are necessary | #200 wording implemented, benefit pending | Measure; preserve mappings, no UI regex rewriting | Meaning-by-original-caveat audit |
| Missing fourth match/benefit/methods | Baseline acquisition/approved Research | Research/source opportunity; not summary schema | #199 metadata implemented, coverage pending | Keep #199 evaluation separate | Actual inspections and requirement coverage |
| Comprehension and small-screen usability | No current visuals or new human judgment | Evaluation gap | Historical fixtures/control tests only | Combined evaluation and current browser review | WIN/TIE/HARM/UNASSESSABLE |

## 7. Alternatives and preferred minimal design

| Option | Benefit and evidence | Likely change locations | Complexity / regression risk | Verification and campaign impact |
| --- | --- | --- | --- | --- |
| A — Composer instructions only | Could make supported answer, significance and major uncertainty more consistent. Historical omissions support a targeted hypothesis, but most openings already answer first and #202 is unmeasured. Does not resolve navigation/hierarchy. | `brief_presentation.py` or version-scoped Composer branch; version constants, admission/replay/publication version checks, relevant contracts/tests wherever the new pin requires them | Moderate because changing instructions under an existing version would break attribution; semantic omission/overcompression risk | Deterministic routing/veto tests plus same-input genuine comparisons. Replacing an existing arm confounds #202 versus #191 unless an extra reference arm is retained. |
| **B — UI only (preferred)** | Makes already substantive content easier to find and recorded gaps harder to overlook. Directly addresses source-confirmed structure without speculative extra prose guidance. | `web/src/App.tsx`, `ResearchResult.tsx`, `BriefInbox.tsx`, `style.css`; existing corresponding unit/browser tests and behavior documentation | Small to moderate frontend change; focus, stale availability and section-order risks; no generated-content/version change | Same brief bytes through both renderers; no additional provider calls. Visual acceptance still required. |
| C — Both | Adds A's possible semantic benefit to B's navigation benefit | Union of A/B | Greater scope and attribution burden; not justified before testing #202 | Needs a controlled #202 reference to attribute prompt gain; avoid another broad campaign. |
| D — No immediate change | Maximizes time for measuring existing improvements; defensible if schedule precludes safe browser verification | Evaluation supplement only | Lowest engineering risk, leaves confirmed hierarchy issue | Existing campaign can measure openings, but cannot demonstrate a new #191 reading improvement. |

Preferred implementation boundaries, **after approval**:

1. **Reach the article:** in App's saved-request heading area, show a simple “Read
   published brief” anchor to the existing `#brief-inbox` only after ResearchResult's
   successful ordinary status read reports `briefs_available`. Pass that read-only
   availability through a small optional callback; scope/reset it by tracking ID,
   session and refresh lifecycle. Do not infer a publication from completed Research,
   a list preview or Composer disposition. The inbox still performs its exact owned
   publication GET. Do not reorder or collapse consent/monitoring controls.
2. **Name the opening:** wrap the existing summary and its existing citations in a
   section headed “At a glance” (h4 under the article h3), with restrained spacing/
   border using current CSS. Preserve its text, line breaks, references and links.
   Use ordinary readable type, not a larger hero or arbitrary line clamp.
3. **Expose recorded gaps:** move complete existing “What remains uncertain” and
   “Questions still unanswered” sections immediately after the summary/citations,
   before findings; render each array once, unchanged and expanded. In these 14
   exports those arrays contain 0–3 and 0–2 entries respectively, so this is bounded
   in the observed sample. Maximum contract sizes may still be large; verify that
   stress case without clipping. Keep all Limitations expanded in their existing
   detailed position and retain source-specific caveats in generated claims.
   This improves gap visibility; it cannot guarantee every material limitation is
   already expressed in the opening. That remains a semantic evaluation question.
4. **Preserve navigation/accessibility:** make the anchor target programmatically
   focusable and transfer focus on explicit activation after the inbox mounts;
   preserve deep-link/old-version selection, keyboard outlines and normal scrolling.
   An unavailable/expired publication must retain its error state and clear rendered
   content under existing handling. Do not cache a rendered brief to make navigation work.

This is one reading-surface change, not a dedicated new page or design system.
Do not collapse source attribution, move warnings into hidden disclosures, select
“top” caveats algorithmically, rewrite stored prose in JavaScript or add a summary
schema. Consumer changes are deferred. Update README/status/architecture references
only as needed when the approved behavior is implemented, without another design file.

## 8. Verification and one combined Development evaluation

### Unpaid engineering verification

For the proposed UI change extend existing `App`/`BriefInbox`/`ResearchResult` tests:
publication availability isolation/reset, exact detail GET, anchor/focus behavior,
heading hierarchy, unchanged summary/citation inventory, all uncertainty/unanswered
entries visible exactly once, and every limitation still present. Preserve existing
401/404, empty history, older selection, empty explanation and unsafe-link cases.
Use a fixture whose summary omits a recorded gap to prove that the gap is visibly
available before findings, without pretending the fixture measures semantic quality.

Run relevant Vitest and `npm --prefix web run build`. Extend/reuse
`web/browser-tests/briefs.spec.ts` at 360/1440px, adding 320px/zoom and keyboard checks
as appropriate. Visually inspect long titles, many citations/limitations, no
explanation, partial/inconclusive/no-finding, old-version and unavailable/expiry
states. Use approved existing publications or explicit scripted fixtures, clearly
labeled. Inspect actual first viewport after activating the entry link, not just
a full-page image. Source withdrawal/retention controls require relevant existing
integration coverage if those paths are touched; this proposal does not touch them.

For this **documentation task**, Windows `npm test -- src/BriefInbox.test.tsx
src/SnapshotResearch.test.tsx` in `web/` passed **15 tests in two files**. Existing
control cases cover historical selection, absent explanation, inconclusive labels,
unsafe source links and unavailable content. These are not visual, real-auth or
genuine-model acceptance. `py -3.11 scripts/check_onboarding_readiness.py` passed
(5,348 tracked paths / 2,371 relative Markdown links); all 20 local links in this
report resolved, and `git diff --cached --check` passed. This is a working-tree
documentation check, not privacy or Git-history clearance. Backend Ruff/mypy/pytest,
PostgreSQL/Dapr, full frontend and browser
suites were not rerun; no code changed. No macOS/Linux-host acceptance is inferred.

### Integrate #191 without a separate paid campaign

Use the existing [coordinated plan](issue-188-coordinated-development-plan-2026-11-16.md)
unchanged as the starting scope: up to 12 isolated compositions (old v0.12 neutral,
merged v0.13 neutral, merged v0.13 guided plus bounded controls), six Research
journeys and the existing independent Fidelity calls/accounting. Apply the approved
UI change to **the same generated brief bytes** for old/new presentation comparisons.
UI Option B adds **zero compositions, zero Fidelity calls and zero provider cost**.
The plan's 24 first-attempt / up-to-48 bounded Composer/Fidelity role calls and
approximately 170–230 total-request estimate remain planning estimates, not authority.
No new paid semantic judge is required; use human/independent review already planned.

Before seeing new outputs, freeze a #191 assessment supplement in the new private
Development manifest; do not amend frozen rubric/scenario files. For each artifact,
record input/evidence/finding/qualification/source-release digests, approved Research
and rights, accepted meaning, prompt/schema/model/options, consent/context binding,
cutoff, attempt/review/operation IDs, costs, unknown exposure, latency and viewport.
Expired/unavailable inputs remain UNASSESSABLE. Retained published JSON alone is not
the complete `BriefInput`; do not reconstruct missing evaluation inputs from prose.

Judge separately, with the intended reader and accepted question supplied:

- **Opening:** after reading only the opening, can the reader state the supported
  main answer, genuinely important takeaways, why they matter where supported, and
  the uncertainty/gap that changes interpretation? Distinguish introduction from
  conclusion; allow fewer takeaways or no conclusion when evidence requires it.
- **Integrity:** compare every material opening assertion with approved findings/
  source windows; check adverse evidence, contradictions, dates/populations,
  recommendation support and scope. Audit each qualification rendering against its
  original entry, not sentence counts. Citation IDs alone cannot pass this check.
- **Reader utility:** comprehension, technical appropriateness, useful depth,
  practical meaning, ordering and cognitive load; no reward solely for brevity,
  attractive formatting or more technical vocabulary.
- **UI:** first-screen answer/gap visibility after the read link, keyboard/focus,
  source access and mobile/desktop navigation. Assess identical content in both
  layouts. Use separate readers or counterbalanced order to reduce learning effects;
  appearance cannot be blinded, so disclose that limitation.

Report **WIN / TIE / HARM / UNASSESSABLE** for opening/content and reading experience
separately, with reasons and omission/citation/privacy/rights regressions. Existing
Fidelity and deterministic vetoes remain hard constraints, never averaged into a
style score. Baseline-vs-merged composition conclusions require the same authentic
approved input and permitted owner context; different source investigations cannot
establish a summarization gain. Historical 14-journey outputs are descriptive
references unless exact controlled input equality is established. #199 is judged
by acquired requirement coverage, not an improved-looking summary.

If v0.13 still obscures significance or omits a materially necessary qualification
after this assessment, retain the failure and seek a **focused same-call, versioned
Composer refinement** rather than another role. Candidate wording would ask for
the supported main answer, significance and interpretation-changing uncertainty
in `summary`, without fixed counts, unsupported recommendations or factual selection.
That is a conditional next decision, not part of Option B. A separately approved
three-artifact paired refinement would add **three compositions + three Fidelity
reviews = six first-attempt role calls, at most 12 under the two-attempt bound**,
plus existing privacy processing/repairs. Obtain an incremental quote/ceiling then;
do not silently spend or pretend it fits an unchanged funded allowance.

Preserve all failed/withheld outputs, historical gaps and ledgers. Formal Validation
uses genuinely fresh, precommitted scenarios/reader combinations; exposed C-01–C-06
remain Development. Do not inspect sealed Holdout. A later owner-viewed authentic
demo remains pending; scripted layout tests cannot satisfy it.

## 9. GO / HOLD and owner decision

**GO to one focused UI implementation after approval of Option B's scope.** This
is a proportionate response to demonstrated structure and specific late gaps,
while allowing #202's already implemented writing behavior to be measured once.
**HOLD on claims of clearer genuine summaries, completed #191 acceptance, or visual
acceptance** until the controlled campaign and actual current browser review.
If browser verification remains unavailable, the change may be reviewable in code,
but its visual acceptance must remain explicitly pending; Option D is preferable
to claiming an unseen capstone experience is finished.

The immediate owner decision is whether to approve the four-file web scope above.
Paid campaign authorization and its finite ceiling remain a separate later decision
after artifact eligibility and reservations are quoted. No new architecture,
agent, schema, publication gate, source permission or policy decision is requested.
Cross-lane Product/Platform and Evidence/Fidelity review is recommended.

Preserve Research review and Fidelity independence, approved finding/citation closure,
qualifications/unmet requirements, source/consent/retention/ownership controls,
immutable historical briefs, replay/recovery and financial admission/accounting.
Research, Agent #1, World Knowledge, Attention and Feedback Adaptation are unchanged;
editorial prominence grants no Attention selection authority. Do not merge/deploy,
repair diagnostic capture or alter any retained installation as part of this report.
