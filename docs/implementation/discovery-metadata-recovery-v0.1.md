# Discovery metadata recovery - local DEV correction

25 October 2026. Branch `feat/research-e2e-diagnostic-profile`, base/HEAD
`945e18f429731919d0380eadcd7d21c28cc1e37f`, plus uncommitted working changes.
Owner authorized implementation and deployment to the existing local DEV installation,
leaving live research to the owner. Pre-existing changes, including the unrelated
Microsoft atlas integrity edit, are preserved. No branch, commit or PR was created.

## Verified failure and scope

Run `res_c207655dc756d13427749f9f6728af21` failed with RESEARCH_OUTPUT_INVALID after
six model and six tool calls, before synthesis/review/composition. It used 73,826
tokens and settled USD 0.172580 with no unresolved operation. Its last successful
search returned seven candidates; candidate index 5 had an empty title. The valid
SearchResult allowed that string, while ResearchCandidate's optional non-empty
BriefText rejected it. Offline mapping of the retained receipt reproduced exactly
that title validation error. Existing code then converted it to a run-wide failure.
The source directory was disabled and was not involved in this failure.

The shared adapter-only `discovery_metadata.py` normalizes optional title/date strings:
blank, non-string or overlong optional values become missing, never invented facts.
Each result is independently checked. Malformed rows, invalid/unsafe URLs and
privacy-denied metadata exclude that item; usable siblings remain. Credential-bearing
URLs, non-HTTPS/nonstandard-port locators and non-global literal IPs are excluded.
DNS/robots, source permissions, retention, licensing and evidence admission still run
at their existing acquisition boundaries. No metadata creates a rights/evidence grant.
Published-date strings remain provider metadata, not independently verified dates.

A versioned bounded reason reports received/kept/excluded/omitted/capped counts.
Zero usable candidates after exclusions reports UNAVAILABLE, not an assertion that
nothing exists. A genuine empty response remains an empty OK search. The existing
agent receives surviving candidates and the tool outcome in its next decision; it
can inspect, search elsewhere, narrow conclusions or finish with a limitation under
the same allowance. No extra model stage, retry, acquisition or recovery framework
was introduced. Live search/review/composition quality is not established by fixtures.

All seven HTTP capabilities (Exa, Tavily, Parallel, Brave web/news, Perplexity,
Firecrawl) use the same normalizer. Provider response envelopes remain bounded to
100 rows; returned candidates remain capped at the requested maximum (at most ten).
Malformed or oversized envelopes retain the existing known-cost unavailable outcome.
Raw optional metadata is bounded before recursive privacy screening: depth 16,
1,024 visited nodes and 256 entries per container. Overdeep/wide/cyclic/non-JSON
items are excluded independently. No raw rejected values appear in diagnostic reasons.

The existing bootstrap conversion also normalizes optional title/reason fields on
valid legacy tool receipts and records `missing_optional_titles`. Historical raw
receipts are not rewritten. All ambiguous provider usage, tariff-overrun, current
rights/revocation, financial ceiling and mandatory review/publication stops remain.
Known authoritative usage is processed before metadata, so normalization neither
changes fees nor retries a charge. Broad runtime exception swallowing was not added.

Changed production files are the shared normalizer, existing HTTP/Tavily-Parallel/web
adapter parsers, and `bootstrap/research_execution.py`. SearchResult wire schema,
canonical semantics, Agent #1, source evidence and database schema remain unchanged.
The normalizer version `discovery-metadata-v0.1` appears in new discovery reasons;
implementation/image and retained operation identities provide reproducible attribution.

## Verification

Independent reviewer `/root/review_correction_plan` found one draft blocker: recursive
privacy screening could raise RecursionError on deeply nested optional metadata,
losing valid siblings and threatening exact Exa cost retention. Bounded iterative
screening now excludes that item before recursive screening. The seven-adapter wire
matrix includes a JSON-valid 600-level title and verifies siblings plus exact known
fees survive. Deep/wide/cyclic regressions pass. Final review found no remaining blocker.

The retained seven-result response was replayed entirely offline. All seven URLs
survive and the empty title becomes None; exactly one optional field is omitted.
Original known USD 0.007 charge and original receipt remain unchanged. Private replay
SHA-256 `570c9c7bdc18033891cba2f988660bcf1a1c2cf91551aca6ec26c1e76851e045`;
the private payload is outside Git. Zero provider calls, retries, publication writes
or financial mutations were performed by that replay.

