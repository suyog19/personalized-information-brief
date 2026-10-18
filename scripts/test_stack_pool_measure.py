"""Identical bounded measurement schedule for both pool configuration variants."""

import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import psycopg

from scripts.test_stack_probe import configuration


def measure():
    m = configuration()
    root = Path("/evidence")
    samples, requests, phases, workflows, errors = [], [], [], [], []
    stop = threading.Event()

    def sample():
        try:
            with psycopg.connect(m["dsn"], autocommit=True, application_name="pool-observer") as cx:
                while not stop.is_set():
                    cx.execute("SELECT pg_stat_clear_snapshot()")
                    db = cx.execute(
                        "SELECT sessions,stats_reset FROM pg_stat_database "
                        "WHERE datname=current_database()"
                    ).fetchone()
                    activity = cx.execute(
                        "SELECT usename,application_name,state,wait_event_type,wait_event,"
                        "count(*) FROM pg_stat_activity WHERE datname=current_database() "
                        "GROUP BY 1,2,3,4,5"
                    ).fetchall()
                    samples.append(dict(wall=time.time(), db=list(db), activity=activity))
                    stop.wait(1)
        except Exception as exc:
            errors.append("observer:" + type(exc).__name__)

    def request(method, path, label, body=None, owner="owner"):
        req = urllib.request.Request(
            "http://127.0.0.1:8000" + path,
            data=json.dumps(body).encode() if body is not None else None,
            method=method,
            headers={"Authorization": "Bearer " + owner, "Content-Type": "application/json"},
        )
        started = time.perf_counter()
        code, result = None, {}
        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                code, result = response.status, json.load(response)
        except urllib.error.HTTPError as exc:
            code = exc.code
        finally:
            requests.append(
                dict(
                    wall=time.time(),
                    label=label,
                    status=code,
                    seconds=time.perf_counter() - started,
                )
            )
        return code, result

    def journey(label):
        started = time.monotonic()
        code, value = request("POST", "/api/v1/tracking", label + ":post", {"message": "direct"})
        assert code == 202, code
        path = "/api/v1/tracking/" + value["id"]
        assert request("GET", path, label + ":foreign", owner="foreign")[0] == 404
        deadline = started + 20
        while time.monotonic() < deadline:
            code, value = request("GET", path, label + ":poll")
            assert code == 200, code
            if value["state"] in {"saved", "error"}:
                break
            time.sleep(0.25)
        assert value["state"] == "saved", value["state"]
        workflows.append(dict(label=label, seconds=time.monotonic() - started))
        return path

    def phase(label, action):
        start = time.monotonic()
        entry = dict(label=label, start=time.time(), monotonic=start)
        phases.append(entry)
        action(start)
        time.sleep(max(0, start + 18 - time.monotonic()))
        entry["end"] = time.time()
        entry["seconds"] = time.monotonic() - start

    observer = threading.Thread(target=sample)
    observer.start()
    try:
        # One fixed warm-up journey gives both variants identical initial row counts.
        warm = time.monotonic()
        path = journey("warmup")
        time.sleep(max(0, warm + 10 - time.monotonic()))
        for repetition in (1, 2):
            phase(f"{repetition}:quiescent", lambda _: None)

            def api(start, repetition=repetition):
                for tick in range(6):
                    time.sleep(max(0, start + tick * 3 - time.monotonic()))
                    assert request("GET", path, f"{repetition}:detail")[0] == 200
                    assert request("GET", "/api/v1/tracking", f"{repetition}:list")[0] == 200

            phase(f"{repetition}:api", api)

            def workflow(_, repetition=repetition):
                nonlocal path
                path = journey(f"{repetition}:workflow")

            phase(f"{repetition}:workflow", workflow)
    except Exception as exc:
        errors.append(type(exc).__name__ + ":" + str(exc)[:80])
    finally:
        stop.set()
        observer.join(5)
        data = dict(
            samples=samples, requests=requests, phases=phases, workflows=workflows, errors=errors
        )
        (root / "pool-measurement.json").write_text(json.dumps(data, default=str))
    print(json.dumps(dict(requests=len(requests), workflows=workflows, errors=errors)))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    measure()
