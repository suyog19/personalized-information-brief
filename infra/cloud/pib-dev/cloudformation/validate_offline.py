"""Offline safety checks for the proposed pib-dev CloudFormation stack.

Does not contact AWS, apply a stack, or prove template-schema correctness.
"""

import json
from pathlib import Path

TEMPLATE = Path(__file__).with_name("pib-dev-infrastructure.json")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError("PIB_DEV_TEMPLATE_BLOCKED: " + message)


def validate(data: dict) -> None:
    resources = data.get("Resources")
    require(isinstance(resources, dict), "missing resources")
    by_type = [item.get("Type") for item in resources.values()]
    expected = {
        "AWS::EC2::SecurityGroup",
        "AWS::IAM::Role",
        "AWS::IAM::InstanceProfile",
        "AWS::EC2::Instance",
        "AWS::EC2::Volume",
        "AWS::EC2::VolumeAttachment",
        "AWS::EC2::EIP",
        "AWS::EC2::EIPAssociation",
    }
    require(
        set(by_type) == expected and len(by_type) == len(expected),
        "unexpected or duplicated infrastructure resource",
    )
    ec2 = resources["DevInstance"]["Properties"]
    require(
        ec2.get("IamInstanceProfile") == {"Ref": "InstanceProfile"},
        "instance profile binding changed",
    )
    require(
        resources["InstanceProfile"]["Properties"].get("Roles")
        == [{"Ref": "InstanceManagementRole"}],
        "profile role binding changed",
    )
    require(
        resources["DataVolumeAttachment"]["Properties"]
        == {
            "Device": {"Ref": "DataDeviceName"},
            "InstanceId": {"Ref": "DevInstance"},
            "VolumeId": {"Ref": "DataVolume"},
        },
        "data volume attachment changed",
    )
    require(
        resources["StableAddressAssociation"]["Properties"]
        == {
            "AllocationId": {"Fn::GetAtt": ["StableAddress", "AllocationId"]},
            "InstanceId": {"Ref": "DevInstance"},
        },
        "public address binding changed",
    )
    require(ec2.get("InstanceType") == "t3a.large", "unexpected instance capacity/cost")
    require(ec2.get("DisableApiTermination") is True, "termination protection absent")
    require(ec2.get("InstanceInitiatedShutdownBehavior") == "stop", "unexpected shutdown behavior")
    require(
        ec2.get("CreditSpecification") == {"CPUCredits": "standard"},
        "unexpected unlimited CPU-credit exposure",
    )
    metadata = ec2.get("MetadataOptions", {})
    require(metadata.get("HttpTokens") == "required", "IMDSv2 required")
    require(
        metadata.get("HttpPutResponseHopLimit") == 2,
        "Docker metadata hop setting changed; review role access",
    )
    require(metadata.get("InstanceMetadataTags") == "disabled", "metadata tags must not be exposed")
    require(
        "UserData" not in ec2 and "KeyName" not in ec2, "unreviewed user-data or SSH-key bootstrap"
    )
    interface = ec2.get("NetworkInterfaces")
    require(
        isinstance(interface, list) and len(interface) == 1,
        "exactly one network interface required",
    )
    require(
        interface[0].get("AssociatePublicIpAddress") is False,
        "unexpected automatically assigned public IP",
    )
    require(interface[0].get("DeviceIndex") == "0", "unexpected secondary network interface")
    require(
        interface[0].get("GroupSet") == [{"Ref": "DevIngressGroup"}]
        and interface[0].get("SubnetId") == {"Ref": "PublicSubnetId"},
        "network security boundary changed",
    )
    block = ec2.get("BlockDeviceMappings")
    require(isinstance(block, list) and len(block) == 1, "unexpected root devices")
    root = block[0].get("Ebs", {})
    require(
        root.get("Encrypted") is True
        and root.get("VolumeType") == "gp3"
        and root.get("VolumeSize") == 30,
        "encrypted 30-GiB root required",
    )
    require(root.get("DeleteOnTermination") is True, "root-volume lifecycle changed")
    data_resource = resources["DataVolume"]
    data_props = data_resource["Properties"]
    require(
        data_resource.get("DeletionPolicy") == "Retain"
        and data_resource.get("UpdateReplacePolicy") == "Retain",
        "persistent data must be retained",
    )
    require(
        data_props.get("Encrypted") is True
        and data_props.get("Size") == 50
        and data_props.get("VolumeType") == "gp3",
        "encrypted 50-GiB data required",
    )
    sg = resources["DevIngressGroup"]["Properties"]
    ingress = sg.get("SecurityGroupIngress", [])
    require(
        len(ingress) == 1
        and ingress[0].get("FromPort") == 443
        and ingress[0].get("ToPort") == 443
        and ingress[0].get("IpProtocol") == "tcp",
        "public ingress must be HTTPS only",
    )
    egress = sg.get("SecurityGroupEgress", [])
    require(
        len(egress) == 1
        and egress[0].get("IpProtocol") == "tcp"
        and egress[0].get("CidrIp") == "0.0.0.0/0",
        "egress protocol boundary changed",
    )
    require(
        len(egress) == 1 and egress[0].get("FromPort") == 443 and egress[0].get("ToPort") == 443,
        "outbound should be scoped to TLS until reviewed",
    )
    role = resources["InstanceManagementRole"]["Properties"]
    require(
        "Policies" not in role and "PermissionsBoundary" not in role, "unreviewed IAM policy change"
    )
    arns = role.get("ManagedPolicyArns", [])
    require(
        arns == [{"Fn::Sub": "arn:${AWS::Partition}:iam::aws:policy/AmazonSSMManagedInstanceCore"}],
        "only baseline SSM instance policy permitted",
    )
    require(
        role.get("AssumeRolePolicyDocument", {}).get("Statement")
        == [
            {
                "Effect": "Allow",
                "Principal": {"Service": "ec2.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
        "unexpected role trust",
    )
    required = {"ExistingVpcId", "PublicSubnetId", "UbuntuAmiId", "AmiRootDeviceName"}
    params = data.get("Parameters", {})
    require(
        required.issubset(params) and all("Default" not in params[key] for key in required),
        "VPC, subnet, AMI and root device require explicit selection",
    )


def main() -> None:
    validate(json.loads(TEMPLATE.read_text(encoding="utf-8")))
    print("pib-dev CloudFormation offline guardrails: PASS; AWS not contacted")


if __name__ == "__main__":
    main()
