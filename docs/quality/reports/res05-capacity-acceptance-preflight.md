# RES-05 capacity acceptance: unpaid preflight, 20 October 2026

Status: **AWAITING FINANCIAL APPROVAL**. RES-05 is not Complete. No model or
source-provider calls were dispatched. No Development/Validation campaign was run.
Branch: `feat/res05-functional-acceptance`, based exactly on
`c04a2425d6d22b975e50174a4f7ba5e396d21d3f`.

The fresh parent/child programme configurations, shared allowance template and
child financial binding are staged privately with explicit pending-approval refs.
They are not installed or active. Financial approval precedes installation; no
approval, reserve release or provider settlement is inferred from this preflight.

Proposed authorization: **USD20 incremental, at most 86 billable/potentially
billable model calls**, Standard/no cache writes, configured conservative rates
USD2/M input and USD10/M output, with no paid search. This is a reservation ceiling,
not a predicted invoice. Existing unknown exposure remains separately retained.

| Journey | Maximum calls | Conservative reservation |
|---|---:|---:|
| Parent, inclusive of privacy and final composition/review | 40 | USD10.956800 |
| Focused child, inclusive of conversation, privacy, research and review | 46 | USD8.633600 |
| Total | 86 | **USD19.590400** |

Actual platform functions used: `model_capacity_preflight`,
`ConversationOperatingLimits.call_bounds/capacity_plans`,
`ActivityCapacityPlan.reserve`, and cold-start `conversation_preflight`.
The parent uses an intentionally conservative all-role envelope for
`2*12 + 2*6 + 4 = 40` calls. The child uses the platform's exact 46-call role plan:
one conversation, 13 interchangeable research/review, and 32 privacy slots.
Child admission remains feasible after consuming every parent slot and its entire
reservation. The illustrative maximum-parent input to this read-only calculation
is not a financial ledger or fabricated execution receipt.

Both Runtime drafts allow 12 model calls, six steps, four source inspections,
single attempts, 1,300,000 aggregate tokens and USD3.30 per Runtime. The platform
reports a full Runtime envelope of **1,250,304 tokens / USD3.287040**, within both
limits. These component limits do not add to the sole USD20 shared allowance.

Output profiles retain the integrated defaults: decision 1,536; synthesis 8,192;
independent evaluation 6,144; privacy 1,024; composition 6,144; fidelity 4,096.
Decision/synthesis/evaluation/composition/fidelity inputs are raised to 96,000
bytes; privacy remains 72,000 and other profiles retain their defaults. Matching
policy digests are required across Runtime, funded model and child binding.

Retained v0.10 request reservations, including schema/protocol overhead and the
317-byte capacity instruction, measure 27,565 bytes for decision, 45,242 for
synthesis and 37,250 for independent review. Offline capture of the two actual
retained outputs through the privacy request builder measures 6,122 and 10,000
bytes. No required evidence was removed, and no privacy verdict was requested.
These measurements establish retained-input fit, not future response sizes.
Every newly generated parent/composition/child request must pass its actual
pre-dispatch bound; overflow stops execution without truncation or automatic retry.

Signed DEV workload IAM verified owner allow and unknown-subject deny for context
and research, plus allow on the selected parent. PostgreSQL, all packaged
migrations, native Dapr outbound health, privacy/sanitizer configuration and restore
reconciliation passed. Existing exact-source RFC 9309 rights, attribution,
retention and expiry were preserved and configuration validation passed. There
are no pending outbox entries, owned active runs or installed proposed programmes.
The PII application remains stopped; owner OTP/browser acceptance is pending.

Proposed parent: explicitly rerun the existing accepted one-shot RFC 9309 need
through normal `research.start(..., rerun_of=...)`, genuine source inspection,
independent sufficiency review and the final briefing path. Its selected completed
predecessor has nine successful, exactly settled operations, zero unresolved
exposure and passes the existing `_rerun_eligible` calculation. Admission will
recheck live ownership, canonical version, rights and financial status.
The separate stopped `provider_incomplete` parent remains ineligible and untouched.

Proposed child, only after eligible parent publication: “Investigate RFC 9309
section 3: what warning does it give about listing paths and confidentiality?
Inspect the official section; do not change the tracked parent need.” Use the
normal brief conversation/focused-investigation path, exact admitted child scope,
privacy and independent review. Issue the child binding once against the actual
settled parent prefix, retaining the same ceiling and policy; no continuation or
refill. Any uncertainty/veto stops the journey. Owner browser verification of both
results and durable history is required before recommending capability acceptance.

Verification: `.venv-ci/Scripts/python.exe -m pytest
tests/unit/test_model_capacity.py tests/unit/test_local_acceptance_budget.py
tests/unit/test_conversation_budget.py tests/integration/test_openai_adapter.py
-q -p no:cacheprovider`: **49 passed**, 5.03s. Includes simulated provider failure
diagnostics, incomplete-response accounting and bounded no-ambiguous-retry behavior;
no real provider completion is claimed. No production code changed. Full suites,
new PostgreSQL/Dapr synthetic campaigns and browser tests were not run.

Private drafts, calculations, read-only inspection scripts and receipts are under
`local-dev-private/res05-capacity-acceptance-20261020/`. SHA-256 verification of all
340 sealed files across the three previous RES-05 campaign directories found zero
changes. No historical ledger, user intent, workbook, merge or deployment changed.
