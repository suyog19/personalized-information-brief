# Research efficiency tools — offline results, 12 October 2026

Three focused capabilities are implemented under this additive experimental
directory: preliminary candidate eligibility, authorized section/passage inspection,
and evidence-conscious advisory research state. **No CP-01 rerun, model/search calls
or new external source acquisition.** The existing CP-01 INCONCLUSIVE result remains
unchanged; these tests do not establish improved LLM reasoning or research quality.

Reference: [owner review](https://github.com/suyog19/personalized-information-brief/pull/72#issuecomment-6127358733).
Implementation begins from PR head `a770e74`. No changes to production PII, canonical
semantics, methodology, evaluator, decision-safety gate, old metrics or run limits.
No new dependencies, agent or document-processing framework.

## Candidate selection and final authority

`candidate_eligibility()` applies the existing CP-01 `admitted_url()` host/path/HTTPS
boundary and requires a recorded source-rights class. It adds
`inspection_eligibility.inspectable_under_current_admission`, an explicit reason
and `final_fetch_and_retention_authorized=false`. Candidate metadata remains
discovery only; snippets and descriptions are omitted. The actual authorized classes
are exposed in the tool catalog, including readable path-prefix descriptions.
The policy is not widened and no provider/source order is imposed.

URL eligibility is preliminary, not permission to acquire or retain. Every actual
inspection repeats the URL check and invokes a trusted authorization callback
before acquisition or cached reuse. The content-rights callback must separately
permit retention; it runs again on reuse. Revocation or an unavailable authorization
check returns no text. HTTP/redirect/source-identity/MIME/size failures fail closed.

This package has **no live transport adapter or paid execution entry point**.
Its injected acquisition/search callbacks make the same tool interface testable
offline. A future live recovery must bind trusted adapters that enforce fresh
admission, account/ledger/operation limits, public-IP/TLS/robots and source rights
before transport. Test callbacks and old committed admission do not grant live
authorization. The frozen runner is not modified or silently made runnable.

## Bounded inspection and reuse

`Inspector` extends the inspection abstraction with `index_only`, `section`,
`start` and `limit`. It keeps the existing 1 MiB original-wire, 24,000-character
passage and eight-document ceilings. The default passage is 4,000 characters;
section indexes page at 200 entries. Start offsets in index mode select index
pages; in passage mode they select character offsets within the document/section.

The stdlib HTML parser prefers article/main/content regions, removes marked
navigation/TOC and excludes script/style/header/footer/sidebar material. A labeled
preformatted TOC before real structural headings is removed. Plain text supports
conservative numbered-heading detection, excluding dotted-leader TOC entries.
Actual heading bodies determine section boundaries; index/title-only responses
are metadata, never evidence. Empty section bodies and heading-only windows are
not returned as evidence.

The researcher can inspect a later body or another bounded window from a per-run
authorized snapshot without acquiring the original again. The same normalized
URL and same selection return the prior passage reference. Normalization changes
only hostname case/default HTTPS port; it does not broaden paths, allow fragments
or queries, or merge different source URLs. Overlapping previously delivered body
characters are not counted again as progress.

Each observation carries original URL, original acquisition time, current
inspection time, whole-wire SHA-256, rendered-text SHA-256, extractor version,
section reference, rendered character offsets, passage SHA-256, rights and explicit
truncation/remaining-selection indicators. Offsets are in the reproducible rendered
text, **not original HTML byte offsets**; HTML/entity/whitespace transformations
are named and replayable against the immutable original. Cache reuse retains
original retrieval time and explicitly does not establish current-world freshness.
Receipts and section indexes returned to the agent cannot mutate stored snapshots.

## Research state and autonomy

`ResearchTools` annotates discovery, exposes inspection, accepts agent-authored
findings and allows the agent to finish at any point. The initial context and
methodology are copied unchanged. Its review packet contains only the actual
returned passage observations, never uninspected whole-document content or a TOC
promoted into evidence.

Requested aspects are derived generically from the accepted goal and REQUIRED
INCLUDE requirements; exclusions are not turned into research targets. Each aspect
begins UNRESOLVED. The agent can record an unresolved explanation without evidence,
or link an assessment to actual inspected passage IDs. Links are labeled
EVIDENCE_LINKED_UNVERIFIED: they do not automatically establish semantic support.
The existing evaluator/publication controls remain responsible for final review.

The advisory state separates newly eligible discovery candidates from newly
inspected non-heading body characters, and reports the consecutive actions without
new inspected evidence. Denials, repeated/overlapping passages, indexes and finding
bookkeeping do not invent acquisition progress. New text is potential acquisition
progress, not proof of relevance, independent corroboration or entailment.

No fixed streak threshold forces a stop, query, number of sources or provider switch.
Available choices remain reconsidering strategy, continuing if useful, or finishing
truthfully with gaps. Offline scripted decisions demonstrate direct inspection
without prior search, independent query/provider choices, repeated refinement with
the same provider, and early INCONCLUSIVE finish. They do not show an LLM will choose
those actions or stop efficiently.

## Before/after demonstrations

`demonstration.json` is reproducible by `demo.py`, using the existing licensed
CP-01 raw capture and original policy. It is an offline tool demonstration, not
a replayed model outcome or an edited historical result.

| Observed failure pattern | Offline behavior now demonstrated |
| --- | --- |
| Eight of ten historical inspect choices were host-denied | All eight are flagged preliminary-ineligible at selection time; both historically eligible choices remain eligible |
| Cross-host Google near-match looked plausible | `developers.google.com` and `docs.cloud.google.com` retain different eligibility; no extra host authorization |
| Same original acquired twice, same truncated prefix | One local fixture read supports index, later passage and repeat; repeat has the same reference and zero new body characters |
| Original prefix stopped at the start of §1.3.4 | Generic position-based selection delivers 600 characters of §2.1 Client Types at rendered offsets 25,344–25,944 from the retained original |
| Large synthetic report's relevant result after 24,000 characters | Later Findings body exposes the synthetic 27-unit observation, excluding menus, TOC titles and empty-heading bodies |
| No visible unresolved comparison coverage | All six CP-01 dimensions remain explicitly UNRESOLVED in advisory scratch |
| Duplicate/denied actions consume effort without new evidence | Streak/history expose zero new inspected evidence separately from fresh body windows and new discovery candidates |
| No finish within the historical 14 calls | Scripted agent can select an early PARTIAL/INCONCLUSIVE path; actual improved model stopping is untested |

The retained document is attributed to IETF and its original authors under the
publication-time BCP 78/TLP notice already recorded in the CP-01 source rights.
This stage references that original artifact and its retained notices rather than
publishing a new copied source corpus. The later section was **not** inspected by
the historical CP-01 researcher; the offline derivation cannot retroactively improve
its claim support. The synthetic report is authored test material.

## Actual verification, preservation and limitations

**77 relevant offline tests passed:** 24 new independent/combined tests, plus the
unchanged 18 CP-01, 14 safety-gate, 6 original pilot, 9 context and 6 calibration
tests. New tests include final authorization/retention denial, cache revocation,
bounded size/document/index limits, provenance and integrity, later passages,
duplicate/overlap reuse, mutable-output isolation, unresolved/invalid finding
references, advisory progress, autonomous choices and network-disabled retained
capture demonstration.

All four prior evidence verifiers passed; existing safety preservation and the new
offline demonstration/preservation verifier passed. New credential and staged
whitespace checks passed. No hosted CI or semantic-model reliability claim.

Run without paid dispatch:

```powershell
python -m unittest discover -s research-poc/cross-provider-pilot/20261012-research-efficiency -p test_efficiency.py -v
python research-poc/cross-provider-pilot/20261012-research-efficiency/demo.py
python research-poc/cross-provider-pilot/20261012-research-efficiency/verify_offline.py
```

`preservation.json` pins all **421 historical tracked files** across SF-01,
fixed-context, calibration, decision-safety and CP-01, and all **four permanent
financial ledgers**. Byte hashes, unchanged Git content, frozen snapshot equality,
ledger chain/exposure and no unresolved holds are checked. Original decisions,
verdicts, prompts, source material, fixtures, metrics, reports and ledgers are
unchanged. Shared conservative expenditure remains **$0.1511420**, remaining
**$4.8488580** of $5. New paid calls/acquisitions/spend: **0 / 0 / $0**. No billing or
subscription changes and no new financial ledger created.

Limits: HTML region/TOC removal and plain-text heading detection are conservative
heuristics, not a universal parser; poor markup can omit useful text or require
explicit window selection. PDF/OCR, dynamic content, archive persistence and cache
revalidation are not implemented. The snapshot cache is per-run; a changed remote
document needs separately authorized acquisition, not an assertion of freshness.
Rights/transport callbacks still need admission and integration for any future live
recovery. Novel characters can be irrelevant; agent-linked aspects can be wrong.
The gate still cannot detect silent no-issue false approvals such as SF-01 A/C.

CP-01 remains INCONCLUSIVE, with no API-key evidence or completed comparison. No
recovery, A/B comparison, CX-01, prompt tuning or provider exploration ran. PR #72
remains draft/unmerged and #71 untouched. A later controlled recovery must separately
test whether these tools improve actual choices and useful evidence per action.
