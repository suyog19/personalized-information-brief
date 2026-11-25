# Ask My Knowledge answer limit — design v0.1

**Status:** Approved by the developer on 23 November 2026; implemented in migrations 0070 (tables) and 0070 (application-role privileges, reapplied after local DEV's broad grants).
**Scope:** Ask My Knowledge cited answers (`POST /api/v1/library/answers`) only. Search, upload and indexing are local and free and are not affected.

## Problem

In the Academic Demo every paid model call — research, briefs, intent presentation and now Library answers — spends from one shared, never-refilled model ledger (default $100 and 1,000 calls). Each Library answer uses up to 2 calls (writer and checker). Without a separate limit, heavy questioning could exhaust the ledger and leave nothing for research.

## Decision summary

1. Ask My Knowledge gets its **own limit inside the shared ledger**: a maximum number of model calls **and** a maximum dollar amount, per installation.
2. An **Admin can raise or lower the limit** at any time in Administration. Each change is recorded.
3. The limit is an **extra brake only**. It never adds money, never refills or extends the shared ledger, and never releases or settles a ledger charge. The shared ledger stays the sole charge owner, and its own ceiling, single-attempt and uncertain-charge rules still apply first.

## The limit

| Setting | Default | Allowed range |
|---|---|---|
| `max_calls` | 200 (about 100 questions) | 0 to the shared ledger's call ceiling (1,000 in the default demo) |
| `max_usd` | 10.00 | 0 to the shared ledger's dollar ceiling ($100 in the default demo) |

Both apply: an answer is admitted only if it fits under both. `0` turns paid answers off; search keeps working. The defaults apply only to a new installation. An existing installation gets the defaults the first time this version starts, and an Admin can change them afterwards.

## How an answer is counted

Admission happens before any model call, inside one database transaction under a per-installation lock:

1. **Reserve the worst case.** The answer reserves 2 calls and the largest amount its two calls could cost: request bytes plus output tokens at the configured tariff. That is about $0.18 at $2/$10 per million tokens, while a typical real answer is estimated at about $0.025.
2. **Refuse if it doesn't fit.** If `used + reserved + this reservation` would exceed either limit, the answer fails with `ANSWER_LIMIT_REACHED`. No model is called, and the matching passages are still shown.
3. **Settle after the answer.** The reservation is replaced by what the answer actually recorded:
   - `KNOWN`: the actual calls and cost.
   - `NONE`: nothing, for example when the writer was never called.
   - `UNKNOWN`: the full reservation is **kept** permanently.

   This bookkeeping exists only inside the Library limit; the shared ledger keeps its own records unchanged.
4. **Crashes stay counted.** An admission still open after a crash (no settled answer) stays counted at its full reservation. It is never freed automatically. This matches PIB's rule that uncertain charges are never discarded.

Usage is counted per installation, not per user, because the money being protected is the installation's shared ledger.

## Raising or lowering the limit

- **Who:** Admin users only (in the Academic Demo the demo identity is Admin).
- **How:** `GET /api/v1/admin/library-limit` returns the limit, current use, open reservations, unknown charges, the shared ledger's totals (when readable), the version and the last 20 changes. `PATCH /api/v1/admin/library-limit` with `{"max_calls", "max_usd", "expected_version"}` changes it, refusing a stale version (the existing optimistic-concurrency pattern used by other Admin settings). The My documents screen (step 5) shows this as a **Change limit** form for Admins.
- **Rules:**
  - The limit can never be set above the shared ledger's own ceilings.
  - Lowering it below current use is allowed; new answers then stop until it is raised. A limit change is a stale-version conflict (`CONFLICT`) if someone else changed it first, and `LIBRARY_LIMIT_ABOVE_WALLET` if it exceeds the shared ledger.
  - Every change is appended to a history with who made it, when, and the old and new values. History is never edited or deleted.
- **Raising the limit is not a refill.** It lets Ask My Knowledge use more of money that already exists in the shared ledger, leaving less for other features. The Admin screen will say so in plain words, and it will show what the shared ledger has left when that can be read without provider calls.

## What people see

- **Library screen:** "Answers: 34 of 100 used ($0.85 of $10.00)".
- **When the limit is reached:** "Ask My Knowledge has reached its answer limit. An Admin can raise it in Administration. Matching passages are shown below."
- **Each answer** keeps its own recorded cost, as today.

## Storage (migrations 0070–0071, additive)

- `pii.library_answer_limit`: a single row with `max_calls`, `max_usd`, `version`, `updated_at` and `updated_by`.
- `pii.library_answer_limit_changes`: append-only, one row per change, with old and new values, who made it and when.
- `pii.library_answer_admissions`: one row per admitted answer, with reserved calls and dollars, a status (`RESERVED`, `SETTLED`, `UNKNOWN`), and settled calls and dollars.

These tables hold no question or document text. The serving role may read the limit and update it, append to the history, and insert and settle admissions; it cannot edit or delete history or delete admissions (0070, reapplied after local DEV's broad grants).

## Out of scope / unchanged

- The shared model ledger, its file, ceilings, single-attempt rule, and the Academic Demo initializer and allowance checks are not changed.
- The bounded conversation-study allowance (`PIB_LOCAL_CONVERSATION_CONFIG`) still refuses Library answers before dispatch. Admitting them there is a separate decision.
- No per-user quotas, time windows or automatic resets in v0.1.
- Other features are not limited by this design.

## Tests to add when built

- Admission refuses at both limits without calling the model.
- Four concurrent answers never over-admit.
- Settlement for `KNOWN`, `NONE` and `UNKNOWN`.
- A crashed admission stays counted.
- Raising and lowering through the Admin route: Admin-only, stale-version refusal, history appended, values capped at the ledger ceilings.
- The limit and history tables contain no text.
- Search keeps working at a limit of 0.
