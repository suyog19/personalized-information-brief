# Issue #194: complete initial T0 baseline

15 November 2026. Owner revision: T0 is the initial frozen evidence opportunity,
not a reconstruction of the Internet on 31 December 2025 and not a system clock.
Current verified revisions of the fixed selected identities are permitted.

**18/18 PASS: six Python, six AI Engineering, six cricket.** No source identity
was substituted. The original eleven-source release, its manifest/active pointer,
source bytes and [historical ingestion report](issue-194-t0-ingestion.md) remain unchanged.

## Release and source provenance

- New release identity: `f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9`.
- Release JSON byte SHA-256: `11d54dfb52d2b5ba78aa3a9d4dffbea0ef20229ef45f7106b7a7c28d0a80efe1`.
- Previous immutable release: `5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4`.
- [Machine-readable ledger](../../evals/capstone-demo/t0/ingestion-v2-manifest.json).
- [Actual retrieval observations](../../evals/capstone-demo/t0/retrieval-v2-preflight.json).

| ID | Status | Source / version | Licence | Version / event date | Actual capture UTC |
| --- | --- | --- | --- | --- | --- |
| AI-01 | PASS | [SWE-bench – Original benchmark definition and project README](https://github.com/SWE-bench/SWE-bench/blob/6551c55bb4075b8dcc35369ec8d331580dda47b9/README.md); `2f106b56ffc9e73f7179a962d4d0f45673319ac5` | MIT | 2025-12-01T18:31:12Z | 2026-11-15T11:22:07.967586+00:00 |
| AI-02 | PASS | [SWE-bench datasets – Verified definition in project guide](https://github.com/SWE-bench/SWE-bench/blob/6551c55bb4075b8dcc35369ec8d331580dda47b9/docs/guides/datasets.md); `af0938cfc35e21e9b8153cbabfe4ad8d824bb3d7` | MIT | 2025-05-07T00:24:58Z | 2026-11-15T11:22:07.967586+00:00 |
| AI-03 | PASS | [GitHub Docs – Review AI-generated code](https://docs.github.com/en/copilot/tutorials/review-ai-generated-code); `164e19962b83dce2b27cbfed0c03fc2b6dbed893` | CC-BY-4.0 | 2025-10-29T18:30:03Z | 2026-11-15T11:22:08.391232+00:00 |
| AI-04 | PASS | [GitHub Copilot Agents — Performance, limitations and safety controls](https://docs.github.com/en/copilot/responsible-use/agents); `8e7396e5e2e02bac9caba10c8d944f938bcd9b52` | CC-BY-4.0 | 2026-10-28T15:36:59Z | 2026-11-15T12:25:12.356514+00:00 |
| AI-05 | PASS | [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity](https://arxiv.org/abs/2507.09089v2); `arXiv v2` | CC-BY-4.0 | 2025-07-25T00:43:07Z | 2026-11-15T11:22:09.173094+00:00 |
| AI-07 | PASS | [Security Weaknesses of Copilot-Generated Code in GitHub Projects: An Empirical Study](https://arxiv.org/abs/2310.02059v4); `arXiv v4` | CC-BY-4.0 | 2025-02-06T15:17:46Z | 2026-11-15T11:22:09.196329+00:00 |
| CR-01 | PASS | [India vs South Africa — ICC Men's T20 World Cup Final 2024-06-29](https://cricsheet.org/downloads/2024_male_json.zip#1415755.json); `1415755 / JSON 1.3.0 revision 2` | ODC-BY-1.0 | event 2024-06-29; revision timestamp unknown | 2026-11-15T12:25:28.609294+00:00 |
| CR-02 | PASS | [India vs England — ICC Men's T20 World Cup Semi Final 2024-06-27](https://cricsheet.org/downloads/2024_male_json.zip#1415754.json); `1415754 / JSON 1.3.0 revision 2` | ODC-BY-1.0 | event 2024-06-27; revision timestamp unknown | 2026-11-15T12:25:28.609294+00:00 |
| CR-03 | PASS | [India vs Australia — ICC Cricket World Cup Final 2023-11-19](https://cricsheet.org/downloads/2023_male_json.zip#1384439.json); `1384439 / JSON 1.3.0 revision 2` | ODC-BY-1.0 | event 2023-11-19; revision timestamp unknown | 2026-11-15T12:25:29.788318+00:00 |
| CR-04 | PASS | [India Women vs South Africa Women — ICC Women's World Cup Final 2025-11-02](https://cricsheet.org/downloads/2025_female_json.zip#1490443.json); `1490443 / JSON 1.3.0 revision 2` | ODC-BY-1.0 | event 2025-11-02; revision timestamp unknown | 2026-11-15T12:25:25.238846+00:00 |
| CR-05 | PASS | [Australia Women vs India Women — ICC Women's World Cup Semi Final 2025-10-30](https://cricsheet.org/downloads/2025_female_json.zip#1490442.json); `1490442 / JSON 1.3.0 revision 2` | ODC-BY-1.0 | event 2025-10-30; revision timestamp unknown | 2026-11-15T12:25:25.238846+00:00 |
| CR-06 | PASS | [South Africa Women vs England Women — ICC Women's World Cup Semi Final 2025-10-29](https://cricsheet.org/downloads/2025_female_json.zip#1490441.json); `1490441 / JSON 1.3.0 revision 2` | ODC-BY-1.0 | event 2025-10-29; revision timestamp unknown | 2026-11-15T12:25:25.238846+00:00 |
| PY-01 | PASS | [PEP 703 – Making the Global Interpreter Lock Optional in CPython](https://peps.python.org/pep-0703/); `b990d0599141b030e68d1a1bb91aac9981d1fd56` | CC0-1.0 | 2025-02-01T09:51:18Z | 2026-11-15T11:22:07.446258+00:00 |
| PY-02 | PASS | [PEP 779 – Criteria for supported free-threaded Python](https://peps.python.org/pep-0779/); `0f2f346145f89d68252585769deea772010d6787` | CC0-1.0 | 2025-10-06T13:57:21Z | 2026-11-15T11:22:07.416369+00:00 |
| PY-03 | PASS | [What’s New in Python 3.14 – Free-threaded improvements and supported phase](https://docs.python.org/3.14/whatsnew/3.14.html); `acd2846b9bb2b491df2c53524a525f9dc37e1f7c` | PSF-2.0 | 2025-12-30T13:03:03Z | 2026-11-15T11:22:07.446258+00:00 |
| PY-04 | PASS | [Python 3.14 – Python support for free threading](https://docs.python.org/3.14/howto/free-threading-python.html); `b053c2abf0a4547ee1a1417cfa5eadc685ea72a6` | PSF-2.0 | 2025-12-02T06:06:15Z | 2026-11-15T11:22:07.341576+00:00 |
| PY-05 | PASS | [Python 3.14 – C API extension support for free threading](https://docs.python.org/3.14/howto/free-threading-extensions.html); `6d5636c7c6f59ad04f2bf1374854f246b3679cc2` | PSF-2.0 | 2025-11-06T10:25:50Z | 2026-11-15T11:22:07.342575+00:00 |
| PY-06 | PASS | [NumPy 2.3 – Thread Safety and Free-threaded Python](https://numpy.org/doc/2.3/reference/thread_safety.html); `26cba7515cd06dc48b504ff92b57c44bb31857dc` | BSD-3-Clause | 2024-08-16T16:58:23Z | 2026-11-15T11:22:07.934309+00:00 |

The original eleven records are reused byte-for-byte, with their existing capture
times, versions and qualifications. No re-capture or publication-date rewrite is
claimed. Their historical 2025 eligibility notes describe those records only.

AI-04 retains the selected GitHub Docs Agents identity. Its file revision is
`8e7396e5e2e02bac9caba10c8d944f938bcd9b52`, 28 October 2026. First observed path
commit is 4 June 2026, not an asserted first web-publication date. The pinned
repository README positively applies CC BY 4.0 to its content folder; the exact
licence is retained. Sections 6-7 and 9-10 cover performance, missed issues/false
positives, command execution, permission boundaries, MCP trust, provider variance,
mitigations and human oversight. This adds agent execution/permission coverage
beyond AI-03's review-code checklist. It remains vendor guidance, not independent
effectiveness research. Navigation/marketing/evaluation includes are omitted;
literal Liquid variables in selected text remain unrendered, not resolved using
today's unrelated includes. No replacement was needed.

All six current Cricsheet records from three originating archives were freshly
checked against the licensed downloads. Their hashes match the previously
verified record bytes exactly, allowing reuse of the earlier factual ICC results,
innings/overs cross-checks. No historical archive investigation was repeated.
The actual new capture times and archive hashes are recorded independently.
The dataset is ODC-BY 1.0; the text carries Cricsheet/Stephen Rushe attribution,
licence URI, derivation/change notice and no endorsement. No ICC/BCCI editorial
text was copied. Retained JSON originals permit offline verification; larger ZIP
payloads remain in private curation storage.

The unchanged `cricsheet-scorecard-v1` computes innings runs, wickets and legal-ball
overs, includes penalty runs, excludes wides/no-balls from legal deliveries and
retired hurt from wickets, and rejects unsupported special innings. Player of match
is recorded metadata; individual batting/bowling statistics and tactics are not
invented or implied. Raw JSON has more detail than the bounded replay text.
Player-performance queries can retrieve the recorded player-of-match source;
this is not full individual-statistics coverage.

Current JSON format 1.3.0 / revision 2 is explicitly identified. Initial creation
dates, event dates, ZIP member modification timestamps and capture times remain
distinct. Exact revision-publication timestamps and amendment details are unknown.
ZIP modification time has no supplied timezone and is not relabelled UTC or
publication. Every match is labelled historical and the current file is not claimed
to be the exact record available on match day. Archive-member fragments identify
the real JSON members, not invented standalone HTTP endpoints.

## Exact content hashes

| ID | Original SHA-256 | Derived SHA-256 |
| --- | --- | --- |
| AI-01 | `f4019976fedbe3027d8a73254773f8ad279841d4839cec5fbc95bebc380df477` | `a690561ae0271b119e4c5bfc225d26dffc4341be06ba80baea72dc0c2da4d07c` |
| AI-02 | `d44632cc0689197dab526b3850d387d907f1cbba6b39b3c69b91237646279a5e` | `959869881b103a5701291e74b2a4bae235a96c2aaa3da4c7f3c18071b4866e7d` |
| AI-03 | `92b9dcc6b6a099719e7b8a2fa9ca2bc9d672577f90dfb2981724e841dc0672e7` | `0f6e8c90f2339d488b797bafc50ba00e979f4725c28d3fca670d6d38122b9229` |
| AI-04 | `a712fa7485f693a1911b3fdb4ca6d70bcb2f96bc2de52337c0ccb6dfdfb55805` | `34352b5d8aaa2a4cd55147d0a7768d6d3448c0cbf8ed5c81cb9d0b1c3d2d746a` |
| AI-05 | `519acfc333bee9b4fe912924563a58df33891995fbc7bbcf69a3e40ac9d843db` | `4b655b23e87bf90af18e84d72775b63ee3b8ac968dd581de53168e193e15ad7d` |
| AI-07 | `80c6f270767140fa631f5e9b380b12de77f81a056a221744a8c40bcaa9787ee9` | `fb3655d82f40aa7c5a680e87b7d2b486ef6856da2b69d701e0b75ca11a29d804` |
| CR-01 | `60274b49839f59ead128c31dac6ae93b61a2d3bd6750b3547a0103f2aa3803c2` | `2eacdc3e6b68a4690ebd4ec6c8c926f50b2c440b5168ad55d0fce9816dc60b69` |
| CR-02 | `929d7fe29747dd9e4e7ad7f71e4c0a2b0a4f686b3f338c2b701164c555bf5db6` | `6b46037c45b94086bc341902ea9726e040b450d453ee08b16fd6e9ed09c42837` |
| CR-03 | `2c43dcd54e8cf846d4319b134641df757a80d0b9f77abaac3c361481bbc53991` | `7b8075a52820ae55ea71c39bb06902702233ce6ca858e9f4a84e5d471b197c62` |
| CR-04 | `149336960c149a6004e93a563ee208825a5f341768e190b90927f309cb005957` | `2c50e4b52ca11beade61cb38518277b190193e51af9eb5f0c29fc16ed5adaba6` |
| CR-05 | `ed0c0c0a54425185efc743b8931d41da3b6a5f69c29ceb7ebe58b5adcda0aecc` | `1c25e3e571450a86ba5f855a823fd6f305ea711f894b29a5716abcf0e468770e` |
| CR-06 | `985602fa58774516b5ce4dfb2db832d77c8a4f2cfdf51dd5ab9a796f11b1b3fe` | `552a2373b99f45935108ebf0e2245d7b0e476825dc64892f07ee1b3291567a90` |
| PY-01 | `6dab9469486c1ef88c8d8107060a1a8e0d8eeee241fa438f406e119a68369a7b` | `96b750b41efa5914d6cfdf3a4f95c8166ad80452b73ef0b7ada2d7e6cb4d6afa` |
| PY-02 | `8f63872c90074ae8a73ae75ad1954ac5a5ba9cbd4e1bd4f1b7733fce73faf513` | `601cab955a075deb6a3188af6c253ed1bba8259b3bceb3bce7bb3aa1e794f833` |
| PY-03 | `d5a79fb4fa3f12e5bac613ca5d6e8f02d0762159ab715167bd8f0aef88571bb9` | `99da8554757db77c39a791112f80e018552504378daa2e2ae8dbd7e5501f4ada` |
| PY-04 | `35501a1fb89c6c44ad05d3ea4aae31a33be84b08c9322dcca1edf572c57b324a` | `252e751697d2124df8133cab4343014dd4e742d36be792557e2898c1ff0e845b` |
| PY-05 | `ff26d5b3199945c7de3a02969076ec363be06b6d328f2899948ff2d32f2491d4` | `569cc38e54ec5ec91b3faf99b99ee97ec5ec879aa980366028ccb89b6bc4c19b` |
| PY-06 | `39773c64985c715eccea3dd738f52a5588223ecf70de2dcb5e0aeb0a8bec0401` | `2a9a6759a01b88ed7dd1906be699c84746c5ef5e2f65bcf822cf6a920164d932` |

## Retrieval findings

No retrieval implementation or version changed. The same generic lexical provider
and seven-result bound search all permitted members. Queries relevant to users 1-10
and additional beginner/practitioner/specialist source needs are recorded verbatim
with actual candidates; profile labels are never passed to the search provider.

- Coding-agent permission/command-execution queries now rank AI-04 first.
- Python free-threading/extension/NumPy queries retain relevant leading candidates.
- Previously problematic broad cricket queries now rank all six cricket records
  before unrelated technical documents; a seventh lexical match may still be irrelevant.
- The Rodrigues player-of-match query ranks CR-05 first; the South Africa/England
  women's semifinal/statistics query ranks CR-06 first.
- Unrelated and absent-event terms return zero. Mixed-area queries can return both
  areas. Lexical matching does not promise semantic completeness or perfect tail precision.

These observations support source coverage, not real-model research quality. No
topic/persona routing, authored findings, curated-answer selection, vector system,
additional LLM stage or corpus-specific lexical rule was added.

## Fresh installation and retained-state behavior

Fresh ordinary Academic Demo initialization now selects the reviewed `t0-v2`
18-source release by default. The launcher delegates unspecified defaults to the
existing initializer; no second policy/funding implementation is introduced.
Cedar (`pilot-v1`) and the prior partial baseline (`t0-v1`) remain explicit developer
choices and retain their original digests. Existing stored settings/authority are
verified as before; an absent legacy launcher choice does not become a new grant,
and an explicit retained bundle change is refused.

Startup uses existing empty-baseline enrollment, exact-path grants, stage/activate
and independent witness. There are no manual source-policy steps. Normal users
continue: Start, log in with any valid demo email, select Snapshot Library,
enter intent, Research. Live/Snapshot and Research again need no restart. No topic
or T0/T1/T2 Research control exists. Source attribution remains non-navigating for
snapshots. Agent, review, Composer, Fidelity, privacy and accounting contracts are
unchanged. Later-study evidence requires explicit new release membership; unselected
Python 3.15/METR follow-up URLs and foreign release locators remain denied.

## Preparing a fresh installation with ten seeded users

Use a new directory and unused ports; preserve the currently running installation.
Once this follow-up is available on the selected branch, the managed launcher can be
used with Git, Python 3.11 and Docker Linux engine/Compose v2:

```powershell
py -3.11 pib-local.py setup --directory C:\Users\ADMIN\pib-t0-complete --branch feat/issue-194-complete-t0 --api-port 18184 --web-port 15184 --no-open
cd C:\Users\ADMIN\pib-t0-complete\source
py -3.11 scripts/demo_users.py seed
py -3.11 scripts/demo_users.py verify
```

After merge, omit `--branch` to use main. On macOS use `python3.11` and a new local
directory; macOS hardware acceptance is not established here. In a separate new
developer checkout, `python dev.py up --demo --api-port 18184 --web-port 15184`
uses the same automatic full baseline. Then run the same seed/verify commands from
that checkout. Users 1-9 retain reviewed personalization ON / learning OFF; user10
remains empty/OFF. Seeding makes no provider call or source-policy change. Ordinary
real AI requires the developer's own funded key and separately authorized spending;
the internal demo allowance is not provider credit.

## Reproduction

```powershell
python scripts/pib_snapshot.py --help
python -m scripts.verify_snapshot_t0 --manifest ingestion-v2-manifest.json
python -m scripts.verify_snapshot_t0 --manifest ingestion-v2-manifest.json --rebuild local-dev-private/t0-full-reproduced-new
python scripts/pib_snapshot.py --root evals/capstone-demo/t0 validate --release f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9
```

The helper verifies exact source components, notices, transformations, membership
and preservation of all eleven prior descriptors, then delegates create/freeze to
the existing CLI in a new directory. Optional `--captured-originals
local-dev-private/t0-complete/raw` also verifies full original HTTP/archive payloads
and exact ZIP members. No activation, network request or rights grant occurs.

## Verification and recommendation

The implementation commits are `6df8277` (sources/release/verification) and
`9260d47` (fresh default, image packaging, tests). Windows Python 3.11 host checks
and Docker Linux PostgreSQL/Dapr/API execution are distinct evidence scopes.

| Check | Observed result |
| --- | --- |
| Focused snapshot/curation/tools/admission/launcher/Academic Demo/cohort units | 130 passed in 13.30s |
| Ruff check / format / mypy | Passed; 1,751 Python files formatted, 328 typed modules |
| Complete manifest plus captured original HTTP payloads/ZIP members | 18 admitted, complete, no blocked records |
| Original 51 tracked corpus files and previous ingestion report against merged main | Byte-exact |
| Clean sparse checkout at `9260d47`, imported source checked to be inside clone | Verified 18; CLI rebuilt exactly `f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9` |
| Dedicated real PostgreSQL snapshot storage/guard tests | 2 passed in 38.77s |
| Fresh PostgreSQL/Dapr/API combined journey | Initial 5 passed, 1 HTTP status-read timeout in 775.23s; unchanged failing-case retry passed in 63.17s |
| Chrome browser, all three ordinary demo journeys | 3 passed in 1.4m |
| Web unit tests / TypeScript and production build | 201 passed (17 files) in 88.82s; build passed |

The API failure was `httpx.ReadTimeout` on a status GET with the existing 30-second
client timeout in the user2 AI-area case. Its background research completed. No
timeout, assertion, source policy or product behavior was weakened; the unchanged
case passed on retry in the same retained TEST installation. This is a remaining
test reliability observation, not an initial all-green combined run. Private raw
logs and failed-run history remain preserved for diagnosis.

Commands used for the fresh stack and browser:

```powershell
python -m tests.snapshot_demo_runner --users --api-port 18182 --web-port 15182 --keep-serving
$env:PIB_TEST_ACADEMIC_DEMO_URL='http://127.0.0.1:18182'
$env:PIB_TEST_SNAPSHOT_T0='1'
$env:PIB_TEST_SNAPSHOT_LIBRARY='t0-v2'
$env:PIB_TEST_DEMO_USERS='1'
python -m pytest tests/integration/test_snapshot_demo_journey.py -k 'other_areas and user2' -q --tb=short -p no:cacheprovider
$env:PIB_TEST_DEMO_BROWSER_URL='http://127.0.0.1:15182'
cd web
npx playwright test --config playwright.demo.config.ts
```

Focused host check commands (repository root, Python 3.11 environment):

```powershell
python -m pytest tests/unit/test_snapshot_t0_complete.py tests/unit/test_snapshot_t0.py tests/unit/test_snapshot_curation.py tests/unit/test_snapshot_tools.py tests/unit/test_snapshot_admission.py tests/unit/test_snapshot_demo_runner.py tests/unit/test_snapshot_demo_fixture.py tests/unit/test_developer_launcher.py tests/unit/test_academic_demo.py tests/unit/test_demo_users.py -q --basetemp local-dev-private/t0-complete-unit-final -p no:cacheprovider
python -m ruff check .
python -m ruff format --check .
python -m mypy --platform linux src/pib
python -m scripts.verify_snapshot_t0 --manifest ingestion-v2-manifest.json --captured-originals local-dev-private/t0-complete/raw
```

The two PostgreSQL checks are `tests/integration/test_snapshot_storage.py`, using
the retained isolated `pib-t0-storage-b93adc9a58fe` TEST database and its configured
test DSN/roles. The Windows runner sets `WindowsSelectorEventLoopPolicy` before
pytest; no credentials are embedded in this report. Web checks from `web` are
`npm test -- --maxWorkers=1` and `npm run build`.

The runner had no library-selection flag: ordinary fresh initialization prepared
`t0-v2` and all eighteen exact replay grants through the existing enrollment,
stage/activate and independent witness. All ten users/45 statements were seeded,
verified and reseeded without provider/source dispatch. Tests cover Python, AI and
cricket intents; owner isolation and knowledge consumption; independent review,
Composer/Fidelity and publication; duplicate delivery; runtime restart and retained
history; stable Snapshot/Live/Snapshot binding and Research again. The unit checks
inspect/revalidate all eighteen aliases with socket/HTTP escape denied, test revoked
rights, missing/corrupt/expired assets, unselected URLs and foreign releases.

[Privacy-safe aggregate](evidence/issue-194-complete/acceptance-aggregate.json)
records project `pib-snapshot-test-8c702369af64`, runtime image
`sha256:6a179412c2fbc2945fa8fddb49f014ec5773c5ef07326ce493f6d5f846a27f37`,
the installed module hashes (matched against source), 19 completed application runs,
12 final briefs and zero unsettled research operations at capture. It confirms the
actual installed release and eighteen members. [Snapshot screenshot](evidence/issue-194-complete/snapshot-published.png)
and [Live after switching](evidence/issue-194-complete/live-after-switch.png) contain
only TEST data, visibly synthetic briefs and historical-event/current-revision
attribution. All model/privacy/reviewer judgments and Live HTTP transports are
scripted; authorization, independent witness, PostgreSQL/Dapr, accounting and
publication paths are real. External paid provider spend was **$0**. These results
establish engineering behavior, not semantic research effectiveness.

The clean reproduction uses a new sparse local Git clone with shared object
storage, a clean working tree and verified clone-local imports. This is not an
independent remote-object clone or macOS hardware acceptance. The full Python/
Runtime/evaluation sweep, hosted Foundation gate, real-model semantic study,
independent human scoring and macOS hardware tests were not run here.

Only the isolated TEST project's services and dedicated PostgreSQL test container
were stopped after checks; volumes, credentials, locks, independent source witness,
history and financial records remain intact. Running `pib-dev-c7fafbed057b` was not
stopped, reconfigured, granted access or otherwise mutated.

**GO for engineering review and a fresh isolated Academic Demo with the approved
18-source baseline. HOLD any claim of real-model semantic quality or readiness
for a time-ordered longitudinal study.** Such a study must account for this mixed
chronology, explicitly design subsequent evidence releases, and obtain its own
paid-call scope/cost authorization. Cricket revision timestamps remain unknown,
individual player statistics are bounded as described above, and lexical tail
noise remains. Recommend Product & Platform and Evidence & Independent Evaluation
cross-boundary review within the existing five review lanes.

PR #192 merged as `f39fc8e099300954edfbab483791608d8e5526f2` during this work.
The separately reviewable completion branch `feat/issue-194-complete-t0` is based
on that merged main, without altering or reopening the merged PR. Creating a new
draft follow-up PR awaits the owner's decision because the earlier instruction
explicitly forbade a replacement PR. No merge, deployment, force push, financial
release or running-demo activation was performed.
