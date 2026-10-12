# Firecrawl — Full-family verification checklist and phased execution gates

**Date:** 2026-10-10. **Mode:** Planning only, no provider calls. This is the audit checklist against which a later closure claim must be tested.

## Evidence obligations

| Capability group | DOC/SRC tasks | Target real proof (subject to approval) | Stop condition |
| --- | --- | --- | --- |
| Search + optional scrape | Pin schema, country/filter/source/output, rounding and feedback | Simple search; search+scrape separately; validate costs, source/provenance | Results/third-party content rights unknown -> structural records only |
| Scrape | Formats markdown/html/links/screenshots/JSON; headers/actions/parsers | One known synthetic public webpage, basic and one format variant | Redirect/proxy/LLM options unbounded |
| Map | URL limits, scope/filters, pagination | Bounded map of small controlled site | URL volume/unknown billing |
| Crawl | Async job create/get/status/errors/cancel, limits, webhook | 2-3 URL bounded crawl with terminal and cancel paths | Can't enforce hard page cap or charge cap |
| Batch | Async submit/partial failure/result/status/cancel | 2 known URLs, one failure with idempotency proof | Fan-out unbounded or retry ambiguity |
| Parse/Extract | Schema validation, provenance, sync/async routes, LLM metering | Single tiny structured extraction, fixed schema | Cannot cap model/credit usage |
| Interact/Browser | Session lifecycle, code/prompt billing, sandbox protection, cleanup | One code-only controlled 1-minute session and explicit stop | Auto extension, browsing external actions or unsafe session TTL |
| Agent/Research | Create/get/events, budget/timeout, tools/citations, cancellation | Minimal fixed-cost bounded research run, no arbitrary external accounts | Dynamic costs not provably bounded |
| Monitor | One-off check vs recurrence, webhook/changes, stop/delete | Single monitored page or deliberately finite 1-check job | Recurrence/retention/charges cannot be bounded |
| Developer/research indexes | Specialized corpora and source semantics | Keyless no-charge lookup if terms/quota proven | Index terms/provenance uncertain |
| Hosted MCP | Actual tools/list under keyless/auth, compare profile | Bounded direct one-tool search/scrape if retries disabled | Unknown hidden retries, billing or authorization |
| Local MCP | Immutable release code, retry/backoff, tools/list | Offline schema catalog & fake transport tests | No real call until finite worst-case retry bound |
| SDK/CLI/skills | Source/version fingerprints and code-based behavior | Offline import/schema/timeout/retry tests | Auto API calls or retries |
| Self-host | License, feature matrix, Docker runtime, cloud-only behavior | Offline source review; deployment is optional separate track | Expensive infra/data, license/security ambiguity |

**Do not collapse distinct families.** Crawl is not Map, Extract is not basic scrape, recurring Monitor is not one-off search, MCP tool discovery is not provider execution, and provider Agent citation presence does not prove fidelity.

## Mandatory execution controls

- Separate POC branch under `research-poc/search-provider-atlas/firecrawl/`; use Windows PowerShell and local credential (if configured later).
- Durable append-only ledger with reservations in **credits and potential USD cash charges**, including billing-plan auto top-up risk; cross-worktree process locks and sealed tranches.
- Known origin, specific synthetic/public test URLs and no privileged browser actions.
- Exact run budgets: max pages, results, concurrency, seconds, model tokens if offered, tool calls, retries and credit reservation; reject if any cost-amplifying axis lacks a finite upper bound.
- Polling/read endpoints must be classified paid/free separately. A client timeout is not cancellation. Retries need a fresh reserved operation or must be disabled.
- Cleanup and recovery must be recorded for every stateful resource. Failed cancellation or unknown job state means no new job dispatch.
- No paid/free auto-topup/subscription changes, MCP feedback submissions or provider account permission changes without permission.
- Retain only legally permitted responses and authored observations, with hashes and explicit redaction/transformation notes.
- Dedicated offline CI can validate engineering but never substitute for provider execution.

## Documentation completion versus verified capabilities

Every family ends with `DOC/SRC`, `DISCOVERED`, `EXECUTED`, `INCONCLUSIVE` and/or `UNVERIFIED` labels, with reasons. Broad capability discovery must cover all published families; **live verification will be deliberately representative, not exhaustive through indiscriminate paid calls**. If a family cannot be safely executed, record it as unverified and identify precisely what vendor/account agreement or budget change would be necessary.

## Approval boundary

**No Firecrawl-specific provider credit or cash authorization exists yet.** Before dispatch, obtain (a) credential/access method, (b) max credits and max USD, (c) whether free-credit usage is allowed and (d) confirmation of auto-topup setting or a fail-closed inability to spend beyond a cap. Do not assume there is a credit balance or a Firecrawl key.

**Current next step:** Complete document/source-level discovery, then request exactly the necessary access and finite budget.

## Expanded offline investigation

This initial inventory is historical. The reconciled 2026-10-10 dossier is indexed
in [README](README.md); documents03–09 and the structural specifications govern
the current inventory and64-credit/$0 proposal. No live execution occurred.
