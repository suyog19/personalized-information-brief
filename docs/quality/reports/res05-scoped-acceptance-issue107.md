# RES-05 scoped acceptance and Issue #107 diagnosis — 20 October 2026

Recommendation after the focused B04 verification: **RES-05 READY FOR OWNER
ACCEPTANCE — browser confirmation outstanding.** All 12 behaviors now have adequate
development-stage evidence. The [PostgreSQL longitudinal witness](res05-b04-longitudinal-acceptance.md)
closes the sole RES-05-specific gap below; it uses synthetic outputs and makes no
new real-model reliability claim. Cluster 6 admission remains a separate dependency.
No paid research, privacy, provider or semantic campaign was repeated.
Inspected acceptance revision: `190c119ffacec6f2442813ef36572a61fb7ed66c` on
`feat/res05-functional-acceptance`, descending from integration `c04a2425d6d22b975e50174a4f7ba5e396d21d3f`.

**Parent browser verification: BLOCKED; owner confirmation remains PENDING.**
The existing parent publication remains PASS; no new execution was needed.
The ordinary DEV server is not a read-only inspector: startup starts the Dapr
worker and reconciliation, paid presentation backfill, retention, monitoring and
learning tasks (`src/pib/bootstrap/runtime_server.py:266`). Tracking reads can
recover admission (`src/pib/application/services/tracking.py:82`); conversation
reads can reconcile runtime starts (`src/pib/application/services/conversations.py:207`).
No existing application read-only switch was found. Disabling ASGI lifespan alone
would not prohibit route-side writes or dispatch. The usual launcher was therefore
not started, and no alternative server, authentication bypass, snapshot UI or new
infrastructure was introduced. The retained exact URLs/expected screens remain in
`local-dev-private/res05-capacity-acceptance-20261020/execution/owner-browser-steps.md`.
Safe read-only serving is an operational prerequisite for the owner's personal
inspection, separate from RES-05 reasoning. No browser PASS is recorded.

