"""Synthetic standalone controls; no private campaign files or semantic claims."""

import copy
import csv
import json
import os
import stat
import subprocess
import sys
import zipfile
from decimal import Decimal
from pathlib import Path

import httpx
import pytest

from scripts.research_decision_evaluation import evaluate as tool


def pair():
    output = {
        "action": "inspect",
        "skill": "inspection",
        "summary": "Read the measured result.",
        "gaps": ["The measured result is uninspected."],
        "url": "https://example.org/study",
        "offset": 0,
        "section": None,
        "query": None,
        "discovery_choices": [],
        "discovery_capability_ref": None,
        "knowledge_query": None,
    }
    schema = {
        "type": "object",
        "properties": {
            "action": {"enum": sorted(tool.ACTIONS)},
            "skill": {"type": "string"},
            "summary": {"type": "string"},
            "gaps": {"type": "array", "items": {"type": "string"}},
            "url": {"type": ["string", "null"]},
            "offset": {"type": "integer", "minimum": 0},
            "section": {"type": ["string", "null"]},
            "query": {"type": ["string", "null"]},
            "discovery_choices": {"type": "array"},
            "discovery_capability_ref": {"type": ["string", "null"]},
            "knowledge_query": {"type": ["object", "null"]},
        },
        "required": list(output),
        "additionalProperties": False,
    }
    inp = {
        "intent": {"goal": "Compare measurements and limitations."},
        "run_ref": "synthetic-run",
        "candidates": [
            {"url": output["url"], "title": "Measurement study", "eligibility": "ELIGIBLE"}
        ],
        "observations": [],
        "inspection_windows": [],
        "history": [],
        "remaining_actions": 2,
        "discovery_available": True,
        "world_knowledge_available": False,
        "discovery_capabilities": [
            {"capability_ref": "metadata", "argument_contract": "metadata-query-v0.1"}
        ],
    }
    return {
        "instructions": "Synthetic next-action instruction.",
        "input": json.dumps(inp),
        "text": {"format": {"schema": schema}},
    }, output


def capture(request=None, output=None, identity="call-1", case="synthetic", step=0):
    original, decision = pair()
    return {
        "identity": identity,
        "case_id": case,
        "run_ref": "synthetic-run",
        "request": original if request is None else request,
        "output": decision if output is None else output,
        "decision_step": step,
        "attempt": 1,
        "source_hashes": {},
        "errors": [],
    }


def bundle():
    return {
        "case_id": "synthetic",
        "run_ref": "synthetic-run",
        "accepted_need": {"goal": "Compare measurements and limitations."},
        "research_output": {
            "outcome": {
                "assessment": "PARTIAL",
                "findings": [],
                "unmet_requirements": ["Measurement absent."],
            },
            "assessments": [],
        },
        "observations": [],
        "history": [{"action": "inspect", "status": "UNAVAILABLE"}],
        "provenance": {"retained_artifact_sha256": "0" * 64},
    }


def prices():
    return {
        "model": tool.MODEL,
        "as_of": "2026-11-17",
        "source_url": "https://example.org/mock-prices",
        "input_per_million": "2",
        "cached_input_per_million": "0.2",
        "output_per_million": "10",
    }


def assessment(payload):
    level = json.loads(payload["input"])["level"]
    ref = (
        "#/selected_output/action" if level == "decision" else "#/research/research_output/outcome"
    )
    return {
        "level": level,
        "metrics": {
            name: {
                "score": 5,
                "explanation": "Mocked transport fixture, not semantic acceptance.",
                "evidence_refs": [ref],
                "concerns": [],
            }
            for name in tool.rubric()["metrics"][level]
        },
        "uncertainties": [],
    }


def provider_response(payload, mode="success"):
    value = assessment(payload)
    if mode == "invalid":
        first = next(iter(value["metrics"].values()))
        first["score"] = 1  # No concrete evidence-backed concern: must be rejected.
    return {
        "status": "incomplete" if mode == "incomplete" else "completed",
        "model": "unexpected-model" if mode == "wrong_model" else tool.MODEL,
        "id": "synthetic-response",
        "usage": None
        if mode == "unknown"
        else {
            "input_tokens": 1000,
            "output_tokens": 100,
            "input_tokens_details": {"cached_tokens": 200},
        },
        "output": [
            {"type": "message", "content": [{"type": "output_text", "text": json.dumps(value)}]}
        ],
    }


