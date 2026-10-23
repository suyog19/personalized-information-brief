# Local developer experience v0.1: owner functional acceptance

**Owner accepted: 23 October 2026.** The owner explicitly granted functional
acceptance and publication authorization in the publication-and-CI instruction.
Accepted implementation: `14fdaf9e41e1a29522e96e4a3b3c5106ee4c9115`.
This record changes documentation only; accepted implementation behavior is unchanged.

## Accepted scope

- Cross-platform `dev.py` command interface.
- AWS-independent synthetic Local Admin/User development and default simulated providers.
- Automatic local encrypted SecretStore provisioning.
- Persistent PostgreSQL, Dapr state and credentials across stop/restart.
- Cached and clean builds with data and matching SecretStore/key preserved.
- Frontend hot reload, concurrency protection and isolation from existing owner DEV.

Acceptance execution used a fresh isolated checkout of the exact accepted commit,
Python 3.11.9, Windows x64 and Docker Desktop's Linux engine 28.3.2 with Compose
2.38.2-desktop.1. The disposable acceptance installation was shut down with its
four volumes and private launcher retained. Existing owner DEV container identities,
images, start times, configuration digests, mounts, volume metadata, network and
health matched pre-run observations. This is resource/configuration evidence,
not a bitwise freeze of a running owner's private database.

Actual installed Chrome witnessed both persona logins, User's absent provider
navigation and denied direct Admin route, the same Admin-owned tracking URL
unavailable to User but available to Admin, hot reload without refresh, and
persisted provider settings/credential status after rebuilding. API automation
created the tracking failure and separately verified identity, authorization and
owner isolation; Chrome did not create a successful model-backed intent.

Automated checks: 72 Windows focused tests passed with 14 Linux-only skips;
61 Linux-container tests passed without skips; one isolated stack test passed;
35 frontend tests passed. Ruff check/format, TypeScript/Vite build and strict
Linux-target mypy on six affected bootstrap modules passed. Simulated execution
recorded `NOT_DISPATCHED` / `BEFORE_DISPATCH`, USD 0 usage, zero research-budget
operations and zero provider-usage records. Private logs, screenshots and execution
evidence remain local and are excluded from publication.

## Preserved limitations

- Bare first-time `up` failed because Docker's default network pools were exhausted.
  The committed unused-subnet fallback succeeded after resetting only the newly
  created disposable installation. No owner network or volume was removed.
- Native Windows-target mypy reported nine missing POSIX API attribute errors in
  the Linux-only encrypted store; explicit Linux-target checking passed. These
  errors are retained as a known typing limitation, not suppressed or reported green.
- Native macOS/Linux host, ARM and independent new-machine validation remain pending.
  Executed Linux-container checks are not native-host portability acceptance.
- Real Platform IAM and live-provider integration remain pending. Default simulation
  intentionally leaves model-backed intent, research and personalization unavailable.
- Full-suite and semantic-quality acceptance are not claimed. No paid model/search
  call or AWS change was performed. Default-mode isolation evidence is composition
  and accounting verification, not a packet-capture or firewall audit.

The [independent review and correction record](../implementation/local-developer-experience-review-corrections-v0.1.md)
records PASS with no findings, including 39 independently executed Windows focused
tests (seven Linux-only skips) and an actual Chrome proxy smoke. It does not claim
independent Docker/native Linux/macOS coverage. The
[original engineering record](../implementation/local-developer-experience-v0.1.md)
remains historical; its pending-owner statements are superseded by this acceptance.

## Publication and hosted verification authorization

Owner authorized one non-force push of `feat/local-developer-experience-v0.1`, one
non-draft PR targeting `sj-integrated`, and one latest-head normal PR-triggered
Foundation/Onboarding cycle, with a maximum estimated total expenditure of
**USD 0.45**. No automatic rerun, manual FULL dispatch, additional CI-triggering
push, paid provider call, AWS deployment/IAM change or merge is authorized.

The unchanged workflows select FAST Python/web, PostgreSQL/Dapr integration,
browser regression, eight-user cohort/restart and Foundation gate, plus Onboarding.
Configured job timeouts sum to 62 runner-minutes. At the
[published Linux x64 rate](https://docs.github.com/en/billing/reference/actions-runner-pricing)
of USD 0.006/minute, adding one rounded minute per seven jobs yields USD 0.414,
leaving USD 0.036 for storage/accounting margin. This is an estimate, not an invoice
or a claim that free minutes apply. Actual results, skips, durations, artifacts and
cost estimates will be retained outside the published tree and reported on the PR
without another push. Hosted success is not predeclared. Separate owner merge
authorization is required.
