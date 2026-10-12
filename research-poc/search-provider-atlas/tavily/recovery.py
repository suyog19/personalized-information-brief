"""Offline wire and fresh-plan checks. No credential reader or live activation."""

from __future__ import annotations

import json
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from controls import Ledger, digest, encode, lock
from workbench import fingerprint


class Response(Protocol):
    @property
    def status(self) -> int: ...

    def read(self, amount: int) -> bytes: ...


class Connection(Protocol):
    def request(self, method: str, url: str, body: bytes, headers: dict[str, str]) -> None: ...

    def getresponse(self) -> Response: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class WireRequest:
    method: str
    host: str
    path: str
    body: bytes
    fixture_bearer: str


def prepare(case: dict[str, Any]) -> WireRequest:
    if (
        case["interface"] != "REST"
        or case["path"] not in {"/search", "/extract", "/map", "/crawl"}
        or case["method"] != "POST"
    ):
        raise ValueError("unapproved wire operation")
    if "api_key" in case["body"]:
        raise ValueError("body credential prohibited")
    return WireRequest(
        "POST",
        "api.tavily.com",
        case["path"],
        encode(case["body"]),
        "atlas-fixture-not-a-credential",
    )


def offline_once(
    case: dict[str, Any],
    ledger: Ledger,
    factory: Callable[..., Connection],
) -> dict[str, Any]:
    """Exercise exact HTTP serialization through a test connection only.

    This is intentionally not wired to HTTPSConnection or workbench.execute.
    Caller must deny sockets and inject a deterministic connection. Reservations
    precede construction; all failures retain exposure and fence subsequent work.
    """
    wire = prepare(case)
    with lock(ledger.path.with_suffix(".execution.lock")):
        ledger.reserve(case["id"], fingerprint(case), case["reserve_credits"], "0")
        connection = None
        try:
            context = ssl.create_default_context()
            connection = factory(wire.host, port=443, timeout=30, context=context)
            connection.request(
                wire.method,
                wire.path,
                wire.body,
                {
                    "Authorization": "Bearer " + wire.fixture_bearer,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError("non-200: stop without redirect or retry")
            raw = response.read(1048577)
            if len(raw) > 1048576:
                raise ValueError("response cap exceeded")
            result: dict[str, Any] = json.loads(raw)
            ledger.record(
                kind="outcome",
                operation=case["id"],
                status="OBSERVED_SYNTHETIC",
                observed_credits=str(result.get("usage", {}).get("credits", 0)),
            )
            return result
        except Exception:
            # Never infer no charge from status, timeout, redirect or parser failure.
            if not any(
                r["kind"] == "outcome" and r["operation"] == case["id"] for r in ledger.events()
            ):
                ledger.record(kind="outcome", operation=case["id"], status="AMBIGUOUS")
            raise RuntimeError("offline wire ambiguous; no retry") from None
        finally:
            if connection is not None:
                connection.close()


def validate_activation(root: Path) -> dict[str, object]:
    manifest = json.loads((root / "recovery/manifest.json").read_bytes())
    for name, checksum in manifest["artifacts"].items():
        assert Path(name).name == name
        assert digest((root / "recovery" / name).read_bytes()) == checksum
    for name, checksum in manifest["verified_code_sha256"].items():
        assert Path(name).name == name
        assert digest((root / name).read_bytes()) == checksum
    activation = json.loads((root / "recovery/activation-core2.json").read_bytes())
    original = json.loads((root / "plan.json").read_bytes())
    assert activation["authority"] == {"credits": "0", "usd": "0", "dispatch": False}
    assert activation["original_plan_sha256"] == digest((root / "plan.json").read_bytes())
    assert activation["cases"] == original["cases"][:17]
    assert activation["proposed_max_credits"] == "29"
    assert activation["first_candidate_max_credits"] == "11"
    assert (root / "recovery/ledger-floor.jsonl").read_bytes() == b""
    old = root / "evidence/TVL-CORE1-PREFLIGHT-STOP/ledger.jsonl"
    assert digest(old.read_bytes()) == activation["previous_ledger_snapshot_sha256"]
    for name, checksum in activation["previous_evidence_hashes"].items():
        assert digest((old.parent / name).read_bytes()) == checksum
    rows = json.loads((root / "recovery/case-disposition.json").read_bytes())
    assert len(rows) == 17 and len({c["id"] for c in rows}) == 17
    return {
        "authorization": "none",
        "dispatch": False,
        "core_cases": 17,
        "first_candidate_credits": "11",
        "full_core_credits": "29",
    }


if __name__ == "__main__":
    print(json.dumps(validate_activation(Path(__file__).resolve().parent)))
