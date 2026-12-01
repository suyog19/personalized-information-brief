# Attribute register — inspection scope and reading rules v0.2

Baseline: `4f5c0dce94b8fcb5833f1fd2b30e8b36f68b11e6`. [Report](centralized-policy-inventory-gap-analysis-v0.1.md) · [Matrices](policy-evidence-matrices-v0.2.md).

The [CSV register](policy-attribute-register-v0.2.csv) is the field-by-field index. Every directly declared annotated field in the classes below is represented, including state/provenance records that must NOT become editable policy. Each row supplies exact source spelling, required/default status, complete Field declaration, class-validator link, owner/scope, confidentiality, persistence, enforcement, update/reload, dependencies, historical evidence, UI/API, tests and verification status. Nested records expand into their own class rows. Type aliases and validators remain binding: a nullable annotation without a default is required. A `Field(...)` without a default is required. Derived properties such as digest are not constructor fields.

Completeness is bounded: this is a complete direct-field census for the declared manifest, supplemented by the non-model controls below and SQL mappings in the matrices. It is not a census of every domain result, every SDK setting, every historic evaluation script or every deployment variable. All production bootstrap/tool modules were searched for policy/limits/grant/settings/budget/authority/consent/retention declarations; test-only fixtures and sealed corpora are excluded. Frozen evaluation data was not opened. Historical harnesses remain separately approved execution, never pooled Programme credit. No live installed configuration was read. External IAM/secret/approval bodies are outside repository visibility. The report must be expanded if an architect includes another module in migration scope; do not claim a universal editable-policy list from these rows.

## Inherited validation and per-field classification

`Contract` is closed (`extra=forbid`), assignment-frozen and validates defaults; JSON collections are not deeply immutable. `Text`/`Reference` require nonempty non-whitespace text, PositiveInt/NonNegativeInt are strict. Ordinary int/bool annotations are not automatically strict. Literal values, bounds and optional defaults are preserved verbatim in CSV. API, SQL and domain validators must all hold; one does not replace another. A declaration is static implementation evidence, not a test pass. Class bodies are linked because cross-field validators cannot be safely represented as one independent numeric constraint.

Row classification is the enclosing mechanism's category; within it, `digest`, `fingerprint`, `version`, `epoch`, `*_ref`, request/result/usage/status fields are identity, derived or evidence attributes as their class declares, not separate Admin knobs. Required bodies carrying narrative, source content or credentials retain their original privacy/rights/secret boundaries. Only provider/capability current operational inputs have existing Admin editors; source stage is non-operative; credentials use a separate secret-store workflow. No new editability is decided here.

## Non-model controls and explicit exclusions

