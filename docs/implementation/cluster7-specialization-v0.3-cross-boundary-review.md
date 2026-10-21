# Specialization v0.3 cross-boundary implementation review

Date: 2026-10-20. Reviewed implementation HEAD `341750cf4337db71aea5266deb4d263be1b12f99`,
including the final publication-empty-subset correction; raw file identities appear below. Subsequent
changes require delta review. This record does not promote capability/workbook
status, grant deployment authority or substitute for owner acceptance.

## Review ownership and method

The catalog/domain implementation worker reviewed the separately authored platform
composition, Intent, Planning, Attention, Brief, Conversation, Feedback and Learning
integration. This reviewer did not author those consumer integrations. The reviewer
identified and contributed the Research reviewer/planning metadata redaction and
authored additional consumption/World-scope regressions; those fixes/tests are not
claimed as independently reviewed by their own author. The separate semantic-consumer
matrix/content review covers those contributions and the domain definitions. This
review does not claim independent approval of its author's catalog/domain content.

Read the actual semantic callers, production bootstrap composition, source/privacy
checks, immutable operation records and PostgreSQL publication boundary. Check actor
versus evaluator scopes and whether selectors use the same authorized durable model
gateway. Execute existing regression tests and the new actual ResearchAgent scoped
journeys. No live provider/model call, external source fetch, credit use or paid
semantic evaluation occurred. External API/model expenditure: USD 0.

## Findings and verified dispositions

| Finding | Disposition and evidence |
| --- | --- |
| Shared policy could select Research expertise with empty legacy program grants while PostgreSQL guarded only legacy grants. | **Closed.** The commit boundary now recognizes the immutable platform policy marker, validates the review context/latest decision and exact selector receipt, and checks proposal/evaluator application attribution chains. Selection scope, role, offered catalog, grants and chosen references are checked against durable operations. Source inspected after `6a233d3` and follow-up deltas; receipt/bootstrap tests pass. |
| Nonempty or phantom catalog fingerprints could claim generic processing without a real selector; a legitimate empty legacy catalog also needed zero-call support. | **Closed in inspected delta.** No-selector publication permits absent catalog/absent hash, or an exactly attributed empty admitted snapshot/subset with matching scope/version and exact fingerprint. Missing/changed hashes, nonempty claims, phantom catalogs and nonempty selected references are rejected. The application records an immutable empty-subset attestation instead of consulting future activation state. Focused tests cover these cases. Retained working selections must remain a subset of final selected references, so previously selected revoked content cannot become generic silently. |
| Custom platform catalog and Research's default prepare-time catalog could diverge. | **Closed.** Ordinary Research and focused child composition inject the same trusted policy catalog used by the session resolver. Legacy admitted versions remain pinned; a separate default catalog cannot silently choose an unrelated active version. |
| Policy removal/reconfiguration could otherwise resume an opted-in run generically. | **Closed.** Approved policy/grant identity is included in versioned Runtime configuration; derived consumer envelopes retain that marker. Runtime operation admission enforces exact deployed/admitted version compatibility before dispatch. Changing approval/grants or removing the policy fails compatibility instead of falling back. Active catalog versions are separately pinned by exact skill receipts. |
| Full Research actor definitions flowed into Planning and independent Research review input data. | **Closed in `745158e`.** Planning uses the metadata-only Research input projection. Review receives bounded catalog entries and selected references; its digest still binds the full immutable definitions/approvals privately. No actor guidance is copied into independent reviewer instructions. Existing independent sufficiency/publication criteria remain unchanged. |
| Explicit admitted snapshot could be bypassed by first-selection rollout or restored different-version receipt; constructor admission initially bypassed grant checks. | **Closed.** Constructor admission validates scopes/grants/registry, first selection uses admitted exact definitions, and restored receipt definitions/approvals must be an immutable subset of that admission. Unselected disablement may filter eligibility without rewriting retained history or invalidating another selected approved skill. Grant/digest/version mismatches and selected revocation still fail closed. |
| Exhausted action allowance returned a local finish before selected attribution, allowing synthesis to select expertise too late for latest-decision linkage. | **Closed in `e84660f`.** An optional bounded selection preflight can precede local finish; returned references are available to synthesis/publication. It creates no extra ResearchDecision material call. The actual ResearchAgent regression verifies guide-before-synthesis and exact selection operation attribution. |

