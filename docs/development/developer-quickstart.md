**Research instruction versions (18 November 2026):** New Research decisions use v0.16; explicit internal replay can select v0.15 without changing its inputs or schemas. Existing Runtime version-mismatch recovery refusals remain binding; updating code does not authorize a retained run or provider spend. [Integration details](../implementation/research-instructions-218-219.md).

**Teammate setup (Windows/macOS):** use the [standalone setup guide](teammate-demo-setup.md) for automatic checkout selection (`main` by default), Academic Demo Mode defaults, readiness checks and retained daily commands. The direct checkout launcher commands below remain supported.

## Academic Demo Mode

For the academic demonstration, use a **fresh checkout** with Python 3.11+ and Docker Desktop's Linux engine:

```sh
git clone https://github.com/suyog19/personalized-information-brief.git pib-demo
cd pib-demo
python dev.py up --demo
```

Open http://127.0.0.1:5174 and choose **Sign in**. Enter any syntactically valid email; no OTP/account registration. Case and surrounding whitespace are normalized. Every email has USER and ADMIN capabilities. The same email recovers the same installation-scoped history after re-login/restart; another email has separate ordinary history and knowledge. Email ownership is unverified: anyone with access can impersonate another email or change global Admin settings. Use only your own localhost installation and throwaway data. No public hosting or tunnels.

In **Administration → LLM Providers**, add your own OpenAI API key. Startup and credential storage make no provider calls. The initial complete demo programme is pinned to the repository's OpenAI `gpt-6-sol` model and tariff. Existing provider administration remains available; changing the active model/provider can make that immutable programme incompatible. No automatic programme replacement or allowance refill occurs.

Create a short request with a **direct public HTTPS original-source URL**. Clarify as requested, save the canonical request, open Research and start it. Discovery is disabled. Original-source inspection still checks source restrictions, DNS/SSRF, robots, redirects, provenance and retention. Independent review, brief composition and Fidelity must permit publication; a supplied URL does not guarantee a brief. Restricted/unsupported sources, insufficient evidence and denied outcomes remain visible. Avoid paid discovery and private URLs.

In **Knowledge**, explicitly enable learning and personalization (both initially OFF). Enable learning for an eligible conversation and disclose a permissible preference, such as “I prefer concise explanations.” Existing independent minimization/privacy and the Learning Agent decide what to retain. A later request can retrieve eligible advisory context; it does not override the user's current intent. Revocation/generation checks remain active.

Default internal allowance: **USD100 total model spend / 1000 calls**, Research **USD4/run**, one attempt, 90-day programme. This is PIB accounting, **not provider credit or an external billing cap**. Your provider account pays its own charges. Set `--demo-budget-usd 50` only on first initialization if desired (USD4 minimum). No manual approval command is needed inside the demo. Exhausted, uncertain or expired authority is never replenished automatically.

```sh
python dev.py up --demo --providers simulated  # no model dispatch; truthful unavailable state
python dev.py up --demo --providers live       # existing data and controls retained
python dev.py down                            # stop; keep all stores
python dev.py up --demo                       # verify retained authority and start
python dev.py up --demo --build               # rebuild after source changes
python dev.py knowledge-preflight             # unpaid wiring/restore check
```

Simulation is an unavailable provider, not fake successful research. It supports login and administration, not the AI journey. Browser refresh and backend restart require sign-in again; bearer sessions live in memory for one hour. Logout invalidates that bearer. Tabs hold independent memory-only sessions. Keep `local-dev-private/launcher` and **all six** named volumes together. Never transplant credentials/volumes, delete ledgers or authority files, or reinitialize a partially retained installation. Missing/partial/inconsistent authority fails clearly. Existing non-demo installations cannot be adopted; use a separate fresh directory. The normal persona/Platform procedures below are unchanged. [Approved design and exact bounds](../architecture/academic-demo-mode-v0.1.md).

**25 October 2026: World review authority handoff.** New research admissions give
synthesis and independent review the same application-allocated World identity pool.
Allocation is not evidence or publication permission; unauthorized IDs and independent
vetoes remain blocked. Date-only source timestamps require an explicit precision
qualification. [Diagnosis, verification and local deployment](../implementation/world-review-authority-v0.1.md).

