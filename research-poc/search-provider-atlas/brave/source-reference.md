# Brave source register and evidence classification

Reviewed 2026-10-10. DOC = published documentation; SRC = inspected source;
DISCOVERED = actual initialization/tools/list; EXECUTED = actual invocation;
UNVERIFIED = unexecuted behavior or unresolved billing/rights/hosting claim.

| Evidence | Source / pin | Preserved representation |
| --- | --- | --- |
| Prior method | Exa merged PRs [#52](https://github.com/suyog19/personalized-information-brief/pull/52), [#53](https://github.com/suyog19/personalized-information-brief/pull/53); Parallel [#55](https://github.com/suyog19/personalized-information-brief/pull/55) | Existing workbenches/reports reviewed; historical evidence unchanged |
| Brave planning | [PR #56](https://github.com/suyog19/personalized-information-brief/pull/56), documents 01–04 | Read from origin/docs/atlas-brave-discovery-20261010; kept separate |
| Evidence protocol v0.2 | Local Git commit 4ef2bcaaae9d25ba7ac236a27d0ff7978e6216ef, blob 16e48623998679d1f1c2c105b11e735b2ca314f2 | Read via Git object; absent from base origin/main and inspected research branches; applied without moving it into this PR |
| REST specifications | [API reference](https://api-dashboard.search.brave.com/api-reference/ai/llm_context/get) and individual reference URLs in manifests | 16 factual field/type/constraint table captures; raw-page hashes; not invented OpenAPI |
| Economics | [Pricing](https://api-dashboard.search.brave.com/documentation/pricing) | Source hash plus fixed-rate plan.json and retained ledger |
| Rights | [Terms](https://api-dashboard.search.brave.com/terms-of-service) | Source hash; restriction analysis in REPORT.md; no response-content retention |
| Privacy | [Policy](https://api-dashboard.search.brave.com/privacy-policy) | Source hash; docs describe query retention up to 90 days, distinct from output storage rights |
| Goggles | [Guide](https://api-dashboard.search.brave.com/documentation/resources/goggles) | Source hash, exact executed inline synthetic DSL |
| LLM Context | [Guide](https://api-dashboard.search.brave.com/documentation/services/llm-context) | Source hash; snippet-cap caveat compared to actual 4+3 chunks |
| Places | [Guide](https://api-dashboard.search.brave.com/documentation/services/place-search) | Source hash; soft radius and ephemeral IDs documented |
| MCP official source | [v2.1.4 repository](https://github.com/brave/brave-search-mcp-server/tree/v2.1.4), commit 8bcb302657b0f072612c2f3e53182ff17912013c | SHA inventory, MIT type/schema definitions and license |
| MCP published package | [npm 2.1.4](https://registry.npmjs.org/@brave/brave-search-mcp-server/2.1.4) | Registry metadata/integrity, local installation SHA inventory, npm dependency lock |
| MCP runtime | Local package STDIO, protocol 2025-03-26 | Two real handshakes/catalogs; tools/call locally rejected, no search dispatch |
| Official skills | [Brave skills](https://github.com/brave/brave-search-skills), commit 62793e0c49ed2fc7c8f0c99a8ab8898abdf32a1d | 13 skill files inventoried/hashes; inspected, not installed or executed |
| Official CLI | [bx CLI](https://github.com/brave/brave-search-cli), latest release v1.7.0; tree 5df7479f457e176baa250b2abad944f19628d0b8 | Release/tree manifests, not installed or executed |
| Client/SDK compatibility | Official Answers skill at pinned skill commit; [integrations](https://brave.com/search/api/tools/) | OpenAI SDK-compatible Brave endpoint documented; no general official REST SDK established |

Public documentation snapshots and upstream source are kept in `.local/` for
inspection, without wholesale documentation copies in Git. Official MIT MCP
definitions retain attribution and a complete license copy. No community package
is mislabeled official, no mocked result proves a provider capability, and no
issue report is treated as proof of live behavior in another release.

General engineering failure class addressed: durable spending controls and
content-retention-safe evidence capture at provider boundaries, including schema
default insertion changing network-policy serialization. The offline correction
addresses that general serialization class; it was not tailored to improve any
semantic benchmark or PII domain scenario.
