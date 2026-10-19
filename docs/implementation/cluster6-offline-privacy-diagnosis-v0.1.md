# Cluster 6 offline privacy/context diagnosis

19 October 2026, baseline `234eeaf`. **Paid execution remains PAUSED. The single
conditionally permitted further attempt has not been consumed.** No new provider,
model, paid tool, hosted CI, push, merge or deployment was performed in this audit.
[Content-free verification receipt](cluster6-offline-diagnosis-evidence-v0.1.json).

## Finding and causal limits

The confirmed immediate cause of the stopped study is **a valid independent
TASK_OUTPUT model decision of DENY on the cumulative context**. The particular
semantic reason for that DENY is **not recoverable from the retained evidence**.
It is not established that the decision was a false positive, that any specific
field caused it, or that changing a prompt or omitting a field would correct it.

Evidence chain, using the unchanged private receipt/ledger and committed source:

1. The original-question privacy operation completed, then the context privacy
   operation completed: two known-usage calls, both `local-task-privacy-v0.1`.
2. The receipt stopped at `CONTEXT_PRIVACY` with `ValueError`, before understanding.
   The probe raises this error when `permit_task_output(...)` returns false.
3. That adapter returns false for a valid DENY with an empty minimized excerpt.
   Malformed output, refusal/unavailability or a nonempty task rewrite would raise
   `KnowledgeDenied` instead. A technical secret/size rejection would not dispatch
   the second model call. Financial/source/IAM checks preceding its dispatch passed.
4. `PrivacyDecision` contains only `decision` and `minimized_excerpt`. It has no
   reason/category or evidence locator. No explanatory rationale exists in this
   contract. Raw context and model responses were deliberately not persisted.
5. Financial receipts do not bind the exact request/context/schema/policy hashes,
   actual returned model identity or provider response ID. Assembly times are
   dynamic. Current source/data could reconstruct a similar package, not prove
   the exact previous bytes or retrospectively explain a semantic model decision.

Consequently the owner's **confirmed-root-cause prerequisite is NOT MET** at the
specific content/policy-cause level. No privacy prompt, whitelist, publication
gate, canonical contract or source evidence was modified to produce PERMIT.

## Comprehensive downstream inspection

Independent reviewers `c6_assurance_review` and `bounded_finance_review` inspected
the actual probe, context/privacy contracts, research and answer evaluators,
financial binding and retained receipts. Findings below distinguish confirmed
engineering gaps from semantic hypotheses.

