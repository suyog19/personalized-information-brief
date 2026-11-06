# pib-dev first-deployment proposal

Status: proposal only, 6 November 2026. #160 remains the single draft candidate.
No provisioning, merge, deployment, IAM/DNS change or spending is authorized here.

Read-only account preflight is now complete: see the [host-only trial decision](pib-dev-host-trial-decision-20261106.md)
for actual inventory, bound-input digests, permission checks and prepared #155 patch.
This staged checklist supersedes the ordering of gates in the earlier design/evidence
documents; their recorded results and limitations remain unchanged.

## First milestone and staged gates

Target: a fresh, empty installation with public HTTPS Consumer sign-in and private
SSM Admin access, using real Platform DEV IAM. Model/source execution stays
unavailable, no funding/configuration is imported, and recurrence remains OFF.
Successful login and an authenticated empty list are the first functioning milestone;
they do not imply capture, research, populated recovery or shutdown acceptance.

Buckets below are entrance conditions. Post-action checks must pass before advancing.
`Account` means approved read-only inventory/validation, not an EC2 instance.

| Required before | Gate | Where resolved |
| --- | --- | --- |
| **EC2 provisioning** | Approve exact template/resource inventory, Mumbai VPC/subnet/AMI/root device, SSM operator access, retained-data/failure plan and trial cost ceiling | Offline review plus Account inventory; no instance needed |
| **EC2 provisioning** | Validate IaC/policy scope, pin template digest, select approved operator/deployer; record dependency handoff and offline integration work remaining | Offline; AWS ValidateTemplate/permission review may use approved Account access |
| **Application deployment** | With separate merge authorization, integrate accepted #155 source into #160; pin combined images; pass actual bridge/proxy/Consumer/Admin compatibility and credential-chain fixtures | Offline Linux/HTTPS tests; no instance needed |
| **Application deployment** | Verify SSM, intended encrypted EBS/UUID/mount ordering, disk/scratch space, patching, container metadata confinement, approved refreshable workload role chain, private ports and initial provisioning | Configuration and negative fixtures offline; actual enforcement needs the EC2 host |
| **Real authenticated use** | Approved Platform #763 DEV artifact deployed; public DNS/TLS and fixed proxy accepted; actual OTP/expiry/restoration/logout/revocation/disable, private Admin role and representative shared-consumer checks pass | Platform approval/source tests offline; real acceptance needs authorized deployed Platform plus pib-dev host |
| **Funded research / durable private content** | Approve programme, rights, consent, tariffs, ceilings, secret custody and explicit bounded live-mode configuration; prove populated drain, coupled off-host backup and approved serving-restore reconciliation before relying on them | Controls, drain and isolated populated fixtures are offline work; host persistence/metadata/backup acceptance needs EC2; provider calls need a separate budget |

Finish the known offline critical path before requesting trial-host spend, to avoid
paying for an idle host while source approvals or integration tests are outstanding.

There is no requirement to prove real EC2 TLS, SSM, deployed credential refresh or
30-day session behavior before an instance exists. Conversely, an instance cannot
resolve missing application drain or restore authority: those need offline engineering
and contract-preserving review. A calendar-length 30-day soak is separate from
checking deployed absolute TTL plus controlled day 1/29/30 tests; neither is invented.
Until populated stop/recovery gates pass, use only the empty-install milestone. If
state falls outside the tested stop predicate, leave it preserved and escalate;
do not force-stop to meet operating hours. No automatic EC2 stop schedule.

## Dependency handoff, without duplicate implementation

