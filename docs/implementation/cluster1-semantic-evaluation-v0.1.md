# Cluster 1 governed Development evaluation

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
