# PIB DEV AWS infrastructure-as-code plan v0.1

Status: **NON-APPLIED PLAN**; no resources, permissions, DNS, certificates, or bills created by this documentation. Architecture: [pib-dev-ec2-architecture-v0.1.md](pib-dev-ec2-architecture-v0.1.md).

## IaC direction

Prefer **CloudFormation** for a small, stand-alone PIB DEV stack: it matches existing suyogjoshi-platform tooling, while avoiding shared-stack coupling. Do not modify the Platform DEV/PROD SAM stack merely to provision a VM.

CloudFormation should be reviewed via template validation, static policy analysis and change-set inspection **without executing the change set**. Obtain separate owner approval before applying.

### Inventory and planned resources

- One x86-64 EC2 t3a.large, Ubuntu LTS with vetted AMI ID **resolved in ap-south-1 at deployment time**, tagged project=pib, environment=dev, purpose=on-demand-runtime; no guessed AMI.
- Two encrypted gp3 EBS volumes: root 30 GiB, data 50 GiB, explicit deletion/preservation policy. Private application data must live on data volume; verify mount and identity before Docker starts.
- One **retained Elastic IP** for stable public DNS across stop/start. Its hourly cost continues while the machine is stopped. Only one public IPv4 address.
- Use a suitable **existing** Mumbai VPC/subnet only after network/privacy inspection; no new billable NAT Gateway or load balancer. Public subnet is acceptable for the HTTPS ingress, with the security group restricted to TCP 443 and TCP 80 only when needed for ACME/redirect.
- No public TCP 22, DB, Dapr, Docker daemon, metrics, or internal API ingress; egress limited as practicable while allowing SSM endpoints, Platform DEV IAM, model/search providers and CA renewal.
- IAM instance profile with SSM minimum required access and a narrowly scoped **workload authorization path**. Do not grant admin rights, wildcard execute-api, PROD actions or EC2 resource mutations to application code.
- SSM Agent, instance management and session-access policy; prove operator connection and loopback Admin tunnel with **no public SSH**.
- No static access keys in EC2 user data, CloudFormation parameters, outputs, logs or container env. Install dependencies from reviewed/pinned sources.
- Route 53 DNS record only if zone is actually owned in Route 53; otherwise document the existing DNS provider workflow. Domain candidate: pib-dev.suyogjoshi.com. No DNS change until owner-approved rollout.
- Caddy certificate state on persistent storage and verified issuance/renewal after stop/start.
- Avoid RDS, ECS/EKS, ALB, NAT Gateway, new VPC endpoints solely for this DEV host, or dedicated managed database unless measured need justifies their incremental cost.

### IAM issue requiring explicit independent review

Existing PIB trust policy at infra/aws/dev/pii-workload-trust.json trusts a named AWS SSO role; it **does not grant** a new EC2 instance profile automatic access to PiiDevWorkloadRole.

Implementation must choose and test a minimal design: authorize the EC2 instance role to assume a tightly scoped workload role under a revised **exact-principal trust policy**, or integrate an equivalent approved exact-role policy at the Platform authorization endpoint. Either option is security-sensitive and requires separate review/approval and real DENY/PASS tests. Never simply attach a broad API policy and assume the Platform's principal checks will accept it.

The local dev.py/compose.yaml credential path explicitly disables instance metadata and expects injected developer credentials. Cloud-specific packaging must use refreshable instance credentials and verify expiry/refresh during a real workflow. It must not weaken current local security defaults.

### Cost control

- Compute on-demand only; start/stop manually first. Persistent EBS + Elastic IP create a **nonzero stopped-state floor**.
- Planning scenario: 176 instance-hours per month; 80 GiB EBS plus 730-hour Elastic IP. Prior rough target **~USD 20/month pre-tax and excluding backup, data transfer, monitoring and surplus T3 CPU credits**. This is **not a quote**; verify current Mumbai prices and taxes immediately before approval.
- Separate cost tags on EBS/EIP/EC2/snapshots, AWS Budget alerts on incremental PIB spend; alerts do not enforce a hard budget.
- Watch CPU-credit balance and surplus credit charges, since 2-vCPU burstable instances are not unlimited sustained compute.
- Log retention short and privacy-compliant. Snapshot retention finite and owner-selected; measure stored changed blocks, not 50 GiB billed assumption.
- Record baseline from Cost Explorer after both orchestrators actually retire. Savings are not realized before stopped/terminated resources cease billing.

### Apply-stage gates (not authorized by this plan)

1. Old orchestrator retirement verified or account-level overlap budget approved.
2. Security-reviewed IAM trust changes, network threat model, domain/TLS ownership.
3. On-host backup and data recovery design reviewed; keys restored in isolated tests.
4. Cloud packaging and /browser route tests passed; protected Platform #763 and PIB #155 sequencing resolved.
5. Owner approves exact AWS change set, recurring spend ceiling, DNS and EC2 rollout.
6. No real paid provider calls without separate bounded programme/campaign authorization.

### AWS documentation used for assumptions

- SSM instance permissions: https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-getting-started-instance-profile.html
- Stopped EC2/EBS persistence: https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-lifecycle.html
- Public IPv4 in-use/idle billing: https://aws.amazon.com/vpc/pricing/
- T3a/CPU credits: https://aws.amazon.com/ec2/instance-types/t3/
