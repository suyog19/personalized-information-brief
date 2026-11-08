"""Exact IAM bindings, live drift refusal, and a one-resource IaC projection."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

CLOUD = Path(__file__).resolve().parents[2] / "infra/cloud/pib-dev"
SPEC = importlib.util.spec_from_file_location("iam_preflight_test", CLOUD / "iam_preflight.py")
proposal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(proposal)


def baseline():
    trust = json.loads((CLOUD / "workload-trust-proposal.json").read_text())
    trust["Statement"].pop()
    return [
        {"Account": proposal.ACCOUNT, "Arn": f"arn:aws:iam::{proposal.ACCOUNT}:user/suyog-devops"},
        {"Arn": f"arn:aws:iam::{proposal.ACCOUNT}:role/{proposal.INSTANCE_ROLE}"},
        {
            "Arn": f"arn:aws:iam::{proposal.ACCOUNT}:role/{proposal.WORKLOAD_ROLE}",
            "AssumeRolePolicyDocument": trust,
        },
        [],
        ["arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"],
        [
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": "execute-api:Invoke",
                        "Resource": proposal.API_ARN,
                    }
                ],
            }
        ],
    ]


def test_live_baseline_is_a_proposal_not_an_applied_grant():
    result = proposal.compare(*baseline())
    assert result["permission_changes_applied"] is False
    assert result["new_actions"] == ["sts:AssumeRole"]


@pytest.mark.parametrize("mutation", ["remove-history-deny", "allow-values", "wildcard-role"])
def test_permission_proposal_cannot_omit_the_parameter_read_mitigation(
    monkeypatch, tmp_path, mutation
):
    policy = json.loads((CLOUD / "workload-role-proposal.json").read_text())
    trust = (CLOUD / "workload-trust-proposal.json").read_text()
    if mutation == "remove-history-deny":
        policy["Statement"][1]["Action"].remove("ssm:GetParameterHistory")
    elif mutation == "allow-values":
        policy["Statement"][1]["Effect"] = "Allow"
    else:
        policy["Statement"][0]["Resource"] = "*"
    (tmp_path / "workload-role-proposal.json").write_text(json.dumps(policy))
    (tmp_path / "workload-trust-proposal.json").write_text(trust)
    monkeypatch.setattr(proposal, "HERE", tmp_path)
    with pytest.raises(ValueError, match="reviewed scope"):
        proposal.compare(*baseline())


@pytest.mark.parametrize("mutation", ["account", "trust", "inline", "managed", "api"])
def test_live_drift_is_not_silently_overwritten(mutation):
    values = baseline()
    if mutation == "account":
        values[0]["Account"] = "000000000000"
    elif mutation == "trust":
        values[2]["AssumeRolePolicyDocument"]["Statement"].append({"Effect": "Deny"})
    elif mutation == "inline":
        values[3].append("unreviewed-policy")
    elif mutation == "managed":
        values[4].append("arn:aws:iam::aws:policy/AdministratorAccess")
    else:
        values[5][0]["Statement"][0]["Resource"] = "*"
    with pytest.raises(ValueError):
        proposal.compare(*values)


def test_cloudformation_projection_changes_only_the_existing_role_inline_policy():
    original = json.loads((CLOUD / "cloudformation/pib-dev-infrastructure.json").read_text())
    proposed = json.loads((CLOUD / "cloudformation/pib-dev-workload-proposal.json").read_text())
    expected = copy.deepcopy(original)
    expected["Resources"]["InstanceManagementRole"]["Properties"]["Policies"] = [
        {
            "PolicyName": proposal.POLICY_NAME,
            "PolicyDocument": json.loads((CLOUD / "workload-role-proposal.json").read_text()),
        }
    ]
    assert proposed == expected


def test_private_auth_changes_only_tls_authority_and_keeps_existing_route_contract():
    public = (CLOUD / "Caddyfile.consumer").read_text()
    expected = public.replace(
        "tls {\n        issuer acme {\n            disable_http_challenge\n        }\n    }",
        "tls internal",
    )
    assert (CLOUD / "Caddyfile.authenticated-private-consumer").read_text() == expected
