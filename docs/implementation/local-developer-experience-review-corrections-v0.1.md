# Local developer experience v0.1: focused review corrections

23 October 2026. Branch: `feat/local-developer-experience-v0.1`.
Reviewed baseline: `5d5bb6f7a2b0a99ad5af8d2e3d514a5e41b77518`.
Corrected code: `29c472091ce511c66f4633420bb3bdd57fa4c189`; subsequent documentation-only commit records this
verification and pins the quickstart. Owner acceptance remains pending.

## Corrections

- All mutating launcher commands acquire the same exclusive OS lock before Docker
  inspection or mutable state reads. Windows uses `msvcrt.locking`, POSIX uses
  `fcntl.flock`, both nonblocking. Contention exits with a clear busy message.
  `ExitStack` retains the descriptor across prompts, Docker work, state writes,
  completion and failure reporting; normal/error/interrupt exits close it and
  process termination releases it through the OS. Private
  `local-dev-private/launcher/operation.lock` is never unlinked by reset; its
  directory remains private. Existing resource ownership checks remain unchanged.
- Live startup executes a preflight in the actual Compose runtime bind mounts as
  UID/GID 10001 before provisioning, migrations or application deployment. It reads
  configuration, opens the ledger and existing lock/pending siblings for writing,
  and exercises temporary sibling writes, atomic rename and removal. Sticky-parent
  replacement restrictions fail closed. Original financial file contents and
  permissions remain untouched. Failure gives a specific diagnostic and safe
  Linux preparation is in the quickstart. Financial authorization is unchanged.
- Synthetic IAM with live conversation financial binding is rejected before
  deployment with the v0.1 Platform-IAM compatibility explanation. Supported
  research-only selection and explicit Platform modes retain their existing gates.
- Premerge quickstart names the feature branch, exact available corrected code
  revision and local-clone requirement while commits remain unpushed. It explains
  the later `sj-integrated` ancestry check after merge.
- Synthetic Vite `/auth` and `/me` always follow the local API target, ignoring a
  stale Platform auth target. Explicit Platform mode preserves its existing target
  and `changeOrigin` behavior. An actual React/Vite/Chrome smoke runs at port 5174
  against the real `LocalLogin` adapter with an empty product fixture. It exercises
  both personas and synthetic -> Platform-target sentinel -> synthetic server restarts.
  The Platform sentinel is local; no shared Platform request or OTP is involved.

## Deterministic before/after evidence

The subprocess test holds reset at its confirmation prompt, then starts live `up`.
With the exact reviewed baseline source, `up` completes and records live selection,
then reset deletes the simulated storage: the corrected-exclusion assertion fails
(`0 != 1`). Docker and providers are stubbed; deletion affects only pytest state.
The same original deletion is retained as a passing negative-control test with
locking disabled. No second state read substitutes for mutual exclusion.

With corrected code, the competing command exits 1 before state/Docker reads.
The reverse ordering, interrupts and failed Docker/completion operations also pass.
A killed holder releases the OS lock; a subsequent acquisition succeeds. All eight
concurrency tests passed twice on Windows and in the Linux container suite.

Exact baseline reproduction (expected failure, no external calls): extract
`git show 5d5bb6f7a2b0a99ad5af8d2e3d514a5e41b77518:dev.py` to a private temporary
Python file, set `PIB_LAUNCHER_REPRO_SOURCE` to its absolute path, and run the
concurrency exclusion test below with `-x`. Unset that variable for corrected tests.

## Executed verification

Windows x64 host build 10.0.26300, Python 3.11.9; Docker Desktop Linux amd64 engine
28.3.2 and Compose 2.38.2-desktop.1. Node 24.15.0 and actual installed Chrome.

| Check | Result |
| --- | --- |
| Focused Windows launcher/concurrency/auth/secrets/credentials/rotation | 72 passed, 14 Linux-only skipped |
| Repeat deterministic concurrency suite on Windows | 8 passed |
| Disposable Linux-container launcher/concurrency/permissions/auth/secrets | 61 passed, no skips |
| Ruff check and format on launcher and changed Python fixtures/tests | PASS |
| Strict mypy on six existing affected bootstrap/composition modules | PASS |
| Focused App/local login/provider/credential Vitest | 35 passed |
| TypeScript and Vite build | PASS |
| Actual frontend port-5174 authentication/proxy Chrome smoke | PASS; both personas, both local-mode starts, zero synthetic Platform-sentinel calls |
| Fresh independent reviewer | PASS; no blocking or nonblocking findings |

Windows commands (repository root, existing test environment):

```powershell
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_developer_launcher.py tests/unit/test_developer_launcher_concurrency.py tests/unit/test_developer_launcher_permissions.py tests/unit/test_developer_auth.py tests/unit/test_developer_secrets.py tests/unit/test_provider_credentials.py tests/unit/test_credential_runtime_rotation.py -q
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_developer_launcher_concurrency.py -q
.venv-ci/Scripts/python.exe -m ruff check dev.py tests/unit/test_developer_launcher*.py tests/frontend_auth_server.py
.venv-ci/Scripts/python.exe -m ruff format --check dev.py tests/unit/test_developer_launcher*.py tests/frontend_auth_server.py
.venv-ci/Scripts/python.exe -m mypy src/pib/bootstrap/developer_auth.py src/pib/bootstrap/developer_runtime.py src/pib/bootstrap/developer_secrets.py src/pib/bootstrap/runtime_server.py src/pib/bootstrap/durable_runtime.py src/pib/bootstrap/research.py
```

From `web`, with existing Node dependencies and Chrome:

