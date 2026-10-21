# Source Directory Stage D/E: non-paid preflight stop

21 October 2026, checked at 04:42:33 UTC (10:12:33 IST).
Branch `feat/cluster7-discovery-reuse`; HEAD remains
`aa2b0bd2622dc71936deb9d0de60e7340e629a65`, with the uncommitted Stage B work intact.

The owner authorized at most USD12 across all metered operations and at most six
research runs for the three approved A/B questions. Execution was conditional on
a successful non-paid preflight, with an explicit instruction to stop on failure.

**Preflight did not pass. Execution stopped before any paid operation.**

## Observed checks

| Check | Result |
| --- | --- |
| Local application | FAIL: `pii-local-dev-pii-runtime-1` is exited with code 1; PostgreSQL and Dapr supporting containers are running |
| Selected configuration parses and passes `ResearchConfiguration.valid()` | PASS, static configuration validation only |
| Configured model | OpenAI `gpt-6-sol`, matching the proposed model; live authenticated admission NOT VERIFIED |
| Configured discovery | `EXA_METADATA`; `discovery_admitted()` returns true for current configuration |
| Source grants | Ten configured grants currently permit fetch/retain/display; all declare independent-original acquisition. Question-specific URL/redirect rights have NOT been verified |
| Configuration expiry | 27 October 2026, 05:28:17 UTC; not expired at this check |
| Tariff/token-plan validation | FAIL: existing `validate_research_token_plan()` rejects the selected configuration |
| Experiment budget binding | NOT ESTABLISHED: the selected configuration is an existing USD28 program with a USD6 UAT reserve; this is not evidence of a separate USD12/six-run aggregate experiment envelope |
| Signed owner/workload IAM and registered-program readiness | NOT RUN: application is stopped; no copied session, fake principal or authentication bypass used |
| Live privacy admission | NOT RUN |
| A/B model/provider/context parity and directory toggle in running application | NOT VERIFIED |
| Live model/provider capability probe | NOT RUN; no metered reconnaissance performed |

Configured per-run limits are USD1.40, 20 model operations, 12 tool operations and
300,000 total tokens. Configured tariffs are USD0.000002/input token and
USD0.000010/output token; these are retained configuration values, not freshly
verified vendor prices. The existing conservative funding check requires
`ceil(1.40 / 0.000002) = 700,000` tokens, exceeding the configured 300,000-token
limit. This specifically fails that monetary-plan readiness guard; it does not
prove every individual request is unaffordable. No limit was enlarged or guard
weakened to obtain a pass.

Existing local formation ledgers were inspected only for content-free budget
metadata and remain unchanged. Their presence and historical allowances do not
establish a new experiment-specific aggregate ceiling. Their balances, private
operation contents and identifiers are not copied into this report. No historical
reserve was released, ledger reset, program installed or approval overwritten.

The signed preflight and real browser journey were not attempted after these
failures. The application was not restarted/rebuilt/reconfigured. No hosted CI,
deployment, push, PR, merge, source acquisition or model operation occurred.

## Expenditure and outcomes

- New metered expenditure: **USD0.00**.
- New research runs: **0 of 6**.
- New model/evaluation/formation/privacy/provider dispatches: **0**.
- New unresolved charged exposure: **none**; historical accounting is unchanged.
- A/B comparisons: **NOT RUN** for LoRA/QLoRA, FAISS versus pgvector and the 2023
  men's Cricket World Cup final. There are no comparative quality, coverage,
  efficiency or briefing observations to report.
- Manual browser evidence: **NOT RUN**. No synthetic journey is substituted.

| Acceptance criterion | Current outcome |
| --- | --- |
| AC1 | Stage B selection-bound/provenance engineering evidence retained; real-model relevance NOT EVALUATED |
| AC2 | Stage B advisory/open-discovery engineering evidence retained; no new live demonstration |
| AC3 | Stage B sufficiency/revision/search-limit engineering evidence retained; semantic coverage NOT EVALUATED |
| AC4 | Stage B fail-open/security/recovery engineering evidence retained; no new live verification |
| AC5 | NOT RUN: overall preflight failed |
| AC6 | NOT RUN: overall preflight failed |

Recommendation: **keep default enablement off pending effectiveness evidence**.
This stop is not a finding of research benefit or regression. Functional acceptance,
owner acceptance, cluster closure and merge are not claimed.

Before another evaluation attempt, restore the authorized local application,
reconcile its tariff/token-plan configuration and establish experiment-specific
accounting that enforces the USD12 aggregate and six-run limits across research,
formation/privacy and evaluation. Then repeat the non-paid signed/configuration/
rights/privacy/comparability preflight. No remediation or paid retry is authorized
by this report; the USD12 approval has not been consumed or automatically resumed.

See [Stage B implementation and verification](curated-source-directory-v0.2-report.md)
for the existing engineering evidence and approved question wording.
