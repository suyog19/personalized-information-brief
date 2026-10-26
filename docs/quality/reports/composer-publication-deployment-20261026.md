# Local DEV Composer recovery deployment — 26 October 2026

Owner authorized installing the [tested Composer/publication correction](composer-publication-recovery-20261026.md).
Implementation commit **`09003c014fede1dde7b38e6f309324e9fb943321`** is installed in
the existing `pib-dev-eb623b6bf9eb` project, database `pii_dev`, rooted at
`C:/Users/ADMIN/repositories/pib-dev-main-fresh-20261024`. No push or merge occurred.

At **12:40:41 IST**, all six existing services were running and healthy. Runtime
was the only recreated service. The web image and its source are unchanged; it
continues to identify implementation `b962f8bf9d75bf40dff8f06e51206b769280cc82`.
No frontend source differs between those two implementation commits.

| Check | Actual result |
| --- | --- |
| Runtime OCI revision | `09003c014fede1dde7b38e6f309324e9fb943321` |
| Runtime image | `pib-dev-eb623b6bf9eb-runtime:composer-rights-09003c0` |
| Runtime image ID | `sha256:50ab0cb10fea0015b066ce69f4d02b81b973d51515a555eb86741d5e8bc8cda6` |
| Installed source | All five changed production modules match the tested source manifest hashes |
| New-admission behavior | `brief-source-rights-correction:v0.1` present in the installed snapshot |
| UI / health | `http://127.0.0.1:5174` and `http://127.0.0.1:8124/healthz`: HTTP 200 |
| Unauthenticated tracking | HTTP 401; authentication remains required |
| Real signed Platform IAM preflight | Existing saved-item owner: context read and research-execute authorization queries ALLOW / USER_ELIGIBLE; no research dispatched |
| Database | Existing PostgreSQL container, schema revision 49; no migration/reset/initialization |
| Data preservation | Every non-audit table count and full-row digest matches pre-update values |
| Audit preservation | Historical audit row digests match; only normal lifecycle/retention audit rows appended; new retention purge count 0 |
| Execution | Zero active runs and undelivered outbox entries; recurring monitoring remains OFF |

The initial narrow preservation allowlist flagged the additional audit tables that
the normal worker startup updated. The deployment was not replayed. Read-only
verification of the oldest pre-update row counts reproduced every original audit
digest and confirmed no new retention purges. No saved item, canonical record,
research record/evidence, World record, provider setting or financial row changed.
This deployment did not repeat the expired-content purge recorded during the earlier
resilience installation.

No original launcher, provider or programme configuration was overwritten. The
effective Compose comparison admitted only the runtime image change; original
private configuration and mounted resources were reused. Workload credentials
were refreshed through the existing `pii-dev-workload` role using its authorized
SSO source, without changing IAM permissions or persisting credentials in files.
The refreshed workload session expires **13:35:21 IST today** (`08:05:21Z`).

Prior programme `research-e2e-resilience-manual-20261026-01` remains unchanged:
USD **2.104230** programme/per-run ceiling, USD **0.455296** recorded actual,
USD **1.648934** research headroom, zero unresolved exposure in that programme,
and expiry **23:59:59 IST today** (`18:29:59Z`). During the initial code deployment,
no funding was installed, extended, transferred or released. Historical unsettled
reservations USD **0.155866** and
USD **0.368622** remain intact in their original programmes. Deployment started no
research, paid provider call or automatic retry. The prior withheld live run remains
immutable and has not been recomposed or republished.

The implementation's existing evidence remains applicable: 207 affected unit tests,
19 PostgreSQL tests, five native Dapr journeys, 46 frontend tests and 45 quality
traceability tests PASS; Ruff/format/mypy PASS. Exact installed source hashes were
checked against that manifest rather than repeating these suites during deployment.

Operational receipts stay private in
`local-dev-private/composer-rights-deployment-20261026/`: build log, before/after
table digests, initial difference report, adjudicated `receipt.json`, installed-image
hash verification and signed IAM preflight. They contain no copied AWS credentials.
Use the existing launcher's Compose stack with **both** the preceding resilience
`deployment.override.yaml` and this deployment's `runtime.override.yaml` on any
operator restart/credential refresh. The original launcher alone still selects its
old images/configuration; the private deployment script's narrow audit guard must
not be blindly replayed. No persistent application configuration was replaced to
silently change that launcher behavior.

Open **http://127.0.0.1:5174** using the existing DEV account. Deployment authorization
does not establish semantic or browser acceptance. Owner-driven live verification
of correction (if needed), fresh Fidelity, rights validation, durable publication,
inbox retrieval and financial accounting remains outstanding. Recheck current
authority/remaining resources before any further paid experiment. No independent
code review of this new correction or live functional acceptance is claimed.
All 11 formal NFR classifications remain PROPOSED / NOT_RUN.

## Additional owner-approved USD 5 — 12:49:53 IST

The owner subsequently approved **a further USD 5**. The additional immutable
programme `research-composer-recovery-manual-20261026-usd5-01` is now active, with
approval reference `owner-chat-20261026-additional-usd5-manual-research`:

- Aggregate approved/remaining research budget: **USD 5.000000**; zero operations,
  actual charges and unresolved reservations at activation.
- Per-run ceiling stays **USD 2.104230**. All existing call, token, tool, step,
  timeout and attempt limits, tariffs and source/provider permissions are unchanged.
- Expiry stays **today, 26 October 2026, 23:59:59 IST**. Workload credentials still
  expire at **13:35:21 IST**; funding does not extend IAM authentication.
- The prior programme's **USD 1.648934** balance remains in that programme. It was
  not transferred, duplicated or added to the active USD 5 allowance. Every original
  programme and budget-operation row matches its pre-funding digest, including the
  two historical unsettled reservations.
- Original private configuration and Agent #1 formation ledger hashes match before
  and after activation. The only non-audit data change is the explicitly authorized
  new programme row. Existing users, intents, research/evidence, World records and
  financial rows remain unchanged. No schema migration or database reset ran.

The same runtime image/implementation remains installed and all six services are
healthy. Only the runtime was restarted to mount a separate additional-budget
configuration; other containers were preserved. Recurring monitoring remains OFF.
No research or paid retry was initiated. This approval funds research under its
existing safeguards; it does not authorize Codex to dispatch paid calls automatically.

Private funding evidence: `funding-before.json`, `funding-after.json`,
`funding-private-file-hashes-before.json`, `additional-usd5-authorization.json` and
`funding-receipt.json` in the deployment evidence directory. Future operator starts
must retain the preceding resilience override, `runtime.override.yaml` **and** the
new `funding.override.yaml` so they do not revert either the code or active budget.
Original configuration files remain untouched for rollback. Owner live acceptance
is still NOT_RUN.