def test_explicit_cohorts_keep_inventory_requests_and_comparison_after_failure(
    tmp_path, monkeypatch
):
    output = tmp_path / "campaign"
    captures = [capture(identity=f"call-{i}", step=i) for i in range(3)]
    tasks = tool.prepare(output, captures, [bundle()])
    original = (output / "prepared.json").read_bytes()
    requests = {t["key"]: (output / t["key"] / "judge-request.json").read_bytes() for t in tasks}
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    calls = []

    def respond(request):
        calls.append(request.content)
        return httpx.Response(
            200,
            json=provider_response(
                json.loads(request.content), "invalid" if len(calls) == 1 else "success"
            ),
        )

    transport = httpx.MockTransport(respond)
    keys = [t["key"] for t in tasks]
    with pytest.raises(ValueError, match="invalid judgment"):
        tool.execute(
            output,
            prices(),
            Decimal(10),
            "approved-pilot",
            transport=transport,
            batch_id="pilot",
            case_keys=keys[:2],
        )
    retained = {p.name: p.read_bytes() for p in (output / keys[0]).iterdir()}
    assert len(calls) == 1 and not (output / keys[1] / "admission.json").exists()
    # The first cohort selected two cases, but only one was ever dispatched.
    tool.execute(
        output,
        prices(),
        Decimal(10),
        "approved-follow-up",
        transport=transport,
        batch_id="follow-up",
        case_keys=[keys[2], keys[1]],
    )
    assert len(calls) == 3
    summary = tool.read(output / "summary.json")
    assert summary["cases"] == 4
    assert summary["status_counts"] == {"JUDGE_FAILED": 1, "JUDGED": 2, "PREPARED": 1}
    assert [c["selected_case_keys"] for c in summary["cohorts"]] == [keys[1:3], keys[:2]]
    assert (output / "prepared.json").read_bytes() == original
    assert all(
        (output / key / "judge-request.json").read_bytes() == raw for key, raw in requests.items()
    )
    assert retained == {p.name: p.read_bytes() for p in (output / keys[0]).iterdir()}
    rows = tool.read(output / "results.json")
    assert [r["identity"] for r in rows] == [t["identity"] for t in tasks]
    assert rows[1]["batch_id"] == "follow-up" and rows[3]["batch_id"] is None
    with (output / "results.csv").open(encoding="utf8", newline="") as stream:
        header = csv.DictReader(stream).fieldnames
    assert header[0] == "case_id" and header[-2:] == ["key", "batch_id"]
    for selected, batch in [
        ([keys[0]], "no-retry"),
        ([keys[2]], "no-duplicate"),
        (keys[:2], "pilot"),
    ]:
        with pytest.raises(ValueError, match="already admitted|prior batch admission"):
            tool.execute(
                output,
                prices(),
                Decimal(10),
                "mock",
                transport=transport,
                batch_id=batch,
                case_keys=selected,
            )
    assert len(calls) == 3
    baseline = tmp_path / "comparison"
    tool.prepare(baseline, captures, [bundle()])
    compared = tool.compare(output, baseline)
    assert [c["status"] for c in compared["paired_changes"]] == ["PAIRED"] * 3 + [
        "MISSING_COMPARISON_SCOPE"
    ]


@pytest.mark.parametrize("mode", ["network", "unknown", "incomplete"])
def test_cohorts_preserve_uncertain_and_incomplete_operations(tmp_path, monkeypatch, mode):
    tasks = tool.prepare(tmp_path, [capture()], [bundle()])
    keys = [t["key"] for t in tasks]
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    calls = []

    def respond(request):
        calls.append(request)
        if mode == "network":
            raise httpx.ReadTimeout("mock uncertain dispatch")
        return httpx.Response(200, json=provider_response(json.loads(request.content), mode))

    transport = httpx.MockTransport(respond)
    with pytest.raises((ValueError, httpx.ReadTimeout)):
        tool.execute(
            tmp_path,
            prices(),
            Decimal(10),
            "mock",
            transport=transport,
            batch_id="first",
            case_keys=keys[:1],
        )
    with pytest.raises(ValueError, match="already admitted"):
        tool.execute(
            tmp_path,
            prices(),
            Decimal(10),
            "mock",
            transport=transport,
            batch_id="retry-forbidden",
            case_keys=keys[:1],
        )
    if mode != "incomplete":
        with pytest.raises(ValueError, match="unresolved prior charge"):
            tool.execute(
                tmp_path,
                prices(),
                Decimal(10),
                "mock",
                transport=transport,
                batch_id="untouched",
                case_keys=keys[1:],
            )
        assert Decimal(tool.reports(tmp_path)["unresolved_exposure_usd"]) > 0
    else:
        # Known charge permits a different case, never another attempt of this case.
        tool.execute(
            tmp_path,
            prices(),
            Decimal(10),
            "mock",
            batch_id="untouched",
            case_keys=keys[1:],
            transport=httpx.MockTransport(
                lambda r: httpx.Response(200, json=provider_response(json.loads(r.content)))
            ),
        )
        assert tool.read(tmp_path / "results.json")[0]["status"] == "JUDGE_FAILED"
    assert len(calls) == 1


@pytest.mark.parametrize(
    "selection,batch",
    [
        ([], "pilot"),
        (["a"], None),
        (None, "pilot"),
        (["missing"], "pilot"),
        (["a", "a"], "pilot"),
        (["a"], "../escape"),
        (["a"], "a/b"),
        (["unscored"], "pilot"),
    ],
)
def test_invalid_cohort_selection_fails_closed(selection, batch):
    manifest = {
        "tasks": [{"key": "a", "status": "PREPARED"}, {"key": "unscored", "status": tool.UNKNOWN}]
    }
    with pytest.raises(ValueError):
        tool.selected_tasks(manifest, selection, batch)


def test_judge_request_bytes_stay_pinned_to_pre_stabilization_fixtures():
    request, selected = pair()
    contexts = {
        "decision": tool.decision_context(request, selected),
        "research": tool.result_context(bundle())[0],
    }
    expected = {
        "decision": "9d7f9d4f6afadf05160e56dec89bc4479199c64eec9c6e9533136bbfa8b2081c",
        "research": "6658824072ade732c841767e6ed0f797eaa71a5ec2255883d5ba37cc583dc8a5",
    }
    # Captured from cb9c116 using these synthetic contexts, never November data.
    for level, context in contexts.items():
        assert tool.digest(tool.encoded(tool.build_request(level, context))) == expected[level]


def test_cohorts_share_a_lock_during_concurrent_selection(tmp_path, monkeypatch):
    tasks = tool.prepare(tmp_path, [capture()], [bundle()])
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)

    def respond(request):
        with pytest.raises(FileExistsError):
            tool.execute(
                tmp_path,
                prices(),
                Decimal(10),
                "mock",
                batch_id="concurrent",
                case_keys=[tasks[1]["key"]],
                transport=httpx.MockTransport(
                    lambda _: pytest.fail("concurrent cohort must not dispatch")
                ),
            )
        assert (tmp_path / "operator.lock").exists()
        return httpx.Response(200, json=provider_response(json.loads(request.content)))

    tool.execute(
        tmp_path,
        prices(),
        Decimal(10),
        "mock",
        batch_id="first",
        case_keys=[tasks[0]["key"]],
        transport=httpx.MockTransport(respond),
    )
    assert not (tmp_path / tasks[1]["key"] / "admission.json").exists()