| Area | Finding / evidence | Required disposition before another paid attempt |
| --- | --- | --- |
| IAM before protected reads — Major | Original probe loaded briefing, tracking and canonical bodies before the first IAM decision. Owner-filtered repositories are not a substitute for platform IAM. No evidence establishes the attempted run actually lacked permission. | **Corrected offline:** `load_parent` now calls fresh `require_iam` before any initial protected body load; `live` retains repeated authority checks. Positive and both permission-denial cases pass with zero protected reads on denial. |
| Original source passages — Major | Current final-brief publisher deliberately snapshots `SourceObservation` with `excerpt=None` (`adapters/postgres/final_briefs.py`). The probe passes `brief.observations` to research directly. With passage-free observations, supported findings cannot pass mandatory verbatim-excerpt provenance validation; an honest no-finding INCONCLUSIVE may still pass. This does not identify the privacy DENY cause or prove the exact previous package's fields. | **Unresolved:** load retained observations/permits through existing owner/run/rights/retention checks, match immutable observation/digest/lineage, preserve counterevidence and revalidate before use. Do not reconstruct missing passages from AI assessments. New positive/negative provenance checks reproduce this blocker. |
| Semantic minimization | Full `CanonicalIntent.model_dump_json()` enters probe and application conversation context. `AcceptedIntent` requires `committed_by.user_id/tenant_id`; full canonical also enters ResearchInput and ResearchReviewer wire input. Raw account attribution is unnecessary to reason about the information need; it differs from opaque evidence handles. Its role in DENY is unproven. | Independently review a purpose-specific semantic projection across all affected paths. Preserve the complete canonical internally, immutable lineage, owner checks, requirements, source provenance and review fingerprints. A probe-only deletion or blanket exemption is insufficient. No projection applied speculatively. |
| Unpaid preflight | Current successful preflight returns before context assembly, entry validation and full downstream request rendering. It establishes IAM/rights/restore, not complete semantic readiness. | Render and validate admitted first-turn context and every statically knowable request before paid ingress. Recheck generated/history-dependent inputs before their own dispatch; do not promise future outputs will fit. |
| Funded semantic bounds | Profile allows one outcome; generic understanding v0.2/schema allow plural outcomes and do not receive this funded limit. A valid two-outcome response is rejected after usage is recorded. New offline test reproduces this exact profile incompatibility. | Communicate funded availability explicitly in a versioned semantic input, while retaining whole-proposal rejection, independent review and legitimate clarification/unavailability. Never trim outcomes after generation. No prompt retuning applied. |
| Input/schema bounds | Actual privacy, understanding, answer-review, research-decision, publication and reviewer request builders run offline. Small fixtures fit 48KB and existing explicit-object schemas; large real/history-dependent contexts remain unproven. | Complete real admitted-context and conservative generated-output envelope analysis; fail unpaid where a known bound cannot fit. Preserve existing 8k entry, 128k package, 64k task privacy and 48k raw request checks. |
| Output cap | All downstream operations are capped at 2,048 output tokens, privacy at 800. No real answer or research publication reached this limit. | Adequacy, including reasoning tokens, is unknown. Do not claim fixtures establish model feasibility or silently increase exposure. |
| Factual assurance | Actual question/final answer, cumulative counterevidence and review fingerprint are bound; material objections veto even an ACCEPT label. | Positive and negative offline checks pass. Real evaluator calibration and actual-final-answer quality remain NOT RUN. |
| Child research | Distinct full focused scope and exact-child evaluator fingerprint are supported by real request builders. No tool acquisition, World update or parent publication is enabled by the probe. | Retained-evidence historical component study only; durable application admission/result projection, fresh acquisition and browser demonstration remain separate and unverified here. |
| Recovery/finances | Exclusive attempt directory, immutable binding, one-active-activity barrier and single-attempt operation hashes deliberately prevent re-running the stopped path. The binding is time-limited; no renewal/rebinding occurred. | Reviewed continuation must preserve the original ledger, prior calls, retained envelope and a durable one-further-attempt guard. No directory reset, replacement allowance, automatic retry or unknown-charge release. Not implemented while root-cause gate is unmet. |
| Attribution | Exact runtime request/policy/schema and returned model/response identity were not recorded. | Add content-free digests, safe decision categories and provider attribution at existing boundaries before any future study. Do not introduce unrestricted transcripts or store sensitive explanations. New diagnostics cannot retroactively recover the old cause. |
| Product environment | Shared DEV schema was 21; C6 requires migrations through 39. Operator subject/IAM checks are not a browser login. | Governed current-schema local product preparation and real-IAM browser demonstration remain outstanding. No shared DB migration/restore or fake identity was used in this audit. |

## Actual corrections and independent review

One executable correction in this audit is an **explicit early paid pause**
in `scripts/cluster6_model_probe.py::run`: `--execute` is rejected before credential,
subject, database, IAM or provider setup. Deleting the old directory cannot enable
this paid path. The independently reviewed test supplies only `execute=True` with
no credentials or database configuration and requires that precise rejection.

The second correction addresses the confirmed IAM ordering defect: initial parent
payload hydration is behind `require_iam`, and subsequent checks reuse the same
real permission mapping. The default preflight now explicitly reports authority
checks separately from **semantic readiness NOT_ESTABLISHED / paid execution PAUSED**.
No IAM permission, consent, retention or domain contract changed.

No supposed privacy fix was selected: the evidence does not justify one. The table
states concrete corrective work and constraints for the confirmed downstream gaps;
it does not present them as completed or as an explanation of the old denial.
The independent reviewers agree that a content-specific root cause is unconfirmed.
Their code/receipt review is separate from author self-review and model calibration.

## Positive and negative offline verification

Python 3.11.9; new `tests/unit/test_cluster6_probe_offline.py`, using existing
fixtures and actual production request builders. No provider SDK client, network,
credentials, DEV user record or real financial ledger is used by these tests.

- Positive: synthetic PERMIT is honored without rewriting; original evidence and
  counterevidence reach actual answer review; exact focused-child proposal and
  independent research review pass their deterministic bindings.
- Negative: synthetic DENY remains denied even for otherwise ordinary canonical
  metadata; overlength/technical-secret inputs dispatch zero calls; a material
  objection vetoes ACCEPT; plural valid semantics fail the one-outcome funding
  profile; paid CLI execution is rejected before any prerequisites or dispatch.
