**Final disposition: CHANGES REQUIRED.** The normal TEST topology is well separated from DEV, but ownership and evidence protections have gaps that should be corrected before PR readiness.

Reviewed `d64a39e7751ab7f65b751515801967652ef52bb9` against local `sj-integrated` at `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`, including all 23 changed files, [Issue #91](https://github.com/suyog19/personalized-information-brief/issues/91), repository guidance, test assertions and selected retained receipts. No tests, Docker commands, file changes or hosted actions were performed. Existing local work remained untouched.

**Findings**

No critical finding identified.

1. **Major — Linux evidence storage permits unauthorized modification and symlink writes.**  
   [local_test_stack.py:326](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:326) explicitly makes the evidence directory `0777`. With ordinary readable parent permissions, another local user can alter evidence or plant symlinks inside it. Host writes such as [browser.json:558](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:558) follow symlinks. `owned_path()` checks the manifest and its ancestors, but does not protect evidence children.

   This undermines evidence integrity and can redirect writes to files writable by the operator. It creates access for users who otherwise could not rewrite the operator’s files; the documented hostile-administrator exclusion does not resolve it.

   **Required:** use private ownership/permissions or narrowly scoped ACLs supporting container UID 10001, reject redirected evidence paths, and create/write evidence without following symlinks.

2. **Major — boot preflight omits the ingress network.**  
   [local_test_stack.py:428](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:428) checks the default network, both volumes and every container name, but never checks `${PROJECT}-ingress`.

   A compatible preexisting ingress network can reach Compose’s reuse path. Ownership validation occurs after `compose up`, potentially after the gateway has attached and services have started. Later rejection therefore does not establish “reject before mutation.” This contradicts the blanket resource-collision protection claimed in the architecture.

   **Required:** preflight both networks. Add a collision witness demonstrating rejection before build/Compose execution and before any attachment to the existing network.

3. **Major — replacement protection does not cover volume identity.**  
   [local_test_stack.py:351](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:351) records volumes by name. The new replacement comparison consequently compares the same name before and after replacement. A recreated volume carrying the same labels passes recovery and cleanup validation.

   [validate_resources():373](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:373) also accepts mutable container/network references supplied by a malformed receipt; it does not require full IDs or compare the inspected ID explicitly with the recorded target.

   **Required:** strictly validate receipt keys and reference formats. Record volume creation identity and backing configuration—such as creation time, driver, options and scope—and reject replacement or unsupported backing. Require full container/network IDs and exact inspected-ID agreement. Docker exposes no immutable volume UUID, so document the remaining limitation accurately.

4. **Minor — Linux mount validation incorrectly ignores case.**  
   [local_test_stack.py:137](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:137) and line 175 lowercase all paths. On Linux, two paths differing only by case can identify different files, yet pass this comparison.

   **Required:** normalize case only for Windows paths; preserve case-sensitive comparisons on Linux.

5. **Minor — interruption can destroy the usable receipt.**  
   [save():206](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:206) truncates the manifest in place. Termination during that write can leave invalid JSON. Separately, termination between successful resource removal and its checkpoint at [cleanup():595](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:595) leaves a recorded target missing; subsequent validation and recovery stop.

   Stopping is conservative, but the recovery story is incomplete.

   **Required:** use atomic manifest replacement and document or implement a conservative reconciliation procedure for completed removals.

6. **Minor — bounded, payload-free diagnostic claims are broader than enforcement.**  
   [browser():539](C:/Users/ADMIN/repositories/personalized-information-brief/scripts/local_test_stack.py:539) buffers complete subprocess output before checking its size and saves the full Playwright JSON, including failure diagnostics. Timeout paths can leave an attempted witness without a terminal result. The timing observer checks existing size before appending, rather than enforcing a strict final bound.

   **Required:** narrow the claims or enforce bounded collection, sanitize browser failure output, and persist explicit timeout/unknown outcomes.

**Confirmed protections and remaining risks**

For the supplied, unchanged configuration, the implementation provides:

- Separate PostgreSQL containers/databases, synthetic credentials, volumes, scheduler storage, placement and Dapr application identities.
- An internal worker/database network, with only gateway HTTP published on loopback.
- Explicit fixture model and authorization composition; no real provider or DEV IAM composition in the inspected TEST server.
- A child-environment allowlist, explicit empty Compose environment file, frozen source context and immutable local image references.
- Restricted fault actions, ownership checks before fault/disposal, and cleanup without `compose down`, prune, image deletion or recursive host deletion.
- Preserved production source, migrations, semantic contracts, Cluster 4 safeguards and paused Cluster 5 work. Existing DEV launchers are unchanged.

Remaining trust assumptions include the Docker administrator, trusted source/build inputs and cached Dapr images. The network gateway has an egress-capable interface; isolation should not be described as universal network confinement. Volume storage and aggregate concurrent-stack consumption remain unbounded beyond the documented per-container limits.

**Verification sufficiency and evidence gaps**

The assertions substantiate a useful but limited boundary:

- The **30 focused tests** cover selected identity mutations, foreign mounts/networks, fault/cleanup prevalidation, locking, environment filtering, occupied ports and replacement-container capture. They do not cover evidence symlinks/permissions, ingress collisions, volume replacement, malformed receipt schemas, partial cleanup or the successful automatic-port allocation path.
- The **two live tests** exercise genuine Docker inspection and cross-network connection refusal. Their DSN/app-ID negatives principally call validation helpers. The peer check compares start timestamps; disposal non-interference is separate manual evidence.
- The **HTTP journey** verifies asynchronous creation, foreign-owner denial, saved state and stable readback. It does not directly assert canonical database rows or scheduler/workflow-state ownership.
- The **browser journey** checks project identity and a synthetic sign-in/create/Saved flow.
- The **restart journey creates fresh work after restart**. It does not establish recovery of an interrupted in-flight workflow.

I inspected the retained final manifest, JUnit/browser summaries and timing stream. They support the recorded `c778819` journey results. Retained DEV before/after receipts and schema receipts are byte-identical; these are selected snapshots, not proof that an active DEV database never changed.

The documents disclose the revision difference, but “final committed-source” is easy to misread. Live verification used `c778819`; final HEAD changes the launcher’s port allocation and receipt recovery. The passing 30-test receipt exists alongside preserved earlier skipped/failed receipts, but does not independently establish final-HEAD live behavior.

Timing documentation appropriately warns against adding nested migration durations. However, pytest setup/call/teardown are **test phases**, not stack setup/execution/waiting/disposal measurements. Call time combines work and waiting; host lifecycle phases are not separately instrumented.

**Minimum verification before readiness**

After corrections, on the exact candidate HEAD:

1. Run focused controls covering every finding above, including malformed/partial receipts and interrupted cleanup.
2. Exercise successful automatic port selection, occupied-port rejection and ingress collision rejection.
3. Boot two fresh TEST stacks; verify their actual networks, mounts, image IDs, Dapr identities and storage configuration.
4. Repeat the two host-isolation tests, one HTTP journey and one browser journey after owned worker kill/start.
5. Exercise `retain` on normal and partial setup, reject replacement containers/networks/volumes, then demonstrate peer-preserving disposal.
6. Capture selected DEV identities/catalogs before and after, plus exact source, image and dependency attribution.

A broad runtime/A1–A14 sweep, stress run, paid evaluation or WSL comparison is unnecessary for this focused acceptance. If in-flight recovery is claimed, add a witness that interrupts an already-running durable operation.

**PR/CI readiness**

Not ready for approval or issue closure. Correct the major findings, resolve or explicitly constrain the minor findings, and obtain final-HEAD lifecycle evidence.

Existing CI routing covers regression checks but does **not** exercise this new manifest lifecycle and its opt-in live tests. Hosted green checks therefore cannot substitute for those witnesses. Cross-boundary review and separate hosted-spend authorization remain required; neither was triggered by this review.