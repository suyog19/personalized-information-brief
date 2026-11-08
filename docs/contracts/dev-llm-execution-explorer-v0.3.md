# DEV Admin execution discovery v0.3

Issue #161 implementation authorized by the owner's 8 November 2026 request.
This amends only v0.2's owner-only Admin diagnostic read boundary. Capture,
ordinary USER APIs, IAM roles, financial authority and payload lifecycle stay
under their existing contracts. This is an integrated DEV diagnostic capability.

An authenticated ADMIN may discover and inspect eligible owners in this
installation and the Admin's exact tenant context (including the null tenant).
The authenticated principal remains the actor; selecting a user never creates
an impersonated principal. User ID is the exact opaque Platform `userId`, not an
email or PIB owner hash. The bounded filter accepts visible non-whitespace
identifiers up to 240 characters, excluding email syntax and 64-hex owner hashes.
Resolve the owner using the existing tagged tenant/user fingerprint. Unknown IDs
return no matches. There is no directory, new IAM permission or cross-tenant mode.

Index events, titles, discovery cards, totals, gaps and existing financial
projections use the same server selection. Titles join on owner and tracking ID;
removed tracking metadata is not returned. Case-insensitive literal substring
search of title/tracking reference occurs before pagination. Blank filters cover
all eligible users in the selected tenant. Publication status is never a gate.
Artifact reads resolve the stored owner's scope, lock that owner's lifecycle and
apply the existing restore/liveness/rights/expiry/erasure/consent checks. Reads are
audited with the actual Admin actor. No event ID grants access outside the tenant.
All diagnostic responses remain private/no-store; transport credentials stay out
of diagnostics. Retained index metadata does not imply retained payload bytes.

Discovery pages contain at most 100 information needs or journeys. Order by the
latest recorded ATTEMPT_STARTED occurrence time per invocation/attempt, descending. If
absent, use the first recorded REQUEST time, then the first lifecycle occurrence
time. A receipt-only REPLAYED invocation does not move a group above that group's
recorded attempts; receipt-only groups retain the disclosed recorded-time fallback.
Neither ingestion nor publication nor refresh time affects ranking. Group
ties use owner scope and need/run reference ascending. Cursors bind the filters
and view and use keyset pagination; concurrent new attempts can change ranking,
so refresh starts a new traversal (there is no cross-request snapshot promise).
Event detail remains chronological with bounded explicit Load more. Capture-gap
and partial-index disclosures remain independent of discovery pagination.

User/search filters survive URLs, pagination and navigation. Scope changes and
authentication expiry clear prior selections and originals; stale asynchronous
results cannot repopulate another scope. These deterministic controls establish
control-path behavior, not semantic quality or completeness of historic capture.
Every selected need/journey card carries its recorded Platform userId in the UI's
`record_user` URL selection, independently of optional global `user`/`q` filters.
Requests map that selection into the existing server `user` selector; no second
identity system or owner-hash input is introduced. Breadcrumbs to the root restore
the global filters, while selected-record links and pagination retain the record
user. Conflicting selected/global users are refused before fetching. Ownerless
legacy deep links with multiple matching owners show an explicit owner-choice
message, with no inferred title, call or original. The index's `ambiguous_owner`
flag examines the full selected record set, independently of the loaded event page.
Journey titles resolve only within the selected user scope. Financial receipts
remain whole-runtime-run projections, with explicit disclosure for unbound records;
discovery does not invent operation-level allocation or repair historic accounting.
