# Composer-to-publication rights recovery — 26 October 2026

**Deployment addendum:** owner-authorized implementation
`09003c014fede1dde7b38e6f309324e9fb943321` is now installed in existing local DEV.
[Exact image, preservation checks and operational limits](composer-publication-deployment-20261026.md).
The sections below retain the pre-deployment candidate/evaluation context; live
functional acceptance remains NOT_RUN.

Local implementation candidate for owner review; **not deployed or live accepted**.
Branch `fix/e2e-boundary-resilience`, base
`a14e4c5a36db1f60de861387abcf8bd62f2b55a4`. The accompanying
[source manifest](composer-publication-recovery-20261026-source.json) identifies
the uncommitted candidate by exact file hashes. Existing DEV still runs reviewed
implementation `b962f8bf9d75bf40dff8f06e51206b769280cc82`.

## Retained-run diagnosis

Read-only inspection of `res_14662a8447dea7a317c4b998f2747ad9` confirms Research
ACCEPT/SUPPORTED, Attention ACCEPT, and Fidelity ACCEPT. Runtime completed at
11:39:39 IST, but the persisted composition is WITHHELD with application veto
`source-passage-release-v0.1`; no durable final brief exists.

The first finding (`finding_aaif_projects`) has matching eight-word windows at
zero-based output word offsets **9, 10, 11**, corresponding to source offsets
**12, 13, 14** in `obs_685547eb8bfd9cb972f37715f667004c`. These are three overlapping
windows in one contiguous ten-word span, not three separate quotations. SHA256s of
the normalized windows, in that order:

- `8999c2c3bbfd5e1e30e22c06acd791f413d388ed14301c1b862ca84ace7942c8`
- `b14100d1fcfb9bc3c5e7b8871f76aa3bc6e1670079bc5f230771e41d12e33256`
- `153db1f86f84d3b43d33ba517eec0249fb8e71fe12d14ed9a698c6ad9bee46a1`

The match is ordinary factual project-list wording, including project names.
It is a genuine lexical match under the existing conservative release policy,
not a whitespace, metadata or field-boundary artifact. This does **not** establish
a legal infringement or that names/facts are protected expression. No existing
narrow false-positive exception authorizes ignoring this match. No exemption or
threshold change is introduced; independently expressing the same factual list is
the eligible correction under the existing factual-summary policy.

The actual retained permit has `display_excerpt=false`, rights reference
`admin-public:v0.1:2:store`, and concrete Admin-version-2 fetch/inspect/store
permissions. Those permissions are not a website licence or excerpt-display grant.
Its expiry is `2026-10-26T18:29:59Z`; the second source also denies excerpt display
but contributes no matching window. Only lawful projections, offsets and hashes
are recorded here; original source passages and private user data are not exported.
The historical run, receipts, evidence and financial rows were not modified.

Root cause: the authoritative store checked retained-source overlap **after**
Composer and Fidelity completed. Composer never received this deterministic
objection. Qualified rendering deliberately terminates on independent semantic
review objections to prevent private full-context feedback leaking back into its
selected-only context; that same termination also left no rights-correction route.
The pre-storage composition event described publication as pending, and no terminal
transactional publication event replaced it with the actual withholding outcome.

## Implemented behavior and files