def test_legacy_artifacts_allow_only_untouched_cohort_and_share_cost_ceiling(tmp_path, monkeypatch):
    tasks = tool.prepare(tmp_path, [capture()], [bundle()])
    original = (tmp_path / "prepared.json").read_bytes()
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    # The original API and single batch location remain supported.
    with pytest.raises(ValueError, match="invalid judgment"):
        tool.execute(
            tmp_path,
            prices(),
            Decimal(10),
            "legacy",
            transport=httpx.MockTransport(
                lambda r: httpx.Response(
                    200, json=provider_response(json.loads(r.content), "invalid")
                )
            ),
        )
    payload = tool.read(tmp_path / tasks[1]["key"] / "judge-request.json")
    reserve = Decimal(len(tool.encoded(payload)) + 1024) * Decimal("0.000002") + Decimal(
        6144
    ) * Decimal("0.00001")
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(200, json=provider_response(json.loads(request.content)))

    with pytest.raises(ValueError, match="prior costs"):
        tool.execute(
            tmp_path,
            prices(),
            reserve,
            "mock",
            batch_id="next",
            case_keys=[tasks[1]["key"]],
            transport=httpx.MockTransport(respond),
        )
    assert not calls and not (tmp_path / "cohorts/next/batch-admission.json").exists()
    tool.execute(
        tmp_path,
        prices(),
        reserve + Decimal("0.00264"),
        "mock",
        batch_id="next",
        case_keys=[tasks[1]["key"]],
        transport=httpx.MockTransport(respond),
    )
    assert len(calls) == 1 and (tmp_path / "prepared.json").read_bytes() == original
    assert Decimal(tool.read(tmp_path / "summary.json")["known_tariff_usd"]) == Decimal("0.00528")


def test_global_lock_survives_rejected_cohort_without_dispatch(tmp_path, monkeypatch):
    tasks = tool.prepare(tmp_path, [capture()], [], "decision")
    tool.save(tmp_path / "operator.lock", {"retained": "interrupted operation"})
    original = (tmp_path / "operator.lock").read_bytes()
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    with pytest.raises(FileExistsError):
        tool.execute(
            tmp_path,
            prices(),
            Decimal(10),
            "mock",
            batch_id="next",
            case_keys=[tasks[0]["key"]],
            transport=httpx.MockTransport(
                lambda _: pytest.fail("no dispatch while campaign lock exists")
            ),
        )
    assert (tmp_path / "operator.lock").read_bytes() == original
    assert not list(tmp_path.glob("*/admission.json"))


def test_existing_prepared_cli_can_preview_explicit_cohort_without_sources(tmp_path, monkeypatch):
    tasks = tool.prepare(tmp_path, [capture()], [bundle()])
    original = (tmp_path / "prepared.json").read_bytes()
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    process = subprocess.run(
        [
            sys.executable,
            str(Path(tool.__file__)),
            "--output-dir",
            str(tmp_path),
            "--batch-id",
            "preview",
            "--case-key",
            tasks[0]["key"],
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    result = json.loads(process.stdout)
    assert result["cases"] == 2 and result["selected_case_keys"] == [tasks[0]["key"]]
    assert result["mode"] == "prepared_without_provider_call"
    assert (tmp_path / "prepared.json").read_bytes() == original
    assert not list(tmp_path.rglob("admission.json"))


@pytest.mark.skipif(os.name == "nt", reason="POSIX modes; Windows ACLs tested separately")
def test_private_posix_artifacts_and_existing_files_are_owner_only(tmp_path, monkeypatch):
    output = tmp_path / "existing"
    output.mkdir(mode=0o755)
    old = output / "old.json"
    old.write_text('{"preserved": true}', encoding="utf8")
    old.chmod(0o644)
    before = old.read_bytes(), old.stat().st_mtime_ns
    previous = os.umask(0o022)
    try:
        tool.prepare(output, [capture()], [bundle()])
        monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
        monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
        tool.execute(
            output,
            prices(),
            Decimal(10),
            "mock",
            transport=httpx.MockTransport(
                lambda r: httpx.Response(200, json=provider_response(json.loads(r.content)))
            ),
        )
    finally:
        os.umask(previous)
    assert before == (old.read_bytes(), old.stat().st_mtime_ns)
    for path in [output, *output.rglob("*")]:
        assert stat.S_IMODE(path.stat().st_mode) == (0o700 if path.is_dir() else 0o600)


@pytest.mark.skipif(os.name != "nt", reason="Native Windows DACL protection")
def test_private_windows_acl_removes_explicit_foreign_grants(tmp_path):
    output = tool.private_directory(tmp_path / "private '__RECURSIVE__' folder")
    old = output / "existing.json"
    old.write_text('{"preserved": true}', encoding="utf8")
    before = old.read_bytes(), old.stat().st_mtime_ns
    subprocess.run(["icacls", str(old), "/grant", "*S-1-1-0:R"], check=True, capture_output=True)
    tool.private_directory(output)
    tool.prepare(output, [capture()], [])
    script = """
$sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$items = @(Get-Item -LiteralPath '__PATH__')
$items += @(Get-ChildItem -LiteralPath '__PATH__' -Recurse -Force)
foreach ($item in $items) {
    $acl = $item.GetAccessControl()
    foreach ($rule in $acl.Access) {
        $type = [System.Security.Principal.SecurityIdentifier]
        if ($rule.IdentityReference.Translate($type).Value -ne $sid) {
            throw 'Foreign ACE remains'
        }
    }
    if ($acl.Access.Count -ne 1) { throw 'Expected exactly one operator ACE' }
}
""".replace("__PATH__", str(output).replace("'", "''"))
    import base64

    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-EncodedCommand",
            base64.b64encode(script.encode("utf-16-le")).decode(),
        ],
        check=True,
        capture_output=True,
    )
    assert before == (old.read_bytes(), old.stat().st_mtime_ns)


