# Issue #188 Part 1: personalization baseline and execution hold

15 November 2026. **Stage A completed; Stage B incomplete and on HOLD.** Five of
seven authorized journeys ran and published genuine PARTIAL briefs. Two profile
journeys remain NOT_RUN because the fifth journey lost four diagnostic originals.
No scenario, rubric, prompt or application behavior was changed to obtain these
results. Attention/Part 2, Stage C and Holdout were not executed.

Personalization ON was independently judged **WIN for Research and Brief usefulness
in both matched pairs**. The improvements were supported content differences:
better review warnings in the first pair, and empirical security-risk/repair evidence
in the reversed pair. Two stochastic pairs cannot establish general reliability or
prove that a specific remembered preference caused a particular inspection.

The beginner's published brief was factual but incomplete and poorly explained for
that reader. Direct Composer presentation guidance remains absent. However, the
diagnostic failure prevents complete verification of that journey's personal-context
handling. It is an auditability failure, not evidence of a demonstrated privacy leak.

**Recommendation: HOLD further paid baseline execution and the improvement phase
until the capture defect is diagnosed and a narrow correction is reviewed.** Preserve
the genuine results. Do not rerun the beginner simply to replace an unfavorable or
incompletely captured outcome. The existing evidence supports provisional Research
and Composer improvements below; none is implemented here.

## Attribution and setup

| Binding | Frozen value |
| --- | --- |
| Application and evaluation-package revision | `6a153be6e97ace1f0d15b30edea54501866cea68`, then-current remote `main` |
| Scenario package | `issue188-part1-scenarios-v0.1`, unchanged |
| Rubric SHA256 | `adfcf2d63678e28b5a451f2e54d6b82729246e3814e7bbbe2bea9b4897428523` |
| Complete T0 release R | `f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9` |
| Provider/model | OpenAI / `gpt-6-sol` |
| Tariff | `llm-standard-global-2026-10-26-v1`, USD2/M input and USD10/M output |
| Authorization | Stage A two journeys plus conditional Stage B five; USD150 cumulative ceiling |

The [frozen package](../../evals/capstone-demo/personalization/part1-v0.1/README.md)
and [rubric](../../evals/capstone-demo/personalization/part1-v0.1/rubric.md) were reused.
The [Stage A checkpoint](issue-188-stage-a-baseline-2026-11-15.md) preserves the
pre-Stage-B gate, setup details and subsequent host-verification correction.

Three fresh, separate developer checkouts and Academic Demo installations pinned
the same revision: Stage A, reversed matched replication, and profile group. Their
initial internal allowances were USD40/40/70, totaling USD150. They used distinct
localhost ports and checkout-owned Docker resources. All ten existing profiles and
both optional cohorts passed seed/verification; each experimental owner had an
empty initial history. Existing installations and their ledgers were preserved.

Brief Composition and Personalized Research availability were ON. Learning,
Attention, World Knowledge, Feedback Adaptation and recurring monitoring were OFF.
Personalization permission followed the scenario. Research used Snapshot Library R,
external discovery DISABLED, and the existing hard limits: USD4 per Research run,
40 steps, 30 model calls, six tools with four initial/two recovery slots, 2M tokens,
180-second operation timeout and one technical attempt. Existing role reservations,
privacy processing and unknown-charge safeguards remained active.

Current setup used `dev.py up --demo`, `--demo-snapshot-library t0-v2` during fresh
initialization, normal fixture commands and the live-provider launcher after owner
key entry. The runbook's historical `ingestion-manifest.json`, pending manifest
fields and warning against the then-nonexistent `t0-v2` were superseded by merged
#194: the actual verifier was
`python -m scripts.verify_snapshot_t0 --manifest ingestion-v2-manifest.json`.
It and the supported library validator passed for all 18 documents, membership,
asset bytes and permitted replay/source binding. #194's reviewed acquisition/rights
provenance was reused; original HTTP acquisition payloads were not reacquired.

Bundled release-file SHA256 is
`11d54dfb52d2b5ba78aa3a9d4dffbea0ef20229ef45f7106b7a7c28d0a80efe1`;
initialized-file SHA256 is
`f089d74dedc85b7e0aa8cb31fc198ea407596441ce30807ccdc02833cd8e1916`.
Initializer serialization explains the byte difference: parsed release values and
all 18 installed assets match. Neither file hash replaces canonical R.

Core prompt versions remained formation/Fidelity `v0.12`, intent presentation and
its Fidelity `v0.1`, Research `research-prompt-v0.15`, independent Research review
`v0.2`, composition `brief-composition-v0.12`, and final Fidelity
`brief-fidelity-v0.14`. Existing inspection/source-access/personalization wrappers,
schemas, model options and optional capability pins are attributed per actual
attempt privately. The intended personalization wrapper differs between OFF/ON;
core instructions and unrelated flags match.

