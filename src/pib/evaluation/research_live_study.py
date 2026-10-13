"""Bounded operator study through the real Product API; token enters stdin only.

Default invocation prints a plan and dispatches nothing. ``--dispatch`` requires a
fresh successful signed-IAM preflight, the selected approved configuration/ledger,
and a current owner bearer on stdin. No mutations are retried. Clarification stops
for the owner's normal browser response; ``--resume`` then polls the same item.
Private journals/exports contain no bearer and must be purged by retention_until.
This creates execution evidence, not independent source audits or user acceptance.
"""

import argparse
import json
import math
import os
import re
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlsplit

import httpx

from pib.evaluation.research_study import (
    ResearchStudyBinding,
    ResearchStudyCase,
    ResearchStudyExport,
    ResearchStudyManifest,
    text_fingerprint,
)
from pib.identity.models import Principal
from pib.persistence.research_execution import ResearchProgram
from pib.runtime.policy import fingerprint

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = ROOT / "local-dev-private"
MANIFESTS = {
    "baseline": ROOT / "evals/research/iteration0-licensed-dev-study-v0.1.json",
    "retest": ROOT / "evals/research/iteration0-licensed-dev-study-v0.1.json",
    "validation": ROOT / "evals/research/iteration0-licensed-validation-study-v0.1.json",
}
TERMINAL = {"COMPLETED", "FAILED", "CANCELLED", "SUPERSEDED", "REVOKED"}


class StudyStop(Exception):
    """Safe public reason only; never wrap raw HTTP/provider output."""


def read_json(path: Path, max_bytes: int = 5_000_000) -> dict[str, Any]:
    if path.stat().st_size > max_bytes:
        raise StudyStop("Private input exceeds its bound.")
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise StudyStop("Private input must be a JSON object.")
    return value


def private_path(path: Path) -> Path:
    resolved = path.resolve()
    if not resolved.is_relative_to(PRIVATE.resolve()):
        raise StudyStop("Study output must remain under ignored local-dev-private storage.")
    return resolved


@contextmanager
def operator_lock(output: Path) -> Iterator[None]:
    output = private_path(output)
    output.mkdir(parents=True, exist_ok=True)
    path = output / ".operator.lock"
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise StudyStop(
            "Operator lock exists; reconcile its process before another dispatch."
        ) from None
    try:
        os.write(descriptor, str(os.getpid()).encode("ascii"))
        yield
    finally:
        os.close(descriptor)
        path.unlink()


def validate_base_url(value: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
        or parsed.path not in {"", "/"}
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parsed.scheme not in {"http", "https"}
    ):
        raise StudyStop("The owner bearer may only be sent to the explicit local PIB API.")
    return value.rstrip("/")


def approved_program(configuration: Path) -> ResearchProgram:
    program = ResearchProgram.model_validate(read_json(configuration, 131072)["program"])
    if (
        program.approved_budget_usd != 28
        or program.uat_reserve_usd != 6
        or program.limits.max_cost_usd != 1.4
        or program.limits.max_attempts != 1
        or not program.approval_ref.strip()
        or program.expires_at <= datetime.now(UTC)
    ):
        raise StudyStop(
            "The configured Research envelope must be the approved 28/6/1.40 programme."
        )
    return program


def formation_budget(path: Path, approval_ref: str) -> dict[str, Any]:
    ledger = read_json(path)
    costs = [call["charged_usd"] for call in ledger["calls"]]
    if (
        ledger.get("approval_ref") != approval_ref
        or ledger.get("max_usd") != 2
        or ledger.get("max_calls") != 60
        or any(
            isinstance(cost, bool)
            or not isinstance(cost, (int, float))
            or not math.isfinite(cost)
            or cost < 0
            for cost in costs
        )
        or sum(costs) >= 2
        or len(costs) >= 60
    ):
        raise StudyStop("The selected fresh Agent #1 ledger is not approved or is exhausted.")
    return {"charged_or_reserved_usd": sum(costs), "used_calls": len(costs)}


