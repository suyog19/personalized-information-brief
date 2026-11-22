"""Offline checks for the cross-model brief judge tool; never a real semantic evaluation."""

import copy
import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from scripts.brief_judge_evaluation import evaluate as tool

RUN = "res_" + "a" * 32
WITHHELD = "res_" + "b" * 32
TRACKING = "trk_" + "c" * 32
PRICING = {
    "model": "claude-opus-5-5",
    "as_of": "2026-11-21",
    "source_url": "https://example.org/pricing-fixture",
    "input_per_million": 4,
    "cache_write_per_million": 5,
    "cache_read_per_million": 0.4,
    "output_per_million": 20,
}


@pytest.fixture(autouse=True)
def rubric_v01(monkeypatch: pytest.MonkeyPatch) -> None:
    """These checks cover rubric v0.1; v0.2 has its own test module."""
    monkeypatch.setattr(tool, "DEFAULT_RUBRIC", "v0.1")


def observation(ref: str, url: str, excerpt: str) -> dict:
    return {
        "observation_ref": ref,
        "source_url": url,
        "source_title": "Fixture page",
        "retrieved_at": "2026-11-21T07:09:20Z",
        "excerpt": excerpt,
    }


def run_view(run: str, *, briefing: bool = False) -> dict:
    return {
        "run_id": run,
        "status": "COMPLETED",
        "final_brief_status": "WITHHELD" if briefing else "PUBLISHED",
        "publication": {
            "disposition": "WITHHELD" if briefing else "PUBLISHED",
            "reason": "fixture",
        },
        "observations": [
            observation("obs_1", "https://docs.python.org/3/whatsnew/3.13.html", "New REPL."),
            observation("obs_2", "https://www.peps.python.org/pep-0703/", "Optional GIL."),
            observation("obs_3", "https://docs.python.org/3/howto/free-threading.html", "Unused."),
        ],
        "events": [
            {"kind": "research.search", "data": {"query": "python 3.13", "candidate_count": 7}},
            {"kind": "research.inspect", "data": {}},
            {"kind": "research.inspect", "data": {}},
            {"kind": "brief.composition.completed", "data": {"disposition": "WITHHELD"}},
        ],
        "evaluation": {"verdict": "ACCEPT"},
        "briefing": {
            "findings": [
                {
                    "finding_ref": "f1",
                    "text": "A new REPL.",
                    "citation_observation_refs": ["obs_1"],
                },
                {
                    "finding_ref": "f2",
                    "text": "Missing cite.",
                    "citation_observation_refs": ["obs_9"],
                },
            ]
        }
        if briefing
        else None,
        "usage": {"cost_usd": 0.18},
    }


def brief() -> dict:
    return {
        "run_ref": RUN,
        "published_at": "2026-11-21T07:10:22Z",
        "content": {
            "title": "Python 3.13",
            "summary": {"text": "Highlights."},
            "findings": [
                {
                    "finding_ref": "f1",
                    "text": "A new REPL.",
                    "citation_observation_refs": ["obs_1"],
                },
                {
                    "finding_ref": "f2",
                    "text": "GIL optional.",
                    "citation_observation_refs": ["obs_1", "obs_2"],
                },
                {
                    "finding_ref": "f3",
                    "text": "Colour output.",
                    "citation_observation_refs": ["obs_1"],
                },
            ],
            "uncertainties": [],
            "limitations": [],
            "unresolved_requirements": [],
        },
    }


def raw(run: str = RUN, *, published: bool = True) -> dict:
    view = run_view(run, briefing=not published)
    return {
        "tracking_id": TRACKING,
        "workbench": {
            "canonical": {"semantic_payload": {"goal": {"text": "What changed in 3.13"}}},
            "research": view,
            "brief_history": [brief()] if published else [],
        },
        "published_brief": brief() if published else None,
    }


def write_cases(folder: Path) -> Path:
    cases = folder / "cases" / "raw"
    cases.mkdir(parents=True)
    (cases / f"{RUN}.json").write_text(json.dumps(raw()))
    (cases / f"{WITHHELD}.json").write_text(json.dumps(raw(WITHHELD, published=False)))
    return folder / "cases"


