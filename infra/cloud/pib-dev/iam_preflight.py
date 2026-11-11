"""Read-only live comparison for the two-document PIB DEV IAM approval request."""

import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACCOUNT = "533267271027"
INSTANCE_ROLE = "pib-dev-InstanceManagementRole-bKxnsQHjYXwz"
WORKLOAD_ROLE = "PiiDevWorkloadRole"
POLICY_NAME = "PibDevAssumeWorkloadOnly"
PARAMETER_VALUE_READS = [
    "ssm:GetParameter",
    "ssm:GetParameters",
    "ssm:GetParametersByPath",
    "ssm:GetParameterHistory",
]
API_ARN = (
    "arn:aws:execute-api:ap-south-1:533267271027:"
    "xcq9lacaj4/$default/POST/internal/authorization/pii-v0.1"
)


def digest(document) -> str:
    return hashlib.sha256(
        json.dumps(document, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def compare(identity, instance, workload, inline, attached, workload_policies) -> dict:
    proposed_trust = json.loads((HERE / "workload-trust-proposal.json").read_text())
    proposed_policy = json.loads((HERE / "workload-role-proposal.json").read_text())
    if (
        proposed_policy
        != {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "AssumeExistingPiiDevWorkloadOnly",
                    "Effect": "Allow",
                    "Action": "sts:AssumeRole",
                    "Resource": f"arn:aws:iam::{ACCOUNT}:role/{WORKLOAD_ROLE}",
                },
                {
                    "Sid": "DenyParameterStoreValueReads",
                    "Effect": "Deny",
                    "Action": PARAMETER_VALUE_READS,
                    "Resource": "*",
                },
            ],
        }
        or len(proposed_trust["Statement"]) != 2
        or proposed_trust["Statement"][-1]
        != {
            "Sid": "TrustPibDevInstanceOnly",
            "Effect": "Allow",
            "Action": "sts:AssumeRole",
            "Principal": {"AWS": f"arn:aws:iam::{ACCOUNT}:role/{INSTANCE_ROLE}"},
        }
    ):
        raise ValueError("Proposed permission/trust delta differs from the reviewed scope")
    baseline_trust = {**proposed_trust, "Statement": proposed_trust["Statement"][:-1]}
    if (
        identity["Account"] != ACCOUNT
        or identity["Arn"] != f"arn:aws:iam::{ACCOUNT}:user/suyog-devops"
    ):
        raise ValueError("Provisioning identity changed; review required")
    if (
        workload["Arn"] != f"arn:aws:iam::{ACCOUNT}:role/{WORKLOAD_ROLE}"
        or instance["Arn"] != f"arn:aws:iam::{ACCOUNT}:role/{INSTANCE_ROLE}"
    ):
        raise ValueError("Live role binding changed")
    if workload["AssumeRolePolicyDocument"] != baseline_trust:
        raise ValueError("Workload trust drifted; never overwrite another collaborator's changes")
    if inline or attached != ["arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"]:
        raise ValueError("Instance permissions changed; review required")
    statements = [s for policy in workload_policies for s in policy["Statement"]]
    if len(statements) != 1:
        raise ValueError("Workload permissions changed")
    statement = statements[0]
    if (
        statement.get("Effect") != "Allow"
        or statement.get("Action") not in ("execute-api:Invoke", ["execute-api:Invoke"])
        or statement.get("Resource") not in (API_ARN, [API_ARN])
    ):
        raise ValueError("Existing DEV API permission binding changed")
    return {
        "account": ACCOUNT,
        "region": "ap-south-1",
        "operator": identity["Arn"],
        "instance_role_arn": instance["Arn"],
        "workload_role_arn": workload["Arn"],
        "live_trust_sha256": digest(baseline_trust),
        "proposed_trust_sha256": digest(proposed_trust),
        "proposed_inline_sha256": digest(proposed_policy),
        "inline_policy_name": POLICY_NAME,
        "existing_workload_permissions_sha256": digest(workload_policies),
        "new_actions": ["sts:AssumeRole"],
        "new_trusted_principals": [instance["Arn"]],
        "permission_changes_applied": False,
    }


def aws(service: str, operation: str, **parameters):
    command = [
        "aws",
        service,
        operation,
        "--profile",
        "default",
        "--region",
        "ap-south-1",
        "--no-cli-pager",
        "--output",
        "json",
    ]
    if parameters:
        command += ["--cli-input-json", json.dumps(parameters)]
    return json.loads(subprocess.check_output(command, text=True))


