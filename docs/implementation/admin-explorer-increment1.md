# Admin UX modernization — Increment 1

## Proposed screens and data flow

Baseline: `origin/main` at `2ff03b0`. No backend, migration, dispatch, capture,
ledger or publication changes are proposed.

Admin uses a responsive side navigation: Monitoring / LLM Execution Explorer;
Configuration / LLM Providers, Capabilities, Trace Settings. Dashboard and System
have no links until functional screens exist. Existing provider configuration,
credential and capability editors keep their version checks and draft guards.

Bookmarkable routes use `/admin/executions`, `/admin/capabilities`,
`/admin/trace-settings` and the existing `/admin/providers`. Explorer query state
identifies information need, run/journey and operation. Browser navigation restores
selection; refresh requires sign-in as before. Old trace links are translated.
The shell owns navigation and guards; protected screens remount per session.

1. **Information needs:** searchable owner-visible tracking titles joined to loaded
   trace records. Records without tracking bindings remain accessible as unbound
   executions; no title or canonical linkage is inferred. Each need exposes its
   journeys and loaded-record status/count/capture, with explicit scope labels.
2. **Journey:** operations grouped by runtime run and operation reference; attempts
   retain trace identity and attempt number. Trusted versioned prompt metadata
   supplies capability labels; unknown metadata stays unclassified. Default stage
   grouping and chronological order use the same logical-call projection. Lifecycle
   events and retries expand beneath each call. Capture gaps remain visible.
3. **Inspector:** request and response panels together for a chosen attempt. Fetch
   artifacts only when requested; readable structure is a view of original bytes,
   never an alternative downloadable original. Raw view has bounded segments,
   full-content search/copy, binary-safe download, byte length and SHA-256.
   Multiple raw artifacts within an attempt remain selectable, never overwritten.

Trace index uses the existing `run`, `tracking`, `after` parameters and cursor.
Load more is explicit, deduplicates event IDs, and is single-flight. Selection
changes cancel old requests; errors do not convert unavailable data to empty data.
No claim of capture completeness follows merely from exhausting pagination.
Tracking titles are optional enrichment, with independent failure reporting.

Financial fields retain their source: ACCOUNTED event settlements, provider-return
tariff estimates, current Runtime/research accounting projection and research/tool
ledger totals. These overlapping sources are never added together. Missing amounts
remain unknown; loaded totals are incomplete. The previously reported USD 0.029060
presentation-settlement discrepancy remains unresolved and visible. No accounting
correction is attempted in this increment.

## Verification and review plan

Deterministic projection/component and browser fixtures cover correlation, retries,
pagination, concurrent reads, security/session clearing, exact bytes, malformed and
large content, keyboard navigation, deep links and dirty-form protection. Browser
fixtures intercept APIs before opening the existing local frontend; they do not
use DEV data or issue live provider calls. Screenshots contain synthetic data only.
Independent UX and cross-boundary engineering reviews precede PR delivery.

Implemented walkthrough, verification and limitations follow.

## Implemented walkthrough

1. Sign in with an independently authorized ADMIN account and open **Administration**.
   The side navigation separates Monitoring and Configuration. Dashboard and System
   pages are deferred; no inert links were added.
2. Choose **LLM Execution Explorer**. Search information-need titles or references.
   Selecting a need opens a journey across all explicitly tracking-bound runs.
   Individual run journeys remain under **Choose a journey**. Unbound executions
   remain available without an invented canonical association.
3. Inspect calls by stage or choose **Chronological**. Purpose labels come from
   producer-confirmed prompt families. Unknown families remain Unclassified.
   Expand the attempt groups to inspect retries or receipt reuse. Request boundaries,
   rather than lifecycle-event rows, count observed provider calls.
4. Open a call or a specific attempt. **Load request and response originals** fetches
   the pair lazily. Readable mode separates instructions, input/context, schema and
   parameters, and extracts structured provider response content. Raw mode searches
   the full text while rendering bounded segments. Copy receives the exact decoded
   UTF-8 text, including a BOM; the OS clipboard can normalize newlines. Downloads
   preserve original bytes, including malformed JSON and non-UTF-8 bodies.
5. Use the configuration links for existing provider/credential and capability
   editors, or **Trace Settings** for version-checked capture control. Leaving a
   dirty editor prompts once; saving prevents navigation. Refresh and Back/Forward
   retain route selection; sensitive contents and pending reads clear on session
   changes or trace authorization failures.

Explorer query parameters are `need`, `run`, `call`, `attempt`, `q`, `view`, and
`capture`. `run=*` is a frontend-only all-bound-runs selection; it is never passed
as a run filter to the server. Query text and view/capture filters replace the
current history entry, avoiding one Back step per keystroke. Selecting a new screen
creates a history entry. Old `trace_run`/`trace_tracking` bookmarks are translated.

## Financial presentation

The USD 0.029060 discrepancy remains an explicit warning. Runtime ACCOUNTED
settlements, loaded local-ledger settlements, full-filter tariff estimates, known
reservations and known unresolved ceilings are separate. Raw source projections,
unknown-operation counts and local settlement cost basis remain expandable.
Neither estimates, research/tool ledger projections nor local/Runtime settlements
are added together. Per-call known subtotals expose explicit unknown settlements;
missing amounts remain Unknown. Information-need exposure is not allocated from a
global summary. Provider invoices are unavailable through these APIs.

## Independent reviews

