# Issue #225: accepted-requirement synthesis reconciliation

New synthesis reconciles the accepted need, inspected evidence/assessments and
investigation history inside the existing call. A related supported finding does
not close a missing material current-status requirement. Still-open requirements
belong in the outcome and briefing qualifications, with truthful PARTIAL or
INCONCLUSIVE labels and stop reasons. Later inspected evidence can close an earlier
gap; the history is not an authoritative permanent gap inventory.

## Flow and enforcement

`ResearchExecution` appends the final decision summary to `ResearchHistoryItem`
and supplies history, immutable intent and admitted observations to
`ResearchAgent.propose`. Its ordinary and World synthesis variants receive the
same new reconciliation supplement. `ResearchDecision.gaps` and historical public
summaries are advisory prose; they do not encode authoritative typed requirement
closure. The independent review's `SufficiencyReview.requirements` is a separate
semantic assessment, not a producer oracle or evidence.

The existing `ResearchOutcome` validator already rejects SUFFICIENT with declared
unmet requirements, SUFFICIENT without findings, and INCONCLUSIVE with findings.
No new reliable mechanically observable contradiction was identified outside these
checks. No prose matching, permanent historical-gap union, automatic relabeling,
new schema, call or stage is introduced. An undeclared semantic gap can still evade
the synthesis instruction; fresh independent Research Review remains responsible
for detecting it and its material veto remains binding even with an ACCEPT label.

Supported claims, exact source/assessment references, quotations, chronology,
contradictions and qualifications retain their existing validation/projection.
Privacy, source rights, owner/consent, money, correction eligibility and publication
authority are unchanged. A qualified label alone never grants publication.

## Version mapping and replay

| Component | Previous | New |
| --- | --- | --- |
| Research agent | v0.16 | v0.17 |
| Decision prompt / schema | v0.16 / v0.7 | unchanged |
| Synthesis prompt base | research-prompt-v0.15 | research-prompt-v0.17 |
| Reconciliation supplement / Runtime capability | absent | research-synthesis-reconciliation:v0.1 |
| World synthesis / review | v0.2 or v0.3 / independent review v0.2 | unchanged |

`synthesis_prompt_version="research-prompt-v0.15"` reconstructs the original
synthesis bytes for internal reproduction; unsupported selectors fail before
dispatch. It does not grant continuation authority. Runtime version equality
rejects silently resuming a retained v0.16 envelope under v0.17. Historical records,
denials, instructions and frozen evaluation baselines remain intact.

`tests/fixtures/synthesis_reconciliation_versions.json` pins the new supplement
SHA-256 and complete synthetic legacy ordinary/World v0.2/v0.3 request hashes
captured from `a5fc890`. Existing instruction/schema pins and independently
captured legacy request digests remain checked. The conditional assembly matrix
compares old/new requests with personalization, inspection feedback, World and
qualification variants; only instructions and synthesis attribution differ.

## Verification and limits

Focused scripted tests cover a retained current-status gap, an earlier gap closed
later, PARTIAL/INCONCLUSIVE, a contradictory typed SUFFICIENT response, and a hidden
gap vetoed by independent review. Existing sufficiency, missing-information,
reference, quote, rights and final handoff controls remain required. These tests
establish request construction, faithful projection and control paths, not LLM
semantic reliability. No provider call or private case payload is used.

Repository Ruff/format and Linux-target mypy pass. Native Windows mypy reports
51 POSIX API attribute errors in eight existing platform modules; the Linux target
passes all 330 source files. Full test and exact-head hosted Foundation/Onboarding
results are recorded in the PR. Four current traceability mapping hashes are
reconciled for updated active-version assertions; no historical execution receipt,
coverage state, rubric or acceptance is changed.

The PostgreSQL optional-directory replay fixture uses unknown scripted usage and
therefore charges the full conservative input-byte quote. Its existing instruction
growth adjustment now includes exactly the added synthesis supplement bytes as
well as the earlier decision delta; the original headroom assertion remains.
Production allowances and accounting are unchanged. Both outage variants pass
against an independently created disposable PostgreSQL 17 container. The initial
hosted failure and subsequent correction remain visible in PR history.
