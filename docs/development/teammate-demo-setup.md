In the Academic Demo, open **Administration → Providers** and save an enabled OpenAI model, such as `gpt-6.2-sol`. New intent and research runs use the saved selection within the existing tariff ceilings. Each admitted run keeps its model, so switch between runs. The original expiry and allowance apply after the switch. [Model selection contract](../contracts/llm-provider-selection-v0.1.md#academic-demo-model-selection-v01).

In the Academic Demo, use **My knowledge** for learning and knowledge-use settings and to review, add, correct or remove knowledge. On saved requests, use **Request & settings → Edit intent**. [PIB application setup and user flows](../../pib-app/README.md#personalization-knowledge-and-intent-edits)

Open **Administration → Capabilities** to enable **Continue after review rejection** for new localhost demo research runs. The setting starts off. The run uses the correction and re-review paths allowed by its admitted profile. The demo shows a review report after the run, including any standing veto and checks the run never reached. Use Run analysis for reviewer details when your account has Research Workbench access.

The **Brief** tab can show the final Fidelity-rejected composition as a **Withheld draft** beside the review report. When source-display or privacy checks block the draft, the review report remains available.

**18 November 2026 writing attribution:** New qualified Attention-selected admissions pin selected-writing v0.1 / Composer v0.16 / Fidelity v0.13. Attention OFF keeps reader v0.3 / Composer v0.15 / Fidelity v0.16. Read `writing_profile` and prompt/Fidelity versions in the composition events to identify the effective route. Retained admissions keep their original versions; setup settings and provider authorization are unchanged. This implementation does not deploy to an existing demo. [Routing and limits](../implementation/issue-223-selected-writing.md).

**16 November 2026 local reader-policy candidate:** This source branch defaults new eligible composition admissions to reader v0.2; retained runs keep their admitted versions. Review in a separate developer checkout on `fix/fidelity-optional-qualification-mappings`; do not repoint a managed installation or run paid verification under this engineering authorization. No setup defaults, credentials, funding or provider permissions change. [Version and verification notes](../implementation/fidelity-optional-qualification-mappings-2026-11-16.md).

**#194 complete-baseline follow-up:** fresh setup now automatically prepares the licensed eighteen-source Snapshot Library and source access through the existing initializer. To review before merge, use a new directory with `--branch feat/issue-194-complete-t0` and unused ports; after merge, ordinary main setup receives the same default. Run `scripts/demo_users.py seed` and `verify` from that new installation's source checkout for the ten reviewed users. No source-policy commands or topic/T0 controls are needed. Existing installations are not upgraded. [Exact setup commands, provenance and acceptance](../implementation/issue-194-t0-complete.md).

# Teammate demo setup

For the separately reviewed #189 engineering candidate, use a dedicated developer
checkout and explicit `dev.py up --demo --providers simulated
--demo-snapshot-library t0-rebench-engineering-v1`. Never change a managed/retained
installation's bundle. Ordinary Live/Snapshot mode switching remains in the Research
selector without restart or Admin edits. Active-release selection is a distinct
idle operator action; [procedure and failure handling](../implementation/issue-189-dual-release-engineering-2026-11-16.md).

**Historical #194 partial-baseline setup (superseded for fresh defaults by the completion above):** in a separate new developer checkout/installation, `python dev.py up --demo --demo-snapshot-library t0-v1` selects the reviewed 11-record eligible subset and automatically prepares only its pinned permissions. This flag is not a managed-install upgrade command. At that earlier revision default setup remained Cedar; never run this to change an existing installation. The normal Research source selector and workflow are unchanged. All six cricket records and one AI record remain BLOCKED. [Status and reproducible commands](../implementation/issue-194-t0-ingestion.md).

**Optional reviewed synthetic users (#193, draft #192):** after normal setup, open
this installation's `source/` checkout and run `python scripts/demo_users.py seed`,
then `python scripts/demo_users.py verify` (Windows: `py -3.11`; macOS:
`python3.11`). All ten users seed without login, provider calls, manual source-policy
operations or restart. [Profiles, offline inspection, safe reset and controls](demo-users.md).


**Epic #187 feature-branch candidate:** clean Academic Demo startup automatically
prepares the bundled synthetic Snapshot Library and its narrow local source rights.
On Research, choose Live Internet (default) or Snapshot Library, enter an ordinary
need and use Research now / Research again. No topic/release/round control, policy
loading, manual grant activation, configuration edit or restart is required between
runs or users. The Cedar runtime sources are explicitly fictional. Live discovery
retains its actual configuration (initially disabled); it is not enabled by the
selector. Model simulation still reports unavailable AI rather than invented briefs.
Use your own funded key only for separately authorized real model execution.
Retained earlier installations are not silently upgraded. [Verification and remaining
acceptance](../implementation/epic-187-snapshot-pilot-v0.1.md).

The standalone `pib-local.py` command prepares and starts the existing Academic
Demo Mode on Windows, macOS and Linux. Fresh setup selects **main** unless
`--branch` is supplied. It creates its own checkout and delegates policy, funding,
knowledge and source-authority initialization to the existing demo launcher.

## Install once

| Prerequisite | Windows | macOS |
| --- | --- | --- |
| Git | Install Git and enable terminal/PATH access | Install Git; Apple's command line tools can supply it |
| Python | Install Python 3.11 with its launcher/PATH option | Install Python 3.11; use `python3.11` below |
| Docker | Install/start Docker Desktop, enable its virtualization backend and select Linux containers | Install/start Docker Desktop and allow file sharing for the installation directory |
| Compose | Compose v2 supplied by Docker Desktop | Compose v2 supplied by Docker Desktop |

Use your own GitHub access if the repository requires authentication. Internet
access is needed for Git, image and dependency downloads. Use a local filesystem,
not a network share, cloud-synchronized directory, symlink or junction. Containers
use the existing pinned Linux amd64 images and Python 3.11 runtime. Apple Silicon
requires Docker Desktop's amd64 emulation; native ARM images are not provided.

No host Node/npm, PostgreSQL, Dapr, application Python packages, AWS tools or
Platform account is needed. Installation does not install system prerequisites,
change Docker permissions or alter global Git settings.

Download **pib-local.py** from this repository's `main` branch into a convenient
folder. Once this change is merged, a public-repository download is:

Windows PowerShell:

```powershell
Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/suyog19/personalized-information-brief/refs/heads/main/pib-local.py' -OutFile pib-local.py
py -3.11 .\pib-local.py setup
```

macOS Terminal:

```sh
curl --fail --location 'https://raw.githubusercontent.com/suyog19/personalized-information-brief/refs/heads/main/pib-local.py' --output pib-local.py
python3.11 ./pib-local.py setup
```

For private access, download the file through your own authenticated GitHub
session, or run the script from an existing authorized checkout. Do not copy
another person's credentials. The script always creates/uses the selected managed
installation; it does not change the checkout from which it was invoked.

## First run

The current local capacity profile gives Attention/planning 240,000 input bytes.
Existing installations retain their recorded profile during ordinary startup and
`update`. The stopped/idle `demo-setup --upgrade-limits` procedure remains available
for the earlier planning-only amendment.
[Profiles and amendment safeguards](../implementation/demo-attention-capacity-2026-11-18.md).

### Research correction

Fresh Academic Demo installations save `academic-demo-correction-v0.1`. It
enables the existing privacy-screened retained-evidence correction for eligible new
Research runs, with USD 12, 5 million cumulative tokens, 60 model calls and 50 steps
per run. The configured installation-wide shared allowance still applies.

For a retained installation, update and start it on a revision that supports this
profile. Run the following command with the same `--directory` as setup. Developer
checkouts use `dev.py enable-research-correction`.

```powershell
py -3.11 .\pib-local.py enable-research-correction
```

```sh
python3.11 ./pib-local.py enable-research-correction
```

The operator command stops serving and checks that work and accounting have
settled. It archives the preceding settings, Research configuration and
readiness receipt, then resumes serving on the saved profile. Restart and
redeployment reuse those records and the matching volumes. Completed runs keep
their original limits and review history. An interrupted amendment blocks
startup for operator inspection. [Correction contract](../contracts/research-correction-privacy-v0.1.md#academic-demo-profile).

The default installation directory is `~/pib-demo` (`%USERPROFILE%\pib-demo`
on Windows), with its managed checkout under `source/`. The command:

1. Checks Python 3.11, Git, Docker's Linux engine and Compose v2.
2. Fetches the explicit remote branch and records its exact commit; default is main.
3. Checks installation ownership and loopback ports before creating application resources.
4. Builds the existing application and starts PostgreSQL/Dapr using owned resources.
5. Applies migrations and the existing one-time academic demo initializer.
6. Verifies HTTP health, knowledge authority and encrypted credential metadata.
7. Opens `http://127.0.0.1:5174` and prints the source revision and next action.

Sign in with an email. In **Administration → LLM Providers**, store your own funded
OpenAI key. The initial programme uses `gpt-6-sol` and the repository tariff.
There is no OTP. Email ownership is unverified and every email has Admin access:
use only localhost and throwaway data. Do not expose this installation via a tunnel.
The [Cloud Dev environment](../deployment/pib-dev-academic-cloud-demo.md)
uses a dedicated operator-managed `pib-dev` installation and its own rollout approval.

Setup and key storage make no provider calls. A missing key does not prevent
installation; the readiness summary explicitly says it is required. A stored key
has **unverified validity/credit** until you explicitly use a funded capability.
Internal USD100/1000-call accounting is not external provider credit or an account
billing cap. No automatic paid verification is performed.

All [academic defaults](../architecture/academic-demo-mode-v0.1.md) are installed
once: finite shared allowance, immutable programme/90-day lifetime, the approved
capacity profile, source-policy enrollment/witness, public source operations,
brief composition and personalized Research. Exa metadata discovery is enabled for fresh installations with shared accounting; learning
and personalization consent stay OFF until the owner enables them. Recurring,
world, Attention and feedback switches retain their demo defaults. Privacy,
source restrictions, independent review, publication and accounting remain enforced.

For a real journey, use a direct public HTTPS original-source URL, clarify and
save your request, then explicitly start Research. A URL does not guarantee a
publishable brief. Provider/model availability and source rights remain real constraints.

**Research now** starts a manual investigation. For a recurring request, the
**Monitoring** view reports the schedule and its next investigation. Monitoring
supports 15-minute elapsed intervals on new Academic Demo schedule versions.
With recurring monitoring enabled, save a recurring request with an explicit
cadence, timezone and start condition. To see the first automatic investigation
promptly, ask to start as soon as monitoring is ready. After the feasibility
assessment, check **Request & settings → Monitoring** for **Next investigation**
and refresh to see the occurrence. To reassess an older unsupported request,
save an edit in **Request & settings**.

Research Workbench access is off by default. To opt in for specific users on a
local Academic Demo, set the existing `PIB_RESEARCH_WORKBENCH_DEV_OWNERS` environment
variable when launching the backend. Use a comma-separated list of exact `userId`
values returned by `GET /me` after email sign-in on that installation. Each listed
user can read their own Workbench from either UI.

For offline brief evaluation, those Workbench owners can additionally set
`PIB_RESEARCH_WORKBENCH_EVALUATION_EXCERPTS=1` at launch. The Workbench then returns
the retained source excerpts that the passage policy otherwise shows as
`[Source passage withheld]`, only to the run's owner and only in the diagnostic view.
See [Workbench evaluation excerpts](workbench-evaluation-excerpts.md).

Published briefs have a **Quality check** tab in which Claude Opus 5.5 independently
scores the brief. Save the Claude key in **Administration › Providers**, then add a
budget in the tab (Add $5 / $10 / $20, up to $100 in total; separate from the research
allowance). See [Brief quality check](brief-quality-check.md).

## Branches, directories and ports

Examples below use `python3.11`; on Windows substitute `py -3.11`.

```sh
python3.11 pib-local.py setup --branch feat/example --directory ~/pib-example
python3.11 pib-local.py setup --directory ~/pib-second --web-port 15174 --api-port 18124
python3.11 pib-local.py setup --directory ~/pib-offline --providers simulated --no-open
```

Simulation permits sign-in and administration; AI execution is unavailable and no
successful research is fabricated. Initial provider selection is retained. Valid
changes made using existing Admin controls or the underlying demo launcher are
not overwritten on restart.

Branch names resolve only as remote branches; an absent/invalid branch never falls
back to main. A fresh setup without `--branch` selects main even if invoked from
a feature checkout. Repeated setup keeps the recorded revision. It never silently
pulls newer source. Requesting a different branch, initial provider option or
port on an existing installation is refused; choose another directory instead.
The default ports are web 5174 and API 8124, bound only to `127.0.0.1`.

Keep the managed directory at the same absolute path: the existing launcher uses
that path to identify its Docker resources. Other installations and the legacy
operator stack are not adopted. Port conflicts never stop unrelated processes.

## India quotation pilot

Use a new developer checkout and the agreed private localhost scope under Indian law.
Select the policy during initialization with `python dev.py up --demo --demo-india-quotation-pilot`.
Use distinct loopback ports if another installation is running. PIB records the pilot
with the installation settings. The same short-quotation rule applies across eligible
public websites. Paid Research still requires the existing provider prerequisites.
New pilot runs offer exact passages only for a reviewed exact-source deliverable.
For ordinary requests for examples, the Composer can write cited, original illustrations.
[Quotation eligibility and bounds](../contracts/final-briefing-v0.1.md#source-bound-quotations-for-242)

## Daily commands

```sh
python3.11 pib-local.py start
python3.11 pib-local.py status
python3.11 pib-local.py doctor
python3.11 pib-local.py stop
python3.11 pib-local.py update
```

Add the same `--directory` for a non-default installation. `--no-open` suppresses
browser opening for setup, start and update. Browser failure does not stop a healthy
application. Sign in again after a browser refresh or backend restart.

New monitoring assessments need an executable schedule to report feasibility.
If a response fails local validation, the assessment fails and the demo can still
account for the call when verified usage and tariff are available. Previously retained
accounting holds require separate operator reconciliation.
[Monitoring response contract](../contracts/recurring-fulfilment-v0.1.md#academic-demo-monitoring-response)

`start` runs the retained revision and settings. Images rebuild when the recorded
source revision differs from the last successfully started build. `stop` removes
only this installation's containers/network and keeps all stores. `status` reports
revision/build/containers/URLs. `doctor` checks existing authority and live readiness
without migrations, initialization, provider dispatch or repair; a stopped database
or application is reported as unavailable, not started automatically.

`update` explicitly fetches the retained branch, requires a clean checkout and a
fast-forward commit relationship, stops web/runtime, and verifies no active work
or unresolved accounting. A refusal leaves serving stopped for inspection; no paid
operation is retried. It then checks out the new commit, rebuilds and uses ordinary
additive migrations/retained-state validation. It cannot upgrade protected demo
limits, refill/extend funding, certify restores or roll back schema/data. Wait for
work to finish before invoking it. Source downgrade and force-pushed histories are
refused. Pending protected upgrades retain their separate operator procedures.

## Troubleshooting and retained state

- Docker unavailable: start Docker Desktop's Linux engine and check own-account access.
- Missing Git/Python: install the listed prerequisites and open a fresh terminal.
- Repository/branch failure: check your own GitHub access and branch spelling;
  no credentials or raw Git output are printed.
- Port occupied: stop the conflicting application yourself or choose another fresh
  directory and explicit ports. Bootstrap does not select surprising ports.
- Busy installation: wait for the current operation. Never delete either operation.lock.
- Local edits or changed origin/revision: preserve your changes before proceeding;
  no reset, stash, hard checkout or cleanup is performed.
- Download/build failure: retry setup at the same directory; completed protected
  initialization is verified rather than repeated. Interrupted protected creation,
  missing stores, uncertain charges and partial source updates remain blocked.
- Interrupted source update (`phase: updating`): preserve the directory and volumes
  for operator inspection. No automatic source rollback or state reconstruction.

Retain `installation.json`, `operation.lock`, `source/local-dev-private/launcher`
and **all six** launcher-owned Docker volumes. The bootstrap metadata contains no
keys or user records. Do not delete/recreate it to adopt orphaned resources. The
application retains its existing independent source witness, credential/key stores,
knowledge authority, histories and financial records. No uninstall/reset command
is added. The underlying ordinary developer and Platform modes remain available
through the [existing quickstart](developer-quickstart.md).

## Verification boundary

Windows and POSIX have separate native OS-lock paths; tests exercise the native
path of the machine running them. Git fixture tests cover main/branch selection,
spaces in paths, repeat setup, local edits, missing branches and updates without
network or credentials. Real fresh Docker/PostgreSQL/Dapr verification is recorded
in the [implementation report](../implementation/teammate-demo-setup.md).
macOS/Apple Silicon execution must be reported separately from Windows/Linux
results; Linux fixtures do not establish real-provider semantic quality.
Research synthesis changes in #225 apply to new admissions only; retained runs
keep their version fences. No demo settings, resources or running installation
are changed by the source update. [Compatibility details](../implementation/issue-225-synthesis-consistency.md).
Optional DEV recovery admission v0.3 supports bounded privacy accounting for
eligible retained Research correction with finite existing profiles and one
attempt. Existing v0.1/v0.2 settings and installed programmes are preserved; source
updates never amend them. [Admission and exclusions](../contracts/research-correction-privacy-v0.1.md).