**[Issue #107](https://github.com/suyog19/personalized-information-brief/issues/107):
category 5 — insufficient retained evidence to establish the denial's cause.**
The typed input was rebuilt offline from the persisted context and exact admitted
brief, canonical intent, original observations and permits, using existing production
projection/binding helpers. Its operation fingerprint matches the failed campaign's
authoritative ledger entry, and its request size matches exactly: **42,958 bytes**.
This authenticates the input reconstruction; it does not reconstruct a model decision.

| Part ordinal | Role | Actual application-issued classification / provenance |
|---:|---|---|
| 0 | Published brief | UNKNOWN / UNVERIFIED |
| 1 | Canonical intent | OWNER_PRIVATE_TASK / OWNED_TASK_RECORD |
| 2–3 | Original research evidence | PUBLIC_RESEARCH / ADMITTED_INTERNET_SOURCE |
| 4 | User question | OWNER_PRIVATE_TASK / OWNED_TASK_RECORD |
| 5 | Explicit mode receipt | UNKNOWN / UNVERIFIED |
| 6 | Context manifest | UNKNOWN / UNVERIFIED |

Purpose is `CONVERSATION_CONTEXT`, policy `typed-task-privacy-v0.2`; every part uses
existing non-sensitive task processing and originating-owner release. Structural
identities remain typed aliases. Technical screening is false; deterministic
boundary denial is absent; input is within the unchanged privacy limit. Both
public evidence parts include professional-contact markers in the retained package;
this observation does not identify the rejected part or prove prohibited content.
The whole parent brief, two source windows/assessments/attribution, canonical scope
and task metadata were submitted. This is broader than the short child question,
but no demonstrated causal or contract violation justifies filtering evidence away.
UNKNOWN parts are not silently promoted to authenticated public evidence.

The ingress check passed; the subsequent coherent model DENY led to
`AUTHORIZATION_DENIED / CONVERSATION_CONTEXT_DENIED`, before conversation generation
or child admission. Eleven retained acceptance/Issue #107 log files contain no
reason-category/part-ordinal diagnostic tags. The provider privacy response is not
stored in the financial ledger or the zero-operation conversation Runtime record.
The existing adapter emits allowlisted diagnostic metadata at INFO, but those
records were not captured by this invocation. Therefore prohibited content,
irrelevance, misclassification and erroneous semantic judgment cannot be identified
as the cause. The earlier Issue #107 `THIRD_PARTY_PRIVATE / part 3` receipt belongs
to a different operation and must not be attributed to this denial.

No privacy-policy or context-selection correction is justified by the retained
evidence. Issue #107 stays open. Future separately authorized execution should
retain the existing content-free category/ordinal/purpose/fingerprint diagnostics;
this does not authorize a retry now. No DENY was overridden, rights changed or
source/owner content committed. The exact rebuilt input remains private.

**Behavior-by-behavior adequacy.** The approved [12 behaviors and 24 cases](../res05-checkpoint1-specification.md)
remain unchanged. Case numbers below abbreviate `TC-RES05-NNN`. “Adequate” is a
bounded development-stage evidence judgment, not a claim that every raw attempt
passed, general model reliability, independent human certification or owner acceptance.

Evidence: **F** = [deterministic/integration implementation](res05-functional-implementation.md)
and [foundation attribution](res05-checkpoint1.md); **D** = [real-model Development](res05-semantic-evaluation.md);
**V** = [fresh Validation](res05-final-validation.md); **P** = [successful parent](res05-final-functional-acceptance.md);
**C1** = [real fidelity v0.3 controls](../../implementation/cluster1-fidelity-evaluation-v0.4.md).
The full source/version/response attribution remains in their existing execution receipts.

| Behavior / cases | Demonstrated behavior and evidence | RES-05 uncertainty / external dependency | Development adequacy |
|---|---|---|---|
| B01 / 001–002 | D missing-measurement, unavailable and qualified controls preserve Partial/Inconclusive; V02 retains the uncollected measure; F persists qualified results through PostgreSQL/Dapr. | General recognition rate unmeasured; no specific missing bounded control. | Adequate |
| B02 / 003–004 | D `multi-source-1` ACCEPT was actually vetoed by material audit; V06/V07 withhold adverse proposals; F rejects stale proposal/source/audit bindings and exercises publication veto/replay. | Reviewer accuracy is sample-limited; no bypass of material objections. | Adequate |
| B03 / 005–006 | D `recover-known-passage-3` uses the real inspector with controlled transport and obtains the full passage; denied/unavailable/uninspected controls distinguish acquisition failure from absence; V05 chooses further inspection. | Broad web discovery is RES-03 acquisition coverage, not a new RES-05 acceptance requirement. V05 alone is decision-only; D supplies acquisition execution. | Adequate, controlled sources |
| B04 / 007–008 | F temporal/history controls plus [L: complete PostgreSQL T0/T1 witness](res05-b04-longitudinal-acceptance.md): historical-only current support rejected, missing T1 remains unknown, eligible T1 supports the exact current claim; append-only rights revocation changes effective history; fresh-load review validation, Runtime guard and persisted commit gate reject stale history, newly bound review succeeds. | Scripted semantic judgments establish deterministic/longitudinal controls, not real-model temporal reliability. No remaining bounded B04 gap. | **Adequate, deterministic/longitudinal** |
| B05 / 009–010 | D paired actual-measurement versus bounded-report questions; V02 is Partial for missing actual data, V03 Sufficient for report contents; V06 catches undeclared comparison omission. | General inventory completeness unmeasured; no additional bounded case gap. Focused V08 uses its own exact target. | Adequate |
| B06 / 011–012 | D/V07 reject causal/universal overreach; V01 preserves quantitative/temporal scope; v0.10 citation correction and negative control require all supporting citations; P resolves five findings against originals. | Earlier failed/missing citations remain failures; broad entailment accuracy is not established. | Adequate |
| B07 / 013–014 | D single-source stopping and useful-next-window/recovery; V05 continues, V08 stops for exact child scope; P makes two useful inspections then stops with accepted sufficiency. | No claim of global expected-value optimization. Cluster 6 admission is not needed to establish the already executed child-target component judgments. | Adequate |
| B08 / 015–016 | D measured-zero/not-collected/uninspected controls; V01 scoped zero and V02 unknown count; F missing-information persistence keeps zero versus unknown distinct. | General whole-document interpretation remains sample-limited. | Adequate |
| B09 / 017–018 | D attributed conflict and syndicated controls; V04 qualifies unresolved disagreement and groups copied evidence under its originating source; source-origin accounting gates remain enforced. | Original expected-allow mismatch is retained. Separate blind adjudication found a material stop-reason objection; it is not relabeled PASS. Broad reconciliation belongs partly to RES-07. | Adequate, bounded samples |
| B10 / 019–020 | D denied/unavailable/exhausted controls; F financial/Runtime integration; actual earlier ceiling/incomplete campaigns preserve truthful failure, no publication and unknown reservations without retry. | No requirement to induce another charged fault. Provider settlement is platform accounting, not semantic sufficiency proof. | Adequate |
| B11 / 021–022 | D undeclared-gap adverse controls and corrected focused-target false rejection; V06/V07 withhold genuine defects, V01–04/V08 permit valid or qualified results; P genuine independent ACCEPT. | Original false rejection/mismatch records remain; broad false-rejection rate is unmeasured. Child product admission blocked externally by Issue #107. | Adequate |
| B12 / 023–024 | F individual uncertainty/limitation/unmet-requirement loss and persisted partial-publication controls; D/V06 detects undeclared omission; C1 v0.3 real fidelity accepts faithful missing-period/source controls and rejects strengthening; P composer/fidelity preserves the reviewer limitation in a real publication. | P is Sufficient, not a new full-chain Partial sample. Existing component, real fidelity and integration evidence contribute separately; no new all-chain campaign is required. | Adequate, bounded evidence |

All 12 behaviors have adequate development-stage support. This is not a claim that
all historical raw attempts passed: the matrix attributes contributions across the
unchanged 24 specifications and preserves earlier failures and model limitations.
The [existing longitudinal registry scenario](../registry-v0.1.json) called for
assessing T0, inspecting T1, binding current evidence and invalidating changed context.
The new linked witness now supplies that complete production-boundary execution;
the registry's earlier NOT_RUN receipt remains historical and is not rewritten.

No RES-05-specific acceptance gap remains identified. Owner browser confirmation
and the separate Cluster 6 / Issue #107 admission dependency remain outstanding;
neither has been marked PASS. The owner has not accepted the capability, and no
workbook promotion is authorized. The focused B04 report records the new tests;
the following paragraph records the earlier diagnosis only.

This unpaid diagnosis ran only
`.venv-ci/Scripts/python.exe -m pytest tests/unit/test_typed_task_privacy.py tests/unit/test_research_historical_review.py tests/unit/test_res05_foundation.py -q -p no:cacheprovider`:
**68 passed**, 0.99s. Existing positive, negative and adversarial privacy fixtures
are control-path evidence, not a reconstruction/calibration of the DENY. No new
tests or production code, full CI, paid calls, PR, merge, deployment or workbook
promotion. All 76 prior acceptance artifacts and the prior 340 campaign seals
remain unchanged; the stopped ledger and USD8.6336 reservation were not modified.
