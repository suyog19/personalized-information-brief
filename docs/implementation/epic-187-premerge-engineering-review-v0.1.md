# Epic #187 pilot: pre-merge engineering review

15 November 2026. [Draft PR #192](https://github.com/suyog19/personalized-information-brief/pull/192)
targets `main` from `feat/epic-187-snapshot-pilot`. Original pushed revision:
`09590f2617946e201b85de53a5bc0137d0012f41`. This supplements the
[original pilot report](epic-187-snapshot-pilot-v0.1.md), preserving its historical
results and failed attempts. No merge, deployment, paid provider call, running
`pib-dev` change or ten-user seeding extension is included.
The repair/regression revision is `3e33ccb2687d57553622c0a39f50306553b66c0f`.

## HTTP 503: reproduced failure mechanism and bounded repair

The retained failed project is `pib-snapshot-test-ff277bd2372e`. Its first journey
failed while polling the third research run. Runtime timestamps put that run's
inspection at 07:22:55-56 UTC (12:52:55-56 IST); the retained `research.inspect`
event is 07:22:56.023763 UTC. PostgreSQL has no contemporaneous error. The original
API boundary returned only `UNAVAILABLE`; no exception stack was recorded then.

`AuthorizedResearchTools.revalidate_evidence()` fetched permits, then observations
in separate transactions. A source and its permit commit atomically in PostgreSQL,
but a commit between those two reads yields old permits and a new observation.
An unchecked `next(...)` raises `StopIteration`; inside the coroutine this becomes
`RuntimeError: coroutine raised StopIteration`, which the API maps to HTTP 503.
It can affect Live and Snapshot polling. It does not indicate a failed provider
charge or authorize replaying an operation.

The new regression forces that exact interleaving. Before the fix, both direct
service and HTTP cases failed: the former with the stack above, the latter with
the same 503 body as the incident. After the fix, both succeed. A real PostgreSQL
test commits through a separate writer between the reader transactions and passes.
This confirms the defect and strongly attributes the original incident to it;
the missing original exception stack prevents proving exclusive historical causation.
Successful reruns alone were not used as a diagnosis.

The repair reads observations before permits, appropriate to the existing atomic,
append-only acquisition. It checks a permit lookup explicitly: a disappearing or
absent permit denies evidence release under existing rights handling. Existing
start/end lifecycle and current-rights checks remain. No retries, discarded
reservations, new repository abstraction or generic Runtime change were added.

Critical asset tests also exposed raw missing/changed-file errors at the bound
adapter. Those now become explicit source denials in search, inspection and replay
validation, with zero source cost and no network fallback. The immutable library
validator remains unchanged; the fix normalizes adapter failures, not evidence.

## Critical engineering verification

All calls use scripted transports or direct deterministic code. No real-model
quality or live-Internet acceptance is implied.

| Scope | Observed result |
| --- | --- |
| Forced read-race plus disappearing-permit service/HTTP cases | 4 passed; the two original race cases failed before the fix. |
| Focused snapshot tools, admission, source-policy lifecycle/brief rights and configuration regressions | 68 passed, including missing/changed bytes, explicit denial, no-network fallback and financial refusals. |
| Existing PostgreSQL source-policy, research storage, integrated storage, global source-storage and public-source permissions | 60 passed in 188.46s. Includes real backup/restore fencing, retirement/revocation, CAS, immutable tombstones, contention, serving-role restrictions and preservation of known/uncertain financial operations. |
| New PostgreSQL snapshot regressions | 2 passed in 10.47s on final negative paths: competing first pins, atomic admission/launch rollback, real evidence commit interleaving, tenant isolation, expiry and withdrawal without erasure. |
| Scoped root/Linux witness, source-policy cloud, bootstrap credentials, launcher permissions, developer secrets, encrypted store, durable budget and local-test boundary suites | 103 passed in 102.61s. |
| Isolated Linux PDF inspection regression | 21 passed in 43.62s; snapshot PDF replay remains out of scope. |
| Ruff / format and mypy | Passed; mypy covered 325 source/CLI files. |
| Post-fix clean Academic Demo and Chrome journey | Fresh `pib-snapshot-test-43e4243e2928`: API journey passed in 301.12s; Chrome passed in 37.3s. Eleven completed application runs, eight published briefs, zero unsettled research reservations. Automatic approved source permissions, two users, both source modes, duplicate delivery and restart/readback were exercised without manual policy operations. |
| Broad supplementary Linux unit sweep | 4,103 passed, 3 Windows-only skips, 25 failed and 7 errors in 598.72s. Of these, 24 failures plus 7 errors are explicitly `FileNotFoundError: git`; the other failure is one 100-page PDF navigation assertion receiving no page. This is not a green suite. The isolated 21-case PDF module passed unchanged; failed-module rerun with Git is recorded below. |
| Native Linux clone with complete development prerequisites | 139 targeted checks passed in 32.79s, including the previously failed Git-dependent modules, both PDF modules, read-race cases and snapshot integrity checks. The mapped-checkout rerun was stopped/preserved because its Git scans were slow; no test expectation or PDF worker limit was changed. A complete native sweep is recorded below. |
| Complete native Linux unit sweep, revision `3e33ccb` | **4,138 passed, 3 Windows-only skips, 15 warnings in 119.64s.** Network-isolated, root Linux, native clone, Python 3.11 and complete development prerequisites. All originally Windows-skipped cases execute here. This is the final full unit result; earlier failures remain retained. |

The PostgreSQL server, networks and all TEST resources are separate from every
retained demo/DEV installation. Native PostgreSQL 17 clients perform the existing
backup/restore tests over the private TEST network. Automatic approval rejected a
host Docker socket mount because it would allow control of unrelated services;
that mount was not used. The safer client-only test run passed. Initial image
collection lacked the existing `jsonschema` development extra; no application
dependency was introduced. The broad image also lacked Git; its errors are retained,
not reclassified as passing tests. The first disposable SQL fixture used a database name
incompatible with the existing init script; it is retained, not adopted or reset.

The single broad mapped-checkout PDF failure did not record a parser failure code;
its precise historical cause is not established. It did not reproduce in the
unchanged isolated PDF module, the 139-case native rerun, or the complete 4,138-case
native sweep. No PDF implementation, resource limit or expectation was changed.
The engineering result is a subsequent complete pass, not a claim that a PDF defect
was diagnosed/repaired. The earlier original HTTP 503 has the separate concrete
race reproduction described above.

Attribution: the fresh demo image contains the read-race repair and preceded the
final asset-error normalization. The latter was verified on committed `3e33ccb`
by the complete native unit sweep, including explicit damaged/missing-byte paths;
the real-store negative tests also passed. No claim is made that the fresh demo
used a later rebuilt image. Its image digest is retained below for reproducibility.

Fresh-demo runtime image:
`sha256:3ca9fa9ac18f3acde82e02fcc0a3f6a7b807dc6daf2278f6a758ca0cf252effb`.
Its TEST-only services are stopped; the installation and accounting remain retained.

Reproduction commands (Python 3.11; native Linux clone for POSIX tests):

```text
python -m pytest tests/unit -q --tb=short -p no:cacheprovider --basetemp /tmp/pib-native-full
python -m pytest tests/integration/test_source_policy_postgres.py tests/integration/test_research_storage.py tests/integration/test_integrated_research_storage.py tests/integration/test_global_source_storage_postgres.py tests/integration/test_public_source_permissions_postgres.py -q --tb=short -p no:cacheprovider
python -m pytest tests/integration/test_snapshot_storage.py -q --tb=short -p no:cacheprovider
python -m tests.snapshot_demo_runner --api-port 18177 --web-port 15177 --keep-serving
```

SQL tests require `PIB_TEST_POSTGRES_DSN` and `PIB_SOURCE_POLICY_TEST_DSN` pointing
only to the explicitly disposable TEST server, plus `PIB_TEST_PG_BIN` pointing to
the native PostgreSQL 17 client binaries. The Chrome command from `web` is
`npx playwright test --config playwright.demo.config.ts snapshot-demo.spec.ts`, with
`PIB_TEST_ACADEMIC_DEMO_URL=http://127.0.0.1:18177` and
`PIB_TEST_DEMO_BROWSER_URL=http://127.0.0.1:15177`. The demo runner changes only
provider transports to TEST fixtures; none of these user journeys load policies
or activate grants manually. Do not point these commands at ordinary DEV/demo data.

## Audit of the 146 original Python skips

All 146 were explicit Windows platform exclusions, not hidden failed assertions or
an absence of snapshot fixtures. The original Windows result remains 3,989 passes
and 146 skips; it does not establish POSIX behavior. Counts below are from that
retained report, with parametrized cases counted individually.

| Original module | Skips | Why / relevance |
| --- | ---: | --- |
| `test_bootstrap_credentials.py` | 16 | Linux encrypted backend; material to demo credentials. |
| `test_ci_cohort.py` | 21 | Native Linux ACL/Bash Foundation checks; CI tooling, not snapshot reasoning. |
| `test_cloud_live_funding.py` | 27 | Linux cloud funding-file protection; cloud composition is unchanged/outside demo scope. |
| `test_developer_launcher_permissions.py` | 7 | Root Linux UID/GID ownership; material to demo isolation. |
| `test_developer_secrets.py` | 7 | Linux credential filesystem contract; material. |
| `test_encrypted_secret_store.py` | 16 | Linux encrypted store ownership; material. |
| `test_local_budget_durability.py` | 3 | Linux protected accounting durability; material shared guard. |
| `test_local_test_stack_review.py` | 4 | POSIX descriptor/ACL/rename/FIFO boundaries; test isolation. |
| `test_pdf_boundaries.py` | 1 | Linux bounded worker; Live regression boundary, not snapshot format support. |
| `test_pdf_inspection.py` | 15 | Linux bounded PDF parser; Live regression boundary. |
| `test_pib_local.py` | 1 | POSIX symlink protection in managed setup. |
| `test_runtime_asset_download.py` | 14 | Linux shell/runtime package acquisition checks. |
| `test_source_policy_cloud.py` | 2 | Root POSIX authority separation; material shared boundary. |
| `test_source_policy_witness.py` | 12 | Root POSIX immutable witness/crash/serving-UID controls; material. |
| **Total** | **146** | Original Windows exclusions. |

The scoped Linux passes above close the material permission/witness/credential/
accounting and PDF inspection gaps. They do not constitute macOS hardware evidence
or waive any failures in the broad supplementary sweep. Its three remaining skips
are `test_local_dev_verifier.py` cases requiring Windows PowerShell, which had run
in the original Windows suite. Private synthetic receipts,
raw logs, temporary tooling images and accounting records remain outside Git.

## Complexity and operational review

The application still uses one filesystem library, one bounded lexical discovery
adapter and the existing local inspector/rights machinery. JSON source bindings
extend existing records; admission uses the existing item lock and transaction.
No migrations, new runtime packages, agents, services, vector stores, separate
policy system or additional product authorization controls were introduced.
Curator release preparation stays in developer tooling. The test-image additions
are local verification tooling, not shipped application infrastructure.

`python dev.py up --demo` remains the existing startup mechanism. For a genuinely
new installation its initializer copies the exact bundled authored pilot, enrolls
the unchanged baseline, and stages/activates its narrow rights through the existing
service/witness. Retained startup verifies, without regranting or repairing stores.
The TEST runner delegates to that launcher; it supplies no source-policy seed or
manual SQL setup. A normal user supplies an ordinary intent, chooses one source
mode and uses Research again. User/mode changes require neither restart nor policy
operations. Model credentials remain ordinary existing provider setup. Simulation
reports unavailable AI; it does not fabricate a successful demo.

Keep this architecture. A second evidence repository, policy tier, agent or profile
seeding framework would add no necessary pilot capability. HTML/PDF replay,
third-party acquisition, corpus expansion, downstream evaluation packets and the
ten-user extension remain outside this review.

## Engineering recommendation and semantic boundary

**GO for the bounded local pilot's engineering implementation.** No critical
integrity, recovery, source-policy or isolation defect remains open in the tested
pilot scope. One-command fresh setup, automatic approved permissions, source-mode
switching without restart, ordinary Research again and the actual publication path
have passed unpaid control-path verification. Keep the three-source/two-user pilot;
do not expand the dataset or begin ten-user seeding under this decision.

**HOLD merge** until owner review/approval and a successful latest-head Foundation
gate after the PR is deliberately marked ready. It remains a draft as requested.
At implementation head `3e33ccb`, hosted onboarding checks succeeded; Foundation
run `43693329050` failed its intentional draft veto (`test "$DRAFT" != true`),
with scope successful and selected test jobs skipped. This is not a passing hosted
Foundation run. No gate bypass, manual rerun or hosted FULL dispatch was performed.

Outstanding limits, distinct from critical engineering defects:

- Original incident stacks cannot be recovered retrospectively; the HTTP 503
  mechanism was reproduced and fixed, with historical attribution limits stated.
- A single earlier PDF broad-sweep failure is retained without a proved historical
  cause; all subsequent scoped and full native Linux checks passed unchanged.
- Native macOS/Apple Silicon hardware and a genuine live-model demonstration are
  unverified. Neither is inferred from Windows/Linux scripted test results.
- Sources are synthetic and text-only; broader third-party corpus rights, downstream
  evaluation packets and semantic effectiveness remain future separately authorized
  work. The three topic areas are curator scope, never application routes.

Scripted Research/reviewer/Fidelity results prove wiring and deterministic vetoes,
not entailment judgment, research effectiveness, relevance, useful personalization
or an authentic successful live-model demonstration. Genuine-model Development
runs and independent/human scoring need separate scope and cost authorization;
Holdout remains sealed. This pilot does not close Epic #187 or its later focus epics.
