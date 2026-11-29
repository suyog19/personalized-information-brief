# Inspection find v0.1 (opt-in, Academic Demo only)

**Status:** off by default. This is the third fix in the retrieval batch, after the [inspection retry allowance](inspection-retry-allowance.md) and [access-challenge recognition](access-challenge-recognition.md).

## Problem

A page read returns one window of at most 6,000 characters. The research agent can move through a page by offset or by section heading, but it cannot see where a passage it needs is located.

Example from the 28 November P3 (RBI) rerun:

- The agent read a 38,526-character PIB year-end backgrounder.
- It saw only the first window, which covered growth and inflation.
- The page had just two headings, so there was no section to jump to.
- The repo-rate passage it was looking for sat beyond the window, and the agent gave up on the page.

## Behaviour

With `research-inspection-find` v0.1 pinned on a run, the agent's inspect decision may carry an optional `find` phrase of 2 to 80 characters, for example "repo rate".

- **Search.** The page reader looks for the first literal, case-insensitive occurrence of the phrase, starting at the requested `offset` (after the section jump, when a section is given). Line breaks and repeated spaces in the page count as a single space.
- **Window.** The ordinary window, of the same size and with the same storage, begins 1,000 characters before the match, so the surrounding sentence is readable.
- **Reported positions.** The reason returned to the agent states where the match starts, and where up to 10 further matches start beyond this window. The agent can set `offset` to one of those positions to continue.
- **No match.** If the phrase is absent, the read returns `UNAVAILABLE` with failure category `SECTION_UNAVAILABLE` and no observation.
- **PDFs.** Find is not applied to PDF pages. The requested PDF page window is read as usual, and the reason says that find was not used.
- **Privacy.** A phrase that looks like secret or payment data is not repeated in reasons or timelines.

## Why this respects the existing contracts

- **The reader does not judge relevance.** The HTML selection contract says the inspector "does not decide factual relevance". With find, the model chooses what to look for. Code only locates literal text, as it already does for section names. There is no ranking, scoring or intent matching in code.
- **Storage is unchanged.** Each read still stores one window of at most 6,000 characters. The whole page is never stored or passed to the model.
- **The locked agent schemas are unchanged.**
  - `ResearchInput`, `ResearchDecision`, `InspectRequest` and the other digest-locked schemas are untouched.
  - The phrase lives in a new versioned decision subclass, `FindGuardedResearchDecision`, which is selected only when the pin is present. Its output schema and prompt versions carry the suffix `-inspection-find-v0.1`.
  - On the tool side, `find_version` and `find` are optional fields on `ScopedInspectRequest`. They are omitted when absent, so existing receipts and fingerprints are unchanged.
- **Request identity includes the phrase.** A missed phrase therefore does not block a later plain read of the same URL through the denial guard or the inspection feedback.

## Interaction with the retry allowance

A missing section or find phrase is the agent's own locator choice: the site served the page. Such misses (`SECTION_UNAVAILABLE`) no longer earn retry credit. Site failures, such as blocked reads, unreachable pages and challenge pages, still do.

## Enabling it

```
PIB_RESEARCH_INSPECTION_FIND=1 python3.11 dev.py up --demo
```

- This is independent of the other two batch flags, and all three can be combined.
- The runtime refuses the flag outside the localhost Academic Demo.
- Admission requires the inspection denial guard v0.1, which configured Academic Demo snapshots always pin.
- No installation amendment is needed.

## For reviewers

This change adds a field to the research agent's decision output and a short, versioned instruction block. Both are opt-in and apply only in the demo. Because they change what the research agent may choose, the PR should get review from the research lane. Agent #1, the Intent Formation Agent, is not affected.

## Verification

`tests/unit/test_research_inspection_find.py` covers:

- **Matching.** Matches are literal, case-insensitive and tolerant of extra whitespace. Regex characters in the phrase are treated as plain text.
- **A P3-shaped long page.** The default window misses the passage, and find reaches it at character 19,313. The window starts 1,000 characters before the match and stays within 6,000 characters. A reported later match can be used to continue reading.
- **A missing phrase.** It admits no evidence, is categorised `SECTION_UNAVAILABLE` and earns no retry credit, while a site failure still earns credit.
- **Privacy.** A secret-like phrase is not repeated.
- **PDFs.** A PDF page is read normally and the reason says find was not applied. This test runs on Linux only.
- **Schemas.** The tool arguments require the phrase and its version together. The locked agent schemas have no `find` field. Find is only valid on an inspect decision.
- **Admission and flag.** The pin is refused with the wrong version, in the Runtime root, or without the denial guard. The bootstrap flag is limited to the demo.
- **Scripted run through the runtime.** The decision type, prompt and schema suffixes, and guidance are selected. The phrase reaches the tool arguments. A missed phrase is followed by a plain read of the same URL that still dispatches. The agent sees match positions in its history, and its locked request feedback never contains the phrase.

The real-model effect will be measured in the batch rerun of P3, P4 and P7.
