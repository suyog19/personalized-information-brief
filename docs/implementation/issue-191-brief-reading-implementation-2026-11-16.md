# Issue #191 — brief reading implementation

16 November 2026. Implements owner-approved Option B from the preserved
[analysis PR #203](https://github.com/suyog19/personalized-information-brief/pull/203)
on main `8b88e9f9d788c40f333d8a61fc2f61b7af9716bb`. PR #203 remains a separate
documentation-only record. This change is not merged or deployed.

## Behavior and boundaries

| Location | Change |
| --- | --- |
| `web/src/App.tsx` | “Read published brief” beside the saved-request heading jumps to/focuses the existing inbox. Preserves the selected-brief query and history state without restarting the route. One content-free availability key is scoped to the existing session/request/ETag view identity, cleared on navigation/sign-out; no content cache. |
| `web/src/ResearchResult.tsx` | Optional callback reports only strict `briefs_available === true` from the existing successful authorized status GET. Clears on refresh, errors, dependency changes and unmount; aborted responses cannot publish availability. No additional request or polling. |
| `web/src/BriefInbox.tsx` | Labels the existing summary/citations “At a glance.” Moves every uncertainty and unanswered requirement, unchanged and once, before findings. Limitations remain complete after findings/optional explanation. Inbox is programmatically focusable. |
| `web/src/style.css` | Restrained opening background/border/spacing and link styling; existing wrapping, reading width and keyboard outlines remain. No fixed height, clipping or disclosure of qualifications. |

Normal owned list/detail API reads, deep links, historical selection, PARTIAL/
INCONCLUSIVE labels, source URL validation/attribution and access-loss behavior are
preserved. No frontend rewrite of prose, selection, deduplication, new takeaways or
schema. Published brief bytes and citation mappings are unchanged: existing block/
source rendering is reused, input immutability and exact prose/link mapping are
tested. No backend, Composer/Fidelity prompt/version, Research, personalization/
consent, provider, financial, retention, Consumer or frozen-evaluation change.

## Verification

- Focused unit coverage uses real App/ResearchResult/BriefInbox with unpaid fetch
  fixtures: strict publication signal; pending/aborted status; different users,
  sessions, requests and ETags; keyboard anchor/focus without another detail GET;
  exact summary/citation mapping; complete 30-uncertainty/20-unanswered/
  100-limitation stress arrays; empty explanation; historical selection;
  401/403/404 content clearing; safe source links and inconclusive wording.
- `npm run test:browser -- briefs.spec.ts --workers=1` in `web/`: **2 passed**,
  at 360×900 and 1440×900. Keyboard focus/outline and hash/selection preservation,
  no horizontal overflow, initial opening, long title/five citations/twelve
  uncertainties/four unanswered questions/fourteen limitations, historical
  refresh/relogin, inconclusive/unsafe-link and unavailable content are exercised.
  Tests save first-viewport and full-content screenshots in `web/test-results/`;
  hosted browser jobs retain those artifacts under the existing CI workflow.
- `py -3.11 scripts/verify.py fast --part web`: **passed on Windows/Python 3.11**:
  213 web tests, 30 Consumer regression tests and web/admin/Consumer TypeScript/Vite builds.
  This runs all web/Consumer unit tests and builds;
  it does not establish backend integration or genuine-model quality.
- Latest-head hosted Foundation and repository documentation checks are reported
  on the implementation PR; no FULL dispatch, paid provider calls or deployment.

Reproduce browser checks with the existing Node dependencies, Chrome (or the
configured CI Chromium) and a free localhost port 5173. All APIs in `briefs.spec.ts`
are scripted. No provider account, retained installation or real user session is
needed. Do not substitute a live installation for the fixture endpoints.

## Actual visual evidence and limits

Browser-access-host discovery was unavailable, but native Chrome access worked
on this implementation turn. An isolated ignored harness bundled the actual
Academic Demo App/components/styles and existing scripted brief fixture, with all
fetches intercepted in memory and no backend/provider access. Native responsive
inspection confirmed the new anchor and readable opening at both required widths.
Captured viewport dimensions are CSS pixels; native PNGs use device scale 2.

Every image below is a **scripted UI fixture, not an authentic published brief or
real-model evidence**:

- [Native opening, 360×900](evidence/issue-191-reading/native-fixture-opening-360.png).
- [Native opening, 1440×900](evidence/issue-191-reading/native-fixture-opening-1440.png).
- [Browser-test long opening, 360×900](evidence/issue-191-reading/scripted-long-opening-360.png).
- [Browser-test complete long article, desktop](evidence/issue-191-reading/scripted-long-content-1440.png).
- [Browser-test inconclusive opening, 1440×900](evidence/issue-191-reading/scripted-inconclusive-1440.png).

Also visually inspected generated historical/unavailable mobile screenshots and
the complete desktop stress article. The representative opening and recorded gap
are easy to locate after the anchor. Long titles and many citations push subsequent
gaps below the first screen; everything remains scrollable and unabridged. This is
intentional, not a claim that arbitrary content fits one viewport. Keyboard focus
has the existing visible outline; unavailable content replaces the article with
its error, without displaying stale prose. Browser assertions found no horizontal
overflow at 360/1440px in these cases.

Limits: no authentic retained-installation journey, human comprehension acceptance,
screen-reader audit, real mobile hardware or macOS acceptance is claimed. Existing
server retention/rights guards are not replaced by a new client lease. The single
combined Development evaluation of #198/#199/#200/#191, genuinely fresh Validation
and owner acceptance remain separate. No new model calls are required by this UI
change. No historical data, consent, ledger or installation was changed.