Final commands/results and deployment identity follow below. The generic tests cover
mixed malformed rows, missing/incorrect optional fields, unsafe URLs, sensitive
metadata, empty/all-invalid/capped/unbounded responses, seven adapter wire formats,
known fees, and defensive legacy-receipt checkpoint/duplicate prevention. Native
workflow fixtures also inject an empty title and retain the approved date qualification
from the preceding composer correction.


## Final verification and local deployment

- Full unit suite after the manual-retest readiness change: **2,974 PASS / 67
  platform-prerequisite SKIP**, two existing warnings, 93.09 seconds. The final
  Exa response-identity type guard was subsequently checked with **121 focused
  metadata/source/charge/product-service tests**, all PASS. That guard rejects a
  malformed shared receipt identity before recursive screening, preserving the
  already-known cost; it does not repair or invent receipt identities.
- The earlier 150 focused adapter/financial/control cases passed; the final recovery
  module includes the seven-adapter deep-metadata matrix and excessive-input controls.
- Real isolated PostgreSQL financial status/freeze checks: **16 PASS**, 64.34 seconds.
- Real isolated Dapr/PostgreSQL final workflow modes `attention`, `inconclusive`,
  `research-veto`, `attention-unrenderable`: **4 PASS**, 170.87 seconds. Blank-title
  discovery reaches independent review, final fidelity, authoritative history/inbox;
  inconclusive and veto routes preserve their own outcomes. After adding the explicit
  metadata correction version, the blank-title full workflow was repeated: **1 PASS**,
  37.99 seconds. Its diagnostic event confirms one missing optional title.
- Ruff check/format PASS; Linux-target mypy PASS for 277 source files; whitespace
  checks PASS. Frontend: **161 PASS / 14 files**; TypeScript/Vite build PASS.
- No hosted CI, complete integration campaign, fresh-clone test, real-provider
  semantic replay or final authenticated browser acceptance was run. All task-labelled
  disposable TEST containers/network were removed after verification; DEV persisted.

Readiness also required explicit attribution of the changed boundary:
`research_versions` now pins `discovery-metadata:v0.1`. For an existing
RESEARCH_OUTPUT_INVALID failure, a changed metadata-handler version can make an
explicit owner-started new test eligible. Existing failed-status/allowed-error,
successful-operations, exact-settlement and zero-cost-reservation gates run first.
The normal start path still enforces ownership, canonical version, current rights,
programme approval and ceilings. Unchanged versions, unknown/unsettled charges,
reservations and unrelated failure classes remain blocked. Reading a result cannot
start research; repeated explicit commands reuse the exact successor identity.
Six regressions cover these conditions. Independent review confirmed this readiness
change introduces neither an automatic retry nor new financial authority.

Final deployment verified at **19:13 IST, 25 October 2026**, installation
`C:/Users/ADMIN/repositories/pib-dev-main-fresh-20261024`, project
`pib-dev-eb623b6bf9eb`. Runtime image
`pib-dev-eb623b6bf9eb-runtime:discovery-metadata-v0.1-r2`, immutable ID
`sha256:1c6c8360f87db0bd9a9f5675570169a2b2a0946d9dfe8f723a672e7ceccd717b`.
Installed normalizer SHA-256
`43dd8a398f1194f4318f9cf6787c2d865f6f1c948743fb06ca45a4c76b7554fc`
matches the tested workspace. Previous images and private compose backups are retained.
No database migration, volume replacement or historical-result mutation occurred.

All six DEV services are healthy; API `/healthz` and UI return HTTP 200. A normal
DEV-IAM-authorized read with model dispatch forbidden confirms the failed result is
still FAILED, `research_available=true`, `rerun_eligible=true`, and the new capability
is loaded. The original failed run was not retried, repaired in place or published.
The owner can refresh http://127.0.0.1:5174 and select Research again.

Active private funding configuration is unchanged:
`research-e2e-diagnostic-v0.1-500k-usd3-20261025-04`, USD 3/run, USD 9.596462
remaining after the failed run's settled USD 0.172580. Configuration SHA-256 remains
`8af0871a96eac992187cb4b3d8b31b8c0981cd3f361fe351a1b07ae813160a63`.
500,000 tokens, 20 model calls, 12 tools, 30 steps, 20,000 output ceiling,
one attempt/operation and 300-second operation timeout remain unchanged.
Expiry remains 26 October 2026 04:10:01 UTC / 09:40:01 IST. Historical programme/
operation rows and prior private configuration/accounting JSON bytes match their
before-deployment digests. Historical USD 0.155866 and USD 0.368622 reservations
remain unsettled. No new funding authority, reserve release or reconciliation was
performed. Recurring monitoring remains OFF; zero paid research/model/provider calls
were triggered by this implementation, replay, deployment or readiness verification.
