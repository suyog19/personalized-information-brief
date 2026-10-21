# Curated Source Directory v0.1

20 October 2026. Development engineering candidate; owner functional acceptance
and cross-boundary integration review remain pending.

The shared `pib.source_directory` component contains useful, versioned source
pointers. It has no dependency on Research, Specialization, provider SDKs, storage,
IAM or acquisition implementations. Specialization continues to supply judgment;
discovery providers supply discovery operations; Source Rights authorize specific
acquisitions; Runtime controls execution and accounting; inspected observations
support evidence; World Knowledge remains separately admitted retained knowledge.
The supplied drafts are candidate data/provenance. Their suggested rollout does
not override the owner's approved shared-directory boundaries.

## Metadata and configuration

`config/source-directory/curated-sources-v0.1.json` imports all 28 supplied YAML
records: 14 AI/ML, 14 Cricket, six `rss_discovery` feeds and the NDTV RSS directory.
Original identities, URLs, types, use, caution, origin, verification assertions,
review dates and disabled ingestion states are retained. `candidate_usage_rights`
preserves the draft rights value, including NDTV's `PERSONAL_NONCOMMERCIAL_ONLY;HOLD`.
Every effective directory `usage_rights` remains `REVIEW_REQUIRED`. `approved`
means approved curated metadata only. Nothing here constructs a `SourceRightsGrant`.

Each record has an independent metadata version and content digest, domain,
topical applicability, classification, original/secondary/aggregator/discovery
relationship, claim-specific intended use and limitations, publisher-origin group,
origin limitations and provenance. The input YAML SHA256 is retained in provenance.
Verification assertions and dates are imported curator statements, not newly
verified external facts. Publisher grouping is conservative: distinct ICC pages
or ESPN feeds are not independent corroboration; arXiv hosting alone neither
proves nor disproves independent authorship. Existing evidence judgment still
requires inspected original claim/authorship/syndication lineage.

The closed Pydantic schema `DirectorySnapshot` is the configuration schema; no
database, administration API or second permissions registry is introduced. Bounds
are 32 distinct identities/URLs and 128 KiB per configuration. Oversized directories
fail explicitly rather than silently truncating coverage. Future expansion needs
a separately reviewed bounded projection. No keyword or domain router is added.

Configuration is optional. Both normal Research and focused Research composition
read `PIB_CURATED_SOURCE_DIRECTORY_PATH` and
`PIB_CURATED_SOURCE_DIRECTORY_SHA256`. Unset variables mean an empty normal
directory. An empty admitted file is also normal. An explicitly configured missing,
corrupt, oversized or digest-mismatched file is an error, never absent coverage.
The SHA256 binds operator-supplied bytes; it is configuration integrity, not IAM,
source approval by a model, or an acquisition license. Protect deployment settings
through existing operator controls. Do not place credentials/private records in
shared metadata. This increment does not activate these settings in DEV.

Review source edits separately from skills. Keep versioned configuration/history,
increment changed record versions and update the configured file digest through
normal operator configuration review/restart. Do not rewrite old version files.
New runs admit only current `approved` entries; suspended, deprecated and retired
entries remain representable in current configuration but are excluded from new
run metadata. File absence after opt-in fails closed. Cross-release version
discipline relies on version control and operator review; same-version edits are
also rejected against existing pinned run metadata.

## Research and execution

Run admission pins a complete bounded snapshot and fingerprint in existing Runtime
working state, independently of any specialization. The existing Research
decision receives full directory metadata and its current availability conditions.
Its conditional prompt suffix is `curated-directory-v0.1`; the decision schema,
Agent #1 and approved Specialization v0.3 instruction versions remain unchanged.
There is no source-selector agent or extra model call. The semantic decision may
inspect a curated locator, search, combine tactics over actions, investigate
another permitted URL, or finish without using the directory.

Synthesis and fulfilment omit the full directory. Independent review binds the
exact snapshot and current conditions into its investigation fingerprint, receiving
metadata for scrutiny rather than actor skill instructions. Metadata is untrusted
as factual content or instructions. Missing or unrelated coverage has no negative
domain meaning. Source suitability, age, authority limits, likely gap closure and
freshness remain semantic judgments.

Curated URLs use the unchanged `research.inspect` request, tool policy and Runtime
tool executor. Exact directory locators receive source identity/version/digest and
origin-group attribution in inspection events and retained action history. Links
returned by an authorized original-page inspection inherit the discovery identity
as candidate metadata, and later inspections resolve it against the pinned snapshot.
This is discovery lineage, not a declaration that every linked target has the
directory publisher's authorship or authority. Search rediscovery retains that
attribution. Arbitrary same-host or path-prefix
URLs do not acquire directory lineage or permission by inference. A locator matching
another directory entry uses that entry's own identity. Redirect/evidence lineage
continues to be established by the existing inspector, not by directory membership.

Every selected locator checks current directory status before tool preparation,
at the existing Runtime gate immediately before dispatch/replay, and during
response revalidation. The original authorization/financial gates still run.
Source Rights, robots, DNS, redirect, retention, display and source-lineage checks
remain mandatory. REVIEW_REQUIRED pointers are discoverable; without a separate
live grant they return ordinary inspection denial and cannot fetch content.
An independently authorized on-demand original-source inspection remains supported.

In-flight metadata keeps its original attribution. A newer metadata version at the
same locator is reported as `UPDATED_METADATA`; a changed locator, suspension,
deprecation, retirement or removal blocks selected-pointer access. A pre-tool block
records an explicit condition/history item and consumes an action so Research may
replan within its existing allowance. A revocation during Runtime admission or
execution records the condition and fails closed; existing reservation/failed
operation receipts survive and are never erased to retry. Postdispatch revocation
retains known costs and withholds content. Configuration corruption has the distinct
`CURATED_DIRECTORY_CONFIGURATION_INVALID` error; pinned snapshot tampering has
`CURATED_DIRECTORY_SNAPSHOT_CHANGED`. Prior evidence is not erased or reinterpreted.

## Scope and limitations

There is no RSS polling, scheduling, feed parsing/processing, background ingestion,
new connector, service, Domain Knowledge database, grant, permission, credential,
price change or migration. NDTV remains unavailable for automated ingestion without
separate rights approval. Feed records cannot independently trigger any operation.
Current HTTP inspection is usable only under its existing contracts and rights;
this increment adds no generic XML feed processor.

Scripted models and synthetic HTTP transports establish deterministic control
behavior, not relevant-source choice quality by real models or external source
availability. Full provider-schema/live semantic acceptance, isolated PostgreSQL/
Dapr restart evidence and browser acceptance were not run for this increment.
RES-02, RES-07, RES-08, RES-10 and RES-11 still need consolidated functional
acceptance, workbook reconciliation and eventual owner-approved integration.
RES-05's owner-deferred browser status and Issue #107 remain unchanged.
