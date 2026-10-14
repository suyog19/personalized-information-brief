# Cluster 1 delivery report v0.1

Latest local delivery: [closure report](cluster1-closure-report-v0.1.md), verified
implementation `59048fe5bc024e68fd28ddd0273a13bb73b0f540`, starting from integrated
PR #81. Fidelity v0.3, inbox selection and typed fixture/privacy corrections have
unpaid verification. Populated real-HTTP browser evidence is synthetic IAM/model
coverage; mandatory real-IAM/model/review gates remain open. No new model/provider
spend, hosted CI, push, PR or merge was authorized/executed. **NOT YET ACCEPTED.**

Later reconciliation update: PR #77 merged as `76f07c6`; PR #78 is authorized for
integration after current-head CI under the owner's
[Cluster 1 review exception](https://github.com/suyog19/personalized-information-brief/pull/78#issuecomment-6166243089).
Owner acceptance is not independent security review or normal-browser functional
acceptance. The following original delivery evidence is retained; latest reconciled
HEAD, checks and merge identity are recorded in PR #78 and the final report.
The separate 38-call/$6 semantic budget is approved, but not executed by this task.

14 October 2026. **Implemented review candidate; functional completion not claimed.**
Both increments target `sj-integrated`; base `8a9fff99cd601a64b2156d1593326bdd4113d19f`.
No main changes, merges, production deployment or paid model/source calls.

## Delivery and changed components

1. [Composer foundation PR #77](https://github.com/suyog19/personalized-information-brief/pull/77),
   head `9466a89`: bounded ModelPort composition, separate cited fidelity v0.2 calls,
   structural/citation/qualification gates and Development design. Current checks
   and final integration HEAD are recorded in the PR descriptions/final report.
2. [History/inbox integration PR #78](https://github.com/suyog19/personalized-information-brief/pull/78):
   dependent on #77, targets sj-integrated. Publication, API and UI/admin are grouped
   to review the same integrated lifecycle boundary. The PR must remain unmerged
   until independent security/cross-capability review and all required checks pass.

Production components changed:

- `core/final_brief.py`, `agents/brief_composer.py`: versioned bounded inputs/content,
  independent fidelity binding/veto, two-attempt limit and technical privacy.
  Fidelity v0.2 requires cited objections; uncited/foreign references cannot
  authorize publication. Historic v0.1 snapshots remain readable. The authored
  case corpus is unchanged; `plan-v0.2.json` names the active schema/prompt.
- `core/research_review.py`, `persistence/research_execution.py`: unchanged-wire
  ResearchCompletion domain placement/re-export and explicitly approved optional
  composition activation; omitted/null preserves old programme fingerprints.
- `persistence/final_briefs.py`, `adapters/postgres/final_briefs.py`, migrations 0018/0019:
  immutable final/withholding receipts, minimal source snapshots, historical reads,
  definitive source revocation barriers and append-only controlled purge extension.
- `adapters/postgres/research_execution.py`, `bootstrap/research_execution.py`,
  `bootstrap/research.py`: original research and durable operation/budget gateways,
  downstream composition, persisted real events, atomic completion/publication.
- `application/services/briefs.py`, `services/research.py`, `application/workbench.py`,
  `api/product_api.py`: owner-authorized list/detail/source APIs, current versus
  original-version labels and protected persisted Workbench history/diagnostics.
- `memory/research_privacy.py`: new typed briefing reference/hash fields use existing
  opaque-ID treatment; narrative, credential and payment scans remain strict.
- `web/src/BriefInbox.tsx`, ResearchResult/Workbench, API types/style: mobile inbox,
  chronological selection, bookmark/relogin, cited readable content, optional
  sections and original-version publication inspection inside the existing five views.
- Existing CI includes sj-integrated; the local test helper adds `-FinalBriefing`.
  New Development cases, contract/design/security/onboarding/status documentation
  and unit/database/runtime/browser regressions are included.

Original research publications, accepted evidence, migrations 0001–0017, Agent #1
wire schemas, semantic behavior, frozen evaluation artefacts and unrelated local
experiments were preserved. No historical brief is rewritten or silently backfilled.

## Verification

| Command / scope | Result |
| --- | --- |
| `python -m ruff check .` | Pass |
| `python -m ruff format --check .` | Pass |
| `python -m mypy` | Pass, 175 source files |
| `python -m pytest tests/unit -q` | 938 passed; two deliberate malformed-fixture serialization warnings |
| `test-local-dev.ps1 -FullRuntime -TestDatabase pii_cluster1_tests` | Earlier integration regression: 307 passed, two harness-gated process-control drills skipped |
| `test-local-dev.ps1 -FinalBriefing -TestDatabase pii_cluster1_review_tests` | Final-specific real PostgreSQL/Dapr: 19 passed, including seven composition modes; migration 18-to-19 upgrade, replay, concurrent publication and source-expiry copy purge |
| `npm test` | 114 passed |
| `npm run build` | TypeScript/Vite pass |
| `npm run test:browser -- briefs.spec.ts research.spec.ts workbench.spec.ts` | Seven desktop/mobile browser journeys passed |
| `python -m build` | Wheel and sdist built |
| `python -m pib.evaluation inspect-corpus --partition development` | 34 existing Development scenarios inspected; no live evaluation |
| `git diff --check` and integration ancestry | Pass; only Cluster 1 files in isolated worktree |

The same-machine isolated worktree used a fresh Python 3.11 venv/npm install and
fresh isolated database migrations. This is not independent new-machine IAM
onboarding evidence. UI screenshots were inspected; no mobile overflow was found.
Full hosted checks for the integration PR are authoritative at its reported head.

Failures encountered and corrected: forbidden core-to-persistence/runtime imports,
Windows workflow line endings, a test import, a missing fixture import and a live
test-controller/worker version mismatch while source changed. No failures, budget
receipts or unknown-charge barriers were discarded to retry a real charge.

## Acceptance and remaining gates

The [acceptance matrix](cluster1-final-briefing-v0.1.md) distinguishes deterministic
control-path evidence from semantic judgment. Fixtures demonstrate eligible final
publication, citation closure/qualification preservation, vetoes, persistence,
chronology, immutable original associations, idempotency, edit/removal/expiry/source
rights fences, cross-owner/tenant isolation and real persisted admin journeys.
Existing intent, authentication, research and User Understanding regressions pass.

Open gates: independent security/privacy and cross-boundary review; exact provider
schema acceptance; representative real-model semantic fidelity; real DEV IAM
normal-browser owner UAT. No independent reviewer is designated. The owner's
architecture approval is not independent security acceptance. No merge is permitted
until required review is available. See the [reviewer checklist](cluster1-security-review-v0.1.md).

Other limits: no correction/retraction workflow or recurrence; historical execution
steps purged by original research lifecycle remain unavailable; Workbench shows at
most 20 recent final snapshots, while the user API/inbox paginates history. Historical
access remains bounded by original deadlines and current source grants. Backup
physical erasure and comprehensive production resilience are not established.

Capability recommendation: **BRF-02/03/04 and ADM-02 remain Partial**. The workbook
is unchanged because unmerged fixture verification cannot establish complete
functional or semantic acceptance; BRF-02/ADM-02 also contain broader future scope.

## Model/API cost and next semantic evaluation

**Dispatched paid model/source calls: 0. Model/provider spend: $0. New unresolved
real charges: 0.** Fixture ledger amounts are simulated, not provider invoices.
No existing research, formation or protected UAT allowance was used or replenished.

The [Development proposal v0.3](../../evals/briefing/development/plan-v0.3.json)
covers ten cases, with failure injection unpaid. Nine model-backed cases plus two
wire-schema probes permit at most **38 calls**, **1,744,000 input / 182,000 output
tokens**. Proposed model is `gpt-6-sol` through Responses, Standard/default service,
existing provider-default medium reasoning, no tools/storage/cache writes and no
SDK retries. Fidelity uses an independent prompt/call. The official
[model page](https://developers.openai.com/api/docs/models/gpt-6-sol), checked
14 October, lists $2/M input and $10/M output. Estimated maximum is **$5.308**,
with a proposed **$6 ceiling including unresolved exposure**. Larger 8,000-input
probe reservations include strict schema/instruction/overhead; the earlier 2,000
probe budget was insufficient under the runtime's conservative byte accounting.
Verify account/deployment access, current tariff, exact schema hashes and bounded
input reservations and obtain explicit approval before execution.
Acceptance requires zero material invented claims,
lost qualifications, wrong citations or authority bypasses, with human scope and
readability review. No Validation/Holdout tuning is authorized.

## Normal local browser testing

Follow [developer setup](../onboarding/developer-setup.md). After independent review
and separate live-budget approval, apply migrations through the standard launcher
and install a distinct immutable programme carrying `brief_composition_approval_ref`.
Preserve your own IAM, credential source, data volumes and grants; no local bypass.
Open http://127.0.0.1:5173, sign in normally, open a saved need and start authorized
research. Check Latest brief, Previous briefs, Sources and unanswered questions.
Bookmark an older brief, refresh/sign in, then edit the need and confirm the
original-version label. Remove it and confirm all old URLs deny access. The existing
owner Workbench shows fidelity/attempt receipts and original final associations.
These live actions are not authorized under this task's initial no-paid-call scope.
