"""Explicitly authorized Atlas campaign. Fixed sandbox; no SDK or implicit keys.

Separate from frozen offline proposals. CLI requires local authorization/binding
receipt; CI imports/tests only and never runs a campaign. All HTTP is single attempt.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import http.client
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from capture_contract import response_capture, start_capture
from controls import encode, redact

HOST = "generativelanguage.googleapis.com"
MODEL = "gemini-3.5-flash-lite"
ROOT = Path(__file__).parent
SOURCE_NAMES = ["live_campaign.py", "controls.py", "capture_contract.py"]
BOOT_SOURCE_SHA256 = {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in SOURCE_NAMES}
CAP = 5_000_000
BUCKETS = {"generation": 1_000_000, "indexing": 10_000, "contingency": 3_990_000}
CAMPAIGN_DIR = (
    Path.home()
    / "repositories/personalized-information-brief/local-dev-private"
    / "google-atlas/campaign-20261012"
)


def write(path: Path, value: Any) -> None:
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("wb") as stream:
        stream.write(encode(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


class Campaign:
    def __init__(self, directory: Path) -> None:
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "aggregate.sqlite3"
        with self.db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, body BLOB)")

    @contextlib.contextmanager
    def db(self) -> Any:
        with contextlib.closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db

    def rows(self, db: Any) -> list[dict[str, Any]]:
        rows = [json.loads(r[0]) for r in db.execute("SELECT body FROM events ORDER BY seq")]
        previous = "0" * 64
        for row in rows:
            body = {k: v for k, v in row.items() if k != "sha256"}
            if body["previous"] != previous or body["cap"] != CAP:
                raise ValueError("aggregate ledger identity drift")
            if hashlib.sha256(encode(body)).hexdigest() != row["sha256"]:
                raise ValueError("aggregate ledger integrity")
            previous = row["sha256"]
        head = self.directory / "aggregate.head"
        if (head.read_text() if head.exists() else "0" * 64) != previous:
            raise ValueError("aggregate ledger head mismatch")
        return rows

    def append(self, db: Any, rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
        body = {
            "seq": len(rows) + 1,
            "previous": rows[-1]["sha256"] if rows else "0" * 64,
            "cap": CAP,
            "at": int(time.time()),
            **value,
        }
        event = {**body, "sha256": hashlib.sha256(encode(body)).hexdigest()}
        db.execute("INSERT INTO events VALUES (?, ?)", (event["seq"], encode(event)))
        db.commit()
        temp = self.directory / "aggregate.head.tmp"
        with temp.open("w") as stream:
            stream.write(event["sha256"])
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, self.directory / "aggregate.head")

    def reserve(
        self, identity: str, request: dict[str, Any], bucket: str, bound: int, cleanup: bool
    ) -> None:
        if bucket not in BUCKETS or type(bound) is not int or bound < 0:
            raise ValueError("invalid reservation")
        with self.db() as db:
            rows = self.rows(db)
            admission_path = self.directory / "future-admission.json"
            if admission_path.exists():
                admission = json.loads(admission_path.read_bytes())
                retained = sum(r.get("bound", 0) for r in rows)
                if retained + bound + admission["historical_reserved_micro_usd"] > CAP:
                    raise ValueError("aggregate historical plus new exposure ceiling")
            attempts = [r for r in rows if r["kind"] == "attempt"]
            if any(r["id"] == identity for r in attempts):
                raise ValueError("already dispatched; no retry")
            if not cleanup and any(r["kind"] == "outcome" and r["ambiguous"] for r in rows):
                raise ValueError("ambiguous exposure; cleanup only")
            settled = {r["id"] for r in rows if r["kind"] == "outcome"}
            if not cleanup and any(r["id"] not in settled for r in attempts):
                raise ValueError("unresolved attempt; cleanup only")
            if len(attempts) >= 42:
                raise ValueError("aggregate request ceiling")
            if cleanup and sum(r["cleanup"] for r in attempts) >= 16:
                raise ValueError("cleanup request ceiling")
            if (
                identity.startswith("poll-")
                and sum(r["id"].startswith("poll-") for r in attempts) >= 12
            ):
                raise ValueError("poll ceiling")
            used = sum(
                r["bound"]
                for r in rows
                if r["kind"] in {"attempt", "capacity"} and r["bucket"] == bucket
            )
            if used + bound > BUCKETS[bucket]:
                raise ValueError("aggregate bucket exhausted")
            self.append(
                db,
                rows,
                {
                    "kind": "attempt",
                    "id": identity,
                    "request": request,
                    "bucket": bucket,
                    "bound": bound,
                    "cleanup": cleanup,
                    "dispatched_or_ambiguous": True,
                },
            )

    def record(
        self,
        identity: str,
        status: int,
        result: Any,
        ambiguous: bool = False,
        wire_sha256: str | None = None,
    ) -> None:
        with self.db() as db:
            rows = self.rows(db)
            if any(r["kind"] == "outcome" and r["id"] == identity for r in rows):
                raise ValueError("outcome replay")
            self.append(
                db,
                rows,
                {
                    "kind": "outcome",
                    "id": identity,
                    "http_status": status,
                    "response": redact(result),
                    "ambiguous": ambiguous,
                    "level": "EXECUTED" if status else "INCONCLUSIVE",
                    "wire_sha256": wire_sha256,
                },
            )

    def resources(self) -> list[dict[str, Any]]:
        with self.db() as db:
            return [r for r in self.rows(db) if r["kind"] == "resource"]

    def cleanup_capacity(self) -> None:
        with self.db() as db:
            rows = self.rows(db)
            if any(r["kind"] == "capacity" for r in rows):
                return
            self.append(
                db,
                rows,
                {
                    "kind": "capacity",
                    "bucket": "contingency",
                    "bound": 250_000,
                    "purpose": "independent owned-resource cleanup",
                },
            )

    def own(self, name: str, kind: str) -> None:
        if not re.fullmatch(r"(?:files|fileSearchStores)/[a-zA-Z0-9_-]+", name):
            raise ValueError("invalid owned resource handle")
        with self.db() as db:
            rows = self.rows(db)
            if any(r.get("name") == name for r in rows):
                raise ValueError("duplicate resource ownership")
            self.append(
                db,
                rows,
                {
                    "kind": "resource",
                    "name": name,
                    "resource_type": kind,
                    "expires": int(time.time()) + 1800,
                },
            )


def credential() -> str:
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as registry:
            value, _ = winreg.QueryValueEx(registry, "PIB_GOOGLE_ATLAS_API_KEY")
        if not isinstance(value, str) or not value.startswith(("AIza", "AQ.")):
            raise ValueError("dedicated user credential unavailable")
        return value
    raise RuntimeError("Live credential access requires Windows user scope")


def check_path(path: str) -> None:
    if not path.startswith(("/v1beta/", "/upload/v1beta/")) or "#" in path:
        raise ValueError("non-Gemini path")
    if any(x in path.lower() for x in ["key=", "..", "//"]):
        raise ValueError("unsafe path")


def request(
    campaign: Campaign,
    identity: str,
    method: str,
    path: str,
    body: Any = None,
    *,
    bucket: str = "contingency",
    bound: int = 0,
    cleanup: bool = False,
    headers: dict[str, str] | None = None,
) -> tuple[int, Any, dict[str, str]]:
    if not re.fullmatch(r"[a-z0-9-]{1,80}", identity):
        raise ValueError("safe immutable attempt identity required")
    if campaign.directory.resolve() == CAMPAIGN_DIR.resolve():
        raise PermissionError("Historical campaign sealed; no transport or ledger append")
    admission = json.loads((campaign.directory / "future-admission.json").read_bytes())
    if admission["reviewed_source_sha256"] != BOOT_SOURCE_SHA256:
        raise PermissionError("loaded executor source differs from reviewed admission")
    if (
        admission["historical_ledger_head"]
        != "85d810ac41f2c8e7a3949e1b185440152a5fce8a2b90295ab8d13d7f73b17104"
        or admission["historical_reserved_micro_usd"] != 1_759_900
        or admission["aggregate_cap_micro_usd"] != CAP
    ):
        raise PermissionError("fresh reviewed aggregate admission required")
    with campaign.db() as db:
        used = sum(r.get("bound", 0) for r in campaign.rows(db))
    if used + bound + admission["historical_reserved_micro_usd"] > CAP:
        raise PermissionError("historical plus new campaign exposure exceeds $5")
    check_path(path)
    allowed_headers = {
        "content-type",
        "x-goog-upload-protocol",
        "x-goog-upload-command",
        "x-goog-upload-header-content-length",
        "x-goog-upload-header-content-type",
        "x-goog-upload-offset",
    }
    if set(k.lower() for k in (headers or {})) - allowed_headers:
        raise ValueError("unexpected header/auth override")
    data = body if isinstance(body, bytes) else encode(body) if body is not None else None
    if data is not None and len(data) > 8192:
        raise ValueError("request bytes ceiling")
    record = {
        "method": method,
        "path": path.split("?")[0] + "?[UPLOAD_SESSION_REDACTED]" if "upload_id=" in path else path,
        "body": (
            {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
            if isinstance(body, bytes)
            else body
        ),
    }
    capture = campaign.directory / "captures" / identity
    start_capture(
        capture,
        data or b"",
        {n: ROOT / n for n in SOURCE_NAMES},
        admission["reviewed_source_sha256"],
    )
    # Never persist auth headers or upload session URLs carrying opaque identifiers.
    campaign.reserve(identity, record, bucket, bound, cleanup)
    key = credential()
    binding_file = campaign.directory / "credential-binding.json"
    if not binding_file.exists():
        campaign.record(identity, 0, {"credential_binding_missing": True}, True)
        raise ValueError("current dedicated credential binding receipt required; no dispatch")
    expected = json.loads(binding_file.read_bytes())["credential_sha256"]
    if hashlib.sha256(key.encode()).hexdigest() != expected:
        campaign.record(identity, 0, {"credential_binding_changed": True}, True)
        raise ValueError("dedicated credential drift; no dispatch")
    connection = http.client.HTTPSConnection(HOST, timeout=45)
    try:
        connection.request(
            method,
            path,
            body=data,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key,
                **(headers or {}),
            },
        )
        response = connection.getresponse()
        raw = response.read(1_048_577)
        received_hash = response_capture(
            capture, raw, response.status, complete=len(raw) <= 1_048_576
        )
        if len(raw) > 1_048_576:
            raise ValueError("response bytes ceiling")
        result = json.loads(raw) if raw else {}
        status = response.status
        returned_headers = {k.lower(): v for k, v in response.getheaders()}
        # Persist exact returned ownership immediately, before worker/main continuation.
        if 200 <= status < 300 and isinstance(result, dict):
            obj = result.get("file", result)
            if isinstance(obj, dict) and isinstance(obj.get("name"), str):
                name = obj["name"]
                if identity == "store-create":
                    campaign.own(name, "store")
                elif identity.startswith("upload-final-"):
                    campaign.own(name, "file")
        campaign.record(
            identity,
            status,
            result,
            ambiguous=status >= 500 or 300 <= status < 400,
            wire_sha256=received_hash,
        )
        return status, result, returned_headers
    except Exception as error:
        # Do not emit exception strings: libraries may include sensitive headers.
        with campaign.db() as db:
            done = any(r["kind"] == "outcome" and r["id"] == identity for r in campaign.rows(db))
        if not done:
            campaign.record(identity, 0, {"exception_type": type(error).__name__}, True)
        raise RuntimeError("single attempt inconclusive; inspect redacted ledger") from None
    finally:
        connection.close()
        key = ""


def generation(text: str, tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {
            "candidateCount": 1,
            "maxOutputTokens": 1024,
            "thinkingConfig": {"thinkingLevel": "MINIMAL", "includeThoughts": False},
        },
    }
    if tools:
        result["tools"] = tools
    return result


def cleanup_worker(campaign: Campaign) -> None:
    campaign.cleanup_capacity()
    started = time.time()
    while time.time() - started <= 1860:
        write(
            campaign.directory / "worker-heartbeat.json",
            {"pid": os.getpid(), "at": int(time.time())},
        )
        resources = campaign.resources()
        trigger = (campaign.directory / "cleanup-requested").exists()
        if trigger or any(r["expires"] <= time.time() for r in resources):
            observations = []
            for index, resource in enumerate(resources):
                name = resource["name"]
                path = "/v1beta/" + name
                status, _, _ = request(
                    campaign,
                    f"cleanup-delete-{index}",
                    "DELETE",
                    path + ("?force=true" if resource["resource_type"] == "store" else ""),
                    cleanup=True,
                )
                seen = []
                for observation in range(2):
                    status_get, _, _ = request(
                        campaign,
                        f"cleanup-absence-{index}-{observation}",
                        "GET",
                        path,
                        cleanup=True,
                    )
                    seen.append(status_get)
                    time.sleep(1)
                observations.append(
                    {
                        "name": name,
                        "delete_status": status,
                        "absence_statuses": seen,
                        "verified_absent": seen == [404, 404],
                    }
                )
            write(
                campaign.directory / "cleanup-result.json",
                {
                    "observations": observations,
                    "independent_pid": os.getpid(),
                    "completed_at": int(time.time()),
                },
            )
            return
        time.sleep(1)
    write(campaign.directory / "cleanup-result.json", {"lease_worker_expired": True})


def execute(campaign: Campaign, phase: str) -> None:
    receipt = json.loads((campaign.directory / "authorization.json").read_bytes())
    if receipt["gross_cap_micro_usd"] != CAP or not receipt["key_row_equality_verified"]:
        raise ValueError("authorization/binding gate")
    if not receipt["billing_disabled"] or receipt["model"] != MODEL:
        raise ValueError("billing/model drift")
    if phase == "reconcile":
        owned = {r["name"] for r in campaign.resources() if r["resource_type"] == "file"}
        observations = []
        for index in range(2):
            status, listing, _ = request(
                campaign,
                f"cleanup-list-files-{index}",
                "GET",
                "/v1beta/files?pageSize=100",
                cleanup=True,
            )
            visible = {f["name"] for f in listing.get("files", [])}
            observations.append(
                {
                    "http_status": status,
                    "complete": not listing.get("nextPageToken"),
                    "owned_handles_present": sorted(owned & visible),
                    "owned_count": len(owned),
                }
            )
            time.sleep(1)
        write(
            campaign.directory / "cleanup-reconciliation.json",
            {
                "independent_pid": os.getpid(),
                "observations": observations,
                "verified_absent_from_complete_listing": all(
                    o["http_status"] == 200 and o["complete"] and not o["owned_handles_present"]
                    for o in observations
                ),
            },
        )
        print("Independent uploaded-file listing reconciliation finished")
        return
    if phase == "catalog":
        for model in ["gemini-2.5-flash", "gemini-embedding-001"]:
            status, result, _ = request(
                campaign, "catalog-" + model, "GET", "/v1beta/models/" + model
            )
            print(
                json.dumps(
                    {
                        "model": model,
                        "http_status": status,
                        "supportedGenerationMethods": result.get("supportedGenerationMethods"),
                        "inputTokenLimit": result.get("inputTokenLimit"),
                        "outputTokenLimit": result.get("outputTokenLimit"),
                    }
                )
            )
        return
    if phase == "url":
        approval = json.loads((campaign.directory / "url-authorization.json").read_bytes())
        url = approval["url"]
        if (
            not approval["publication_and_third_generation_approved"]
            or approval["fixture_sha256"]
            != "da0774e62a56b09c21b292ecbf30327ec9bb109c4439dbce6121ac14f0a36c95"
            or not url.startswith(
                "https://raw.githubusercontent.com/suyog19/pii-atlas-google-url-fixture/"
            )
        ):
            raise ValueError("URL publication/request approval gate")
        initial = json.loads((campaign.directory / "cleanup-result.json").read_bytes())
        reconciled = json.loads((campaign.directory / "cleanup-reconciliation.json").read_bytes())
        if (
            not initial["observations"][0]["verified_absent"]
            or not reconciled["verified_absent_from_complete_listing"]
        ):
            raise ValueError("prior owned resource cleanup unresolved")
        status, _, _ = request(
            campaign,
            "owned-url-generation",
            "POST",
            f"/v1beta/models/{MODEL}:generateContent",
            generation(
                "Read "
                + url
                + ". Report the fixture version and violet marker using only that page.",
                [{"urlContext": {}}],
            ),
            bucket="contingency",
            bound=500_000,
        )
        print(f"Owned URL Context single attempt HTTP {status}; same aggregate ledger")
        return
    if phase == "baseline":
        status, _, _ = request(
            campaign,
            "baseline-generation",
            "POST",
            f"/v1beta/models/{MODEL}:generateContent",
            generation(
                "Owned synthetic fixture: violet marker VIOLET-17; copper marker COPPER-23. "
                "Return a JSON object with these two markers only."
            ),
            bucket="generation",
            bound=500_000,
        )
        print(f"Baseline single attempt HTTP {status}; private response retained")
        return
    heartbeat = json.loads((campaign.directory / "worker-heartbeat.json").read_bytes())
    if time.time() - heartbeat["at"] > 5 or heartbeat["pid"] == os.getpid():
        raise ValueError("independent cleanup worker not active")
    try:
        status, store, _ = request(
            campaign,
            "store-create",
            "POST",
            "/v1beta/fileSearchStores",
            {
                "displayName": "atlas-synthetic-20261012-campaign-v3",
                "embeddingModel": "models/gemini-embedding-001",
            },
        )
        if status != 200:
            print(f"File Search create HTTP {status}; no duplicate create")
            return
        name = store["name"]
        for fixture in ["violet", "copper", "noise"]:
            data = (ROOT / "fixtures-v0.2" / (fixture + ".txt")).read_bytes()
            if len(data) > 2048 or not data.isascii():
                raise ValueError("owned ASCII fixture bound")
            status, _, response_headers = request(
                campaign,
                "upload-start-" + fixture,
                "POST",
                "/upload/v1beta/files",
                {"file": {"displayName": "atlas-v3-20261012-" + fixture}},
                headers={
                    "X-Goog-Upload-Protocol": "resumable",
                    "X-Goog-Upload-Command": "start",
                    "X-Goog-Upload-Header-Content-Length": str(len(data)),
                    "X-Goog-Upload-Header-Content-Type": "text/plain",
                },
            )
            if status != 200:
                raise ValueError("upload start rejected")
            url = urlsplit(response_headers["x-goog-upload-url"])
            if (
                url.scheme != "https"
                or url.hostname != HOST
                or url.username
                or url.fragment
                or url.port not in {None, 443}
            ):
                raise ValueError("upload destination guard")
            status, file, _ = request(
                campaign,
                "upload-final-" + fixture,
                "POST",
                url.path + ("?" + url.query if url.query else ""),
                data,
                headers={
                    "Content-Type": "text/plain",
                    "X-Goog-Upload-Offset": "0",
                    "X-Goog-Upload-Command": "upload, finalize",
                },
            )
            if status != 200:
                raise ValueError("upload final rejected")
            status, operation, _ = request(
                campaign,
                "import-" + fixture,
                "POST",
                "/v1beta/" + name + ":importFile",
                {
                    "fileName": file["file"]["name"],
                    "customMetadata": [
                        {
                            "key": "category",
                            "stringValue": ("noise" if fixture == "noise" else "policy"),
                        }
                    ],
                    "chunkingConfig": {
                        "whiteSpaceConfig": {"maxTokensPerChunk": 200, "maxOverlapTokens": 0}
                    },
                },
                bucket="indexing",
                bound=3300,
            )
            if status != 200:
                raise ValueError("import rejected")
            for poll in range(4):
                if operation.get("done"):
                    break
                op = operation["name"]
                if not op.startswith(name + "/operations/"):
                    raise ValueError("operation ownership drift")
                time.sleep(3)
                status, operation, _ = request(
                    campaign, f"poll-{fixture}-{poll}", "GET", "/v1beta/" + op
                )
            if not operation.get("done") or operation.get("error"):
                raise ValueError("bounded import incomplete")
        status, _, _ = request(
            campaign,
            "file-retrieval",
            "POST",
            f"/v1beta/models/{MODEL}:generateContent",
            generation(
                "What is the marker in the Violet policy? Cite only the owned document.",
                [
                    {
                        "fileSearch": {
                            "fileSearchStoreNames": [name],
                            "metadataFilter": 'category="policy"',
                            "topK": 2,
                        }
                    }
                ],
            ),
            bucket="generation",
            bound=500_000,
        )
        print(f"Owned File Search retrieval HTTP {status}; independent cleanup requested")
    finally:
        (campaign.directory / "cleanup-requested").write_text("owned resources only\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "phase", choices=["baseline", "files", "cleanup", "reconcile", "catalog", "url"]
    )
    parser.add_argument("--campaign", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.campaign.resolve() == CAMPAIGN_DIR.resolve():
        raise PermissionError(
            "Historical campaign sealed; CLI replay disabled before ledger access"
        )
    if arguments.campaign.resolve() != CAMPAIGN_DIR.resolve():
        raise ValueError("one canonical campaign ledger required; no new provider allowance")
    campaign = Campaign(arguments.campaign)
    if arguments.phase == "cleanup":
        cleanup_worker(campaign)
    else:
        execute(campaign, arguments.phase)


if __name__ == "__main__":
    main()
