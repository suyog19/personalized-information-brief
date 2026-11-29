# Access-challenge recognition v0.1 (opt-in, Academic Demo only)

**Status:** off by default. This is the second fix in the retrieval batch, after the [inspection retry allowance](inspection-retry-allowance.md).

## Problem

Some sites answer an automated page read with HTTP 200 and an interstitial instead of the requested document. Examples are a CAPTCHA, a "checking your browser" page and a bot block. PIB recorded these reads as successful, which had two consequences:

- The page text was passed on as evidence, and review then had to reject it.
- The failed read earned no retry credit.

Example from the 28 November P3 (RBI) rerun: an official RBI press-release PDF link returned this HTML page:

> "This question is for testing whether you are a human visitor and to prevent automated spam submission."

## Behaviour

With `research-access-challenge` v0.1 pinned on a run, the page reader checks the whole extracted text of each HTML or plain-text page.

- **Recognition rule.** A page counts as a challenge only if both of these hold:
  - its visible text is at most 2,000 characters;
  - its text or title contains a known challenge phrase, such as "captcha", "verify you are human", "checking your browser" or "unusual traffic from your computer".
- **Result.** A recognised challenge page is reported as `UNAVAILABLE`, with the reason "Source returned an automated-access challenge page; no evidence admitted".
- **What does not happen.** No observation is created. Nothing is bypassed, solved or retried; the site's answer is respected.
- **Retry credit.** Under the retry allowance, a challenge page counts as a failed read like any other.
- **No false positives on articles.** A long article that discusses CAPTCHAs is unaffected, because of the length limit.

## Contract placement

The research agent's input schema (`research-decision-v0.7`) contains `InspectRequest` and is digest-locked, so the new field is not added there.

- **Where it lives.** `challenge_version` is an optional field on `ScopedInspectRequest`, the tool-argument form used when the denial guard is on. It is omitted when absent, so existing receipts and fingerprints are unchanged.
- **Admission.** `component_versions` admits the pin only with denial guard v0.1 and the exact version. The pin is never accepted in the Runtime root.

## Enabling it

```
PIB_RESEARCH_ACCESS_CHALLENGE=1 python3.11 dev.py up --demo
```

- This is independent of `PIB_RESEARCH_INSPECTION_RETRY_ALLOWANCE`, and the two can be combined.
- The runtime refuses the flag outside the localhost Academic Demo.
- No installation amendment is needed.

## Verification

`tests/unit/test_research_access_challenge.py` covers:

- **Recognised pages:** the observed government CAPTCHA, Cloudflare, Incapsula-style and Google-style pages.
- **Pages left alone:** a long article about CAPTCHAs and a short real policy page.
- **Adapter behaviour:** without the version, the CAPTCHA page is still `OK`, as today. With it, the read is `UNAVAILABLE`, with no observation and counted as a failed read.
- **Contract and admission:** the agent schema is untouched; admission is checked, including refusal without the denial guard; and the bootstrap flag behaves as described.

The real-model effect will be measured in the batch rerun of P3, P4 and P7.
