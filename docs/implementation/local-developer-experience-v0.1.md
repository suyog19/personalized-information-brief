**Focused review follow-up, 23 October 2026:** the baseline race, Linux accounting
permissions, compatibility, revision guidance and actual frontend proxy smoke are
addressed in the [correction record](local-developer-experience-review-corrections-v0.1.md).
That record supersedes this historical record's pending engineering-review statement;
owner acceptance remains pending.

# Local developer experience v0.1 — engineering record

23 October 2026. Base: `7c2476017ef3a3825a82e15541b3c6b0d8e8b11c`.
Branch: `feat/local-developer-experience-v0.1`. Local implementation only;
no push, PR, merge, CI dispatch, cloud change or paid provider execution.

## Result and commands

`python dev.py up` starts the existing PostgreSQL/migration/Dapr/application
services plus Dockerized Vite, without host PIB packages, Node, AWS or provider keys.
The launcher uses stdlib argparse/subprocess and an explicit generated Compose JSON
overlay over `compose.yaml` and `compose.credentials.yaml`. It creates a separate
checkout-owned installation, never adopts the owner's `pii-local-dev` deployment.
Image tags are also separate, so rebuilding does not replace the owner's images.

Commands: `up`, `up --build`, `up --clean-build`, `down`, `status`, `logs`,
`reset-data`. IAM and provider selections are independent flags:
`up --platform-iam`, `up --live-providers`. Live selection requires explicit governed
files each time; see the [developer guide](../development/developer-quickstart.md).
Browser: http://127.0.0.1:5174; API health: http://127.0.0.1:8124/healthz.

## Security and durable state

- Synthetic Admin/User use distinct stable user and tenant identities scoped to
  the installation. PlatformIAM always issues a null tenant, so identical user
  text cannot transfer synthetic ownership to a real principal. Ordinary repository
  owner checks remain in force; User receives the existing hidden-route 404 for Admin APIs.
- Tokens are server-issued random ephemeral sessions, held only in server/browser
  memory, expiring after one hour and revoked at backend restart/logout. There is
  no shared bearer token or OTP in local selection. Session count/body/time bounds,
  loopback Host checks and same-origin JSON login constrain the local ingress.
- Explicit allowlisted authorization actions default to denial. Only the dedicated
  DEV entrypoint selects synthetic IAM. Normal shared/production startup rejects
  developer-mode environment settings, including direct production composition.
- Simulated model calls fail before dispatch with explicit execution evidence.
  Research composition is absent. No inherited provider key, financial path,
  research configuration or AWS session enters default composition. The normal
  Docker bridge supports loopback port publishing; this is composition-based
  provider isolation, not a claim of a network firewall or packet-capture audit.
- Live mode preserves existing provider enablement, model, credential, rights,
  tariff, pricing, capacity and financial/accounting gates. It neither creates nor
  refills an allowance. Actual dispatch under synthetic IAM is denied under the
  repository's real-Platform-DEV-IAM rule. Switching modes stops the previous app
  and frontend before builds/validation, avoiding a stale live worker on failure.
- PostgreSQL migration history, Dapr PostgreSQL/workflow and scheduler state are
  preserved. Existing migration completion/health dependencies remain authoritative.
  No migration or frozen corpus was changed.
- Initial empty, labelled data/key volumes use `provision_secrets.py` as UID 0 to
  generate random key material **inside the container**, owned by UID/GID 10001
  with existing Linux 0700/0600 requirements. Key bytes are never printed/exported.
  Subsequent startup verifies matching encrypted identity and supported records,
  without provisioning. Verification also runs in the container entrypoint, covering
  Docker-managed restarts. Clean builds do not touch either volume.
- Missing, partial, corrupt, mismatched or interrupted provisioning fails closed.
  Reset lists all four owned disposable volumes and requires the exact confirmation.
  It rejects foreign labels/containers/networks and partial resource sets; it marks
  interrupted deletion so startup cannot recreate a partial recovery boundary.
  External governed ledgers are not reset. No broad prune, backward migration or
  ledger deletion repairs startup.
  A persistent live-selection fence disables reset after any live configuration,
  even after returning to simulation; such storage requires separate reviewed recovery.

## Executed validation

Windows host: Python 3.11.9 focused checks; stdlib launcher also exercised with
Python 3.14.4. Docker Linux engine 28.3.2, Compose 2.38.2-desktop.1.

| Check | Result |
| --- | --- |
| Ruff check/format on changed Python and test files | PASS |
| Strict mypy on six affected bootstrap modules | PASS |
| Windows focused launcher/auth/provider/rotation tests | 56 PASS |
| Linux container encryption/bootstrap/launcher/auth tests | 70 PASS, no skips |
| Focused Vitest App/local login/provider/credential tests | 35 PASS |
| TypeScript and Vite build in web container | PASS |
| Opt-in isolated PostgreSQL/Dapr/API owner-isolation smoke | PASS |
| Real Chrome Admin/User login and UI accessibility | PASS |
| Saved provider setting across cached rebuild and full down/up | PASS |
| Frontend source hot reload without browser refresh | PASS; temporary marker restored |
| Same-machine clean Git clone, stdlib-only Python 3.11 startup | PASS; explicit unused subnet |

Focused Windows command:

```powershell
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_developer_launcher.py tests/unit/test_developer_auth.py tests/unit/test_provider_credentials.py tests/unit/test_credential_runtime_rotation.py -q
```