**25 October 2026: discovery metadata recovery.** Optional metadata problems and
malformed individual search results are isolated so usable candidates can continue
through normal research. No charge replay or new live research is triggered.
[Scope, tests and local DEV deployment](../implementation/discovery-metadata-recovery-v0.1.md).

**25 October 2026: approved-qualification rendering.** The versioned composer handoff
includes selected findings with their reviewed applicable qualifications. Independent
fidelity and excluded-information publication vetoes remain mandatory.
[Scope, verification and local DEV readiness](../implementation/approved-qualification-rendering-v0.1.md).

**25 October 2026: bounded research correction v0.2.** New admissions can use one
retained-evidence correction with complete cited objections, fresh independent review
and explicit resource admission. Publication and financial safeguards remain mandatory.
[Implementation, verification and local deployment](../implementation/bounded-research-correction-v0.1.md).

# Local PIB development

Temporary [research diagnostic profile v0.1](research-e2e-diagnostic-v0.1.md) is an
explicit opt-in for an owner-approved new programme. It is not a launcher default
or spending authority. Owner-authorized deployment to the existing DEV installation
is complete; the owner will trigger the UI test. See the deployment record for the
active image, private configuration, SSO expiry and UI retry limitation. Ordinary
simulated startup is unchanged.

> Epic #117 local candidate: nine capability switches default OFF and use the existing
> Admin page. This feature branch has focused unpaid browser acceptance using
> isolated synthetic inputs. Public-source enforcement includes
> acquisition and durable-content fences. It has not been deployed to an existing
> owner installation. See [the continuation report](../implementation/epic117-remaining-admin-controls.md).


Install **Git, Python 3.11 and Docker with Compose v2** (Linux containers).
On macOS/Windows, start Docker Desktop and enable file sharing for the checkout.
Containers use the existing Linux amd64 lock/images; Apple Silicon uses Docker
Desktop's amd64 emulation. Native ARM containers have not been validated.
The first build downloads dependencies/images; allow a few minutes. Host Node/npm,
PIB Python packages, AWS and provider keys are unnecessary for default startup.

Use `main` as the authoritative development baseline for new team checkouts and
feature PRs. `sj-integrated` is historical. The capstone stabilization candidate
remains separate until its PR passes checks and receives owner merge approval.

```sh
git clone --branch main https://github.com/suyog19/personalized-information-brief.git pib-local
cd pib-local
python dev.py up
```

The historical premerge owner acceptance used
`feat/local-developer-experience-v0.1` and corrected revision
`29c472091ce511c66f4633420bb3bdd57fa4c189` from a local clone while publication
was pending. The earlier reviewed baseline
`5d5bb6f7a2b0a99ad5af8d2e3d514a5e41b77518` had the reset race and was not the
acceptance target. That [historical procedure and correction record](../implementation/local-developer-experience-review-corrections-v0.1.md)
remains preserved. After promotion, verify that `main` contains the correction with
`git merge-base --is-ancestor 29c472091ce511c66f4633420bb3bdd57fa4c189 HEAD`.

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
| `python dev.py restart-app` | Recreate the runtime using saved configuration; refresh Platform credentials when selected |
| `python dev.py status` | Health, selected modes and URLs |
| `python dev.py logs` | Follow logs; Ctrl+C stops viewing |
| `python dev.py reset-data` | List owned volumes and require exact destructive confirmation |

Mutating commands (`up`, both build variants, `down`, `reset-data`, `restart-app`,
`initialize-knowledge`, `invalidate-knowledge`) and `knowledge-preflight` take an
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

## Personalization setup (no paid calls)

After the first successful `up`, initialize this installation's **empty** knowledge
storage explicitly, then recreate the runtime and check the wiring:

```sh
python dev.py initialize-knowledge
python dev.py restart-app
python dev.py knowledge-preflight
```

`restart-app` retains the saved mode and live file mounts; Platform IAM needs
fresh own-account workload credentials in the launcher's environment. The restart
loads the new authority; ordinary `up` may reuse an unchanged running container.
Startup never initializes knowledge itself. Later `up` commands still need all
intended IAM/provider flags and explicit live funding/configuration arguments.

Initialization uses the existing operator-only empty-store routine against this
checkout's database and writes `local-dev-private/launcher/knowledge-authority/authority.json`.
The runtime mounts only that authority directory read-only at `/local-knowledge`.
It uses the existing model-backed privacy/minimization policy; no privacy rule,
user permission, IAM grant, financial allowance or prior knowledge is fabricated.
The operator refuses an existing authority, knowledge records or prior learning
runs. Preserve an interrupted or refused initialization for inspection; do not
delete its marker or database gate to retry.

