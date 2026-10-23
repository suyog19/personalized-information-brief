# Cluster 7 RES module engineering increment v0.1

Date: 20 October 2026. Scope: owner-approved development implementation of RES-02,
RES-07, RES-08, RES-10 and RES-11 under RES Architecture v0.1. Functional acceptance
is proposed for owner review; no workbook status is promoted. RES-05 remains
owner-accepted Complete with browser verification DEFERRED BY OWNER, never PASS.

Baseline `afea4e45078c5a0c9e9e530c1679ddec0917f7e5` is the normal merge of RES
`74a99db651d9a8f8949d8a296c7ed50ae1f28f49` and integration
`b6da4dd7cc49680a8b02c192d76d120f49d8cab9`. All work stays on the existing feature
branch in local commits. No push, PR, merge, hosted CI or deployment is authorized.

The owner-approved [Specialization Architecture v0.2 amendment](../architecture/specialization-v0.2.md)
was applied during this increment without restarting or discarding v0.1 work.
Specialization is a shared PII platform capability. Research remains the only
application-flow consumer. No unresolved architectural conflict remains. Interface reuse by the other responsibilities is
demonstrated by lightweight contract tests only, not new integrations.

## Implemented coverage

| Capability | Implemented behavior | Behavior and evidence sources |
|---|---|---|
| RES-02 Search Provider Abstraction | Retains Exa, Tavily, Parallel, Brave Web/News, Perplexity and Firecrawl; same LLM decision selects eligible capability/options and optional domain references; sequential complements and explicitly bounded parallel operations preserve separate Runtime reservations and receipts. | [Approved provider baseline](cluster7-res02-behaviors-v0.1.md), [portfolio evidence](cluster7-portfolio-engineering-v0.2.md), new Dapr domain journeys and existing provider/financial regressions |
| RES-07 Contradiction Handling | Compare propositions and scope; inspect discriminating permitted originals; justify resolution using applicable corrections/stronger evidence; retain opposing accounts, origin and uncertainty; conservatively reconcile historical context through existing World revisions. Material conflict enters unchanged RES-05 coverage and independent veto. | [Dedicated behavior specification](cluster7-res07-behaviors-v0.1.md), [Development evidence](../quality/reports/cluster7-res07-development-evidence-v0.1.md), new domain journeys, existing World/history/sufficiency tests |
| RES-08 Research Efficiency and Reuse | Historical source leads and World retrieval remain optional adaptive capabilities; current claims require fresh inspection; exact duplicate search suppression, justified revalidation, prior gaps and objections remain available with domain instructions. No rediscovery or fan-out is mandatory. | [Approved reuse baseline](cluster7-res08-behaviors-v0.1.md), portfolio new/repeat/stale measured fixtures, PostgreSQL history/B04/World regression and new integrated skill selection |
| RES-10 Domain-Specialized Skills | Bounded substantive AI/ML and Cricket instructions with explicit applicability; selected dynamically, including generic fallback and compatible cross-domain investigation. | [Specialization behavior mapping](cluster7-specialization-behaviors-v0.1.md), component/agent tests and five substantive Dapr cases |
| RES-11 Specialization Lifecycle | Trusted exact registration/approval/provenance; grants, bounded dynamic eligibility, mutual compatibility; platform activation, disable, deprecation and rollback; immutable run pins and live revocation; optional persisted reference-only lifecycle state; exact independent-review/publication binding. | [Contract](../contracts/research-specializations-v0.1.md), component lifecycle tests, execution revocation tests, actual PostgreSQL attribution and Dapr receipt rejection |

The [scenario/result matrix](../quality/reports/res-module-scenarios-v0.1.json)
is the change-specific Capability → Behavior → Scenario → Test → Result → Evidence
map. It supplements the bounded QE pilot registry; it does not silently promote
pilot definition populations or turn component evidence into semantic acceptance.
Active registry mapping digests and generated coverage are refreshed only for
reviewed current test changes; historical receipts and frozen campaigns are intact.