def validate_preflight(
    proof: dict[str, Any],
    program: ResearchProgram,
    owner_hash: str,
    *,
    now: datetime | None = None,
) -> None:
    now = now or datetime.now(UTC)
    checked = datetime.fromisoformat(proof["checked_at"].replace("Z", "+00:00"))
    age = (now - checked).total_seconds()
    local = proof.get("local_formation_budget") or {}
    if (
        proof.get("schema_version") != "research-preflight-v0.1"
        or proof.get("passed") is not True
        or age < 0
        or age > 900
        or proof.get("owner_hash") != owner_hash
        or proof.get("program_ref") != program.program_ref
        or proof.get("program_fingerprint") != fingerprint(program.model_dump(mode="json"))
        or local.get("approval_ref") != program.approval_ref
        or local.get("max_usd") != 2
        or local.get("max_calls") != 60
        or local.get("selected_path_hash")
        != fingerprint("/acceptance/integrated-iteration0-agent1-budget.json")
        or not proof.get("checks")
        or not all(value is True for value in proof["checks"].values())
        or set(proof.get("iam", {}))
        != {"research_allow", "context_allow", "research_deny", "context_deny"}
        or not all(value.get("passed") is True for value in proof["iam"].values())
    ):
        raise StudyStop(
            "Fresh signed allow/deny and exact programme/formation-ledger preflight required."
        )