`knowledge-preflight` checks privacy/sanitizer wiring and the matching restore
marker without constructing a live provider or calling a model. It does not prove
user IAM, consent, credential validity or funded execution. Users choose their own
learning and personalization settings in the application. Those settings need no
model calls and are available after initialization in simulated mode too; actual
learning and model-backed personalization remain unavailable in simulated mode.

Before **any** database/storage restore, run:

```sh
python dev.py invalidate-knowledge
```

This invalidates the independent marker for already-running knowledge operations.
Populated restores remain quarantined; initialization is not restore certification.
Keep this authority directory with the installation state and volumes. A permitted
complete disposable `reset-data` removes its known authority markers after deleting
the owned volumes; live-history reset restrictions still apply. These commands use
the saved Compose configuration and the same installation lock as `up`/reset.
For installations created with an older launcher, first run `python dev.py up --build`
with the same mode/configuration arguments. Plain `up` reuses existing image tags;
it does not copy updated Python code into them. The rebuild installs the new
knowledge diagnostic module and creates the installation-specific operator service.
It retains the database, encrypted credential/key volumes and installation identity.
For the default synthetic/simulated installation, the full upgrade sequence is:

```sh
python dev.py up --build
python dev.py initialize-knowledge
python dev.py restart-app
python dev.py knowledge-preflight
```

Initialize only previously empty knowledge storage. If this installation is already
initialized, retain its authority and skip initialization; use `up --build`,
`restart-app` and `knowledge-preflight`. Neither `restart-app` nor image reuse
rebuilds old code. For Platform/live modes, the `up --build` command must retain
the intended IAM/provider flags and all explicit governed file arguments.
Do not use `scripts/local-dev.ps1 initialize-knowledge`: it targets the
separate legacy `pii-local-dev` installation.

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
- **`role "pii_app" does not exist` on macOS:** older checkouts stored
  `infra/postgres/init.sh` without the executable bit, so first-time PostgreSQL
  initialization skipped it (`bad interpreter: Permission denied` in the postgres
  logs). Pull the corrected script, then repair the existing volume without deleting
  data: `docker exec <postgres-container> sh /docker-entrypoint-initdb.d/01-pii.sh`,
  and rerun `up`. Run the repair only when both `pii_app` and `pii_dapr` are absent.
- **Interrupted initial provisioning:** preserve both volumes. If the entire
  installation is explicitly disposable, `reset-data` resets the complete owned
  boundary after confirmation; otherwise seek owner-assisted recovery.
- **OTP/Platform failure:** refresh your own authorized DEV workload session and
  browser OTP. Default synthetic mode needs neither AWS nor OTP.
- **Secrets verification failure:** retain both volumes and private launcher state;
  there is no automatic repair. A clean image build does not repair storage.

## Standalone Research evaluation

For captured next-action and complete Research-result assessment, use the
[external evaluator](../../scripts/research_decision_evaluation/README.md). Its
default command is offline, imports no PIB application code, and needs no running
PIB/Docker stack. Use private artifacts outside Git; real judge calls require fresh
specific approval, dated pricing and a finite total cost ceiling.
Use repeatable `--case-key` selections with a new `--batch-id` for small approved
cohorts in the same campaign directory. Previously attempted cases cannot run
again; full campaign coverage, prior charges and unresolved exposure remain visible.
The utility applies operator-only output permissions; see its README for Windows
ACL, POSIX mode and existing-artifact compatibility details.

## Interrupted Intent Formation requests

Both product UIs show retained authorized user wording as draft input while a
request is being understood, repaired or interrupted. It is not an accepted Intent.
Automatic representation repair is limited to two rounds and the original
execution allowance. Refresh checks the same request; it does not admit a paid
retry. Follow the server-offered action: answer a question, reauthenticate, or
explicitly edit an eligible retained request through its existing ETag command.
An edit creates a linked new attempt; the previous outcome remains historical.
Unknown charges, cancellation, denied evidence and incompatible versions cannot
be bypassed by retrying. If the request stays interrupted, give the demo operator
the displayed reference. Preserve the installation's receipts and accounting.
See the [recovery scope and verification](../implementation/issue-237-intent-recovery.md).
