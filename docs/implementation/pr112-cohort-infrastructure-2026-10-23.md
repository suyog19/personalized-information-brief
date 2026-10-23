# PR #112 cohort infrastructure diagnosis — 23 October 2026

Status: locally verified and independently reviewed; pending owner approval for hosted expenditure. Published HEAD remains `e90517cc00d73b2cd8556f058fe82e7cadca019c`; no push, dispatch, rerun or merge was performed in this investigation. Accepted application changes were not modified. No paid model/search transports were invoked.

## Evidence and cause

Read-only collection compared the successful cohort in [run 39796550818](https://github.com/suyog19/personalized-information-brief/actions/runs/39796550818) with **both attempts** of [run 39808674427](https://github.com/suyog19/personalized-information-brief/actions/runs/39808674427). All three used Ubuntu **26.04**, image **20261012.163.1**, provisioning **20261012.601**, and locked Playwright **1.63.0**. An Ubuntu version transition or browser incompatibility does not explain the difference.

| Evidence | Successful baseline | Failure attempt 1 | Failure attempt 2 |
| --- | --- | --- | --- |
| Browser command | `playwright install --with-deps chromium` | Same | Same |
| apt download | 24.9 MB in 1s, 38.9 MB/s | Still fetching at timeout | 24.9 MB in 7m25s, 56.0 kB/s |
| Cohort execution | 281s | Never reached | Started 02:12:14 UTC; cancelled 02:12:52 UTC |
| Whole cohort job | 342s | Eight-minute timeout | Eight-minute timeout |
| Native witnesses | 8 journeys, 64 interactions, restart, 2 browser tests | None | None completed |

The environmental trigger was Ubuntu mirror throughput. The CI design compounded it by sharing an eight-minute budget between unpredictable OS provisioning and an approximately five-minute witness. A successful browser-cache restore does not eliminate `--with-deps`: the cache contains browser files under `~/.cache/ms-playwright`, not VM packages. Fresh runners repeat apt installation regardless of the browser-cache hit. See [Playwright CI/cache documentation](https://playwright.dev/docs/ci).

The successful baseline's journey JUnit suite was 195.173s, restart suite 6.118s, and browser report 1.267s: about 202.558s of native witness time, excluding build, startup, transitions and disposal. Raising the timeout alone would retain the avoidable mirror dependency.

Retry artifact **12474040160**, `cohort-evidence-39808674427-2`, was downloaded and SHA-256 verified against GitHub's artifact digest. It contains only the starting manifest: runner/gateway image identities, zero recorded containers/networks/volumes, no native witness evidence or result. Cancellation occurred around application build/stack startup, before completed journeys, not at a restart assertion. Its source commit is the expected CI merge revision `796b6ba36600a8c2578f753e62e60d33dd922b6c`. Incomplete evidence remains a failure.

## Dependency assessment

[Playwright 1.63.0 native dependency definitions](https://github.com/microsoft/playwright/blob/v1.63.0/packages/playwright-core/src/server/registry/nativeDeps.ts) support Ubuntu 24.04 and 26.04 with the same 21 Chromium library packages:

`libasound2t64`, `libatk-bridge2.0-0t64`, `libatk1.0-0t64`, `libatspi2.0-0t64`, `libcairo2`, `libcups2t64`, `libdbus-1-3`, `libdrm2`, `libgbm1`, `libglib2.0-0t64`, `libnspr4`, `libnss3`, `libpango-1.0-0`, `libx11-6`, `libxcb1`, `libxcomposite1`, `libxdamage1`, `libxext6`, `libxfixes3`, `libxkbcommon0`, `libxrandr2`.

Logs mark 20 of these already current; `libnss3` was present but selected for upgrade. ACL, `fonts-noto-color-emoji`, `libfontconfig1`, `libfreetype6` and `fonts-liberation` were also already current. The complete additional apt transaction was:

- Nine new packages: `fonts-ipafont-gothic`, `fonts-freefont-ttf`, `fonts-tlwg-loma-otf`, `fonts-unifont`, `fonts-wqy-zenhei`, `xfonts-cyrillic`, `xfonts-encodings`, `xfonts-scalable`, `xfonts-utils`.
- Four upgrades: `libnss3`, `libnss3-tools`, `xserver-common`, `xvfb`.

The cohort uses bundled headless Chromium, no Xvfb, no screenshot baselines and no CJK/font-specific assertions. Both required browser cases exercise the UI and synthetic owner/foreign-owner boundary. Their shared libraries remain necessary; the additional fonts/X11 tools are unnecessary for these witnesses. The named [Ubuntu 24.04 runner inventory](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md), [toolset](https://github.com/actions/runner-images/blob/main/images/ubuntu/toolsets/toolset-2404.json) and [Chrome installation script](https://github.com/actions/runner-images/blob/main/images/ubuntu/scripts/build/install-google-chrome.sh) establish the preinstalled browser/ACL baseline. Inventory changes over time; actual launch is checked on each run.

## Minimal correction

Only these infrastructure/test/report files change:

1. `.github/workflows/checks.yml`: cohort only, named `ubuntu-24.04`, distro/architecture/lock-specific browser cache, verify existing ACL tools, install locked browser binaries without apt, then launch smoke. Outer timeout 15m; prerequisite 2m, browser/UI preparation 3m, required cohort 7m, artifact upload 1m. Their 13m maximum leaves 2m for checkout/setup/cache/post-job overhead. Native witness remains approximately 4–5m, with margin inside 7m.
2. `scripts/ci_chromium_smoke.cjs`: verify installed Playwright matches the committed lock, reject host-validation bypass, launch actual bundled Chromium, render a fixed synthetic accessible button and PNG, close browser, fail on any error. No application/private data or network page is used.
3. `tests/unit/test_ci_cohort.py`: focused workflow regression protecting the new prerequisite path; existing witness, rejection, ownership and cleanup assertions remain intact.
4. This engineering report.

Runner pinning reduces OS drift; it is not claimed to cure a mirror. Removing the cohort's apt path removes that dependency. Missing ACL/native libraries or browser binaries fail before TEST, with raw Actions setup/smoke logs. Existing conditional cohort artifact upload remains unchanged; after cohort creation, its manifest/evidence still upload on failure. No `continue-on-error`, host-validation bypass, fallback apt, required-check changes or application changes were introduced.

Rejected alternatives: timeout-only retains the trigger; browser cache alone cannot cache OS packages; ad-hoc apt retries/mirror selection add network delay; a new browser container adds image/version/network/mount ownership complexity to an existing Docker lifecycle. A container was used only as a local verification proxy. The separate accepted durable-runtime browser job still uses apt and has independent mirror exposure; this patch does not silently broaden scope to it.

## Local verification

An owned Ubuntu 24.04 Docker proxy used Python 3.11.17, Node 24.22.1, real PostgreSQL 17.6 and pinned Dapr 1.18.4 images. The proxy has the core native Chromium libraries and ordinary Liberation/emoji fonts, without Xvfb or the additional font downloads. Browser binaries started from an empty cache. Its digest-pinned Dockerfile and exact version/package manifest are retained with local evidence. This is **not** an exact GitHub-hosted runner image or a reproduction of its package mirror.

| Command / check | Result | Duration |
| --- | --- | --- |
| `cd web && npm ci` | PASS | 5.790s |
| `cd web && npm run build` | PASS | 3.809s |
| `cd web && npx --no-install playwright install chromium`, empty cache | PASS | 77.497s |
| `node scripts/ci_chromium_smoke.cjs` | PASS, Playwright 1.63.0 / Chromium 153.0.8010.12 | 0.437s |
| Same browser installation, warm cache | PASS | 0.552s |
| Smoke with empty `PLAYWRIGHT_BROWSERS_PATH` | Expected failure, exit 1 | 0.262s |
| Smoke with `PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=1` | Expected failure, exit 1 | 0.265s |
| Original `scripts.ci_cohort.main()` | PASS: 8 journeys / 64 chronological sessions / 1 restart / 2 browser tests / zero skips | 260.802s |
| Focused Linux unit command below | 129 passed, zero skips | 3.41s |
| Ruff check + format check on changed Python test | PASS | Focused |
| actionlint 1.7.7, syntax/expression validation | PASS | Focused |
| Onboarding tracked-content/link check; `git diff --check` | PASS | Focused |

Focused Linux unit command:

```sh
PYTHONPATH=src python -m pytest tests/unit/test_ci_cohort.py tests/unit/test_cohort_restart.py tests/unit/test_ci_scope.py tests/unit/test_cohort_scope.py tests/unit/test_local_test_stack.py tests/unit/test_local_test_stack_review.py -q --junitxml=../results/focused-unit.xml
```

The original cohort invocation ran through the existing creation, fingerprint, ACL/UID, Docker identity, exact-count, restart, browser and ownership-checked disposal code, without assertion/deadline overrides. Manifest `pii-test-ci99-acd59e2568164699a8ec85c795d571d3` ended `disposed`, all three native result fields `passed`, with disposal receipt retained. Journey suite alone was 173.451s. No DEV database/configuration/credentials were mounted. TEST data lived in an owned ext4 volume; Docker access was local to the disposable Linux controller. Two explicitly allocated, verified non-overlapping local subnets avoided the workstation's exhausted default Docker pool, retaining internal flags and ownership checks; that local-only adapter is recorded and is not part of the patch.

Preserved unsuccessful local setup evidence: an initially partial Git source replica correctly failed the existing fingerprint output-bound guard before witnesses. Restoring the complete HEAD tree inside the disposable replica resolved that harness issue; the guard was not changed. The initial expanded unit run passed 127 cases but failed two imports because the runtime-only proxy lacked the declared dev dependency `jsonschema`; installing 4.26.0 and repeating the same focused command produced 129 passes. Windows had 53 passes and one Linux ACL skip before native verification. The full PostgreSQL/Dapr application suite was not rerun.

Full actionlint including ShellCheck reports the same two pre-existing warnings at unchanged durable-runtime lines 124/146 (`SC2155`, `SC2034`) on baseline and correction. `actionlint -shellcheck= -` validates the complete YAML/expressions successfully. No production Python changed, so broad mypy/application suites were not repeated.

Evidence is retained under ignored `.local/pr112-cohort-infra/`: all three CI logs and metadata, verified retry artifact, package comparison, cold/warm/negative smoke logs, original local failure, complete successful cohort evidence/manifest/disposal receipt, native unit XML/log and actionlint baseline comparison. `evidence-sha256.json` indexes these files. The local controller and its workspace volume were disposed only after immutable container ID, owner label, volume name/creation time/mountpoint and mount membership checks; receipt retained. No old Docker images/containers were cleaned up.

## Review and proposed hosted verification

Independent reviewer `/root/targeted_review`: **no blocking findings**. The reviewer inspected the complete four-file scope, original/corrected workflow, smoke, local adapter and engineering evidence; independently parsed 129-unit XML, eight-journey and one-restart XML, two-browser report, successful disposed manifest and receipt. Confirmed unchanged security/isolation and Foundation requirements, fail-closed launch/ACL checks, supported dependency/cache approach, bounded timing and cost arithmetic. The reviewer explicitly retained the fresh-hosted-runner limitation and separate durable-runtime apt exposure. This is engineering review, not an externally posted GitHub approval; no messages/reviews were published.

No existing cohort-only latest-head dispatch validates the modified workflow and the required Foundation gate together. FAST excludes the cohort; rerunning an old attempt uses the old revision; INTEGRATION/FULL dispatch would duplicate the normal PR-triggered run. The least invasive legitimate path is **one non-force push to this existing PR**, allowing normal AUTO Foundation and Onboarding workflows once, without any dispatch or rerun. This necessarily repeats selected application checks in hosted CI; no local broad suite was run for this investigation.

Expected critical path is approximately 27–30 minutes; estimated aggregate billable Linux time is 38–40 rounded job-minutes (roughly 6 short-job minutes, 26 integration, 6–8 cohort). At [GitHub's published Linux x64 rate](https://docs.github.com/en/billing/reference/actions-runner-pricing) of USD 0.006/minute, expected compute is USD 0.228–0.240. Small retained artifacts/storage add approximately USD 0.004 based on the preceding run's footprint; actual metered billing can differ with included allowance and retention.

**Proposed owner expenditure ceiling: USD 0.45 for one latest-head PR cycle, no reruns.** Configured job budgets total 62 minutes (2+5+5+30+15+2 Foundation, 3 Onboarding); allowing one extra rounded minute per seven jobs gives 69 minutes, USD 0.414, leaving USD 0.036 for artifact storage/cancellation overhead. This is a conservative planning bound, not a GitHub hard billing cap. Monitor duration/spend and cancel if the approved exposure is threatened; cancellation remains a failed/incomplete verification, never acceptance. Previous budgets are consumed and are not reused as authorization.

After approval: review final diff, commit these four files, push once without force, record branch and CI merge SHAs, inspect actual selected checks and skip reasons, verify complete cohort artifact and Foundation result, preserve evidence and calculate rounded job/storage estimate. No automatic retries or merge. Until then no new hosted expenditure or publication occurs.

Remaining uncertainty: a fresh hosted Ubuntu 24.04 runner's actual prerequisite inventory, download throughput, cold application-image build speed and independent integration apt exposure require latest-head hosted evidence. Local success does not establish that the GitHub mirror is healthy or that Foundation is green.

Verdict: **READY FOR HOSTED VERIFICATION — OWNER APPROVAL REQUIRED**.

Owner authorization received after this review: one commit/non-force push to PR #112 and the normal latest-head Foundation/Onboarding cycle, maximum additional USD 0.45. No dispatches, reruns, paid model/search operations or merge. Hosted results will be preserved separately without a second push merely to update this report.
