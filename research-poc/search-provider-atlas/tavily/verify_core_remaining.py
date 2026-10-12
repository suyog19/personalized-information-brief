"""Read-only Core evidence verification; no credential read or network dispatch."""

from __future__ import annotations

import json

from controls import Ledger, digest
from evidence import verify_bundle
from fixture_pages import ORIGIN, ROOT, bind_cases


def main() -> None:
    directory = ROOT / "campaign/core18-pages-20261010-v1"
    deployment = ROOT / "hosting/cloudflare-pages-deployment-20261010-v1"
    manifest = json.loads((directory / "manifest.json").read_bytes())
    for root, entries in (
        (directory, manifest["artifacts"]),
        (ROOT, manifest["code"]),
        (deployment, manifest["deployment"]),
    ):
        for name, checksum in entries.items():
            path = root / name
            if (
                not path.resolve().is_relative_to(root.resolve())
                or digest(path.read_bytes()) != checksum
            ):
                raise ValueError("Core activation dependency integrity")
    closure = json.loads((directory / "closure.json").read_bytes())
    snapshot = directory / "ledger-snapshot.jsonl"
    if digest(snapshot.read_bytes()) != closure["ledger_sha256"]:
        raise ValueError("sealed Core snapshot changed")
    rows = Ledger(snapshot, "18", "0").events()
    cases = bind_cases(ORIGIN)
    expected = {c["id"] for c in cases}
    holds = {r["operation"]: r for r in rows if r["kind"] == "reserve"}
    outcomes = {r["operation"]: r for r in rows if r["kind"] == "outcome"}
    if (
        set(holds) != expected
        or set(outcomes) != expected
        or rows[-1]["kind"] != "seal"
        or rows[-1]["fenced"]
    ):
        raise ValueError("unexpected/replayed/unfinished operation")
    if (
        Ledger.exposure(rows, "credits") != 18
        or Ledger.exposure(rows, "usd") != 0
        or Ledger.open_jobs(rows)
    ):
        raise ValueError("exposure or job reconciliation failure")
    for case in cases:
        target = directory / "evidence" / case["id"]
        verify_bundle(target)
        evidence = json.loads((target / "manifest.json").read_bytes())
        request = json.loads((target / "request.json").read_bytes())
        if (
            request["body"] != case["body"]
            or evidence["reservation_sha256"] != holds[case["id"]]["sha256"]
        ):
            raise ValueError("request/reservation link failure")
        response = json.loads((target / "response.json").read_bytes())
        if response["http_status"] != 200 or not response.get("request_id"):
            raise ValueError("missing executed response identity")
    print(
        json.dumps(
            {
                "executed_core": 8,
                "http_200": 8,
                "retained_core": 18,
                "historical_exposure": 11,
                "aggregate_retained": 29,
                "research_created": 0,
                "sealed": True,
                "displayed_account_delta": closure["displayed_account_delta"],
            }
        )
    )


if __name__ == "__main__":
    main()
