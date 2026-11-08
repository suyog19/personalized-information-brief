# Phase 3: one IAM and private smoke decision

**Historical approval proposal.** Later authorized IAM and Identity-only changes
were applied. The original proposal, narrower superseding hashes and unperformed
checks below remain historical evidence, not instructions to reapply them. See
the [8 November source/deployment reconciliation](../implementation/pr160-owner-merge-readiness-20261108.md).

**7 November superseding proposal:** the [personal-use decision](pib-dev-personal-use-20261107.md)
adds explicit Parameter Store value/history denial and replaces the unrestricted
read residual requested below. The proposal files now contain that narrower
candidate; historical hashes/results here describe only the 6 November proposal.
No IAM change has been applied.

**Preparation only; no IAM or host change applied.** The existing EC2 remains
stopped with Phase 2 installation `83c56d2bb5216fad9599862926a020d7e3a62ef3`.
Funding stays $0, recurrence OFF, Admin private and public sign-in unavailable.
This document requests the bounded next action; it does not authorize itself.

## Exact requested change

Account `533267271027`, region `ap-south-1`, existing operator
`arn:aws:iam::533267271027:user/suyog-devops`, stack `pib-dev`, instance
`i-0c486f7aa13ee4121`. No new role, instance, service, identity issuer or API grant.

1. Add inline policy **PibDevAssumeWorkloadOnly** to
   `arn:aws:iam::533267271027:role/pib-dev-InstanceManagementRole-bKxnsQHjYXwz`:
   only `sts:AssumeRole` on
   `arn:aws:iam::533267271027:role/PiiDevWorkloadRole`.
   Exact [permission JSON](../../infra/cloud/pib-dev/workload-role-proposal.json).
2. Append **only that exact instance-role ARN** to the existing workload role's
   `sts:AssumeRole` trust. Preserve its current SSO principal/statement unchanged.
   Exact [resulting trust JSON](../../infra/cloud/pib-dev/workload-trust-proposal.json).
   Existing workload permissions remain unchanged: only `execute-api:Invoke` on
   `arn:aws:execute-api:ap-south-1:533267271027:xcq9lacaj4/$default/POST/internal/authorization/pii-v0.1`.

Manage item 1 through the prepared [CloudFormation projection](../../infra/cloud/pib-dev/cloudformation/pib-dev-workload-proposal.json).
It differs from the original template only by `InstanceManagementRole.Policies`;
all eight resources, parameters, EC2/volume/SG bindings and existing SSM policy stay
unchanged. Its inherited description is historical; the inline policy is the
explicit new authority. File SHA-256:
`8021893e33d62a705df630d831ff711ca9d2685b6cf6aad452a74c9984aafc40`.
Do not apply an out-of-band instance inline policy and leave the stack definition stale.

After approval: create an **UPDATE change set**, using all five current parameters
with `UsePreviousValue=true`, existing execution identity and `CAPABILITY_IAM`.
Inspect for exactly one **Modify: InstanceManagementRole**, no replacement,
permission expansion or unrelated resource change. Execute only that match, then
append the exact workload trust statement after another live comparison. Do not
overwrite intervening trust changes. New IAM execution actions are scoped
`iam:PutRolePolicy` on the instance role through CloudFormation and
`iam:UpdateAssumeRolePolicy` on the existing workload role; no new operator grants.
Existing read/change-set permissions are reused; never improvise an IAM grant.

## Live comparison and evidence

`python infra/cloud/pib-dev/iam_preflight.py` is read-only. It verifies the exact
operator/account/roles, original trust, absent instance inline policies, sole SSM
attachment, existing exact workload API permission, live stack template and
instance/role resource bindings. It simulates nine additional-policy action/resource
cases: only the intended role assumption allows; unrelated role, API invocation and
IAM mutation deny. Simulation is not proof of actual STS trust or Platform acceptance.

Latest read-only comparison passed, and AWS `ValidateTemplate` accepted the
projection. No change set was created. Canonical JSON SHA-256 values:

| Document | SHA-256 |
| --- | --- |
| Current workload trust | `9b25d53bbe882e0fd8b99bb2673ff8909fd925e01f7a0749ab04a7896b900aa1` |
| Proposed workload trust | `5eff5856e76e34085f3f7e0a0eb17d055594082b9cfc8d706763a895939e30a4` |
| Proposed instance inline policy | `de796b8d37000a1d6c2fad98abb5b1713508be691d979ff93429da431fe38307` |
| Existing workload permission documents | `96802b3f96cd00e6586f830fbc553e391dd714e5279f72e09b4d0af58398fa6a` |
| Current stack template | `c0a43b0df607f9ba4cd3b255fe47ea0f8e2b612c58a0b1f811f29abeb7fa9546` |

