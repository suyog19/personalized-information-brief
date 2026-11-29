# Brief quality check (on-demand LLM judge, Academic Demo)

A published brief gets a **Quality check** tab. On request, Claude Opus 5.5 scores the brief against the page text PIB retained for its sources, using the digest-locked rubric `brief-judge-v0.2-20261122` (the same file as `scripts/brief_judge_evaluation/`). The judge is evaluation only: it never changes, withholds or republishes a brief, and its result is stored as the owner's history of checks.

## What a user sees

- **Brief tab:** one line above the brief, either *Not checked yet* or the latest result: usefulness score and main failure source.
- **Quality check tab:**
  - **Before a run:** the explanation, the four groups (Truth, Evidence, Meets the need, Presentation) and the estimated cost, typical and maximum.
  - **During a run:** progress. A run survives switching tabs.
  - **After a run:** the judge's summary, the main issue, 8 scores as dots and a number with expandable evidence, a verdict per finding with a jump to its source, and every earlier check of the brief.
- **Unavailable states are explicit:**
  - *needs a budget* (none added yet) or *budget too low*;
  - *simulated providers*;
  - *timeout*, *invalid answer*;
  - *interrupted* (the check's task was cancelled or failed unexpectedly), *abandoned* (a check that never finished, for example because the app restarted mid-check), and *queue timeout* (both of the process's judge slots stayed busy). Interrupted and abandoned checks record their cost as `UNKNOWN`; a queue timeout makes no call and records none.

  No result is ever fabricated. An answer that breaks a marking rule is shown as recorded, with the broken rules listed.

## How it works

| Piece | Where |
| --- | --- |
| Rubric, answer contract, case builder, code-enforced rules | `src/pib/judge/` |
| Service: estimate, one attempt, validation, storage | `src/pib/application/brief_judge.py` |
| Brief and its source list (owner-checked); page text from the run's retained observations | `BriefApplicationService.evaluation_record`, `ResearchSessions.observations` |
| Anthropic-only port, independent of the active provider | `src/pib/adapters/model/fixed_provider.py` |
| Composition (Academic Demo only) | `src/pib/bootstrap/brief_judge.py` |
| History table (append-only for the app role) | `migrations/0078_brief_judgments.sql`, `0079_brief_judgment_privileges.sql` |
| API | `GET`/`POST /api/v1/tracking/{trk}/briefs/{brf}/judgments`; capability `brief_judge` |
| UI | `pib-app/src/components/QualityCheck.tsx` |

**Judge input:**
- the accepted intent;
- the published brief;
- its source list, with each source's page text read from the research run's retained observations (up to 6,000 characters each). The published brief snapshot keeps no page text by design, so it is never the text source. A source whose text is gone (for example past its permit) is sent empty, and the tab says so before a check;
- the run's search and page-read record;
- code-computed counts.

PIB's own review and Fidelity verdicts are left out, so the judge is not anchored on them.

## Money

The judge has its **own budget**: `judge-ledger.json` beside the demo's model ledger, priced at Opus 5.5's tariff (USD 4 / USD 20 per million tokens).
- It never shares or under-counts the research allowance, which is priced for OpenAI.
- Calls go through the existing `LocalAcceptanceBudget`: a reservation before dispatch, one attempt, the recorded charge, and a refusal before dispatch once the budget is used up.
- The service also records each check's provider-reported cost, or `UNKNOWN` when a dispatched call reported none.

**Adding budget (Academic Demo owner exception, 28 November 2026).** The project owner chose ease of use for a one-week, single-laptop demo.
- An Admin adds budget in the Quality check tab with **Add $5 / $10 / $20** and a confirmation step. The first top-up creates the budget.
- API: `POST /api/v1/brief-judge/budget {"usd": n}`.
- Each top-up is appended as a dated entry. Recorded charges are never reset.
- It is bounded at USD 1–20 per top-up and USD 100 in total.
- Changes use the ledger's own dispatch lock and atomic write (`src/pib/adapters/model/judge_allowance.py`), so they never race a check in progress.
- The tab shows the remaining budget and about how many checks it covers. Run is disabled when the remaining budget is below one check's maximum cost.
- It needs the Claude (Anthropic) key in **Administration › Providers**. The active provider for research is unchanged.

## For review

- **Departs from the rule that allowances are never refilled from inside the app.** This is deliberate and limited to the localhost Academic Demo judge budget. Every demo user is an unverified Admin, so anyone with access to the demo can add budget. Acceptable for the owner's own laptop and key; not acceptable on Cloud Dev, where the feature is not composed.
- A new paid action that any demo user can start, bounded by the judge budget.
- Retained source excerpts are sent to a second provider (Anthropic). Research already sends them to OpenAI. No display or redistribution right is granted.
- The first use of the Anthropic credential stored in Admin.
- One new table. Judgments are kept as history and are readable only while the brief is readable. Assessments can quote source excerpts, so they inherit the brief's sensitivity.
- The judge was calibrated against human scores on 8 runs (Opus 5.5, with page text: 86% exact, 100% within 1 point). That is development evidence only.

## Limits

- Academic Demo only (`PIB_DEV_AUTH=simulated_email`, DEV).
- Published briefs only; withheld drafts are not judged in the UI.
- Not exposed in browser-session mode.
- One check per brief at a time per owner; at most two concurrent checks per process. Waiting for a slot is bounded (330 s), as is the call (330 s).
- A check cannot stay `RUNNING` forever. A cancelled or unexpectedly failing check settles itself as `JUDGE_INTERRUPTED`. If even that write is lost (for example, the backend stops mid-check), the next check of that brief settles the leftover row as `JUDGE_ABANDONED` once it is older than 780 s, longer than any live check can last. The row stays in history; until then a new check reports the brief as busy.
