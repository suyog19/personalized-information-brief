# PR90 integration stabilization: confirmed privacy representation blockers v0.1

18 October 2026. Investigation uses actual local HEAD
`9bb51a6e6c7192e1eb96c3ce825cc2590fabeda3` plus the previously reviewed, uncommitted
A6 harness correction and local records. It does not substitute remote PR head
`2f731f39` for the tested local tree. The [prior complete result](cluster5-a6-harness-recovery-v0.1.md)
remains **462 PASS / 2 FAIL / 1767.06s, zero skips**; no result is reclassified.

**Engineering integration pending; functional acceptance pending.**
The owner subsequently requested preservation of the local changes on the current
branch. A local checkpoint commit preserves the existing reviewed A6 patch and
records only; it does not resume corrections, authorize tests or hosted checks,
clear either blocker, or prepare a merge. Earlier no-commit statements below record
the state before this limited preservation request.

The owner selected **Keep implementation stopped** and declined implementation of
the proposed privacy corrections. Further Cluster 5 corrections are paused pending
the broader reassessment of the platform-wide local development environment,
performance, test infrastructure and testing strategy. This is an explicit pause,
not outstanding implementation approval. No new production, test-fixture, expectation, prompt, evaluator,
migration, frozen-evaluation or financial-record correction is made in this
investigation. No commit, push, hosted CI or merge occurs.

## Owner pause and exact PR blockers

The owner directs preservation of the existing implementation, all local changes
and all test evidence, with **no additional tests, code changes, commit/push,
hosted CI or merge**. Documentation of these findings and the pause is permitted.
The recommendations below are unimplemented proposals for later reassessment;
neither the earlier conditional verification plan nor the USD 0.30 hosted proposal
authorizes execution during the pause. Resumption requires a new owner decision.

Read-only GitHub inspection at this checkpoint confirms PR #90 remains **OPEN**,
targeting `sj-integrated`, with remote head
`2f731f39ad0aeee6307855752d9abc7e1d0e006e`. Its existing hosted
`Integration Python 3.11 and browser` check and `Foundation gate` both have
**FAILURE** conclusions. Scope, Python FAST, web FAST and repository-integrity
checks passed on that remote revision; they do not verify the later local tree.
Local HEAD remains `9bb51a6e6c7192e1eb96c3ce825cc2590fabeda3` plus preserved
uncommitted changes, including the reviewed A6 correction and investigation records.

The exact engineering blockers are:

- Both confirmed production representation defects below remain unfixed; the
  latest complete local integration result is 462 PASS / 2 FAIL, not a stable pass.
- The proposed production privacy/representation changes are expressly not
  authorized, and further corrections/testing are paused for the broader reassessment.
- A reviewed correction has no passing fresh individual/context/full regression
  gate, and the current local changes have no successful latest-head hosted
  Foundation gate. Existing failed checks and independent/cross-boundary review
  requirements cannot be bypassed or replaced by documentation approval.

No functional acceptance is declared. Gate C remains NOT PASS; Gate D remains
BLOCKED/NOT RUN; C5-BM remains NOT ESTABLISHED and C5-BE NOT DEMONSTRATED.
The intended engineering integration does not imply any of those acceptances.

## Evidence handling

The original failed PostgreSQL container and volume stay stopped and unchanged.
A separate volume was populated from the stopped volume through a read-only mount.
Only that disposable evidence clone was started. Analysis queries use
`default_transaction_read_only=on`; one bounded HTTP replay uses the writable
clone and the normal transaction path, whose failed runtime insertion rolls back.
No Dapr sidecar or workflow worker is started for that replay, and no model/source
provider is called. Rejected values are not logged: receipts contain field paths,
lengths, rejection classes and SHA-256 digests only.

Private receipts and scripts are in
`local-dev-private/cluster5-stabilization-20261018/`: `inspect_evidence.py`,
`leaf-analysis.log`, `replay_veto.py` and `veto-replay.log`. Initial replay invocation
errors (missing import path and unquoted ETag) are preserved separately and are
not production failures or passing verification credit.

## 1. Attention-history rejection

Original node:
`tests/integration/test_attention.py::test_attention_reuses_authorized_published_history_and_retains_its_source_dependency`.
The exception is `ValueError: attention technical privacy denied` at
`src/pib/agents/research/attention.py:452`, before model generation.

The retained published-brief body passes the existing research privacy guard.
Applying the actual `brief_context(PublishedBrief)` transformation produces one
rejected leaf: `/brief_refs/0`, a generated 36-character brief reference containing
a coincidental 17-digit Luhn-valid substring. Its SHA-256 is
`c497c28e8d65741ebf889a554683bdba47ee687ffab6e900662e3ed7e796354e`.
The unchanged value passes under the recognized singular field `brief_ref`, but
fails under plural `brief_refs`. `research_privacy._IDENTITIES` recognizes the
singular field only; the plural list is scanned as ordinary text.

