# pib-dev host-only trial: PASS, stopped

Owner-approved host-only trial completed on 6 November 2026. **Final observed
instance state: stopped at 21:20:30 IST (15:50:30 UTC).** No application deployment,
DNS/Platform IAM change, source merge, funded research or provider call occurred.
No persistent resource was terminated/deleted. #160 remains draft.

## Execution and actual resources

Reverified the original identity/account/region, Canonical AMI, subnet/VPC/route/NACL,
AWS-managed EBS key and both approved SHA-256 digests immediately before execution.
Server-side template and parameters matched. Change set
`pib-dev-host-only-20261106` contained exactly eight additions, no replacements,
imports or unrelated changes, and only `CAPABILITY_IAM`. Failure handling was
`DO_NOTHING` / rollback disabled; no destructive failure cleanup was needed.
Execution began 21:07:47 IST; stack reached `CREATE_COMPLETE` at 21:10:48 IST.

| Resource | Actual identifier |
| --- | --- |
| Stack | `arn:aws:cloudformation:ap-south-1:533267271027:stack/pib-dev/e2d81ec0-d9f7-11f1-be97-06ffeb2ed1d9` |
| EC2 t3a.large | `i-0c486f7aa13ee4121` |
| Root EBS, encrypted gp3 30 GiB | `vol-0a41cd79744c51b4c` |
| Data EBS, encrypted gp3 50 GiB | `vol-02f461d5007dba24d` |
| EIP / allocation | `65.1.45.254` / `eipalloc-0b3a50dac73d1273c` |
| EIP association | `eipassoc-00b1ba765c4b7183d` |
| Primary ENI | `eni-04d223127d072cfd0` |
| Security group | `sg-09ecef83932ea02ce` |
| SSM-only role | `pib-dev-InstanceManagementRole-bKxnsQHjYXwz` |
| Instance profile | `pib-dev-InstanceProfile-9dOToNhrpWPG` |

Approved template digest:
`a88ab4f04184f525fe77189ee91ff86ce635a6851c49f4ebee94caf4a12f8922`.
Approved parameters digest:
`7b7a56eb47a9e9eb273ebff52eb4fc4f0a936f6cff36e5416a23fd9025356726`.
Those source files are unchanged; their historical non-applied metadata is retained.
Raw account/billing evidence and execution journal remain outside Git.

## Verification outcomes

| Check | Actual result |
| --- | --- |
| Host identity / health | PASS: selected Ubuntu 24.04 x86_64 AMI/subnet, one on-demand t3a.large; EC2 system and instance checks both `ok` before each stop |
| Encryption / disks | PASS: both gp3 volumes encrypted using the expected AWS-managed key; 3,000 IOPS / 125 MiB/s defaults. In-host NVMe serials match the exact volume IDs; root is mounted, data disk remains raw and unmounted. No formatting or application initialization |
| SSM access | PASS: registered Online, agent 3.3.4793.0; two interactive sessions, including after restart; both closed. Official Amazon-signed portable client 1.2.896.0 used locally; no host SSH workaround |
| Network / public exposure | PASS for host scope: one ENI/EIP, only the new SG, inbound/outbound TCP 443 only, no IPv6 rule. Probes of 22/80/443/5432/3500/50001/18080 reached no listener from the test client. OS SSH listener exists but SG excludes public 22; no app/443 listener was deployed. Public TLS and container isolation remain untested |
| Instance metadata | PASS: IMDSv2 required, hop limit 2, IPv6 metadata and metadata tags disabled. In-host tokenless request returned 401; token-authenticated instance identity matched. Container-specific metadata confinement remains a later gate |
| Role / authority | PASS: only AmazonSSMManagedInstanceCore attached, no inline policies, EC2-only trust/profile binding. Policy simulations deny Platform role assumption and authorization API invocation. Existing PiiDevWorkloadRole trust digest unchanged |
| Persistence / power cycle | PASS: graceful stop confirmed; start confirmed with same EIP/volume IDs, SSM access and healthy host; final graceful stop confirmed. No force, hibernation, termination, detach or deletion |
| Application boundary | PASS: cloud-init done without errors, Docker absent, no application user data. No PIB service, credentials, programme, migration, private content or funding installed |

This is an **empty-host stop/start witness**, not proof of populated application
drain, financial reconciliation, data restoration, recurrence or serving recovery.

## Costs, limitations and next step

Conservative observed-state running-time bound: **10.13 minutes** across two boots,
within the approved maximum 24 running hours / 48 elapsed hours. Estimated cost to
final stop was **about $0.02 pre-tax**, including one $0.01 Cost Explorer request
allowance; this is resource-time arithmetic, not a final bill, and excludes unmeasured
transfer. No unexpected chargeable resource or credit mode was provisioned.

The actual Cost Explorer query succeeded but returned no matching `pib-dev` tag rows
and marked the period estimated. **That is not proof of zero charges.** Billing
ingestion/tag activation is unresolved, and the root volume lacks the Environment
allocation tag. No billing/tag configuration was changed to bypass this limitation.
Reconcile billed usage after ingestion; the raw query is retained privately.
[AWS documents billing delay and API pricing](https://docs.aws.amazon.com/cost-management/latest/userguide/ce-what-is.html).

While stopped, retained 80 GiB gp3 costs approximately **$7.30/month**, and one EIP
approximately **$3.65/month** on a 730-hour planning basis: **$10.95/month total**, or
roughly **$0.36/day**, before tax/credits and other usage. IPv4 billing continues
while stopped. [AWS IPv4 pricing](https://aws.amazon.com/vpc/pricing/).

Recommendation: **keep the host stopped and retain the EBS/EIP for the next approved
milestone**, reviewing retention within the trial's 48-hour window (8 November,
21:07 IST). No automatic restart, scheduled stop job or destructive cleanup was added;
the controlled completion stop has already happened. Seek separate cleanup approval
if the next milestone is delayed rather than retaining costs indefinitely.

Host-only blockers: none observed. Billing attribution remains pending. Application
delivery still requires approved #155 integration/CI, actual workload credentials and
metadata isolation, host storage/bootstrap/patching, DNS/TLS and Platform #763 release
acceptance. Those were not expanded into this trial. Populated-state operations and
funded execution remain separately blocked and unauthorized.