Observed 6 November: PIB [#155](https://github.com/suyog19/personalized-information-brief/pull/155)
is open at `7aadd8af56330ef2ba1eb51d822dba06f20a85fa`; Platform
[#763](https://github.com/suyog19/suyogjoshi-platform/pull/763) is open at
`ac2c964c3a1b39bc69c2ada97612034e778106c8`. Both report source/fixture/hosted evidence;
neither is merged or real deployed acceptance. Chhotu retains both implementations.

Handoff requested on #155: confirm accepted SHAs, applicable human approvals,
Platform DEV delivery authorization/artifact, rollback owner and outstanding real
acceptance. After a separate integration decision, bring the approved source into
#160 and run the existing bridge HTTPS/recovery harness against cloud packaging;
retire the mounted deny-only substitute for that evidence. Do not recreate the
session adapter, alter its semantics, cherry-pick a partial transport, or merge now.
Platform #763 targets `dev`, whose push can deploy automatically: authorization must
cover that shared delivery, not assume a later environment approval gate exists.

#160 stays draft. Its substantive hosted Foundation suites are skipped and its final
gate deliberately fails while draft. Once source release conditions and the coordinated
ready-for-review decision are satisfied, obtain permission for that transition and run
latest-head Foundation; do not weaken CI or claim the present draft gate passes.
Infrastructure, application delivery and funded execution remain separate approvals.

## One resource and cost proposal

Use the existing CloudFormation inventory: one on-demand Mumbai `t3a.large`, one
auto-created primary ENI, encrypted gp3 root 30 GiB and retained data 50 GiB, one EIP,
one HTTPS security group, one EC2 role/profile. Existing VPC/subnet only; no ALB,
NAT, RDS, new identity service, bucket, log service or automated scheduler. Ingress
443 only; egress TCP 443 as drafted, with resolver/NACL/SSM reachability checked.
DNS change, later: only `pib-dev.suyogjoshi.com` A record to that EIP; do not touch
unrelated records or publish Admin/SSH/database/Dapr ports. Caddy uses TLS-ALPN.

Request later approval for **up to 24 running hours in an initial 48-hour window**.
At $0.0493/hour compute, $0.0912/GiB-month gp3 and $0.005/hour IPv4, base cost is
about **$1.91** (30-day storage proration). Proposed trial allowance: **$5 pre-tax
incremental PIB infrastructure**, with research budget **$0**. These are proposed
ceilings, not funds released. Retained EBS/EIP continue billing after the window.
The 176-hour monthly scenario is **$19.62**, stopped floor **$10.95/month**, 24x7
about **$46.94/month**; propose a later **$25/month pre-tax infrastructure** ceiling
only after measured extras fit. Alerts and a time window are not hard billing caps.
Tax, backups, transfer and existing/shared Platform usage are additional; no savings
from old-instance retirement are assumed. Use existing approved encrypted operator
storage for the first off-host backup, or block content admission pending a destination.
[AWS EC2 rates](https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/Asia%20Pacific%20%28Mumbai%29/Linux/index.json),
[EBS offer](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-south-1/index.csv),
[IPv4 pricing](https://aws.amazon.com/vpc/pricing/).

## Exact permission request and resource bindings

Account `533267271027`, region `ap-south-1`. These are proposed scopes, not grants.
Resolve the generated instance role/profile/instance/volume/SG/EIP ARNs from the
reviewed change set and stack outputs; no wildcard principal may replace them.
VPC, subnet, AMI, generated role ARN, operator identity and DNS authority are still
unbound approval inputs; this is not an executable final grant or approved change set.

| Actor / phase | Requested authority |
| --- | --- |
| EC2 instance, provisioning | Trust `ec2.amazonaws.com` for `sts:AssumeRole`; attach only `arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore` as in the existing template. This managed policy includes wildcard-resource SSM/ssmmessages/ec2messages actions; it is not Platform or administrator authority. Review the exact managed-policy version before apply. |
| EC2 instance, before real workload use | Proposed additional `sts:AssumeRole` on **only** `arn:aws:iam::533267271027:role/PiiDevWorkloadRole`. Append **only the actual generated instance-role ARN** as an allowed principal in that existing role's trust, preserving existing approved SSO trust. Existing Platform caller checks require the workload assumed-role identity; direct instance-role API permission alone is insufficient. Requires separate IAM/security approval. |
| Assumed existing workload role | Preserve its existing sole `execute-api:Invoke` resource: `arn:aws:execute-api:ap-south-1:533267271027:xcq9lacaj4/$default/POST/internal/authorization/pii-v0.1`. No wildcard API/PROD grant. Use a tested SDK-managed refreshable role chain from EC2 metadata; no static credentials or copied SSO cache. A newly generated read-only role-only default SDK config is a proposed packaging task, not implemented proof; preserve current forbidden credential environment checks. |
| Human SSM operator | Existing authorized individual identity: `ssm:StartSession` on only the generated instance ARN and `arn:aws:ssm:ap-south-1::document/AWS-StartPortForwardingSession`; `ssmmessages:OpenDataChannel`, `ssm:ResumeSession`, `ssm:TerminateSession` restricted to their own session ARN(s). Host shell, if needed for bootstrap, additionally requires the explicitly approved `SSM-SessionManagerRunShell` document in this account; do not add RunCommand/SendCommand or broad remote-host forwarding by default. Normal port-forward document permits operator-selected ports: approval does not imply a parameter-enforced 18080-only tunnel. |
| Existing deployment operator | Apply only stack `arn:aws:cloudformation:ap-south-1:533267271027:stack/pib-dev/*` and named `pib-dev-*` change sets. `CreateChangeSet`, `DescribeChangeSet`, `ExecuteChangeSet`, `DeleteChangeSet`, `DescribeStacks`, `DescribeStackEvents`, `DescribeStackResources`, `GetTemplate`, `GetTemplateSummary`, `ValidateTemplate` under `cloudformation:`; non-resource-scopable validation/list calls use `*` only where required. No new administrator/service role. |
| CloudFormation execution identity | Resource actions: `ec2:RunInstances`, `CreateSecurityGroup`, `AuthorizeSecurityGroupIngress`, `AuthorizeSecurityGroupEgress`, `RevokeSecurityGroupEgress` (remove default egress), `CreateTags`, `CreateVolume`, `AttachVolume`, `AllocateAddress`, `AssociateAddress`; read `DescribeImages`, `DescribeSubnets`, `DescribeVpcs`, `DescribeRouteTables`, `DescribeNetworkAcls`, `DescribeSecurityGroups`, `DescribeInstances`, `DescribeInstanceAttribute`, `DescribeVolumes`, `DescribeAddresses`, `DescribeAvailabilityZones`, `DescribeInstanceTypes`, `DescribeTags`, `DescribeNetworkInterfaces`, `DescribeIamInstanceProfileAssociations`, `GetEbsEncryptionByDefault`, `GetEbsDefaultKmsKeyId`. Limit creation to this template, region, selected inputs and request/resource tags where supported; scope RunInstances' instance, image, subnet, SG, ENI, volume and profile authorization checks individually. No `ec2:*` grant. |
| IAM execution, separate from app | `iam:CreateRole`, `GetRole`, `TagRole`, `AttachRolePolicy`, `CreateInstanceProfile`, `GetInstanceProfile`, `AddRoleToInstanceProfile`, `PassRole` on only the stack's role/profile; PassRole conditioned on `iam:PassedToService=ec2.amazonaws.com`, managed-policy attachment restricted to the SSM ARN above. Later workload delta additionally needs `iam:PutRolePolicy` on only the generated instance role and `iam:UpdateAssumeRolePolicy` on only `PiiDevWorkloadRole`, after exact review. No IAM mutation authority in application containers. |

Use the existing approved deployer; verify its effective policies/SCPs/boundaries
against the exact change set before execution. This action inventory is not a tested
least-privilege IAM policy. If AWS requests another action, stop and review its scoped
need rather than broaden a wildcard. Automatic creation-failure rollback is not part
of this request; preserve failed resources for diagnosis. The cost/permission plan
assumes default EBS key `alias/aws/ebs`: confirm the actual account default and,
if necessary, read its identity with scoped `kms:DescribeKey`. A customer-managed
default key requires separate key-policy/permission/cost review before apply;
do not change the account default or grant wildcard KMS access. No customer key
is proposed. No S3, snapshot, CloudWatch write,
Route53 or EC2 deletion permission is requested for the application. DNS approval is
a separate exact record change with the existing zone owner, not zone-wide access.
[SSM policy](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/AmazonSSMManagedInstanceCore.html),
[instance roles](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html),
[role chaining](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-role.html).

## Execution, acceptance and rollback after separate authorization

1. **Host only:** approve exact inputs/change set and failure handling, provision
   SSM-only host, confirm no application, SSM management and absence of public SSH;
   identify encrypted data volume by actual volume/UUID, not guessed NVMe name.
2. **Private empty app:** finish offline source/configuration work, approve workload
   trust delta, verify metadata denied to edge/other containers and refresh for the
   intended backend only; initialize with the existing operator tools, no imported
   data/keys/funding. Verify all migrations/grants, health, guarded restart, private
   backend ports and encrypted cold-copy/quarantine behavior. Stop if identity or
   state differs. Actual TLS acceptance follows starting Caddy, not before provisioning.
3. **Real sign-in:** only after Platform delivery approval/acceptance, make the exact
   DNS/TLS change and validate external 443, public raw/admin denial, existing authorized
   USER/ADMIN flows, Secure/HttpOnly/Strict cookie and exact Origin, reload/reopen/logout,
   revocation/disable and absolute expiry; record collateral Platform journeys/capacity.
   Read the empty product list only; no creation, model or research dispatch.
4. **Hold:** record checks, costs, images and limits. Do not introduce private content
   or funding until the final bucket passes. Do not claim populated backup serving
   recovery, safe shutdown, precise recurrence or 30-day soak acceptance.

Rollback: before data admission, close public ingress and retain the complete state
and all six pinned artifacts. Restore the prior compatible frontend/backend set only
if image/schema checks allow it; never run down-migrations or overwrite `release.json`
to force a downgrade. With no prior installation, return to the SSM-only/empty state.
Use tested empty-stop only when its predicate passes; otherwise preserve the running
host and escalate. EC2 `StopInstances`/`StartInstances`, if separately approved, are
restricted to the generated instance; no TerminateInstances, data-volume deletion or
EIP release is authorized by rollback. Revert only this DNS record through its owner
if needed. Revoke the newly added workload trust/policy through the approved IAM owner
when appropriate, preserving original trust. Platform rollback belongs to Chhotu's
separately approved shared deployment; disabling the PIB bridge is not revocation.