def assessment(case: dict, **changes: object) -> dict:
    findings = (case["brief"] or {}).get("findings") or case["proposed_findings"]
    value = {
        "rubric_version": tool.rubric()["version"],
        "findings": [
            {
                "finding_ref": f["finding_ref"],
                "grounding": "SUPPORTED",
                "citations_appropriate": True,
                "note": "",
            }
            for f in findings
        ],
        "dimensions": {
            name: {"score": 5, "defect": "", "evidence": [], "failure_source": "NONE"}
            for name in tool.rubric()["dimensions"]
        },
        "withholding_assessment": "NOT_APPLICABLE" if case["brief"] else "JUSTIFIED",
        "overall_failure_source": "NONE",
        "summary": "Fixture.",
    }
    value.update(changes)
    return value


def test_rubric_is_digest_locked(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    definition = tool.rubric()
    assert len(definition["dimensions"]) == 8
    assert definition["schema"]["properties"]["rubric_version"]["enum"] == [definition["version"]]
    changed = copy.deepcopy(definition)
    changed["dimensions"]["recency_fit"]["anchors"]["5"] = "Edited without a new version."
    (tmp_path / tool.RUBRICS["v0.1"]["file"]).write_text(json.dumps(changed))
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="dimensions_sha256"):
        tool.rubric()


def test_metrics_are_deterministic_counts() -> None:
    case = tool.normalize(raw())
    assert tool.metrics(case) == {
        "published": True,
        "findings": 3,
        "uncited_findings": 0,
        "unresolved_citations": [],
        "pages_read": 3,
        "distinct_urls": 3,
        "distinct_domains": 2,
        "sources_cited": 2,
        "pages_read_not_cited": 1,
        "max_findings_share_one_source": 1.0,
        "searches": 1,
        "candidates_returned": 7,
    }
    withheld = tool.metrics(tool.normalize(raw(WITHHELD, published=False)))
    assert withheld["published"] is False and withheld["unresolved_citations"] == ["obs_9"]


def test_judge_input_excludes_pipeline_verdicts_and_request_is_structured() -> None:
    case = tool.normalize(raw())
    request = tool.build_request(case)
    payload = request["messages"][0]["content"]
    assert "pipeline_record" not in payload and '"verdict"' not in payload
    assert request["model"] == "claude-opus-5-5" and request["output_config"]["effort"] == "medium"
    assert request["output_config"]["format"]["schema"] == tool.rubric()["schema"]
    assert request["system"][0]["cache_control"] == {"type": "ephemeral"}
    with pytest.raises(ValueError, match="judge model"):
        tool.build_request(case, "gpt-6-sol")


def test_prepare_is_offline_and_preserves_requests(tmp_path: Path) -> None:
    cases = write_cases(tmp_path)
    summary = tool.prepare(cases, tmp_path / "out", pricing=PRICING)
    assert summary["mode"] == "prepared_without_provider_call" and len(summary["cases"]) == 2
    assert Decimal(summary["total_reserve_usd"]) > Decimal(summary["total_typical_usd"]) > 0
    request = tmp_path / "out" / "requests" / f"{RUN}.json"
    request.write_text("{}")
    with pytest.raises(ValueError, match="differs"):
        tool.prepare(cases, tmp_path / "out", pricing=PRICING)


def test_artifacts_must_stay_outside_git(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    with pytest.raises(ValueError, match="outside Git"):
        tool.private_directory(tmp_path / "out")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"score": 3, "defect": "", "evidence": []}, "needs a defect"),
        ({"score": 5, "defect": "Something wrong.", "evidence": []}, "conflicts"),
    ],
)
def test_assessment_rules(change: dict, message: str) -> None:
    case = tool.normalize(raw())
    value = assessment(case)
    value["dimensions"]["intent_coverage"].update(change)
    assert any(message in e for e in tool.assessment_errors(value, case))


def test_assessment_must_cover_findings_and_match_publication() -> None:
    case = tool.normalize(raw())
    assert tool.assessment_errors(assessment(case), case) == []
    missing = assessment(case, findings=[])
    assert any("exactly once" in e for e in tool.assessment_errors(missing, case))
    wrong = assessment(case, withholding_assessment="JUSTIFIED")
    assert any("withholding" in e for e in tool.assessment_errors(wrong, case))