No additional blocking authorization, privacy or accounting defect was found within
the inspected changes. This statement is bounded by the source identities and
verification scope below, rather than a claim of general semantic reliability.

## Boundary conclusions

**Authorization and lifecycle.** Explicit trusted composition is optional; it adds
no IAM permission or environment bypass. The policy resolver reloads owner-scoped
run state and checks IAM, principal, run identity, liveness and admitted meaning
revision. Existing canonical/admission, generation, source-rights, consent and
retention checks remain in their owning services. A session may be reconstructed
for each step while its successful selection receipt restores the same exact scope
and version. Unknown/disabled/unauthorized selections, corrupt trusted state or
ambiguous operation receipts cannot silently become generic output.

**Optionality.** Ordinary unpinned discovery misses are not cached and future
operations can discover newly approved/activated content under current grants.
Research-only domain coverage leaves other responsibilities generic with no
selection call. A positive selection, including a model's explicit none choice,
is retained for its admitted revision. An explicitly admitted legacy Research
catalog, including an empty one, is a run admission rather than a per-topic cache:
future investigation/controlled revision refreshes it while old history stays exact.
The new test exercises activation after an explicit empty admission and successful
selection after controlled revision without changing the old run's zero-call path.

**Semantic callers and independent review.** Intent formation and Fidelity consume
separate task scopes. Planning remains within fulfilment proposal authority.
Attention and both Brief composition paths use distinct author/evaluator wrappers.
Conversation response review, Feedback interpretation review and feedback-linked
Knowledge Learning critique remain separate judgments. Ordinary learning retains
its existing integrated fidelity gate; the increment does not invent an independent
ordinary-learning stage or weaken its consent/category controls. Prior domain
continuity consists of identifiers and selected-reference metadata, not copied
actor instructions. No specialized guidance can change publication authority.

**Accounting and privacy.** Each selector calls through the existing durable,
reserved ModelPort, not a raw provider. Runtime fingerprints include scope attribution;
usage and uncertain dispatch remain in the existing ledger. Private Conversation,
Feedback and Learning paths retain per-dispatch source/generation checks and typed
output screens. Exact offered selector references are validated before structural
aliasing; selector rationale remains screened narrative. The specialized ordinary
learning path uses per-call durable accounting without nesting its old coarse
semantic-operation ledger and double-counting. Existing authority and financial
ceilings remain binding, including when additional scoped selectors consume them.

**Actual Research World/change behavior.** AI/ML and Cricket synthetic scenarios run
actual ResearchAgent retrieval decisions and WorldResearchSynthesis validation.
Correct scoped instructions precede the material request; contrary locator/inspected
observation and exact retained prior revision remain available. A corrected output
retains attribution and scope. Attempting to promote an old historical source locator
into fresh assessment evidence is rejected by actual synthesis validation. Scripts
choose the domain and output; they do not prove a real model can do so.

## Verification performed by this reviewer

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_specialization_bootstrap.py tests/unit/test_semantic_consumer_specialization.py tests/unit/test_specialization_consumption.py tests/unit/test_research_skill_integration.py tests/unit/test_knowledge_learning_agent.py tests/unit/test_feedback_adaptation.py tests/unit/test_reflective_learning.py tests/unit/test_fulfilment.py -q
136 passed in 6.24s
```

The above broad focused run preceded the final admission/subset refinements. The
following rerun covers those final refinements and publication receipt helpers:

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_research_specialization_receipts.py tests/unit/test_specialization_bootstrap.py tests/unit/test_specialization_consumption.py tests/unit/test_specialization_research_scopes.py -q
65 passed in 2.90s
```

A final receipt/bootstrap confirmation after committed `341750c` also passed:
`tests/unit/test_research_specialization_receipts.py tests/unit/test_specialization_bootstrap.py -q`: **37 passed in 3.51s**.

The actual Research scope file contains five cases; consumption contains 23.
Ruff/formatting of the new test files and strict mypy of the modified Research agent
and execution modules passed. These counts are separate executions, not additive
unique-test or semantic-quality counts. PostgreSQL/Dapr execution, full FAST and the
consolidated final revision are recorded by the coordinator and integration worker;
this reviewer did not independently rerun those services.