def test_permission_failure_prevents_dispatch(tmp_path, monkeypatch):
    tool.prepare(tmp_path, [capture()], [])

    def deny(*args, **kwargs):
        raise PermissionError("mock OS permission refusal")

    monkeypatch.setattr(tool, "protect", deny)
    with pytest.raises(PermissionError):
        tool.execute(
            tmp_path,
            prices(),
            Decimal(10),
            "mock",
            transport=httpx.MockTransport(
                lambda _: pytest.fail("permission failure must not dispatch")
            ),
        )
    assert not (tmp_path / "batch-admission.json").exists()


def test_private_directory_rejects_hardlinked_artifact(tmp_path):
    private = tmp_path / "private"
    private.mkdir()
    source = tmp_path / "original"
    source.write_text("synthetic", encoding="utf8")
    os.link(source, private / "linked")
    with pytest.raises(ValueError, match="links"):
        tool.private_directory(private)


def test_decision_projection_never_includes_later_archive_material():
    request, selected = pair()
    before = copy.deepcopy((request, selected))
    request["later_tool_result"] = "HINDSIGHT-MARKER"
    request["future_review"] = "HINDSIGHT-MARKER"
    context = tool.decision_context(request, selected)
    payload = tool.build_request("decision", context)
    assert "HINDSIGHT-MARKER" not in payload["input"]
    assert context["request"]["input"] == json.loads(before[0]["input"])
    assert selected == before[1]
    assert payload["store"] is False and payload["text"]["format"]["strict"]
    assert payload["instructions"] == tool.rubric()["judge_instructions"]
    assert "PIB" not in str(tool.__dict__.get("pib", ""))


def test_unknown_future_fields_inside_request_fail_closed():
    request, selected = pair()
    inp = json.loads(request["input"])
    inp["later_fetched_contents"] = "not known at this decision"
    request["input"] = inp
    with pytest.raises(ValueError, match="future-context"):
        tool.decision_context(request, selected)


def test_other_model_call_schema_is_not_mislabelled_as_a_decision():
    request, selected = pair()
    request["text"]["format"]["schema"] = {"type": "object"}
    with pytest.raises(ValueError, match="next-action schema"):
        tool.decision_context(request, selected)


def test_schema_and_missing_capture_are_separate_from_quality(tmp_path):
    request, selected = pair()
    selected["extra"] = "not in actual captured schema"
    context = tool.decision_context(request, selected)
    assert context["mechanical_checks"]["captured_schema"]["status"] == "FAIL"
    missing = capture(identity="missing", step=1)
    missing["request"] = None
    tasks = tool.prepare(tmp_path, [capture(request, selected), missing], [])
    summary = tool.reports(tmp_path)
    assert len(tasks) == 3
    assert summary["status_counts"] == {"PREPARED": 1, tool.UNKNOWN: 2}
    rows = tool.read(tmp_path / "results.json")
    assert rows[0]["mechanical_status"] == "FAIL"
    assert rows[1]["metric_scores"]["coverage_priority"] == tool.UNKNOWN
    assert rows[2]["metric_scores"]["question_coverage"] == tool.UNKNOWN


@pytest.mark.parametrize(
    "reference", ["https://example.org/schema", "file:///private", "other.json"]
)
def test_external_schema_refs_are_blocked_without_network(reference):
    request, selected = pair()
    request["text"]["format"]["schema"] = {"$ref": reference}
    with pytest.raises(ValueError, match="external schema"):
        tool.decision_context(request, selected)


def test_section_validation_is_source_specific_and_never_invents_headings():
    request, selected = pair()
    inp = json.loads(request["input"])
    inp["observations"] = [
        {"observation_ref": "o1", "source_url": selected["url"], "excerpt": "Methods"}
    ]
    inp["inspection_windows"] = [
        {
            "observation_ref": "o1",
            "sections": ["Methods", "Results"],
            "offset": 0,
            "continuation_offset": 100,
            "total_characters": 1000,
        }
    ]
    request["input"] = inp
    selected["section"] = "Results"
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["source_navigation"]["status"]
        == "PASS"
    )
    selected["section"] = "Imagined heading"
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["source_navigation"]["status"]
        == "FAIL"
    )
    inp["inspection_windows"][0]["sections"] = []
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["source_navigation"]["status"]
        == tool.UNKNOWN
    )
    selected["section"] = None
    selected["offset"] = 1000
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["source_navigation"]["status"]
        == "FAIL"
    )


def test_unknown_search_capability_allowance_and_denial():
    request, selected = pair()
    inp = json.loads(request["input"])
    selected.update(action="search", query="measurements", discovery_capability_ref="not-offered")
    request["input"] = inp
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["offered_capability"][
            "status"
        ]
        == "FAIL"
    )
    selected["discovery_capability_ref"] = "metadata"
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["offered_capability"][
            "status"
        ]
        == "PASS"
    )
    inp["discovery_available"] = False
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["offered_capability"][
            "status"
        ]
        == "FAIL"
    )
    inp["remaining_actions"] = 0
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["action_allowance"]["status"]
        == "FAIL"
    )
    selected.update(action="inspect", url=inp["candidates"][0]["url"])
    inp["candidates"][0]["eligibility"] = "DENIED"
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["source_navigation"]["status"]
        == "FAIL"
    )


