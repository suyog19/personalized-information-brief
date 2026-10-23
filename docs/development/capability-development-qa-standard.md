# PII Capability Development & Quality Assurance Standard v0.1

Recorded 16 October 2026. Applies to new capabilities and material capability
changes in the integrated development application. This standard organizes evidence;
it does not amend [AGENTS.md](../../AGENTS.md), accepted contracts, the
[CI policy](ci-execution-policy.md), or evaluation partition/financial rules.

## Evidence and responsibility

Use the existing capability workbook as the functional register. Keep one change-specific
Capability–Requirement–Scenario–Test–Result–Evidence matrix; do not create another
functional baseline. Reference existing evidence rather than copying it. Attribute
the exact baseline and implementation revision, contract/prompt/schema/skill/model
versions, environment, commands, failures and unrun suites. Keep previous attempts.

Implementation, local verification, semantic evaluation, integrated demonstration
and formal owner acceptance are separate states. An internal evaluator's ACCEPT,
fixture pass or merged implementation does not substitute for the other states.

An architecture challenge must identify its author/method and unresolved objections.
Author self-challenge is useful but must not be represented as independent review.
Use the existing five contributor review lanes and cross-boundary review requirements;
this standard creates no new approval authority or blanket review exception.

## Gate A: architecture and scenario readiness

Before production behavior changes:

1. Reconcile precise capability boundaries against the workbook and accepted contracts.
2. Specify the minimum effective architecture, trust boundaries, inputs, outputs,
   failure/degraded outcomes, versioning and lifecycle interactions.
3. Define observable functional acceptance requirements, including prohibited outcomes.
4. Build a risk-based scenario catalog covering semantic errors, governance failures,
   missing context, longitudinal transitions, concurrency, recovery and privacy.
5. Challenge the architecture independently against the catalog. For legitimate
   semantic alternatives, specify multiple acceptable outcomes instead of one answer.
6. Resolve critical representation, authority and lifecycle gaps before production code.

For each critical scenario record setup/sequence, required behavior, prohibited
behavior, observable evidence and planned verification. Check that the architecture
can express all permissible outcomes, including silence, uncertainty and withholding.

Record PASS only when critical coverage and contract gaps are resolved and the
required challenge is evidenced. Otherwise record NOT READY with concrete objections,
proposed resolutions and the exact decisions/reviews needed. Documentation and
read-only baseline verification may proceed while a protected decision is pending.

## Gate B: local development and integration

After Gate A passes, develop on a focused feature branch from the current integration
revision. Build invariant, negative and boundary tests alongside behavior. Use
parameterization and property tests when they add coverage rather than repeat code.
Test real capability interactions, longitudinal transitions, duplicate operations,
fault recovery and failed publication with disposable local PostgreSQL/Dapr resources.
Exercise the browser only where product behavior changes. Run local FAST and targeted
integration first; apply the existing CI policy for broader checks and hosted costs.

Use a fresh database for a full native integration sweep when fixtures retain work
records. Isolation from shared DEV alone does not isolate successive test runs:
accumulated test work can exhaust a bounded discovery batch. Preserve contaminated
run failures, rerun the full affected collection on fresh resources, and never widen
production queue limits or discard study history to obtain a passing test.

Fix general failure classes, never scenario IDs or evaluator answers. Record failed
tests and skipped prerequisites. Check fresh-clone readiness separately from a warm
developer environment. Update existing contributor/product/architecture guidance
where behavior changes; avoid duplicate policy documents.

## Gate C: independent evaluator calibration

Begin deterministic evaluator-contract tests during implementation. Keep calibration
examples separate from frozen semantic acceptance cases. Include positive, negative
and borderline examples, with deliberate defects, missing candidates/context and
valid alternatives. Assess both false acceptance and false rejection. Test verdict,
citation/coverage, version/fingerprint and material-objection veto contracts.

Distinguish a fixture proving that a veto is enforced from a real evaluator detecting
a semantic defect. Record which defects were detected or missed and what remains
unknown. Do not tune acceptance criteria to accommodate an implementation failure.

## Gate D: governed semantic and integrated acceptance

Prepare a versioned study proposal covering real-model integrated longitudinal
sequences, intermediate judgments/reviews, persistence, continuity, publication and
user-visible outcomes. Respect Development, Validation and sealed Holdout separation;
ordinary development never inspects Holdout. Preserve adverse and incomplete results.

Before charge-bearing execution, obtain explicit scope and ceiling authorization,
pin prices/models, reserve conservatively and define stop conditions. Include provider
schema compatibility, evaluator calibration, paired personalization benefit, missing
changes/false novelty/repetition, model/search/CI cost and unknown-charge handling.
Never reset ledgers, release uncertain reserves, push or create charge-triggering PRs
under an engineering-only authorization.

## Closure

Produce a concise functional acceptance report linked to the matrix: exact implemented
scope and revisions, architecture/trade-offs, Gate A outcome, passed/failed/unrun
checks, longitudinal evidence, evaluator errors, privacy/integration limits, spend
and unresolved exposure, and remaining owner-acceptance steps. Record actual owner
acceptance separately; do not infer production readiness. One cohesive reviewable PR
is preferred when its trigger costs are authorized. No silent merge.