def main():
    identity = aws("sts", "get-caller-identity")
    instance = aws("iam", "get-role", RoleName=INSTANCE_ROLE)["Role"]
    workload = aws("iam", "get-role", RoleName=WORKLOAD_ROLE)["Role"]
    inline = aws("iam", "list-role-policies", RoleName=INSTANCE_ROLE)["PolicyNames"]
    attached = [
        p["PolicyArn"]
        for p in aws("iam", "list-attached-role-policies", RoleName=INSTANCE_ROLE)[
            "AttachedPolicies"
        ]
    ]
    documents = []
    for name in aws("iam", "list-role-policies", RoleName=WORKLOAD_ROLE)["PolicyNames"]:
        documents.append(
            aws("iam", "get-role-policy", RoleName=WORKLOAD_ROLE, PolicyName=name)["PolicyDocument"]
        )
    for policy in aws("iam", "list-attached-role-policies", RoleName=WORKLOAD_ROLE)[
        "AttachedPolicies"
    ]:
        version = aws("iam", "get-policy", PolicyArn=policy["PolicyArn"])["Policy"][
            "DefaultVersionId"
        ]
        documents.append(
            aws("iam", "get-policy-version", PolicyArn=policy["PolicyArn"], VersionId=version)[
                "PolicyVersion"
            ]["Document"]
        )
    result = compare(identity, instance, workload, inline, attached, documents)
    original = json.loads((HERE / "cloudformation/pib-dev-infrastructure.json").read_text())
    live_template = aws(
        "cloudformation", "get-template", StackName="pib-dev", TemplateStage="Original"
    )["TemplateBody"]
    if isinstance(live_template, str):
        live_template = json.loads(live_template)
    if live_template != original:
        raise ValueError("Live CloudFormation template drifted; no change set may be executed")
    resources = {
        r["LogicalResourceId"]: r["PhysicalResourceId"]
        for r in aws("cloudformation", "describe-stack-resources", StackName="pib-dev")[
            "StackResources"
        ]
    }
    if (
        resources["InstanceManagementRole"] != INSTANCE_ROLE
        or resources["DevInstance"] != "i-0c486f7aa13ee4121"
    ):
        raise ValueError("Live stack resource bindings changed")
    result["live_template_sha256"] = digest(live_template)
    result["proposed_template_file_sha256"] = hashlib.sha256(
        (HERE / "cloudformation/pib-dev-workload-proposal.json").read_bytes()
    ).hexdigest()
    result["expected_cloudformation_changes"] = [
        "Modify InstanceManagementRole.Policies; no replacement or other resource change"
    ]
    result["current_stack_resources"] = resources
    # Simulation concerns only the proposed additional instance policy, not trust
    # acceptance or live STS/Platform delivery. Those remain post-approval checks.
    policy = (HERE / "workload-role-proposal.json").read_text()
    decisions = aws(
        "iam",
        "simulate-custom-policy",
        PolicyInputList=[policy],
        ActionNames=["sts:AssumeRole", "iam:PutRolePolicy", "execute-api:Invoke"],
        ResourceArns=[workload["Arn"], f"arn:aws:iam::{ACCOUNT}:role/UnrelatedRole", API_ARN],
    )["EvaluationResults"]
    for decision in decisions:
        for resource in decision.get("ResourceSpecificResults") or [decision]:
            allowed = (
                decision["EvalActionName"] == "sts:AssumeRole"
                and resource["EvalResourceName"] == workload["Arn"]
            )
            actual = resource.get("EvalResourceDecision", decision["EvalDecision"])
            if (actual == "allowed") != allowed or resource.get("MissingContextValues"):
                raise ValueError("Unexpected policy simulation decision")
    result["simulation_cases"] = sum(
        len(d.get("ResourceSpecificResults") or [d]) for d in decisions
    )
    # Test the effective combination, including every existing SSM core action.
    # No parameter values or session channel data are requested by simulation.
    ssm_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
    ssm_version = aws("iam", "get-policy", PolicyArn=ssm_arn)["Policy"]["DefaultVersionId"]
    ssm_policy = aws("iam", "get-policy-version", PolicyArn=ssm_arn, VersionId=ssm_version)[
        "PolicyVersion"
    ]["Document"]
    management = sorted(
        {action for s in ssm_policy["Statement"] for action in s["Action"]}
        - set(PARAMETER_VALUE_READS)
    )
    effective = aws(
        "iam",
        "simulate-custom-policy",
        PolicyInputList=[json.dumps(ssm_policy), policy],
        ActionNames=[*PARAMETER_VALUE_READS, *management],
        # SSM channel/inventory actions have no resource-level authorization.
        ResourceArns=["*"],
    )["EvaluationResults"]
    if len(effective) != len(PARAMETER_VALUE_READS) + len(management):
        raise ValueError("Incomplete combined SSM policy simulation")
    for decision in effective:
        expected = (
            "explicitDeny" if decision["EvalActionName"] in PARAMETER_VALUE_READS else "allowed"
        )
        if decision["EvalDecision"] != expected or decision.get("MissingContextValues"):
            raise ValueError("SSM management/value-read separation failed")
    result["parameter_value_reads_explicitly_denied"] = PARAMETER_VALUE_READS
    result["ssm_management_actions_preserved"] = management
    result["ssm_effective_simulation_cases"] = len(effective)
    result["ssm_managed_policy_sha256"] = digest(ssm_policy)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