def test_recovery_uses_offered_eligible_reference_not_established_rows():
    request, selected = pair()
    request["input"] = json.loads(request["input"])
    request["input"]["gap_recovery"] = {
        "requirements": [
            {"requirement_ref": "gap:open", "material": True, "status": "UNINSPECTED"},
            {"requirement_ref": "gap:done", "material": True, "status": "ESTABLISHED"},
        ]
    }
    selected["requirement_refs"] = ["gap:done"]
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["recovery_scope"]["status"]
        == "FAIL"
    )
    selected["requirement_refs"] = ["gap:open"]
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["recovery_scope"]["status"]
        == "PASS"
    )
    request["input"]["gap_recovery_closure"] = {"reason": "MODEL_STOP"}
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["recovery_scope"]["status"]
        == "FAIL"
    )


def test_strict_judge_schema_na_insufficient_low_scores_and_real_refs():
    request, selected = pair()
    payload = tool.build_request("decision", tool.decision_context(request, selected))
    value = assessment(payload)
    value["metrics"]["coverage_priority"]["score"] = "N/A"
    value["metrics"]["resource_judgment"]["score"] = tool.UNKNOWN
    entry = value["metrics"]["action_choice_quality"]
    entry["score"] = 2
    assert tool.assessment_errors(value, payload)
    entry["concerns"] = [
        {
            "concern": "Synthetic visible opportunity",
            "evidence_refs": ["#/selected_output/url"],
            "alternative_applicable": True,
            "feasible_alternative": "Inspect the candidate",
            "alternative_refs": ["#/request/input/candidates/0"],
            "alternative_reason": "Captured candidate.",
        }
    ]
    assert not tool.assessment_errors(value, payload)
    entry["concerns"][0]["alternative_refs"] = ["#/future/discovered/table"]
    assert tool.assessment_errors(value, payload)
    entry["score"] = 2.5
    assert tool.assessment_errors(value, payload)


def test_whole_result_requires_retained_material_and_excludes_composer():
    data = bundle()
    data["composer_text"] = "MUST-NOT-LEAK"
    data["review_verdict"] = "MUST-NOT-LEAK"
    context, missing = tool.result_context(data)
    assert not missing
    assert "MUST-NOT-LEAK" not in json.dumps(context)
    payload = tool.build_request("research", context)
    value = assessment(payload)
    value["metrics"]["gap_handling"]["score"] = 5
    value["metrics"]["question_coverage"]["score"] = tool.UNKNOWN
    assert not tool.assessment_errors(value, payload)
    del data["history"]
    assert "history" in tool.result_context(data)[1]


def test_zip_and_extracted_sources_missing_malformed_and_deduplicated(tmp_path):
    request, selected = pair()
    files = {
        "case/decision-0/request.decoded.json": request,
        "case/decision-0/actual-output.json": selected,
        "case/decision-0/capture-metadata.json": {
            "case_id": "case",
            "operation_ref": "op0",
            "decision_step": 0,
        },
        "case/decision-1/missing-capture.json": {"request_exported": False},
        "case/decision-1/capture-metadata.json": {
            "case_id": "case",
            "operation_ref": "op1",
            "run_ref": "synthetic-run",
            "decision_step": 1,
        },
    }
    archive = tmp_path / "private.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        for name, body in files.items():
            stream.writestr(name, json.dumps(body))
    captures = tool.load_captures(archive)
    assert len(captures) == 2 and captures[1]["request"] is None
    tool.prepare(tmp_path / "review", captures, [], "both")
    assert tool.read(tmp_path / "review/summary.json")["cases"] == 3
    extracted = tmp_path / "extracted"
    for name, body in files.items():
        target = extracted / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(body), encoding="utf-8")
    assert len(tool.load_captures(extracted)) == 2
    (extracted / "case/decision-0/request.decoded.json").write_text("{broken", encoding="utf-8")
    broken = tool.load_captures(extracted)
    assert broken[0]["errors"]
    tool.prepare(tmp_path / "broken", broken, [], "decision")
    assert tool.read(tmp_path / "broken/summary.json")["status_counts"]["INVALID_CAPTURE"] == 1


@pytest.mark.parametrize(
    "name", ["../escape.json", "/absolute.json", "C:/absolute.json", "x\\escape.json"]
)
def test_unsafe_zip_paths_never_extract(tmp_path, name):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        info = zipfile.ZipInfo("placeholder")
        info.filename = name
        stream.writestr(info, "{}")
    with pytest.raises(ValueError, match="unsafe"):
        tool.load_captures(archive)


