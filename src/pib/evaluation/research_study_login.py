"""Local hidden OTP login and stdin-only preflight/study dispatch. No default HTTP."""

import argparse
import getpass
import json
import re
import subprocess
import sys
from collections.abc import Callable

import httpx

from pib.evaluation.research_live_study import PRIVATE, ROOT, StudyStop


def login(
    client: httpx.Client,
    email: str,
    prompt: Callable[[str], str] = getpass.getpass,
    *,
    request_otp: bool = True,
) -> str:
    if len(email) > 254 or not re.fullmatch(
        r"[^\s@\x00-\x1f\x7f]+@[^\s@\x00-\x1f\x7f]+\.[^\s@\x00-\x1f\x7f]+", email
    ):
        raise StudyStop("Provide an explicit bounded valid owner email without control characters.")
    try:
        if request_otp:
            requested = client.post("/auth/otp/request", json={"emailId": email})
            if requested.status_code != 202:
                raise StudyStop("OTP request failed; no automatic retry or paid dispatch.")
        otp = prompt("Owner email OTP (hidden, memory only): ").strip()
        if not re.fullmatch(r"[0-9]{6}", otp):
            raise StudyStop("A six-digit owner OTP is required; no verification retry.")
        verified = client.post("/auth/otp/verify", json={"emailId": email, "otp": otp})
        otp = ""
        if verified.status_code != 200:
            raise StudyStop("OTP verification failed; no automatic retry or paid dispatch.")
        token = verified.json()["accessToken"]
        if not isinstance(token, str) or not token or len(token) > 8192 or "\n" in token:
            raise StudyStop("Login returned no valid owner bearer; no paid dispatch.")
        return token
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        raise StudyStop("Owner login unavailable; no credentials printed or retry.") from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--otp-already-requested", action="store_true")
    parser.add_argument("--dispatch", action="store_true")
    args, forwarded = parser.parse_known_args()
    command = [sys.executable, "-m", "pib.evaluation.research_live_study", *forwarded]
    if not args.dispatch:
        planned = subprocess.run(command, cwd=ROOT, check=False)
        raise SystemExit(planned.returncode)
    if not sys.stdin.isatty():
        raise StudyStop("OTP login requires an interactive local console for hidden input.")
    with httpx.Client(
        base_url="https://api-dev.suyogjoshi.com",
        trust_env=False,
        follow_redirects=False,
        timeout=30,
    ) as client:
        token = login(client, args.email, request_otp=not args.otp_already_requested)
    # The constant command reads a token from stdin; credentials never enter argv/env.
    preflight_command = (
        "$ErrorActionPreference='Stop'; "
        "$session=ConvertTo-SecureString ([Console]::In.ReadLine()) -AsPlainText -Force; "
        "& ./scripts/local-dev.ps1 research-preflight -BearerSession $session"
    )
    try:
        checked = subprocess.run(
            ["powershell", "-NoProfile", "-Command", preflight_command],
            cwd=ROOT,
            input=token + "\n",
            text=True,
            capture_output=True,
            check=False,
        )
        if checked.returncode != 0:
            raise StudyStop("Signed preflight failed; captured diagnostics withheld, no dispatch.")
        proof = json.loads(checked.stdout)
        if proof.get("passed") is not True or token in checked.stdout:
            raise StudyStop("Signed preflight did not pass; no study dispatch.")
        path = PRIVATE / "acceptance/integrated-study-preflight.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(proof, indent=2), encoding="utf-8")
        result = subprocess.run(
            [*command, "--dispatch", "--preflight", str(path)],
            cwd=ROOT,
            input=token + "\n",
            text=True,
            check=False,
        )
        raise SystemExit(result.returncode)
    finally:
        token = ""


if __name__ == "__main__":
    try:
        main()
    except StudyStop as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from None
    except Exception:
        print(
            "Login/study stopped safely; no credentials printed or automatic retry.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