| Mechanism / fields | Type/default/constraints | Authority, scope, storage, enforcement, update, history and tests |
|---|---|---|
| INV-07 cloud authority: version, approval_ref, programme_ref, research_sha256, model_usd, research_usd | Closed dict; v0.1/v0.2/v0.3; nonblank approval≤512; numeric finite non-bool positive model≤10/research≤40; v0.1 exactly10/40; SHA exact file bytes | Protected approval file; installation/Programme, bootstrap validator; no Admin editor/live allocator; exact matching original Programme/model ledger. `bootstrap/cloud_live.py:35`; tests/unit/test_cloud_live_funding.py (POSIX; not run). |
| INV-08 local ledger: approval_ref,max_usd,max_calls,single_attempt_per_operation,calls | JSON usage-validated; finite inclusive allowance, positive integer call bound; calls include operation_hash,status,charged_usd,reserved input/output,usage/tariff/profile fields | Actual local allowance; retained file with LocalModelLock and fsync/replace. CSV continuation fields do not replace ledger schema. No top-up service. Every uncertain reserved charge persists; repeated operation hash denied. `local_acceptance_budget.py:166-511`; continuation/durability tests. |
| INV-15 trace enabled/version/expected_version; audit actor/tenant/time; retention/owner-erasure/consent epochs | enabled actual bool; expected_version actual int and equal current; increment version; separate monotonic erasure generations | Installation singleton in llm_trace_settings; DEV-only Admin GET/PATCH; payload history purgeable, diagnostics optional. `postgres/execution_trace.py:27-101`; migrations0052–0059. tests/integration/test_dev_trace_retention.py; web/src/ExecutionTraceAdmin.test.tsx (not run). |
| INV-20 consent learning_enabled,personalization_enabled,revision; knowledge generation/evidence cutoff/trace erasure | false,false,revision≥0 default0; owner generation CAS; deletion/withdrawal epochs advance | Owner/tenant SQL user_knowledge_controls/generations/operations and lifecycle audit, existing USER knowledge controls; never Admin installation consent grant. migrations0007–0012,0033,0055; postgres/user_knowledge.py. Tests/integration/test_local_restore_gate.py (not run). |
| INV-26 restore expected_epoch and external authority status/epoch | nonblank expected epoch; exact equality to DB singleton; protected local authority must be INITIALIZED; missing/mismatch deny | External restore/deletion authority + knowledge_restore_gate; bootstrap load, check at serving boundaries; no independent certification of backup operations by code. Source witness is separate. `restore_fence.py:1-29`, local_restore_authority.py; tests/unit/test_local_restore_authority.py. |
| INV-25 privacy caches _narrative_decisions/_excerpts | process maps, clear when ≥1000; owner/content/mode/document keys; version dimensions differ by path; no TTL | Privacy semantic reuse, not source/funds grants; excerpts contain minimized content and are PRIVATE. Restart loses cache. `local_knowledge_privacy.py:170-503`; task/privacy tests. Hot semantic activation would need explicit cache compatibility; no such editor exists. |
| INV-27 authority wait: max3, deadline300s, delay max(15×2^waits,Retry-After) | coded predicates restrict to transient IAM pre-dispatch; entire VersionEnvelope equality; paid guarded failures never silently retry | Runtime snapshot/dependency_wait; code release rather than Admin policy. platform IAM adapter separately has 10s request timeout,30s total,3 attempts. `runtime/policy.py:29-103`, platform_iam/authorization.py:56-183; tests/unit/test_platform_iam_recovery.py. |
| INV-28 monitoring polling / retention cadence / local model lock wait | polling15s,0<value≤60; retention60s; model-lock wait300s positive finite; nonblocking poll≤0.02s | Process infrastructure composition, not business policy; runtime_server.py:198-283 and local_model_lock.py:22-99; no Admin editor. Timeout changes do not alter held charges. |
| INV-29 source transport MAX_BYTES,timeout,URL/DNS/robots | bytes1,000,000; timeout default20 clamped1..60; credential-free HTTPS443, public DNS, no traversal/secret locators, robots and bounded redirect logic | Security/transport implementation constraints, not editable licence authority. `research_tools/http.py:81-156,495-551`; tests/unit/test_research_source_tools.py. Original rights and Admin-public permissions remain conjunctive with these guards. |
| INV-28 browser origin/iam_base_url and session handling | HTTPS origins only; same-origin/host/cookie checks, bounded IO; no credential values in register | Infrastructure/security boundary; bootstrap-only; api/browser_session.py:35-180; do not create a second session authority. |
| INV-32 BriefEvaluationLedger constructor max_calls,max_usd,scope,max_output_tokens | defaults38,6,cluster1-semantic-evaluation-2026-10-14,5000; calls1..38,cost0<≤6,output1..5000; immutable allowance, markers must agree | Separately approved historical evaluation harness; SQLite BEGIN IMMEDIATE/synchronous FULL, calls ref/digest/reservation/amount/status/receipt and initialized marker. Not integrated Programme credit. `evaluation/briefing_budget.py:25-199`; tests/unit/test_presentation_smoke_budget.py and composer harness tests are distinct fixtures, not proof of all paths. Not run. |

Source references in this table resolve against the pinned baseline; the main matrices carry clickable line links and distinguish precise tests from family-level related tests. Family-level test names are coverage leads, not assertions that each field has a dedicated case. SQL current/audit/legacy column identities are covered explicitly in the matrices; raw JSON ledger fields remain usage-validated rather than falsely advertised as a formal JSON schema.

## Extraction manifest