def test_default_cli_is_offline_and_missing_result_is_explicit(tmp_path, monkeypatch):
    request, selected = pair()
    (tmp_path / "request.json").write_text(json.dumps(request), encoding="utf-8")
    (tmp_path / "response.json").write_text(json.dumps(selected), encoding="utf-8")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    process = subprocess.run(
        [
            sys.executable,
            str(Path(tool.__file__)),
            "--request",
            str(tmp_path / "request.json"),
            "--response",
            str(tmp_path / "response.json"),
            "--output-dir",
            str(tmp_path / "review"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    result = json.loads(process.stdout)
    assert result["mode"] == "prepared_without_provider_call"
    assert result["status_counts"] == {"PREPARED": 1, tool.UNKNOWN: 1}
    assert not (tmp_path / "review/batch-admission.json").exists()
    with pytest.raises(ValueError, match="outside Git"):
        tool.private_directory(
            Path(tool.__file__).resolve().parents[2] / "local-dev-private/blocked"
        )


def test_batch_admission_requires_full_ceiling_and_never_dispatches_preparation(
    tmp_path, monkeypatch
):
    tool.prepare(tmp_path, [capture()], [bundle()])
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    for ceiling, approval in [(Decimal("0.000001"), "mock"), (Decimal("1"), "")]:
        with pytest.raises(ValueError, match="ceiling|approval"):
            tool.execute(tmp_path, prices(), ceiling, approval)
    assert not (tmp_path / "batch-admission.json").exists()


@pytest.mark.parametrize(
    "mode", ["success", "network", "unknown", "wrong_model", "incomplete", "invalid", "http_error"]
)
def test_mocked_judging_receipts_unknown_exposure_and_no_retries(tmp_path, monkeypatch, mode):
    tool.prepare(tmp_path, [capture()], [bundle()])
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    calls = []

    def respond(request):
        calls.append(request)
        if mode == "network":
            raise httpx.ReadTimeout("synthetic uncertain response")
        return httpx.Response(
            500 if mode == "http_error" else 200,
            json=provider_response(json.loads(request.content), mode),
        )

    if mode == "success":
        tool.execute(
            tmp_path,
            prices(),
            Decimal("10"),
            "synthetic-unpaid",
            transport=httpx.MockTransport(respond),
        )
        assert len(calls) == 2
        rows = tool.read(tmp_path / "results.json")
        assert all(r["status"] == "JUDGED" for r in rows)
        assert set(rows[0]["metric_scores"]) == set(tool.rubric()["metrics"]["decision"])
        assert set(rows[1]["metric_scores"]) == set(tool.rubric()["metrics"]["research"])
        assert Decimal(tool.read(tmp_path / "summary.json")["known_tariff_usd"]) == Decimal(
            "0.00528"
        )
    else:
        with pytest.raises((ValueError, httpx.ReadTimeout)):
            tool.execute(
                tmp_path,
                prices(),
                Decimal("10"),
                "synthetic-unpaid",
                transport=httpx.MockTransport(respond),
            )
        assert len(calls) == 1
        summary = tool.read(tmp_path / "summary.json")
        assert summary["status_counts"] == {"JUDGE_FAILED": 1, "PREPARED": 1}
        if mode in {"network", "unknown", "wrong_model"}:
            assert Decimal(summary["unresolved_exposure_usd"]) > 0
        else:
            assert Decimal(summary["known_tariff_usd"]) == Decimal("0.00264")
    with pytest.raises(ValueError, match="prior batch admission"):
        tool.execute(
            tmp_path,
            prices(),
            Decimal("10"),
            "synthetic-unpaid",
            transport=httpx.MockTransport(respond),
        )
    assert "synthetic-key" not in "".join(
        p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json")
    )


def test_a_judge_score_cannot_override_mechanical_failure(tmp_path, monkeypatch):
    request, selected = pair()
    selected["offset"] = -1
    tool.prepare(tmp_path, [capture(request, selected)], [], "decision")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    tool.execute(
        tmp_path,
        prices(),
        Decimal("10"),
        "synthetic-unpaid",
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json=provider_response(json.loads(request.content)))
        ),
    )
    row = tool.read(tmp_path / "results.json")[0]
    assert row["status"] == "JUDGED" and row["mechanical_status"] == "FAIL"
    assert all(score == 5 for score in row["metric_scores"].values())


def test_mocked_judge_preserves_numeric_na_and_insufficient_scores_at_both_levels(
    tmp_path, monkeypatch
):
    tool.prepare(tmp_path, [capture()], [bundle()])
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)

    def respond(request):
        value = provider_response(json.loads(request.content))
        judgment = json.loads(value["output"][0]["content"][0]["text"])
        scores = [4, "N/A", tool.UNKNOWN, 5]
        for entry, score in zip(judgment["metrics"].values(), scores, strict=False):
            entry["score"] = score
        value["output"][0]["content"][0]["text"] = json.dumps(judgment)
        return httpx.Response(200, json=value)

    tool.execute(
        tmp_path,
        prices(),
        Decimal("10"),
        "synthetic-unpaid",
        transport=httpx.MockTransport(respond),
    )
    rows = tool.read(tmp_path / "results.json")
    for row in rows:
        scores = row["metric_scores"].values()
        assert row["status"] == "JUDGED"
        assert 4 in scores and "N/A" in scores and tool.UNKNOWN in scores


