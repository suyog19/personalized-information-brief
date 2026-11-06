# pib-dev host-only trial: GO to request approval

Read-only preflight completed 6 November 2026 against #160 source
`a8e6251e7ae1ff129cc418b0328b655d434099ca`. **GO to seek separate approval for
the empty SSM-only EC2 trial; HOLD execution until that approval.** This is not
application deployment readiness. #160 stays draft. No resources, change sets,
IAM policies, DNS records, deployments or merges were created/changed.

## Confirmed account inventory

Exact selected IDs/parameters and their hashes are in the private local handoff
bundle, outside Git. No raw account exports, credentials or user data are committed.

| Item | Observed result |
| --- | --- |
| Account / identity | Expected account `533267271027`; existing CLI default identity `user/suyog-devops`, existing AdministratorAccess, no user permission boundary, inline policy or group membership. No incremental grant requested. This human control-plane identity must not enter containers. |
| Organizational boundary | This is the Organizations management account. SCPs do not restrict its users/roles; simulator returned no Organizations decision, not a positive SCP simulation. |
| VPC / subnet | Existing available default VPC `172.31.0.0/16`; selected public subnet `172.31.32.0/20` in `ap-south-1a`, same VPC, 4,091 free addresses. Main route table has active `0.0.0.0/0` to the attached IGW. DNS support/hostnames enabled. Associated NACL allows both directions; the new stack SG is the restrictive boundary. |
| AMI | `ami-0fc5120b2d80d4749`, Canonical owner `099720109477`, Ubuntu noble 24.04 AMD64 server dated 20261023; available, x86_64, HVM, EBS root `/dev/sda1`; announced deprecation 2028-10-23. No guessed image/device. |
| Encryption | Account EBS encryption-by-default is **OFF**; default key is enabled AWS-managed `alias/aws/ebs`. Both template volumes explicitly require encryption. Source AMI snapshot is unencrypted; that is not a claim about the future encrypted root volume. No account default/key-policy change needed. |
| Capacity / namespace | `t3a.large` offered in selected AZ; Standard on-demand quota 64 vCPUs with zero pending/running instances observed; EIP quota 5 with zero allocated. `pib-dev` stack does not exist. Offering/quota is not a capacity reservation. |
| DNS authority | Public NS: `ns43.domaincontrol.com`, `ns44.domaincontrol.com` (GoDaddy/domaincontrol); SOA confirmed. No matching Route53 zone in this account; `pib-dev.suyogjoshi.com` returns NXDOMAIN. DNS account/operator control is unverified and remains a later public-application gate, not a host-only blocker. |

## Infrastructure and permission validation

- AWS `cloudformation validate-template` and `get-template-summary`: PASS;
  `CAPABILITY_IAM`, eight expected resource types, five expected parameters.
- `cfn-lint` Mumbai schema and existing offline guardrails: PASS. Thirteen explicit
  binding assertions passed: selected subnet/VPC/SG, AMI root mapping, both encrypted
  volumes, instance-derived data AZ, volume and EIP attachment, instance/profile/role
  chain, SSM-only managed policy and absence of application user data.
- IAM `SimulatePrincipalPolicy`: **34/34 checked actions allowed**, no missing
  context: 10 CloudFormation, 10 EC2 resource actions, 8 IAM role/profile actions,
  plus EC2 start/stop and four SSM/session-channel actions. Existing SSM managed
  policy is v2. No real create, start, stop, session or IAM mutation was attempted.
- This confirms the existing operator's policy authority, not a tested minimal
  deployment policy or successful launch. New physical resource IDs and generated
  instance-role ARN cannot be asserted before creation. No change set was created
  under this read-only authorization. Do not substitute wildcard workload trust.

Template SHA-256:
`a88ab4f04184f525fe77189ee91ff86ce635a6851c49f4ebee94caf4a12f8922`

Private `parameters.json` SHA-256:
`7b7a56eb47a9e9eb273ebff52eb4fc4f0a936f6cff36e5416a23fd9025356726`

The approved host-only scope would remain one t3a.large, 30+50 GiB encrypted gp3,
one primary ENI/EIP, 443-only SG and SSM-only role/profile. No Platform workload
assumption/invoke grant, DNS, app, funded configuration or automatic stop job.
The existing operator has broad administrator authority: approval must bind the
exact template, parameters, account/region, IAM capability and failure handling.
Recheck identity, AMI/input availability and quotas immediately before any later
authorized action. Do not infer authorization from a successful simulator result.

## Offline #155 integration prepared, not performed

Pinned accepted source candidate: PIB #155
`7aadd8af56330ef2ba1eb51d822dba06f20a85fa`; companion Platform #763
`ac2c964c3a1b39bc69c2ada97612034e778106c8`. Both remain open/unmerged.

The complete 40-file accepted patch was exported to the private bundle; **full
`git apply --check` passed** against #160 without exclusions. Four paths overlap
with #160 (README, architecture, onboarding, status), but the patch checks cleanly.
Accepted-file SHA-256 manifest and apply-check output are retained. Patch digest:
`1f28708d7b50121fb8181d8dfc647a692f85bd7ed545cf2183758f7171f66ffc`.
No patch was applied, source tree combined, merge committed, branch changed or
Chhotu implementation edited. This is integration preparation, not combined
build/browser acceptance. Static inspection confirms #155 supplies the existing
BrowserSession runtime wrapper and same-origin cookie Consumer transport required
by the cloud packaging. After merge authorization, consume that exact source and
reuse its HTTPS/recovery tests; do not recreate it.

## Remaining holds and genuine risks

| Scope | Decision / next action |
| --- | --- |
| Empty host-only trial | Technically ready to request explicit creation/IAM approval. Proposed 24 running hours in 48 elapsed hours, $5 pre-tax planning allowance; base estimate $1.91. This envelope is **not** authorization or a hard billing cap. Retained storage/EIP continue billing. |
| Platform #763 | Does not block SSM-only host provisioning. Blocks real authenticated application acceptance pending its human integration/delivery approval, deployed artifact and real expiry/revocation/collateral-consumer evidence. Its merge-to-dev can deploy; no merge is requested now. |
| Application delivery | Still held on approved #155 integration plus combined CI/HTTPS checks, backend-only refreshable workload credentials/metadata confinement, actual host/mount/bootstrap validation and DNS operator/TLS acceptance. No new grant needed for reconnaissance. |
| Funded/private populated operation | Still held. Populated serving restoration and safe shutdown are **not proven**; do not resolve those by expanding this host-only trial or enabling research. |

Actual launch capacity, SSM agent registration/reachability, encrypted mounted-volume
identity and stop/start behavior can only be accepted on the authorized host. If
SSM fails, preserve for approved diagnosis; do not open SSH or inject credentials.
Do not attach the default VPC SG, relax explicit encryption, force-stop uncertain
application work, delete retained data or assume DNS control. Management-account
and administrator blast radius make exact execution scoping important.

Sources for interpretation: [AWS SCP scope](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html),
[IAM simulator limits](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html),
[GoDaddy DNS authority](https://developer.godaddy.com/en/docs/api-users/domains/concepts).
Actual account findings above came from read-only AWS CLI/DNS calls, not those docs.
