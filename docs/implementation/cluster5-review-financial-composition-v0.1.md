# Cluster 5 independent financial-composition review

17 October 2026. Independent reviewer `/root/system_reviewer`; no production
modifications, real application execution, paid calls or ledger changes. Inspected
FeedbackConfiguration, normal local/product composition, model-backed privacy policy
loading, Runtime/research budget paths and existing LocalAcceptanceBudget.

## C5-B3-02 — Major: optional global budget leaves privacy calls outside inclusive ceilings

The implementing agent identified the gap during final audit; independent source
inspection confirms it. FeedbackConfiguration.verify_ceiling reserves bounded
interpretation/learning Runtime costs. The same capability also invokes semantic
privacy/minimization for feedback, context and raw outputs through
LocalKnowledgePrivacy's separate ModelPort. These calls do not consume the enclosing
Runtime's model/cost counters. The normal CLI wraps its provider in
LocalAcceptanceBudget only when the optional acceptance-budget path is configured.
Thus explicitly enabling Cluster 5 feedback with an otherwise valid configuration
can dispatch additional paid privacy calls outside its purported inclusive ceiling.

The same class exists for **research-only** opt-in: personalized ResearchExecution
adds per-response task privacy screening, but those policy calls are outside
ResearchBudgetOperations reservations. A ResearchProgram can opt into advisory
personalization when feedback_configuration is absent. Fixing only the feedback
configuration branch leaves that authorized C5 route uncovered.

Affected: financial authorization/AGENTS; R05/R09/R10; S25/S27; all charge-bearing
interpretation/learning/research policy calls. Consequence: an operator can believe
an inclusive programme ceiling is enforced while excluded policy calls exceed it.
No such normal C5 server/application execution is reported. The actual calibration
runner already uses one shared global ledger for all its calls and remains stopped
at **USD0.003168**, with zero unresolved exposure; this finding does not change that
observed spend or authorize further execution.

## Minimum compatible correction

Reuse the existing LocalAcceptanceBudget at trusted bootstrap/composition. No new
budget engine, agent, workflow or permission is needed.

1. Normal paid C5 feedback **and personalized-research** composition must require a
   shared funded model boundary before enabling the respective opt-in. Missing or
   incompatible funding fails closed before any policy/model/provider work.
2. Verify ledger approval identity against the explicitly authorized programme and
   ensure its finite positive global ceiling cannot exceed that authorization.
   Require finite positive conservative prices compatible with the configured
   provider/model, valid call bounds, persistent one-attempt/uncertainty safeguards,
   and preserved existing charges/reservations. Configuration is not permission to
   create, reset, refill or release a ledger.
3. The normal model-backed LocalKnowledgePrivacy used as both privacy reviewer and
   sanitizer must use the **same funded model instance** as semantic execution.
   A separately funded or raw provider cannot hide behind a protocol match and
   escape aggregate accounting. Include context revalidation and output screening,
   not only initial feedback sanitization.
4. Keep programme/owner authorization and ordinary IAM/consent gates separate from
   the cost guard. Do not imply a capped ledger authorizes other principals or
   unrelated work. Existing unaffected composition remains backward compatible.
5. Do not add a generic production “unpaid policy” switch as a loophole. If a
   genuinely nonpaid policy is supported, it needs an explicit trusted composition
   contract; ordinary fixture tests can keep injecting lower-level synthetic
   components without enabling live execution.

## Verification required

Add unpaid composition negatives for no ledger, wrong approval, excessive ceiling,
zero/invalid prices, missing single-attempt safeguards, and policy using a different
provider. Cover both feedback-enabled and research-only opt-in. A positive fixture
must show semantic and policy calls hit one ledger and aggregate exhaustion refuses
further work without discarding existing exposure. Recheck relevant startup tests
and normal disabled composition. No real call is required to verify these gates.

**Disposition: REVISE before affected engineering completion.** The proposed
shared-boundary correction fits existing accepted contracts and financial policy;
no extra owner architecture or spend decision is needed to implement/test it unpaid.
Preserve this original finding and obtain targeted source/test re-review. Functional
NOT READY and the stopped semantic campaign remain unchanged.

## Targeted correction review — 17 October 2026

**B3-02 resolved in source; no remaining Major aggregate-model-budget bypass
identified in the reviewed normal C5 paths.** Independently inspected the new
`bootstrap/personalization_budget.py` and actual local/product/research/knowledge
composition changes. No production modifications or paid calls by reviewer.

Normal feedback composition now requires existing LocalAcceptanceBudget and
LocalKnowledgePrivacy sharing the exact funded model; sanitizer must be that same
policy instance. The guard verifies approval, finite positive compatible limits/
prices, settled known exposure and one-attempt policy. It requires the known
standard/no-cache-write ScopedOpenAIModel adapter beneath the shared allowance.
It creates no new budget, refill, reserve release or generic unpaid-policy bypass.

Normal research-only personalization applies the same check against its explicit
personalization approval/programme ceiling and reuses that exact model instead of
creating a new raw provider. The CLI detects either opt-in before policy creation
and passes the funded wrapper to both policy and consumers. Feedback-derived
knowledge execution without the required opt-in/context capability now denies
before additional contextual policy work. Legacy nonpersonalized research retains
its separately scoped/funded provider and does not inherit C4 or old allowances.

**Explicit limitation:** normal personalized research rejects every discovery mode
other than DISABLED until search/model aggregate accounting is implemented. This is
a safe bounded financial refusal, not proof of personalized discovery or permission
to bypass it. Existing licensed inspection opportunities may still be used where
the supported programme permits them. Report this restriction in onboarding,
architecture, matrix and final scope rather than imply the full paid-search path
works. No existing C4 funds or execution authority is reused.

Independently executed:

` .venv-ci/Scripts/python.exe -m pytest tests/unit/test_personalization_budget.py tests/unit/test_feedback_adaptation.py -q `

Result: **34 passed in 3.20s**. The 12 new budget controls cover missing shared
budget, policy/sanitizer mismatch, approval/ceiling/rate/unknown-exposure/automatic
tier negatives, shared policy/semantic exhaustion and both negative/positive
research-only composition. These tests dispatch no real provider calls. Complete
latest FAST and affected integration outcomes remain for final engineering evidence.

One retained availability limit of the reused budget deserves explicit qualification:
single-attempt operation identities reject repeated settled policy requests, while
LocalKnowledgePrivacy's result caches are process-local. Do not claim arbitrary
post-restart policy replay from these tests; repeated-context restart behavior still
requires a scoped recovery test/study. Failing closed does not authorize resetting
the ledger, charging the same operation again, or claiming a completed longitudinal
journey. This does not reopen the corrected aggregate-ceiling bypass.

Functional recommendation remains **NOT READY**. The semantic campaign remains
stopped after one mismatch, with **USD0.003168** settled and no unresolved exposure.
This targeted source resolution grants no paid continuation, hosted CI, merge,
deployment or functional acceptance.
