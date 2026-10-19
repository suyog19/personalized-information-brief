# Cluster 6 Gate A requirement/scenario matrix v0.1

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
