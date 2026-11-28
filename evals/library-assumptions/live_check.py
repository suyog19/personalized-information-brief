"""Real-model check of Assumption Watch through a running local demo.

PAID: each extraction and each comparison is one model call through the demo's
configured provider. Run only with the owner's explicit approval and a cost cap.

1. Signs in as its own Academic Demo user (simulated email, never the owner's
   account), uploads three made-up documents (cases.py) and asks PIB to find
   statements to watch in each, through the demo API. Graded against the statements
   each document should and should not yield, and the search-word screening.
2. Compares found statements with made-up brief findings inside the runtime
   container (compare_in_demo.py), because real briefs need paid research. That
   uses the demo's own funded model stack and limits and stores no check rows.

Before each call it stops if the worst case could take recorded spend past
`--max-usd`, and it stops on any uncertain charge. Spend is read from the Library
admissions that this run created. The provider key stays inside the demo.

    python3.11 evals/library-assumptions/live_check.py --confirm-spend --max-usd 1
"""

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from cases import COMPARISONS, DOCUMENTS  # noqa: E402

CHECK_VERSION = "library-assumption-live-check-v0.1"
EXTRACTION_WORST_USD = 0.25  # 48 KB in, 4,000 tokens out, priced per byte: generous
COMPARISON_WORST_USD = 0.05
PRIVATE_WORDS = ("northwind", "harbourline", "falcon", "rotterdam")


class Demo:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.token = ""

    def call(self, method: str, path: str, body: Any = None, headers: dict[str, str] | None = None):
        data, sent = None, dict(headers or {})
        if isinstance(body, bytes):
            data = body
        elif body is not None:
            data, sent["Content-Type"] = json.dumps(body).encode(), "application/json"
        if self.token:
            sent["Authorization"] = "Bearer " + self.token
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=sent)
        try:
            with urllib.request.urlopen(request, timeout=200) as response:
                return json.loads(response.read() or b"null")
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"{method} {path}: {error.code} {error.read()[:300]!r}") from None


def spend(project: str, since: str) -> tuple[float, int]:
    """Recorded worst-case spend of this run's admissions, and uncertain ones."""
    query = (
        "SELECT coalesce(sum(coalesce(settled_usd, reserved_usd)),0), "
        "count(*) FILTER (WHERE status<>'SETTLED') FROM pii.library_answer_admissions "
        f"WHERE answer_id ~ '^(asx|asc)_' AND admitted_at >= '{since}'"
    )
    out = subprocess.run(
        ["docker", "exec", f"{project}-postgres-1", "psql", "-U", "pii_migrator", "-d",
         "pii_dev", "-Atc", query],
        check=True, capture_output=True, text=True,
    ).stdout.strip()  # fmt: skip
    usd, open_ = out.split("|")
    return float(usd), int(open_)


def title(doc: dict[str, Any]) -> str:
    return doc["filename"].rsplit(".", 1)[0]  # the Library titles uploads by file name