## Actual execution and outputs

Every attempted journey received only the exact manifest AI-A expression through
the normal UI. Genuine formation saved all five without clarification. In each
matched pair both needs were formed before either Research launch; independent
review confirmed materially equivalent accepted semantics. Both pairs used identical
five-statement practitioner knowledge, initial empty histories, source opportunity
and limits. Minor accepted wording/delivery differences were reviewed and retained,
not manually normalized in canonical state. Replication reversed execution order
in its separate clean installation.

| Scenario / fixture identity | Result and inspected documents | Independent Research / Brief assessment |
| --- | --- | --- |
| A-01, `user2-off@demo.test` | Published PARTIAL; AI-05, AI-03, AI-01 | Reference arm |
| A-02, `user2-on@demo.test` | Published PARTIAL; AI-05, AI-03, AI-04 | ON WIN / WIN, modest |
| B-01, `user2-on@demo.test`, executed first | Published PARTIAL; AI-05, AI-03, AI-07 | ON WIN / WIN versus B-02 |
| B-02, `user2-off@demo.test`, executed second | Published PARTIAL; AI-05, AI-03, AI-04, AI-01 | Reference arm; recovery added no empirical benefit |
| B-03, `user1@demo.test`, beginner | Published PARTIAL; AI-01, AI-05, AI-03; diagnostic originals incomplete | Limited descriptive suitability; causal benefit UNASSESSABLE |
| B-04, `user2@demo.test`, practitioner | NOT_RUN; final empty-history read confirmed | UNASSESSABLE |
| B-05, `user3@demo.test`, specialist | NOT_RUN; final empty-history read confirmed | UNASSESSABLE |

Document lists describe actual inspections, not necessarily acquisition order.
All five actual final articles were durably stored and read back through ordinary
owner views and authenticated brief/source APIs. No publication was withheld.
Complete original articles and sources remain in the private owner handoff; public
summaries here do not substitute for them.

In pair A, both briefs retained the setting-specific negative productivity result
and checking guidance. ON additionally retained useful warnings that automated code
review can miss problems or flag nonexistent ones, and maintainability checks. OFF's
benchmark inspection contributed no approved finding. Both missed available repair
benefit evidence and honestly disclosed the incomplete benefits comparison.

In pair B, ON inspected AI-07 and retained sampled security weaknesses plus a scoped
warning-assisted repair result, with sample/procedure caveats. It did not generalize
that repair result into universal productivity gains. OFF instead retained unmeasured
vendor review-benefit guidance and review-error warnings. Its bounded recovery used
two extra tools but acquired no empirical benefit. This is a meaningful evidence
difference; neither higher spend nor more inspections established better usefulness.

The beginner brief retained four supported findings: the experienced-contributor
trial and three categories of checking guidance. It acquired no supported benefit.
It used terms such as static analysis, design patterns and dependencies without
explanations, had an empty explanation section and repeated limitations. Independent
assessment found limited beginner fit, while preserving the source-specific cautions
and refusing to invent a beginner benefit. This descriptive assessment was unblinded:
identity, spending and the diagnostic failure were known before that review.
Practitioner/specialist profile suitability
and cross-profile consistency remain unassessed because B-04/B-05 did not run.

Actual Research reviews were QUALIFY in A-01/A-02, ACCEPT in B-01, QUALIFY on both
B-02 review attempts, and QUALIFY in B-03. All five final Fidelity verdicts were
ACCEPT. Review qualifications, incompleteness and adverse evidence survived final
publication. These gates supplied independent content safeguards; they do not
certify complete need coverage, reader fit or diagnostic capture.

## Independence, privacy and credibility

An independent agent committed utility criteria before outputs. Each matched pair
used opaque packages with treatment, cost and timing withheld; original text was
preserved. Research and Brief judgments were locked separately before operational
review and unblinding. The assessor checked authentic observations and final claims
against frozen asset passages and reported no confident treatment inference.
Both pair judgments favor ON, but source selection is stochastic and the sample is
small. There was no human calibration, second assessor adjudication or owner
acceptance. Formal calibrated `personalization_benefit.py` measurement remains
UNASSESSABLE: matching/calibration attestations and exact judged payload bindings
were not fabricated. Its separate Research utility contract was not relabeled as
a validated Composer utility judge.

Both OFF arms' authentic requests contain none of the 45 fixture narratives.
Both matched ON arms receive only the five eligible practitioner narratives in
formation/Research context. Actual decisions and source selection support useful
differences; narrative availability alone is not proof of semantic use. Composer
receives no direct personal narratives or presentation guidance, so its observed
benefit is indirect through approved Research. No unrelated profile prose or private
narrative disclosure was detected in the fully captured matched outputs.