Re-run immediately before any approved execution; any mismatch is HOLD. Raw
observations remain outside Git in `C:/Users/ADMIN/pib-dev-phase3-20261106`.
No credential, OTP, token, SSM parameter value or private user record was read/exported.

## Backend confinement and material residual

Only `pib-runtime` receives static edge address `172.30.156.3`, outside the dynamic
pool, on `br-pib-dev-edge`. Its only metadata exception is that exact bridge/source
to **169.254.169.254 TCP 80**. Every other incoming metadata path is dropped,
including arbitrarily named bridges; IPv6 metadata always drops. Host-originated
SSM traffic uses OUTPUT and retains access. The policy installs fail-closed barriers,
serializes changes under a verified root-private lock and removes stale exceptions
when switching back to deny. An interrupted update preserves denial.

Every container drops NET_RAW/NET_ADMIN. Launch guard rejects rootless/remote Docker,
shared/host namespaces, added capabilities, host devices and authority sockets/mounts.
Every Docker command targets the local Unix socket. Private loopback publishing
is retained. The guarded SDK configuration is read-only and mounted into the backend
alone at `/home/pii/.aws/config`; alternate profiles, keys, credentials files,
process/web/container providers, proxies and endpoint overrides refuse startup.

The real SDK uses `credential_source=Ec2InstanceMetadata` to assume the existing
role, region `ap-south-1`, session `pib-dev-runtime`, duration 3,600 seconds. One
thread-guarded SDK credential resolver is reused; credentials refresh in memory.
Cloud signing refuses any provider method other than `assume-role`. STS connection,
read and retry limits are bounded; expired/failed refresh is sanitized and does not
dispatch authorization. Platform decisions remain uncached.

**Approval must explicitly accept this residual:** backend raw metadata access also
exposes the underlying instance-role credentials. The existing
`AmazonSSMManagedInstanceCore` includes SSM parameter reads on `Resource: "*"` and
management-channel permissions. Default SDK role configuration does **not** restrict
a compromised backend to the workload API. Other IAM/KMS/resource policies may
further restrict particular reads, but they are not a confinement guarantee here.
No parameter values were queried. [AWS policy definition](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/AmazonSSMManagedInstanceCore.html).
If that residual is unacceptable, keep HOLD and seek a separate host-role boundary
decision; do not silently broaden this request into an IAM redesign.

## Offline verification and CI

- Focused Linux cloud/SDK/existing IAM recovery suites: **139 passed, 26 subtests**.
  Real botocore IMDS-source/AssumeRole/signing machinery is exercised using synthetic
  transports and a controlled clock: reuse, concurrent first use, source and
  workload refresh, allow/deny, missing configuration, alternate providers, expired
  STS denial and sanitized failure. These are not live AWS assumption results.
- Disposable nested-Docker kernel witness, with no external network, host Docker
  socket or credentials: backend-only IPv4 reachability; all nine service topologies
  and an adversarial bridge denied otherwise; IPv6 denial, source-spoof attempts,
  repeated mode changes, daemon restart, interrupted update and poisoned-lock refusal.
  Uses actual rendered topology/capabilities and a probe image with synthetic IMDS;
  it does not run synthetic IAM on EC2 or claim an actual EC2 workload witness.
