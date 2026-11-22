**Academic Demo Research correction (#244).** Fresh installations take the saved demo correction profile. An existing demo uses the explicit amendment after updating. [Operator procedure](../development/teammate-demo-setup.md#research-correction).

New Academic Demo intent and research runs use the enabled OpenAI model saved in Administration, within the demo's tariff ceilings. [Teammate setup guide](../development/teammate-demo-setup.md).

**17 November 2026 ? #212 Composer instruction candidate:** New reader v0.3 admissions use one coherent Composer v0.15 instruction set with unchanged Fidelity v0.16, input and qualified schema. Retained reader versions keep their existing behavior. The latest external candidate passed 10/11 Development cases; full-corpus acceptance remains unproven. A portable, offline-by-default evaluator is included. [Implementation, evidence and limits](../implementation/issue-212-composer-instructions-2026-11-17.md).

**Teammate demo onboarding:** install Git, Python 3.11 and Docker Desktop, download `pib-local.py`, then run its `setup` command. Windows and macOS commands, automatic `main` selection, demo defaults and own-key setup are in the [teammate guide](../development/teammate-demo-setup.md). Existing Platform/operator instructions below retain their separate scope.

For local review demos, the [teammate guide](../development/teammate-demo-setup.md) also shows how to enable review reports and the standalone Brief tab's withheld draft preview.

**Research inspection diagnostics (#243).** For a new configured Research run, `research.inspection.declined` identifies the prior denied attempt, its scope, and whether the proposed request matched exactly. Run `python -m pytest -q tests/unit/test_research_inspection_denials.py` for unpaid scripted tests. [Contract and Dapr verification](../contracts/research-sufficiency-v0.1.md#inspection-denial-guard-v01)

**Academic demonstrations:** teammates can use a fresh local clone and `python dev.py up --demo` without Platform IAM/AWS setup. Supply your own provider key through the existing Admin UI. This owner-approved localhost exception does not change the normal Platform onboarding below. [Demo quickstart](../development/developer-quickstart.md#academic-demo-mode) · [design and limits](../architecture/academic-demo-mode-v0.1.md).

**12 November 2026: local qualified-gap candidate.** Defaults stay v0.2. Future owner-approved test programmes can select `dev-recovery-admission-v0.2` through the existing `dev_recovery` block to pin gap-recovery v0.3 and locator judgment v0.1, with all existing remedy/acquisition/sequence dependencies. Never mutate an admitted programme. [Contract and verification](../contracts/qualified-gap-recovery-v0.3.md). This grants no DEV configuration change or dispatch authority.

**11 November 2026: DEV capacity candidate.** Cloud authority v0.3 permits USD4/run; v0.1/v0.2 remain bounded to USD3. Optional initial/recovery tool allocation must sum to the global tool limit and changes the immutable programme fingerprint. Use the existing token-capacity amendment for future-only 2M admissions. [Procedure and focused checks](../deployment/pib-dev-capacity-2m.md). Never mutate funded programmes or replay historical paid work.

**11 November 2026: fresh DEV testing configuration.** Owner-scoped recovery admission and smaller versioned funding partitions support an explicitly authorized fresh DEV programme. Historical financial obligations must remain in the retired installation; defaults and publication safeguards remain unchanged. See the [fresh DEV procedure](../deployment/pib-dev-fresh-testing.md). Deployment and live acceptance remain separate evidence.

**#168 Phase 2B development candidate:** latest main includes merged #172/#173.
Only isolated tests explicitly add `research-review-acquisition:v0.1` together
with remedy and sequence-feasibility pins. Do not add it to default/live admission
or change financial profiles. Run the focused tests in the
[consolidated local report](../implementation/issue-168-phase2b.md) with an owned
isolated TEST PostgreSQL/Dapr stack; model and HTTP fixtures make no paid calls.
Fresh hosted budget approval is required before publishing this candidate.
The prior candidate notes below are historical; their default-activation restrictions remain.

**#169 development candidate:** `research-sequence-feasibility:v0.1` is optional
and absent from default admissions. It requires existing finite output-capacity
profiles; adding the pin to an unprofiled programme yields UNKNOWN, not funding.
Do not change live profiles, ceilings or pins under engineering approval. Run
`python -m pytest tests/unit/test_research_sequence.py -q` for unpaid estimator
counterexamples; isolated PostgreSQL/Dapr commands and limits are in the
[implementation record](../implementation/issue-169-sequence-feasibility.md).
#172 is merged, but #168 acquisition still requires separate Phase 2B integration
and activation. PR #173's first cycle is complete; do not push the local corrected
head or trigger another cycle without a fresh spending decision. Privacy regressions
include `tests/integration/test_communication_meaning_publication.py` and
`tests/integration/test_final_briefs.py`; use an explicitly isolated TEST database.

**#168 Phase 2A development only:** default research admissions do not emit
`research-review-remedy:v0.1`. Do not add the opt-in pin to live configuration or
enable acquisition; #169 feasibility and independent QA/activation approval remain
pending. Synthetic classification/replay tests and exact verification commands are
in the [implementation record](../implementation/issue-168-phase2a.md). A bounded
`source_scopes` list is not an exhaustive URL allowlist: current URL/operation
permissions and all normal lifecycle/financial/publication guards govern any future
acquisition. No migration, deployment or model/source call is needed to run the
focused unit tests.

For populated DEV releases, use the [reviewed operational fence/drain/rollback procedure](../deployment/pib-dev-populated-upgrade.md).
Do not remove unknown holds, reuse empty-installation commands or invoke a
populated handoff without exact owner approval. The offline assessment alone
never grants deployment permission.

**7 November 2026: existing personal-use PIB DEV is live.** Consumer is
<https://pib-dev.suyogjoshi.com/>. Real Admin/User authentication, encrypted provider
configuration and a genuine independently reviewed publication are verified at
`a72ce82`. Admin remains private through SSM; use the
[current acceptance and operating instructions](../deployment/pib-dev-personal-use-20261107.md)
and [existing operator interface](../../infra/cloud/pib-dev/OPERATIONS.md).
Populated cold shutdown/restoration remains unproven; do not use empty-installation
procedures on this retained installation. The Phase 2 entries below are historical.

For the 7 November existing-EC2 personal-use candidate, use the separate
[cloud decision and evidence packet](../deployment/pib-dev-personal-use-20261107.md)
and [cloud operator commands](../../infra/cloud/pib-dev/OPERATIONS.md). Local
developer startup does not authorize cloud IAM, deployment or public access.

Phase 3 backend credential confinement is prepared offline; no IAM change applied.
[Exact IAM/private-smoke decision](../deployment/pib-dev-phase3-iam-approval.md).

**5 November 2026: Admin UX Increment 1 candidate.** After normal authenticated
sign-in, Administration opens the existing provider editor. Use Monitoring / LLM
Execution Explorer and Configuration / LLM Providers, Capabilities, Trace Settings.
Routes are `/admin/executions`, `/admin/providers`, `/admin/capabilities` and
`/admin/trace-settings`. Explorer selections, retries and filters are bookmarkable;
refresh requires sign-in again. Old workbench trace bookmarks translate automatically.
For unpaid browser evidence, run `npx playwright test browser-tests/admin-explorer.spec.ts`
from `web/` against Vite. All API traffic in that spec is intercepted with synthetic
fixtures; never substitute owner records. No backend/container rollout is part of
this candidate. [Walkthrough and evidence](../implementation/admin-explorer-increment1.md).

**4 November 2026: #134 serving-role correction pending rollout approval.** Use the
packaged migrator/bootstrap through 0059 only after the corrective PR is merged and
DEV rollout is separately authorized. Never repair tracing by granting the app
UPDATE on `knowledge_restore_gate`; the new helper only locks that protected row.
[Failure, permission matrix, tests and rollback](../implementation/issue-134-trace-persistence-privileges.md).
The acceptance DEV installation remains at schema 58 and its original evidence is retained.

**4 November 2026: owner-corrected DEV full-fidelity trace candidate.** Raw HTTP model bodies survive PIB privacy/validation/evaluation rejection. Transport credentials stay excluded; owner access and explicit retention remain enforced. Additive migrations 0055-0058 are uninstalled. [Impact, verification and limits](../implementation/issue-134-dev-full-fidelity.md). Production policy remains separate.

PR #136 follow-up adds append-only migration 0054 for trace execution-kind and exact correlation; apply only through separately approved setup. No DEV migration was executed during review. [Scope, evidence and remaining risks](../implementation/issue-136-targeted-followup.md).

## DEV execution tracing candidate (#134)

After the reviewed additive migrations 0052-0053 are applied through existing setup, `PIB_DEPLOYMENT_ENVIRONMENT=DEV` enables the owner-scoped LLM Execution Trace section in Provider Administration for authenticated ADMIN users. Capture defaults ON; Save changes the persisted switch with version checking. OFF stops future full-content writes and preserves existing evidence. Inspect distinguishes whole-artifact policy withholding, disabled capture, failures, purged bytes and absent responses. Copy/download returns complete authorized originals; source display rights still apply. Traces never grant authorization to call providers. This candidate has not been deployed. See the [contract](../contracts/dev-llm-execution-trace-v0.1.md) and [verification report](../implementation/issue-134-execution-trace.md) before installing it.

**3 November 2026: F03/F07 stable gap-reference candidate.** Recovery v0.2 selects requirements by review-bound identities and records truthful closure. Legacy requests and independent publication authority remain unchanged. [Scope and verification](../implementation/evidence-gap-references-v0.2.md). Focused browser acceptance remains pending.

Local IAM-continuation candidate: [bounded waits and preserved operations](../implementation/iam-checkpoint-continuation-20261103.md). Existing failed runs remain terminal; generic 429s require diagnosis.

**3 November 2026: User Knowledge privacy diagnostics candidate.** Opt-in fixed reason categories preserve the existing privacy rules and active-ledger no-replay fence. [Scope and verification](../implementation/knowledge-privacy-diagnostics-20261103.md).

**3 November 2026: browser-first knowledge entry candidate.** Add information reuses reviewed owner correction without enabling learning/use. Pre-write privacy vetoes are explicit; all authority and review gates remain binding. [Boundary note](../implementation/browser-first-knowledge-entry-20261103.md).

**3 November 2026: qualified-delivery local candidate.** Explicit qualification renderings retain independent Fidelity and source-wording vetoes; one producer reference correction and one durable evidence-gap follow-up reuse existing admission and publication controls. Legacy schemas remain pinned. [Implementation, review and precise limits](../implementation/research-reliability-qualified-delivery-20261103.md).

**2 November 2026: Round 2 audit-recovery candidate.** One versioned independent audit correction can repair missing inspected-evidence bindings while preserving prior negative judgments and all publication gates. Finishing capacity includes the extra call; uncertain paid operations remain ineligible for retest. Local verification and remaining contract conflict are recorded in the [implementation note](../implementation/product-reliability-round2-20261102.md).

**2 November 2026: Source-response diagnostic correction (offline).** Runtime retains explicit validation denials, timeouts and unknown failures separately; no unvalidated content or automatic redispatch is permitted. Existing denial code and known-charge settlement remain intact.

**2 November 2026: Explicit local continuation.** Existing frozen-prefix budget continuation can be configured explicitly for new operations without releasing uncertain charges. Typed HTTP diagnostics identify provider recovery conditions; automatic paid replay and provider switching remain prohibited. [Scope and verification](../implementation/product-recovery-provider-continuation-20261102.md).

**2 November 2026: capability-save recovery candidate.** The development frontend needs the Strict Mode controller-lifecycle correction when Save capabilities stalls with disabled controls. Reload a verified corrected frontend and read the saved values before retrying; do not assume a stalled save committed or update the database directly. No backend migration is required.

**27 October 2026: issue #129 setup.** Reviewed runtime `7a4d5ef` and migrations through 0051 are installed in owner-approved local DEV. Preserve the full deployment override chain documented in the [installation record](../implementation/issue-129-llm-routing.md) on restarts, including the final-install image override. In Provider Administration, configure each LLM row independently, then choose the active provider and its allowlisted model. Save settings and credentials through the existing staged workflow; credentials remain a separate durability boundary. Environment-only credentials remain non-editable (`OPENAI_API_KEY` / `ANTHROPIC_API_KEY`). Selection, enablement, a saved key and informational budget do not authorize paid execution. Incompatible existing programme/model pins stop; obtain a fresh approved tariff/programme rather than editing a historical ledger. No restart is needed for the per-attempt selection gate. Standalone Anthropic CLI callers must supply both explicit tariff kwargs or `PIB_INPUT_TOKEN_PRICE_USD` / `PIB_OUTPUT_TOKEN_PRICE_USD` (USD per token, finite and covering the model reference rates); this grants no financial authority. An inherited owning pin cannot be replaced. [Contract and failure behavior](../contracts/llm-provider-selection-v0.1.md).

**26 October 2026: subsequent publication-recovery candidate.** See the
[Composer rights recovery report](../quality/reports/composer-publication-recovery-20261026.md)
for unpaid deterministic commands and the exact tested source. DEV runtime now runs
`09003c0` by owner deployment authorization; web source is unchanged. Follow the
[current deployment override chain](../quality/reports/composer-publication-deployment-20261026.md)
for operator restarts. Live browser acceptance remains separate; do not rerun
research automatically.

**26 October 2026: resilience verification.** See the
[resilience closure report](../quality/reports/e2e-resilience-closure-20261026.md) for
focused tests, isolated TEST requirements, exact installed DEV revision and the
owner manual guide. Preserve the reviewed deployment override on operator restart;
the original launcher configuration is retained for rollback. Existing source
expiry rules still apply. Deterministic fixtures grant no live execution authority;
owner browser and semantic acceptance remain pending.

**24 October 2026: Epic #117 continuation.** Migrations 0048-0049 extend the same
Admin controls to nine default-OFF switches. Use the existing Save capabilities /
Refresh saved capabilities actions; changes need no application restart and grant
no spending authority. Admin personalization ON still requires user consent and
existing funded privacy/model configuration. Feedback adaptation OFF preserves
submission and history; ON does not drain old feedback. Experimental Attention
meaning v0.1 remains unavailable. This work was tested only on disposable resources;
the owner DEV installation was not upgraded or modified.
[Exact verification and restrictions](../implementation/epic117-remaining-admin-controls.md).

**24 October 2026: Epic #117 feature-branch note.** New migrations 0045?0047 add
installation capability settings, audit/privileges and recurring admission fences.
The initial five switches default OFF; the continuation above adds four. Existing Provider Administration contains separate
Save capabilities / Refresh saved capabilities actions; changing availability
never funds an operation or calls a provider. This local candidate has focused
unpaid browser acceptance, without real IAM/provider or Dapr acceptance. Public-source
permissions reach bounded acquisition and durable-content fences. Use only disposable test
resources for its local verification. [Details](../implementation/epic117-admin-capability-controls.md).

**23 October 2026: launcher personalization setup.** For the checkout-owned `dev.py`
installation, use the [new knowledge setup commands](../development/developer-quickstart.md#personalization-setup-no-paid-calls).
Legacy `scripts/local-dev.ps1` commands below target the separate owner stack.
Consent setup makes no model calls; live learning still needs existing financial,
IAM and privacy authority.

**Main baseline, 26 October 2026:** `main` is the authoritative development baseline
for new checkouts and feature PRs; `sj-integrated` is historical. The capstone
stabilization candidate is not merged or live accepted. Follow the
[current quickstart](../development/developer-quickstart.md) for branch selection
and default local setup; the dated entries below retain their historical context.

**23 October 2026: premerge local developer corrections.** Follow the feature-branch
revision pinned in the [quickstart](../development/developer-quickstart.md), including
Linux UID/GID 10001 preparation for approved live accounting. Use the
[isolated owner acceptance procedure](../implementation/local-developer-experience-review-corrections-v0.1.md)
for this candidate; existing owner DEV is outside its scope.

**23 October 2026: ordinary local development no longer requires AWS SSO.**
Use the [cross-platform quickstart](../development/developer-quickstart.md):
`python dev.py up` starts synthetic Admin/User login and simulated providers.
The AWS/OTP requirements below apply to optional real Platform DEV execution and
the existing owner/operator stack. Existing deployment setup is preserved.

**21 October 2026: Provider Administration privilege correction.** Additive migration
0043 and final bootstrap restrictions protect configuration identity, immutable
audit and read-only prototype receipts. [Correction and actual-role evidence](../implementation/provider-administration-privilege-correction-v0.1.md).

**21 October 2026: Provider Administration setup.** Follow the
[Windows/Docker operator guide](../development/provider-administration-local-dev.md).
An existing Platform ADMIN configures providers in the React application; keys
remain deployment environment bootstrap. A provider key is unnecessary for initial
Admin startup. **Budget — not yet enforced**; retain existing financial authorizations.
Old environment model selection instructions below describe historical execution
plans, not the normal application's current provider configuration authority.

**21 October 2026: optional Source Directory integration v0.2.**
The feature defaults off. For an explicitly approved experiment, set
`PIB_CURATED_SOURCE_DIRECTORY_ENABLED=true` alongside the reviewed path/digest below;
unset it or set it to `false` for the baseline. This grants no paid execution.
New admissions retain the chosen mode. Disabled configuration is not read. Optional
lookup failures are diagnosed without blocking research; prior admitted metadata
stays pinned advisory context. New/changed invalid bytes are never admitted. Strict
rights, IAM, privacy, accounting and evidence-integrity enforcement remain in force.
[Current behavior](../architecture/curated-source-directory-v0.2.md) and
[engineering evidence](../implementation/curated-source-directory-v0.2-report.md).
The following v0.1 path/digest instructions still identify the unchanged data file.

**20 October 2026: optional Curated Source Directory v0.1.**
Generic and specialized Research work normally without a directory. To opt into
reviewed metadata, set `PIB_CURATED_SOURCE_DIRECTORY_PATH` to the reviewed JSON and
`PIB_CURATED_SOURCE_DIRECTORY_SHA256` to its `Get-FileHash -Algorithm SHA256` value
converted to lowercase; restart through existing authorized development setup.
The supplied file is `config/source-directory/curated-sources-v0.1.json`.
Changing bytes requires separately reviewing versions and updating the digest.
Do not set these variables to acquire sources: all candidates remain
REVIEW_REQUIRED/CURATED_NOT_ENABLED, with NDTV's additional hold preserved.
Existing DEV IAM, operating approval, live Source Rights and Runtime controls are
still required; no paid execution or ingestion is authorized by setup.
[Configuration/lifecycle contract](../architecture/curated-source-directory-v0.1.md)
and [local verification](../implementation/curated-source-directory-v0.1-report.md).

# PIB full-stack local developer setup (Windows DEV)

**20 October 2026: integrated RES module engineering increment.** Research v0.14
combines the six-provider offline portfolio with dynamic trusted AI/ML and Cricket
skills from the shared PII specialization registry v0.2, exact run-version
attribution, lifecycle/revocation controls and contradiction
investigation under unchanged independent sufficiency/publication gates.
[Engineering coverage and verification](../implementation/cluster7-res-module-engineering-v0.1.md); [RES Architecture v0.1](../architecture/research-module-v0.1.md).
Owner functional acceptance remains pending; workbook statuses are unchanged,
including RES-05 Complete and its owner-deferred browser verification. No live
provider enablement or paid execution is granted. Earlier dated entries are historical.

**20 October 2026 â€” RES-05 OWNER ACCEPTED: Complete for development scope.** [Closure, accepted evidence and limits](../quality/reports/res05-owner-accepted-closure.md). Browser verification is **DEFERRED BY OWNER**, never PASS. Independent sufficiency evaluation and publication authority are unchanged. Earlier Partial/BLOCKED/PENDING entries below are historical campaign results; Cluster 6 / Issue #107 admission remains separate. RES-02/RES-08 acceptance is not granted by this closure.

**Accelerated portfolio TEST:** [engineering report](../implementation/cluster7-portfolio-engineering-v0.2.md)
records Python3.11, offline adapter/unit, isolated PostgreSQL and Dapr commands.
Use explicit MockTransport/tariff/grants in TEST composition; no new vendor key,
DEV mode, dependency or migration is required. Do not set real provider credentials
or reuse approved study ledgers for these fixtures. The existing TEST Compose
control-plane template is reused with its own network, volumes and loopback ports.

**Cluster 7 discovery/reuse candidate:** [contract](../contracts/research-discovery-reuse-v0.1.md)
and [local verification](../implementation/cluster7-increment2-report-v0.1.md).
Use Python 3.11 (`.venv-ci/Scripts/python.exe` in the recorded Windows environment).
The registry simulation is constructed only in TEST code; no new credential,
subscription, DEV mode, environment variable or migration is required. Do not
interpret catalog entries or Atlas documentation as paid execution approval.

RES-05 development uses research v0.8 with `evidence-sufficiency=v0.1`; pending old
executions must not silently resume under new versions. Run the focused sufficiency
tests in [the implementation evidence](../quality/reports/res05-functional-implementation.md).
Real model/provider execution still needs separate budget approval. Standalone
PostgreSQL/Dapr pytest must have sole worker ownership of its isolated TEST runtime.
Fresh/upgrade migration witnesses also require `PIB_TEST_POSTGRES_CONTAINER`
to identify the disposable TEST cluster. The standard runtime-test startup script
labels that container; owner DEV/Compose clusters are rejected. See the
[CI execution policy](../development/ci-execution-policy.md) for the explicit
INTEGRATION environment. Child migration databases and diagnostic attempts remain retained.
[The RES-05 component study](../quality/reports/res05-semantic-evaluation.md) uses
the existing budget/model ports and controlled Development sources. Its private
allowance and retained failures must not be reset or reused as new authorization.

Cluster6 stopped-study handling: [terminal v0.3 accounting and actual controlled result](../implementation/cluster6-terminal-accounting-and-acceptance-v0.1.md). Explicit owner disposition requires fresh authority-read terminal proof, sole writer lease and original ledger archive; do not restart a stopped study or reuse stale task-policy bindings. Full browser reload clears the existing memory-only login.

**Task Privacy v0.2:** see [the policy contract](../contracts/task-privacy-v0.2.md). Use current code/configuration; prior in-flight Task Privacy version bindings are not silently upgraded. Offline fixtures do not establish model calibration. Historical stopped ledgers must not be reset, renewed or edited to try this policy; real-model execution requires separate applicable authorization and financial readiness.

**Cluster6 offline correction:** [typed privacy report](../implementation/cluster6-typed-privacy-readiness-v0.1.md). Use disposable TEST PostgreSQL with existing migrations through0040 for its integration tests. No new setup permission, migration, provider allowance or real DEV change is introduced. The retained paid-study ledger is BLOCKED; do not clear, rebind or rerun it. Historical budget proposals below do not authorize dispatch.

Cluster 6 bounded-study preparation: [new prerequisites, exact limits and stages](../implementation/cluster6-bounded-acceptance-proposal-v0.3.md).
The former $4,000 allocation was never approved. Do not install/run the new $45
proposal until separately approved. Bounded composition requires one shared funded
model/privacy, exact default OpenAI endpoint, single attempts and suitable existing
owner history; it never clears knowledge/history or infers financial authority.

**19 October: Cluster 6 integrated candidate.** Apply migrations through 0039. Conversation endpoints/UI exist; semantic/child execution requires new explicit financial binding, real DEV IAM, current source rights and existing independent privacy/restore policy. No historical C5 allocation is available. [Setup, unpaid browser reproduction and acceptance limits](../implementation/cluster6-engineering-report-v0.2.md#f-local-demonstration-and-setup).

Earlier dated entries below are historical.

**19 October: Cluster 5 minimum closure verification.** The owner resumed
bounded unpaid corrections; earlier pause notices below describe historical state.
Use fresh disposable TEST PostgreSQL/Dapr resources and the current CI policy;
never reuse DEV or the retained failed Cluster 5 databases. Optional pooling remains
opt-in. Real-model demonstration requires real DEV IAM and a separately approved
inclusive model ceiling; hosted CI requires its own spending approval.
[Current scope and evidence](../implementation/cluster5-engineering-integration-continuation-v0.1.md).

Earlier checkpoints below retain their original scope and dates.

**17 October 2026 research-author version update:** new research uses agent/prompt
v0.6 missing-information guidance; decision schema, independent research review and
final-fidelity contracts are unchanged. Normal Runtime exact-version checks prevent
unfinished v0.5 work silently resuming with v0.6 instructions. Keep historical records
and source snapshots; do not rewrite run envelopes or use replay/ledger resets as an
upgrade shortcut. The prepared missing-information study defaults to no dispatch and
requires separately renewed paid authorization bound to its reviewed freeze.
[Current study amendment](../implementation/cluster5-missing-information-study-plan-v0.2.md).

**Cluster 5 feature branch: opt-in implementation; semantic execution stopped.**
Apply append-only migrations through 0035 on a disposable development database.
Version 0035 restores intended purge ACLs on databases that already recorded the
earlier schema; never edit migration history or manually replay 0033 as a repair.
Original failed databases remain preserved evidence, not normal serving databases.
The existing local policy module now provides separate task-purpose feedback/context
screening and durable-learning minimization; missing task policy fails closed.
`PIB_LOCAL_FEEDBACK_CONFIG` selects a trusted private JSON file matching
`pib.bootstrap.feedback_execution.FeedbackConfiguration` (owner, approval reference,
maximum events, inclusive ceiling and separate interpretation/learning ResourceLimits).
Both semantic stages require at least two model calls for independent review. The
ceiling reserves every possible bounded learning effect; configuration is not consent
or IAM authority. Local learning/reflection uses the explicitly configured learning
limits so feedback-derived refinement retains its independent critic.

Normal C5 feedback or research-only personalization requires
`PIB_LOCAL_ACCEPTANCE_LEDGER`: an existing approved, persistent, single-attempt
allowance shared by semantic execution and the exact model-backed privacy/sanitizer
instance. Startup validates approval, ceiling, tariffs and settled exposure; it
does not initialize, refill or release a ledger. Normal personalized research
currently requires `discovery_mode: DISABLED`; paid discovery is unavailable until
search and model costs share aggregate accounting. Do not bypass this refusal.
The reused policy cache is process-local: an identical settled policy request after
restart fails closed without charging again. Arbitrary restart continuation is not
established; never reset the ledger to work around it.

Research continues using `PIB_RESEARCH_CONFIGURATION`; only a separately approved
programme with `personalization_approval_ref` enables research advisory consumption.
Do not add `communication_meaning_version` to work around Cluster 4 quarantine.
Use the existing own-account IAM, restore reconciliation and persistent acceptance
ledger for any real execution. Never copy sessions or reuse Cluster 4 funding.

The original stopped Development campaign and its failed expectation remain intact.
The separately reviewed recovery v0.2 uses the same original financial ledger and
new immutable operation/artifact identities. Its first 20 controls matched, then a
distinct research-review sufficiency/causality mismatch stopped execution. No automatic
resume, second-cycle reuse for this distinct class or Gate D dispatch is authorized.
[Recovery audit](../implementation/cluster5-recovery-result-independent-audit-v0.1.md),
[living matrix](../implementation/cluster5-traceability-v0.1.md).
Hosted CI/push/PR/deployment remain separately gated. A Windows fresh checkout in a
long local path requires repository-local `git config core.longpaths true`; retain
any initial checkout failure and recover only the disposable clone's checkout.

Earlier checkpoints follow.
For Issue #91's isolated synthetic TEST workflow, use the separate
[TEST operator guide](../performance/local-test-methodology-v0.1.md). It creates
its own PostgreSQL, Dapr control plane, worker and storage without DEV credentials.
The older `test-local-dev.ps1` helper shares DEV infrastructure and is not evidence
of this isolation boundary. The normal DEV setup below remains unchanged.

**Cluster 4 engineering integration candidate: semantic v0.1 execution is unavailable.**
Legacy approved programmes omit `communication_meaning_version` and retain their
existing execution path. A retained semantic v0.1 programme remains parseable and
its otherwise-authorized history remains readable, but new starts and Runtime resumes
fail existing unavailable admission errors before models or publication. Do not remove
that fence, silently fall back to legacy publication, or redispatch frozen studies.
Historical reference admission and prompt attribution need separately reviewed fixes.
No new model evaluation is required for this engineering integration. Opening the
ready PR requires the existing separate CI-cost approval; no push/PR/merge has occurred.
[Operational and review record](../implementation/cluster4-engineering-integration-v0.1.md).

Earlier checkpoints follow.

**17 October current execution stop:** do not redispatch the frozen functional study.
The pilot and matched baseline A published, but baseline B failed the authoritative
feedback/personal-narrative reference distinction despite independent ACCEPT. Original
launches, receipts and ledgers are retained. No failed identity may be reset or
uncertain reserve released. Further semantic execution needs resolution of the
documented authority-reference miss and a new versioned admission, not another
automatic retry. [Evidence](../implementation/cluster4-readiness-v0.1.md).

Earlier checkpoints follow.

**17 October semantic functional continuation:** enable the corrected path only with
`ResearchProgram.communication_meaning_version="v0.1"` under an approved programme.
Apply forward migration 0031; retain historical SQL. The frozen local Development
runner uses the existing real DEV IAM, private own-account connection configuration,
operator lock and Windows-compatible async entry point. Its pilot published; matched
execution remains gated by actual pilot evidence. Financial continuation retains
the uncertain USD0.292604 and the cumulative USD10 ceiling. Do not redispatch
completed/failed operation identities or activate the budget amendment twice.
See [current evidence](../implementation/cluster4-readiness-v0.1.md).

Earlier checkpoints follow.

Latest gate: evaluator ownership fixtures were corrected and independently reviewed,
then Attention falsely accepted suppression of a protected finding. The deterministic
guard rejected it. Semantic execution is stopped; do not resume a pilot, replace
expectations or bypass the guard. The original financial reservation remains intact.

The blocked-obligation clarification is locally verified but not application-enabled.
The original unsettled reservation is retained. An explicit owner amendment permits
bounded new operations through `LocalBudgetContinuation`, binding the exact opening
ledger prefix and retaining all exposure under the same USD10 ceiling. It does not
settle the charge, permit duplicate operations or tolerate a new uncertain charge.
The corrected challenge returned REVISE and the semantic stop is active. Do not edit
budget status, release reservations, bypass either stop or install a new programme
to continue. The amendment is not a general developer spending permission.
See [current evidence](../implementation/cluster4-readiness-v0.1.md).

Reviewed Communication Meaning is a frozen Cluster 4 boundary candidate, not an
enabled programme option. Calibration stopped before application/SQL integration.
Do not bypass version guards or treat remaining budget as redispatch approval.
See [current evidence](../implementation/cluster4-readiness-v0.1.md). Refresh DEV SSO
only through your own approved account; never copy caches or credentials.

**Cluster 4 candidate:** follow the
[decision record](../architecture/cluster4-attention-intelligence-v0.1.md) and
[capability QA standard](../development/capability-development-qa-standard.md).
Use Python 3.11 and disposable local databases. Migration 0027 preserves existing
history and extends the existing privileged lifecycle for private attention artifacts.
An existing programme cannot be edited to add attention: install a separately approved
immutable programme with `attention_approval_ref` and `brief_composition_approval_ref`.
The optional knowledge capability supplies authorized advisory context; absence permits
nonpersonalized operation. The existing lifespan sweep performs unpaid commitment
maintenance; semantic reconsideration uses admitted research/Runtime work, without
a new scheduler or automatic paid refresh. Focused fixtures:
`powershell -File scripts/test-local-dev.ps1 -Attention -TestDatabase pii_attention_tests`.
This runs synthetic models/IAM only; it does not establish DEV or semantic acceptance.

For the commitment authority regression, run
`python -m pytest tests/unit/test_attention_commitment_authority.py tests/unit/test_capability_research_admission.py`.
The tests check new admission and legacy replay routing, provider schema projection,
and rejection of unauthorized actions. The isolated PostgreSQL regression in
`tests/integration/test_attention_commitment_replay.py` verifies that reconsidered
commitments remain open until publication. [Schema versions and provider acceptance status](../contracts/attention-obligation-semantics-v0.1.md#model-facing-commitment-authority-19-november-2026).

**Relationship-aware continuity admission (16 October):** new admissions retrieve
relevant retained relationships and Event history under normal IAM/rights even when optional
agent retrieval is skipped. A remains successful retained evidence; B-only readiness and
explicit token planning are described in the [contract](../contracts/world-no-update-semantics-v0.1.md#relationship-aware-admission-and-b-only-readiness-16-october-2026).
Independent review and no-update semantics remain unchanged; no owner acceptance is implied.

**Reconciliation follow-up:** new World admissions use synthesis v0.3 and
revision policy v0.1; no new migration or service is required. Use the focused
reconciliation tests in the [policy](../contracts/world-no-update-semantics-v0.1.md#bounded-researcher-correction-16-october-2026).
Do not reuse the historical first-material study latch for a future explicitly
authorized bounded correction; preserve all original evidence and reservations.
No paid call, hosted CI or broad regression is needed for this unpaid correction.

**No-update clarification:** new World admissions pin review policy v0.7 and use
append-only migration 0026, with the unchanged v0.6 output fields. Historical pins
remain versioned. The [focused unpaid assessment](../implementation/cluster3-no-update-assessment-2026-10-16.md)
requires no paid calls, hosted CI or broad rerun.

**16 October 2026 - continuity contract correction:** new World-enabled programs
pin review v0.6 and require append-only migration 0025. Apply it only to an explicitly
owned disposable evaluation/test database for this correction. Use the focused
commands in the [verification report](../implementation/cluster3-signal-continuity-correction-2026-10-16.md);
no broad rerun, hosted CI or paid dispatch is required or authorized. Preserve old
review pins, original evidence and unsettled reservations. The prepared one-case
continuation requires fresh owner scope/budget and current IAM/rights checks before
execution. Earlier candidate notes below are historical.

Final Cluster 3 continuation also stopped on provider output truncation. The
new World synthesis wire version has unpaid verification only; do not reuse an
old programme/version or reset an unsettled operation to probe it. Further paid
execution requires explicit continuation authorization and accounting resolution.

Cluster 3 is an implementation candidate with a documented semantic acceptance
blocker. Use Python 3.11 and
`python scripts/verify.py fast`; `python -m pib.evaluation.world inspect` admits only
the synthetic Development corpus and never calls a provider. Run storage/Runtime
verification with the existing `scripts/test-local-dev.ps1 -FullRuntime` helper and
an independently named disposable test database. Apply migration 0022 only in that
authorized disposable environment during development. Existing DEV/personal data
must remain untouched. A new approved ResearchProgram must explicitly carry
`world_knowledge_approval_ref` before live knowledge-aware execution can be enabled;
that reference alone does not grant a budget, provider acceptance or IAM permission.
See the [contract](../contracts/world-knowledge-v0.1.md) and
[bounded evaluation plan](../implementation/cluster3-paid-evaluation-proposal-v0.1.md)
and [actual delivery/testing results](../implementation/cluster3-delivery-report-v0.1.md).
Paid testing stopped after a material reconciliation objection; neither the existing
budget nor schema acceptance constitutes functional acceptance or permission to resume
the affected test. The local inspector and synthetic fixtures remain unpaid.

Cluster 1's [local closure report](../implementation/cluster1-closure-report-v0.1.md)
distinguishes unpaid synthetic HTTP/PG/Dapr tests from populated real DEV IAM
acceptance. Fidelity v0.3 needs separate model verification approval; do not reuse
the historical evaluation journal or install composition approval into an existing
immutable research programme. The normal IAM/setup requirements below still apply.

**Engineering baseline:** merged PR #73. **Status:** source installation, builds and unpaid fixtures verified in a same-machine fresh clone; independent IAM/fresh-machine startup remains unverified. This guide is the new entrypoint; technical details remain in [existing local Docker guide](../development/local-docker-dev.md) and [AWS DEV access](../development/aws-dev-access.md).

## Source verification and real DEV prerequisites

Windows PowerShell 5.1+, Docker Desktop with Linux containers and Compose v2, AWS CLI v2, Git, Python 3.11 and Node.js 24 LTS/npm (matching CI). Python 3.11 is the sole supported version; upgrades require separate approval. Each person needs independently approved IAM Identity Center access and a personal model/provider credential source. Platform DEV IAM grants, provider spend and research rights must be provisioned by an authorized administrator. Never copy the original developer's `.aws`, `local-dev-private`, browser sessions, user data, evidence exports or budget ledgers.

## Clone and install (no provider calls)

Use the explicit `main` branch below for the current capstone baseline. Historical
feature-branch recipes elsewhere are retained as dated evidence.

```powershell
git clone --branch main https://github.com/suyog19/personalized-information-brief.git
cd personalized-information-brief
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools
python -m pip install -e '.[dev,openai,runtime,iam,evaluation]'
cd web
npm ci
cd ..
```

`npm ci` expects the committed lockfile. Keep Python dependencies in the venv. Build uses the repository Dockerfile and pinned base dependencies. `requirements-runtime.lock` pins Linux amd64/Python 3.11 wheel hashes for Docker; do not install that lock into a Windows venv. Rebuild older local images before running integration tests; do not replace a running DEV application during verification.

## Unpaid source verification

```powershell
python scripts/verify.py fast
```

These commands do not intentionally request paid model/source work. Integration/browser suites have additional environment and test-fixture prerequisites; see the [profiles](../development/ci-execution-policy.md) and [verification checklist](verification.md).

## Authorized DEV startup

Configure your **own** `platform-dev-sso` and `pii-dev-workload` AWS CLI profiles per the [DEV guide](../development/aws-dev-access.md). Ask the access administrator for assignments rather than copying a pre-existing user's profile/cache. The existing PowerShell launcher requires a verified workload role. Root `python dev.py up` defaults to synthetic identity without AWS. Initial Provider Administration startup needs no provider API key. For separately authorized paid execution, inject the required provider key from your approved source in the calling process without echoing it or saving it in shell history. Enablement/model selection come from PostgreSQL; the stored Admin budget is not yet enforced.

```powershell
aws sso login --profile platform-dev-sso
aws sts get-caller-identity --profile pii-dev-workload
.\scripts\local-dev.ps1 build
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 status
Invoke-RestMethod http://127.0.0.1:8123/healthz
```

The launcher builds images, starts PostgreSQL and applies pending SQL migrations through the `migrate` service before Dapr/Runtime readiness. Docker uses named volumes; do not manually reinitialize an existing database. The app API binds to 127.0.0.1:8123 by default.

Start the UI in a second terminal:

```powershell
cd web
npm run dev
```

Open http://127.0.0.1:5173. Sign in through the normal platform DEV OTP flow; login and resource access require permitted DEV identity and ownership. Saved needs, accepted intent, research and owner Workbench access have **different** rights and may require explicit enablement.

## Unpaid versus live research

- **Unpaid:** local Python/Vitest, synthetic fixture tests, health, Compose validation and isolated runtime tests using test data.
- **Authorized live development:** normal login and model/source operations may incur charges and store evidence. Require approved IAM and provider credentials.
- **Controlled semantic evaluation:** Development/Validation/Holdout policy and explicit budget approval; do not run `scripts/research-live-study.ps1 -Dispatch` casually.

Research setup and usage require each developer's own approved `PIB_RESEARCH_CONFIGURATION`, private local ledger and source rights. `install-research`, `release-research-uat` and `research-preflight` are operator actions, not routine fresh-clone instructions.

## Debug, restart, shutdown

```powershell
.\scripts\local-dev.ps1 logs -Service pii-runtime
.\scripts\local-dev.ps1 logs -Service pii-runtime-dapr
.\scripts\local-dev.ps1 logs -Service migrate
.\scripts\local-dev.ps1 knowledge-preflight
.\scripts\local-dev.ps1 down
```

`down` preserves named Docker volumes and research state. Refresh expired SSO then `restart-app` to inject fresh temporary workload credentials; check active runs/uncertain provider charges before any attempted replay. **Do not use `reset`** unless explicit disposal of *all local project data* is approved; the script removes named data/config volumes. Never publish full Compose configuration, container environment, bearer tokens or trace dumps.

## Troubleshooting

- Docker unavailable: start Docker Desktop / Linux containers.
- IAM identity rejected: check your approved assignment and correct `pii-dev-workload` role, refresh SSO; do not bypass authorization.
- HTTP 503: inspect IAM and Runtime logs; temporary availability errors are not session invalidation.
- Migrations: inspect `migrate` logs; no manual schema surgery.
- Dapr readiness: inspect sidecar, placement and scheduler; retain persistent volumes.
- UI blank/port conflict: check Vite startup and frontend API configuration; backend port uses `PIB_HTTP_PORT` override.
- Paid operation uncertainty: preserve run IDs/ledger and escalate; no blind retry.

## What has been verified

### Cluster 1 candidate testing

The candidate branches originate from `sj-integrated`. Do not apply the lifecycle
change to a shared deployment before its independent review. No existing private
configuration or research budget has been changed by implementation.

Unpaid deterministic tests:

```powershell
python -m pytest tests/unit -q
.\scripts\test-local-dev.ps1 -FinalBriefing -TestDatabase pii_cluster1_tests
cd web
npm test
npm run build
npm run test:browser -- briefs.spec.ts research.spec.ts workbench.spec.ts
```

The integration helper requires the existing local test images/network and an
isolated test database, not production data. Browser suites use synthetic boundary
fixtures; they do not establish real IAM or model quality.

After review/merge and a separate explicitly approved model budget, install a new
immutable research programme with `brief_composition_approval_ref` referring to
that authorization. Use a distinct programme ID and approved cost/token/call
ceilings; reserve capacity for up to four extra model calls per research result.
Never retrofit/replenish an old programme or release its protected UAT reserve.
Existing programmes without the field retain their original behavior/fingerprint.
The configured exact source grants must remain valid for historical reads.

For normal DEV owner testing, use the startup/login instructions above. Open a
saved information need, run authorized research and inspect Your briefs, Latest
brief, Previous briefs, Sources and unanswered questions. Bookmark a selected
brief, refresh, sign in again and confirm access; authentication deliberately
stores no durable browser bearer token. Create a separately authorized subsequent
run to verify chronology. Edit the need and verify the original-version label;
remove it and verify all brief URLs are inaccessible. The existing owner Workbench
shows composition/fidelity in Evaluation and historical final snapshots in Final
result. Do not execute these paid research/model actions under this task's $0
authorization. Provider wire-schema acceptance and owner UAT remain separate gates.

The merged PR reports local integration and browser coverage and hosted checks. **This document has not been verified on five clean machines.** See [verification](verification.md) for the remaining independent onboarding acceptance checks.

## Cluster 2 recurring monitoring candidate

Windows installs the pinned `tzdata` data package for Python's standard-library
`zoneinfo` fallback. Linux uses the existing pinned runtime image's system data.
This supplies IANA timezone rules without another scheduling library. Keep Windows
checkout paths short: a clean checkout at `C:/Users/ADMIN/repositories/pib-c2`
succeeds; adding the longer `.git/cluster2-clean-checkout` prefix exceeded Windows
path limits for existing atlas evidence filenames. No historical filenames were changed.

Apply append-only migration `0020_recurring_fulfilment.sql` through the existing
local migration/setup process. No historic migration or DEV dataset is rewritten.
The local lifecycle correction adds `0021_accepted_fulfilment_plans.sql`. Apply it
with the matching application only after review, with paid work stopped. Legacy
active schedules become blocked pending explicit reassessment; paused needs stay
paused. Do not reconstruct purged plans, extend old monitoring windows, or resume
the interrupted real-IAM demonstration without owner approval. New accepted plan
controls contain no source/model prose and survive normal planning-history purge.
Local readiness must compare the database registry with the migrations packaged
in the running image. An older diagnostic capped at version 19 rejects the valid
Cluster 2 schema after migration 20. The focused local correction and owner-review
limits are recorded in the [acceptance preparation report](../implementation/cluster2-owner-acceptance-preparation-2026-10-15.md).
The existing Runtime API lifespan starts the monitoring reconciler; keeping the
application running is required for automatic execution. Browser presence is not.
Downtime produces recorded missed occurrences and latest-only recovery.

Existing research programmes stay recurrence-disabled. Only after an explicit
budget/scope approval, use a new governed programme identity containing
`recurring_approval_ref` and `brief_composition_approval_ref`, exact model/tariff
prices, current source/discovery rights, expiry and per-run/aggregate limits.
Adding fields to an existing approved programme changes its fingerprint and is
rejected. Do not borrow a previous allowance, release reserves or enable paid
execution merely to test the UI. No Cluster 2 live allowance exists yet.

The current implementation supports hourly-or-longer elapsed intervals and
explicit-timezone daily/weekly calendars. Missing/unsupported cadence, monitoring
end conditions or operating permissions remain visible as blocked/unsupported.
Pause, finish and resume are available on the saved item. The Workbench's
Monitoring view shows plans, versions, occurrence decisions, associated research,
historical refs and accounting. Use the existing Inbox for final briefs.

Unpaid local verification uses Python 3.11 FAST, disposable PostgreSQL/Dapr
INTEGRATION and browser fixtures. Never point tests at the running DEV database
or inherit provider credentials. See [the contract](../contracts/recurring-fulfilment-v0.1.md).


PostgreSQL application pooling is opt-in and disabled by default. The ASGI lifespan
owns one bounded Psycopg async pool per `Database` and persistent event loop; Dapr
activity loops continue opening one connection per transaction. No Dapr state-store,
telemetry, schema, authorization or reconciliation policy changes are involved.
Configuration, resource limits, shutdown and rollback are documented in
[the implementation report](../../docs/performance/postgres-pooling-implementation-2026-10-18.md).

## Optional eight-user synthetic TEST profile

Use the [Issue #99 cohort recipe](../quality/eight-user-cohort-v1.md) for the bounded
`cohort-v1` profile. It composes existing product consent and research capabilities
with TEST-only policies and controlled source fixtures on owned PostgreSQL/Dapr.
No email, OTP, real IAM, provider key or existing DEV data is used. The default
boundary profile and the historical two-user pilot remain separate.

Before an authorized model journey, follow [model capacity and financial preflight](../architecture/model-output-capacity-v0.1.md). Configure matching opt-in Runtime/financial profiles only in fresh authorized records; never reinterpret stopped ledgers. Preflight requires no provider calls.

`PIB_MODEL_LOCK_TIMEOUT_SECONDS` bounds funded-model lock acquisition (default 300 seconds; finite positive overrides). A timeout is non-retryable and dispatches no provider call; it never releases another holder or changes financial authority.

## RES module specialization configuration (unpaid development)

Run the consolidated Python/frontend commands in the engineering report and use
the existing isolated TEST lifecycle for PostgreSQL/Dapr. Never point these fixtures
at DEV. New provider adapters still require explicit MockTransport and synthetic
grants/tariffs; ordinary DEV continues its existing Exa/DISABLED modes.

The responsibility-neutral registry/lifecycle lives in `pib.specialization`.
Research is the only integrated consumer; the adapter supplies scope
`understand-world` / `investigation`. Each skill also declares domain, task scope
and governance status. Other consumers must explicitly request their own scope;
they have contract-test coverage only. V0.1 control files are not silently migrated.

The trusted ResearchProgram's `specialization_skill_ids` grants the allowed IDs
(`ai-ml-research`, `cricket-news`); an empty tuple keeps generic research. This field
is platform configuration, not a client/model permission. A catalogue registration
needs exact version/digest, provenance, approval and independent evaluation references.
ResearchExecution accepts an injected trusted SpecializationCatalog; default built-ins
are development instruction definitions and never authorize paid dispatch.

For restart-persistent lifecycle changes, an authorized platform operator initializes
`default_specialization_catalog(control_path=Path(...), initialize_controls=True)`
once at an owned local path, then loads that same path without initialization on
every worker restart. Register all approved retained versions before configuring a
custom catalog. The file contains lifecycle references only; it cannot load instructions
or executable plugins. Keep it outside Git. One authorized writer serializes changes;
readers reload at every eligibility/revalidation boundary. Missing/corrupt configured
state fails closed. Without a configured path controls are process-local. No HTTP
administration surface, distributed multiwriter support or new IAM permission is added.

Use platform methods `activate`, `deactivate`, `deprecate` and `rollback`; the model
can only select eligible exact references in the ordinary research decision. New
versions affect new runs; existing pins remain exact until explicitly disabled or
deprecated. A deployment must retain approved older definitions for existing pins.
Changing active content or grants is never permission to resume an older financial
campaign or bypass runtime version compatibility.

## Optional specialization development

Specialization v0.3 is explicitly injected at trusted composition through
`pib.bootstrap.specialization.SpecializationPolicy(catalog, granted_skill_ids,
approval_ref)`. Do not enable real models, providers or IAM accounts to test it.
The default remains generic, including topics absent from the catalog. Use Python
3.11 and `tests/unit/test_specialization_consumption.py`,
`test_semantic_consumer_specialization.py`, `test_specialization_bootstrap.py` and
`test_specialization_domains.py` for unpaid controls. Real PostgreSQL/Dapr scenarios
use the repository's isolated TEST lifecycle, synthetic owners, scripted models and
fixture sources; deployment credentials, credits, DEV volumes and historical ledgers
are not test substitutes. See the v0.3 engineering report for reproducible commands.

For guarded Research authorization failures, preserve the original operation and
financial reservation. A missing response is not proof of zero cost. The local
[IAM/model receipt correction](../implementation/iam-model-receipt-integrity-v0.1.json)
adds safe correlation diagnostics and known-fee retention; it does not reconcile
historical unknown charges or authorize paid retries.

For an explicitly approved controlled RES browser witness, the TEST-only
`python -m tests.res_browser_local_server` adapter exposes the existing specialized
Cricket/sequential-provider fixtures through the existing frontend/authentication
surface and RuntimeAPI lifecycle. It requires `PIB_TEST_DAPR=1`, an isolated TEST
`PIB_TEST_POSTGRES_DSN`, the usual TEST Dapr settings and built `web/dist`;
`PIB_TEST_BROWSER_PORT` selects its container port. Use a loopback-only TEST gateway
and private execution network; never pass real model/provider credentials or DEV
state. All model/provider/source/identity behavior is simulated. See the
[approved journey](../implementation/cluster7-res-browser-acceptance-proposal-v0.1.md)
and [actual browser witness](../quality/reports/cluster7-res-controlled-browser-v0.1.md)
for exact scope, original source hashes, evidence, failures and unverified behavior.
This adapter does not grant execution authority or replace owner acceptance.

## Optional encrypted provider credentials (pending deployment approval)

Follow [provider credential setup, backup and recovery](../development/provider-credentials-local-dev.md) only after owner-approved deployment. The opt-in launcher flag is `-ProviderCredentials`; it mounts independent encrypted-data and read-only key volumes. The compatibility default remains environment credentials. Never import environment keys automatically, reset existing DEV volumes, or make provider calls to validate a credential.

Encrypted credential CLI/readiness checks must run in the approved Linux container
with the existing store/key mounts; never export saved keys to host Python.
Use `-ProviderCredentials` for the infrastructure verifier as well as the launcher.
See [terminal access and metadata-only diagnostics](../development/provider-credentials-local-dev.md#bootstrap-diagnostics-and-terminal-cli-access).
Research acquisition feedback requires no new configuration or dependency. New
admissions pin the opt-in contract; historical executions retain their versions.
The v0.2 projection withholds legacy menus without source authority and caps
optional feedback across history. Revoked/expired failed-menu dependencies block
continued content use; do not bypass those fences to resume a test.
Use controlled fixtures for [Correction 1 verification](../implementation/acquisition-feedback-v0.1.md);
do not retry historical operations or use provider credentials for these tests.

HTML selection adds no dependency/configuration. New admissions pin the optional
extraction version; use [controlled HTML fixtures](../implementation/html-content-selection-v0.2.md).
Offsets refer to the pinned extracted text, not raw HTML. Keep compatible readers
for new permits/windows during rollback; never reinterpret historic evidence.

PDF support adds pinned `pypdf==6.21.4` to the existing runtime extra/lock. Actual
parsing requires Linux resource enforcement; unsupported platforms fail closed.
Use [synthetic PDF and isolated SQL tests](../implementation/bounded-pdf-inspection-v0.1.md)
without provider credentials. Rebuild only owned TEST images for verification;
this change does not authorize a DEV rebuild or deployment.

Capacity accounting v0.2 needs no configuration, dependency or migration. Use
[controlled capacity fixtures](../implementation/research-capacity-v0.2.md) and
disposable PostgreSQL/Runtime checks without provider credentials. Existing launches
keep their admitted version; do not upgrade checkpoints or retry historical operations.
**Issue #145 Increment A frontend setup:** install both lockfiles with
`npm ci --prefix web` and `npm ci --prefix consumer`. Start consumer with
`npm run dev --prefix consumer` at port 5174; it proxies existing Platform DEV IAM
and the existing local PIB API. Start independent admin with
`npm run dev:admin --prefix web -- --port 5175`. Existing `web` port 5173 remains
the legacy compatibility app. Consumer requires authorized email OTP after refresh;
never test real capture without an approved model/provider budget. Build and
hosting instructions, topology gaps and rollback are in the
[Increment A record](../implementation/consumer-increment-a.md).

Consumer Research and Brief reading now use the existing DEV Product routes.
`npm run check:dev --prefix consumer` checks live reachability/unauthenticated
boundaries without credentials, interception or response-body exports. Use
`$env:PIB_CONSUMER_TEST_PORT='5176'` before consumer Playwright to keep fixture
tests separate from a real signed-in 5174 browser. Do not start paid capture or
research without explicit scope/ceiling. [Live acceptance limits](../implementation/consumer-research-brief.md).
# Secure consumer session transport

The independent consumer now targets `/browser` on its own origin. Configure
`PIB_BROWSER_ORIGIN` to the approved HTTPS origin on the existing runtime, route
`/browser` there, and retain real Platform IAM. Plain HTTP Vite is insufficient
for the Secure cookie. Read [Issue #143 setup and acceptance gates](../implementation/issue-143-persistent-browser-session.md)
before enabling it; do not relax cookie or Origin protections for local tests.
**8 November 2026: Admin Explorer discovery (#161).** In the Admin application,
open `/admin/executions`. **User ID** is the exact opaque Platform `userId`, up to
240 visible characters without whitespace; emails and PIB owner hashes are not
accepted. Leave it blank for eligible owners in the current tenant/environment.
Search information needs independently by retained title or tracking reference;
the server searches before pagination. Clear either input without clearing the
other. Choose journeys to inspect newest attempts, then a journey/call for
chronological details and explicitly loaded originals. URLs preserve the selected
scope across refresh and navigation; refresh still requires sign-in. New attempts
can change ordering, so refresh begins a new pagination traversal. Missing attempt
starts use first request time, then first recorded lifecycle time, as labeled.
Capture gaps and unknown accounting remain visible. This source change needs no
migration and does not authorize deployment or paid calls. See the
[read contract](../contracts/dev-llm-execution-explorer-v0.3.md) and
[unpaid checks](../implementation/issue-161-admin-explorer.md).

The required CI TEST bootstrap retains pinned Dapr v1.18.4 and mandatory SHA-256
checks. When direct release acquisition fails it can recover through the same
official GitHub release-asset API, without new credentials or mirrors. A checksum
mismatch still fails before extraction. See the
[CI dependency evidence](../implementation/issue-161-independent-review.md#required-ci-bootstrap-dependency).

## Source-policy lifecycle (#165, source implementation only)

The [lifecycle contract](../contracts/source-policy-lifecycle-v0.1.md) separates the
original funded programme and baseline grant snapshot from an optional changing
source-policy binding. Legacy configurations can omit `source_policy`; actual live
execution still requires an independently witnessed legacy/enrolled disposition.
New research admissions pin `research-source-access:v0.1` for
truthful conditional public fetch/inspect/store context; old launch/request pins
remain unchanged.

For a future **separately reviewed rollout**, an installation operator must provision
an independent POSIX control store outside the PostgreSQL/Dapr and application
volume backup/restore set. Its directory, files and replaceable ancestors must be
root owned and protected from non-operator writes. Keep the latest authoritative
journal independently durable across host replacement; a path name or two matching
stale backups does not prove restore isolation. Stop enrollment if continuity or
restore isolation cannot be demonstrated. Serving processes receive read-only
access (normally group 10001, directory 0750 and files 0640); they cannot write heads,
transition receipts or tombstones. New journal files inherit the selected directory's
group, including after replacement; actual UID 10001 read/no-write behavior is tested.

An operator-protected configuration copy supplies `source_policy` with installation/store identities,
exact original `programme_ref`, programme fingerprint, original baseline digest,
tenant and approval reference. Preserve the original `program`, token capacity and
`source_rights` baseline. The serving file can remain byte-for-byte unchanged:
the independently protected descriptor resolves authority before legacy is selected,
even if a restored configuration omits the optional pin. A present pin must match.
Updating a cloud-protected envelope still requires its reviewed handoff; policy never
creates new funding. Set `PIB_SOURCE_POLICY_WITNESS` to the read-only serving mount,
and retain this deployment binding outside the application restore set. Missing
catalogue information never implies first use or an unregistered legacy programme.
The cloud validator accepts `--source-policy-witness`; cloudctl's offline validator
binds `PIB_SOURCE_POLICY_WITNESS_HOST`, rejecting paths inside the application
restore root. With that explicit operator setting, the prepared
`compose.source-policy.yaml` overlay mounts the same directory read-only into the
backend, refuses path creation, and is included in live release fingerprints.
Real cloud/live-provider startup requires this catalogue even for legacy
configuration. Provision explicit legacy genesis with `INITIALIZE`; startup never
creates it. No mount or rollout was applied. Latest-store continuity, backup
exclusion and host-loss recovery still require actual topology proof before enrollment.

The authenticated coordinator is `python -m pib.bootstrap.source_policy_operator`
with `--configuration`, `--witness-directory` and a protected `--command` JSON file.
It prompts for the operator's own Platform DEV session and uses existing Admin and
exact tenant checks; never place sessions on the command line. Commands are
`INITIALIZE` (empty operator store only), `STAGE`, `ENROLL`, `ACTIVATE`, `REVOKE`,
and `RECONCILE`. Activation/revocation require their own approval reference, expected
epoch and idempotency key. Enrollment imports the exact original baseline.
`ACTIVATE` requires the exact policy identity, revision and digest already archived
by a separate `STAGE`; it cannot stage its own target. Staging alone changes no rights.
Subsequent manifests may have zero positive grants. Each rule explicitly declares
`positive` and `restrictions`. Retiring positive membership preserves existing
negative restrictions unless a restriction change is expressly authorized.

A pending/crashed transition remains unavailable. `RECONCILE` requires separately
accepted restore/financial recovery through `PIB_SOURCE_POLICY_RESTORE_EPOCH` and
the existing DB restore fence; the command only replays exact source-control
history forward. It cannot reconstruct missing financial obligations or release
unknown charges. Never clear a pending file, reset a store or re-enroll to bypass
an outage. The Admin API exposes scoped read and non-operative staging only;
there is no serving activation endpoint and no new Admin UI.

New action admission stores the source observation and up to 50 opaque grant keys
in the existing `action.started` event. Exact scope metadata is reconstructed from
immutable versions/the unchanged baseline and checked against its original digest.
This keeps interrupted request fingerprints stable across policy/flag changes,
without duplicating URLs/passages or adding timeline events. New actions read fresh
capabilities; dispatch/commit/release always recheck current authority. A snapshot
is historical metadata, never a permit. Missing/conflicting snapshots fail closed;
legacy operations retain their original pins and existing idempotency vetoes.

Do not downgrade an enrolled installation to a witness-unaware binary. Preserve
migrations 0060/0061 and all journal/archive history. Rollback uses a new activation epoch;
it cannot undo historical revocation. Review the
[implementation evidence and release gaps](../implementation/issue-165-implementation.md)
before any enrollment. No live enrollment, NOAA retirement, configuration/flag change,
provider call or deployment was authorized or performed during this implementation.