This is not an unauthorized historical read. The original source path passed
Attention authorization, historical owner/context checks, published-brief rights
and retention checks, then persisted its Attention admission and two dependencies
before calling the technical guard. The preserved dependency witness confirms:
both sources are unrevoked; tracking is not removed; edit tokens match; the
admission was temporally valid at failure; neither dependency has a personalization
generation binding. This synthetic case has no learned-personal-context consent
transition. Rights are fixture implementations, not evidence of real DEV IAM or
semantic privacy quality. Published source content itself is not the rejected leaf.

The operation is intended to be legitimate, but technical classification of a
generated reference denies it. Authorizing a new typed-reference field in the
production guard changes production privacy handling. It cannot be introduced
under fixture-only authority or hidden by choosing different fixture IDs.

**Confirmed consequence:** this legitimate synthetic history operation is denied
before any model call, leaving the prepared admission/dependencies without the
intended completed Attention decision. **Potential consequence:** otherwise valid
history-dependent operations can be unavailable for particular generated reference
values. This is fail-closed availability loss; the evidence does not demonstrate
unauthorized disclosure, consent bypass or corruption of canonical intent.

**Recommended correction, not authorized:** evaluate adding only the typed
`brief_refs` field to the existing opaque-reference treatment, with negative tests
for real card/credential material and unchanged owner, source-rights, retention and
historical-content guards. Do not evade the defect through fixture ID selection.

## 2. Research-veto launch 503

Original node:
`tests/runtime/test_integrated_research_workflow.py::test_api_research_qualified_and_material_review_veto[veto]`.
The HTTP 503 appears at line 128, during initial launch, before semantic review or
publication veto assertions.

The preserved database contains the admitted launch for
`synthetic-integrated-veto`, but no corresponding runtime row. The exact production
`ResearchExecution.prepare_start()` code embeds the canonical reference in generated
`ConversationEvidence.original_expression` prose. That generated string contains
a coincidental 13-digit Luhn-valid substring inside its canonical digest. The
string's SHA-256 is
`91d48021906c74d161be0556ae3e524a03696961171a19351ef7fe1cef8120a4`.
The reference passes the typed canonical-reference guard; the prose fails the
unchanged raw-text evidence guard.

Calling the actual `append_evidence()` with that evidence raises
`PortError(INVALID_OPERATION, EVIDENCE_TECHNICAL_PRIVACY_DENIED)` before any
connection operation. A normal HTTP replay against the evidence clone confirms
**503 / UNAVAILABLE**, capturing this same underlying error through the actual
application, orchestrator, Runtime and persistence path:

```text
ResearchApplicationService.start
ApplicationOrchestrator.start_research
DaprAgentRuntimeAdapter.start
RuntimeService.start
PostgresRuntimeRepository.create
append_evidence -> EVIDENCE_TECHNICAL_PRIVACY_DENIED
```

The replay asserts that the runtime row remains absent. The original launch
admission committed in its earlier transaction; the runtime transaction inserts a
run then rolls that insertion back when evidence admission rejects. No runtime
outbox command commits, and Dapr scheduling is not reached. The API correctly
sanitizes this internal error to 503 under its existing mapping. That sanitized
response obscured the cause; it is not evidence of infrastructure unavailability
or a publication veto. Changing the response expectation to 503 would conceal the
failed legitimate launch. The private replay asserts the observed failure solely
to reproduce its cause; the original test's required 202 outcome is unchanged.

**Confirmed consequence:** the retained admitted launch cannot create its runtime
record for the original canonical reference and returns a sanitized infrastructure-
style error despite no Dapr dispatch or semantic veto. **Potential consequence:**
an admitted but unstarted investigation, repeated deterministic launch failures for
the same retained target, and misleading operational diagnosis as infrastructure
unavailability. No publication-veto or unauthorized-disclosure failure is demonstrated.

**Recommended correction, not authorized:** evaluate removing the generated
canonical identifier/version duplication from command prose while preserving the
exact existing immutable structured launch binding, original user expression,
historical evidence and replay/provenance attribution. Keep the evidence privacy
guard and required HTTP 202 test outcome intact; do not add a retry or weaken
publication review to conceal failed startup.

## 3. Shared cause and suite instability

These two current failures share a representation problem: generated opaque
references cross into fields scanned as narrative/payment data. For the original
stored values, rejection reproduces deterministically without test ordering,
concurrent workers, source-provider calls or Dapr availability. New random fixture
identities change the scanned values across runs. This is evidenced input-dependent
behavior, not an unexplained failure labelled flaky.

