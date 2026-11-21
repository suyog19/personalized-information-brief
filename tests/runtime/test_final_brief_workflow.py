"""Real Dapr/PostgreSQL final communication; model/source/IAM fixtures only."""

import asyncio
import os
from uuid import uuid4

import httpx
import pytest

from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.identity.models import Principal
from tests.capability_support import set_capabilities
from tests.runtime.integrated_research_support import application, install
from tests.runtime.launch_diagnostics import observe_launch
from tests.runtime.test_integrated_research_workflow import Authentication, run
from tests.runtime.test_integrated_research_workflow import research_worker as research_worker

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="isolated PostgreSQL/Dapr required"
)


@pytest.mark.parametrize(
    "mode",
    [
        "supported",
        "reader",
        "partial",
        "gap-baseline",
        "inconclusive",
        "reject",
        "revision",
        "failed",
        "research-veto",
        "world",
        "attention",
        "attention-writing",
        "attention-world",
        "attention-correction-world",
        "attention-correction-reject",
        "attention-correction-resource",
        "attention-unrenderable",
        "attention-rights",
        "attention-rights-repeat",
        "correction",
        "correction-context",
        "correction-attention-world",
        "correction-persistent",
        "correction-overflow",
        "correction-last-step",
        "correction-sequence",
        "research-veto-review-report",
        "attention-correction-world-review-report",
        "attention-correction-reject-review-report",
        "attention-rights-repeat-review-report",
    ],
)
def test_durable_final_composition_history_and_withholding(
    research_worker, mode, monkeypatch, request
):
    review_report = mode.endswith("-review-report")
    mode = mode.removesuffix("-review-report")
    selected_writing = mode == "attention-writing"
    if selected_writing:
        mode = "attention"
    monkeypatch.setattr(
        ResearchApplicationService, "start", observe_launch(ResearchApplicationService.start)
    )
    research_worker("brief-" + mode)

    async def exercise():
        app, research, program = application(DSN, "brief-" + mode)
        settings = await research.capabilities.current()

        def restore_capabilities():
            run(
                set_capabilities(
                    app.database,
                    continue_after_review_rejection=settings.continue_after_review_rejection,
                    enable_brief_composition=settings.enable_brief_composition,
                    enable_world_knowledge=settings.enable_world_knowledge,
                    enable_attention_intelligence=settings.enable_attention_intelligence,
                )
            )

        # Runtime shards share a test database. Preserve the next test's starting controls.
        request.addfinalizer(restore_capabilities)
        if review_report:
            from pathlib import Path

            research.demo_source_root = Path("synthetic-review-demo")
        if selected_writing:
            from pib.application.research_capabilities import research_capability_snapshot

            # Explicit current admission over the same synthetic legacy source
            # adapter. Other modes remain historical compatibility witnesses.
            research.research_capabilities = research_capability_snapshot(
                reader_composition=False,
                inspection_feedback=False,
                html_selection=False,
                pdf_inspection=False,
            )
        await set_capabilities(
            app.database,
            continue_after_review_rejection=review_report,
            enable_brief_composition=True,
            enable_world_knowledge=mode
            in {
                "world",
                "attention-world",
                "correction-attention-world",
                "attention-correction-world",
            },
            enable_attention_intelligence=(
                mode.startswith("attention") or mode == "correction-attention-world"
            ),
        )
        await install(app, program)
        product = product_api(app, Authentication())
        product.research = research
        product.workbench.research = research
        token = "brief-" + uuid4().hex
        principal = Principal(user_id="runtime-test:" + token)
        product.workbench.dev_owners = frozenset({principal})
        api = RuntimeAPI(app, Authentication(), product=product)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer " + token}
            created = await client.post(
                "/api/v1/tracking", headers=headers, json={"message": "direct"}
            )
            assert created.status_code == 202
            path = "/api/v1/tracking/" + created.json()["id"]
            async with asyncio.timeout(60):
                while True:
                    await product.service.reconcile_presentations()
                    saved = await client.get(path, headers=headers)
                    if saved.json()["state"] == "saved":
                        break
                    await asyncio.sleep(0.2)
            write_headers = {**headers, "If-Match": saved.headers["etag"]}
            launched = await client.post(path + "/research", headers=write_headers, json={})
            assert launched.status_code == 202, launched.json()
            ref = launched.json()["run_id"]
            async with asyncio.timeout(60):
                while True:
                    response = await client.get(path + "/research/" + ref, headers=headers)
                    assert response.status_code == 200, response.json()
                    if response.json()["status"] in {"COMPLETED", "FAILED"}:
                        break
                    await asyncio.sleep(0.2)
            view = response.json()
            listing = await client.get(path + "/briefs", headers=headers)
            assert listing.status_code == 200, listing.json()
            admin = await client.get(path + "/workbench", headers=write_headers)
            assert admin.status_code == 200, admin.json()
            diagnostics = admin.json()["research"]
            if review_report:
                report = view["review_report"]
                assert report == diagnostics["review_report"]
                assert report[-1] == {
                    "checkpoint": "Final publication",
                    "verdict": "PUBLISHED" if mode == "attention-correction-world" else "WITHHELD",
                }
                if mode.startswith("attention-correction"):
                    attention_reviews = [
                        row["verdict"] for row in report if row["checkpoint"] == "Attention Review"
                    ]
                    assert attention_reviews == [
                        "WITHHELD",
                        "WITHHELD" if mode.endswith("reject") else "ACCEPT",
                    ]
            else:
                assert "review_report" not in view
            if mode == "reader":
                assert diagnostics["composition"]["prompt_version"] == "brief-composition-v0.15"
                assert diagnostics["composition"]["fidelity_version"] == "brief-fidelity-v0.16"
                assert "presentation_binding_fingerprint" not in diagnostics["composition"]
            if mode.startswith("attention-rights"):
                assert view["status"] == "COMPLETED", diagnostics.get("runtime_error")
                composition = diagnostics["composition"]
                assert len(composition["attempts"]) == 2
                assert all(a["fidelity"]["verdict"] == "ACCEPT" for a in composition["attempts"])
                assert composition["attempts"][0]["withholding_reason"].startswith(
                    "source-passage-release-v0.1"
                )
                final = next(
                    e for e in diagnostics["events"] if e["kind"] == "brief.publication.completed"
                )
                expected = "WITHHELD" if mode.endswith("repeat") else "PUBLISHED"
                assert final["data"]["disposition"] == expected
                assert view["final_brief_status"] == view["publication"]["disposition"] == expected
                assert "pending" not in final["summary"].lower()
                if mode.endswith("repeat"):
                    assert listing.json()["briefs"] == []
                    assert final["data"]["reason"] == "source-passage-release-v0.1"
                else:
                    briefs = listing.json()["briefs"]
                    assert len(briefs) == 1
                    detail = (
                        await client.get(path + "/briefs/" + briefs[0]["brief_id"], headers=headers)
                    ).json()
                    assert detail["content"]["findings"][0]["text"] == (
                        "The reported measurement has a value of 42."
                    )
                    assert detail["sources"] and detail["sources"][0]["source_url"]
                    assert (
                        await client.get(path + "/briefs", headers=headers)
                    ).json() == listing.json()
                return
            if os.environ.get("PIB_TEST_RESEARCH_DIAGNOSTIC_PROFILE") == "1":
                assert program.limits.max_model_calls == 20
                assert program.limits.max_total_tokens == 500000
                assert program.limits.max_cost_usd == 2
                allowances = [
                    e for e in diagnostics["events"] if e["kind"] == "execution.allowance"
                ]
                assert allowances
                assert allowances[0]["data"]["finishing_model_calls"] == (
                    10
                    if (mode.startswith("attention") or mode == "correction-attention-world")
                    else 8
                )
                operations = [
                    e for e in diagnostics["events"] if e["kind"] == "operation.completed"
                ]
                assert operations
                assert all(
                    "cost_usd" in e["data"]["usage"]
                    for e in operations
                    if e["data"]["status"] == "SUCCEEDED"
                )
                assert all("latency_ms" in e["data"]["usage"] for e in operations)
            if mode.startswith("correction"):
                evaluations = [
                    e for e in diagnostics["events"] if e["kind"] == "evaluation.completed"
                ]
                assert evaluations[0]["data"]["verdict"] == "REJECT"
                if mode == "correction-overflow":
                    assert len(evaluations) == 1 and not listing.json()["briefs"]
                    admission = next(
                        e
                        for e in diagnostics["events"]
                        if e["kind"] == "research.correction.admission"
                    )
                    assert admission["data"]["reason"] == "FEEDBACK_OVERFLOW"
                    return
                assert len(evaluations) == 2
                assert any(
                    e["kind"] == "research.correction.completed" for e in diagnostics["events"]
                )
                if mode == "correction-persistent":
                    assert evaluations[1]["data"]["verdict"] == "REJECT"
                    assert not listing.json()["briefs"]
                    return
                assert evaluations[1]["data"]["verdict"] == "ACCEPT"
                # Correction does not add another discovery or inspection.
                assert (
                    len(
                        [
                            e
                            for e in diagnostics["events"]
                            if e["kind"] in {"research.search", "research.inspect"}
                        ]
                    )
                    == 2
                )
            if mode == "attention-correction-resource":
                # Explicit legacy-version witness: preserve the original low-call
                # Attention refusal without weakening current finishing reservations.
                launch = await research.sessions.launch(principal, ref)
                assert launch is not None
                assert launch.start.limits.max_model_calls == program.limits.max_model_calls == 12
                assert not {
                    "research-review-audit-repair",
                    "research-reference-repair",
                }.intersection(launch.start.versions.capability_versions)
                # Earlier bounded research repair uses the available correction headroom.
                evaluations = [
                    e for e in diagnostics["events"] if e["kind"] == "evaluation.completed"
                ]
                assert [e["data"]["verdict"] for e in evaluations] == ["REJECT", "ACCEPT"]
                declined = next(
                    e for e in diagnostics["events"] if e["kind"] == "attention.correction.declined"
                )
                assert declined["data"]["reason"] == "ATTENTION_CORRECTION_MODEL_CALL_HEADROOM"
                assert not listing.json()["briefs"]
                assert view["publication_stopped_at"] == "ATTENTION"
                assert "remaining resources" in view["error"]
                assert not any(
                    e["kind"] == "brief.composition.started" for e in diagnostics["events"]
                )
                return
            if mode in {"attention-correction-world", "attention-correction-reject"}:
                correction_events = [
                    e
                    for e in diagnostics["events"]
                    if e["kind"].startswith("attention.correction.")
                ]
                assert [e["kind"] for e in correction_events] == [
                    "attention.correction.requested",
                    "attention.correction.started",
                    "attention.correction.failed"
                    if mode.endswith("reject")
                    else "attention.correction.completed",
                ]
                if mode.endswith("reject"):
                    assert not listing.json()["briefs"]
                    assert view["publication_stopped_at"] == "ATTENTION"
                    assert "Independent Attention review rejected" in view["error"]
                    assert not any(
                        e["kind"] == "brief.composition.started" for e in diagnostics["events"]
                    )
                    failure = next(
                        e for e in diagnostics["events"] if e["kind"] == "attention.failed"
                    )
                    assert failure["data"]["failure_category"] == "INDEPENDENT_REVIEW_VETO"
                    assert failure["data"]["brief_outcome"] == "NOT_PUBLISHED"
                    return
                assert correction_events[-1]["data"]["reason"] == "FRESH_REVIEW_ACCEPTED"
            if mode == "attention-unrenderable":
                assert view["status"] == "COMPLETED" and view["final_brief_status"] == "WITHHELD"
                assert listing.json()["briefs"] == []
                composition = diagnostics["composition"]
                attempt = composition["attempts"][0]
                assert len(composition["attempts"]) == 1 and attempt["content"] is None
                assert attempt["fidelity"] is None and attempt["rendering_conflict"]
                event = next(
                    e for e in diagnostics["events"] if e["kind"] == "brief.rendering.unrenderable"
                )
                assert event["actor"] == "composer"
                assert (
                    event["data"]["package_fingerprint"]
                    == attempt["rendering_conflict"]["package_fingerprint"]
                )
                assert "conflict" not in event["data"]
                assert research.attention is not None
                exposures, commitments, _ = await research.attention.repository.history(
                    principal, (created.json()["id"],)
                )
                assert not exposures and commitments
                assert all(
                    c.publication_ref is None and c.state in {"OPEN", "BLOCKED"}
                    for c in commitments
                )
                # Explicit existing orchestration may admit one bounded reassessment.
                rerun = await client.post(
                    path + "/research", headers=write_headers, json={"rerun_of": ref}
                )
                assert rerun.status_code == 202 and rerun.json()["run_id"] != ref
                second_ref = rerun.json()["run_id"]
                async with asyncio.timeout(60):
                    while True:
                        second = (
                            await client.get(path + "/research/" + second_ref, headers=headers)
                        ).json()
                        if second["status"] in {"COMPLETED", "FAILED"}:
                            break
                        await asyncio.sleep(0.2)
                assert (
                    second["status"] == "COMPLETED" and second["final_brief_status"] == "WITHHELD"
                )
                prior = await client.get(path + "/workbench?run_id=" + ref, headers=write_headers)
                assert prior.json()["research"]["composition"] == composition
                assert (await client.get(path + "/briefs", headers=headers)).json()["briefs"] == []
                return
            if mode in {"reject", "failed", "research-veto"}:
                assert listing.json()["briefs"] == []
                if mode == "reject":
                    assert diagnostics["composition"]["disposition"] == "WITHHELD"
                    assert len(diagnostics["composition"]["attempts"]) == 2
                    assert view["final_brief_status"] == "WITHHELD"
                elif mode == "failed":
                    assert view["status"] == "FAILED"
                    assert any(
                        e["kind"] == "brief.composition.failed" for e in diagnostics["events"]
                    )
                else:
                    assert diagnostics["evaluation"]["verdict"] == "REJECT"
                    assert view["publication"]["disposition"] == "WITHHELD"
                    assert not any(
                        e["kind"] == "brief.composition.started" for e in diagnostics["events"]
                    )
                return
            assert view["status"] == "COMPLETED", {
                "status": view["status"],
                "error": view.get("error"),
                "runtime_error": diagnostics.get("runtime_error"),
            }
            if mode in {
                "world",
                "attention-world",
                "correction-attention-world",
                "attention-correction-world",
            }:
                assert view["knowledge_commit"] == "COMMITTED"
                assert view["developments"][0]["current"] == "Measured result 42."
                assert diagnostics["knowledge_proposal"]["updates"]
                assert (
                    diagnostics["evaluation"]["criteria_version"]
                    == "independent-research-review-v0.7"
                )
            briefs = listing.json()["briefs"]
            assert len(briefs) == 1
            brief_id = briefs[0]["brief_id"]
            expected = {
                "partial": "PARTIAL",
                "gap-baseline": "PARTIAL",
                "inconclusive": "INCONCLUSIVE",
            }.get(mode, "SUFFICIENT")
            assert briefs[0]["assessment"] == expected
            assert len(diagnostics["composition"]["attempts"]) == (2 if mode == "revision" else 1)
            route = path + "/briefs/" + brief_id
            detail = (await client.get(route, headers=headers)).json()
            if mode == "gap-baseline":
                runtime = await research.sessions.runtime_record(principal, ref)
                assert program.specialization_skill_ids
                assert runtime.working_state["gap_recovery_declined"] == "GAP_CAPACITY_INPUT_BOUND"
                assert runtime.working_state["gap_recovery_actions"] == 0
                completion = await research.sessions.completion(principal, ref)
                latest = [e for e in diagnostics["events"] if e["kind"] == "research.decision"][-1]
                assert (
                    latest["event_ref"]
                    == completion.review.assessment_ref.removesuffix(":review") + ":decision"
                )
                assert (
                    len(
                        [
                            e
                            for e in diagnostics["events"]
                            if e["kind"] == "research.gap-recovery.baseline-retained"
                        ]
                    )
                    == 1
                )
            if mode == "attention":
                searches = [e for e in diagnostics["events"] if e["kind"] == "research.search"]
                assert searches[0]["data"]["missing_optional_titles"] == 1
                assert (
                    "The result describes a July 2026 test, not a new October event."
                    in detail["content"]["limitations"]
                )
                retained = await research.sessions.launch(principal, ref)
                async with app.database.transaction() as cx:
                    rows = await (
                        await cx.execute(
                            "SELECT operation_ref,record->'attribution' AS attribution "
                            "FROM pii.operations WHERE run_id=%s AND operation_ref LIKE %s",
                            (retained.start.agent_run_id, "atd_%"),
                        )
                    ).fetchall()
                operations = {r["operation_ref"].rsplit(":", 1)[-1]: r["attribution"] for r in rows}
                assert set(operations) == {"propose", "review"}
                suffix = "-commitment-authority-v0.1" if selected_writing else ""
                assert operations["propose"]["schema_version"] == "attention-v0.3" + suffix
                assert operations["propose"]["prompt_version"] == "attention-proposal-v0.8" + suffix
                assert operations["review"]["schema_version"] == "attention-review-v0.3"
                assert operations["review"]["prompt_version"] == "attention-review-v0.7" + suffix
            if mode in {
                "attention",
                "attention-world",
                "correction-attention-world",
                "attention-correction-world",
            }:
                event = next(
                    e for e in diagnostics["events"] if e["kind"] == "brief.composition.started"
                )
                assert event["data"]["prompt_version"] == (
                    "brief-composition-v0.16" if selected_writing else "brief-composition-v0.11"
                )
                assert event["data"].get("writing_profile") == (
                    "brief-selected-writing:v0.1" if selected_writing else None
                )
                assert event["data"]["fidelity_version"] == "brief-fidelity-v0.13"
                assert (
                    diagnostics["composition"]["prompt_version"] == event["data"]["prompt_version"]
                )
                assert (
                    detail["attention"]["personalization_influence"]
                    == "No personal narrative was used."
                )
                assert detail["feedback_available"]
                feedback = {
                    "idempotency_key": "same-feedback",
                    "kind": "RELEVANCE",
                    "expression": "This measurement helped answer my question.",
                    "scope": "BRIEF",
                }
                for _ in range(2):
                    response = await client.post(
                        route + "/feedback", headers=headers, json=feedback
                    )
                    assert response.status_code == 200, response.json()
                feedback["expression"] = "Changed payload must conflict."
                assert (
                    await client.post(route + "/feedback", headers=headers, json=feedback)
                ).status_code != 200
            assert detail["content"]["title"] == "Synthetic final brief"
            assert "composition" not in detail
            assert (
                await client.get(route, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404
            for _ in range(2):
                assert (
                    await client.post(path + "/research", headers=write_headers, json={})
                ).json()["run_id"] == ref
                assert (
                    len((await client.get(path + "/briefs", headers=headers)).json()["briefs"]) == 1
                )
            if mode in {
                "world",
                "attention-world",
                "correction-attention-world",
                "attention-correction-world",
            }:
                rerun = await client.post(
                    path + "/research", headers=write_headers, json={"rerun_of": ref}
                )
                assert rerun.status_code == 202, rerun.json()
                second_ref = rerun.json()["run_id"]
                assert second_ref != ref
                async with asyncio.timeout(60):
                    while True:
                        second = (
                            await client.get(path + "/research/" + second_ref, headers=headers)
                        ).json()
                        if second["status"] in {"COMPLETED", "FAILED"}:
                            break
                        await asyncio.sleep(0.2)
                assert second["status"] == "COMPLETED", second
                assert second["knowledge_commit"] == "COMMITTED"
                assert second["developments"][0]["changes"] == ["REPEATED_INFORMATION", "NO_CHANGE"]
                assert second["developments"][0]["previous"] == "Measured result 42."
                second_record = await research.sessions.runtime_record(principal, second_ref)
                lookups = [
                    x
                    for x in second_record.working_state["history"]
                    if x["action"] == "retrieve_knowledge"
                ]
                # The researcher deliberately skips optional World retrieval.
                # Application continuity assembly must still supply the prior Signal.
                assert lookups == []
                assert len(second_record.working_state["world_context"]) == 1
                assert (
                    second_record.working_state["world_context"][0]["update"]["understanding"]
                    == "Measured result 42."
                )
                before_replay = second_record.working_state["world_context"]
                assert (
                    await client.post(
                        path + "/research", headers=write_headers, json={"rerun_of": ref}
                    )
                ).json()["run_id"] == second_ref
                assert (
                    await research.sessions.runtime_record(principal, second_ref)
                ).working_state["world_context"] == before_replay
                assert (await client.get(route, headers=headers)).json()["content"] == detail[
                    "content"
                ]
                assert (
                    len((await client.get(path + "/briefs", headers=headers)).json()["briefs"]) == 2
                )
            changed = await client.post(
                path + "/changes", headers=write_headers, json={"message": "direct updated"}
            )
            assert changed.status_code == 202
            historical = (await client.get(route, headers=headers)).json()
            assert not historical["current_need"]
            assert historical["content"] == detail["content"]
            async with asyncio.timeout(60):
                while True:
                    await product.service.reconcile_presentations()
                    revised = await client.get(path, headers=headers)
                    if revised.json()["state"] == "saved":
                        break
                    await asyncio.sleep(0.2)
            archive = await client.get(
                path + "/workbench",
                headers={
                    **headers,
                    "If-Match": revised.headers["etag"],
                },
            )
            assert archive.status_code == 200, archive.json()
            assert archive.json()["brief_history"][0]["run_ref"] == ref
            assert not archive.json()["brief_history"][0]["current_need"]
            assert (await client.get(path + "/research/" + ref, headers=headers)).json()[
                "status"
            ] == "SUPERSEDED"

    run(exercise())