| File | Change |
| --- | --- |
| `src/pib/agents/brief_composer.py` | Reuses `brief_narrative` and `contains_source_passage` after Fidelity ACCEPT. Supplies field names from the attempted content, without original passages, matched words, new evidence or private reviewer objections. Reuses the existing maximum of two total Composer attempts; a revision gets a distinct Composer operation and fresh independent Fidelity review, then the same rights check. |
| `src/pib/application/research_capabilities.py` | Pins correction behavior as `brief-source-rights-correction:v0.1` for new admissions. Legacy snapshots remain supported without inheriting the new behavior. This is a version pin for existing composition, not another service or user capability. |
| `src/pib/bootstrap/research_execution.py` | Supplies current restricted passages internally; rechecks evidence/context and remaining call/token/cost/programme capacity before revision. Existing exact request reservation remains binding. Composition completion now reports ELIGIBLE or WITHHELD, never durable PUBLISHED. |
| `src/pib/adapters/postgres/final_briefs.py` | Keeps the authoritative final rights veto unchanged. Writes `brief.publication.completed` with PUBLISHED or WITHHELD and the actual cause in the same transaction as the final result. Existing replay returns the original receipt/event without duplication. |
| `src/pib/application/services/research.py` | Uses that transactional outcome for final user-facing publication status. A safely revised final brief may publish while the original overlapping internal research narrative remains withheld. Original research narrative is not thereby released. |
| `tests/unit/test_composer_rights_recovery.py` | Correction, repeated overlap, altered facts, missing citations, mandatory qualifications, display permission, capacity refusal, unknown failures and version pinning. |
| `tests/integration/test_composer_rights_recovery.py` | Real PostgreSQL correction/publication, replay, source provenance, inbox repository retrieval and atomic rollback on final-event persistence failure. |
| `tests/runtime/integrated_research_support.py`, `tests/runtime/test_final_brief_workflow.py` | Synthetic denied-excerpt scenarios through Research, independent Review, Attention, Composer/Fidelity, authoritative storage and authenticated product inbox/history retrieval. |

Composer must preserve facts, attribution, citations and required qualifications.
It cannot remove a finding or qualifier merely to pass the matcher. An unavoidable
required quotation/qualification remains WITHHELD; structural and independent
semantic vetoes remain binding. Changed content never inherits the first review's
fingerprint. No third attempt is admitted. Earlier failures may consume the existing
second attempt, leaving no additional rights attempt.

Known pre-dispatch resource refusals preserve the original rights objection plus
the refusal code. Unknown resource/provider/persistence failures propagate to the
existing Runtime failure/accounting path; uncertain charges are not silently made
successful or released. Outstanding reservations remain governed by existing rules.

## NFR traceability