def test_comparison_preserves_missing_cases_regressions_and_protocol(tmp_path):
    baseline, candidate = tmp_path / "baseline", tmp_path / "candidate"
    tool.prepare(baseline, [capture(), capture(identity="call-2", step=1)], [], "decision")
    tool.prepare(candidate, [capture()], [], "decision")
    for folder, score in [(baseline, 5), (candidate, 1)]:
        rows = tool.read(folder / "results.json")
        rows[0]["metric_scores"] = {m: score for m in tool.rubric()["metrics"]["decision"]}
        (folder / "results.json").write_text(json.dumps(rows), encoding="utf-8")
    result = tool.compare(candidate, baseline)
    assert (
        result["paired_changes"][0]["metrics"]["action_choice_quality"]["direction"] == "REGRESSION"
    )
    assert result["paired_changes"][1]["status"] == "MISSING_CANDIDATE"
    summary = tool.read(candidate / "summary.json")
    summary["protocol"]["model"] = "different-model"
    (candidate / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    with pytest.raises(ValueError, match="settings differ"):
        tool.compare(candidate, baseline)


def test_retained_result_adapter_selects_exact_run_and_excludes_review_and_composer(tmp_path):
    case = tmp_path / "cases/example"
    case.mkdir(parents=True)
    (case / "outcome.json").write_text(json.dumps({"run": "wanted"}), encoding="utf-8")
    data = {
        "research_runs": [
            {
                "run_ref": "wanted",
                "runtime_run_ref": "runtime-wanted",
                "admission": {"intent": {"goal": "accepted original"}},
            },
            {"run_ref": "other", "admission": {"intent": {"goal": "MUST-NOT-LEAK"}}},
        ],
        "research_completions": [
            {
                "run_ref": "wanted",
                "body": {"proposal": bundle()["research_output"], "review": "MUST-NOT-LEAK"},
            },
            {"run_ref": "other", "body": {"proposal": "MUST-NOT-LEAK"}},
        ],
        "runs": [
            {
                "run_id": "runtime-wanted",
                "record": {
                    "working_state": {"history": [{"action": "inspect"}], "inspection_windows": []}
                },
            }
        ],
        "research_observations": [
            {"run_ref": "wanted", "body": {"excerpt": "Original passage"}},
            {"run_ref": "other", "body": "MUST-NOT-LEAK"},
        ],
        "final_briefs": ["MUST-NOT-LEAK"],
    }
    source = case / "retained-records.json"
    source.write_text(json.dumps(data), encoding="utf-8")
    before = source.read_bytes()
    extracted = tool.retained_bundles(tmp_path)
    assert len(extracted) == 1
    assert "MUST-NOT-LEAK" not in json.dumps(extracted)
    assert extracted[0]["history"] == [{"action": "inspect"}]
    assert extracted[0]["provenance"]["retained_artifact_sha256"] == tool.digest(before)
    assert source.read_bytes() == before
    assert not tool.result_context(extracted[0])[1]


def test_empty_result_object_is_not_authentic_result_material():
    data = bundle()
    data["research_output"] = {}
    assert "retained research_output.outcome" in tool.result_context(data)[1]


def test_bare_canonical_reference_cannot_prepare_a_whole_result_judge(tmp_path):
    data = bundle()
    data["accepted_need"] = {"canonical_ref": "intent:original", "canonical_version": 1}
    context, missing = tool.result_context(data)
    assert any("full accepted question" in reason for reason in missing)
    tasks = tool.prepare(tmp_path, [], [data], "research")
    assert tasks[0]["status"] == tool.UNKNOWN
    assert not list(tmp_path.glob("*/judge-request.json"))
    assert tool.resolve(context, "#/research/accepted_need/canonical_ref") == "intent:original"


@pytest.mark.parametrize(
    "mismatch",
    [None, "owner", "conversation", "reference", "version", "ambiguous", "missing_binding"],
)
def test_canonical_resolution_requires_exact_retained_original(tmp_path, mismatch):
    case = tmp_path / "cases/example"
    case.mkdir(parents=True)
    (case / "outcome.json").write_text(json.dumps({"run": "wanted"}), encoding="utf-8")
    canonical = {
        "canonical_ref": "intent:original",
        "version": 1,
        "conversation_id": "conversation:original",
        "semantic_payload": {"goal": {"text": "The accepted question, not the result's claim."}},
    }
    row = {
        "owner_scope": "original-owner",
        "conversation_id": "conversation:original",
        "version": 1,
        "body": canonical,
    }
    data = {
        "research_runs": [
            {
                "run_ref": "wanted",
                "owner_scope": "original-owner",
                "conversation_id": "conversation:original",
                "admission": {
                    "intent": {"canonical_ref": "intent:original", "canonical_version": 1}
                },
            }
        ],
        "research_completions": [
            {"run_ref": "wanted", "body": {"proposal": bundle()["research_output"]}}
        ],
        "research_events": [{"run_ref": "wanted", "body": {"kind": "research.inspect"}}],
        "canonical_versions": [row],
    }
    if mismatch == "owner":
        row["owner_scope"] = "foreign-owner"
    elif mismatch == "conversation":
        row["conversation_id"] = "conversation:foreign"
    elif mismatch == "reference":
        canonical["canonical_ref"] = "intent:other"
    elif mismatch == "version":
        row["version"] = 2
    elif mismatch == "ambiguous":
        data["canonical_versions"].append(copy.deepcopy(row))
    elif mismatch == "missing_binding":
        row.pop("owner_scope")
        data["research_runs"][0].pop("owner_scope")
    (case / "retained-records.json").write_text(json.dumps(data), encoding="utf-8")
    result = tool.retained_bundles(tmp_path)[0]
    if mismatch is None:
        assert result["accepted_need"] == canonical
        assert not tool.result_context(result)[1]
    else:
        assert result["accepted_need"] is None
        assert any("accepted" in reason for reason in tool.result_context(result)[1])


def test_retained_action_events_supply_history_when_wrapper_state_is_not_exported(tmp_path):
    case = tmp_path / "cases/example"
    case.mkdir(parents=True)
    (case / "outcome.json").write_text(json.dumps({"run": "wanted"}), encoding="utf-8")
    event = {
        "kind": "research.inspect",
        "summary": "Original tool receipt",
        "data": {"status": "OK", "offset": 0},
    }
    data = {
        "research_runs": [
            {
                "run_ref": "wanted",
                "runtime_run_ref": "wrapped",
                "admission": {"intent": {"goal": "accepted question"}},
            }
        ],
        "research_completions": [
            {"run_ref": "wanted", "body": {"proposal": bundle()["research_output"]}}
        ],
        "runs": [],
        "research_events": [
            {"run_ref": "wanted", "body": event},
            {
                "run_ref": "wanted",
                "body": {"kind": "evaluation.completed", "summary": "MUST-NOT-LEAK"},
            },
        ],
    }
    (case / "retained-records.json").write_text(json.dumps(data), encoding="utf-8")
    result = tool.retained_bundles(tmp_path)[0]
    assert result["history"] == [event]
    assert "MUST-NOT-LEAK" not in json.dumps(result)
    assert not tool.result_context(result)[1]


def test_no_result_bundle_insufficiency_has_a_resolvable_evidence_pointer():
    context, missing = tool.result_context(None)
    assert missing
    record = tool.unavailable("research", "Missing whole result")
    assert all(
        tool.resolve(context, entry["evidence_refs"][0]) for entry in record["metrics"].values()
    )


def test_case_only_result_bundle_does_not_duplicate_journey(tmp_path):
    data = bundle()
    del data["run_ref"]
    tasks = tool.prepare(tmp_path, [capture()], [data])
    assert len(tasks) == 2
    assert all(t["status"] == "PREPARED" for t in tasks)


def test_schema_ref_ids_and_invalid_local_reference_are_preserved_as_invalid(tmp_path):
    request, selected = pair()
    request["text"]["format"]["schema"] = {"$id": "https://example.org", "type": "object"}
    tool.prepare(tmp_path, [capture(request, selected)], [], "decision")
    assert tool.read(tmp_path / "results.json")[0]["status"] == "INVALID_CAPTURE"


def test_partial_navigation_and_useful_continuation_do_not_force_fewer_actions():
    request, selected = pair()
    inp = json.loads(request["input"])
    inp["observations"] = [
        {"observation_ref": "o1", "source_url": selected["url"], "excerpt": "Opening"}
    ]
    inp["inspection_windows"] = [
        {
            "observation_ref": "o1",
            "sections": [],
            "continuation_offset": 100,
            "total_characters": 1000,
        }
    ]
    request["input"] = inp
    selected["offset"] = 100
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["source_navigation"]["status"]
        == "PASS"
    )
    selected["offset"] = 500
    assert (
        tool.decision_context(request, selected)["mechanical_checks"]["source_navigation"]["status"]
        == "FAIL"
    )


