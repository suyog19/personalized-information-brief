# Inspection retry allowance v0.1 (opt-in, Academic Demo only)

**Status:** off by default. Retrieval redesign Phase 1a, from the 8-request judge pilot ([issue #261](https://github.com/suyog19/personalized-information-brief/issues/261)).

## Problem

A Research run in the Academic Demo has 6 tool calls: 4 ordinary and 2 reserved for recovery.

- **Failed page reads cost a full call.** The Runtime counts a tool call when it is claimed, before the outcome is known. A page read refused by robots, unreachable, or too large therefore uses an ordinary call exactly like a successful read.
- **The 2 recovery calls are never used in the demo.** The demo's correction profile pins `research-sequence-feasibility` v0.1, which declines ordinary evidence-gap recovery (`FEASIBILITY_UNKNOWN`), and review acquisition is not enabled.
- **Result in the pilot.** P3 made 1 search and 3 robots-refused reads. That used the 4 ordinary calls, so the run ended with no evidence and published "cannot answer". The 2 reserved calls were left idle.

## Behaviour

With `research-inspection-retry-allowance` v0.1 pinned on a run, a page read that ends `DENIED` or `UNAVAILABLE` stops counting against the ordinary quota. It draws on the recovery quota instead, never beyond it.

- A run can make at most 4 ordinary calls plus up to 2 failed reads. The total stays within the existing limit of 6.
- **Investigation allowance.** `remaining_actions` becomes:

  ```
  initial + min(failed_reads, recovery) - tool_calls
  ```

  It is still capped by the Runtime limit.
- **Runtime reserve.** The reserve held during the ordinary phase (`RemainingSequence.tail_tool_calls`) shrinks by the same credit. The Runtime's own atomic claim still enforces the limit of 6.
- **What counts as a failed read.** Only reads that were actually dispatched and returned `DENIED` or `UNAVAILABLE` are counted, in `working_state.failed_inspection_calls`. The following still count as ordinary calls:
  - `INVALID` requests;
  - locator misses (`SECTION_UNAVAILABLE`): a requested section, or an [inspection find](inspection-find.md) phrase, that is absent from a page the site did serve;
  - curated-source blocks, which make no call;
  - claimed-but-undispatched operations.
- **Unchanged:**
  - the programme, the capacity contract (`academic-demo-correction-v0.1`) and the 4+2 allocation;
  - financial reservations, the source policy, robots rules and the denial guard, so a refused page stays refused;
  - review, and publication. A run with no evidence still publishes "cannot answer" (decision 2A).

## Admission

The version is pinned in the run's research capability snapshot. It is recorded on the run and in every operation's attribution. `component_versions` admits the pin only together with all of the following:

- `research-sequence-feasibility` v0.1;
- `research-correction-privacy` v0.1;
- `research-evidence-gap-recovery` v0.2;
- no `research-review-acquisition`.

These conditions mean ordinary recovery cannot use the borrowed quota. The pin is never accepted in the strict Runtime root.

Runs admitted without the pin keep today's behaviour, including runs that are already in progress.

## Enabling it

On a localhost Academic Demo:

```
PIB_RESEARCH_INSPECTION_RETRY_ALLOWANCE=1 python3.11 dev.py up --demo
```

`dev.py` passes the variable only for demo installations. The runtime refuses it outside the Academic Demo correction profile, and refuses it with DEV recovery admission.

No installation amendment is needed, because the retained programme, capacity and fingerprints are unchanged. New runs pick up the pin; earlier runs are unaffected.

## Verification

- **Unit tests:** `tests/unit/test_research_inspection_retry.py` covers counting, the credit cap, admission dependencies and the bootstrap flag.
- **PostgreSQL integration test:** `tests/integration/test_research_inspection_retry_postgres.py` scripts the P3 shape (search, refused page, readable page) under a 2+1 allocation.
  - **Without the pin:** the allowance goes 2 → 1 → 0, and the run ends with no evidence after 2 calls.
  - **With the pin:** the allowance goes 2 → 1 → 1 → 0. The readable page is reached within the limit of 3, the review is `SUPPORTED`, and settlement is exact.
- **Real-model effect is not yet measured.** The next step is to rerun the 8 pilot requests with the flag on and judge them. That run is paid and needs approval.

## Next steps

- **1b:** a full retry allowance of 4, beyond the 2 idle recovery calls. This needs a new capacity profile that raises `max_tool_calls`, applied through `upgrade_capacity`, and team review.
- **1c:** a recovery route for runs that end with no evidence. First establish why the demo declines recovery.