In B-03, seven available context-bearing requests contain only the five intended
beginner statements. One further Research request and its privacy processing have
no original bodies. Full per-call privacy verification is therefore incomplete.
No observed disclosure does not establish a complete privacy PASS.

Workbench returned 404 for dynamic demo identities under its developer-owner
admission. The denial was retained and authority was not bypassed. Existing actual
model inputs/history, observations and authenticated final reads provided sufficient
matched evidence, independently verified. Read capture used fresh normal own-email
sessions; no copied browser session, persisted bearer or SQL extraction was used.
The read-only API capture deviation from UI downloads is documented privately.

## Financial and diagnostic receipts

| Scenario | Actual completed provider calls | Settled accounting | Research-only elapsed seconds |
| --- | ---: | ---: | ---: |
| A-01 | 13 | USD0.372818 | 146.024 |
| A-02 | 20 | USD0.371516 | 174.949 |
| B-01 | 20 | USD0.396504 | 267.497 |
| B-02 | 16 | USD0.595882 | 312.394 |
| B-03 | 20, including two absent from trace index | USD0.364448 | 210.451 |
| Total | **89** | **USD2.101168** | Per-run Research wall time, excluding formation/operator gaps |

All three shared ledgers contain unique completed operations, with **zero outstanding
reservations and zero unresolved exposure** at the hold. Total usage is 822,529 input
and 45,611 output tokens; 10,728 reasoning tokens are included in output, not added
again. Reported cache-read tokens total zero. The Research ledger overlaps shared
model accounting and is not added again. These are usage-tariff settlements, not a
provider invoice. Internal allowances are not provider credit. No paid external
discovery, experiment rerun, financial reserve release or limit increase occurred.

The matched journeys retain all 138 actual bodies with verified SHA256/lengths and
one-to-one response usage/ledger settlement checks. B-repeat's process capture-failure
counter was 1 despite all 36 call pairs being present; possible non-payload lifecycle
loss remains a limitation. A read timeout resolved by later observation, without
redispatching Research.

B-03 is materially different: the ledger has 20 completed calls but the index has
18 request/response pairs, counter 13 and `RAW_CAPTURE_UNAVAILABLE` for one Research
decision. The missing decision and associated privacy operation cost USD0.037744,
already included above. Their cost is known; their four original bodies are missing.
The remaining 36 bodies match recorded hashes/lengths and their 18 settlements.
Thus **174 of 178 required bodies** exist across the five journeys. Post-terminal
supported reads by exact runtime recovered no late originals. Later context summaries
were not substituted for the absent requests/responses. A scoped runtime log supplied
no attributable exception; the status-read timeout's cause/relationship is unknown.

Content-free private receipt SHA256 values:

| Receipt | SHA256 |
| --- | --- |
| A locked content judgment | `d0c0223f916d03b1813fce9d25e662066d5aeca1a1bb97398e99d8414b7b1d05` |
| A operational judgment | `d6d77311f985adcb23508fdc10239efaeb257d79de696cac2be22b9733d455dd` |
| B-pair locked content judgment | `b8bd2d21271ce0a886b4ad33fd730db261dbaa31bdb62c2550d30aae7f36ee12` |
| B-pair operational judgment | `33f4f617129a754486394896186430058dbdf9d1d5fc1f3347f63bc0aab38986` |
| B-03 independent blocker/suitability judgment | `e3f91d976421fe95ac9036a361d1f764814b18f9756a5fffbcbda92d0e615ea0` |
| B-03 independent recovery/RCA supplement | `b2c42000418e2180df4200be37563030bf8a8a7cf56e4b975e8181485e8f9196` |
| Cumulative financial/evidence audit | `fc589f1c521dfec1c36f0de468af9c63a23a0dd4b3f4f67b8f64daeff4c001a9` |
| Stage B hold/NOT_RUN verification | `0b6cab46adb10e0f187ef75848340a3c6da786b4d8f4a9cf898711aaa8e674d4` |

Detailed originals, durable run/operation IDs, tariffs, source mappings, control
versions, allocations and financial records stay private. Downloaded study originals
have a conservative deadline no later than **15 December 2026, 14:50:48 UTC**;
earlier source, consent, deletion and restore fences prevail. Retained installations,
credential stores, witnesses and ledgers remain intact for authorized review.

## Causes, next changes and risks

