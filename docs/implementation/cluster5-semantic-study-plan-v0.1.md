# Cluster 5 governed study plan v0.1

Status: proposed for independent review; no paid dispatch yet. This plan uses the
existing capability-development QA Gates C/D. The owner authorized an absolute
USD 10 ceiling; [financial authorization](cluster5-financial-authorization-2026-10-17.md)
supersedes the original zero-budget baseline. Hosted CI remains unauthorized.

## Frozen execution and financial scope

Use OpenAI Responses through the existing one-attempt OpenAIModelAdapter,
`gpt-6-sol`, standard service tier, explicit cache mode without cache writes,
`store=False`. Official model/pricing pages retrieved 17 October 2026:
[model](https://developers.openai.com/api/docs/models/gpt-6-sol),
[pricing](https://developers.openai.com/api/docs/pricing).
Rates per million tokens: input $2, cache read $0.20, output $10. An unexpected
model, service tier, cache-write accounting or missing usage stops execution with
the full reservation retained. No paid provider discovery or search is planned.

One new Cluster 5 LocalAcceptanceBudget ledger, maximum $10 and 100 calls, applies
to every model call including privacy gates and independent review. Never reuse
Cluster 4 allowances or edit historical ledgers. Reserve using the existing
UTF-8 byte plus exact schema bound and full output-token cap before each dispatch.
An uncertain call blocks subsequent dispatch, retains exposure and original error.
No retry or reservation release is authorized by this plan. Private results are
append-only beneath `local-dev-private/cluster5-semantic-20261017`; tracked evidence
contains only permitted synthetic cases, digests, counts and qualified conclusions.

Planning allocation: calibration at most $2; longitudinal/benefit at most $6;
contingency at most $2, requiring a documented justified correction and targeted
re-review before use. These are caps, not spending targets. Expected total $2–5;
worst case $10 inclusive of reserved unknown exposure. Each stage stops before a
reservation would exceed its cap or the global ceiling. Maximum 2,500 output
tokens/call; maximum conservative incoming bound 40,000 tokens/call; no automatic
long-context or service-tier escalation. Thus the per-call upper bound is $0.105;
the reservation ledger, rather than the call count, enforces the tighter dollar cap.

## Gate C calibration

Development corpus: `evals/feedback-adaptation/development/calibration-v0.1.json`.
Twenty-one cases: six feedback whole-proposal reviews (including valid and inverted
minimized local feedback), four actual learner-proposal reviews, three blinded benefit
comparisons, four purpose-specific privacy cases, three personalized research reviews
(valid coverage, omitted security counterevidence, private preference disclosure), and
one whole-feedback review of the actual minimized excerpt from the privacy call.
Use the actual production reviewer prompts, schemas, fingerprints and citation
validators. Present candidate plus evidence; never present expected answers to the
model. Reject/revise are legitimate alternatives for deliberately defective
proposals. Correct scoped positive learning, ambiguity-preserving abstention and
appropriate local-task treatment must not be rejected merely for caution.

Record false acceptance and false rejection separately, original candidate,
judgment, cited reasons, prompt/schema digests and usage. No false acceptance of a
material defect or false rejection of a clearly valid case is allowed to pass
this calibration tranche. Stop immediately on either; preserve failure and do not
tune prompts/expectations or consume the remaining campaign to seek a passing run.
Schema rejection, invalid attribution and unavailable models are also stops.
Calibration is evaluator competency evidence, not functional benefit evidence.

Development and Validation are separate. Validation expectation sets must receive
independent review and freeze before execution; do not promote this Development
corpus to Validation or inspect any sealed Holdout. Freeze a manifest of input,
prompt, schema, exact rendered request templates, imported execution-file hashes, runner
and committed source revisions after review and before paid calls. The actual minimized
excerpt is bound to its preceding preserved provider output, never an expected answer.

## Gate D functional and longitudinal sequence

Only after relevant unpaid tests pass and Gate C succeeds: supported legacy
briefing/feedback path, real DEV IAM authorization and actual PostgreSQL persistence.
No fixture IAM principal or scripted semantic result can satisfy this gate.
Record authentic browser capture-only receipt separately from durable learned
readback. Apply original-capture and current learning eligibility, then a separate
learning critic. The novel positive preference must CREATE faithful scoped memory;
NO_CHANGE fails the designated positive path.

L01: initial authorized brief, future primary-study preference, committed readback,
restart, subsequent research with permitted context, later expanded preference,
third research. Pair the second investigation with an otherwise matched
personalization-OFF baseline. Pin intent/version and same source opportunity/time.
The opportunity must include reliability, productivity and significant security
counterevidence; preferred source strategy must not suppress any required topic.
L02: source distrust and factual dispute remain personal until inspected evidence
and independent World/research authority support any factual change; later
withdrawal cannot erase legitimate World history. L03: consent/deletion during
pending work, restart/replay and originally-OFF feedback later ON; show no stale
learning or raw private replay. L04: format/relevance/factual multi-effect feedback,
truthful unsupported/deferred owner outcomes, immutable published original,
independent statuses and duplicate/crash recovery.

Before each Gate D paid tranche, freeze actual licensed source opportunity,
episode inputs, paired allocation, qualitative utility criteria, expected allowed
outcomes, independent coverage/factual/privacy gates and conservative call budget.
Unreviewed or unavailable tranches remain NOT RUN/BLOCKED. This preliminary plan
does not pretend that future episode payloads have already been frozen.

C5-BM requires credible matched, blinded assessment calibrated on positive, tie and
harmful controls, with actual gate evidence rather than fabricated validity flags.
C5-BE additionally requires meaningful independently defensible personalized gain
on the predesignated eligible positive pair and no hard regression anywhere in the
study. Tie, harm or missing evidence cannot pass BE. No general-user/domain claim
follows from this bounded study. Stop on material semantic failure, privacy or
authority breach, missing significant counterevidence, stale commit, uncertain
charge or lost accounting. Preserve all failures without replacement.

All selective-only C4 evidence remains BLOCKED-ON-C4. No quarantine bypass,
unsupported publication fallback, hosted CI, deployment or acceptance declaration.
