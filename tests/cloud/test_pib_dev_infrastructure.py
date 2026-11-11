"""Mutation-based offline checks for proposed pib-dev CloudFormation controls.

Tests do not call AWS or prove CloudFormation/AWS runtime acceptance.
"""

import importlib.util
import json
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCATION = ROOT / "infra" / "cloud" / "pib-dev" / "cloudformation"
validator = LOCATION / "validate_offline.py"
spec = importlib.util.spec_from_file_location("pib_dev_cfn_validator", validator)
assert spec is not None and spec.loader is not None
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def template() -> dict:
    return json.loads((LOCATION / "pib-dev-infrastructure.json").read_text(encoding="utf-8"))


class PibDevIaCGuardrails(unittest.TestCase):
    def test_baseline_is_readable_and_owner_guardrails_hold(self) -> None:
        module.validate(template())

    def test_refuses_ssh_or_extra_public_listener(self) -> None:
        candidate = deepcopy(template())
        sg = candidate["Resources"]["DevIngressGroup"]["Properties"]
        sg["SecurityGroupIngress"].append(
            {"IpProtocol": "tcp", "FromPort": 22, "ToPort": 22, "CidrIp": "0.0.0.0/0"}
        )
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            module.validate(candidate)

    def test_refuses_more_expensive_instances_or_unlimited_credits(self) -> None:
        candidate = deepcopy(template())
        instance = candidate["Resources"]["DevInstance"]["Properties"]
        instance["InstanceType"] = "m7i.large"
        with self.assertRaises(ValueError):
            module.validate(candidate)
        instance["InstanceType"] = "t3a.large"
        instance["CreditSpecification"] = {"CPUCredits": "unlimited"}
        with self.assertRaises(ValueError):
            module.validate(candidate)

    def test_refuses_volatile_or_unencrypted_persistent_state(self) -> None:
        candidate = deepcopy(template())
        volume = candidate["Resources"]["DataVolume"]
        volume["DeletionPolicy"] = "Delete"
        with self.assertRaises(ValueError):
            module.validate(candidate)
        volume["DeletionPolicy"] = "Retain"
        volume["Properties"]["Encrypted"] = False
        with self.assertRaises(ValueError):
            module.validate(candidate)

    def test_refuses_imdsv1_and_second_ip(self) -> None:
        candidate = deepcopy(template())
        instance = candidate["Resources"]["DevInstance"]["Properties"]
        instance["MetadataOptions"]["HttpTokens"] = "optional"
        with self.assertRaises(ValueError):
            module.validate(candidate)
        instance["MetadataOptions"]["HttpTokens"] = "required"
        instance["NetworkInterfaces"][0]["AssociatePublicIpAddress"] = True
        with self.assertRaises(ValueError):
            module.validate(candidate)

    def test_refuses_platform_iam_grant_without_review(self) -> None:
        candidate = deepcopy(template())
        role = candidate["Resources"]["InstanceManagementRole"]["Properties"]
        role["Policies"] = [
            {
                "PolicyName": "premature-platform-access",
                "PolicyDocument": {
                    "Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]
                },
            }
        ]
        with self.assertRaises(ValueError):
            module.validate(candidate)

    def test_refuses_authority_and_attachment_rebinding(self) -> None:
        mutations = (
            ("InstanceProfile", "Roles", ["Administrator"]),
            ("DevInstance", "IamInstanceProfile", "unreviewed"),
            ("DataVolumeAttachment", "InstanceId", "i-unreviewed"),
            (
                "InstanceManagementRole",
                "ManagedPolicyArns",
                [{"Fn::Sub": "arbitrary:iam::aws:policy/AmazonSSMManagedInstanceCore"}],
            ),
        )
        for resource, field, value in mutations:
            with self.subTest(resource=resource, field=field):
                candidate = deepcopy(template())
                candidate["Resources"][resource]["Properties"][field] = value
                with self.assertRaises(ValueError):
                    module.validate(candidate)

    def test_refuses_unreviewed_services_and_userdata(self) -> None:
        candidate = deepcopy(template())
        candidate["Resources"]["UnapprovedDB"] = {"Type": "AWS::RDS::DBInstance", "Properties": {}}
        with self.assertRaises(ValueError):
            module.validate(candidate)
        candidate = deepcopy(template())
        candidate["Resources"]["DevInstance"]["Properties"]["UserData"] = "unsafe"
        with self.assertRaises(ValueError):
            module.validate(candidate)


if __name__ == "__main__":
    unittest.main()