## Architecture and versioning

See [RES Architecture v0.1](../architecture/research-module-v0.1.md). No new agents,
services, dependency, migration, contradiction database or executable plugin loader.
Shared changes are in Research Agent input/decision, existing Runtime binding,
programme grants and existing PostgreSQL completion fences. Optional local control
files are trusted operator state, with atomic replacement and one authorized writer;
unconfigured catalogs are process-local. Every worker needs the same registered
retained definitions and control configuration. Distributed administration is deferred.

Research Agent/prompt v0.14 and decision v0.7 add bounded specialization choice.
Contradiction guidance is v0.1; shared catalog and lifecycle schemas are v0.2.
The two initial skill definitions are v0.2. Every selected skill
has an exact version, instruction-content digest, provenance and approval evidence.
Existing review schemas and sufficiency criteria remain unchanged. New reviewer
prompt attribution includes `contradiction-v0.1`. Historical executions cannot
silently resume under changed code/version envelopes. Old empty specialization
grants remain absent in serialized programmes, preserving historic fingerprints.
`pib.specialization` owns the responsibility-neutral registry and lifecycle; every
skill declares domain, one of the six conceptual responsibilities, task scope and
governance status. Definitions for several responsibilities may share a domain.
Scope participates in the digest, eligible snapshot and selection checks. Research
only admits `understand-world` / `investigation` catalogs. The shared core imports
no agent implementations. V0.1 catalog/control files and old execution versions
fail closed instead of being silently relabeled with v0.2 scope or instruction identity.

The model sees only platform-eligible applicability metadata for selection. Selected
guidance applies within its research role; current authorization and rights remain
application/Runtime decisions. Selection occurs alongside ordinary investigation,
not in a separate classifier or mandatory phase. Programme expiry/revocation,
deactivated skills and source rights are revalidated before/after model/tool calls.
An immutable context receipt binds each final skill-bearing review to the exact
run catalog, latest decision, selected references and investigation fingerprint.

## Substantive integrated examples

Five new scripted domain journeys use actual product/application entry, Dapr,
Runtime, durable model/tool receipts, PostgreSQL source storage, original inspection,
independent sufficiency review and publication/readback boundaries:

- AI/ML: complementary discovery and adult-versus-child original benchmark passages;
  preserve population scope and allow the qualified comparison without a false conflict.
- Cricket: preliminary T20 margin and explicit official corrected scorecard;
  resolve using the inspected correction while citing the original account.
- Generic: original municipal meeting notice, no specialization selected.
- Cross-domain: cricket prediction paper and same-scope replication disagreement;
  select both compatible skills and retain PARTIAL/QUALIFIED output and exact gap.
- Unsupported AI certainty: contrary same-scope passages with an authored definite
  outcome; independent material judgment withholds publication despite ACCEPT.

Each new Dapr case also rejects an actual completed review rebound to a new identity
without its original application context receipt and checks unchanged stored completion,
foreign-owner denial and repeated readback. Existing bounded-parallel, settled-fallback,
ambiguous-usage and empty-result journeys remain separate regression evidence. Reuse,
stale inspection, rights revocation, history/World continuity and financial fences
have complementary production-step and real PostgreSQL/Dapr regressions. Fixture
choices are declared scripts, never evidence that an LLM inferred the right behavior.

## Independent review and failures retained

[Integrated architecture/security review](cluster7-res-module-independent-review-v0.1.md)
was performed by the separate contradiction implementation worker over the other
worker's catalog and coordinator's shared integration. A second
[RES-07 review](cluster7-res07-independent-review-v0.1.md) was performed by the
specialization worker over contradiction guidance. These are internal separate-worker
engineering reviews, not external human/security-owner sign-off or live semantic judgment.

