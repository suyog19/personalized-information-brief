# Issue #194: T0 ingestion and acceptance report

15 November 2026. Parent #187, draft PR #192, prerequisite cohort #193. **HOLD.**

The fixed target remains 18 records (6 Python, 6 AI, 6 cricket). Eleven are admitted:
6 Python, 5 AI, 0 cricket. Seven are blocked. No replacement was silently admitted.
This is an eligible partial release, not completed #194 or three-area acceptance.

## Frozen identity

- Release identity: `5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4`.
- Release JSON file SHA-256: `1e0dbde9243004a1c8ab54a0f6bfc9a25c9c2734baddbd3222951eef969eca8b`.
- Full [machine-readable source ledger](../../evals/capstone-demo/t0/ingestion-manifest.json).
- [Frozen membership](../../evals/capstone-demo/t0/releases/5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4.json).
- [Offline reproduction and setup commands](../../evals/capstone-demo/t0/README.md).

The release digest uses the existing canonical JSON fingerprint; it is distinct
from the stored pretty-printed JSON file hash. Cedar stays unchanged under its
original `2adde6d08ad2a539b0d56570e4c60ac8a127e5fc740c19b692ac141a56b6bb88` release.

## Selected-source ledger

The timestamps below are actual UTC capture times. Revision dates for Git files are
source-file commit times, not assertions of initial publication. The cutoff is
2025-12-31T23:59:59Z. Papers use exact arXiv version submission times.