Linux tests ran in disposable containers from the runtime image with the repository
mounted read-only, existing hash-locked `requirements-test.lock`, and
`PYTHONPATH=/workspace/src`. Selected files were `test_encrypted_secret_store.py`,
`test_bootstrap_credentials.py`, `test_developer_secrets.py`,
`test_developer_launcher.py`, `test_developer_auth.py`. New recovery tests cover
wrong/missing/short keys, corrupt identity/record and unsafe permissions, including
refusal before the server starts. The existing Linux-only suites were not counted
as passes when skipped on Windows; they were actually executed in Linux.

Frontend commands ran inside the isolated web container:

```sh
npm run build
# Set these only for the ordinary OTP regression test process:
VITE_PIB_LOCAL_AUTH=0 VITE_PIB_SIMULATED=0 npm test -- --run src/App.test.tsx src/LocalLogin.test.tsx src/ProviderAdmin.test.tsx src/ProviderCredential.test.tsx
```

API smoke: set `PIB_LOCAL_DEVELOPER_SMOKE=1`, then run
`python -m pytest tests/integration/test_developer_stack.py -q`.
The test verifies launcher ownership and synthetic modes before any mutation;
it uses port 8124, never owner DEV port 8123. Admin's item is unavailable to User;
the unavailable model ends in an honest error, never a saved intent. Database
inspection confirmed before-dispatch failure, USD0.00 recorded model usage and zero
research budget operations. No paid call or unknown charged exposure was introduced.

Manual browser stack: `pib-dev-466bc66d8ba8`, with an explicitly chosen unused
`10.254.240.0/27` subnet. Docker's existing default pools were exhausted; no owner
network was removed. An initial read-only provisioning mount error was corrected
using a separate root-only provisioning service. Only the new empty, explicitly
labelled disposable installation was reset during that diagnosis. The owner stack
remained healthy with its original running containers and volumes.

Admin saved an informational OpenAI budget marker of 11 with all providers
disabled, model unselected and credentials absent; it survived rebuild and full
stop/start. User had no provider-management navigation; API denial was verified.
The marker is simulated test state, not spending authority or financial acceptance.

A clean local Git clone was checked at implementation commits
`de874be3d815fde1b6fc0d38631f6d2234caafed` and final code revision
`0fc5990b0815738929d6a074a5b3ed72d05ae26d`, starting with
`py -3.11 dev.py up --subnet 10.254.241.0/27`. No virtualenv, host PIB dependencies,
host Node/npm install, private configuration, credentials or volumes were copied.
Missing checkout-specific images built automatically using Docker's existing cache;
new labelled volumes and a new encrypted store/key were provisioned. Stdlib-only
HTTP probes verified migration health, frontend access, both logins and User's
Admin-API denial. Project `pib-dev-826a8063a4b3` was then reset through the exact
launcher confirmation, exercising a complete populated disposable reset. This is
same-machine fresh-clone evidence, not an independent machine/platform result.
The original engineering test installation was stopped with its data/key retained.
The temporary checkout directory remains at
`C:\Users\ADMIN\repositories\pib-dx-fresh-smoke-20261023`: automatic approval review
blocked its optional recursive filesystem cleanup with "blocked by policy" and no
further reason. Docker containers/network and all four disposable volumes were
already removed successfully through the launcher. No deletion workaround was used.

## Coverage limits and remaining review

No real Platform OTP/workload session, paid model/search, hosted CI, full repository
suite or independent semantic-quality evaluation was run. Existing OTP regression
tests and mode/proxy/dispatch guards passed; this does not establish live readiness.
The no-cache branch was control-path tested; the real rebuild smoke used cache.
macOS and native Linux host startup were reviewed at source/command level, not
executed. Linux containers were executed on Docker Desktop. Containers explicitly
use linux/amd64 to retain existing wheel/image locks; Apple Silicon emulation and
native ARM execution have not been physically validated. An independent new-machine
clone has not been validated. Independent cross-boundary review and owner acceptance
remain pending; no publication is authorized.

Model-backed intent/research/knowledge flows are deliberately unavailable in
simulation. Existing semantic fixtures depend on test-specific worlds/composition;
they were not imported into application startup or turned into purported evidence.
Live conversation/personalization retains existing programme, privacy and restore
readiness requirements, with no automatic certification or setup bypass.

## Changed files

- Launcher: `dev.py`.
- Bootstrap: `developer_auth.py`, `developer_runtime.py`, `developer_secrets.py`,
  `runtime_server.py`, `durable_runtime.py`, `research.py` under `src/pib/bootstrap`.
- Web: `Dockerfile`, `.dockerignore`, `vite.config.ts`, `src/App.tsx`,
  `src/LocalLogin.test.tsx`, `src/vite-env.d.ts` under `web`.
- Tests: `tests/unit/test_developer_launcher.py`, `test_developer_auth.py`,
  `test_developer_secrets.py`; `tests/integration/test_developer_stack.py`.
- Documentation: `README.md`, `docs/development/developer-quickstart.md`,
  `docs/development/local-docker-dev.md`, `provider-administration-local-dev.md`,
  `docs/onboarding/developer-setup.md`, `docs/architecture/current-working-system.md`,
  `docs/status/current-project-status.md`, and this record.

The unrelated `research-poc/search-provider-atlas/microsoft/integrity.json`
working-tree change is preserved and excluded from the implementation commit.

**READY FOR OWNER LOCAL ACCEPTANCE**