The separate worker also performed the
[v0.2 shared architecture/security review](cluster7-specialization-v0.2-independent-review.md),
covering the responsibility-neutral interface, cross-scope denial, governance,
restart controls and Research-only integration. It found no high/medium issue and
records exact amended source hashes. V0.1 review identities remain historical.

Review found and resolved programme revocation during an in-flight operation and
explicit expected skill-context binding at publication. Built-in approvals now cite
the actual independent engineering review. A low-severity evidence wording correction
clarifies that fixture accounts model separate reports, not independent authorship.
The original review's evidence-file digest identifies its inspected pre-correction bytes.

Retained development failures:

- Six initial contradiction tests failed before coordinator guidance wiring; seven
  controls subsequently passed. This was an expected red integration baseline.
- Four initial Dapr attempts encountered a stale TEST worker v0.12 against v0.13.
  The correct version fence stopped them. Only the owned TEST runner was stopped.
- One journey asserted internal SUPPORTED instead of public PUBLISHED. The assertion
  was corrected to the actual established product contract.
- A focused current-versus-archived study check had 14 failures after prompt changes:
  current reviewer-version expectations and the explicit instruction-drift assertion
  were updated. Original manifests and paid drift-refusal gates were not rewritten.
- Initial lint catches were formatting/line-length issues, corrected before final QA.
- The first consolidated Python pass had three outdated reviewer prompt-version
  assertions (2,313 passed, 3 failed, 5 skipped). The current-version assertions were
  corrected, preserving semantic expectations; the v0.1 rerun passed 2,318 with five
  platform skips and two existing negative-fixture warnings.
- The v0.1 PostgreSQL/Dapr consolidated collection reported 113 passed and six
  failed. A new domain fixture had reused the generic fixture's immutable programme
  identity with different skill grants. Existing admission correctly refused those
  six launches. Only the new fixture's programme namespace was corrected. The full
  receipt and failed TEST state remain retained; affected journeys are rerun in the
  v0.2 scoped verification, with no ledger reset or production guard change.

Historical `qualified-contradiction-1`, original RES-05 dispositions, financial
ledgers, Atlas evidence and sealed Holdout remain untouched. No semantic failure
has been relabeled PASS. No new external operation or uncertain charge exists.

## Consolidated verification

Final checks use the consolidated local pass below, with failures and amendment-driven
reruns retained separately. The v0.2 source is committed at
`555fbb341b3d6e2671a513deb0720e9cec355e87` after shared-core commit `fb16bad` and independent review `a1f9bf6`.
Python 3.11.9, existing repository development dependencies and isolated owned TEST
PostgreSQL/Dapr are used. Commands:

- `.venv-ci/Scripts/python.exe scripts/verify.py fast --part python`
- `.venv-ci/Scripts/python.exe scripts/verify.py fast --part web`
- Relevant PostgreSQL and Dapr collection and exact command:
  [retained v0.1 integration receipt](../quality/reports/res-module-local-integration-v0.1.md)
  and [final v0.2 scoped receipt](../quality/reports/res-module-local-integration-v0.2.md).

| Final check | Exact result | Attribution |
|---|---|---|
| Ruff lint and format | PASS | Consolidated `fast --part python` |
| Mypy | PASS, 245 source files | Python 3.11.9 |
| Python unit/evaluation | 2,323 passed; 5 platform-specific skips; 2 existing negative-fixture warnings; 104.98s | v0.2 consolidated run |
| Development corpus inspection | PASS, 34 scenarios | No Holdout inspection |
| Frontend | 134 tests in 10 files passed; TypeScript and Vite build passed | Same unchanged frontend source, 30.98s tests, 2.78s build |
| Registry, generated coverage, workbook | VALID; no errors; existing pilot/NFR warnings retained | Mapping digest refresh, unchanged workbook byte check |
| Final v0.2 PostgreSQL/Dapr | 115 distinct tests passed: 11 Dapr journeys + 104 PostgreSQL tests; 0 failures/errors/skips | 12 scoped tests in 239.14s, then 103 PostgreSQL tests in 200.56s; one previously-passed no-results case intentionally deselected |

