# Bounded PIB DEV capacity update

11 November 2026. Owner approval: [#168 capacity/deployment decision](https://github.com/suyog19/personalized-information-brief/issues/168#issuecomment-6801289045). This document describes a source/configuration candidate, not a live acceptance. Keep #168 open.

## Narrow source changes

`cloud-live-partition-v0.3` retains the existing authority keys, whole-configuration digest, exact funding/ledger matching, tariff/provider guards and positive bounded funding partitions. Only v0.3 permits up to USD4 per run; v0.1/v0.2 retain USD3. Advanced capability/IAM/source restrictions are unchanged.

An optional `ResearchProgram.tool_allocation` uses `research-tool-allocation-v0.1`, with positive `initial_tool_calls` and one to three `recovery_tool_calls`. Their sum must equal `limits.max_tool_calls`. Its exact version is pinned in `research_versions`, and the programme fingerprint binds the values. Absent allocation serializes exactly as before. Focused children retain their own smaller limits without reserving a reviewer-acquisition route they cannot execute. It introduces no migration, new financial ledger or automatic recovery entitlement.

PostgreSQL regression exposed a pre-existing privacy false rejection when `original_review_ref` contains card-like digits inside its generated identity. Only the complete `res_<32 hex>:research-action:<step>[:gap-baseline]:review` value is recognized as a typed reference in that field. Literal cards, credentials, malformed references and narrative fields retain the strict scan. Deterministic PostgreSQL cases preserve both successful correction and the original financial refusal; no provider answer or publication decision changes.

Initial decisions see only their phase remainder. Before every new initial tool claim, the existing budget wrapper passes a tool-count tail to the existing programme/Runtime boundaries; the run lock repeats that resource check atomically. Exact existing operations retain their replay/uncertainty ownership. This initial quota is not a full finishing-cost forecast. Genuine recovery still requires the original review/candidacy, retained permitted candidates, complete existing #169 envelope and current per-operation source checks. Recovery actions are bounded by both phase/global limits; unused initial slots do not enlarge the recovery quota.

## Planned DEV profile

Preserve all currently approved correction, acquisition, independent review, source-rights correction, composition and Fidelity branches. Attention, recurring, world/personalization and feedback remain in their existing separately authorized state; a capacity approval does not activate them.

Use a new immutable programme for changed finite profiles/quotas/USD limits, with a fresh legitimate source-policy enrollment bound to the new fingerprint and the unchanged source restrictions/expiry. Retain old programmes, credentials, keys, policy witnesses, user/research state and financial records. Use `research-token-capacity-v0.1` for 2,000,000 cumulative tokens on future admissions; do not reinterpret historical runs.

The planned ordinary/recovery quotas are **four plus two**, six total: initial research gains one opportunity over the prior three-tool configuration, and a legitimately admitted recovery can discover then inspect or use retained leads. This is an explicit resource partition, not a reviewer-gap instruction. Initial work can finish naturally earlier; insufficient coverage must be reviewed honestly. No response, source selection or independent verdict is forced.

A candidate full input policy is decision 160,000; synthesis 192,000; evaluation 224,000; composition 96,000; Fidelity 112,000 bytes; other roles retain 56,000. All output ceilings remain 4,096. Bounds include instructions, escaped context, provider schema and protocol margin. The failed synthesis reconstructs to 75,746 bytes; representative six-source long-heading context plus bounded repair growth motivates larger profiles. These finite caps refuse overflow rather than truncate evidence and do not guarantee every schema-valid future context fits.

With Attention unchanged OFF and no selectors, two prospective acquisition actions plus all enabled synthesis/reference repair, fresh review/audit repair and two composition/Fidelity attempts require at most **1,608,960 prospective tokens / USD3.559600**, using full role ceilings and two USD0.007 tools. Admission must additionally account for settled/reserved prior usage, current exact quotes, programme headroom and the entire monitored USD40 window. The full-ceiling preflight therefore requires prior usage at most 391,040 tokens and USD0.440400; exact current quotation can improve that conditional result. Do not replace future caps with averages. Initial work is not guaranteed to stay below these thresholds; live refusals remain valid and no speculative paid retry follows.

The USD40 window includes prior costs, new holds and AWS/verification accrual. Existing programme funding is not automatically refilled by the campaign approval. The historical USD0.255726 obligation must remain in its original retained archive/ledger, never silently settled or imported as a fabricated new receipt.

## Verification and handoff

Run focused configuration/legacy-funding tests, allocation validation, real PostgreSQL quota/admission/fresh-review/composition and cold-resume scenarios, existing financial/source/crash/replay regressions, lint/format/type checks and relevant Dapr workflow checks. Fixtures establish control paths, not real-model quality. Record exact commands/results, source/images/configuration fingerprints and any unrun checks privately.

For deployment, reuse the existing SSM/Compose/operator lock, admission fences, graceful drain, clean encrypted checkpoint and protected journal. No instance/database reset, forced stop, schema rewrite or ledger release is required. Preserve both policy witnesses and rollback source/configuration identities. Verify unchanged durable witnesses before reopening Consumer. Real Platform ADMIN enrollment and Consumer sign-in remain mandatory; OTPs are entered directly, never copied into chat/scripts.

After unpaid readiness and current expiry/budget checks, the owner authorizes exactly one normal real-provider journey. Capture original requests/responses and actual review/publication outcomes. No natural acquisition means Phase 2B remains unproven; a failed charged operation is not retried under a new identity. Do not claim deployment or quality acceptance from this document.
