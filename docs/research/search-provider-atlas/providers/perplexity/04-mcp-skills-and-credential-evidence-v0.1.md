# Perplexity — Source-pinned MCP, skills, and credential boundaries

> Dated investigation record. Consult the [final capability matrix](09-final-capability-matrix-v0.1.md) and [closure](12-first-pass-closure-v0.1.md) for reconciled current evidence and the sealed-tranche status.

**Date:** 2026-10-10  
**Evidence:** Official repository source and documentation; no authenticated or paid Perplexity operation executed.  
**Source pin:** `perplexityai/modelcontextprotocol` main commit `c58e4ad254608952606f09a40934ab6cca65bfad` at inspection.

## Credential decision

Project owner has configured a Windows user-level environment variable named **`PERPLEXITY_API_KEY`**. A future isolated POC should read it only at runtime from the user environment, ensure the child process inherits it, and never print, persist, commit or embed its value in configuration/command arguments. The presence of the key is **not** authorization for paid requests.

## Official hosted and local MCP

- **PERP-SRC-201:** https://github.com/perplexityai/modelcontextprotocol/tree/c58e4ad254608952606f09a40934ab6cca65bfad
- **Hosted API MCP:** `https://api.perplexity.ai/mcp`, Streamable HTTP, authenticated with Bearer API key.
- **Installable official MCP:** `@perplexity-ai/mcp-server`, STDIO (or local HTTP). The official README also describes multi-tenant embedding with per-request API-key provider.
- Published tools: `perplexity_search` (raw ranked sources), `perplexity_ask` (Agent fast preset), `perplexity_reason` (Agent medium preset), `perplexity_research` (Agent high preset).
- Presets are managed configurations and may evolve. Historical `strip_thinking`/`reasoning_effort` input fields should not be assumed supported on current hosted schemas.
- The tool declarations in official GitHub are **source evidence**, not a live hosted `tools/list` capture; cost and response projection still unverified.

## Separate documentation MCP — additional discovered surface

- **PERP-SRC-202:** https://github.com/perplexityai/api-platform-developers
- This repository documents a separate **API-documentation MCP server** at `https://docs.perplexity.ai/mcp`, exposed through the developer plugins/skills ecosystem.
- This endpoint serves *documentation lookup* rather than actual public web search or paid Agent research. It should be inventoried separately, without assuming its availability or billing terms from the API MCP.
- Official developer plugin publishes CLI and Search-SDK skills for Codex/Claude Code. Skills are guidance/tool installation workflows, not the same as model-facing hosted API search tools.

## Distinguish interfaces

| Surface | Purpose | Evidence available |
| --- | --- | --- |
| Standalone Search REST | Ranked result discovery with search queries and metadata | Docs only |
| Agent API | Search plus model-generated reasoning/synthesis, tool/token billing | Docs only |
| Hosted API MCP | Search/ask/reason/research tools | Official source only |
| Docs MCP | Documentation search over Perplexity API manuals | Official plugin docs only |
| CLI/Search SDK skills | Developer guidance and client execution | Official source only |

## Pre-execution gates

1. Capture exact live hosted MCP tool schemas and server version once confirmed safe; distinguish metadata discovery from billable tool calls.
2. Pin REST Search schema and SDK source versions to audit query/filter/response fields and backend cost semantics.
3. Establish terms/privacy/response retention rights, preferably from official API/customer policy, prior to saving result text.
4. Use Atlas readable-evidence protocol subject to actual provider rights.
5. Require separate approved Perplexity spend budget for live searches; do not borrow from Exa, Parallel or Brave.

No calls or charges were incurred in creating this decision record.