- Initial authorization: permitted reads preserve exact object attribution;
  either mapped permission denial yields zero brief/tracking/canonical reads.
  Retained observations with their inspected excerpts validate, while passage-free
  published snapshots cannot validate the same supported research findings.
- Existing regression tests cover malformed decisions, provider unavailability,
  rights/reference/fingerprint vetoes, unknown-charge preservation, operation
  duplicates, limits, one writer and research wire schema constraints.

Final focused command:

```text
python -m pytest tests/unit/test_cluster6_probe_offline.py tests/unit/test_local_privacy_policy.py tests/unit/test_conversation.py tests/unit/test_conversation_budget.py tests/unit/test_conversation_operating_limits.py tests/unit/test_local_acceptance_budget.py tests/unit/test_research_agent.py tests/unit/test_research_review.py tests/unit/test_personalization_budget.py tests/unit/test_research_wire_schema.py -q --tb=short
150 PASS / 3.75s
```

Ruff and format PASS for the two changed Python files. An initial new-test run
had 5 PASS/2 setup errors while using oversized automatic parameter IDs on Windows;
explicit short IDs eliminated those harness errors without changing assertions.
No underlying Windows exception is claimed from the truncated output. Subsequent
new-only run was 6 PASS, expanded pause/schema run 15 PASS, initial focused run
146 PASS; the final expanded IAM/provenance focused run is recorded above. Runs
were expanded only for the added guards/findings. One unused test import was
removed. No product failure was hidden.
No broad FAST, PostgreSQL/Dapr, browser or fresh-clone rerun is claimed for this
test/operator-probe change; prior evidence remains attributed to its original revision.

Small synthetic full request sizes (instructions + input + exact schema + 1,024):

| Boundary | Bytes | Output cap |
| --- | ---: | ---: |
| Task privacy | 5,499 | 800 |
| Understanding | 10,097 | 2,048 |
| Actual-answer review | 8,366 | 2,048 |
| Focused decision | 17,059 | 2,048 |
| Focused publication | 26,423 | 2,048 |
| Independent child review | 10,118 | 2,048 |

These are synthetic examples, **not maximum real-input or semantic-quality proof**.

## Financial reconciliation and conditional continuation

No new paid calls. Original usage remains 7,650 input / 234 output tokens,
**$0.01764 computed metered cost**, invoice not reconciled, **$0 unknown provider
reservation**. Original ledger/receipt hashes are unchanged. The **$0.69888 gross
first-activity envelope remains ADMITTED and unreleased**, including that cost.

Arithmetic unused ceiling is $4.98236. Conservative capacity outside the held
activity is only `$5 - $0.69888 = $4.30112`. Opening a fresh 38-call plan alongside
the retained envelope would require `$4.42624 + $0.69888 = $5.12512`: **does not fit**.
No such allowance was created.

A smallest prospective one-question plus one-child study retains all existing
independent reviews: `6 + 26 = 32` new raw calls. At unchanged approved ceilings:
`32 * $0.11648 = $3.72736`; plus the held $0.69888 gives **$4.42624 total conservative
exposure**, including original cost. Calls reconcile as 2 used + 32 prospective +
4 retained unused original slots = 38; turns as 1 original + 2 prospective = 3.
This is planning arithmetic, **not an implemented continuation** or a repeat run.
No reserve was released. Changed tariffs, unknown charges or altered limits require
fresh reconciliation within the same $5 ceiling.

The owner already conditionally permits at most one further attempt once all
stipulated gates pass; no additional financial approval is requested. Currently:

| Required gate | Status |
| --- | --- |
| Specific privacy/context root cause established | BLOCKED: no retained diagnostic rationale/exact package |
| Justified privacy correction, independently reviewed | BLOCKED: no defensible cause-specific correction selected |
| Relevant deterministic positive/negative checks | PASS for tested controls; not classifier calibration |
| Complete downstream/continuation corrections and review | NOT COMPLETE; concrete gaps above |
| Reconciled maximum within existing $5 | PASS planning arithmetic only; executable continuation blocked |
| Likelihood of reaching actual semantic evaluation | Not defensibly quantifiable; materially uncertain at the privacy gate |

**No further paid attempt is ready.** The next owner decision, if pursuing execution
despite this diagnostic limit, is whether a reviewed, minimized-context study with
explicitly acknowledged residual causal uncertainty can satisfy a revised readiness
criterion. Until then preserve the stopped attempt; do not tune/retry to manufacture
PERMIT. The conditionally permitted further attempt remains unused. No new scenario or formal
Cluster 6 acceptance is claimed.
