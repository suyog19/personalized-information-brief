# Local PIB development

Install **Git, Python 3.11 and Docker with Compose v2** (Linux containers).
On macOS/Windows, start Docker Desktop and enable file sharing for the checkout.
Containers use the existing Linux amd64 lock/images; Apple Silicon uses Docker
Desktop's amd64 emulation. Native ARM containers have not been validated.
The first build downloads dependencies/images; allow a few minutes. Host Node/npm,
PIB Python packages, AWS and provider keys are unnecessary for default startup.

```sh
git clone --no-local --branch feat/local-developer-experience-v0.1 /path/to/reviewed/local/repository pib-local
cd pib-local
git switch feat/local-developer-experience-v0.1
git checkout 29c472091ce511c66f4633420bb3bdd57fa4c189
python dev.py up
```

Premerge owner acceptance uses the feature branch and the exact local correction
revision above. The reviewed baseline was
`5d5bb6f7a2b0a99ad5af8d2e3d514a5e41b77518`; it has the reset race and is not the
acceptance target. Corrections are local only until separately authorized publication;
a remote clone cannot fetch an unpushed commit. Substitute the reviewed local
repository path in the premerge clone command above. After authorized publication,
the GitHub URL can replace that path. After merge, clone that URL with
`--branch sj-integrated`, omit the feature-branch switch and pinned checkout, and
verify that integration
contains the correction revision with `git merge-base --is-ancestor 29c472091ce511c66f4633420bb3bdd57fa4c189 HEAD`.

Use `python3` if that is your Python 3.11 command on macOS/Linux.
Open **http://127.0.0.1:5174**. API health is
**http://127.0.0.1:8124/healthz**. These ports bind only to loopback.
Choose **Sign in**, then **Local Admin** or **Local User**. No email/OTP is used.
Admin includes USER capabilities and provider administration; User cannot access
Admin APIs. Sessions expire after an hour and are revoked by backend restart;
sign in again after refreshing the browser. Persona identities persist.

This is a clearly labelled simulation. Provider configuration and encrypted
credential management are usable. Model-backed intent formation, research,
personalization and knowledge learning are unavailable in simulated mode;
the UI says so and disables creating an intent. No successful research/evidence
is fabricated. Existing specialized test fixtures remain test-only.

## Daily commands

| Command | Effect |
| --- | --- |
| `python dev.py up` | Reuse images; build only missing images; apply migrations and wait for health |
| `python dev.py up --build` | Cached build, then deploy |
| `python dev.py up --clean-build` | Build without cache, then deploy; keep all data/keys |
| `python dev.py down` | Stop/remove containers and network; keep data |
| `python dev.py status` | Health, selected modes and URLs |
| `python dev.py logs` | Follow logs; Ctrl+C stops viewing |
| `python dev.py reset-data` | List owned volumes and require exact destructive confirmation |

Mutating commands (`up`, both build variants, `down`, `reset-data`) take an
exclusive installation lock before reading mutable state and retain it through
prompts, Docker work and failure reporting. A competing command fails with
"Installation is busy"; retry after the holder exits. Never delete
`local-dev-private/launcher/operation.lock` or its directory, including after reset.
The OS releases the lock on process exit; file existence does not mean it is held.
Use a local filesystem with working OS locks; network-share installations are unvalidated.

Frontend `web/src` and Vite configuration changes reload from the checkout.
Backend/dependency changes require `up --build`; host dependencies are unnecessary.
Run frontend checks inside the web container with `docker exec <web-container>
npm run build`; status shows the container name. For the ordinary OTP regression
tests, clear the local-mode Vite flags in that test process.

## Optional Platform IAM and live execution

The two options select separate modes. `up --platform-iam` keeps providers
simulated, uses the existing Platform DEV `/auth` and `/me` proxies and preserves
the actual OTP/authentication/authorization adapters. Export your own authorized
DEV workload session's `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`,
`AWS_SESSION_TOKEN` and `PIB_AWS_CREDENTIAL_EXPIRATION` before starting it.
Obtain these through the existing [Platform DEV setup](../onboarding/developer-setup.md).
The launcher never copies SSO caches, credentials files or another developer's session.
Stopping/status/logs do not require an unexpired AWS session.

Live mode requires explicit existing governed files on **every** `up`:

```sh
python dev.py up --platform-iam --live-providers --research-config /path/to/research.json --ledger /path/to/ledger.json
```

The research programme must already be installed
through existing authorized operator procedures in this installation's database.
Optionally add `--financial-binding /path/to/binding.json` for the existing
conversation composition, which also requires its existing knowledge/restore
readiness and exact matching research programme. Source rights, discovery
approvals, tariffs, programme reserves and persistent
accounting still apply. Combining a conversation binding with research retains
the existing restriction to zero paid discovery. No programme, allowance, provider
enablement, credential or budget is created by this launcher.