- Independent review found and corrected lock-file, shared namespace, privileged
  mount/capability and remote-daemon launch-guard gaps. Independent Linux suites and
  model bypass probes passed. Exact committed-head review and hosted results are
  recorded on [draft PR #160](https://github.com/suyog19/personalized-information-brief/pull/160).
- Run the existing **INTEGRATION workflow_dispatch on the exact candidate branch**:
  both FAST jobs, all PostgreSQL/Runtime/recurring/browser/cohort partitions and
  Foundation. This resolves the local missing Git/ACL and Windows `.git` pointer
  issues on a normal Linux checkout. No selector, assertion, timeout, dependency
  validation or draft gate is weakened. The PR remains draft; its PR-event gate
  deliberately fails, while manual exact-head evidence is reported separately.
  FULL's optional packaging/budgeted profile is not needed to satisfy selected PR
  checks and is not silently dispatched. Do not call skipped PR jobs green.

The first hosted attempt [42258982044](https://github.com/suyog19/personalized-information-brief/actions/runs/42258982044)
at `1575123` failed correctly: 3,789 passes, two cloud ownership failures and ten
environment skips. An unprivileged runner cannot `fchown` to service UID 10001.
The correction keeps the original assertions and requires an isolated-root FAST
partition for the two privileged modules; all **ten root tests pass locally**,
including seven previously gated UID-switch checks. Dispatch tests require exact
partition membership and propagate root-partition failure. No root skip or
production ownership relaxation is added. Later exact-head results are linked on #160.

## Approved-execution sequence and rollback

After the IAM decision, with exact source/head checks and private empty scope:

1. Apply only the inspected IAM delta above. Start the existing EC2 within the
   original cumulative **$5 pre-tax / 24 running hours / 48 elapsed hours** envelope
   ending 8 November 2026, 21:07 IST. Allow at most **two additional running hours**
   for this smoke (about $0.10 compute plus existing storage/IPv4/transfer). No new
   infrastructure or funded provider budget. Retained stopped floor is about
   $10.95/month; actual allocated billing remains pending. If the window has elapsed,
   obtain a renewed envelope before starting; elapsed time is not authorization.
2. Preserve old source, all six old/new image IDs, data UUID, keys and release file.
   Use the existing cold empty backup procedure before changing the release pin;
   keep the archive/key protected and do not call a same-host copy disaster recovery.
   Build/transfer the exact reviewed target, stop all old services, install the
   reviewed firewall as required-before-Docker systemd service in `workload` mode.
   Recreate only the project's edge network for its stable bridge name; never
   detach/delete EBS or recreate the installation. Docker still requires the exact
   UUID mount before any container restoration.
3. `cloudctl promote-empty` requires `--previous-source` and `--previous-tag` for
   the actual installed Phase 2 revision, common root/UUID/installation/target-tag
   arguments, and `--workload`. It verifies prior configuration/images, unchanged
   migrations/base service/ingress files and the existing empty/unfunded/no-recurrence
   predicate. Only PostgreSQL is temporarily started for inspection, then stopped.
   It fsyncs retained prior history before changing the pin. No worker, key reset,
   migration, adoption or automatic image mismatch override. Ordinary `start`
   continues to refuse a changed release. Preserve partial state on failure.
4. Start the pinned workload candidate, still auth-closed by default. Verify actual
   instance/volume/network bindings, raw policy and SDK method; get the assumed
   role's caller identity without printing credential values. Witness automatic
   renewal across expiration, peer denial, failure closure and key/state retention.
   Offline clock evidence does not replace this post-approval live witness.
5. Private authenticated smoke is additionally conditional on coordinated Platform
   #763 release acceptance. Its accepted source remains
   `ac2c964c3a1b39bc69c2ada97612034e778106c8`, currently open/unmerged. Do not modify
   its branch, repeat Chhotu's permission investigation or push to shared Platform
   DEV (which can auto-deploy). Confirm the existing human delivery decision and
   real session/revoke/disable/logout behavior when #763 is released.
6. Only then use the separately approved `--private-auth` target release mode. The
   prepared private overlay preserves Consumer/Admin loopback ports and uses the
   same browser route/authorization contract with the retained private TLS CA.
   Tunnel Consumer to client port 443, use per-browser/per-client host resolution
   and inspected CA trust, preserving exact `https://pib-dev.suyogjoshi.com` Origin.
   No DNS/hosts publication or public listener. Human uses their own Platform OTP;
   never paste/copy bearers or SSO caches. Check empty protected reads, USER/ADMIN
   boundaries, origin rejection, logout/revoke/disable; no content creation,
   programme, model/provider call, funding or recurrence. Include `--private-auth`
   when promoting the target only if those conditions are satisfied, so the mode
   is part of the retained release inventory. A later same-source mode promotion
   is explicit and preserves its distinct prior manifest in append-only history;
   ordinary start never switches the retained mode.
7. Close ingress, run the existing empty-stop predicate and stop EC2 at completion.
   Report actual results, retained state and billing limitations. No forced stop,
   termination or resource deletion.

Rollback: stop the private ingress/app using the tested empty predicate, switch the
firewall to `deny`, remove **only** the new trust statement and restore the original
CloudFormation role-policy state through another inspected one-resource change set.
Do not overwrite changed trust, remove the managed SSM policy, reset keys, downgrade
migrations or force an old release over a new pin. Retain both source/image/release
inventories and leave EC2 stopped. Trust/permission removal does not instantly revoke
already issued STS sessions (up to the requested one hour), nor exfiltrated underlying
instance credentials. A compromise requires a separately approved revocation response;
never revoke unrelated shared DEV sessions as routine rollback.

**Decision requested:** approve the two exact IAM changes and bounded existing-host
private validation/rollout above, explicitly accepting the underlying SSM-credential
residual. Private sign-in remains conditional on #763 release acceptance; public
sign-in, DNS, shared Platform deployment, merge and funding remain unauthorized.
