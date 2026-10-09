"""Live DEV-only SigV4 checks; never print signed headers or credential values."""

import argparse
import json

import httpx
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.session import Session

URL = "https://api-dev.suyogjoshi.com/internal/authorization/pii-v0.1"


def check(profile: str, payload: dict, expect_allowed: bool) -> tuple[int, bool]:
    session = Session(profile=profile)
    identity = session.create_client("sts", region_name="ap-south-1").get_caller_identity()
    role = (
        "PiiDevWorkloadRole/"
        if profile == "pii-dev-workload"
        else "AWSReservedSSO_PlatformDevPiiDeveloper_9d78d6f91471dafd/"
    )
    expected_arn = "arn:aws:sts::533267271027:assumed-role/" + role
    if identity["Account"] != "533267271027" or not identity["Arn"].startswith(expected_arn):
        raise RuntimeError("Unexpected AWS identity")
    credentials = session.get_credentials()
    if credentials is None:
        raise RuntimeError("Temporary credentials required")
    frozen = credentials.get_frozen_credentials()
    if not frozen.token:
        raise RuntimeError("Session credentials required")
    body = json.dumps(payload, separators=(",", ":")).encode()
    request = AWSRequest(
        method="POST", url=URL, data=body, headers={"Content-Type": "application/json"}
    )
    SigV4Auth(frozen, "execute-api", "ap-south-1").add_auth(request)
    response = httpx.post(URL, content=body, headers=dict(request.headers), timeout=15)
    try:
        decision = response.json()
    except ValueError:
        return response.status_code, False
    if expect_allowed:
        passed = (
            response.status_code == 200
            and decision.get("allowed") is True
            and decision.get("policy_version") == "pii-authorization-v0.1"
        )
    else:
        # Treat explicit application denial or gateway 403 as denial, never 5xx.
        passed = response.status_code == 403 or (
            response.status_code in (200, 400, 401, 422)
            and decision.get("allowed") is False
            and decision.get("policy_version") == "pii-authorization-v0.1"
        )
    return response.status_code, passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject-id", required=True, help="userId from authenticated DEV /me")
    parser.add_argument(
        "--action",
        choices=("pii.runtime.start", "pii.research.execute"),
        default="pii.runtime.start",
    )
    args = parser.parse_args()
    valid = {
        "schema_version": "pii-authorization-v0.1",
        "action": args.action,
        "principal": {"subject_id": args.subject_id, "tenant_id": None},
    }
    cases = [
        ("active-user", "pii-dev-workload", valid, True),
        ("malformed", "pii-dev-workload", {}, False),
        ("unsupported-action", "pii-dev-workload", {**valid, "action": "pii.unsupported"}, False),
        ("non-workload", "platform-dev-sso", valid, False),
        ("near-match", "pii-dev-workload", {**valid, "action": args.action + ".extra"}, False),
        (
            "missing-subject",
            "pii-dev-workload",
            {
                **valid,
                "principal": {"subject_id": "nonexistent-research-subject", "tenant_id": None},
            },
            False,
        ),
        (
            "tenant-denied",
            "pii-dev-workload",
            {**valid, "principal": {"subject_id": args.subject_id, "tenant_id": "unsupported"}},
            False,
        ),
    ]
    successful = True
    for label, profile, payload, expected in cases:
        try:
            status, passed = check(profile, payload, expected)
            print(f"{label}: HTTP {status}; {'PASS' if passed else 'FAIL'}")
        except Exception:
            # SDK/network exception text can include request details. Keep output bounded.
            passed = False
            print(f"{label}: ERROR (credentials, network or response); FAIL")
        successful = successful and passed
    return 0 if successful else 1


if __name__ == "__main__":
    raise SystemExit(main())
