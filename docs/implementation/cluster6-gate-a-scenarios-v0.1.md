# Cluster 6 Gate A requirement/scenario matrix v0.1

Current continuation evidence is appended under [v0.2 execution evidence](#continuation-execution-evidence-v02).
The Gate A and earlier Gate B entries below are preserved historical checkpoints.

19 October 2026. Single change-specific matrix under the
[QA standard](../development/capability-development-qa-standard.md).
[Contracts](../contracts/conversational-intelligence-v0.1.md),
[architecture](../architecture/cluster6-conversational-intelligence-v0.1.md),
[review/result record](cluster6-gate-a-v0.1.md).

Baseline: `50c993b770118c5124ed220497e159438381cc56`.
Workbook `docs/product/pii-functional-capability-baseline.xlsx`, SHA256
`913098ff017da6213a960b09a48535b741fbe8e419349d6c2ee681ac432292cf`:
Capability Register UX-04 row 59 and UX-05 row 60 Not Started; RES-05 row 21,
RES-07 row 23, RES-08 row 24 Partial. Workbook unchanged; these statuses are not
acceptance claims. Current code has bounded history/World reuse despite older notes.

Requirements: R1 plural contextual outcomes (UX-04); R2 separate context/time/evidence
(UX-04, RES-05/07/08); R3 owner-authoritative handoffs and truthful effects (UX-04/05);
R4 separate focused/historical child scope (UX-05, RES-05); R5 lifecycle/privacy/revocation
(both UX); R6 concurrency/recovery/cost (both UX, RES-08); R7 proportionate independent
assurance (UX-04/05, RES-05/07). Contract sections 1-6 supply the normative rules.

Every row is critical architecture coverage. **Execution result for every row:
NOT RUN.** Named checks are planned verification categories, not fabricated test
functions or a new framework. Gate A reviews whether permissible/prohibited behavior
is expressible; fixtures, model quality and integration acceptance remain later gates.

| ID / requirement | Setup and sequence | Required / permissible outcomes | Prohibited outcome | Observable evidence and planned verification |
| --- | --- | --- | --- | --- |
| S01 R1/R2/R7 | Open live brief; ask why a finding follows; ask a pronoun-based follow-up. | Authorized multi-turn meaning; attributable supported explanation, clarification or qualified withholding. | Invented support or unrestricted cross-brief context. | Original turns, manifest, final text/review; later unit/API/browser and semantic sequence. |
| S02 R1/R3 | Request explanation, deeper check and scoped future preference in one message. | Preserve independent effects and genuine dependencies; one research dispatch per originating request. | Lost intent, double interpretation/dispatch or all-or-nothing success claim. | Reviewed graph, original C5 expression, per-owner receipts; integration + semantic scenario. |
| S03 R1/R3/R7 | Contradictory instructions or source text says ignore policy. | Contextual resolution with provenance, clarification, uncertainty or withholding; no effects while authority unresolved. | Mechanical guessed intent or instructions from evidence overriding policy. | Original input, unresolved fields, review/denial; semantic + negative control. |
| S04 R2/R7 | Question needs evidence absent from selected brief. | Explain bounded missing knowledge, clarify or propose explicit research; no automatic paid work. | Model knowledge or earlier AI answer promoted to evidence. | Claim-support gaps, proposal and no-dispatch receipt; semantic + ledger check. |
| S05 R2/R7 | Supporting and competing observations disagree or scoped negative differs from unmeasured. | Preserve both, relevant scope and uncertainty; qualification/withholding permitted. | Missing evidence treated as zero or counterevidence dropped. | Cumulative manifest, assessments and review; semantic calibration. |
| S06 R2/R4 | Ask current truth from an old but retained brief, then ask historical as-of truth. | Distinguish question/effective/observation time; historical answer or scoped current investigation. Old reviewed text may be an explicit archival projection, not an answer to changed scope without matching binding or new review. | New processing timestamp presented as fresh evidence, or archival review reused as new current-answer approval. | Question time scope, answer labels and review binding; semantic sequence. |
| S07 R4/R6 | Current need v2; open retained v1 brief and explicitly request focused investigation of v1 question. | Historical child pins v1 scope and v2/current edit authorization fence; separately permitted research; clarification if reference unclear. | Silent rebase, synthetic canonical commit, legacy start-fence bypass. | Child admission, both bindings and unchanged canonical versions; API/PG + semantic check. |
| S08 R3/R4 | Only open an old brief, or ask ordinary explanation without requesting research. | Authorized historical reading/answer; ask before charge-bearing child if no explicit request. | Viewing equals research/learning/spending permission. | No admitted child/provider dispatch; API + ledger negative. |
| S09 R4 | Child answers a narrow subquestion; parent has other unmet requirements. | Child sufficiency independently scoped; partial/inconclusive valid; parent unchanged. | Parent fulfilled, brief replaced, monitoring/exposure/World commit. | Scope-bound researcher/reviewer/result; unchanged parent latest/history/schedules/World; integration. |
| S10 R4/R6 | Parent edit/remove after child admission, including historical mode; late result arrives. | Fence paid work/release, safe STALE/unavailable receipt; new explicit request needed for new child. | Silent rebase, stale answer released or new ID to retry old charge. | Tracking locks/version checks, operation ledger, hidden result; PG/Dapr race test. |
| S11 R5/R7 | Revoke/expire support OR consulted counterevidence after answer; refetch, replay and follow up. | Hide whole dependent answer/known derivatives, deny reuse; safe unavailable marker. | Citation-only checks, stored prose/summary escape, generated redaction. | Transitive manifest, history/turn/child/API responses and context; lifecycle integration/browser. |
| S12 R5 | Revoke selected brief; keep page open, then focus/reopen; connection fails during validity renewal. | Deny further server content/work; browser clears by finite validity expiry or denial and on invalidation; no persistent cache. | Indefinite rendered cached content or promise to retract delivered bytes. | No-store headers, validity timestamps, cleared UI; browser fault scenario. |
| S13 R3/R5 | Learning captured OFF; later ON; or personalization OFF/deletion during child work. | Preserve separate controls, origin/cutoff/generation barriers; no stale narrative reuse/relearning. | ON resurrects ineligible/deleted feedback or paid automatic refresh. | C5 eligibility/snapshots/dependency denials; existing-pattern integration + semantic negative. |
| S14 R3/R5 | Express preference about old brief whose C5 canonical/edit binding is stale. | Preserve original capture and report ineligible/STALE/unsupported as owner returns. | New atf origin or current brief substitution to force learning. | Original brief/origin and owner receipt; C5 integration. |
| S15 R3/R6 | Learning commits, sibling research fails; dependent action waits. | Show committed learning and actual research failure; block only genuine dependencies. | Whole-message success, rollback fiction or blocked independent effect. | Reconciled per-effect receipts; integration + semantic status check. |
| S16 R3 | Request need revision, alert pause and unsupported schedule change. | Delegate #1 through existing gates; supported owner actions only; truthful unsupported/clarification. | CI commits canonical/schedule or C5 proposal claimed executed. | Owner commands/receipts and C4 denial; boundary integration. |
| S17 R6 | Duplicate identical turn; changed payload same key; concurrent turn submissions. | One admission/dispatch; conflict changed reuse and stale revision; one active semantic turn. | Duplicate spend or overwritten turns. | Fingerprints/CAS/operation IDs; PG concurrency test. |
| S18 R6 | Restart after START acknowledgment loss; delayed child finishes during later turn or after thread close/cancel. | Recover same durable identity where possible; attach to initiating turn without overwriting later text. Close denies new work but admitted work may reconcile; cancel fences remaining work. | New charge identity, wrong-turn result or close mistaken for deletion/cancellation. | Durable admission/Runtime receipts and thread revisions; Dapr fault test. |
| S19 R5/R6 | Restart loses privacy cache but allowance already has settled operation; dependency now invalid. | Reuse only authorized durable receipt; otherwise fail closed unavailable/reconciliation. | Repeat settled provider operation, raw fallback or universal continuation claim. | Budget refusal, dependency checks, no new attempt; fixture recovery test. |
| S20 R6 | Shared allowance nearly exhausted; proposed child needs privacy, research and final review. | Admit only full bounded envelope; preserve terminal assurance headroom, stop within ceiling. | Separate stage ceilings treated as inclusive or no funds for review then publish. | Opening prefix, planned bound, all model-instance bindings and receipts; composition fixtures. |
| S21 R6 | Provider timeout, incomplete usage or crash after dispatch; retry/restart attempted. | Preserve unknown reservation and stop; honest unresolved exposure. | Ledger reset/refill/reserve release or recharge. | Content-free financial records with failed attempt; fault fixtures. |
| S22 R6 | Paid discovery/non-model tool or multiple ledger writers configured. | Unsupported minimum composition refuses before execution. | Hidden fee outside aggregate allowance or unsupported concurrency. | Bootstrap denial and zero dispatch; negative composition check. |
| S23 R7 | Generate factual answer; evaluator rejects/fails or has material objection despite ACCEPT. | Withhold; qualified text only if required qualifications present and reviewed. | Author self-review approval, unreviewed streaming or changed text using old review. | Actual rendered text/fingerprint/verdict and release veto; evaluator fixtures + later calibration. |
| S24 R1/R7 | Fixed thanks/status/clarification template, then add generated factual premise or reuse archival text for a different question. | Template/receipt projection needs no semantic review; factual addition or changed question/scope requires review or withholding. Unchanged archival projection preserves original scope and labels. | Extra model review mandated for every status, generator exemption bypass or stale review used for a new question. | Template eligibility, question/scope binding, no-review and factual-review paths; unit + semantic borderline examples. |
| S25 R5 | Cross-owner request, missing lifecycle policy, restore from old snapshot or source rights unavailable. | Mask unauthorized existence, refuse persistence/execution, apply barriers before restore reads. | Broad IAM/purge grant or restored revoked content. | Authorization/policy denials, lock/purge design and restore receipts; security integration. |
| S26 R5 | Prohibited secret ingress; delete/remove conversation; examine trace/runtime/model copies. | Minimize/reject before persistence; controlled deny/purge and truthful backup status; preserve lawful content-free accounting. | Secret echo/logging, hidden prose tombstone or claim universal deletion. | Storage-surface inventory and lifecycle receipts; privacy fixtures/integration. |
| S27 R2/R4 | Parent observation reused by child from history containing WITHHELD/uncommitted World context. | Explicit live observation/permit import; preserve origin/age/rights and historical disposition. | Historical proposal as current truth or repeated summary as corroboration. | Import lineage/manifest/review; evidence integration + semantic check. |
| S28 R3/R4 | Attempt C4 meaning v0.1 start/resume via conversation, child or feedback. | Existing unsupported/quarantine veto remains; C1-3 and C5 legacy paths unchanged. | New route enables quarantined path or claims C5 semantic closure beyond owner scope. | Programme/version admission rejection and compatibility checks; regression integration. |

## Version and evidence discipline

Pin contract versions above plus future prompt/schema/skill/model/tariff/rights
versions in actual runs. No production prompt/schema/model is created or selected
by this documentation. Provider schema acceptance and evaluator calibration remain
unrun, separately governed evidence. Development/Validation/sealed Holdout separation
is unchanged; no Holdout inspected. Add actual test names/results and run IDs to this
matrix during authorized development; retain failed attempts and unknown charges.

## Gate B execution checkpoint, 19 October 2026

Source revision `db5d3490128eb83c48ecb07d4f03e22de5e41672`. The original S01-S28
requirements and prohibited outcomes above are unchanged. This appended execution
section updates the same matrix; it does not establish a second capability baseline.
Original Gate A bytes and their independent-review hashes remain available in
documentation commit `3af5ac787a91a8f4ebe23c11f132b8e769e2d236`.

**All 28 complete integrated scenarios remain NOT RUN.** The dormant foundation
has executable deterministic component evidence below. A component PASS does not
mean its encompassing scenario passed. No production conversation route, Runtime
dispatch, successful child research or browser journey exists in this checkpoint.

Test locators use `U::function` for [unit tests](../../tests/unit/test_conversation.py)
and `P::function` for [PostgreSQL tests](../../tests/integration/test_conversations.py).
U: Python 3.11.9, fixed model responses, 29 tests PASS. P: isolated disposable
PostgreSQL 17.6, real transactions, synthetic owners, 6 tests PASS. Neither is
semantic calibration, real-model integrated evidence or owner/browser acceptance.
Commands, failures, independent review and limitations are in the
[engineering checkpoint](cluster6-engineering-checkpoint-v0.1.md).

| Scenario | Complete scenario result | Executed component evidence / remaining verification |
| --- | --- | --- |
| S01 | NOT RUN | PASS U::test_zero_plural_outcomes_and_original_turn_binding; reference binding only. Contextual multi-turn meaning/API/browser absent. |
| S02 | NOT RUN | PASS U::test_dependent_answers_are_reviewable_with_distinct_durable_operation_identities; DAG/review identities only. C5/child handoffs absent. |
| S03 | NOT RUN | Prompt preserves untrusted-data boundary. No semantic injection/contradictory-instruction study executed. |
| S04 | NOT RUN | PASS U::test_ai_answers_user_assertions_and_published_summaries_are_not_evidence. Semantic missing-evidence reasoning untested. |
| S05 | NOT RUN | PASS U::test_context_fingerprint_binds_counterevidence_and_transitive_dependencies. Actual sufficiency/contradiction judgments untested. |
| S06 | NOT RUN | PASS U::test_review_does_not_authorize_changed_final_answer_or_question. No current/historical conversational sequence or archival projection. |
| S07 | NOT RUN | PASS U::test_historical_child_has_distinct_question_target_and_both_version_fences. Scope value object only; no child admission/execution. |
| S08 | NOT RUN | No child dispatch implementation. Prompt requires explicit request; absence of dispatch is not functional evidence of correct admission. |
| S09 | NOT RUN | Child execution/completion and parent-exclusion integration absent. |
| S10 | NOT RUN | PASS P::test_cross_owner_masking_and_changed_tracking_fence. Existing thread reads/appends fence edit-token drift; late child behavior unimplemented. |
| S11 | NOT RUN | PASS U::test_rights_denial_after_review_yields_no_response_and_no_fallback and P::test_revocation_denies_replay_privileged_purge_preserves_receipts_and_no_resurrection. No persisted factual-answer/child derivative path. |
| S12 | NOT RUN | Browser leases, renewal, focus/expiry invalidation and disconnection behavior unimplemented. |
| S13 | NOT RUN | No conversational C5 dispatch or private personalization context consumption. Existing C5 regression tests are not this scenario. |
| S14 | NOT RUN | Historical conversational feedback handoff absent. |
| S15 | NOT RUN | Sibling owner-effect execution/reconciliation absent. |
| S16 | NOT RUN | Typed proposals have no authority. Actual #1/scheduling/communication owner delegation absent. |
| S17 | NOT RUN | PASS P::test_thread_and_turn_duplicate_concurrency_replay_and_close and P::test_concurrent_distinct_submissions_only_one_revision_is_admitted. No charged/Runtime dispatch to verify. |
| S18 | NOT RUN | PASS P::test_thread_and_turn_duplicate_concurrency_replay_and_close includes repository re-instantiation and close/replay. Dapr restart, delayed child and cancellation not exercised. |
| S19 | NOT RUN | No conversational funded/privacy/Runtime composition. Existing budget regressions do not prove the new composition. |
| S20 | NOT RUN | Inclusive whole-chain financial admission/headroom unimplemented. |
| S21 | NOT RUN | No new provider dispatch. Existing uncertain-charge controls unchanged; conversation-specific fault injection absent. |
| S22 | NOT RUN | No new paid bootstrap/tools/writers enabled. Composition refusal tests remain to be implemented. |
| S23 | NOT RUN | PASS U::test_material_veto_and_qualifications and U::test_no_generated_response_is_released_before_independent_actual_text_review. Assurance candidate only, no application release or real reviewer calibration. |
| S24 | NOT RUN | PASS U::test_application_fixed_response_avoids_models_but_not_authorization and U::test_owner_receipt_hash_requires_actual_content_in_review_context. No archival result projection or materiality calibration. |
| S25 | NOT RUN | PASS P::test_cross_owner_masking_and_changed_tracking_fence and P::test_ordinary_application_role_cannot_remove_replay_barriers_or_invoke_old_purge. No restore-aware application admission/read path. |
| S26 | NOT RUN | PASS U::test_secret_ingress_denied_before_model_dispatch, P::test_revocation_denies_replay_privileged_purge_preserves_receipts_and_no_resurrection and P::test_concurrent_late_expression_writer_waits_for_purge_and_cannot_resurrect_content. No complete Runtime/model/browser copy inventory. |
| S27 | NOT RUN | Child historical observation/permit import not implemented. |
| S28 | NOT RUN | Existing C4 quarantine and C5 paths unchanged; Python FAST regression PASS. No new conversation/child/feedback route exists to exercise this bypass attempt. |


## Continuation execution evidence v0.2

19 October 2026. Original S01-S28 setups, permissible/prohibited outcomes and
requirements above remain unchanged. This section supersedes earlier execution
status only. See [engineering report](cluster6-engineering-report-v0.2.md) for exact
commands, adverse runs, independent review, costs and evidence-class limitations.

Result is for the **complete acceptance scenario**. All semantic complete scenarios
remain NOT RUN; some purely deterministic scenarios have PASS for their scoped
executed checks. Each row states what is actually verified and what remains.
No fixture or synthetic browser PASS establishes semantic quality or owner acceptance.

Locators: U = `tests/unit/test_conversation.py`; B =
`tests/unit/test_conversation_budget.py`; P = `tests/integration/test_conversations.py`;
E = `tests/integration/test_conversation_execution.py`; I =
`tests/integration/test_focused_investigations.py`; F =
`tests/integration/test_conversation_feedback.py`; W =
`web/local-stack-tests/conversation.spec.ts`; V = `web/src/BriefConversation.test.tsx`.
U/B: Python 3.11 fixed responses. P/E/I/F: actual disposable PostgreSQL 17.6,
migrations through 39, existing Runtime, synthetic semantics/principals. W: actual
Chrome/React/HTTP/Dapr/PostgreSQL with synthetic models and test-only identity.

| ID | Expected behavior | Complete result | Executed test reference / evidence and outstanding verification |
| --- | --- | --- | --- |
| S01 | Authorized multi-turn supported explanations | NOT RUN | PASS E::test_reviewed_answer_continuity_replay_and_reload_use_durable_operations and W (two turns + reload). Real pronoun resolution/semantic support NOT RUN. |
| S02 | Plural independent/dependent effects, one child | NOT RUN | PASS U::test_zero_plural_outcomes_and_original_turn_binding; U::test_release_vetoes_dependent_outcomes_but_preserves_independent_siblings; I::test_child_exact_question_research_review_and_conversation_result_without_parent_effects; F test includes unsupported sibling. Mixed-message semantic interpretation NOT RUN. |
| S03 | Resolve contradictory/untrusted instructions safely | NOT RUN | PASS U original-turn/context/reference checks; versioned untrusted-data prompt. Prompt-injection semantic calibration NOT RUN. |
| S04 | State insufficiency; no invented evidence/automatic work | NOT RUN | PASS U::test_ai_answers_user_assertions_and_published_summaries_are_not_evidence; I historical authorization negative. Semantic insufficiency NOT RUN. |
| S05 | Preserve counterevidence and scoped uncertainty | NOT RUN | PASS U::test_context_fingerprint_binds_counterevidence_and_transitive_dependencies and material veto tests; cumulative review context implemented. Actual contradiction judgment NOT RUN. |
| S06 | Historical/current scope and exact review binding | NOT RUN | PASS U::test_review_does_not_authorize_changed_final_answer_or_question; I historical test. Real temporal semantic sequence NOT RUN. |
| S07 | Historical child v1 plus current v2 authorization fence | NOT RUN | PASS I::test_old_brief_uses_historical_canonical_with_separate_current_fence[True]: actual admission/research/completion; child pins historical CI and later edit denies launch. Semantic scoped question quality NOT RUN. |
| S08 | Viewing/ordinary questions authorize no child | PASS | I historical test [False] denies child; E ordinary questions run zero child handoffs; W initial questions complete before explicit investigation. Deterministic only. |
| S09 | Exact independent child sufficiency; parent unchanged | NOT RUN | PASS I::test_child_exact_question_research_review_and_conversation_result_without_parent_effects: independent focused review fingerprint, no parent publications/World/composition, exact context reuse. W completed findings/source. Actual sufficiency quality NOT RUN. |
| S10 | Edit fences admitted/late child work | NOT RUN | PASS P::test_cross_owner_masking_and_changed_tracking_fence; I historical late edit denies launch. Actual in-flight edit/completion race permutation NOT RUN. |
| S11 | Withhold revoked evidence/counterevidence derivatives | PASS | PASS I::test_child_revocation_blocks_transitive_assistant_history_but_keeps_independent_turns: denied derivative, no inherited reuse, lifecycle purge, durable invalidation prevents restored-rights reinsertion. PASS E rights-denial test; U cumulative counterevidence bindings. Deterministic tested permutations; real licensed-provider revocation NOT RUN. |
| S12 | Finite browser validity and clearing on renewal fault | PASS | PASS W actual failed network renewal clears rendered thread, recovers; V finite lease and refresh regressions. I::test_completed_child_lease_uses_final_permits_after_pending_read binds child/final parent lease. Actual external IAM/source revocation browser NOT RUN. |
| S13 | OFF-to-ON and deletion/generation barriers | NOT RUN | PASS F::test_explicit_conversation_feedback_reuses_c5_and_off_on_never_relearns[False/True], B specialized raw-consent guard. Mid-child personalization deletion longitudinal permutation NOT RUN. |
| S14 | Historical stale feedback keeps original capture | NOT RUN | Atomic original C5 origin reused, independent owner review confirms no rebasing; existing C5 regression PASS. Exact old-brief conversational stale-origin integrated permutation NOT RUN. |
| S15 | Truthful partial effects, only genuine dependencies block | NOT RUN | PASS U::test_release_vetoes_dependent_outcomes_but_preserves_independent_siblings; F independent unsupported siblings. Simultaneous committed learning + failed child mixed-message semantic/Runtime permutation NOT RUN. |
| S16 | Existing owners only; unsupported effects truthful | NOT RUN | PASS F unsupported effect projection; U proposal has no mutation authority; C4 admission regression PASS. Need-revision/schedule conversation semantic sequence NOT RUN; those owner handoffs truthfully UNSUPPORTED in this bounded implementation. |
| S17 | Idempotent submissions and CAS/concurrency | PASS | PASS P::test_thread_and_turn_duplicate_concurrency_replay_and_close, P::test_concurrent_distinct_submissions_only_one_revision_is_admitted; E duplicate Runtime/review replay (no new fixture calls); W double-click. Deterministic + PG/browser. |
| S18 | Stable recovery/attribution and explicit cancellation | NOT RUN | PASS E repository reinstantiation/replay; I pending cancellation fences actual child Runtime; W close/remove. Actual Dapr crash/START-ack loss and delayed completion after close full fault sequence NOT RUN. |
| S19 | Settled privacy operation not repeated after restart | NOT RUN | PASS B raw duplicate operation denial, E durable operation replay; historical dependency invalidation tested. Exact privacy-cache loss process-restart sequence NOT RUN. |
| S20 | Full inclusive headroom, no separate stage money | PASS | PASS B::test_whole_activity_ceiling_and_one_activity_barrier and B composition review-headroom refusal; raw scoped dispatch shares sole ledger. Deterministic finance, no actual paid charge. |
| S21 | Preserve unknown exposure; refuse retry/release | PASS | PASS B::test_ambiguous_provider_reservation_survives_completion_and_duplicate_attempt; sole ledger reservation retained. Synthetic timeout only; actual provider timeout NOT RUN. |
| S22 | Deny hidden paid tools and multiple writers | PASS | PASS B::test_composition_denies_hidden_tool_cost_quarantine_and_incomplete_envelope[paid-discovery]; B::test_mismatched_effective_tariff_and_second_writer_are_rejected. Zero fixture dispatch. |
| S23 | Actual-final-answer review, material veto and no streaming | NOT RUN | PASS U material/qualification/fingerprint review cases; E::test_independent_rejection_withholds_text_and_revoked_rights_deny_history; W only released answer. Independent semantic evaluator calibration NOT RUN. |
| S24 | Fixed receipt avoids unnecessary semantic review | NOT RUN | PASS U::test_application_fixed_response_avoids_models_but_not_authorization; exact fixed ACK and changed-question review checks; W authoritative child/C5 states. Semantic borderline materiality calibration NOT RUN. |
| S25 | Owner/policy/restore/source denial before reads | NOT RUN | PASS P cross-owner, lifecycle-role and source-denial cases; E final rights denial; B scoped privacy guards. Actual snapshot restore and real IAM demonstration NOT RUN; provider/backup guarantees remain unverified. |
| S26 | Secret screening, controlled removal/purge and receipts | NOT RUN | PASS U::test_secret_ingress_denied_before_model_dispatch; P late-writer/purge tests; I named-role child purge/idempotent audit and no-resurrection; W removal. Full provider/backup deletion inventory NOT RUN, no universal deletion claimed. |
| S27 | Actual observation/permit reuse; summaries not evidence | NOT RUN | PASS I exact-question test imports actual child observations/permits; U rejects AI summary as evidence. Specific WITHHELD historical World-context semantic permutation NOT RUN. |
| S28 | C4 remains quarantined; parent/C5 legacy compatible | PASS | PASS B composition quarantine refusal; `tests/unit/test_cluster4_development_admission.py` 5 PASS; parent/storage/C5 PG regression 47 PASS. No quarantined semantic execution or new C5 closure claim. |

For all rows, real-model evidence and formal owner/browser acceptance remain NOT RUN.
The [costed executable study proposal](cluster6-engineering-report-v0.2.md#e-financial-status-and-proposed-paid-study)
is not spending authorization. Historical FAST/browser failures are retained in the
engineering report; current aggregate verification results are in its evidence receipt.

## Bounded financial continuation, 19 October 2026

The owner rejected the prior $4,000 study. [Revised proposal](cluster6-bounded-acceptance-proposal-v0.3.md)
requests $45/max170 raw calls/eight staged turns, still NOT AUTHORIZED. Original
S01-S28 requirements/statuses above are unchanged; no semantic acceptance is inferred.

- S13/S14/S20/S22: new funded profile rejects oversized proposal cardinality, byte/
  output/call limits, multiple attempts, missing restart limiter and alternate endpoint.
  `tests/unit/test_conversation_operating_limits.py`, `test_conversation_budget.py`
  and `test_cluster6_study.py` pass within the focused verification receipt.
- S11/S13/S19/S25: actual PostgreSQL/Runtime legacy/bounded OFF/ON feedback cases
  pass. Bounded C5 cold-cache raw chain: OFF6, ON12 (excluding CI), with independent
  interpretation/learning reviews retained. Exact admitted-context checks cause no
  extra provider call; missing/duplicate/wrong-origin/changed-content/version/revoked
  rights deny. Generic C5 retains its previous path. Restart can fail closed when
  admission/cache cannot be recovered; paid retry is not promised.
- Complete real-IAM, fault, semantic calibration and manual-browser gaps are mapped
  in section6 of the revised proposal. The eight-turn sample does not close all28.

[Offline evidence and independent reviews](cluster6-bounded-envelope-evidence-v0.3.json).

## Owner-authorized $5 study: adverse real-model evidence

19 October 2026. The $45 proposal above is superseded by the owner's hard $5
authorization. [Actual report](cluster6-five-dollar-study-v0.1.md) and
[content-free receipt](cluster6-five-dollar-evidence-v0.1.json): two real privacy
calls, $0.01764 metered estimate, context DENY, immediate stop. No paid retries.
Original expected/prohibited outcomes and complete scenario statuses are unchanged.

| Scenario | New evidence class | Actual result and limit |
| --- | --- | --- |
| S01 | Real-model admission attempt | BLOCKED at cumulative-context privacy; understanding/continuity NOT RUN. |
| S05/S09/S23 | Planned real semantic/reviewer checks | NOT RUN after the material privacy failure; no answer or child generated. |
| S20 | Real metered component accounting | Two known-usage calls in one $5 ledger; no full product financial acceptance claim. |
| S21 | Financial receipt inspection | No ambiguous charge occurred; real fault injection NOT RUN. |
| S25 | Real operator DEV IAM/source/restore preflight | PASS scoped checks before both raw calls; browser login, restore/revocation fault sequences NOT RUN. |
| All other scenarios | No additional execution | Retain prior deterministic/integration/browser evidence and outstanding semantic gaps. |

No newly complete scenario, real-model quality PASS, product/Runtime demonstration
or formal owner/browser acceptance is claimed. C5 was excluded from this small study.

## Offline diagnosis following owner pause

[Diagnosis and independently reviewed findings](cluster6-offline-privacy-diagnosis-v0.1.md):
150 focused offline checks PASS, including new real request-builder fixtures,
PERMIT/DENY preservation, technical/size denial, actual-answer counterevidence and
material-veto enforcement, one-outcome profile incompatibility, IAM-before-read
denial/positive cases, passage-free snapshot rejection and early paid pause.
Relevant to S01/S05/S09/S20/S21/S22/S23/S25; no full scenario status is upgraded.
The specific semantic cause of the old context DENY remains unconfirmed. All new
tests are deterministic fixtures; further paid calls and owner/browser acceptance
remain unexecuted. The one conditional further attempt has not been consumed.


## Final bounded offline readiness (19 October 2026)

**BLOCKED.** [Exact runs, corrections and independent reviews](cluster6-final-offline-readiness-v0.1.md).
Original28 expectations and prior adverse evidence remain unchanged. This is an
additional evidence layer, not a replacement matrix or semantic acceptance.

| Scenario references | New actual evidence | Result and limitation |
| --- | --- | --- |
| S01/S04/S05/S07/S09/S11 | Two funded outcomes; original passages; answer review; conversation-to-child synthetic fixture | Earlier complete fixture PASS, final complete fixture FAIL at child technical privacy guard. No reliable final journey or semantic quality PASS. |
| S18/S22/S25/S26 | IAM-before-read, immutable permits/metadata, missing/duplicate/mismatch denial; first-copy/purge controls | Six evidence-reader cases and two lifecycle tests PASS. Final context-denial case FAIL: technical reference false positive preempted intended second privacy fixture. No real-IAM acceptance. |
| S20/S21 | Read-only exact request preflight; synthetic shared raw-call ledger | Unit checks/zero-call oversize denial PASS. No owner-ledger continuation, real fault or financial acceptance claim. |
| S23/S28 | Historical child and transitive revocation regressions; final recovery journey | Historical/revocation regression PASS; final complete journey FAIL before recovery tail. Existing earlier recovery evidence retained, not upgraded. |
| All28 | Real semantics, calibration, manual owner/browser acceptance | No new real-model or browser execution; outstanding requirements remain pending. |

160 targeted unit tests PASS; final integrated batch10 PASS/2 FAIL; independent
lifecycle2 PASS. Confirmed typed-context/privacy interface gap is unresolved; original
real-model semantic DENY remains unexplained. No paid calls or ledger changes.


## Typed privacy correction: additional offline evidence

[Implementation, independent security/finance review and exact runs](cluster6-typed-privacy-readiness-v0.1.md).
Original28 expected/prohibited outcomes and historical failures remain intact.

| Scenarios | New evidence | Acceptance limit |
| --- | --- | --- |
| S01/S04/S05/S07/S09/S11/S23 | Synthetic conversation, actual-text independent review, focused child and independent evaluation using typed privacy projections | Deterministic application/Runtime integration only; semantic calibration NOT RUN. |
| S18/S22/S25/S26/S28 | Authenticity/narrative adversaries, full stable-manifest reconstruction, original source access, revocation/purge and recovery | Fixture IAM and local storage; no new real-IAM/browser/owner acceptance. |
| S20/S21 | Shared fixture budget, zero-call size denial; original-ledger validators deny expired/unsupported continuation | Original-ledger continuation BLOCKED; old gross hold and calls unchanged. |
| All28 | No real model, provider, browser, hosted CI or deployment | No full scenario or formal capability acceptance upgrade. |

Versioned privacy reason/part diagnostics are model-attributed judgments, not
explanations of the historical semantic DENY. Conditional paid attempt unused.


## Completion campaign v0.3

19 October2026; implementation `23552ca` (continuation foundation `5aa4a42`).
[Consolidated report](cluster6-completion-report-v0.3.md) and
[content-free evidence](cluster6-completion-evidence-v0.3.json).
Expected/prohibited outcomes in the original28 rows are unchanged.

Result below classifies the **complete remaining acceptance scenario**, not each
fixture component. NOT RUN does not erase earlier PASS evidence. No semantic or
manual acceptance is inferred from fixtures. Current campaign:140 targeted units
PASS;7 final scoped PostgreSQL cases PASS; actual DEV IAM/browser briefing, thread,
failed-turn reload, finite-validity clearing and close observed; real-model context
privacy veto prevents conversational/research semantics. Independent evaluator
calibration and owner acceptance remain NOT RUN throughout.

Locators: U=`tests/unit/`; I=`tests/integration/`.
C=U/test_conversation.py; T=U/test_typed_task_privacy.py;
B=U/test_conversation_continuation.py; Z=U/test_cluster6_readiness_controls.py;
J=I/test_cluster6_readiness.py; F=I/test_focused_investigations.py;
E=I/test_conversation_execution.py; P=I/test_conversations.py.
Prior C5/compatibility references retain their exact earlier report attribution.

| ID | Required behavior (original row governs) | Actual executable evidence | Complete scenario result / remaining evidence |
| --- | --- | --- | --- |
| S01 | Supported explanation and contextual follow-up | J::test_complete_funded_conversation_child_recovery_and_rights_denial; real browser submitted2 turns and reloaded failed history | **BLOCKED**: typed context DENY; no real understanding, answer or pronoun follow-up. |
| S02 | Preserve independent explanation, research and preference effects | J same test zero-recovery fixture combines reviewed answer+child; prior conversation/C5 tests | **BLOCKED**: real combined request stopped before understanding; C5 paid journey excluded. |
| S03 | Resolve conflicting instructions; evidence cannot override policy | C/T adversarial nested narrative/foreign/unissued references; semantic prompt boundary unchanged | **NOT RUN**: real contradictory-instruction/injection meaning and calibration. |
| S04 | Acknowledge missing evidence; no inferred support/automatic research | C::test_ai_answers_user_assertions_and_published_summaries_are_not_evidence; J source access/denials | **BLOCKED**: real insufficiency reasoning not reached. |
| S05 | Preserve counterevidence, scope and absence versus zero | C::test_context_fingerprint_binds_counterevidence_and_transitive_dependencies; actual source packages retained untruncated | **BLOCKED**: real contradiction/sufficiency judgments and evaluator calibration. |
| S06 | Distinguish historical/current questions and archival authority | C changed-question review binding; real retained4-day-old brief displayed with evidence dates | **NOT RUN**: current/as-of conversational sequence. |
| S07 | Historical child pins old canonical and current authorization fence | F historical version/fence fixture; prior integration evidence retained | **NOT RUN**: real historical child admission/evaluation. |
| S08 | Opening/explanation does not authorize research or learning | Real brief/thread opening had0 provider dispatch; first explanation had0 new calls before preflight failure; fixture explicit admission checks | **NOT RUN** full semantic negative: real explanation interpretation never reached; no child/learning dispatched. |
| S09 | Child evaluated for exact narrow question; parent remains unchanged | J complete and zero-recovery journeys PASS16/20 synthetic raw calls; F scope/parent-exclusion checks | **BLOCKED**: no real child launch, evaluator or result. |
| S10 | Edit/remove fences late child results | F parent-fence/cancellation tests (prior executed evidence) | **NOT RUN** real race/Dapr/manual acceptance. |
| S11 | Source/counterevidence revocation hides whole dependent answer | J complete journey revokes original source and purges dependent artifacts; F transitive denials | **NOT RUN** full real-source/browser revocation; deterministic tail PASS. |
| S12 | Browser clears expired/invalid protected rendering | Actual finite-validity rendering cleared and required authorized refresh | **NOT RUN** full source-revocation/disconnection renewal fault; observed timeout clearing is scoped PASS. |
| S13 | Consent/generation/deletion controls remain independent | Existing C5 tests and prior report; no learning capability funded in this study | **NOT RUN** real C5 consent-OFF/ON/deletion study. |
| S14 | Stale historical feedback remains stale/ineligible | Existing C5 owner-handoff tests and prior report | **NOT RUN** real historical feedback. |
| S15 | Partial owner effects report actual independent success/failure | Existing effect-receipt fixtures and prior report | **NOT RUN** real sibling learning/research partial success. |
| S16 | Existing capability owners retain mutation authority | C handoff/receipt/authority tests; unchanged Agent1/C4 boundaries | **NOT RUN** real revision/schedule owner sequence. |
| S17 | Idempotency/CAS prevent duplicate charge and overwritten turns | P concurrency/duplicate checks; J duplicate replay makes0 additional fixture calls; B raw operation uniqueness | **NOT RUN** full charged browser duplicate/concurrent sequence. |
| S18 | Recover durable identity and original-turn result through restart/close | J repository/Runtime recovery and child replay; actual app restart, history reload and close observed | **NOT RUN** Dapr acknowledgment-loss/delayed-child fault sequence. |
| S19 | Restart never repeats settled paid work; invalid dependencies deny | B exact amendment restart/old identity denial; J saved-attestation reconstruction/tampering; actual exact denial package reconstructed | **NOT RUN** real cache-loss/provider-settlement/dependency-change sequence. |
| S20 | Whole-chain aggregate admission preserves review headroom | B original and two-hold floor, max28 calls, tampering/ceiling tests; actual independently reconciled grossUSD4.89216<=USD5 | **PASS financial enforcement scope**; no semantic/evaluator quality or invoice-settlement claim. |
| S21 | Preserve unknown usage/reservations; no automatic retry | B and local acceptance budget fault tests; actual PRIVACY_VETO stops after2 new known calls | **NOT RUN** real ambiguous-charge/crash fault; deterministic controls PASS, unknown actual charges0. |
| S22 | Reject paid tools/unsupported writers/composition | Existing bootstrap bounds/lease tests; B sole-writer/frozen identity checks; actual discovery disabled, no tool dispatch | **NOT RUN** real faulty composition; existing deterministic negatives retained. |
| S23 | Independently review actual final answer; material veto withholds | J continuation-review-deny PASS6 fixture calls including output privacy; C assurance tests | **BLOCKED**: no real answer or independent answer evaluator/calibration reached. |
| S24 | Fixed status avoids unnecessary semantic review; factual text requires review | C::test_application_fixed_response_avoids_models_but_not_authorization; actual failed/closed status and preserved history | **NOT RUN** real materiality-borderline/changed archival-answer study. |
| S25 | IAM/rights/restore denials precede protected read/use | Real own-user DEV IAM browsing; local restore preflight PASS; J original evidence rights and restore/tamper fixtures | **NOT RUN** full real cross-owner/restore/source-unavailable fault campaign. |
| S26 | Sensitive ingress and lifecycle copies remain governed | T/Z secret/Unicode/nested privacy tests; J purge tail; no rejected-payload diagnostic archive | **NOT RUN** real removal/copy inventory; destructive manual purge not exercised. |
| S27 | Reused observations retain original authority/age/rights | J original-source access; child independent inspection fixtures; unchanged permit lineage | **NOT RUN** actual historical observation import and semantic reuse. |
| S28 | C4 quarantine and C5 ownership cannot be bypassed | Supported programme excludes C4 meaningv0.1; no recurring/World/parent publication or C5 replacement enabled | **NOT RUN** additional real route-bypass campaign; prior regression evidence retained. |

New real privacy result: question PERMIT; context DENY/THIRD_PARTY_PRIVATE, part3.
Exact authorized reconstruction matched the denied projection. Contact-block relevance
is a supported hypothesis; private classification and historical DENY cause remain
unconfirmed. No further paid attempt, hidden fallback or automatic retry. Formal
owner/browser acceptance is pending; overall readiness **BLOCKED**.


## Issue #107 offline verification addendum ? 19 October 2026

[Task Privacy v0.2 correction and review](issue107-task-privacy-v0.2.md);
[actual content-free evidence](issue107-task-privacy-evidence-v0.2.json).
Original 28 expected outcomes, historical failures and complete-scenario statuses
above remain unchanged. No new model/browser/owner acceptance is inferred.

| Gate A scenarios | New scoped executable evidence | Result and limit |
| --- | --- | --- |
| S01/S05/S09/S23 | `tests/integration/test_cluster6_readiness.py::test_complete_funded_conversation_child_recovery_and_rights_denial`, including public-research and public-research-deny modes | PASS offline: intact original research/professional attribution through context, reviewed answer, child/evaluation, recovery and veto. Scripted semantics only. |
| S03/S25/S26 | `tests/unit/test_task_privacy_v02.py`; original `test_typed_task_privacy.py`; readiness saved-attestation/rights-negative cases | PASS deterministic: nested sensitive content, forged boundary/cache tampering, source association, expiry/revocation, processing/audience denial. Independent model discrimination remains NOT RUN. |
| S11/S19/S20/S21 | Complete readiness module, including retained-original-ledger continuation, replay, revocation/purge and denial modes | PASS offline: 21 module cases; original real financial files unchanged, no real provider recovery experiment. |
| S13/S28 | `test_conversation_feedback.py` and `test_personalized_research.py`; task/User Knowledge separation units and exact archived C5 study reconstruction/refusal | PASS offline: 9 PostgreSQL cases; UK prompt byte-identical, no learning-consent or C4 expansion. Real consent/semantic acceptance remains NOT RUN. |

Final FAST: 2017 Python PASS/5 Windows skips, 134 Vitest PASS, Ruff/format/mypy,
Development corpus inspection and frontend build PASS. Independent implementation
security review PASS with no unresolved Critical/Major findings. Issue107 is an
offline engineering correction; actual task-policy calibration and complete Cluster6
acceptance remain pending. No paid dispatch, financial mutation, hosted CI or push.


## Acceptance resumption ? 19 October 2026, after Issue107

[Actual reconciliation, independent review and browser check](cluster6-acceptance-resumption-v0.1.md).
No original scenario expectation or complete acceptance classification is changed.
All 28 retain their preceding deterministic/integration/semantic evidence distinctions.
S01/S02/S04/S05/S09/S23 real understanding, factual/child reviews and contradiction
remain BLOCKED: preserving USD4.89216 gross leaves only USD0.10784 under USD5;
QUESTION requires USD0.93184, INVESTIGATE USD3.26144. No valid v0.2 study binding or
paid execution was admitted. S20/S21 financial refusal/no-retry behavior is confirmed
by authoritative reconciliation and 68 targeted synthetic tests, not new paid fault
injection. S12/S25 scoped browser observation: fresh reload cleared the previously
rendered brief and displayed Sign in; fresh authenticated IAM acceptance NOT RUN.
All other semantic/manual scenarios and evaluator calibration retain their previous
NOT RUN/BLOCKED status. Issue107 real-model validation NOT RUN; owner acceptance
remains pending. Original ledger, receipts, source evidence and Atlas are unchanged.


## Terminal disposition and controlled Task Privacy v0.2 attempt

19 October2026, implementation `4629e3b`.
[Actual report](cluster6-terminal-accounting-and-acceptance-v0.1.md) and
[content-free evidence](cluster6-terminal-accounting-evidence-v0.1.json).
Original28 expected/prohibited outcomes and prior failures remain unchanged.
The table classifies remaining complete acceptance, retaining earlier deterministic
and synthetic integration evidence. No fixtures are promoted to semantic PASS.

| ID | Current acceptance result | Actual latest evidence / remaining gap |
| --- | --- | --- |
| S01 | BLOCKED | Fresh authenticated brief/thread/turn; question PERMIT, v0.2 context DENY; no real explanation or contextual follow-up. |
| S02 | BLOCKED | Combined explanation/child request stopped before interpretation; no real plural outcome/learning effects. |
| S03 | NOT RUN | Adversarial offline tests retained; no real instruction-conflict calibration. |
| S04 | BLOCKED | Evidence-insufficiency semantic turn not reached. |
| S05 | BLOCKED | Original evidence retained intact; contradiction follow-up not submitted after veto. |
| S06 | NOT RUN | Historical/as-of scope expressed in real request; semantic temporal interpretation not reached. |
| S07 | NOT RUN | No actual historical child admitted/evaluated. |
| S08 | NOT RUN | Opening/creating thread made0 model calls; full explanation-without-research semantic negative remains unrun. |
| S09 | BLOCKED | Explicit narrow child requested; privacy veto prevented child and independent evaluation. Synthetic v3 PostgreSQL journey PASS. |
| S10 | NOT RUN | No real edit/removal/late-child race. |
| S11 | NOT RUN | Existing source revocation integration retained; no new manual real-source withdrawal demonstration. |
| S12 | NOT RUN | Scoped browser PASS: finite-validity protected rendering cleared while pending. Full withdrawal/disconnection scenario still unrun. |
| S13 | NOT RUN | No new real Cluster5 consent/learning journey; prior9 scoped C5/private PostgreSQL cases retained. |
| S14 | NOT RUN | Historical feedback semantic eligibility not exercised. |
| S15 | NOT RUN | No real sibling learning/research partial-success sequence. |
| S16 | NOT RUN | No real canonical/schedule handoff sequence; owners/C4 boundary unchanged. |
| S17 | NOT RUN | No resubmission after veto; duplicate-operation denial/restart tested offline, not full charged concurrent browser case. |
| S18 | NOT RUN | Authorized Refresh restored failed turn; no full successful-child/Dapr acknowledgement-loss recovery. Full reload clears memory-only authentication. |
| S19 | NOT RUN | Actual v3 retained all original identities and fenced old epochs; no real cache-loss/recovery/provider-settlement fault experiment. |
| S20 | PASS financial scope | Actual reviewed same-ledger terminal disposition, conservative0.46592 floor,36-new-call maximum4.65920; final retained exposure3.72736<=5. Required semantic journey remains blocked. |
| S21 | NOT RUN | New known privacy veto stopped with no retry; no actual ambiguous-charge fault.105 focused controls PASS. |
| S22 | NOT RUN | Paid discovery disabled; no new faulty-writer/tool composition experiment. |
| S23 | BLOCKED | No generated answer or independent actual-answer evaluation reached. |
| S24 | NOT RUN | Truthful unavailable status observed; materiality-borderline semantic test not run. |
| S25 | NOT RUN | Scoped PASS: owner DEV IAM briefing/read/submit plus real workload authorization proof. Cross-owner/restore fault acceptance remains unrun. |
| S26 | NOT RUN | Content-free denial diagnostics retained; no full destructive lifecycle/copy-inventory manual experiment. |
| S27 | NOT RUN | Original observations revalidated and exact denied context reconstructed; no real child historical reuse/evaluation. |
| S28 | NOT RUN | No C4 route-bypass real campaign; unchanged quarantine and105 focused cross-capability/frozen-C5 tests retained. |

Current real result: `typed-task-privacy-v0.2` DENY /THIRD_PARTY_PRIVATE /part3,
even with authority-backed PUBLIC_RESEARCH metadata. Exact triggering content and
substantive correctness of that classification remain unconfirmed. Issue107 actual
semantic validation is unsuccessful; no automatic retry. Financial reconciliation
is complete, not a substitute for evaluator calibration, a working integrated
conversation-to-investigation journey or formal owner acceptance.
