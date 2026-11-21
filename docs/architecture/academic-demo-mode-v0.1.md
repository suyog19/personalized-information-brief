**Proposed opt-in (21 November 2026, owner decision required):** `PIB_DEMO_RELAX_SOURCE_PASSAGE_CHECK=1`, set when launching an isolated localhost Academic Demo, disables the source-passage release overlap veto (`source-passage-release-v0.1`) for that runtime process: no inspected passage is treated as restricted, so composition, final-brief storage validation and display projection stay consistent. Default and every other value are strict. Any non-localhost-demo environment (Platform IAM, cloud live/workload, browser origin) that sets it is refused at startup. Composition events record `source_passage_release: relaxed-local-demo-v0.1`. Independent review, Fidelity, privacy, accounting and publication gates are unchanged. Briefs produced this way may reproduce source wording and are for private local evaluation only.

**Academic Demo Research correction (#244).** New installations save a versioned profile for privacy-screened retained-evidence correction. New runs under this profile have USD 12, 5 million cumulative tokens, 60 model calls and 50 steps. The original programme and shared aggregate allowance still govern spending. Existing installations can explicitly amend future admissions. [Profile and operator procedure](../development/teammate-demo-setup.md#research-correction).

**Owner-approved discovery extension (19 November 2026):** Fresh installations default to shared Exa metadata discovery; retained installations require an explicit idle amendment. The original programme, expiry, source witness and allowance remain unchanged. A versioned programme-bound discovery supplement authorizes query submission and metadata retention/display. All paid discovery uses the same serialized local ledger as models/privacy, consumes one existing call slot, and counts toward the original USD100/1000-call ceiling. Unknown charges still stop all dispatch. No paid verification is authorized by setup. [Implementation and operator procedure](../implementation/shared-demo-web-discovery.md).

**#194 revised T0 definition and complete collection:** a fresh installation now defaults to `t0-v2`, the exact reviewed eighteen-source release. The initializer owns that default and prepares exact-path source rights through the existing service/witness. Explicit developer choices `pilot-v1` and `t0-v1` preserve the fictional pilot and historical partial release. Retained installations verify their stored settings and never import the new default implicitly. T0 is an initial evidence opportunity, not a clock or a reconstructed 2025 Internet. [Current report and limits](../implementation/issue-194-t0-complete.md).

# Academic Demo Mode v0.1

**Academic Cloud Demo candidate (20 November 2026):** A separately installed
pib-dev demo can explicitly enable one HTTPS DNS origin and trust one dedicated
Caddy proxy IP. The email policy, installation-scoped identities, one-hour
bearers and separate data stores remain the existing Academic Demo mechanisms.
Ordinary localhost installs retain their existing scope. The separate public
rollout requires owner approval. [Cloud design and checks](../deployment/pib-dev-academic-cloud-demo.md)

**16 November #189 engineering-only opt-in:** a new isolated installation may select
the exact R0 plus C3 candidate bundle through the existing empty-state initializer.
Its 37 exact release grants use existing source policy and independent witness;
serving does not gain witness writes. Retained installations never acquire it.
The guarded launcher selects only within that pair when idle and settled. Live
default, per-run source choice, credentials, ownership, funding and semantic contracts
remain unchanged. This is not final experiment/source acceptance or paid authority.
[Exact design, hashes, procedure and verification](../implementation/issue-189-dual-release-engineering-2026-11-16.md).

**Issue #194 implementation candidate:** a setup-only choice of `pilot-v1` (default) or `t0-v1` selects an exact reviewed bundled release for a genuinely new isolated developer demo. `t0-v1` currently contains 11 eligible licensed extracts, with seven selected records blocked; it is not complete T0 acceptance. Setup uses the existing baseline enrollment, staged exact-path grants, activation and independent witness. Retained setup rejects a different choice and never imports new rights. No topic/T0 Research control, restart or user-specific routing is introduced. [Ingestion and rights review](../implementation/issue-194-t0-ingestion.md).

## Reviewed synthetic baseline exception (#193)

The owner-approved [Issue #193](https://github.com/suyog19/personalized-information-brief/issues/193)
authorizes a separate explicit `python scripts/demo_users.py seed` after ordinary
startup. Only the frozen v1 ten-user/45-statement bytes, hash and scoped synthetic
assertions are admitted without semantic learning/privacy calls. Existing knowledge
ownership, authorization, restore/generation, consent and tombstone controls remain.
Dedicated receipts truthfully identify synthetic fixture import; no reviewer verdict
or conversation evidence is fabricated. Users 1–9 explicitly receive personalization
ON/learning OFF; user 10 remains empty/OFF. Other emails retain normal OFF defaults
and remain valid logins. This exception does not alter ordinary owner corrections,
learning, source rights, independent Research review, publication or financial holds.
Safe reset refuses active owner work or unknown knowledge, preserves histories and
creates new incarnation IDs. [Commands, control arms and limitations](../development/demo-users.md).


**15 November 2026, #187 owner-directed local candidate:** clean installations also
prepare the exact bundled project-authored synthetic snapshot pilot. The existing
initializer first enrolls its unchanged empty baseline, then stages/activates narrow
local replay grants through SourcePolicyService and the independent witness. This
requires no demo-user policy/configuration steps and grants no third-party licence.
Retained installations verify rather than acquire new authority implicitly.
Research adds one Live Internet (default) / Snapshot Library selector, independent
of authentication and model simulation. Snapshot search/inspection never falls back
to Internet acquisition; source-mode/release identity persists per run. No restart
is needed to select modes or change users. Existing paid-call, consent, privacy,
source, publication, accounting and unknown-charge guards remain. Full integration
acceptance is pending; see [the pilot report](../implementation/epic-187-snapshot-pilot-v0.1.md).

Status: owner-approved implementation scope, 14 November 2026. [Issue #184](https://github.com/suyog19/personalized-information-brief/issues/184), [academic clarification](https://github.com/suyog19/personalized-information-brief/issues/184#issuecomment-6877119656), and the owner's subsequent implementation instruction authorize this isolated exception. They do not authorize paid verification, public deployment, or changes to Agent semantics.

## Selected approach and impact

`python dev.py up --demo` reuses the existing per-checkout Docker/PostgreSQL/Dapr installation, encrypted SecretStore and combined `web/` UI. Extend `LocalIdentity`/`LocalLogin` with email mode: normalize one syntactically valid email, derive an installation-scoped fingerprint, assign USER and ADMIN, and issue the existing random one-hour in-memory bearer. Refresh/restart may require login again; business ownership persists. Persona and Platform modes retain their behavior. Add the missing `intent.canonicalize` action only to the demo policy; repositories and canonical commitment retain their checks.

Authentication and providers are independent: demo defaults to live providers, with `--providers simulated` for no-dispatch development. Existing provider controls, privacy/minimization, consent, evidence, independent Research review, publication/Fidelity, ledger reservations and unknown-charge handling remain authoritative. No persistent-session subsystem, cookie bridge, new authentication service, external dependency, migration or frontend redesign is needed.

Required changes: launcher/bootstrap, local identity, guarded local model/Research composition, combined login/banner, accurate authorization attribution, tests and onboarding. Existing Platform operator CLIs and independent Consumer/Admin apps are outside v1. The initializer calls the existing application services directly instead of requiring a Platform operator session.

## Initial defaults

| Setting | Initial value / retained store |
| --- | --- |
| Profile/auth | academic-demo-v1 / simulated_email; retained launcher state |
| Exposure | Existing loopback host publications; dedicated DEV entrypoint only |
| Identity | local-demo installation tenant and versioned normalized-email fingerprint; no account lookup |
| Sessions | Existing random bearer, one hour, memory only; no browser credential storage |
| Provider | OpenAI gpt-6-sol, repository tariff; own key entered in existing Admin SecretStore UI |
| Internal allowance | USD100, 1000 calls, single attempt per operation; existing model-ledger format; configurable at first initialization |
| Research | Same USD100 aggregate model allowance plus existing PostgreSQL Research accounting; USD4/run, 40 steps, 30 model calls, 6 tools, 2M tokens, 8192 output ceiling, one attempt, 180s |
| Capacity | Verified pib-dev role bounds through the existing versioned admission-amendment mechanism; no context truncation or forced semantic outcome |
| Learning | 10 steps, 4 model calls, 250k tokens, 4096 output, USD1, 180s, one attempt; consent remains OFF |
| Lifetime | 90 days from first initialization; frozen, never extended on restart |
| Discovery | DISABLED; direct public HTTPS original-source inspection remains real |
| Source policy | Empty original-grant baseline enrolled through SourcePolicyService and independent operator-owned witness |
| Capabilities | Public fetch/inspect/store, brief composition, personalized Research ON; recurring/world/Attention/feedback OFF |
| User controls | Learning and personalization OFF until explicitly enabled by that owner |

The two USD100 records are not independent USD200 funding partitions: personalized Research reuses the exact shared LocalAcceptanceBudget with LocalKnowledgePrivacy. Internal amounts neither fund external accounts nor enforce provider-account billing limits. No conversation financial-binding file or DEV recovery owner list is needed. Source operation availability is not a website licence or passage-display grant; existing restrictions, SSRF/DNS/robots/redirect checks, provenance and bounded retention still apply.

### Owner-directed capacity correction, 14 November 2026

**18 November follow-up:** New empty installations now select
`academic-attention-20261118`, retaining the role bounds below except planning input
is 240,000 bytes. Attention shares that planning role. Earlier profiles keep their
exact configuration and remain unchanged on startup. Explicit stopped/idle
`--upgrade-limits` archives the preceding configuration under
`limits-before-academic-attention-20261118`; older archives remain intact.
[Scope, financial invariants and verification](../implementation/demo-attention-capacity-2026-11-18.md).

The owner requested the same execution limits as the running `pib-dev`. Read-only inspection verified: decision 160,000 input bytes / 4096 output tokens; synthesis 192,000 / 8192; evaluation 224,000 / 4096; composition 96,000 / 4096; Fidelity 112,000 / 4096; privacy, planning, conversation, learning, presentation and general 56,000 / 4096. Inputs include instructions, escaped context, schema and protocol margin. Research retains 40 steps, 30 model calls, six tools allocated four initial plus two recovery, 2M cumulative tokens, USD4/run, one attempt and 180 seconds. The shared demo provider now also uses 180 seconds (Intent Formation retains its own 120-second Runtime limit). Tool/source hard safety bounds remain unchanged. No paid discovery or new recovery capability is activated by increasing capacity. Demo learning limits, consent, installation lifetime and shared USD100/1000-call allowance remain independent of the cloud's temporary authorization/funding.

The base 48,000-byte role policy left too little room for real source context. An ordinary retained decision reconstructed offline to 53,011 bytes (22,809 instructions + 15,240 context + 13,938 schema + 1024 margin). The prior tiny deterministic fixture did not exercise that growth. Regressions cover realistic request size and every cloud role bound.

**Explicit contract amendment:** retain `ResearchTokenCapacity` and the optional `token_capacity` configuration/admission field. Its original `research-token-capacity-v0.1` serialization/semantics stay unchanged. The explicit `research-capacity-v0.2` version additionally carries an `OutputCapacityPolicy` and optional existing `ResearchToolAllocation`. It binds the exact immutable programme fingerprint, approval and nonextended expiry; cumulative tokens cannot decrease; role output ceilings cannot exceed the programme's existing ceiling; tool phase totals must equal its existing global tool allowance. It cannot carry or amend money, model/call/step limits, source rights or publication authority. Existing exact launch fingerprints and server-approved amendment comparison apply to new admissions. Runtime uses the admitted policy/allocation, with shared local accounting using the same policy. No programme, migration, ledger or source witness is replaced.

New empty installations select `pib-dev-20261114`. Pre-review installations retain `base-v1` during ordinary startup. An explicit root demo-setup `--upgrade-limits` command, used only after stopping web/runtime and draining work, validates retained authority and absence of active/unsettled work, archives original configuration bytes, and stages the amendment. A durable pending marker blocks serving if interrupted; no startup repair is attempted. Allowances, usage, programme, source witness, credentials, knowledge and existing runs remain unchanged. Historical runs retain their original limits and are not automatically retried. The owner explicitly authorized this local amendment; public DEV/AWS is unchanged.

## Startup and preservation

Before serving any requests, under the existing launcher lock: validate a new/empty demo installation; provision existing secret volumes; migrate; run one small demo setup command; initialize empty knowledge authority with the existing routine; exclusively create the existing ledger format; install the immutable Research programme; initialize/enroll the separate source witness through existing services with an explicitly simulated bootstrap actor; apply initial versioned provider/capability settings; validate and start the existing application.

Retain a setup marker and fixed configuration identities before protected initialization. A READY installation is verified, not initialized again. Missing or partial retained authority, an orphaned store, changed programme/configuration, or uncertain charges must never cause recreation, refill, re-enrollment, restore certification or credential replacement. Fail clearly and preserve evidence. User/provider settings are not reapplied on restart. The root/operator setup process alone writes the witness; serving mounts it read-only. No automatic paid call occurs during startup or key storage.

The demo's existing privacy adapter scopes new review executions to the serving process: verdict caches are memory-only, so a later explicit request after restart requires a new independently accounted review. Normal modes keep their exact existing operation identities. The inclusive ledger retains every earlier call; any unsettled/ambiguous charge still vetoes dispatch globally. No previous charge is released or replayed by startup.

## Supported journey and verification

Alice signs in, stores her own provider key in Administration, creates a short request containing a public original URL, completes genuine clarification, saves canonical Intent, starts actual Research, and receives the independently reviewed/Fidelity-checked brief when publication permits. She enables consent, supplies eligible future preferences through existing learning/management, and observes owner-scoped advisory context on a subsequent request. Bob has separate ordinary history/knowledge. Re-login after restart recovers the same business owner. Everyone has Admin powers and can deliberately impersonate another email: use localhost and throwaway data only.

Use deterministic provider/HTTP transports against real application, PostgreSQL and Dapr boundaries for unpaid verification: login/logout, canonical saving, direct-source acquisition, independent review, brief/Fidelity, knowledge learning without SQL seeding, subsequent context, consent/generation revocation, Alice/Bob ownership, repeated startup, credential storage, missing/partial authority and unchanged financial records. Preserve existing persona/Platform tests and cloud rejection. Real-provider acceptance is separate and not established by fixtures.

Paid personalized discovery, public/shared hosting, persistent sessions, native frontend integration and advanced conversation/recurring/Attention/feedback flows remain outside v1. Provider credit/model availability, third-party rights and a favourable semantic verdict cannot be generated by the launcher. Exhausted/uncertain allowances remain refusals; no automatic replenishment or paid retry.