The final PostgreSQL/Dapr source digest was unchanged throughout both v0.2 runs:
`7116f45f5fd64fc7c6e23f11a5ef047e4fdf5028426a5bb1de7d2479e4ce9a7b`.
The amended independent review condition is satisfied by these final integrated
results; the original conditional review record remains intact.

The five Windows skips are Linux/POSIX descriptor and ACL lifecycle controls. Two
Pydantic warnings are existing negative-fixture serialization inputs. No semantic
acceptance claim follows from those fixture passes. The prior v0.1 Python run
passed 2,318 with the same five skips and two warnings. Final v0.2 includes the
new shared-consumer contracts and explicit Research cross-scope denial.

Browser checks are not rerun: no UI behavior changes, and RES-05's accepted browser
deferral remains unchanged. Full unrelated integration, fresh-clone readiness,
real-model evaluation, live-provider/schema/tariff observations and production
deployment are not claimed. Local logs and isolated TEST volumes retain original
results; source digests and reproducible commands are recorded in the receipts.

## Expenditure and proposed acceptance

Estimated external expenditure: USD0. Actual external expenditure: USD0. No existing
provider credits, real model/provider transports, hosted CI or cloud services used.
Fixture token/cost receipts are synthetic accounting inputs, not actual spend. Prior
reserved/unresolved campaign exposure is unchanged and grants no retry authority.

Proposed final owner functional acceptance: review this coherent development increment,
the five capabilities' mapped behaviors, independent engineering findings, exact
consolidated results and the explicit semantic/live limitations. Decide acceptance
and any workbook status changes separately. If live validation is desired, prepare
a bounded, version-pinned plan with distinct Development/Validation and unopened
Holdout, approved model/provider rights and tariffs, budget ceiling and stop rules.
Prior authorization or credits must not be reused implicitly.

## Revision and evidence attribution

All production source files covered by the final v0.2 independent review match its
recorded SHA256 identities. The source/integration fixture manifest and exact
PostgreSQL/Dapr commands are in the final local integration receipt. Windows logs
are retained under the local task temp directory, with hashes in the scenario
receipt; TEST manifests, JUnit and original failed attempts remain in owned local
TEST evidence directories. These are local records, not committed private exports.

Local increment commits before final report packaging:

- `da558c6`: contradiction guidance, behavior mapping and controls.
- `c11df6c`: initial trusted domain catalog/lifecycle.
- `07e1d2b`: optional durable lifecycle controls.
- `c395666`: substantive domain Dapr and PostgreSQL witnesses.
- `d0675dd`: v0.1 independent architecture/security review.
- `9282880`: pinned selection and exact publication context integration.
- `159b615`: independent contradiction guidance review.
- `6e4a58e`: actual review-rebind rejection and test programme namespace fix;
  original consolidated failures retained.
- `fb16bad`: shared responsibility-neutral Specialization Architecture v0.2.
- `a1f9bf6`: independent amended architecture/security review.
- `555fbb3`: Research consumer scope checks and v0.14 run attribution.
- `4fb3559`: final v0.2 integrated receipt, lifecycle upgrade and retained-resource stop evidence.

The final delivery commit contains this report and the final receipts; its exact
HEAD is reported in the owner handoff. No history was rewritten. `sj-integrated`
`b6da4dd` remains an ancestor. Only the owner's two unrelated local files remain
outside committed work: Microsoft Atlas integrity modification and review ZIP,
verified byte-identical to the initial capture. The workbook is byte-identical to
the synchronized baseline: RES-05 Complete; RES-02/07/08 Partial; RES-10/11 Not Started.
All 17 tracked RES-05 evidence files remain byte-identical to that baseline.

All 18 containers across the three owned TEST projects are stopped. Their volumes,
manifests, ledgers, failed attempts, logs and stop receipts are retained; DEV is untouched.