| ID | Status | Selected identity / version | Licence | Source revision / event | Actual capture UTC |
| --- | --- | --- | --- | --- | --- |
| AI-01 | **PASS** | [SWE-bench – Original benchmark definition and project README](https://github.com/SWE-bench/SWE-bench/blob/6551c55bb4075b8dcc35369ec8d331580dda47b9/README.md); `6551c55bb4075b8dcc35369ec8d331580dda47b9` | MIT | 2025-12-01T18:31:12Z | 2026-11-15T11:22:07.967586+00:00 |
| AI-02 | **PASS** | [SWE-bench datasets – Verified definition in project guide](https://github.com/SWE-bench/SWE-bench/blob/6551c55bb4075b8dcc35369ec8d331580dda47b9/docs/guides/datasets.md); `6551c55bb4075b8dcc35369ec8d331580dda47b9` | MIT | 2025-05-07T00:24:58Z | 2026-11-15T11:22:07.967586+00:00 |
| AI-03 | **PASS** | [GitHub Docs – Review AI-generated code](https://docs.github.com/en/copilot/tutorials/review-ai-generated-code); `164e19962b83dce2b27cbfed0c03fc2b6dbed893` | CC-BY-4.0 | 2025-10-29T18:30:03Z | 2026-11-15T11:22:08.391232+00:00 |
| AI-04 | **BLOCKED** | [GitHub Docs – Responsible Use of Copilot Agents](https://docs.github.com/en/copilot/responsible-use/agents); `unavailable` | CC-BY-4.0 repository coverage exists; selected historical content unavailable | post-cutoff selected file | not captured |
| AI-05 | **PASS** | [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/abs/2507.09089v2); `v2` | CC-BY-4.0 | 2025-07-25T00:43:07Z | 2026-11-15T11:22:09.173094+00:00 |
| AI-07 | **PASS** | [Security Weaknesses of Copilot-Generated Code in GitHub Projects: An Empirical Study](https://arxiv.org/abs/2310.02059v4); `v4` | CC-BY-4.0 | 2025-02-06T15:17:46Z | 2026-11-15T11:22:09.196329+00:00 |
| CR-01 | **BLOCKED** | [India vs South Africa — ICC Men's T20 World Cup Final / 1415755](https://cricsheet.org/downloads/2024_male_json.zip); `revision 2` | ODC-BY-1.0 | 2024-06-29 | 2026-11-15T11:22:56.768603+00:00 |
| CR-02 | **BLOCKED** | [India vs England — ICC Men's T20 World Cup Semi Final / 1415754](https://cricsheet.org/downloads/2024_male_json.zip); `revision 2` | ODC-BY-1.0 | 2024-06-27 | 2026-11-15T11:22:56.768603+00:00 |
| CR-03 | **BLOCKED** | [India vs Australia — ICC Cricket World Cup Final / 1384439](https://cricsheet.org/downloads/2023_male_json.zip); `revision 2` | ODC-BY-1.0 | 2023-11-19 | 2026-11-15T11:22:54.524893+00:00 |
| CR-04 | **BLOCKED** | [India vs South Africa — ICC Women's World Cup Final / 1490443](https://cricsheet.org/downloads/2025_female_json.zip); `revision 2` | ODC-BY-1.0 | 2025-11-02 | 2026-11-15T11:22:40.120339+00:00 |
| CR-05 | **BLOCKED** | [Australia vs India — ICC Women's World Cup Semi Final / 1490442](https://cricsheet.org/downloads/2025_female_json.zip); `revision 2` | ODC-BY-1.0 | 2025-10-30 | 2026-11-15T11:22:40.120339+00:00 |
| CR-06 | **BLOCKED** | [South Africa vs England — ICC Women's World Cup Semi Final / 1490441](https://cricsheet.org/downloads/2025_female_json.zip); `revision 2` | ODC-BY-1.0 | 2025-10-29 | 2026-11-15T11:22:40.120339+00:00 |
| PY-01 | **PASS** | [PEP 703 – Making the Global Interpreter Lock Optional in CPython](https://peps.python.org/pep-0703/); `152a687059b899e69f9e2a866c331c3cb86949e9` | CC0-1.0 | 2025-02-01T09:51:18Z | 2026-11-15T11:22:07.446258+00:00 |
| PY-02 | **PASS** | [PEP 779 – Criteria for supported free-threaded Python](https://peps.python.org/pep-0779/); `152a687059b899e69f9e2a866c331c3cb86949e9` | CC0-1.0 | 2025-10-06T13:57:21Z | 2026-11-15T11:22:07.416369+00:00 |
| PY-03 | **PASS** | [What’s New in Python 3.14 – Free-threaded improvements and supported phase](https://docs.python.org/3.14/whatsnew/3.14.html); `8680b18f265975e9578c2b85673b08b080bd1eaa` | PSF-2.0 | 2025-12-30T13:03:03Z | 2026-11-15T11:22:07.446258+00:00 |
| PY-04 | **PASS** | [Python 3.14 – Python support for free threading](https://docs.python.org/3.14/howto/free-threading-python.html); `8680b18f265975e9578c2b85673b08b080bd1eaa` | PSF-2.0 | 2025-12-02T06:06:15Z | 2026-11-15T11:22:07.341576+00:00 |
| PY-05 | **PASS** | [Python 3.14 – C API extension support for free threading](https://docs.python.org/3.14/howto/free-threading-extensions.html); `8680b18f265975e9578c2b85673b08b080bd1eaa` | PSF-2.0 | 2025-11-06T10:25:50Z | 2026-11-15T11:22:07.342575+00:00 |
| PY-06 | **PASS** | [NumPy 2.3 – Thread Safety and Free-threaded Python](https://numpy.org/doc/2.3/reference/thread_safety.html); `0532af47d6a815298b7841de00bdbc547104b237` | BSD-3-Clause | 2024-08-16T16:58:23Z | 2026-11-15T11:22:07.934309+00:00 |

## Rights and extraction review

Each admitted record carries an explicit model-processing/display/retention basis,
attribution, change notice and full applicable licence notice. The serving expiry
is 2027-12-31; it is a local retention bound, not a claim that the open licences expire.
Source-policy authority still bounds the actual demo grant to its existing programme
deadline. Original grants, witness and publication mechanisms are unchanged.

- PEP 703/779: public-domain/CC0 statements in the pinned PEPs. PEP 703 is an
  attributed extract excluding third-party Motivation quotations; proposal status,
  implementation scope, historical predictions, compatibility and caveats remain.
- Python: the pinned documentation licence explicitly covers software and documentation;
  PSF and historical notices are carried. PY-03 contains the two complete relevant
  free-threading sections, including supported-but-optional/default qualifications.
  PY-04/05 preserve the complete pinned HOWTOs and limitations.
- NumPy: v2.3.0 source tree, BSD-3-Clause copyright, conditions and disclaimer retained.
- SWE-bench: MIT project-authored documentation only. No issue datasets, patches,
  linked sites or images were ingested. AI-01 captures the benchmark Overview.
  An initial full-README import was refused by the existing numeric privacy guard
  on a public tweet identifier; no guard was changed. The narrower selected extract
  avoids unrelated news/promotional material. AI-02 preserves the historical guide,
  including its original dataset-size statements; those are not independently certified.
- GitHub Docs: exact pre-cutoff Markdown and CC BY 4.0 repository licence. Vendor
  review guidance is not independent research. Liquid variables are retained as source
  text; current includes are never resolved.
- Both papers: the exact arXiv v2/v4 abstract pages link to CC BY 4.0 at ingestion.
  The ledger retains those actual licence hrefs, page hashes and capture times.
  Paper article HTML components are retained for deterministic text extraction.
  Site chrome, images and SVG are omitted from derived text; math layout is flattened.
  METR includes methodology, discussion/key caveats and Appendix B misreadings.
  The security paper includes research design, discussion, validity threats and conclusion.
  The studies measure different outcomes/populations; no inferred contradiction or
  current-tool performance claim is authored.

Raw original HTTP payload hashes differ from article-component hashes; both are
recorded. Full permitted payloads and source archives remain under private curation
storage; small Git source files/article components and exact derived bytes reproduce
offline from a clean checkout. No private credentials, user records or model output
are part of the curated corpus.

## Blocking evidence and required decisions

AI-04 is absent from the complete pre-cutoff GitHub Docs tree
`a93e027d33b716740231f52ce5d659ac1044dc63` (22 December 2025); the path history
through the cutoff is empty. The selected file history begins 4 June 2026.
The pre-cutoff `copilot-coding-agent.md` is a possible separately reviewed alternative,
not this selected identity; it has not been substituted. Owner selection is needed
only if that replacement is desired.

All six exact cricket match IDs were resolved in licensed originating Cricsheet JSON
archives. Every captured member is data format 1.3.0, revision 2, with ZIP member
modification time 3 November 2026. `meta.created` is an initial creation date, not
proof of revision-2 availability before cutoff. A 2025 female-archive Wayback CDX
lookup returned no matching historical captures. Additional pre-cutoff CDX queries
for 2023/2024 male and full-year 2023/2024/2025 JSON archives also returned empty
results; their exact requests and timestamps are recorded in the machine ledger.
No defensible earlier bytes or
amendment history were recovered. They stay BLOCKED pending such evidence; the
event dates and otherwise correct scorecard totals cannot waive historical eligibility.

`cricsheet-scorecard-v1` computes totals, wickets and overs from supplied deliveries,
handles wides/no-balls, retired hurt and innings penalties, and refuses special
innings it cannot faithfully represent. It invents no tactics or player statistics.
All six current-data diagnostic projections match the ICC factual results/totals/overs
linked in the ledger. This cross-check does not establish historic record bytes.
No ICC/BCCI editorial text was copied into the library. Current JSON originals,
archives and projection files are retained privately. The curator ledger also
records explicitly labelled current-data diagnostics and factual cross-checks.
Blocked metadata is curator-only,
excluded from Docker serving assets, source search, aliases and model context.

## Exact original and derived hashes

For blocked cricket, the derived hash identifies the **quarantined current-data
diagnostic**, not a release member. AI-04 has no captured material or invented hash.

| ID | Original SHA-256 | Derived SHA-256 |
| --- | --- | --- |
| AI-01 | `f4019976fedbe3027d8a73254773f8ad279841d4839cec5fbc95bebc380df477` | `a690561ae0271b119e4c5bfc225d26dffc4341be06ba80baea72dc0c2da4d07c` |
| AI-02 | `d44632cc0689197dab526b3850d387d907f1cbba6b39b3c69b91237646279a5e` | `959869881b103a5701291e74b2a4bae235a96c2aaa3da4c7f3c18071b4866e7d` |
| AI-03 | `92b9dcc6b6a099719e7b8a2fa9ca2bc9d672577f90dfb2981724e841dc0672e7` | `0f6e8c90f2339d488b797bafc50ba00e979f4725c28d3fca670d6d38122b9229` |
| AI-04 | `unavailable` | `not admitted` |
| AI-05 | `519acfc333bee9b4fe912924563a58df33891995fbc7bbcf69a3e40ac9d843db` | `4b655b23e87bf90af18e84d72775b63ee3b8ac968dd581de53168e193e15ad7d` |
| AI-07 | `80c6f270767140fa631f5e9b380b12de77f81a056a221744a8c40bcaa9787ee9` | `fb3655d82f40aa7c5a680e87b7d2b486ef6856da2b69d701e0b75ca11a29d804` |
| CR-01 | `60274b49839f59ead128c31dac6ae93b61a2d3bd6750b3547a0103f2aa3803c2` | `409a97be56bb2d049402da530fb7ccf74ce2de1dd73395d5db3cdc85e520c995` |
| CR-02 | `929d7fe29747dd9e4e7ad7f71e4c0a2b0a4f686b3f338c2b701164c555bf5db6` | `acc76a0e821bcaf75e7ef12c900cc54d24061b11893e65fa6af6fa11a368aa2a` |
| CR-03 | `2c43dcd54e8cf846d4319b134641df757a80d0b9f77abaac3c361481bbc53991` | `769f9915f841a58d4689f6e5a22fb40d1b4c402aa26cd1d5d58ca3fe97e61188` |
| CR-04 | `149336960c149a6004e93a563ee208825a5f341768e190b90927f309cb005957` | `822f145f45cecc99df9bc9c777ac16ebf4567324e441f9090038b2a7ba0dea34` |
| CR-05 | `ed0c0c0a54425185efc743b8931d41da3b6a5f69c29ceb7ebe58b5adcda0aecc` | `26ff69c5ec16395b6af0f94009d676e0d92f4623ad1021c54e23ad0fdf9b251f` |
| CR-06 | `985602fa58774516b5ce4dfb2db832d77c8a4f2cfdf51dd5ab9a796f11b1b3fe` | `b27db8fdabd52f0844d5b99f89b89d4b3d4b784c5bf734c68a961acf38b30af8` |
| PY-01 | `6dab9469486c1ef88c8d8107060a1a8e0d8eeee241fa438f406e119a68369a7b` | `96b750b41efa5914d6cfdf3a4f95c8166ad80452b73ef0b7ada2d7e6cb4d6afa` |
| PY-02 | `8f63872c90074ae8a73ae75ad1954ac5a5ba9cbd4e1bd4f1b7733fce73faf513` | `601cab955a075deb6a3188af6c253ed1bba8259b3bceb3bce7bb3aa1e794f833` |
| PY-03 | `d5a79fb4fa3f12e5bac613ca5d6e8f02d0762159ab715167bd8f0aef88571bb9` | `99da8554757db77c39a791112f80e018552504378daa2e2ae8dbd7e5501f4ada` |
| PY-04 | `35501a1fb89c6c44ad05d3ea4aae31a33be84b08c9322dcca1edf572c57b324a` | `252e751697d2124df8133cab4343014dd4e742d36be792557e2898c1ff0e845b` |
| PY-05 | `ff26d5b3199945c7de3a02969076ec363be06b6d328f2899948ff2d32f2491d4` | `569cc38e54ec5ec91b3faf99b99ee97ec5ec879aa980366028ccb89b6bc4c19b` |
| PY-06 | `39773c64985c715eccea3dd738f52a5588223ecf70de2dcb5e0aeb0a8bec0401` | `2a9a6759a01b88ed7dd1906be699c84746c5ef5e2f65bcf822cf6a920164d932` |

## Retrieval observations and temporal isolation

[Actual candidate lists](../../evals/capstone-demo/t0/retrieval-preflight.json) record
ordinary paraphrases relevant to all ten seeded profiles, with only the query passed
to search. The unchanged generic lexical scorer ranks relevant Python/AI documents
first for the focused development queries. It retains the seven-result tool bound.
Explicit unrelated and cricket-specific terms return zero. Broader cricket questions
return unrelated lexical candidates from the incomplete corpus. This is a documented
relevance limitation; no topic/profile routing, padding, embeddings or LLM stage was added.

Python 3.15 and the February 2026 METR follow-up are absent from frozen membership.
Future-URL query strings can match older lexical text; their candidates remain only
eligible T0 members. Direct future/blocked URLs, query-string aliases, foreign release
locators and original URL escape attempts are denied without DNS/HTTP. Replayed
observations use actual inspection times and retain the original November 2026 capture.

## Engineering and installation verification

Actual Windows host / Python 3.11.9 verification:

| Scope | Observed result |
| --- | --- |
| Focused snapshot, curation, admission, runner, cohort, demo and launcher tests | **119 passed in 13.87s**. `pytest tests/unit/test_snapshot_t0.py tests/unit/test_snapshot_curation.py tests/unit/test_snapshot_tools.py tests/unit/test_snapshot_admission.py tests/unit/test_snapshot_demo_runner.py tests/unit/test_snapshot_demo_fixture.py tests/unit/test_developer_launcher.py tests/unit/test_academic_demo.py tests/unit/test_demo_users.py -q --tb=short -p no:cacheprovider --basetemp <new private path>` |
| Repository Ruff lint and format | Passed: `python -m ruff check .` and `python -m ruff format --check .`; 1,749 Python files formatted at that check. |
| Production typing | `python -m mypy src/pib scripts/pib_snapshot.py --platform linux`: passed, 328 modules. Linux typing on Windows is not Linux execution evidence. |
| Actual original payloads, components, licence notices, extraction and frozen bytes | `python -m scripts.verify_snapshot_t0 --captured-originals local-dev-private/t0-curation/raw`: passed; eleven admitted, seven blocked, `complete=false`. |
| CLI registration/freeze reproduction in a new output directory | `python -m scripts.verify_snapshot_t0 --rebuild local-dev-private/t0-reproduced-a`: same exact release digest. |
| Focused real PostgreSQL admission/commit/rights tests | **2 passed in 26.81s**: `tests/integration/test_snapshot_storage.py`, isolated `pib-t0-storage-b93adc9a58fe`, Windows Selector-loop wrapper and existing CI role prerequisites. |
| Fresh combined PostgreSQL/Dapr/API/cohort journey | **3 passed in 467.98s**, first complete startup/journey in `pib-snapshot-test-e77987e54777`. Command below. |
| Final Chrome journey after the navigation repair | **1 passed, about 1.3 minutes**. Ordinary intent, Snapshot publication, visible authorized-extract provenance, no replay/original navigation links, then Live Research again without restart. Screenshots visually inspected. |
| Affected UI suites after the navigation repair | **62 passed across 3 files**: `npm test -- --maxWorkers=1 src/SnapshotResearch.test.tsx src/BriefInbox.test.tsx src/ResearchResult.test.tsx`. |
| Final full web suite | **201 passed across 17 files**, `npm test -- --maxWorkers=1`, 111.16s after the interrupted attempts. |
| TypeScript/Vite | `npm run build`: passed after the source-attribution change. |

The initial full frontend run passed 200 tests before the additional navigation
regression test. An intervening concurrent run of 201 tests had nine failures,
principally timeouts and related assertions. A serial run during clone work also
timed out in Provider Administration and was interrupted. These attempts are not
passes; no assertions or timeouts were weakened. The two interrupted broad retries
are incomplete runs; ordinary host commands also stalled during these attempts.
The final unchanged serial run subsequently passed all 201 tests; the exact cause
of the earlier stalls is not claimed to be diagnosed.

A fresh local **sparse clone** of the source/scripts/library paths at
`e3451d49d53e29dd6ed98013158a1f5643ecf9c3`, with `core.longpaths=true`, had a clean
Git working tree. Python was explicitly pointed at the cloned `src/`, checked its
import location, verified every permitted component/derived hash and delegated a
new registration/freeze to the CLI. It reproduced the same exact release digest.
The clone used a local shared Git object store; no private capture files or host
source imports were needed. This is scoped clean-checkout snapshot reproduction,
not a complete independent-object clone or fresh macOS installation.
The subsequent `077182f` helper guard pins reproduction to the manifest even when
a curator changes `active.json`; its regression test is included in the final
119-test run. It changes neither frozen bytes nor serving Runtime code.

An earlier complete Windows checkout hit existing repository path-length limits.
The separate long-path full-clone retry was interrupted during host stalls. Failed
and partial clone directories remain preserved; none was reset or presented as a
successful full fresh-checkout acceptance.

The initial dedicated PostgreSQL test invocation failed because the harness omitted
the existing CI `pii_app` role prerequisite. The original database was preserved;
the existing CI roles were added and the unchanged tests passed. No database,
financial ledger or source authority was deleted or recreated to obtain a pass.

```powershell
.venv-ci/Scripts/python.exe -m tests.snapshot_demo_runner --t0 --users --api-port 18180 --web-port 15180 --keep-serving
```

From `web`, after setting `PIB_TEST_ACADEMIC_DEMO_URL=http://127.0.0.1:18180`,
`PIB_TEST_DEMO_BROWSER_URL=http://127.0.0.1:15180` and `PIB_TEST_SNAPSHOT_T0=1`:

```powershell
npx playwright test --config playwright.demo.config.ts snapshot-demo.spec.ts
```

The runner delegates to ordinary `dev.py` startup and the existing initializer.
The fresh installation automatically prepared only the eleven pinned replay grants
through baseline enrollment, stage, activation and independent witness. All ten
reviewed users/45 statements were seeded and verified without a model/source call;
unchanged reseeding was a no-op. The journey exercises two seeded users, both source
modes, duplicate delivery, ownership isolation, retained release/provenance and
runtime restart. It makes no source-policy/grant/configuration calls. Provider
credential setup uses only the explicitly fictitious TEST key.

[Privacy-safe aggregate](evidence/issue-194/acceptance-aggregate.json) records the
observed 14 completed application runs, 10 final briefs and zero unsettled research
operations at capture, plus the exact runtime image/module hashes. The three serving
snapshot/setup module hashes were checked against this developer source. API/runtime
implementation is `876db81`; `790b8dc` additionally preserves legacy launcher
selection without inventing a new flag, and `e3451d4` closes the original-page UI
navigation gap. Corpus/cap/extraction implementation is `57d9c24`.

[Snapshot screenshot](evidence/issue-194/snapshot-published.png) and
[Live after switching](evidence/issue-194/live-after-switch.png) use only synthetic
TEST data. The scripted brief is visibly labelled synthetic and is not a quality
claim. All model/privacy/reviewer judgments and the Live source transport are
scripted. Authorization, witness, PostgreSQL, Dapr execution, accounting and
publication control paths remain real. External paid provider spend was **$0**.

Only the isolated TEST project's services were stopped after browser verification;
its installation, stable locks, credentials, witness, history, receipts and volumes
remain together. The dedicated PostgreSQL test container was stopped with its
volume retained. Running `pib-dev-c7fafbed057b` was not stopped, reconfigured or
given source authority. Its seeded users, history, keys, ledgers and active release
were not edited. Cedar's frozen files are unchanged.

The full Python/evaluation/Runtime suite, paid semantic study, independent human
scoring, hosted Foundation gate, Linux host unit sweep and macOS hardware acceptance
were not run for this change. Docker Linux execution is recorded separately from
Windows tests. This work does not establish complete three-area source relevance,
live Internet quality or real-model research quality.

## Recommendation

**HOLD #194 completion, PR readiness and merge.** The bounded eligible subset and
engineering mechanisms are reviewable. Completing the selected baseline requires
defensible pre-cutoff Cricsheet revisions and an owner decision on the unavailable
AI-04 identity if replacement is desired. Keep draft #192; no merge, deployment,
running-demo activation or paid verification is part of this delivery. Recommended
cross-boundary review: Product & Platform and Evidence & Independent Evaluation,
with the existing five review lanes preserved.
