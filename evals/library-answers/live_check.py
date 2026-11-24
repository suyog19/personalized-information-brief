"""Real-model check of Ask My Knowledge answers through a running local demo.

PAID: every question makes up to two model calls through the demo's configured
provider. Run only with the owner's explicit approval and a cost cap.

It signs in as its own Academic Demo user (simulated email, never the owner's
account), uploads the synthetic evaluation corpus (and optional local documents) to
that user's library, asks each case once and records the answer, citations, removed
sentences and recorded cost. It stops before any question whose worst case could
take the recorded spend past `--max-usd`, and on any uncertain charge. The
provider key stays inside the demo; this script never sees it.

    python3.11 evals/library-answers/live_check.py --confirm-spend --max-usd 1
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RETRIEVAL = HERE.parent / "library-retrieval"
sys.path.insert(0, str(RETRIEVAL))

from render import corpus, render  # noqa: E402

CHECK_VERSION = "library-answer-live-check-v0.1"
# Worst case one answer can reserve (2 calls), from the demo's answer limit design.
WORST_CASE_USD = 0.18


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
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.loads(response.read() or b"null")
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"{method} {path}: {error.code} {error.read()[:300]!r}") from None


def normal(text: str) -> str:
    return " ".join(text.replace("’", "'").split()).lower()


def load(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-spend", action="store_true")
    parser.add_argument("--max-usd", type=float, default=0.0)
    parser.add_argument(
        "--prepare-only", action="store_true", help="Sign in, upload and index; no model calls"
    )
    parser.add_argument("--base", default="http://127.0.0.1:5174")
    parser.add_argument("--email", default="answer-check@example.test")
    parser.add_argument("--local", type=Path, default=RETRIEVAL / "local")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()
    if not args.prepare_only and not (args.confirm_spend and args.max_usd > 0):
        parser.error("paid run needs --confirm-spend and --max-usd")

    demo = Demo(args.base)
    demo.token = demo.call("POST", "/auth/local/login", {"emailId": args.email})["accessToken"]

    files = [(e["name"], *render(e)) for e in corpus()[0]]
    cases = load(HERE / "cases.jsonl")
    if args.local.is_dir():
        files += [(p.stem, p.name, p.read_bytes()) for p in sorted(args.local.glob("*.pdf"))]
        if (args.local / "answer-cases.jsonl").exists():
            cases += load(args.local / "answer-cases.jsonl")

    overview = demo.call("GET", "/api/v1/library")
    have = {d["title"]: d for d in overview["documents"]}
    for name, filename, body in files:
        if name not in have:
            headers = {
                "Content-Type": "application/octet-stream",
                "X-PIB-Filename": urllib.parse.quote(filename),
            }
            demo.call("POST", "/api/v1/library/documents", body, headers)
    while True:
        documents = demo.call("GET", "/api/v1/library")["documents"]
        states = [d["latest"]["status"] for d in documents]
        if all(s in ("READY", "FAILED") for s in states) and len(documents) >= len(files):
            break
        time.sleep(3)
    titles = {d["id"]: d["title"] for d in documents}
    failed = [d["title"] for d in documents if d["latest"]["status"] == "FAILED"]
    if args.prepare_only:
        print(f"{len(documents)} documents ready, failed: {failed}; no model calls made")
        return

    spent, rows, stopped = 0.0, [], None
    for case in cases:
        if spent + WORST_CASE_USD > args.max_usd:
            stopped = f"cap: ${spent:.4f} spent, next answer could exceed ${args.max_usd}"
            break
        answer = demo.call("POST", "/api/v1/library/answers", {"question": case["question"]})
        cost = answer["cost"]
        spent += cost["usd"] or 0.0
        quotes = [c.get("quote", "") for c in answer["citations"] if not c.get("deleted")]
        cited = sorted({titles.get(c.get("document_id"), "?") for c in answer["citations"]})
        evidence = [normal(e) for e in case["evidence"]]
        shown = normal(" ".join([answer.get("answer") or "", *quotes]))
        rows.append(
            {
                "id": case["id"],
                "source": case["source"],
                "document": case["document"],
                "question": case["question"],
                "outcome": answer["outcome"],
                "failure_code": answer["failure_code"],
                "answer": answer.get("answer"),
                "unanswered_part": answer.get("unanswered_part"),
                "citations": [
                    {
                        "title": titles.get(c.get("document_id")),
                        "location": c.get("location"),
                        "quote": c.get("quote"),
                    }
                    for c in answer["citations"]
                ],
                "removed": answer.get("removed", []),
                "cited_expected_document": case["document"] in cited if case["document"] else None,
                "evidence_quoted": any(e in shown for e in evidence) if evidence else None,
                "cost": cost,
            }
        )
        print(f"{case['id']}: {answer['outcome']} ${cost['usd'] or 0:.4f} [{cost['status']}]")
        if cost["status"] == "UNKNOWN":
            stopped = "uncertain charge recorded; stopped"
            break

    report = {
        "check_version": CHECK_VERSION,
        "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "max_usd": args.max_usd,
        "spent_usd": round(spent, 6),
        "stopped": stopped,
        "documents_failed": failed,
        "cases": rows,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"live-{datetime.now(UTC):%Y%m%dT%H%M%S}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"spent ${spent:.4f} of ${args.max_usd}; {len(rows)} answered; stopped={stopped}; {path}")


if __name__ == "__main__":
    main()