Two independent agent reviews were requested for this increment, separate from
implementation. These are engineering reviews, not owner acceptance or GitHub
human approvals.

| Review | Result | Corrections verified |
| --- | --- | --- |
| Cross-boundary engineering | No blocking contract concerns | Real prompt families; operation/invocation/attempt identities; exact attempt links without substitution; page-split response discovery; title cancellation; no repeated cost/usage sums; partial-index and accounting-source scope; no backend changes |
| UX and accessibility | No blocking concerns after re-review | Hidden skip link; readable action labels; tracking-bound full journey; search isolation; bounded response content extraction; tighter inspector layout; no horizontal overflow at 1440, 820 or 390 px |

The engineering review's remaining subtotal/receipt-filter recommendations were
implemented. The UX review's 32-block preview-limit disclosure and unobtrusive
missing-title suffix were also implemented. Product & Platform and Evidence &
Independent Evaluation human review remain recommended for the frontend projection.

## Verification

Verification is deterministic and unpaid. Source is this PR's feature branch,
based on `2ff03b0`; exact delivered revision is recorded in the PR. No DEV data,
database reset, new migration or paid provider journey was used. Screenshots use
only synthetic route fixtures. The separate browser evidence and hash manifest
are under [evidence/admin-explorer-increment1](evidence/admin-explorer-increment1/).

Final command results are recorded in that evidence directory.

| Command (from repository root unless noted) | Result |
| --- | --- |
| `npm run build` (in `web`) | PASS: TypeScript and Vite production build |
| `npm test -- --reporter=dot` (in `web`) | PASS: 187 tests, 16 files |
| `npx playwright test browser-tests/admin-explorer.spec.ts browser-tests/capability-strictmode.spec.ts browser-tests/responsive.spec.ts browser-tests/provider-credentials.spec.ts --workers=2` (in `web`) | PASS: 16; 1 explicit isolated encrypted-store TEST skip |
| `npx tsc --noEmit --target ES2022 --lib ES2022,DOM,DOM.Iterable --module ESNext --moduleResolution Bundler --jsx react-jsx --esModuleInterop --skipLibCheck browser-tests/admin-explorer.spec.ts browser-tests/execution-trace.spec.ts browser-tests/trace-acceptance.spec.ts test-fixtures/admin-explorer.ts` (in `web`) | PASS: new/adapted trace browser types |
| `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_execution_trace.py tests/unit/test_execution_trace_deadlines.py tests/unit/test_provider_admin_security.py tests/unit/test_research_workbench.py -q` | PASS: 65 |
| `git diff --check` | PASS |

Backend regressions: `65 passed` for the existing execution-trace, trace-deadline,
provider-admin security and research-workbench unit tests under Python 3.11.

Existing PostgreSQL/Dapr/browser acceptance specs have been adapted to the split
screens but are **not executed** here: they require separately isolated TEST
services. No claim of fresh-clone, real-IAM browser, database integration or semantic
acceptance follows from these frontend fixtures. No Python source changed, so
Ruff/mypy were not rerun for this frontend increment; TypeScript and frontend build
remain required.

## Performance, usability and Increment 2

- Production build observation: approximately 352 kB JS / 105 kB gzip, 13 kB CSS /
  3.5 kB gzip for the existing application plus this increment. No new dependency.
- A local Node 24 synthetic projection of 10,000 events into 1,000 operations took
  a median 9.65 ms over 12 iterations. This measures the projection only, not browser
  rendering or network latency; it is not a performance guarantee.
- The trace API returns 100 events per page. Loading is manual and single-flight,
  deduplicates event IDs and never adds repeated full-filter summaries. Deep links
  to an unloaded call/attempt require loading more pages; no different call is
  silently substituted. Index reads are not a transactional snapshot.
- Original bodies are fetched only on inspector demand. Rendering uses 16,384
  character segments; structured parsing is bounded to 262,144 characters, with
  at most 24 top-level response sections or 32 provider text blocks. Exact downloads
  have no formatting transform. The endpoint still returns the whole base64 body,
  so very large originals consume memory even though display is bounded.
- Independent browser review observed both panels beginning around 679 px in the
  desktop viewport, improved from the first prototype's 885 px. Tablet/mobile
  stack the panels and preserve navigation. Source envelope, identifiers and lifecycle
  records stay accessible through disclosure rather than dominating the screen.
- Increment 2 should address an authoritative reconciled financial read model
  under separate approval, Dashboard/System operational views, and richer typed
  purpose/review-result metadata. Server search/snapshot cursors and range-based
  artifacts may help larger histories, but are outside this frontend increment.

No merge or deployment is authorized by this report. Owner review is pending.
# Real-data navigation follow-up (5 November 2026)

Browser inspection found that selecting the Explorer sidebar entry from a journey
or call inspector retained the current query route. The handler compared only the
pathname, even though both details and the overview share that pathname. Compare
the full current path with the destination so the sidebar returns to the overview.
Active-page styling still uses the pathname, and existing navigation guards apply.

The browser regression returns from a refreshed deep link through the sidebar and
checks both the exact overview URL and heading. Verification: 187 frontend tests,
10 focused Chrome browser tests, TypeScript/Vite build and `git diff --check` pass.
Independent UX and cross-boundary engineering agent reviews found no blockers in
this correction. No backend, authorization, financial or dependency changes.

Real-data screenshots, payload downloads and the detailed owner acceptance report
remain local and are excluded from Git. This note does not claim completed owner
acceptance or permission to merge.

