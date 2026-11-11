**Later capacity candidate:** [2M-token/USD4 DEV update](pib-dev-capacity-2m.md) adds explicit authority v0.3 and immutable phase tool quotas. It preserves populated state and existing financial records; the fresh-installation sequence below is not a restart/upgrade command.

# Fresh PIB DEV testing configuration

11 November 2026. The owner permits retiring disposable DEV research/application
data, while retaining the complete old installation and its financial obligations.
This is distinct from the Explorer-only populated upgrade. It grants no production,
IAM expansion, source rights, historical settlement or retry authority.

## Application configuration

`cloud-live-partition-v0.1` retains its exact USD10 capture / USD40 Research shape.
Explicit `cloud-live-partition-v0.2` accepts smaller positive finite partitions,
each no larger than the original. Both existing ledgers must exactly match the
authority's partitions and approval. Restart never refills either ledger. The
authority still pins the entire research configuration by SHA256. A fresh testing
window can allocate USD1 capture and USD14 Research, leaving USD5 of an approved
USD20 window for AWS, verification and contingency. These partitions do not meter
AWS billing; elapsed AWS cost must be monitored and deducted separately.

An optional `dev_recovery` inside protected `research.json` uses
`dev-recovery-admission-v0.1`: `approval_ref`, `program_ref`, exact
`program_fingerprint`, `expires_at` no later than the programme, and one to five
`owners` (existing authenticated Principal user/tenant identities). It requires a
DEVELOPMENT programme with finite `output_capacity_policy`; no profile output may
exceed the programme's ordinary `max_output_tokens`. Only explicit DEV composition
may use it. Other owners and expired admissions cannot start research under this
programme; normal Platform authorization remains required. Reads and historical
receipts are not reclassified by this configuration.

This configuration emits the three existing optional pins together:
`research-review-remedy:v0.1`, `research-sequence-feasibility:v0.1`, and
`research-review-acquisition:v0.1`, alongside the default snapshot's gap/finishing
v0.2 dependencies. Root Runtime pins, default configurations, Agent #1 semantics,
financial ledgers and independent publication authority remain unchanged. Launches
retain the exact optional snapshot through the existing immutable start input.

Use a fresh programme for new finite profiles/funding. Never modify an existing
funded fingerprint. Establish 500,000 cumulative tokens independently of output
ceilings, USD3/run, actual model/tool/step/attempt bounds and programme affordability.
Select profile bounds that retain complete requests, then validate exact wire
quotes and the full enabled downstream envelope. A schema-valid profile alone
does not prove FIT. Input growth, competing spend and the four known conservative
false refusals can still stop work; no context clipping or optimistic average is
permitted. Ordinary smoke success does not prove recovery quality.

## Bounded fresh installation sequence

Use the existing instance, encrypted filesystems, SSM, Compose, provider keys and
Platform workload path. Record exact source/tool/image identities and commands.
The existing populated operator's schema/source guards must remain intact.

1. Verify current installation/source/images, disabled providers, no new paid
   dispatch and the existing strict terminal-obligation classifier. Historical
   FAILED/UNRESOLVED obligations are retained; uncertain actively executing work
   blocks retirement.
2. Close both edges, use existing role/file admission fences and work-count checks,
   then gracefully drain the backend. Do not use a SIGKILL fallback. Preserve the
   original fence settings in a protected operator receipt. Retention/background
   writers must stop with the backend before making a cold checkpoint.
3. With no application producers, restore the original fence settings and stop
   Dapr and PostgreSQL gracefully. Retain a complete cold archive/database copy,
   local model ledger, source/configuration, workflow store, secrets/key pairing,
   authority and release receipt on verified encrypted operator storage. Verify
   checksums and archive contents; do not export payloads or secrets into Git.
   Preserve the old PostgreSQL/Dapr directories as a detached retired installation.
   An old archive is not permission to settle/release/replay its obligations.
4. Only after verifying the retired copy, create fresh PostgreSQL, Dapr scheduler,
   knowledge-authority, research and acceptance directories with the existing
   ownership discipline. Retain credentials, encryption keys, deployment secrets
   and Caddy/TLS files. Use fresh programme/installation identities. Bootstrap all
   current migrations using the existing migrator and existing fresh scheduler/
   knowledge initialization. Record that this is a reset, not a schema-compatible
   upgrade or acceptance of the retired programme in the new ledger.
5. Install the new immutable programme through `pib.bootstrap.research`; initialize
   and enroll source policy through the existing authenticated operator coordinator.
   Keep its root-owned witness outside the application restore set and mount it
   read-only to serving. Import only legitimate exact new baseline grants; no
   historical receipts, arbitrary reviewer URL grants or broad public flags are
   inferred. Verify SQL/external head coherence and serving-role privileges.
6. Validate protected live files as UID10001, exact images/configuration/migrations,
   metadata confinement and the fresh release manifest before ordinary start.
   Start with paid providers disabled; verify all seven services, real Platform
   identity, owner isolation, private Admin, HTTPS and finite capability admission.
7. Enable only approved OpenAI/Exa operations through existing authenticated Admin
   controls after checking existing ledger headroom and the whole window estimate.
   Run one non-sensitive bounded smoke, without speculative retries. Retain actual
   settlements and unknown holds. Do not force a publication or claim Phase2B was
   exercised unless its actual classified recovery path ran.

An interrupted fresh bootstrap stays closed with old archive/directories retained.
Before any new paid dispatch, the entire previous installation can be selected
again only after restoring its exact old configuration, stores and fence settings.
After new work exists, retain both complete installation histories and select one
without merging/restoring old ledgers over new receipts. This is DEV restart
discipline, not a production disaster-recovery framework.

For a later planned shutdown, disable new paid admissions through the existing
controls, close ingress, wait for active work/file dispatch to finish, verify all
durable work counts and retain uncertainty, then gracefully stop the backend,
Dapr and PostgreSQL. Refuse any uncertain active process or failed drain. Record
the running release and retained state before stopping EC2. Restart requires the
same mount/identity/source/configuration checks and real authority; initialization
and programme admission are not restart commands.
