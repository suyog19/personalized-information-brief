# Evidence register, technical review and execution gates

Checked 2026-10-10. Second-pass critical review by the same investigator; no independent
human sign-off, independent empirical benchmark or external reviewer is claimed.

| Evidence | Tier | What it proves / limits |
| --- | --- | --- |
| [Public source coverage](sources/public-register.json) | DOC | 116 public captures/attempts, URL/time/status/hash/size/classification; 115 successes, trust portal403. Includes root indexed pages, agents/full index, terms, registries and org metadata. Coverage is dated, not all private product knowledge |
| [REST schemas](sources/rest-contracts.json) / [operations](sources/operations.json) | DOC | Ten main operations; exact declared functional shapes without prose/examples; no deployment or runtime validation proof |
| [Enterprise specs](sources/enterprise-contracts.json) | DOC | Three separate-origin key operations omitted from main specification; generation emits credentials, deletion semantics not invented |
| [Release packages](sources/packages.json) | SRC | Five packages' versions, download URLs/SHA256, npm integrity. MCP published code compared byte-for-byte before startup; other clients statically inspected, not invoked |
| [Six repositories](sources/repositories.json) / [org portfolio](sources/org-repositories.json) | SRC | Immutable commits/file hashes, official organization inventory; HEAD may differ from released packages. Example/plugin repos are classified without claiming every fork's backend was audited |
| [Local keyed-fixture catalog](sources/mcp-local-fixture-key.json) / [keyless](sources/mcp-local-keyless.json) | DISCOVERED | Actual local initialize and tools/list; five tools, protocol/version/input schemas; no annotations/outputSchema present. Not hosted discovery, no tools/call or quota consumption |
| [Research SSE field register](sources/research-stream-fields.json) | DOC | Prose field/event contract; explicitly not a fabricated complete validating SSE schema |
| [Python signatures](sources/python-signatures.json) | SRC | AST signatures/defaults/lines from published wheel; no semantic-quality evidence |
| [Tariffs](sources/pricing-admission.json) / [prepared plan](sources/live-verification-plan.json) | DOC / proposed | Published charges and conservative admission assumptions; zero authority. Prepared requests are not executed requests |
| Offline safety tests / network guard / source manifests | SYNTHETIC engineering | Local safety/integrity evidence only. No retrieval/citation/freshness/billing-quality claim |

Critical findings and dispositions:

1. **Index omissions:** Enterprise specs and official release/source inventory supplement
   main OpenAPI. Source-only cache controls, file input, language/domain boosts, paid
   Logs, keyless/x402 and Toolkit/plugins are separately recorded.
2. **Contract conflicts:** schema defaults can be null or the string None without
   nullable/type agreement; required description in output_schema is retained while
   descriptive prose is omitted; response times integer vs fractional examples;
   main Research POST omits typed SSE response. No silently invented repair.
3. **Research exposure:** published per-task mini/pro maxima found; absence of caller
   max_credits/cancel/delete is still explicit. Stream event identity differs from task
   identity; streaming recovery must not create a second billable task.
4. **Interface loss:** actual local MCP has only general topic, minimum five results,
   no typed output/annotations, narrower controls and metadata-dropping text formatting.
   Hosted deployment remains unknown. Package/repo/doc versions must not be conflated.
5. **Hidden costs:** MCP stream fallback adds a POST; Toolkit retries/fan-out and
   generated credits=0 can conceal prior attempts. Direct single-attempt transport and
   permanent reservations are required. Ledger is integrity detection, not protection
   against a malicious user deleting/rewriting every local copy.
6. **Rights/security:** public performance disclosure needs terms permission; third-party
   source content reuse, Research/file retention, ZDR/DPA/region/deletion obligations
   remain unresolved. Synthetic tests do not establish privacy guarantees.

The workbench deliberately has no live activation switch or functioning credential
reader. PowerShell commands are reproducible; cross-process contention, independent
credit/USD ceilings, crash/replay/torn/tampered/floor fences, job ownership/timeout,
sealing, redaction, rights projection and immutable evidence are tested. No new
production dependency, Agent/Runtime decision, UI/database/migration or semantic change.
No model evaluation is appropriate for this offline infrastructure change.

Validation and CI results are preserved in the paired workbench REPORT and PR bodies.
Documentation source hashes and local links are checked by verify_sources.py; public
links are supported by dated successful captures, not assertions that every page will
remain unchanged. No third-party article or full legal/documentation corpus is committed.

**Gate state:** documentation and offline preparation complete for captured public
surface; live investigation incomplete. Credentials are user-confirmed in Windows
user environment but not read/validated. Account entitlements unconfirmed, not observed
unavailable. Request budget explicitly before the first provider call. Do not proceed
to Microsoft/Google, merge either PR, or label this as final execution closure.

## First-tranche status update

The owner subsequently authorized29 existing credits / USD0 for Core only.
[Actual preflight stop report](12-first-tranche-preflight-stop-v0.1.md) records
PAYGO enabled without a selected limit, unbound HTTPS fixture and disabled live
transport. All17 Core operations were NOT_DISPATCHED; the first-tranche ledger
is sealed with zero reservations. Historical proposed plan remains unchanged;
Research is unauthorized and final execution matrix/closure remains pending.

## Additive offline recovery

[Recovery report](13-offline-recovery-and-replacement-activation-v0.1.md) preserves
the sealed stop unchanged and records owner billing steps, strict-TLS fixture
failure, actual network-denied client-wire checks and a fresh zero-authority
immutable proposal. Candidate Search group11 credits/USD0; fixture group18
remains blocked. No new approval or provider dispatch, and no final closure.
