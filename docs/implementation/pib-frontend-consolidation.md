# PIB frontend consolidation

## Assessment

The comparison used main at `eac20320`. The Academic Demo application supplied the presentation and request flow. The former combined application supplied administrative controls and several owner actions. The former public consumer application supplied the Platform browser-session flow.

| Existing workflow | Coverage before consolidation | Location in PIB |
| --- | --- | --- |
| Create a request, answer or skip clarifications, review accepted intent, edit or remove a saved request | Academic Demo and former combined app. Public consumer supported creation, clarification and editing. | My requests and Request & settings. The public build offers the operations supported by its existing bridge. |
| Recover interrupted intent formation | Former combined and public consumer apps. | Request detail shows the version-bound draft and offered recovery actions. Edits use the current ETag. The public mode retains the uncertain-create guard. |
| Start, cancel and rerun research. Select Live Internet or Snapshot Library when available. | All relevant profiles. Checkpoint resume and change evidence were in the former combined app. | Request header and Run analysis. Resume, source selection and retry follow the existing backend response. |
| Published briefs, previous versions, qualified quotations and sources | Reading layout and history in Academic Demo. Quotation and Attention attribution in the former combined app. Exact brief URLs in public consumer. | Brief and Sources with version-qualified history, quotations and Attention. Earlier request and brief links resolve into the same UI. |
| Review and evidence, change history, Research Workbench | Academic Demo had run analysis, replay and source graphs. Former combined app had the Workbench retained conversation, canonical and monitoring records, owner export, and per-run trace waterfall. | Run analysis and Sources, with gated Workbench records and a reauthorized download. The trace waterfall leads authorized administrators to the scoped Explorer. |
| Recurring monitoring and history | Academic Demo could read monitoring. Former combined app could pause, resume, reassess, finish and page investigations. | Request & settings, including links to resulting briefs. |
| Brief feedback and scoped conversations | Feedback in Academic Demo. Question, investigation, feedback, close, cancel and removal in the former combined app conversations. | Brief, using the existing conversation component and retention/access checks. |
| Personalization and knowledge | Academic Demo and former combined app. | My requests consent and My knowledge, including independent controls and versioned changes. |
| Ask My Knowledge, document/collection management, linked passages, watched statements and limits | Both Academic Demo and former combined app. | My documents and the existing request/brief Library integration. |
| Provider, model, enablement, budget and credential administration | Former combined app. | Administration → LLM Providers. The existing versioned provider save, credential revision checks and partial-save behavior are reused. |
| Capability settings and trace capture | Former combined app. | Administration → Capabilities and Trace Settings. |
| LLM Execution Explorer and original artifacts | Former combined app. | Administration → LLM Execution Explorer. The existing scoped filters, journeys, attempts, explicit original loading, search, download and denied/expired handling are reused. |
| Overall analysis, operational telemetry and benchmarks | Academic Demo had the overview and historical evidence. Former combined app had the detailed telemetry/financial reconciliation and waterfall. | Administration → Overall analysis and Overall Analysis & Benchmarks. Evaluation evidence retains its current route. |
| Local persona, Academic Demo email, Platform bearer OTP, Platform browser OTP | Split across the previous applications. | One entry and shared shell, with the existing auth transport for each ingress. |

## Implementation decisions

- The Academic Demo shell, typography, tabs, Library and reading layout are the starting point. Missing controls are placed in the related request tab or under Administration. Existing provider, capability, trace and brief-conversation components retain their server interactions.
- The managed launcher keeps its Compose service identity and recorded ports. The backend, API, migrations, demo defaults, retained state and provider dispatch code require no changes.
- The cloud image uses one Dockerfile and one source tree. The Academic Demo serves one static build at the root and redirects earlier `/demo/` paths. The existing public Platform Caddy profile exposes the narrow cookie bridge. The private operator profile keeps its loopback publication and authorized access path. The public build excludes the operator inspection chunk.
- Browser-session mode keeps the existing HttpOnly cookie protocol, storage markers for unresolved logout/creation, cross-tab notifications and navigation revalidation. The only stored browser values are coordination markers. Bearer-mode sessions remain in memory.
- Historical implementation records and frozen evidence refer to the source revisions they measured.

## Verification

See the PR for exact head, commands, results and environment limitations. The verification paths use fixtures or a separate simulated-provider installation. Cloud image checks build and validate locally.
