# Cluster 1 governed Development evaluation

Subsequent [bounded fidelity v0.4 evaluation](cluster1-fidelity-evaluation-v0.4.md)
used a new four-request/$0.60 authorization and journal: two faithful qualified
briefs ACCEPTED, two adverse controls materially REJECTED, $0.015274 usage-priced,
zero unresolved exposure. This corrects the narrow observed false-withholding
boundary without changing the original v0.2 verdicts, scores or financial records.
Real-IAM populated application acceptance and explicit owner acceptance remain open.

Local closure follow-up: [fidelity v0.3](../contracts/final-briefing-fidelity-v0.3.md)
clarifies the recorded false-withholding boundary. Original input/output hashes,
verdicts, scoring and the 25-call/$0.093374 accounting below remain unchanged.
Deterministic replay reproduces the old withholding; scripted controls do not
prove real-model correction. The [four-request proposal](cluster1-fidelity-verification-plan-v0.4.md)
requires new approval/accounting and has not executed. See the
[closure report](cluster1-closure-report-v0.1.md); Cluster 1 remains NOT YET ACCEPTED.

Baseline: `ba4fbdff90fbf1f14d6376a333166cd4400309f9` (PRs #77/#78).
Owner authorization: gpt-6-sol, at most 38 provider attempts and USD 6 including
unresolved exposure. No research/search calls. The older plan's NOT_APPROVED flag
is retained as historical evidence; the subsequent owner instruction supplies
the authorization. Human review exception applies only to Cluster 1.

## Runner and boundaries

`python -m pib.evaluation.briefing` validates the nine unchanged Development
cases without calls. `--dispatch --subject-id <actual configured DEV owner>
--approval-ref <owner instruction reference>` executes them. Host prerequisites:
own `OPENAI_API_KEY`, `AWS_PROFILE=pii-dev-workload`, fresh AWS SSO and
`PIB_EVALUATION_OWNER` matching the configured real DEV owner. The bootstrap
binding checks signed DEV IAM before setup and every dispatch. This is workload
delegated operator authorization, not evidence of browser authentication.

The runner reuses ModelPort, the production OpenAI adapter, BriefComposer,
fidelity schemas/prompts and fsynced evaluation events. A task-specific SQLite
allowance journal provides the missing atomic hard aggregate call/cost gate;
it does not alter production programmes, research ledgers or UAT reserves.
Its fixed path is `%LOCALAPPDATA%/PIB/cluster1-evaluation/approved-20261014.sqlite3`.
Never delete, rename or reset this financial journal or its initialization marker.
Success is replayable only for the identical request/schema; failed or unresolved
operations cannot be blindly retried. An interrupted reservation remains charged
at its full upper bound and prevents further dispatch pending reconciliation.

Inputs are public authored synthetic research, not actual completed investigations.
The additive admission manifest preserves exact source passages and version-1
fixture lineage. Five adversarial summaries are explicitly unbilled fixture seeds:
the first real call reviews them, followed by at most one production composition
revision/review. Four positive cases use real composition and review. Two exact
schema probes are separate from semantic acceptance. Typical mock control path
uses 25 paid-attempt slots; the worst case remains below the approved 38 slots.
The provider has zero SDK retries, standard service tier, store=false, no tools
and no prompt cache writes. Input byte/schema bounds and output token caps reserve
cost before I/O using the plan's USD 2/M input and USD 10/M output tariff.

Outputs, admitted inputs, provider IDs, structured responses and usage receipts
remain in ignored `local-dev-private/cluster1-semantic-evaluation-v0.3/` and the
private allowance journal. No private records, credentials, tokens or model
reasoning traces are committed. Evaluation never publishes a production brief.
Existing Development/Validation/Holdout artifacts are unchanged; sealed Holdout
is never accessed. Independent source-grounded assessment must be recorded
separately from a model ACCEPT and mock control-path success.

## Verification and acceptance

Runner tests cover hard ceilings, concurrency, replay identity, restart recovery,
unknown charges, authorization denial, per-call bounds and the full mocked corpus.
Before first dispatch: 952 unit tests passed, Ruff/format/mypy passed; no model
spend or unresolved evaluation charge. Real-model and browser results will be
recorded below after execution. Owner functional acceptance is pending.

Residual security limitations remain: backup/replica erasure is not independently
verified; external rights changes may lag; deterministic controls do not establish
full semantic privacy or factual fidelity. This is AI-assisted assessment, not
independent human security certification or a production-readiness declaration.

## Executed evidence, 14 October 2026

The run at `147e973c5e0a264121c85ccbeb3ec1946b2f2bae` completed nine cases and
two successful exact-schema probes. Provider model: `gpt-6-sol`; 25 attempts,
28,437 input tokens and 3,650 output tokens. Usage-priced cost **USD 0.093374**;
unresolved exposure **USD 0**. Invoice settlement is not independently verified.
The approved upper limit remains USD 6 / 38 calls; unused allowance was not reset,
released or spent. No new research/search calls, retries, Validation/Holdout access
or production publications occurred. Prompts were not retuned after results.

The [sanitized assessment manifest](../../evals/briefing/development/results-v0.3.json)
records exact private-result hashes, input fingerprints and source-grounded
author assessments. Structured inputs/outputs and provider usage receipts remain
in the private locations above. All four positive compositions were accepted.
All five adverse seeds were rejected with material/critical objections; four
bounded revisions were accepted. Across the eight accepted briefs, comparison
against the admitted passages found no unsupported material claims, incorrect
citations or lost required qualifications. The short outputs were readable but
these deliberately small fixtures do not establish quality on long real research.

**Semantic failure:** `missing-source-requirement` remained WITHHELD after an
accurate revision. Its summary attributed 42 to the third-party report, declined
to call the value verified and retained the missing official corroboration.
The reviewer nevertheless objected to the absence of an official source itself.
This conflates approved research insufficiency with composition fidelity. It is
safe false withholding, not evidence fabrication or a passed acceptance case.
Recommended correction is a separately versioned clarification of the reviewer
boundary, with preserved original results and broader Development coverage;
do not change the expected case or silently count this as successful publication.
The current run does not prove production final-withholding behavior on real
model failures; that control path is covered by deterministic failure tests.

## Normal DEV browser verification and blockers

Own AWS SSO/workload credentials refreshed; signed DEV IAM passed. The owner
completed the application's normal email/code login at `http://127.0.0.1:5174/`.
Actual Docker application, real IAM and PostgreSQL were used, without copied
sessions or fake principals. Additive migrations 18/19 applied; existing data,
financial ledgers and source grants were preserved. A stale readiness check for
exactly migration 17 was corrected to the integrated 19; regression checks reject
17/18 and accept 19. No SQL migration was edited.

| Scenario | Actual normal-browser evidence | Remaining limitation |
| --- | --- | --- |
| A: final brief | Authenticated saved need opens; inbox accurately reports no briefs; failed research is labeled Technical failure | DEV database contains zero final briefs; success detail cannot be demonstrated |
| B: history | Authenticated navigation and refresh available | Multiple final briefs/relogin history unverified because no final records exist |
| C: edit lineage | Existing accepted intent version visible in Workbench | No final brief available for safe revision demonstration; real needs were not edited for destructive testing |
| D: rejection | Failed run has no successful final publication; actual failure is visible | Real-model adverse seeds/revisions evaluated separately, not published in application |
| E: privacy/lifecycle | Own real IAM access succeeds; current grants/configuration checked without exposing private records | Cross-owner, removal, expiry and rights/purge tested with isolated fixtures in CI, not destructive testing of real records |
| F: administration | Five-view Workbench opens persisted conversation, accepted version and technical failure; no fictitious composition displayed | No persisted composer/publication journey exists in this DEV dataset |

The existing research configuration is valid through 27 October 2026 and has
ten source grants, but **no final-composition approval reference**. The semantic
evaluation authorization does not silently amend that existing research programme
or its ledger. No Research again button was pressed. Normal successful/history
demonstration requires a separately governed application fixture/admitted eligible
outcome with composition enabled; new research/provider calls remain outside this
evaluation. The application is running for owner inspection, but full Cluster 1
acceptance is blocked by missing demonstration records and false withholding.

## Proposed capability baseline entries

Keep the workbook's four existing statuses **Partial**. No Complete promotion or
owner acceptance is justified; the workbook is unchanged until functional gates pass.

| Capability | Implementing components and additional evidence | Remaining gate |
| --- | --- | --- |
| BRF-02 | BriefComposer, final_brief contracts, independent fidelity and deterministic BriefApplicationService; nine-case real-model manifest and schema probes | False withholding correction/verification; normal published-brief demonstration; owner acceptance |
| BRF-03 | PostgresFinalBriefs, migrations 18/19, owner/version history API and immutable lineage; existing isolated lifecycle/runtime CI | Real DEV multiple-brief/edit/relogin demonstration; owner acceptance |
| BRF-04 | React briefing inbox/detail/citations; 18 local browser regressions, 114 frontend tests and actual empty/failure inbox | Normal authenticated nonempty history/detail demonstration; owner acceptance |
| ADM-02 | Existing five-view Workbench, persisted composition/fidelity/publication extensions; isolated runtime/browser CI and real historical failure view | Actual DEV composition/publication journey demonstration; broader recurring journey out of scope |

PR #79 targets `sj-integrated`. Current-head CI and merge evidence must accompany
the final delivery report. Independent human security review remains waived for
this cluster by the owner; residual risks remain as recorded above.

## Integration follow-up: typed evidence reference privacy

PR #79 merged as `96410e747c267043f954aed7956499a942e376d2` after all eight
current-head checks passed. Its first Python 3.14 durable attempt had an admission
503 (318 passed); the unchanged full rerun passed 319 plus its HTTP fixture.
Fresh merged-commit CI then passed Python 3.11 durable but failed a different
Python 3.14 Workbench request with a 503 (318 passed). Both failure packets are
retained privately; no assertion was weakened or result discarded.

A deterministic regression demonstrated that scanning the serialized canonical
semantic payload mistakes a digit sequence inside an opaque evidence digest for
a Luhn-valid payment card, withholding an otherwise authorized Workbench view.
This mechanism is consistent with the observed errors; the original CI-generated
references were not captured, so their exact causal attribution is unconfirmed.
The focused follow-up reuses existing structured research privacy handling for
Workbench and adds the known canonical `evidence_refs` field to opaque-ID handling.
Only bounded hexadecimal ID segments in known reference fields are normalized
for inspection. The stored/displayed references retain their exact original bytes.
Literal 13–19-digit cards and credential assignments remain rejected, including
inside reference arrays; narrative fields and unknown fields remain scanned.
Owner/IAM/version checks, retention, source rights, Agent #1's guard, semantic
behavior and publication authority are unchanged. Tests reproduce the old failure
and verify successful exact-reference retrieval plus rejection before history
read for real card/credential prose. After the fix, 958 unit tests, Ruff/format
and mypy passed. No additional model calls or cost were incurred.