def test_provider_argument_contract_must_match_offered_capability():
    request, selected = pair()
    request["input"] = json.loads(request["input"])
    selected.update(
        action="search",
        query="study",
        discovery_capability_ref="metadata",
        provider_options={"tavily": {"topic": "general"}},
    )
    checks = tool.decision_context(request, selected)["mechanical_checks"]
    assert checks["offered_capability"]["status"] == "FAIL"


def test_zip_duplicate_members_and_raw_decoded_disagreement(tmp_path):
    request, selected = pair()
    archive = tmp_path / "duplicate.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("request.json", json.dumps(request))
        with pytest.warns(UserWarning, match="Duplicate"):
            z.writestr("request.json", json.dumps(request))
    with pytest.raises(ValueError, match="duplicate"):
        tool.load_captures(archive)
    archive = tmp_path / "disagree.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("request.raw.json", json.dumps(request))
        z.writestr("request.decoded.json", json.dumps({**request, "input": {"different": True}}))
        z.writestr("actual-output.json", json.dumps(selected))
    records = tool.load_captures(archive)
    assert "disagree" in records[0]["errors"][0]


def test_prepared_artifacts_are_immutable_and_stale_lock_is_retained(tmp_path, monkeypatch):
    tool.prepare(tmp_path, [capture()], [], "decision")
    before = (tmp_path / "prepared.json").read_bytes()
    tool.prepare(tmp_path, [capture()], [], "decision")
    assert (tmp_path / "prepared.json").read_bytes() == before
    modified = capture()
    modified["output"]["summary"] = "different selected output"
    with pytest.raises(ValueError, match="different retained"):
        tool.prepare(tmp_path, [modified], [], "decision")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    (tmp_path / "operator.lock").write_text("stale operator", encoding="utf-8")
    with pytest.raises(FileExistsError):
        tool.execute(tmp_path, prices(), Decimal("10"), "synthetic")
    assert (tmp_path / "operator.lock").read_text(encoding="utf-8") == "stale operator"
    assert not (tmp_path / "batch-admission.json").exists()


@pytest.mark.parametrize(
    "change",
    ["missing_cache", "negative_tokens", "bool_tokens", "excess_cache", "malformed_body", "echo"],
)
def test_uncertain_usage_or_invalid_body_retains_exposure_and_stops(tmp_path, monkeypatch, change):
    tool.prepare(tmp_path, [capture()], [bundle()])
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    calls = []

    def respond(request):
        calls.append(request)
        value = provider_response(json.loads(request.content))
        if change == "malformed_body":
            return httpx.Response(200, content=b"not json")
        if change == "echo":
            return httpx.Response(200, content=b"synthetic-key")
        if change == "missing_cache":
            value["usage"]["input_tokens_details"]["cached_tokens"] = None
        elif change == "negative_tokens":
            value["usage"]["input_tokens"] = -1
        elif change == "bool_tokens":
            value["usage"]["output_tokens"] = True
        elif change == "excess_cache":
            value["usage"]["input_tokens_details"]["cached_tokens"] = 2000
        return httpx.Response(200, json=value)

    with pytest.raises(ValueError):
        tool.execute(
            tmp_path, prices(), Decimal("10"), "synthetic", transport=httpx.MockTransport(respond)
        )
    assert len(calls) == 1
    assert Decimal(tool.read(tmp_path / "summary.json")["unresolved_exposure_usd"]) > 0
    assert "synthetic-key" not in "".join(
        p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json")
    )


def test_research_comparison_requires_explicit_same_opportunity_scope(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    tool.prepare(old, [], [bundle()], "research")
    tool.prepare(new, [], [bundle()], "research")
    assert tool.compare(new, old)["paired_changes"][0]["status"] == "MISSING_COMPARISON_SCOPE"