def test_export_reads_loopback_workbench_only(tmp_path: Path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}?{request.url.query.decode()}")
        path = request.url.path
        if path == "/auth/local/login":
            return httpx.Response(200, json={"accessToken": "fixture-token"})
        if path == "/auth/logout":
            return httpx.Response(204)
        assert request.headers["authorization"] == "Bearer fixture-token"
        if path == "/api/v1/capabilities":
            return httpx.Response(200, json={"research_workbench": True})
        if path == "/api/v1/tracking":
            return httpx.Response(200, json={"items": [{"id": TRACKING, "state": "saved"}]})
        if path == f"/api/v1/tracking/{TRACKING}":
            return httpx.Response(200, json={}, headers={"etag": '"' + "d" * 32 + '"'})
        assert request.headers["if-match"] == '"' + "d" * 32 + '"'  # Real route rejects otherwise.
        if request.url.params.get("run_id") == WITHHELD:
            view = raw(WITHHELD, published=False)["workbench"]
            return httpx.Response(200, json=view)
        current = raw()["workbench"]
        current["brief_history"] = [brief(), {**brief(), "run_ref": WITHHELD}]
        return httpx.Response(200, json=current)

    result = tool.export(
        "http://127.0.0.1:8124",
        "someone@example.com",
        tmp_path / "out",
        transport=httpx.MockTransport(handler),
    )
    assert sorted(result["saved"]) == sorted([RUN, WITHHELD])
    assert any(f"run_id={WITHHELD}" in c for c in calls) and calls[-1].startswith(
        "POST /auth/logout"
    )
    saved = json.loads((tmp_path / "out" / "raw" / f"{RUN}.json").read_text())
    assert saved["published_brief"]["run_ref"] == RUN
    with pytest.raises(ValueError, match="localhost"):
        tool.export("https://pib-dev.example.org", "someone@example.com", tmp_path / "other")


def fake_response(text: str, stop: str = "end_turn") -> SimpleNamespace:
    usage = SimpleNamespace(
        input_tokens=1000,
        cache_creation_input_tokens=2000,
        cache_read_input_tokens=0,
        output_tokens=500,
    )
    return SimpleNamespace(
        usage=usage,
        stop_reason=stop,
        content=[SimpleNamespace(type="text", text=text)],
        _request_id="req_x",
    )


def test_paid_run_is_guarded_ledgered_and_never_retried(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    cases = write_cases(tmp_path)
    sent: list[str] = []

    def sender(request: dict, key: str) -> SimpleNamespace:
        sent.append(request["model"])
        payload = json.loads(request["messages"][0]["content"].split("\n\n", 1)[1])
        case = {"brief": payload["brief"], "proposed_findings": payload["proposed_findings"]}
        return fake_response(json.dumps(assessment(case)))

    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        tool.run(cases, tmp_path / "out", PRICING, Decimal("5"), "approval-fixture", sender=sender)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture-key")
    with pytest.raises(ValueError, match="approval"):
        tool.run(cases, tmp_path / "out", PRICING, Decimal("5"), " ", sender=sender)
    result = tool.run(
        cases, tmp_path / "out", PRICING, Decimal("5"), "approval-fixture", sender=sender
    )
    assert len(sent) == 2 and all(r.get("valid") for r in result["results"])
    ledger = (tmp_path / "out" / "ledger.jsonl").read_text().splitlines()
    assert len(ledger) == 2 and Decimal(json.loads(ledger[0])["cost_usd"]) == Decimal("0.024")
    again = tool.run(
        cases, tmp_path / "out", PRICING, Decimal("5"), "approval-fixture", sender=sender
    )
    assert len(sent) == 2 and {r["status"] for r in again["results"]} == {"retained"}


def test_ceiling_stops_before_dispatch_and_unknown_charge_is_reserved(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    cases = write_cases(tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture-key")

    def never(request: dict, key: str) -> SimpleNamespace:
        raise AssertionError("must not dispatch")

    stopped = tool.run(
        cases, tmp_path / "low", PRICING, Decimal("0.01"), "approval-fixture", sender=never
    )
    assert stopped["stopped"].startswith("cost ceiling")

    def broken(request: dict, key: str) -> SimpleNamespace:
        raise ConnectionError("ambiguous")

    result = tool.run(
        cases, tmp_path / "out", PRICING, Decimal("5"), "approval-fixture", sender=broken
    )
    entry = result["results"][0]
    assert entry["error"] == "ConnectionError" and Decimal(entry["unresolved_reservation_usd"]) > 0