Use Admin to configure providers/credentials. A saved provider budget is
informational, **not spending authority**. Financial binding, pricing, model,
capacity, rights and ledger checks remain mandatory. The ledger's containing
directory is mounted writable for its existing locks/atomic accounting writes;
use a dedicated private directory. No approved files are inferred from old settings
or inherited environment variables. Default `up` always selects simulated providers.

v0.1 rejects synthetic IAM combined with `--live-providers --financial-binding FILE
--ledger FILE` before deploying: the existing conversation/knowledge composition
requires `--platform-iam`. Research-only live configuration can still be selected
independently of IAM, but real dispatch
remains denied under synthetic identity: repository policy requires actual Platform
DEV IAM for real execution. No paid calls are part of launcher validation.

### Linux financial-file preparation

The application runs as **UID/GID 10001**. Before approved live startup, use a
dedicated private accounting directory, owned by your developer account, with
GID 10001 (or a narrowly scoped ACL for UID 10001). Grant 10001 search/read access
to the mounted configuration files, read/write access to the existing ledger and
any `.dispatch.lock` / `.pending` siblings, and read/write/search access to the
accounting directory. For a dedicated directory you own, one group-based example
is `chgrp 10001 /private/accounting` and `chmod 2770 /private/accounting`, with
`chgrp 10001` plus `chmod 660` on its existing ledger/lock/pending files.
Configuration files can use group 10001 with `chmod 640`. Apply these only to the
explicit files/directory after reviewing their contents; do not recursively change
private developer trees or grant world access. Account for Docker file sharing,
user namespace mappings and SELinux policy on the actual machine.

On each live `up`, after image availability and before provisioning, migrations or
application deployment, the launcher runs a container preflight as 10001:10001.
It reads the mounted configuration, opens the existing ledger/siblings for writing,
and creates, writes, renames and removes temporary siblings in the mounted directory.
It preserves governed file contents. Failure stops startup with an actionable
permission diagnostic; the launcher never changes those files' permissions.
Existing programme/financial authority checks still apply after this filesystem check.

## Data and recovery

The checkout has its own `pib-dev-<path-hash>` project, image tags and labelled volumes:
PostgreSQL, Dapr scheduler, encrypted provider data and a separate matching key.
It reuses the existing Compose services/migrations. It never adopts or renames
`pii-local-dev` or other existing DEV resources.

Keep **`local-dev-private/launcher` and all four volumes together**. The private
directory contains installation identity, database password and generated Compose
settings; never commit/share it. Moving the checkout is a recovery operation,
not a way to adopt old volumes. Synthetic and Platform principals retain separate
owner identities; changing IAM mode does not migrate ownership.

Only a new empty installation is provisioned. The existing provisioning routine
generates a random key inside the container, with UID/GID 10001 and Linux 0700/0600
permissions. Every startup verifies the matching store and all supported records
before migrations/application readiness. Missing, corrupt, mismatched or partially
provisioned storage stops startup. There is no replacement key or env fallback.
Preserve the entire boundary for inspection/recovery. Never delete a ledger or roll
back migrations to repair startup.

`reset-data` permanently deletes only the listed launcher-owned disposable volumes,
including evidence/accounting and the coupled encrypted store/key. It refuses
unknown labels, foreign containers and partial resource sets. External governed
files/ledgers remain untouched. Interrupted deletion fails closed; do not recreate
individual volumes or keys.
Once live-provider configuration has been selected, automatic reset is disabled
for that installation, including after switching back to simulation. Preserve
real evidence/accounting and obtain separate owner/security-reviewed recovery.

## Troubleshooting

- **Docker unavailable:** start its Linux engine; check `docker info` and `docker compose version`.
- **Port busy:** stop the conflicting service yourself; the launcher never stops unknown containers.
- **Docker address pools exhausted:** for a new installation, use an unused private
  subnet, e.g. `python dev.py up --subnet 10.254.240.0/27`. Check local/VPN routes
  first. Docker rejects overlaps with its existing networks. The choice persists.
- **Unhealthy/migration failure:** inspect `logs`, including `migrate`; fix the cause,
  then rerun `up`. Keep PostgreSQL, workflow state and financial history.
- **Interrupted initial provisioning:** preserve both volumes. If the entire
  installation is explicitly disposable, `reset-data` resets the complete owned
  boundary after confirmation; otherwise seek owner-assisted recovery.
- **OTP/Platform failure:** refresh your own authorized DEV workload session and
  browser OTP. Default synthetic mode needs neither AWS nor OTP.
- **Secrets verification failure:** retain both volumes and private launcher state;
  there is no automatic repair. A clean image build does not repair storage.