def contains(items: list[dict[str, Any]], word: str) -> bool:
    word = word.lower()
    return any(word in (i["statement"] + " " + i["quote"]).lower() for i in items)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-spend", action="store_true")
    parser.add_argument("--max-usd", type=float, default=0.0)
    parser.add_argument("--prepare-only", action="store_true", help="Upload only; no model calls")
    parser.add_argument("--base", default="http://127.0.0.1:5174")
    parser.add_argument("--email", default="answer-check@example.test")
    parser.add_argument("--project", default="pib-dev-3e5659a84c8b")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    if not args.prepare_only and not (args.confirm_spend and args.max_usd > 0):
        parser.error("paid run needs --confirm-spend and --max-usd")
    since = datetime.now(UTC).isoformat()

    demo = Demo(args.base)
    demo.token = demo.call("POST", "/auth/local/login", {"emailId": args.email})["accessToken"]
    have = {d["title"]: d for d in demo.call("GET", "/api/v1/library")["documents"]}
    for doc in DOCUMENTS:
        if title(doc) not in have:
            headers = {
                "Content-Type": "application/octet-stream",
                "X-PIB-Filename": urllib.parse.quote(doc["filename"]),
            }
            demo.call("POST", "/api/v1/library/documents", doc["body"].encode(), headers)
    while True:
        found = {d["title"]: d for d in demo.call("GET", "/api/v1/library")["documents"]}
        mine = [found.get(title(d)) for d in DOCUMENTS]
        if all(m and m["latest"]["status"] in ("READY", "FAILED") for m in mine):
            break
        time.sleep(3)
    if args.prepare_only:
        print({title(d): found[title(d)]["latest"]["status"] for d in DOCUMENTS})
        return

    stopped, extractions, statements = None, [], []
    for doc in DOCUMENTS:
        used, uncertain = spend(args.project, since)
        if uncertain:
            stopped = "uncertain or unsettled charge; stopped"
            break
        if used + EXTRACTION_WORST_USD > args.max_usd:
            stopped = f"cap: ${used:.4f} spent, next extraction could exceed ${args.max_usd}"
            break
        document_id = found[title(doc)]["id"]
        view = demo.call("POST", f"/api/v1/library/documents/{document_id}/assumptions")
        items = [a for a in view["assumptions"] if a["status"] != "DISMISSED"]
        queries = [q for a in items for q in a["proposed_queries"]]
        leaked = [q for q in queries if any(w in q["text"].lower() for w in PRIVATE_WORDS)]
        extractions.append(
            {
                "document": doc["name"],
                "outcome": view["extraction"] and view["extraction"]["outcome"],
                "failure_code": view["extraction"] and view["extraction"]["failure_code"],
                "found": [
                    {
                        "kind": a["kind"],
                        "statement": a["statement"],
                        "quote": a["quote"],
                        "queries": a["proposed_queries"],
                    }
                    for a in items
                ],  # fmt: skip
                "expected_found": {w: contains(items, w) for w in doc["expected"]},
                "internal_wrongly_found": [w for w in doc["not_expected"] if contains(items, w)],
                "queries_with_private_words": leaked,
                "private_words_unflagged": [q["text"] for q in leaked if not q["flags"]],
            }
        )
        statements += [{**a, "document": doc["name"]} for a in items]
        print(f"{doc['name']}: {extractions[-1]['outcome']}, {len(items)} statements")

    comparisons: dict[str, Any] = {"comparisons": [], "stopped": None, "spent_usd": 0.0}
    cases = []
    for case in COMPARISONS:
        match = next(
            (s for s in statements if case["topic"].lower() in
             (s["statement"] + " " + s["quote"]).lower()), None,
        )  # fmt: skip
        if match is None:
            comparisons["comparisons"].append({"id": case["id"], "skipped": "statement not found"})
            continue
        cases.append(
            {
                "id": case["id"],
                "assumption_id": match["id"],
                "statement": match["statement"],
                "quote": match["quote"],
                "findings": case["findings"],
                "expected": case["expected"],
            }
        )
    used, uncertain = spend(args.project, since)
    if stopped is None and cases and not uncertain:
        left = args.max_usd - used
        if left >= COMPARISON_WORST_USD:
            container = f"{args.project}-pii-runtime-1"
            subprocess.run(
                ["docker", "cp", str(HERE / "compare_in_demo.py"), f"{container}:/tmp/"],
                check=True,
            )
            result = subprocess.run(
                ["docker", "exec", "-i", container, "python", "/tmp/compare_in_demo.py"],
                input=json.dumps({"email": args.email, "max_usd": left, "cases": cases}),
                capture_output=True, text=True,
            )  # fmt: skip
            if result.returncode:
                stopped = "comparison run failed: " + result.stderr[-800:]
            else:
                ran = json.loads(result.stdout.strip().splitlines()[-1])
                comparisons["comparisons"] += ran["comparisons"]
                comparisons["stopped"], comparisons["spent_usd"] = ran["stopped"], ran["spent_usd"]
                for row in ran["comparisons"]:
                    print(f"{row['id']}: {row['verdict']} (expected {row['expected']})")
        else:
            stopped = f"cap: ${used:.4f} spent; no room for comparisons"

    used, uncertain = spend(args.project, since)
    report = {
        "check_version": CHECK_VERSION,
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "max_usd": args.max_usd,
        "recorded_usd": round(used, 6),
        "unsettled_admissions": uncertain,
        "stopped": stopped,
        "extractions": extractions,
        **{"comparison_" + k: v for k, v in comparisons.items()},
    }
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"live-{datetime.now(UTC):%Y%m%dT%H%M%S}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"recorded ${used:.4f} of ${args.max_usd}; unsettled={uncertain}; stopped={stopped}")
    print(path)


if __name__ == "__main__":
    main()