| Module | Class | Direct fields |
|---|---|---:|
| `src/pib/persistence/research_execution.py` | `ResearchToolAllocation` | 3 |
| `src/pib/persistence/research_execution.py` | `ResearchProgram` | 22 |
| `src/pib/persistence/research_execution.py` | `ResearchTokenCapacity` | 6 |
| `src/pib/persistence/research_execution.py` | `ResearchLaunch` | 4 |
| `src/pib/persistence/research_execution.py` | `ResearchFinancialStatus` | 7 |
| `src/pib/persistence/research_execution.py` | `ResearchEvent` | 6 |
| `src/pib/persistence/research_execution.py` | `SourcePermit` | 16 |
| `src/pib/runtime/models.py` | `ResourceLimits` | 10 |
| `src/pib/runtime/models.py` | `ResourceUsage` | 14 |
| `src/pib/runtime/models.py` | `StartRequest` | 7 |
| `src/pib/runtime/models.py` | `RunRequest` | 2 |
| `src/pib/runtime/models.py` | `HumanInputRequest` | 3 |
| `src/pib/runtime/models.py` | `HumanInputResponse` | 4 |
| `src/pib/runtime/models.py` | `ResumeRequest` | 4 |
| `src/pib/runtime/models.py` | `CancelRequest` | 2 |
| `src/pib/runtime/models.py` | `DependencyWait` | 3 |
| `src/pib/runtime/models.py` | `RunSnapshot` | 10 |
| `src/pib/model/capacity.py` | `OperationCapacity` | 2 |
| `src/pib/model/capacity.py` | `OutputCapacityPolicy` | 12 |
| `src/pib/model/capacity.py` | `CapacityGroup` | 2 |
| `src/pib/model/capacity.py` | `ActivityCapacityPlan` | 2 |
| `src/pib/bootstrap/research.py` | `DevRecoveryAdmission` | 6 |
| `src/pib/bootstrap/research.py` | `ResearchConfiguration` | 8 |
| `src/pib/tools/provider_authority.py` | `ProviderDiscoveryAuthority` | 7 |
| `src/pib/tools/research.py` | `SourcePolicyAttribution` | 5 |
| `src/pib/tools/research.py` | `SourceOperationPermission` | 7 |
| `src/pib/tools/research.py` | `SearchRequest` | 2 |
| `src/pib/tools/research.py` | `DiscoveryCandidate` | 8 |
| `src/pib/tools/research.py` | `SearchResult` | 5 |
| `src/pib/tools/research.py` | `InspectRequest` | 7 |
| `src/pib/tools/research.py` | `OriginalNavigationLocator` | 8 |
| `src/pib/tools/research.py` | `InspectionResult` | 26 |
| `src/pib/tools/research.py` | `SourceRightsGrant` | 13 |
| `src/pib/tools/research.py` | `DiscoveryRightsGrant` | 6 |
| `src/pib/tools/source_policy.py` | `GrantVersion` | 3 |
| `src/pib/tools/source_policy.py` | `SourceRule` | 3 |
| `src/pib/tools/source_policy.py` | `SourcePolicy` | 4 |
| `src/pib/tools/source_policy.py` | `SourcePolicyAuthority` | 7 |
| `src/pib/tools/source_policy.py` | `PolicyState` | 5 |
| `src/pib/tools/source_policy.py` | `PolicyTransition` | 10 |
| `src/pib/tools/source_policy.py` | `SourceAccessObservation` | 13 |
| `src/pib/application/provider_administration.py` | `ProviderControlUpdate` | 4 |
| `src/pib/application/provider_administration.py` | `ProviderConfigurationPatch` | 5 |
| `src/pib/application/provider_administration.py` | `ActiveLLMUpdate` | 3 |
| `src/pib/application/provider_administration.py` | `ProviderConfigurationBatch` | 2 |
| `src/pib/application/capabilities.py` | `CapabilitySettings` | 10 |
| `src/pib/application/capabilities.py` | `CapabilityPatch` | 10 |
| `src/pib/bootstrap/conversation_budget.py` | `ConversationContinuationAmendment` | 9 |
| `src/pib/bootstrap/conversation_budget.py` | `ConversationFinancialBinding` | 26 |
| `src/pib/bootstrap/conversation_limits.py` | `ConversationOperatingLimits` | 7 |
| `src/pib/bootstrap/feedback_execution.py` | `FeedbackConfiguration` | 6 |
| `src/pib/adapters/model/local_acceptance_budget.py` | `LocalBudgetContinuation` | 9 |
| `src/pib/agents/intent_formation/models.py` | `FormationPolicy` | 3 |
| `src/pib/agents/intent_formation/models.py` | `IntentFormationInput` | 11 |
| `src/pib/core/fulfilment.py` | `FulfilmentCapabilities` | 7 |
| `src/pib/core/fulfilment.py` | `Recurrence` | 10 |
| `src/pib/core/fulfilment.py` | `FulfilmentProposal` | 7 |
| `src/pib/core/fulfilment.py` | `AcceptedFulfilmentPlan` | 18 |
| `src/pib/core/fulfilment.py` | `HistoricalEvidenceReference` | 5 |
| `src/pib/core/fulfilment.py` | `HistoricalResearchContext` | 15 |
| `src/pib/application/fulfilment.py` | `MonitoringSchedule` | 16 |
| `src/pib/source_directory/directory.py` | `CuratedSource` | 20 |
| `src/pib/source_directory/directory.py` | `DirectorySnapshot` | 4 |
| `src/pib/specialization/catalog.py` | `SkillRef` | 3 |
| `src/pib/specialization/catalog.py` | `TrustedSpecialization` | 12 |
| `src/pib/specialization/catalog.py` | `SkillApproval` | 3 |
| `src/pib/specialization/catalog.py` | `SkillCatalogSnapshot` | 5 |
| `src/pib/specialization/catalog.py` | `SkillControlState` | 4 |
| `src/pib/adapters/model/local_knowledge_privacy.py` | `PrivacyDecision` | 2 |
| `src/pib/adapters/model/local_knowledge_privacy.py` | `NarrativePrivacyDecision` | 1 |
| `src/pib/adapters/model/local_knowledge_privacy.py` | `TaskPrivacyDecision` | 4 |
| `src/pib/identity/models.py` | `Principal` | 3 |
| `src/pib/identity/models.py` | `AuthorizationRequest` | 3 |
| `src/pib/identity/models.py` | `AuthorizationDecision` | 3 |
| `src/pib/adapters/postgres/pool.py` | `PoolSettings` | 5 |
| `src/pib/bootstrap/settings.py` | `Settings` | 4 |
| `src/pib/tools/models.py` | `ToolRequest` | 7 |
| `src/pib/tools/models.py` | `ToolResponse` | 3 |
| `src/pib/tools/models.py` | `ToolPolicy` | 2 |
| `src/pib/tools/tavily_parallel.py` | `TavilyOptions` | 14 |
| `src/pib/tools/tavily_parallel.py` | `TavilySearchRequest` | 1 |
| `src/pib/tools/tavily_parallel.py` | `ParallelSourcePolicy` | 3 |
| `src/pib/tools/tavily_parallel.py` | `ParallelFetchPolicy` | 3 |
| `src/pib/tools/tavily_parallel.py` | `ParallelOptions` | 8 |
| `src/pib/tools/tavily_parallel.py` | `ParallelSearchRequest` | 1 |
| `src/pib/core/research_review.py` | `ResearchReviewIssue` | 5 |
| `src/pib/core/research_review.py` | `ResearchCheckpointReview` | 3 |
| `src/pib/core/research_review.py` | `ResearchReviewResponse` | 5 |
| `src/pib/core/research_review.py` | `ContinuityCheck` | 5 |
| `src/pib/core/research_review.py` | `WorldResearchReviewResponse` | 1 |
| `src/pib/core/research_review.py` | `ContinuityCheckV06` | 5 |
| `src/pib/core/research_review.py` | `HistoricalSignalDuplicate` | 5 |
| `src/pib/core/research_review.py` | `WorldResearchReviewResponseV06` | 2 |
| `src/pib/core/research_review.py` | `SufficiencyResearchReviewResponse` | 1 |
| `src/pib/core/research_review.py` | `SufficiencyWorldReviewResponse` | 1 |
| `src/pib/core/research_review.py` | `SufficiencyWorldReviewResponseV06` | 1 |
| `src/pib/core/research_review.py` | `IndependentResearchReview` | 15 |
| `src/pib/core/research_review.py` | `ResearchCompletion` | 3 |
| `src/pib/core/final_brief.py` | `BriefInput` | 12 |
| `src/pib/core/final_brief.py` | `BriefBlock` | 2 |
| `src/pib/core/final_brief.py` | `QualificationRendering` | 2 |
| `src/pib/core/final_brief.py` | `FinalBriefContent` | 7 |
| `src/pib/core/final_brief.py` | `QualifiedBriefContent` | 2 |
| `src/pib/core/final_brief.py` | `RenderingConflict` | 4 |
| `src/pib/core/final_brief.py` | `RenderedBrief` | 3 |
| `src/pib/core/final_brief.py` | `RenderingResponse` | 1 |
| `src/pib/core/final_brief.py` | `FidelityObjection` | 4 |
| `src/pib/core/final_brief.py` | `FidelityResponse` | 3 |
| `src/pib/core/final_brief.py` | `BriefFidelityReview` | 6 |
| `src/pib/core/final_brief.py` | `CompositionAttempt` | 9 |
| `src/pib/core/final_brief.py` | `BriefComposition` | 10 |
| `src/pib/application/provider_credentials.py` | `CredentialStatus` | 3 |
| `src/pib/application/provider_credentials.py` | `CredentialMutation` | 1 |
| `src/pib/application/provider_credentials.py` | `CredentialUpdate` | 1 |

## SQL declaration supplement

The CSV additionally includes 294 SQL column declarations from baseline migrations0007?0012,0016,0018,0020?0021,0041?0061. These are migration-time declarations, not a fabricated final deployed schema. Later ALTERs, trigger functions, privileges and adapter constraints remain part of each row's dependency chain; current semantics are reconciled in the persistence matrix. Historic defaults must not be mistaken for active values. No claim of column-by-column tests is made.