## Retained limitations and operating edges

- Scope selection and task judgments remain scripted evidence. No real-model
  semantic acceptance is inferred, and no new provider transport is enabled.
- Multiple eligible scopes require separate bounded selection operations and may
  require existing privacy screening. They consume existing call/cost ceilings;
  resource-limit failure can occur earlier than a generic investigation. No extra
  reserve or financial authority is granted.
- Unexpected catalog activation between a generic local finish and synthesis can
  require controlled readmission if it would change the latest decision's selected
  attribution. The boundary fails closed rather than silently rewriting history.
- Optional durable catalog controls remain single-writer local configuration;
  production distributed administration is deferred. All prior evidence, accepted
  RES-05 criteria/browser deferral and workbook statuses remain separately governed.

## Inspected implementation identities

Raw byte SHA-256 at review completion; line-ending-only changes alter these hashes
and must be distinguished from behavioral deltas.

| File | SHA-256 |
| --- | --- |
| `src/pib/bootstrap/specialization.py` | `cae4aff9a667c6b3f6a70eb7ae750172f45fdaa9900c0c87b3aae31758f0c2a6` |
| `src/pib/bootstrap/durable_runtime.py` | `eccf32665835d124c7e86920777c50ee0c60fa22bf5fc0b24cd433083234c282` |
| `src/pib/bootstrap/product_runtime.py` | `7fa08a50f369fa58fe89767332b1bf15e02018486262b20509939a7b6df6e037` |
| `src/pib/bootstrap/research.py` | `400f0edaaa81445b2f8ce4fe86296b9180b15644ef7172d81669390e644c23e4` |
| `src/pib/bootstrap/conversations.py` | `dcd5d4beb219d982ce737837d5cb8d244a6183e5cd435282a1123604501c7296` |
| `src/pib/bootstrap/intent_execution.py` | `e1205adceb67f6d483af1a6f9b6f956a8ef6f5ff89f485cc40ede45e595291f6` |
| `src/pib/bootstrap/conversation_execution.py` | `88064a8ae6f37ef90c966c23993d4a738551be1e41bc0c360e5f24af87592f9e` |
| `src/pib/bootstrap/feedback_execution.py` | `8d595d8a28e3ecc083fb4f2911f1cada85c67f7400c2ea30ccf831094dba70ea` |
| `src/pib/bootstrap/knowledge_execution.py` | `4d759f965785d8cee4ee4000d05647d234712725037d496f610a0cb9bc7aee54` |
| `src/pib/bootstrap/research_execution.py` | `e9f1c800e44085a107002c4a526f1fa2566e5d623807cef43471f1ef2b9df3ee` |
| `src/pib/agents/intent_formation/agent.py` | `e591ef9efce6692a5b19a9fe4c1dbebf80074a037d2e6e1566a9543e6391ac99` |
| `src/pib/agents/research/fulfilment.py` | `9b963195fe86ef3a95bd73c4a7e97207dd6c27621f56fd6d9d6df6468b9f0a53` |
| `src/pib/agents/research/attention.py` | `79792ed35672b039969990cffd3fea07fda5628e7364a46c5d2d42a83e98d650` |
| `src/pib/agents/brief_composer.py` | `4f89df3718e8ee7c455bc7e5097364f8c6658d72e6e0d295a74eb056dbb1f9e9` |
| `src/pib/agents/knowledge_learning/feedback.py` | `95deab02a67735eb6fc28be27fcafcae509c8ecbb1b05fb9b6b7d2a4345b9ad1` |
| `src/pib/agents/knowledge_learning/independent.py` | `d5ca86e4fb742075b5b30acf804ec70856550f0999e40fecb3511c300fbb631c` |
| `src/pib/agents/research/agent.py` | `76c775554c19c17f81231797428ccea538698bf3041fde73152f4c43d5a3ec96` |
| `src/pib/adapters/postgres/research_execution.py` | `8da61ec1e5eba0d466fb24de179b0a249d2f9d13449879815aecd60743b89590` |
| `src/pib/runtime/model.py` | `d6f6d366cff6d103132c3873c13898762bfaf9983dbd4598c9625123431e7293` |
| `src/pib/specialization/consumption.py` | `06091550066ec883769baf698fd75b1593771fc6971bd55fc6926d896a90f5fa` |
