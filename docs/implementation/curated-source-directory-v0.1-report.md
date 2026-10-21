# Curated Source Directory v0.1 engineering report

20 October 2026. Local development candidate on `feat/cluster7-discovery-reuse`.
Engineering verification baseline: `07e6024091e714048c2943ba9d64c44e6ec48095`.
Changes were uncommitted at the local engineering verification checkpoint. The owner
subsequently authorized committing and pushing this increment to the existing feature
branch for independent review, using `[skip ci]` to prevent hosted CI. No PR, merge,
hosted CI dispatch or capability acceptance is authorized by that publication.

## Changes

| Files | Purpose |
| --- | --- |
| `src/pib/source_directory/__init__.py`, `directory.py` | Shared closed metadata contracts, bounded optional digest-admitted configuration and current lifecycle checks |
| `config/source-directory/curated-sources-v0.1.json` | All 28 candidate records, independent versions, attribution and six disabled feeds |
| `src/pib/agents/research/models.py` | Optional directory context, original-page lead identity and action attribution; no decision output schema change |
| `src/pib/agents/research/agent.py` | Existing semantic decision receives optional metadata; separate conditional prompt version and independent review binding |
| `src/pib/bootstrap/research_execution.py` | Pin snapshots, preserve version attribution, propagate navigation lineage, revalidate current lifecycle alongside existing inspection execution |
| `src/pib/bootstrap/research.py`, `conversations.py` | Optional normal and focused Research composition through the same shared component |
| `tests/unit/test_source_directory.py` | Scripted semantic decisions, lifecycle/configuration checks and actual RuntimeTool/HTTP-inspector fixture workflow |
| `docs/architecture/curated-source-directory-v0.1.md` | Architecture, lifecycle/configuration contract and limitations |
| `README.md`, `docs/status/current-project-status.md`, `docs/architecture/current-working-system.md`, `docs/onboarding/developer-setup.md` | Development-stage discoverability and setup; no acceptance promotion |

Supplied YAML SHA256:
`bcf6907d083d855cf71e1a3fbf3ec90436dd5b8ec10a709ef6f43bffe2e40dec`.
The candidate file's own provenance contains the authoritative computed input
digest. Import compared source IDs and every original field, preserving the NDTV
hold in `candidate_usage_rights` while all effective rights remain REVIEW_REQUIRED.
No external source was checked or acquired.

## Verification

Use `.venv-ci/Scripts/python.exe` (Python 3.11.9), not the pre-existing Python 3.14
`.venv`.

| Check | Result |
| --- | --- |
| Focused `pytest tests/unit/test_source_directory.py -q` | 29 passed in 3.51s; included in the final regression run below |
| Research/Specialization unit regression, 34 modules | 592 passed in 8.11s |
| `python -m ruff check src tests/unit/test_source_directory.py` | Passed |
| `python -m ruff format --check src tests/unit/test_source_directory.py` | 251 files already formatted |
| `python -m mypy src` | Success, 250 source files |
| `git diff --check` | Passed; Git emitted its existing Atlas CRLF normalization advisory, without modifying that file |
| `npm.cmd test -- --reporter=dot` in `web` | 134 passed across 10 files |
| `npm.cmd run build` in `web` | TypeScript and Vite build passed |
| Independent review rerun: directory, Research agent and dialogue execution tests | 72 passed in 2.10s |
| Final campaign-stop/event compatibility follow-up: directory, live-study unit fixtures and tool-charge tests | 44 passed in 2.37s; Ruff/format/mypy passed again |

The final regression command selected only the affected unit-test families:

```powershell
.venv-ci/Scripts/python.exe -c "from pathlib import Path; import pytest; paths=sorted(str(p) for p in Path('tests/unit').glob('test_*.py') if p.name.startswith(('test_research_', 'test_specialization_')) or p.name in ('test_source_directory.py','test_semantic_consumer_specialization.py')); raise SystemExit(pytest.main(['-q', *paths]))"
```