The earlier missing-role SQL failures are a separate setup defect, and the A6
failure is a separate SDK/outer-deadline budget inconsistency. Both earlier fixes
remain preserved. The older hosted partial-launch 503 cannot be assigned this
cause without its missing underlying exception/state; its empty log and removed
database do not establish equivalence. Passing later partial cases remain
non-reproduction evidence only.

The isolation audit also finds a genuine shared-state risk: unique owners do not
isolate the suite-global delivery outbox or Dapr workflow/activity queues.
Mode-specific worker processes are replaced while durable work can remain.
Preserved sidecar logs record abort/recovery events at worker shutdown. Those
observations do not make residual work, resource contention or worker readiness
causes of these two failures. The veto error occurs before dispatch; Attention's
guard rejects its stored reference without I/O. No speculative queue cleanup,
production timeout/retry change or cross-test-state rewrite is justified here.
Order/interference verification remains part of the post-decision test plan.

**Confirmed versus suspected:** the two reference-classification failures and the
runtime transaction rollback are confirmed by the preserved-data reproductions.
Shared-queue interference, performance/resource-contention causality, inadequate
cleanup and a common cause for the older hosted partial-launch 503 remain
unconfirmed. They are inputs to the broader engineering/QA reassessment, not
established defects or authorization for speculative repairs. No failure is
reclassified as flaky.

## 4. Separate decision required before implementation

The owner explicitly instructed: **"If a production privacy-rule change is
necessary, stop and request a separate architectural decision."** AGENTS.md also
requires escalation for privacy/consent boundary changes. The proposed decision
was limited to the following production representation corrections; the owner
subsequently selected **Keep implementation stopped**. None is applied or authorized:

1. Treat `HistoricalResearchContext.brief_refs` using the existing field-aware
   opaque-reference rule, while continuing to reject literal card numbers,
   credential assignments, private keys and forbidden content in prose, URLs and
   published narrative. No general identifier or narrative exemption.
2. Stop duplicating the opaque canonical reference/version in generated command
   prose. Keep the exact target in the existing immutable launch/admission and
   typed `StartRequest.input` canonical-reference/version fields. Preserve original
   user expression and historical evidence; review idempotency, provenance and
   version attribution before implementing future command-evidence generation.

No change to ownership, source rights, consent, retention, publication authority,
Cluster 4 quarantine or Cluster 5 semantic behavior is proposed. Privacy-negative
regressions and independent cross-boundary review would be required for any approved
change. Altering fixture identities to avoid the matches is not an acceptable fix.

## 5. Verification and disposition

New investigation evidence comprises deterministic field-level replays of both
original failures and one normal HTTP launch replay against the disposable clone.
The independent reviewer separately reproduced the field-level and evidence-append
rejections. The [independent findings review](cluster5-stabilization-independent-review-v0.1.md)
supports the causal report and required stop; both production defects remain
integration blockers. This is causal/control-path evidence, not functional acceptance.

The two full test nodes on clean empty resources, their original module/suite
contexts, order studies, a new complete exact-dependency suite, FAST and browser
regression are **not rerun after this investigation**: no authorized correction
has been made and implementation is stopped at the required decision. Earlier
FAST/browser/A6 results remain historical evidence, not a new stabilized gate.
No repeated full-suite campaign is used to obtain a green result.

The following plan is retained only as a recommendation for reassessment, not an
active task or execution authorization. After a new owner decision and reviewed
correction, the bounded plan would be: both nodes
individually on fresh resources; their original ordered module contexts; targeted
order/residual-work witnesses justified by the audit; one complete exact-dependency
run; applicable FAST/browser/integrity checks. A second full run is conditional on
remaining reliability uncertainty and requires an explicit small study rationale.
Any privacy, authorization, veto, quarantine or immutable-evidence regression blocks
completion. Commit and PR preparation wait for passing local checks and no
unresolved independent Critical/Major findings.

All previous failures, unrelated atlas changes, migrations, frozen evaluations and
financial records are preserved. The separate model/search budget is unused.
No hosted spending is requested while the local gate and architecture decision
remain blocked. The prior USD 0.30 one-cycle proposal is conditional, not authority.
No Gate C, Gate D, C5-BM or C5-BE acceptance follows from this investigation.

Documentation-only preflight: proposed-diff whitespace passes; the final scan
including the independent review checks **4360 tracked paths and 1196 links**,
with five reviewed patterns and 31 copied-source links, all PASS.
The prior A6 source hashes still match, the staged
index has no new content, and the prior 282-file preservation manifest and model
ledger digest remain unchanged.
These verification receipts precede this owner-pause documentation update. No
additional test, scanner, replay or verification suite is run after the pause.
All existing local changes, failed evidence, private receipts, stopped disposable
containers/volumes and the unrelated atlas modification are left in place.
