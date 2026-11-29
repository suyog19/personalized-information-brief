# Inspection host denials v0.1 (opt-in, Academic Demo only)

**Status:** off by default. This is the fourth fix in the retrieval batch, after the [retry allowance](inspection-retry-allowance.md), [access-challenge recognition](access-challenge-recognition.md) and [inspection find](inspection-find.md).

## Problem

In the 28 November P4 rerun (intermittent fasting compared with calorie restriction), the run made one search, which returned 7 candidates, and then made 5 page reads. None of them produced evidence:

| Host | Candidates | What its robots.txt returned to PIB's reader | Effect |
|---|---|---|---|
| www.bmj.com | 1 | HTTP 403 | Every page refused |
| doi.org | 3 | HTTP 301 redirect | Every page refused |
| pubmed.ncbi.nlm.nih.gov | 2 | `Crawl-delay: 1` | Every page refused (PIB has no host scheduler) |
| academic.oup.com | 1 | Allowed, but the page read failed | Unavailable |

Each of these robots outcomes refuses **every** page on the host. The denial guard recorded them against the single URL that was tried, so the agent kept choosing other candidates on the same blocked hosts. It never searched for different sources.

## Behaviour

With `research-inspection-host-denials` v0.1 pinned on a run:

- **Host-wide refusals are reported.** When a host's robots policy itself refuses every page, the page reader reports the host in the result's `denied_host` field. That covers a robots file that is unavailable, redirected or refused (any status other than 200 or 404, apart from the transient case below), and a robots file that requires pacing.
- **Other candidates are marked.** The denial guard records the host, and every other candidate on exactly that host is shown to the agent in `inspection_denials` with the new scope `HOST_PRE_WINDOW`.
- **No call is spent.** If the agent still chooses such a candidate, the read is declined before dispatch, as the existing guard already does for a refused URL. The decline event carries `host_wide: true`.
- **Guidance.** A short versioned instruction tells the agent what `HOST_PRE_WINDOW` means. It also says that when the remaining candidates are blocked, or reads keep failing, a new search for the same material from different publishers is usually more useful than further reads or finishing.
- **The agent still decides.** Nothing forces a search. Code only reports which hosts are known to be blocked, which follows the agentic-first rule.

## What stays specific

- **Path-specific disallows.** A robots rule that disallows a particular path stays specific to the attempted URL. Other pages on that host may be allowed.
- **Transient gateway failures.** A robots fetch that fails with 502, 503 or 504 keeps the existing bounded recheck (`ROBOTS_UNAVAILABLE`).
- **Exact hosts.** Hosts match exactly, because robots policies are published per host. `doi.org` and `www.doi.org` are different hosts.
- **Source policy.** Denials remain scoped to the run's source-policy key.
- **Clearing.** A successful read on the host clears its host denial.

## Not changed

- **Robots compliance is not relaxed.** Every page that was refused before is still refused. This version only stops spending calls on pages that are certain to be refused.
- **The locked agent schemas are unchanged.** `inspection_denials` is added to the input JSON at run time, as the denial guard already does. The decision output schema and its version are unchanged; only the prompt version gains `-inspection-host-denials-v0.1`.
- **Existing records are unchanged.** `host_denial_version` and `denied_host` are optional and omitted when absent. Retained denials without a `host_key` keep their earlier shape.

## Open question for the team (not implemented)

Three of P4's seven candidates were DOI links, and doi.org's robots.txt simply redirects to www.doi.org. PIB refuses any robots redirect. RFC 9309 asks crawlers to follow up to five robots redirects, and it treats a 4xx robots response other than 429 as "no restrictions". Adopting either rule would make many more scholarly sources readable. Both, however, change PIB's source-access compliance, so they need an explicit team decision. This version does not change them.

## Enabling it

```
PIB_RESEARCH_INSPECTION_HOST_DENIALS=1 python3.11 dev.py up --demo
```

- This is independent of the other batch flags.
- The runtime refuses the flag outside the localhost Academic Demo.
- Admission requires the inspection denial guard v0.1, which configured demo snapshots always pin.

## Verification

`tests/unit/test_research_inspection_host_denials.py` covers:

- **Host reporting.** The reader reports the host for 403, redirect and crawl-delay robots outcomes, which are the bmj.com, doi.org and PubMed cases. It does not report a host for a path disallow or a 503. Without the version, results are exactly as before.
- **Projection.** Hosts match exactly, denials are scoped by source policy, and retained denials without a host key keep their shape.
- **Admission and flag.** The pin is refused with the wrong version, in the Runtime root, or without the denial guard. The bootstrap flag is limited to the demo.
- **Scripted run through the runtime, with and without the version.**
  - With it, after one host-wide refusal, the other candidates on the host are shown as `HOST_PRE_WINDOW`, and the next read on that host is declined without a tool call.
  - The prompt suffix and guidance are present, and the output schema version is unchanged.
  - Without it, behaviour is exactly as before.

The real-model effect will be measured in the batch rerun of P4.
