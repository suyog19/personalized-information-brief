# Cluster 7 Increment 2: Gate A and actual baseline

Date: 20 October 2026. Baseline: `sj-integrated@c04a2425d6d22b975e50174a4f7ba5e396d21d3f`.
Branch: `feat/cluster7-discovery-reuse`. Engineering authorization only; no owner
acceptance, workbook promotion, paid execution, hosted CI or RES-05 closure.

## Actual baseline

Implemented: `ResearchAgent` adaptively chooses search, inspect, World Knowledge
retrieval or finish. `ResearchDecision` has one query-shaped discovery contract.
`ExaSearchAdapter` executes metadata-only auto search; candidates are not evidence.
`ResearchToolProvider` annotates source-rights eligibility; the inspector separately
checks rights, public DNS, robots, redirects, retained passage and attribution.
`AuthorizedResearchTools` binds on-disk programme/source policy and live rights.
`RuntimeTool` handles IAM, durable request fingerprints, reservations, successful
replay with rights revalidation, known charges and unresolved STARTED exposure.
`ResearchBudgetOperations` enforces programme finance independently of model choice.
RES-05 checks evidence and sufficiency through independent review/publication veto.

Partial: discovery admission is one boolean, Exa-specific policy and one provider
rights reference; no comparative executable catalog. History selects at most three
recent completed investigations for the same tracking item, retaining findings,
gaps, source/time attribution and status after owner/read/rights checks. It is not
a general relevance search across all needs. World Knowledge already has bounded,
authorized model-directed retrieval. Strategy already discourages overlap and
supports honest stopping, but no measured reuse demonstration exists here.

Missing: second executable provider contract, typed selection/extensions, eligible
operation catalog and explicit historical source leads with measured control-path
reuse. Cross-item semantic retrieval, exact-request work suppression under new
logical actions and real second-provider integration remain outside this slice.

Atlas evidence is historical discovery, not executable application admission.
Exa's final matrix distinguishes documented APIs from selected executed REST/MCP
cases; the application only exposes metadata search. Tavily's final v0.2 matrix
records selected executed Search/Extract, inconclusive Map/Crawl and unexecuted
Research lifecycle gates. Brave's final matrix leaves account storage rights and
entitlements unresolved. Microsoft's execution matrix distinguishes ecosystem
families and execution limits. No documented family becomes callable here.
References: `docs/research/search-provider-atlas/providers/{exa,tavily,brave,microsoft}`;
original `research-poc/search-provider-atlas` evidence remains untouched.

## Bounded architecture and challenge

A versioned PII catalog binds stable capability IDs to registered tool names,
argument-contract versions, meaningful descriptions, maximum results, price ceiling
and actual rights references. Trusted registration and typed extension validation
control dispatch; the model cannot supply tools, versions, tariffs or rights.
One selected operation per decision; no automatic fanout/fallback. The existing
Exa operation remains `research.search`. TEST registry lookup requires collection
and record-kind fields, exercising a different structured discovery contract.
The simulation has no network path, subscription or DEV configuration option.
Every selected operation uses existing Runtime IAM, gate, limits, budget ledger,
request fingerprint, replay and rights checks. Only settled typed failures can
be followed by another decision. Ambiguity propagates before another decision.

Historical leads derive only from freshly assembled authorized history and carry
run, observation and time lineage with historical-only authority and UNKNOWN
eligibility. They never enter observations/permits. The agent can bypass discovery
and inspect a useful original URL; current claims still require current admitted
passages. World Knowledge retrieval is unchanged. No freshness TTL or semantic
ranking is implemented deterministically. No new database/cache or migration.

Independent challenge: separate read-only Codex reviewer `/root/architecture_challenge`
inspected existing admission/Runtime/history interfaces. It identified singular
programme rights, credential-sensitive catalogs, trusted ID/schema binding,
unknown-charge fallback risk and historical authority risks. Resolutions: retain
DEV's single-provider admission; simulation TEST only; reject unknown IDs and
extensions; explicit zero-price simulation policy; live replay checks; halt on
ambiguity; retain dated historical-only leads. Exact-request suppression is
explicitly deferred (only existing same-operation Runtime replay deduplicates).
Reviewer disposition: PASS for bounded scenario/architecture readiness conditional
on admission/replay/ambiguity/rights tests. This is an agent review, not human
cross-lane approval, semantic acceptance or live-provider certification.

Review lanes: Research Intelligence and Product/Platform for selection/dispatch;
Ongoing Fulfilment and Evidence for history lineage and publication boundaries.
No protected semantics or authority boundary changes are proposed.

Separate behavior/test records: [RES-02](cluster7-res02-behaviors-v0.1.md) and
[RES-08](cluster7-res08-behaviors-v0.1.md). Results belong in the increment report.
