**Current execution status:** the exact reviewed template was applied under separate
owner authorization for the [host-only trial](../../../../docs/deployment/pib-dev-host-trial-report-20261106.md).
The SSM-only role/template is unchanged by [Phase 2](../../../../docs/deployment/pib-dev-phase2-report-20261106.md).
The original proposal below is historical and grants no additional authorization.

# pib-dev â€” CloudFormation infrastructure proposal (NOT APPLIED)

**DRAFT ONLY.** This template is for source review and offline validation. It does not authorize any AWS provisioning, deployment or paid execution.

Related: PIB design PR #156, consumer/admin edge PR #157, backend runtime PR #158. Authentication depends on PIB PR #155 and Platform PR #763.

## Proposed resources, if a future exact changeset is separately approved

- One on-demand EC2 t3a.large in Mumbai, environment and EC2 Name: pib-dev.
- An explicitly chosen reviewed Ubuntu LTS x86-64 AMI and verified AMI root-device name; no guessed ID.
- 30 GiB encrypted gp3 root EBS (delete on termination) and 50 GiB encrypted gp3 data EBS (retain on stack deletion/replacement).
- Single Elastic IP; disable separate automatic public IPv4 assignment.
- Public security-group ingress TCP 443 only; outgoing TCP 443. No public SSH, Admin, PostgreSQL, Dapr, Docker or backend control ports.
- Instance role for AWS Systems Manager only (AmazonSSMManagedInstanceCore). The PIB authorization role and trust policy are deliberately **not granted** here.
- IMDSv2 required, metadata tags disabled, hop limit 2 (needs separate Docker/role threat review); EC2 API termination protection enabled.
- Standard burstable CPU credits (no unlimited overage by default). Benchmark capacity and credits under real workload.
- No NAT Gateway, RDS, load balancer, Kubernetes, VPC, backend deployment or event scheduler.

## This does NOT provide

No DNS, TLS certificate, Docker, migration, user/admin frontend, safe shutdown, keys, initial EBS formatting, snapshot/backups, Platform role trust, IAM rollout or funded research. An EC2 instance would initially start with an empty additional data volume and an unconfigured application. This is intentional.

## Offline validation commands (no AWS calls)

From repository root:

    python infra/cloud/pib-dev/cloudformation/validate_offline.py
    python -m unittest discover -s tests/cloud -p test_pib_dev_infrastructure.py -v

These guardrails parse JSON and reject common security/cost regressions. They do **not** prove AWS CloudFormation schema correctness. The eventual reviewer must run AWS CloudFormation ValidateTemplate and inspect an approved **non-executing** changeset; executing it requires separate owner approval. The Platform DEV shared-stack preview that Chhotu is preparing does **not** authorize changes to this PIB infrastructure.

## Explicit deployment prerequisites

1. Confirm the old orchestrator retirement and actual AWS cost baseline; estimated savings are not yet billed/verified.
2. Identify existing Mumbai VPC/subnet and verify same VPC, Internet Gateway default route, public 443 reachability, NACLs, AZ t3a.large capacity, SSM Agent and authorized management access. The template does not enforce these relationships.
3. Select a verified current Ubuntu LTS amd64 AMI and inspect its actual root device name. Avoid an untrusted AMI or speculative ID.
4. Obtain separate security review of precise Platform IAM workload-role trust and SigV4 permissions for EC2. The initial instance role permits SSM management only. Never copy developer SSO tokens.
5. Review IMDSv2 hop limit 2, the additional Docker-container metadata reachability and least-privilege workload isolation before adding application permissions.
6. Confirm DNS authority for pib-dev.suyogjoshi.com, Caddy certificate issuance/renewal over 443 (TLS-ALPN where appropriate), and secure fixed host/scheme reverse proxy. If port 80 is required, propose a separate reviewed change.
7. Treat the EBS data volume as brand new/empty until an approved one-time formatting/provisioning ceremony; do not mistake the requested Linux device name for the actual NVMe mount identifier. Preserve installation identity, matching secret key, Postgres, Dapr, and finance state.
8. Prove isolated backup restoration and fail-closed state continuity before any research or stop/start automation.
9. Keep public User sign-in authenticated, Admin private to SSM tunnel, and backend/internal services inaccessible from the Internet.
10. Do not schedule unconditional StopInstances. Application-aware drain and outstanding-operation/ledger reconciliation are mandatory.

## Operational/cost hazards

- Instance termination protection intentionally makes deletion a separately reviewed action.
- The 50-GiB data volume is retained through stack deletion or replacement and remains chargeable until explicitly deleted after data-protection review.
- EBS and the retained Elastic IP incur charges even while the EC2 is stopped. The public sign-in is offline while stopped.
- Standard burst credits reduce the risk of surprise T3a surplus charges, but may reduce performance under sustained CPU load.
- Egress currently allows HTTPS only; base Ubuntu package sources, DNS, SSM and Caddy ACME paths must be checked on the chosen AMI/network before any real rollout.
- This template deliberately avoids extra user-data scripts that might mutate AWS or private state merely through instance launch.

## AWS documentation checked

- https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ec2-instance.html
- https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ec2-volumeattachment.html
- https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-ec2-eipassociation.html
- https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-properties-ec2-instance-networkinterface.html
- https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-getting-started-instance-profile.html

## Release gate

No AWS apply, role/trust policy change, DNS update, data migration, CI deployment, live funded calls, or merge has been authorized. The runtime/ingress drafts still require Docker/Caddy and Linux tests and independent review before any claim of deployment readiness.