Ruff and mypy commands above used the same Python 3.11 interpreter. The earlier
269-test focused regression also passed; it is a subset, not additional independent
semantic evidence. An initial expanded navigation test exposed incomplete mocked
source persistence in the fixture; the fixture now retains the actually stored
observation before the second step. All final tests pass without warnings.

The workflow fixture executes actual `ResearchExecution`, `ResearchAgent`,
`ResearchBudgetOperations`, `RuntimeTool`, `ResearchToolProvider` and
`PublicSourceInspector` with scripted ModelPort outputs, synthetic grants,
MockTransport and in-memory/mocked repositories. Its model durable gateway is
substituted by the existing fixture; this is not PostgreSQL/Dapr durability or
real IAM/model/provider acceptance. No real acquisition, account, payment or
provider operation occurs.

Coverage includes empty/absent directories, no specialization, relevant scripted
inspection, deliberate search/finish, specialized inspection, limited coverage,
unauthorized/corrupt configuration, pinned-state tampering, active-version changes,
suspension/deprecation/retirement/removal, licensed original inspection, missing/
expired/revoked grants, six feed and NDTV acquisition denials, publisher grouping,
metadata/evidence separation, navigation attribution, reservation-time suspension,
fetch-time suspension and retained accounting. Existing regression tests retain
privacy, Runtime gates, source controls, actor/evaluator separation and publication
veto behavior. Scripted choices are not real-model semantic acceptance.

## Boundary and independent review

Directory code imports only standard library, Pydantic and PII-owned base contracts.
It never imports provider tools, grants, evidence, Specialization or acquisition
SDKs. `ResearchSourceScope`, `ResearchToolsPort`, `SourceRightsGrant`,
`ResearchAgent`, `ResearchInput`, `ResearchDecision` and both Research composition
paths were reviewed before integration. Operational rights scopes were not reused
as curated metadata because that would misrepresent acquisition authority.

Inspection retains the existing Runtime authorization, budget reservation,
settlement, privacy/context guards and source revalidation. No new permissions,
allow-all real principal, model call, provider price, retention rule, evidence
authority, canonical semantics or publication decision was introduced. Agent #1,
Specialization v0.3 definitions and independent evaluator responsibilities remain
unchanged. Historical RES evidence, ledgers, receipts and the capability workbook
were not modified. The unrelated Atlas `integrity.json` and review ZIP were neither
modified nor staged by this work.

An independent read-only engineering/security agent compared all 28 original
records and reviewed the boundaries. Its initial predispatch suspension finding
was fixed by the inspection gate; navigation attribution was extended and tested.
Final independent review found **no unresolved Critical/Major findings** and
independently ran 72 focused tests successfully under Python 3.11.9. The reviewer
also reviewed the final campaign-stop/event compatibility delta and documentation
with no Critical/Major findings. A minor documentation wording correction was applied.
The reviewer
also confirmed that source conditions use one current snapshot per step; fresh
gate checks retain operation-time lifecycle enforcement. This review supplements,
and does not replace, the five capability review lanes and required owner/cross-
boundary review before integration.

Deferred: real-model semantic effectiveness, external URL/feed availability and
rights review, provider-specific connectors, RSS polling/processing, background
ingestion, service/admin UI and separate Domain Knowledge storage. Configuration
version discipline across entirely new deployments still requires version control
and operator review; in-flight same-version mutation is checked deterministically.
Suspension after reservation fails closed and preserves the Runtime receipt;
it does not silently release a reserve or retry acquisition.

No PostgreSQL/Dapr, browser, fresh-clone, live-provider or live-model run was
performed. No runtime persistence schema or browser behavior changed. Cluster 7
is not functionally accepted. RES-02/07/08/10/11, workbook reconciliation and
owner-approved integration remain pending; RES-05 browser deferral and Issue #107
are preserved. Stop point: local engineering verification and owner review.