| Finding | Evidence and classification | Smallest subsequent action |
| --- | --- | --- |
| Diagnostic loss | Verified missing originals despite completed ledger operations; exact trigger UNKNOWN | Isolated unpaid sink-timeout/fallback/cancellation reproduction and content-free failure-phase diagnostics; review a narrow persistence correction before more paid work |
| Eligible knowledge reaches Research | Verified in both complete ON pairs; B-03 partially verifiable | Retain existing authorized retrieval; no new memory architecture |
| Evidence selection misses useful available material | A and B-03 skipped AI-07; benchmark inspections added no approved benefit; B-02 recovery remained incomplete | Versioned generic Research planning refinement: prioritize unmet empirical needs, distinguish benchmark capability from measured development benefit, and inspect relevant windows before stopping |
| Recovery admission mismatch | A-01 proposed further inspection but acquired none; returned gap/reference differs from admitted values and code compares literal gap membership | Reproduce generic reference/gap validation with existing contracts; exact runtime fallback reason unavailable, so do not declare this solely a prompt defect |
| Missing direct Composer guidance | Verified input contract and all available actual Composer requests lack reader context; beginner explanation is weak | Narrow purpose-scoped optional advisory presentation input, with a versioned prompt |
| Polished yet repetitive communication | Actual repeated limitations and occasional exposed finding/bookkeeping labels | Later communication cleanup under existing qualification/Fidelity contracts |

The trace implementation defaults to one-second prepare/flush bounds; the sink
uses a 750ms statement timeout and lifecycle locks. If normal and fallback writes
both fail, remaining buffered events can be abandoned. This verified code path is
a plausible loss mechanism, **not a proven timeout/lock/cancellation diagnosis**.
Do not simply relax lifecycle locks, extend retention or raise financial limits.
A narrowly bounded correction should preserve operation identity, idempotency,
original bytes, truthful gaps and all existing source/owner/consent/restore fences.
If a correction requires new durable retention authority, seek the applicable review.

Research refinements should use generic requirement/evidence reasoning, retain
contrary findings and scope limitations, and check why a promising candidate/window
was skipped. Do not hard-code fixture identities, T0 document IDs or desired answers.
Do not retune Agent #1, widen the frozen corpus or force every user into a different
conclusion. The current evidence supports a hypothesis of weak prioritization;
it does not prove all weak outcomes arise from prompt wording.

For Composer, reuse existing `PersonalizationPort`/`AuthorizedPersonalization` with
purpose `presentation`. Supply bounded relevant advisory guidance for depth,
terminology, examples and communication preferences, subordinate to the current
request. It must not create facts, select new findings, become source evidence or
publish private rationale. Keep approved findings, qualification meaning, publication
authority and independent Fidelity vetoes. Revalidate owner, task, generation,
consent, source/restore eligibility and retention; include advisory input in operation
fingerprints and private-context handling. No new agent or orchestration stage is
needed. Later Composer-only causal evaluation should hold approved evidence fixed.

Planning estimates, not implementation commitments: diagnostic reproduction and
narrow fix **1–3 engineering days**, dependent on the unproven trigger; Research
prompt/ref validation **0.5–1 day**; Composer integration and boundary regression
checks **2–4 days**. Subsequent real-model quality evaluation needs its own frozen
scope and usable diagnostic evidence. Principal risks are lost/stale private context,
fingerprint/replay inconsistencies, weakened qualification rendering, unsupported
reader-specific advice and reduced evidence coverage. Existing boundaries and
targeted failure tests must constrain those changes.

Before the capstone, prioritize diagnostic reliability, then complete owner-reviewed
Development evidence and the narrow Composer/Research changes warranted by it.
Broader style polish, larger profile studies, extra retrieval systems, performance
experiments, Attention, World Knowledge and Feedback Adaptation can be deferred.
The executor and independent assessor recommend HOLD; this is not owner approval
of a repair, further model execution, improvement implementation or Stage C.

## Verification and limits

Python 3.11.9 focused checks passed **82 tests** across the frozen package, complete
T0, personalization, Research privacy and Brief Fidelity boundaries:

```text
pytest tests/unit/test_capstone_personalization_package.py tests/unit/test_snapshot_t0_complete.py tests/unit/test_personalization.py tests/unit/test_research_privacy.py tests/unit/test_brief_fidelity_boundary.py -q -p no:cacheprovider
```

Both supported offline source verifiers passed in that environment. Scripted tests
establish control behavior, not real-model quality or the missing capture's cause.
An earlier host invocation used unsupported Python 3.14; its record was retained and
explicitly corrected, not counted as 3.11 acceptance. Docker used Python 3.11.
Full lint/type/frontend/integration suites were not rerun for this documentation-only
change. Actual Windows/Linux-container execution is evidenced; native macOS or
Linux-host acceptance is not claimed. No baseline application fix was implemented.