class LiveStudy:
    def __init__(
        self,
        *,
        client: httpx.Client,
        bearer: str,
        output: Path,
        manifest: ResearchStudyManifest,
        mode: Literal["baseline", "retest", "validation"],
        program: ResearchProgram,
        owner_hash: str,
        formation_ledger: Path,
        proof: dict[str, Any],
        resume: bool = False,
        baseline: dict[str, Any] | None = None,
        timeout_seconds: int = 1800,
    ) -> None:
        self.client, self.bearer, self.output = client, bearer, private_path(output)
        self.manifest, self.mode, self.program = manifest, mode, program
        self.formation_ledger, self.proof, self.owner_hash = formation_ledger, proof, owner_hash
        self.timeout_seconds = timeout_seconds
        self.baseline = baseline
        self.path = self.output / "journal.json"
        manifest_hash = fingerprint(manifest.model_dump(mode="json"))
        if self.path.exists():
            if not resume:
                raise StudyStop(
                    "Existing journal requires explicit --resume; no fresh paid run created."
                )
            self.journal = read_json(self.path)
            if (
                self.journal.get("owner_hash") != owner_hash
                or self.journal.get("mode") != mode
                or self.journal.get("manifest_fingerprint") != manifest_hash
                or self.journal.get("program_ref") != program.program_ref
            ):
                raise StudyStop("Journal owner, cohort, mode or programme binding changed.")
        else:
            if resume:
                raise StudyStop("No journal exists to resume.")
            self.output.mkdir(parents=True, exist_ok=True)
            self.journal = {
                "schema_version": "research-live-study-journal-v0.1",
                "owner_hash": owner_hash,
                "mode": mode,
                "program_ref": program.program_ref,
                "manifest_fingerprint": manifest_hash,
                "retention_until": program.expires_at.isoformat(),
                "cases": {},
                "source_audit_status": "PENDING",
                "manual_user_acceptance": "NOT_CONFIRMED",
            }
            self.save()

    def save(self) -> None:
        self.write(self.path, self.journal)

    def write(self, path: Path, value: Any) -> None:
        encoded = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
        if self.bearer in encoded:
            raise StudyStop("A response contained the bearer; export was withheld.")
        temporary = path.with_suffix(path.suffix + ".pending")
        with temporary.open("w", encoding="utf-8") as handle:
            os.chmod(temporary, 0o600)
            handle.write(encoded)
        os.replace(temporary, path)

    def request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self.client.request(method, path, **kwargs)
        except httpx.HTTPError:
            raise StudyStop(
                "HTTP acknowledgement unavailable; journal preserved, mutation not retried."
            ) from None
        if response.status_code not in {200, 202}:
            raise StudyStop(
                f"API returned HTTP {response.status_code}; no mutation retry or fresh run."
            )
        return response

    def poll_tracking(self, identity: str, entry: dict[str, Any]) -> tuple[dict[str, Any], str]:
        deadline = time.monotonic() + self.timeout_seconds
        while time.monotonic() < deadline:
            response = self.request("GET", "/api/v1/tracking/" + identity)
            value, etag = response.json(), response.headers.get("etag", "")
            entry.update(phase="FORMATION_" + str(value["state"]).upper(), tracking_state=value)
            self.save()
            if value["state"] == "needs_input":
                raise StudyStop(
                    "Agent #1 requested clarification. Answer in the normal owner browser, "
                    "then --resume."
                )
            if value["state"] == "error":
                raise StudyStop(
                    "Agent #1 stopped technically; no substitute canonical or automatic retry."
                )
            if value["state"] == "saved":
                if not re.fullmatch(r'"[a-f0-9]{32}"', etag):
                    raise StudyStop("Saved-item exact ETag unavailable.")
                return value, etag
            time.sleep(2)
        raise StudyStop(
            "Formation polling timed out; resume reads the same item, never recreates it."
        )

    def run_case(self, case: ResearchStudyCase) -> None:
        if self.program.expires_at <= datetime.now(UTC):
            raise StudyStop("Approved programme expired; no next case dispatched.")
        entry = self.journal["cases"].get(case.case_ref)
        if entry and entry.get("phase") == "EXPORTED":
            return
        if entry is None:
            entry = {"expression_sha256": text_fingerprint(case.expression), "phase": "PREPARED"}
            self.journal["cases"][case.case_ref] = entry
            if self.mode == "retest":
                previous = (self.baseline or {}).get("cases", {}).get(case.case_ref)
                if (
                    not previous
                    or previous.get("phase") != "EXPORTED"
                    or previous.get("expression_sha256") != entry["expression_sha256"]
                    or (self.baseline or {}).get("owner_hash") != self.owner_hash
                    or (self.baseline or {}).get("program_ref") != self.program.program_ref
                ):
                    raise StudyStop(
                        "Retest requires this owner's exact completed baseline case binding."
                    )
                entry.update(
                    tracking_id=previous["tracking_id"],
                    rerun_of=previous["run_id"],
                    canonical_ref=previous["canonical_ref"],
                    canonical_version=previous["canonical_version"],
                )
            self.save()
        if "tracking_id" not in entry:
            if entry["phase"] != "PREPARED":
                raise StudyStop(
                    "CREATE acknowledgement lost. Reconcile the existing browser item; "
                    "do not recreate."
                )
            formation_budget(self.formation_ledger, self.program.approval_ref)
            entry["phase"] = "CREATE_SENT_ACK_UNKNOWN"
            self.save()
            created = self.request(
                "POST", "/api/v1/tracking", json={"message": case.expression}
            ).json()
            identity = created.get("id", "")
            if not re.fullmatch(r"trk_[a-f0-9]{32}", identity):
                raise StudyStop(
                    "Tracking CREATE returned no valid resource identity; do not recreate."
                )
            entry.update(tracking_id=identity, phase="FORMATION_ADMITTED")
            self.save()
        _, etag = self.poll_tracking(entry["tracking_id"], entry)
        base = "/api/v1/tracking/" + entry["tracking_id"]
        workbench = self.request("GET", base + "/workbench", headers={"If-Match": etag}).json()
        canonical = workbench["canonical"]
        if "canonical_ref" in entry and (
            entry["canonical_ref"] != canonical["canonical_ref"]
            or entry["canonical_version"] != canonical["version"]
        ):
            raise StudyStop("Recorded canonical version changed; no research dispatched.")
        entry.update(
            canonical_ref=canonical["canonical_ref"], canonical_version=canonical["version"]
        )
        if entry.get("run_id") is None:
            current = self.request("GET", base + "/research").json()
            if not current.get("available"):
                raise StudyStop("Research admission unavailable; no request dispatched.")
            existing = current.get("run")
            sent_before = entry.get("research_start_sent", False)
            if sent_before:
                if not existing or existing["run_id"] == entry.get("rerun_of"):
                    raise StudyStop("Research START acknowledgement unresolved; no blind retry.")
                entry["run_id"] = existing["run_id"]
            else:
                if self.mode == "retest":
                    predecessor = self.request(
                        "GET", base + "/research/" + entry["rerun_of"]
                    ).json()
                    if (
                        predecessor.get("rerun_eligible") is not True
                        or predecessor["status"] not in {"COMPLETED", "FAILED"}
                        or predecessor["usage"].get("reserved_cost_usd", 0) != 0
                        or predecessor["usage"].get("programme_unresolved_cost_usd", 0) != 0
                        or predecessor["usage"].get("programme_unsettled_operation_count", 0) != 0
                    ):
                        raise StudyStop(
                            "Predecessor is not server-eligible and settled; no paid rerun."
                        )
                    predecessor_versions = predecessor.get("versions")
                    if not isinstance(predecessor_versions, dict) or not all(
                        isinstance(predecessor_versions.get(field), str)
                        and predecessor_versions[field]
                        for field in ("prompt", "schema_version", "semantic_policy")
                    ):
                        raise StudyStop(
                            "Predecessor version attribution unavailable; no paid rerun."
                        )
                    entry["predecessor_versions"] = predecessor_versions
                    entry["predecessor_status"] = predecessor["status"]
                elif existing:
                    entry["run_id"] = existing["run_id"]
                if entry.get("run_id") is None:
                    entry.update(research_start_sent=True, phase="RESEARCH_START_SENT_ACK_UNKNOWN")
                    self.save()
                    body = {"rerun_of": entry["rerun_of"]} if self.mode == "retest" else {}
                    started = self.request(
                        "POST", base + "/research", json=body, headers={"If-Match": etag}
                    ).json()
                    entry["run_id"] = started["run_id"]
            entry["phase"] = "RESEARCH_ADMITTED"
            self.save()
        admitted = self.request("GET", base + "/research/" + entry["run_id"]).json()
        if self.mode == "retest" and admitted["run_id"] == entry.get("rerun_of"):
            raise StudyStop("Retest did not create a distinct linked run; export withheld.")
        if self.mode == "retest":
            versions = admitted.get("versions")
            if not isinstance(versions, dict) or not all(
                isinstance(versions.get(field), str) and versions[field]
                for field in ("prompt", "schema_version", "semantic_policy")
            ):
                raise StudyStop("Retest version attribution unavailable; export withheld.")
            if entry.get("predecessor_status") == "FAILED" and all(
                versions[field] == entry["predecessor_versions"][field]
                for field in ("prompt", "schema_version", "semantic_policy")
            ):
                raise StudyStop("Failed retest uses unchanged semantic versions; export withheld.")
        if (
            admitted.get("rerun_of") != entry.get("rerun_of")
            or admitted.get("canonical_ref") != entry["canonical_ref"]
            or admitted.get("canonical_version") != entry["canonical_version"]
        ):
            raise StudyStop("Research predecessor/canonical binding changed; export withheld.")
        deadline = time.monotonic() + self.timeout_seconds
        while time.monotonic() < deadline:
            view = self.request("GET", base + "/research/" + entry["run_id"]).json()
            entry.update(phase="RESEARCH_" + view["status"], usage=view["usage"])
            self.save()
            if view["status"] in TERMINAL:
                workbench = self.request(
                    "GET", base + "/workbench", headers={"If-Match": etag}
                ).json()
                diagnostic = workbench.get("research")
                if not diagnostic or diagnostic["run_id"] != entry["run_id"]:
                    raise StudyStop("Workbench current-run binding changed; export withheld.")
                export = ResearchStudyExport(
                    binding=ResearchStudyBinding(
                        case_ref=case.case_ref,
                        expression_sha256=entry["expression_sha256"],
                        canonical_ref=entry["canonical_ref"],
                        canonical_version=entry["canonical_version"],
                        run_id=entry["run_id"],
                    ),
                    authorized_export=True,
                    exported_at=datetime.now(UTC),
                    view=diagnostic,
                )
                self.write(self.output / (case.case_ref + ".workbench.json"), workbench)
                self.write(
                    self.output / (case.case_ref + ".export.json"), export.model_dump(mode="json")
                )
                entry.update(
                    phase="EXPORTED",
                    research_status=view["status"],
                    export_file=case.case_ref + ".export.json",
                )
                self.save()
                if view["status"] != "COMPLETED":
                    raise StudyStop(
                        "Terminal technical/lifecycle result exported; study stopped without retry."
                    )
                return
            time.sleep(2)
        raise StudyStop(
            "Research polling timed out; resume reads the durable run without paid retry."
        )

    def run(self) -> None:
        capability = self.request("GET", "/api/v1/capabilities").json()
        if capability.get("research_workbench") is not True:
            raise StudyStop("Owner diagnostic/context capability is not admitted.")
        for case in self.manifest.cases:
            self.run_case(case)
        exports = [
            read_json(self.output / entry["export_file"])
            for entry in self.journal["cases"].values()
        ]
        self.write(self.output / "exports.json", exports)
        print(
            f"Exported {len(exports)} actual runs. Independent source/summary audits "
            "and owner UAT remain pending."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=tuple(MANIFESTS), default="baseline")
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--base-url", default="http://127.0.0.1:8123")
    parser.add_argument("--output", type=Path, default=PRIVATE / "research-study/baseline")
    parser.add_argument("--preflight", type=Path)
    parser.add_argument(
        "--research-configuration", type=Path, default=PRIVATE / "research/program.json"
    )
    parser.add_argument(
        "--formation-ledger",
        type=Path,
        default=PRIVATE / "acceptance/integrated-iteration0-agent1-budget.json",
    )
    args = parser.parse_args()
    manifest = ResearchStudyManifest.model_validate_json(
        MANIFESTS[args.mode].read_text(encoding="utf-8")
    )
    if not args.dispatch:
        print(
            f"Plan only: {args.mode}, {len(manifest.cases)} public cases; "
            "USD2 formation + USD28 research including USD6 protected UAT. No dispatch."
        )
        return
    if not args.preflight or (args.mode == "retest" and not args.baseline):
        raise StudyStop(
            "Paid dispatch requires --preflight; retest additionally requires --baseline journal."
        )
    token = sys.stdin.readline(8193).strip()
    if not token or len(token) > 8192 or "\r" in token or "\n" in token:
        raise StudyStop("Current owner bearer must enter only through stdin.")
    program = approved_program(args.research_configuration)
    proof = read_json(args.preflight)
    with httpx.Client(
        trust_env=False,
        follow_redirects=False,
        timeout=30,
        headers={"Authorization": "Bearer " + token},
    ) as identity_client:
        try:
            response = identity_client.get("https://api-dev.suyogjoshi.com/me")
            response.raise_for_status()
            user = response.json()["user"]
            if user["status"] != "ACTIVE" or "USER" not in user["roles"]:
                raise ValueError("ineligible")
            owner_hash = fingerprint(Principal(user_id=user["userId"]).model_dump(mode="json"))
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise StudyStop("Owner authentication failed; no paid dispatch.") from None
    validate_preflight(proof, program, owner_hash)
    formation_budget(args.formation_ledger, program.approval_ref)
    with (
        operator_lock(args.output),
        httpx.Client(
            base_url=validate_base_url(args.base_url),
            trust_env=False,
            follow_redirects=False,
            timeout=30,
            headers={"Authorization": "Bearer " + token},
        ) as client,
    ):
        LiveStudy(
            client=client,
            bearer=token,
            output=args.output,
            manifest=manifest,
            mode=args.mode,
            program=program,
            owner_hash=owner_hash,
            formation_ledger=args.formation_ledger,
            proof=proof,
            resume=args.resume,
            baseline=read_json(args.baseline) if args.baseline else None,
        ).run()


if __name__ == "__main__":
    try:
        main()
    except StudyStop as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from None
    except Exception:
        print(
            "Study stopped; review private journal and existing browser item. "
            "No credentials printed or retry issued.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
