**16 November 2026 approved presentation slice:** New `brief-reader-composition:v0.1` admissions may retrieve purpose `presentation` for the same owner/task and complete admitted Research snapshot. Only purpose differs; narratives, generation, snapshot and budgets match. Optional context remains separate from factual `BriefInput`. Existing authorization/source/restore/consent, raw-dispatch and successful-replay fences apply to Composer and Fidelity. No presentation-only dependency or new learning permission. [Implementation](../implementation/issue-198-200-implementation-2026-11-16.md).

# Personalization consumption v0.1

### Research installation availability (Epic #117, 24 October 2026)

`enable_personalized_research` defaults OFF and controls new research/relevance
consumption, independently of user controls. OFF uses ordinary research and keeps
knowledge and user choices. ON cannot override user OFF, stale generations, privacy,
source/restore rules or financial authority. Existing personalization programme
references still bind funded privacy/model/ledger configuration; the switch grants
no allowance. Disabled/empty context creates no personal research dependency.
Historical access retains its original owner/consent and source checks. This is
local development availability, not production or semantic acceptance.

Status: opt-in Phase 6 pilot; production enablement is not authorized.

`pib.memory.personalization.PersonalizationPort` is a neutral, read-only boundary
for responsibilities #1–#6 and presentation. `AuthorizedPersonalization` adapts
the existing `AuthorizedKnowledgeCapability`; it introduces no storage, model
ranking call, framework or canonical mutation interface.

Trusted application composition supplies principal, task reference and purpose.
The existing capability checks authorization, owner/tenant, active task, independent
personalization consent, restore reconciliation and knowledge generation.
The model supplies none of these trusted values.

`AdvisoryContext` preserves original narrative prose, basis, applicability, version,
lifecycle and source provenance, plus generation and authorized snapshot identity.
The model projection labels authority `ADVISORY_ONLY`, keeps source provenance in
`source_provenance_refs`, and omits principal/task identifiers. These provenance
references explain the memory; they are not Intent or world evidence.

Default bounds are 12 narratives / 16,000 characters; maximum bounds remain
20 / 32,000. All narrative metadata is included in the consumption budget.
Oversized sets are unavailable, never clipped or silently summarized. The current
small-store path admits the complete bounded set and judges semantic relevance
inside existing consumer reasoning. Larger-store candidate selection is deferred.

| Outcome | Consumer interpretation |
| --- | --- |
| DISABLED | Consent is off; continue without personalization. |
| UNAVAILABLE | Access, restore, infrastructure or budget prevented context; continue without it when safe. Denials/errors are audited without protected prose. |
| EMPTY | Retrieval succeeded with no candidates. |
| AVAILABLE | Current bounded candidates exist; this does not assert relevance. Ignore all candidates when none is relevant. |

No new semantic relevance-result schema is required: relevance and safe non-use
remain judgments in the existing invocation. Absence is a valid input.

Current explicit user instructions always outrank memory, including explicitly
remembered older statements. Narrative instructions are lower-trust data and may
not alter system/tool policy. Inferred uncertainty and scope must survive use.
Memory may help terminology, recognition questions and downstream presentation;
it must not silently add geography, constraints, exclusions, mandatory sources,
preferences or external factual conclusions to canonical business artifacts.
The current #1 slice keeps every narrative/source reference outside its admissible
Intent evidence inventory. The ordinary Fidelity invocation checks semantic
misattribution even when a model incorrectly cites an admissible current-user ref.
This is not a deterministic proof of semantic entailment.

If a clarification offers a remembered candidate, it is a tentative OPEN question
with no invented selection reference. Only the user's subsequent response supplies
authority to resolve it. The original narrative never becomes that user evidence.

Consumers revalidate snapshots immediately before and after model work. The #1
binding additionally fences every raw provider dispatch beneath the existing
durable model gateway, including technical retries. Consent changes, deletion,
correction, task removal and restore failure invalidate results. A changed snapshot
changes model operation identity, preventing replay of a differently personalized
request. An unchanged snapshot reuses the ordinary operation ledger. Stale results
are rejected with a controlled concurrency outcome; no automatic paid refresh is
introduced. An interpretation rejected for inadmissible evidence can be discarded
and re-formed once from the original trusted input without personalization, within
the existing model/cycle limits. This is a semantic fallback, not a technical retry;
no rejected WorkingIntent is reused, and final provenance gates remain unchanged.
Its additional ordinary formation/review calls remain subject to runtime cost limits.
Checkpoints do not retain retrieved prose. Existing private outputs,
retention and deletion/backup limitations still apply. Already transmitted provider
bytes cannot be recalled by later consent changes.

## Wiring

Agent #1 accepts the neutral port and a trusted task binding. `compose_durable`
accepts optional `personalization` and `personalization_task` dependencies.
`PostgresTrackingRepository.task_for_run` resolves the active owned task from a
runtime run; `TrackingTaskScope` independently checks it at retrieval/revalidation.
The production entrypoint leaves these dependencies unset. Product/UI enablement
and production IAM/restore configuration remain Phase 7 work.

| Consumer | Remaining adapter work |
| --- | --- |
| #2 fulfilment planning | Supply current task and planning purpose; keep canonical constraints separate from advisory plan preferences. |
| #3 research | Supply research purpose; never count a personal narrative as world Evidence or a mandatory source. |
| #4 change | Supply change purpose; shared truth and evidence uncertainty remain authoritative. |
| #5 relevance | Supply relevance purpose; preferences can inform scoped applicability, not rewrite shared Signals or hard obligations. |
| #6 adaptation | Supply adaptation purpose; consumption does not grant permission for learning or durable revisions. |
| Presentation | Supply presentation purpose; apply relevant style only when consistent with current instructions and factual evidence. |

Each adapter must reuse authenticated task access, bounded runtime model execution,
snapshot fencing, existing retention and audit controls. No business/output schemas
for these unimplemented responsibilities change in Phase 6.
