# Saved-items lifecycle delivery evidence

Verified on 7 October 2026 against real local PostgreSQL/Dapr, DEV Platform IAM and
the configured `gpt-6-sol` adapter. This extends PR #27 without adding monitoring.
Architecture, migration, routes and removal policy are described in the
[implementation report](../implementation/saved-items-lifecycle-v0.1.md).

## Real browser/model acceptance

Chrome signed in with the registered DEV IAM account using a real emailed OTP.
The pre-existing direct detail URL restored its saved item. Home displayed the
two previously saved resources. A new natural-language request was then created:

> Keep me informed about important developments in deep learning.

Stable product ID: `trk_70bc874b9c274fe58a9ec7f0ad4e2623`.
Conversation: `conversation:70bc874b9c274fe58a9ec7f0ad4e2623`.
Initial execution: `run:70bc874b9c274fe58a9ec7f0ad4e2623`.

The browser opened Edit and submitted:

> Focus on research breakthroughs and important new tools, and check weekly.

The same product ID reached Saved. Current accepted meaning retained deep learning,
added the supported focus, and displayed “Check weekly.” No clarification was needed
for this edit. New execution: `run:9c5f9d60301349d8b23c1c6ea58e8c9c`.
The product's current canonical linkage became:
`intent:a3353b4a2ad6ebda91a5c0fc345f72d0c5a8d0c6a916893db922ca907e7a1c2f@2`.
PostgreSQL independently confirmed immutable versions 1 and 2 of that same identity.
Both executions completed with two real model calls each. Recorded totals are
14,195 input and 1,239 output tokens; configured-price estimate USD 0.040780.
Provider-billed spend is unavailable. OTPs/bearers are not included in evidence.

After a backend rebuild/restart and another OTP login, the direct URL restored the
revised details. Home listed the same item with its revised cadence. Opening Remove
displayed the item title and collection-removal explanation. Keep it returned to
details. A second Remove followed by confirmation returned to Home and the new item
disappeared. PostgreSQL confirmed its tombstone and retained current version 2;
both canonical versions remained. After refresh and a new OTP login, Home still
excluded the removed item and retained the two pre-existing items. A further login
on the removed item's direct URL displayed “We couldn't find that item.” and
“Item unavailable,” focused its heading and allowed returning Home. The final real
Home was visually inspected at 390 × 844; DOM measurement found no horizontal
overflow. The temporary viewport override was then reset.

### Focused cancellation correction smoke

The corrected removal was verified in real Chrome using DEV IAM OTP, configured
`gpt-6-sol`, PostgreSQL and Dapr. A disposable request asked for local theatre
performances near the user, explicitly asking which city before saving. Product
`trk_e4196b84a2ef4cea99157e8324c8958f` reached the clarification
“Which city should I use for local theatre performances?” PostgreSQL independently
showed `run:e4196b84a2ef4cea99157e8324c8958f` WAITING_FOR_USER at revision 4.

A second signed-in tab retained the unanswered question. Removing in the first
tab returned Home, excluded the smoke item and kept the two original resources.
PostgreSQL showed the tombstone, `removal_completed=true`, and CANCELLED at revision
5. Submitting “Pune” from the second tab's stale clarification displayed
“We couldn't find that item.” and focused “Item unavailable.” Runtime remained
CANCELLED at revision 5. The earlier saved/edit smoke's canonical versions 1 and 2
were independently rechecked and remain available. No OTP/bearer was persisted in
the report. This smoke required one real formation call and no prompt changes.

## Automated evidence

- Python host suite after the correction: **508 passed, 54 skipped** (infrastructure tests skipped in
  that host invocation). Ruff check/format, strict mypy (98 source files), Python
  source/wheel build and clean-diff whitespace checks passed.
- Real PostgreSQL/Dapr full suite after the correction: **144 passed, 2 skipped**. The two existing
  process-kill tests require explicit disposable PostgreSQL/owned sidecar process
  handles which the local script does not provide. CI has that separate coverage.
- Extended Product API/Dapr workflow tests cover create, clarification, edit,
  edit clarification, obsolete answers, lost edit acknowledgement, identical replay,
  different stale commands, owner isolation, immutable history and removal.
- PostgreSQL collection tests cover owner/tenant scope, deterministic ordering,
  unchanged-poll ordering, edit/edit and edit/remove races, stale execution
  admission/projection, fresh-repository durability and tombstone non-revival.
- Frontend component tests: **19 passed**, including waiting-item removal, conflict refresh and removed
  detail error/focus behaviour.
- TypeScript/Vite build: passed. Responsive Playwright journeys: **5 passed**, at
  360, 390, 430, 768 and 1440 px, including list/detail/edit clarification/removal,
  keyboard focus, touch targets and no horizontal overflow.

Cancellation coverage includes waiting and actively-running model work, stale
answers, all terminal states, foreign-owner denial, duplicate DELETE, unacknowledged
START admission, lost CANCEL acknowledgement, lost completion acknowledgement,
fresh-application reconciliation, immutable v1/v2 history and non-revival after
the already-active model call returns. The HTTP handler remains unchanged;
application orchestration uses the existing Runtime cancellation contract.

Mocks and deterministic ModelPort tests are not semantic-quality evidence. No Agent
prompt or semantic schema changed. No HOLDOUT content was read or used for tuning.
Existing Responsibility #1 semantic promotion remains pending; this is a verified
product lifecycle slice, not a semantic release promotion.

## Scope and limitations

No Responsibility #2+ capability, monitoring, feed, notifications, sharing,
production authentication architecture or deployment was introduced. Bearers remain
in React memory and refresh requires re-login. Removal retains canonical/runtime/
audit history and cancels the current non-terminal #1 execution through Runtime.
Canonical cadence text is shown exactly rather than guessed into a prettier label.