This continues QE [#102](https://github.com/suyog19/personalized-information-brief/issues/102),
[#104](https://github.com/suyog19/personalized-information-brief/issues/104) and
Project #4; no parallel tracker, NFR, numeric SLO or formal promotion is created.

| Existing NFR | Behavior clarified by this candidate | Executable evidence |
| --- | --- | --- |
| NFR-REL-01 | Bounded in-run correction at the Composer/publication boundary; distinct from crash/restart replay. | `tests/unit/test_composer_rights_recovery.py`, `tests/integration/test_composer_rights_recovery.py` |
| NFR-RES-01 | Useful admitted findings can survive a correctable presentation boundary failure. Mandatory rights failures still block publication. | Native `attention-rights` and `attention-rights-repeat` cases in `tests/runtime/test_final_brief_workflow.py` |
| NFR-OBS-01 | Actual final transaction emits authoritative publication/withholding rather than leaving a pre-storage pending claim. Retained attempts expose original objection, correction and fresh review. | Integration outcome/idempotency/rollback tests and native product diagnostics assertions |
| NFR-UX-01 | Completed investigation, withheld communication and durable brief are distinguishable; internal research withholding does not falsely label a safe final brief withheld. | Native public research/history/inbox assertions; existing `web/src/ResearchResult.test.tsx` |
| NFR-COST-01 / NFR-PERF-01 / NFR-SEC-01 | Existing attempts, ceilings, current authorization, retention, source permissions, provenance and independent vetoes remain binding. | Unit admission/refusal cases; final-brief integration suite including missing permits, cross-owner access and rights revocation |

All 11 formal NFR classifications remain **PROPOSED / NOT_RUN**. These are focused
engineering results, not formal NFR acceptance or independent semantic acceptance.

## Verification

Unpaid synthetic models/source permissions/IAM only, on disposable isolated TEST
PostgreSQL/Dapr. Runner network is internal; no live provider credentials or DEV
database are supplied. Final commands and JUnit summaries are in the source manifest.

| Check | Final outcome |
| --- | --- |
| Affected unit set, including 17 new recovery/version scenarios | 207 PASS, 0 FAIL/SKIP |
| PostgreSQL recovery, source release and final-brief safeguards | 19 PASS, 0 FAIL/SKIP; 34.15 seconds |
| Native rights success/repeated overlap, prior Attention/World correction, partial and inconclusive | 5 PASS, 16 deselected, 0 FAIL/SKIP; 107.59 seconds |
| Existing ResearchResult frontend suite | 46 PASS |
| Existing quality traceability suite | 45 PASS |
| Ruff check/format; Linux-target mypy | PASS; 278 source files |

Initial harness failures are retained privately: three tests used a local virtual
environment lacking `psycopg_pool`, resolved by using the existing `.venv-ci`;
the first two new native fixtures omitted the new admission pin, correctly preserving
legacy single-attempt behavior. The fixtures now admit the current snapshot like
production composition. Their rerun passed both cases. No source-rights threshold,
frozen expected result or publication safeguard was relaxed to obtain a pass.

Private receipts: `local-dev-private/composer-rights-20261026/`. The prior 207-unit,
18-integration, 2-new-native and 3-nearby-native passes are retained; final persistence
receipts are generated against the final source snapshot after resource-error and
timeline-bound hardening. The atomic outcome event preserves the existing
300-event bound and event-fingerprint convention; its overflow test proves final
publication rolls back rather than bypassing that resource control. No full-suite
or hosted-CI run was performed. Source hashes match the read-only runner snapshot.
Only the labelled disposable TEST project and its two volumes were removed after
verification; source snapshots, logs and receipts remain private. DEV was untouched.

## Resource and financial headroom

The historical run recorded 16/20 model calls, 9/12 tool calls, 10/30 steps,
177,253 input + 8,679 output tokens, USD 0.455296 actual and zero unsettled operations
for this run. Thus two further Composer/Fidelity calls fit its original call ceiling;
314,068 total tokens and USD **1.648934** remained within its unchanged 500,000-token
and USD 2.104230 ceilings. These are historical counterfactual headroom calculations,
not permission to resume or charge this immutable completed run.

Its original Composer/Fidelity reservation envelopes totaled USD 0.160474.
Revision feedback can change request size, so this is a reference, not a promise
that every future envelope fits. Capacity is rechecked; exact request byte/token/cost
and programme reservations remain authoritative before dispatch. Insufficient
remaining resources produce bounded withholding or the genuine Runtime failure;
no ceiling or immutable programme is changed. Native synthetic tests use stricter
16-model-call / USD 2 run limits and still complete the corrected journey.

## Remaining limits and owner acceptance

- The quarantined semantic-meaning rendering path retains its separate single-attempt
  contract and binding rights veto; this patch does not activate or extend it.
- A World commitment veto, genuinely forbidden disclosure, lost source permission,
  unavoidable required text or fresh Fidelity rejection cannot be repaired by merely
  rewriting final prose. Those causes remain binding.
- The unchanged matcher is conservative about names and common factual wording. No
  false-positive exemption is established here. A deterministic pass does not prove
  lawful licensing or real-model paraphrase/factual quality.
- Cross-boundary owner review and a separately authorized live browser acceptance
  remain outstanding. No independent code review of this new candidate is claimed.

No paid research, provider probe, hosted CI, deployment, push or merge ran. DEV is
unchanged by this task. The historical withheld run is not rewritten or republished.
After owner code review, any deployment/live experiment needs separate authorization
and fresh checks of current IAM expiry, source permissions and remaining financial
authority. The owner must verify the actual Research ACCEPT → Attention ACCEPT →
correction if needed → fresh Fidelity ACCEPT → rights PASS → durable brief → inbox
journey. **Live functional acceptance is NOT_RUN.**