```powershell
$env:PIB_SMOKE_PYTHON = (Resolve-Path ../.venv-ci/Scripts/python.exe).Path
npm.cmd run test:local-auth-proxy
npm.cmd run build
npm.cmd test -- --run src/App.test.tsx src/LocalLogin.test.tsx src/ProviderAdmin.test.tsx src/ProviderCredential.test.tsx
```

Linux command (repository root; existing disposable-test runtime image, no owner
volumes or networks selected; pytest dependencies installed only in container tmpfs):

```powershell
docker run --rm --user 0:0 --mount "type=bind,source=$((Get-Location).Path),target=/workspace,readonly" --tmpfs /tmp --workdir /workspace --env PYTHONPATH=/workspace:/workspace/src:/tmp/testdeps --entrypoint sh pib-dev-826a8063a4b3-runtime:local -c 'python -m pip install --require-hashes -r requirements-test.lock --target /tmp/testdeps --quiet && python -m pytest tests/unit/test_developer_launcher.py tests/unit/test_developer_launcher_concurrency.py tests/unit/test_developer_launcher_permissions.py tests/unit/test_developer_auth.py tests/unit/test_developer_secrets.py -q -p no:cacheprovider'
```

The fresh independent reviewer inspected current locking, ownership, accounting,
compatibility and proxy code/tests; independently ran 39 Windows focused tests
(7 Linux-only skips) and the actual Chrome proxy smoke. Its verdict is PASS with
no findings. Its independent platform coverage excludes Docker/native Linux/macOS.

Initial verification exposed fixture problems, now corrected: the browser fixture
had no capability endpoint (the smoke now checks authentication itself); Linux
spawn needed a retained reference to its competitor barrier, and the missing-Docker
unit needed temporary installation state instead of the read-only checkout.
After those corrections and the sticky-directory case, final reruns above passed.
The staged diff whitespace check also caught CRLF in new files; normalized to LF
before the final code revision. No functional test failures remain unresolved.

## Limits and retained boundaries

No native Linux or macOS host acceptance, Apple Silicon/ARM, network filesystem,
new-machine corrected-revision clone, full-repository suite, real Platform OTP/IAM,
paid providers, live financial binding acceptance or semantic-quality study was run.
Linux evidence is execution in a container on Windows, including exact permission
probe execution as UID/GID 10001 on disposable Linux files; it is not native Linux
Docker bind-mount/SELinux/user-namespace acceptance. No corrected full-stack
PostgreSQL/Dapr deployment/reset or no-cache rebuild was repeated. The prior
baseline full-stack/fresh-clone evidence remains historical, not new acceptance.
Proxy smoke uses real frontend/auth and fixture product data, not database workflows.
The explicit Platform target was exercised against a local sentinel only.

USD 0 provider spend; no provider/model calls, charged operations or new unresolved
charged exposure. No hosted CI, AWS/IAM change, push, PR, merge or owner DEV
operation. No migrations, canonical semantics, Agent boundaries or financial
restrictions changed. The unrelated Microsoft Atlas integrity working-tree edit
is retained and excluded from commits.

The policy-blocked optional recursive deletion of
`C:\Users\ADMIN\repositories\pib-dx-fresh-smoke-20261023` was not retried.
That historical temporary checkout remains for separate safe cleanup; see the
[original engineering record](local-developer-experience-v0.1.md).

## Exact safe owner acceptance procedure

Use a new, absent directory for the clone below. Do not run these operations in the
owner's existing checkout or adopt `pii-local-dev`. Ensure ports 5174/8124 are free;
if occupied, stop and identify the process yourself without stopping owner DEV.
The premerge branch is local only. With the final documentation commit available,
you can check out that final reported SHA instead; it contains the same code.

```powershell
git clone --no-local --branch feat/local-developer-experience-v0.1 C:/Users/ADMIN/repositories/personalized-information-brief C:/Users/ADMIN/repositories/pib-dx-owner-acceptance-20261023
Set-Location C:/Users/ADMIN/repositories/pib-dx-owner-acceptance-20261023
git checkout 29c472091ce511c66f4633420bb3bdd57fa4c189
python dev.py up
```

If Docker pools are exhausted, use `up --subnet <reviewed-unused-private-/27>` on
this new installation only after checking local/VPN/Docker routes. No existing
networks should be removed. Default synthetic/simulated mode needs no AWS,
credentials, financial files or paid approval.

1. Open http://127.0.0.1:5174; sign in as Local Admin, save an informational provider
   setting with providers disabled, sign out and sign in as Local User. Verify User
   lacks provider administration and simulated execution is clearly unavailable.
2. Run `python dev.py up --build` in this acceptance checkout; verify the saved
   setting persists. `python dev.py status` must identify this checkout's own
   `pib-dev-<path-hash>` project and synthetic/simulated modes.
3. Run `python dev.py reset-data` and leave its exact confirmation prompt pending.
   In another terminal in the same acceptance checkout, run `python dev.py up
   --build`; it must exit 1 with "Installation is busy" before doing Docker work.
   Press Ctrl+C in the first terminal. Verify status/data remain available and a
   subsequent `up` succeeds. Do not select live mode to exercise this check.
4. If disposing of this acceptance installation, run `python dev.py down`, then
   `python dev.py reset-data`. Inspect the four printed volumes and confirm only
   the acceptance clone's exact `RESET pib-dev-<path-hash>` text. Retain the private
   launcher directory/lock file. Do not recursively delete either this checkout or
   the historical policy-blocked checkout as part of acceptance.
5. Record the tested SHA, platform, outcome and any limitations. This procedure
   grants no live-provider, IAM, owner-data reset, push or merge authority.

**READY FOR OWNER ACCEPTANCE**: Major resolved, independent review passed;
owner acceptance itself is not claimed.
