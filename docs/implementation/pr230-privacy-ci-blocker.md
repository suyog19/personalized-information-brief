# PR #230 privacy CI blocker

## Preserved failure and scope

Foundation run [44307644945, attempt 1](https://github.com/suyog19/personalized-information-brief/actions/runs/44307644945)
tested `d422383837d50a6ef45c73e2460a1ab60f3832b9`. Runtime shard 2 reported
`RESEARCH_PRIVATE_OUTPUT_DENIED` in the permit case of
`test_dapr_personalized_correction_uses_privacy_accounting_and_publication_veto`:
one failure, 50 passing sibling cases. All six PostgreSQL shards, both FAST jobs,
the other Runtime shards, recurring/browser/consent/cohort and Onboarding passed.
Logs, JUnit and manifest were retained privately. The failed run was not rerun to
obtain an intermittent pass. The owner authorized investigating and preparing a
minimal privacy correction for review, with the existing demo left unchanged.

## Deterministic reproduction

A disposable PostgreSQL fixture uses the same authored correction transport and
production privacy/accounting/publication path. It generates an application run
reference containing a Luhn-matching digit sequence. Before the fix it fails at
`$.outcome.run_ref` and `$.briefing.run_ref` in the legacy task-output technical
scan. After correcting those references, the same fixture exposes admitted
`$.checkpoints[*].action_ref` values containing that run identity. The structured
Research record guard recognizes these reference fields, but the legacy privacy
adapter scans their serialized JSON as untyped prose. Neither scripted semantic
DENY nor an actual secret is required for this refusal.

Diagnostics emitted only paths, types and SHA256 fingerprints. The original CI
payload was not retained, so this establishes the failure mechanism, not forensic
recovery of its exact triggering identifier. The original failure remains evidence.

## Minimal classification correction

The owning Research service reuses `research_output_document` for publication,
World synthesis and independent review responses, including closed constrained
review subclasses. The builder validates the entire output schema and resolves
run/canonical/source/checkpoint references against the exact admitted context.
Only those exact structural paths are aliased for the technical scan. Model-created
local IDs, quotations, prose, URLs, nested values, World updates and every other
unbound value remain fully scanned. A name or ID-shaped string grants no trust.

The concrete local adapter accepts this internal document only for task output,
verifies TASK_RESPONSE purpose, boundary consistency and the original JSON source
fingerprint before cache lookup, and includes its full digest in the owner-scoped
cache key. A raw caller or a different/unbound document cannot reuse its PERMIT.
Credentials and literal card values are rejected even as proposed structural
attestations. No API parser accepts this internal authority value.

The semantic privacy request still contains the original, unmodified JSON; prompt,
schema, request bytes and original operation identity are unchanged. The document
only selects the pre-model technical classification. The ordinary raw guard,
input bounds, semantic DENY/unavailability, no-rewrite rule, funded/single-attempt
ledger, stable post-response child, retained replay and independent publication
veto remain authoritative. No timeline protection or event payload is exempted.
No new privacy policy version, admission, funding or provider call is introduced.

## Verification and review boundary

Unit regressions cover colliding run and checkpoint references, exact raw request
bytes/identity, separate raw/document caches, stale/foreign bindings, untrusted
model IDs, narrative copies, cards, credentials, PEM/URLs and semantic DENY.
The deterministic correction journey now completes with the colliding admitted
reference. Existing legacy byte/schema/source pins still pass. Real Dapr coverage
adds collision cases for both permit and deny while retaining the original random
cases and every financial/publication assertion. Hosted Foundation/Onboarding are
required on the updated head. No paid semantic quality claim is made.

The 240,000-byte planning amendment remains separately reviewable in the preceding
commit. Neither change is merged or installed as part of this review preparation.
The running demo, protected records, credentials, funding and historical evidence
remain unchanged by this work. Review Product & Platform, Research Intelligence,
and Relevance & Personalization boundaries before integration.

Local checks passed: 150 focused unit tests (including 13 new metadata cases),
23 PostgreSQL correction/publication/financial cases, six PostgreSQL child
accounting/replay cases, Ruff lint/format, Linux-target mypy, onboarding and
traceability (38 existing warnings). The forced-collision fixture moved from
`FAILED / RESEARCH_PRIVATE_OUTPUT_DENIED` to `COMPLETED` with 12 scripted model
calls. It is deterministic control-path evidence only. Hosted exact-head results
and real Dapr collision/deny coverage are recorded in the PR after CI completes.

Onboarding run [44311722721](https://github.com/suyog19/personalized-information-brief/actions/runs/44311722721)
correctly flagged the newly added header-only PEM rejection fixture at `71193bd`.
It contains no key body. An exact path/match/complete-line SHA256 review entry uses
the existing non-secret-fixture mechanism; scanner rules and all other matches
remain enforced. This first failure is preserved; new-head checks run normally.
