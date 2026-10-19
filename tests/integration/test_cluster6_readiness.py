"""Bounded synthetic journey on real isolated PostgreSQL and existing Runtime.

No provider/network clients or real financial records. Fixture semantics do not
establish privacy/model quality, browser acceptance or real-IAM readiness.
"""

import json
import os
from datetime import timedelta

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import (
    LocalKnowledgePrivacy,
    PrivacyDecision,
    TaskPrivacyDecision,
)
from pib.adapters.postgres.conversations import PostgresConversations
from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.brief_evidence import BriefEvidenceAccess
from pib.application.models import ProductError
from pib.application.services.conversations import OpenConversation, SubmitConversation
from pib.bootstrap.conversation_budget import ConversationAllowance, ConversationFinancialBinding
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.core.conversation import ContextManifest, ConversationProposal
from pib.core.errors import PortError
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint
from tests.integration.test_conversation_execution import BriefRights, prepared
from tests.integration.test_conversations import fixture
from tests.integration.test_focused_investigations import focused_fixture
from tests.integration.test_research_storage import RetentionPolicy, run

pytestmark = pytest.mark.skipif(not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PG")


@pytest.mark.parametrize("defect", [None, "denied", "missing", "digest", "permit", "duplicate"])
def test_original_evidence_access_matches_snapshot_and_never_uses_assessment_quotes(defect):
    async def exercise():
        db, owner, _, fence, briefs = await fixture()
        brief = await briefs.get(owner, fence.tracking_ref, fence.brief_ref)
        assert brief.observations[0].excerpt is None
        sessions = PostgresResearchSessions(db)
        reads = []

        class Sources:
            async def retained_record(self, principal, ref):
                reads.append("record")
                return await sessions.retained_record(principal, ref)

            async def observations(self, principal, ref):
                values = await sessions.observations(principal, ref)
                if defect == "missing":
                    return ()
                if defect == "digest":
                    return (values[0].model_copy(update={"content_sha256": "f" * 64}),)
                return values * 2 if defect == "duplicate" else values

            async def permits(self, principal, ref):
                values = await sessions.permits(principal, ref)
                return (
                    (values[0].model_copy(update={"rights_ref": "foreign"}),)
                    if defect == "permit"
                    else values
                )

        reader = BriefEvidenceAccess(Sources(), BriefRights(), RetentionPolicy(defect != "denied"))
        if defect:
            with pytest.raises(ProductError):
                await reader.load(owner, brief)
            if defect == "denied":
                assert not reads
        else:
            values, deadline = await reader.load(owner, brief)
            assert values == await sessions.observations(owner, brief.run_ref)
            assert values[0].excerpt and deadline <= brief.expires_at
            assert await briefs.get(owner, fence.tracking_ref, fence.brief_ref) == brief

    run(exercise())


@pytest.mark.parametrize("already_copied", [False, True])
def test_original_source_lifecycle_fences_first_copy_and_purges_saved_context(already_copied):
    async def exercise():
        app, owner, fence, _, _, _, _ = await prepared()
        thread = await app.create(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            OpenConversation(idempotency_key="lifecycle-readiness"),
        )
        view = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="copy",
                expected_revision=0,
                expression="Explain the inspected evidence",
            ),
        )
        turn = view["turns"][0]["id"]
        work = await app.repository.execution(owner, turn)
        context = await app.context(owner, turn)
        if already_copied:
            await app.repository.store_artifact(
                owner, turn, "CONTEXT", context.model_dump(mode="json"), context.manifest
            )
        brief = await app.briefs.repository.get(owner, fence.tracking_ref, fence.brief_ref)
        async with app.repository.database.transaction() as cx:
            await cx.execute(
                "UPDATE pii.research_runs SET revoked_at=clock_timestamp() "
                "WHERE owner_scope=%s AND run_ref=%s",
                (owner_scope(owner), brief.run_ref),
            )
            source_live = await (
                await cx.execute(
                    "SELECT pii.conversation_parent_sources_live(%s,%s,%s::jsonb) AS live",
                    (owner_scope(owner), thread["id"], context.model_dump_json()),
                )
            ).fetchone()
            assert not source_live["live"]
            if already_copied:
                live = await (
                    await cx.execute(
                        "SELECT pii.conversation_execution_live(%s,%s) AS live",
                        (owner_scope(owner), work["run_ref"]),
                    )
                ).fetchone()
                assert not live["live"]
        with pytest.raises((ProductError, PortError)):
            await app.repository.store_artifact(
                owner, turn, "CONTEXT", context.model_dump(mode="json"), context.manifest
            )
        if already_copied:
            async with app.repository.database.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
                await cx.execute(
                    "SELECT pii.purge_expired_evidence(%s,%s)",
                    (owner_scope(owner), "original-copy-lifecycle"),
                )
            async with app.repository.database.transaction() as cx:
                row = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.conversation_artifacts "
                        "WHERE owner_scope=%s AND turn_ref=%s",
                        (owner_scope(owner), turn),
                    )
                ).fetchone()
                assert row is None
                row = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.conversation_invalidations "
                        "WHERE owner_scope=%s AND turn_ref=%s",
                        (owner_scope(owner), turn),
                    )
                ).fetchone()
                assert row is not None
        assert await app.briefs.repository.get(owner, fence.tracking_ref, fence.brief_ref) == brief

    run(exercise())


@pytest.mark.parametrize(
    "mode",
    [
        "complete",
        "context-deny",
        "oversize",
        "continuation",
        "continuation-deny",
        "continuation-review-deny",
        "zero-recovery",
        "public-research",
        "public-research-deny",
        "terminal-disposition",
    ],
)
def test_complete_funded_conversation_child_recovery_and_rights_denial(tmp_path, mode):
    async def exercise():
        app, owner, fence, runtime, child_runtime, children, _ = await focused_fixture(
            bounded=True, public_research=mode.startswith("public-research")
        )
        base_conversation = runtime.execution.model.base
        base_research = child_runtime.execution.model

        class FixtureProvider:
            calls = []
            public_reviews = 0

            async def generate(self, request, output_type):
                self.calls.append((request, output_type))
                if output_type is TaskPrivacyDecision:
                    data = json.loads(request.input_json)
                    parts = data["context"]["parts"]
                    public = [
                        p for p in parts if p["boundary"]["classification"] == "PUBLIC_RESEARCH"
                    ]
                    if public:
                        self.public_reviews += 1
                    if (
                        mode.startswith("public-research")
                        and data["purpose"] == "CONVERSATION_CONTEXT"
                    ):
                        assert public and "research@example.org" in json.dumps(public)
                    denied = (
                        mode in {"context-deny", "continuation-deny", "public-research-deny"}
                        and data["purpose"] == "CONVERSATION_CONTEXT"
                    )
                    return ModelResponse(
                        output={
                            "decision": "DENY" if denied else "PERMIT",
                            "reason": "UNCERTAIN" if denied else "PERMITTED",
                        },
                        provider="fixture",
                        model="fixture",
                        usage=ModelUsage(input_tokens=10, output_tokens=10),
                    )
                if output_type is PrivacyDecision:
                    admitted = json.loads(request.input_json)["text"]
                    try:
                        is_context = "manifest" in json.loads(admitted)
                    except (ValueError, TypeError):
                        is_context = False
                    return ModelResponse(
                        output={
                            "decision": "DENY"
                            if mode == "context-deny" and is_context
                            else "PERMIT",
                            "minimized_excerpt": "",
                        },
                        provider="fixture",
                        model="fixture",
                        usage=ModelUsage(input_tokens=10, output_tokens=10),
                    )
                value = json.loads(request.input_json)
                if output_type is ConversationProposal and value["original_question"].startswith(
                    "Investigate"
                ):
                    response = await base_conversation.generate(request, output_type)
                    output = response.output
                    if mode != "zero-recovery":
                        output["outcomes"] = []
                    output["handoffs"] = [
                        {
                            "proposal_ref": "child:proposal",
                            "capability": "FOCUSED_INVESTIGATION",
                            "original_turn_ref": value["authorized_context"]["manifest"][
                                "turn_ref"
                            ],
                            "objective": "What is the measured result?",
                            "uncertainty": None,
                            "depends_on": [],
                            "question_time_scope": "CURRENT",
                        }
                    ]
                    response = response.model_copy(update={"output": output})
                elif output_type.__name__ in {"ConversationProposal", "AnswerReview"}:
                    response = await base_conversation.generate(request, output_type)
                    if (
                        output_type.__name__ == "AnswerReview"
                        and mode == "continuation-review-deny"
                    ):
                        response = response.model_copy(
                            update={"output": {**response.output, "verdict": "REJECT"}}
                        )
                    if output_type is ConversationProposal:
                        evidence = next(
                            e
                            for e in value["authorized_context"]["manifest"]["entries"]
                            if e["information_class"] == "RESEARCH_EVIDENCE"
                        )
                        source = json.loads(
                            value["authorized_context"]["content"][evidence["entry_ref"]]
                        )
                        assert source["observation"]["excerpt"]
                        assert value["funded_availability"]["max_outcomes"] == 2
                else:
                    response = await base_research.generate(request, output_type)
                if output_type.__name__ == "ResearchPublication":
                    # Generated local labels are untrusted, not issued references.
                    # Keep this positive fixture readable; adversarial IDs are tested
                    # separately and receive the same full narrative screening.
                    output = response.output
                    refs = {
                        a["assessment_ref"]: f"assessment:synthetic-{i}"
                        for i, a in enumerate(output["assessments"])
                    }
                    for a in output["assessments"]:
                        a["assessment_ref"] = refs[a["assessment_ref"]]
                    for i, f in enumerate(output["outcome"]["findings"]):
                        old_ref = f["finding_ref"]
                        f["finding_ref"] = f"finding:synthetic-{i}"
                        f["assessment_refs"] = [refs[r] for r in f["assessment_refs"]]
                        for shown in output["briefing"]["findings"]:
                            if shown["finding_ref"] == old_ref:
                                shown["finding_ref"] = f["finding_ref"]
                    output["outcome"]["outcome_ref"] = output["briefing"]["outcome_ref"] = (
                        "outcome:synthetic"
                    )
                    output["briefing"]["briefing_ref"] = "briefing:synthetic"
                    response = response.model_copy(update={"output": output})
                return response.model_copy(
                    update={"usage": ModelUsage(input_tokens=10, output_tokens=10)}
                )

        provider = FixtureProvider()
        path = tmp_path / "synthetic-ledger.json"
        path.write_text(
            json.dumps(
                {
                    "approval_ref": "OFFLINE_FIXTURE_NOT_OWNER_ALLOWANCE",
                    "max_usd": 5,
                    "max_calls": 36,
                    "single_attempt_per_operation": True,
                    "calls": [],
                }
            )
        )
        budget = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)
        privacy = LocalKnowledgePrivacy(budget)
        binding = ConversationFinancialBinding(
            operating_limits=ConversationOperatingLimits(max_outcomes=2),
            approval_ref="OFFLINE_FIXTURE_NOT_OWNER_ALLOWANCE",
            owner=owner,
            programme_ref="offline-programme",
            expires_at=utc_now() + timedelta(hours=1),
            stage="DEVELOPMENT",
            tariff_ref="fixture",
            provider="fixture",
            model="fixture",
            input_price_usd=0.000002,
            output_price_usd=0.000010,
            opening_calls=0,
            opening_fingerprint=fingerprint([]),
            total_ceiling_usd=5,
            max_calls=36,
            max_turns=2,
            calls_per_question=8,
            calls_per_investigation=28,
            calls_per_feedback=8,
            max_input_bytes_per_call=48000,
            max_output_tokens_per_call=2048,
        )
        prefix_calls = 0
        if mode.startswith("continuation"):
            from tests.unit.test_conversation_continuation import opening

            budget, privacy, _, _, binding, original = await opening(tmp_path, owner)
            budget.provider = provider
            path = budget.path
            prefix_calls = 2
        if mode == "zero-recovery":
            from tests.unit.test_conversation_continuation import stopped_before_dispatch

            budget, privacy, _, _, binding, original = await stopped_before_dispatch(
                tmp_path, owner
            )
            budget.provider = provider
            path = budget.path
            prefix_calls = 2
        terminal_proof = None
        if mode == "terminal-disposition":
            from pib.bootstrap.conversation_terminal import prove_terminal_study
            from tests.unit.test_conversation_terminal import Authority, TerminalDB, candidate

            # Synthetic terminal authority fixture; the new journey itself uses
            # actual disposable PostgreSQL/Runtime/rights and privacy contracts.
            budget, privacy, _, _, old, binding, original, receipt = await candidate(
                tmp_path, owner
            )
            terminal_proof = await prove_terminal_study(
                TerminalDB(), Authority(), owner, old.programme_ref, original, receipt
            )
            budget.provider = provider
            path, prefix_calls = budget.path, 4
        finance = ConversationAllowance(budget, privacy, binding, terminal_proof=terminal_proof)

        async def guard(ref):
            await app.revalidate(owner, ref)
            await finance.check(owner, ref)

        budget._conversation_pre_dispatch = guard
        app.dispatcher.finance = finance
        app.dispatcher.limits = app.dispatcher.limits.model_copy(update={"max_output_tokens": 2048})
        children.finance = runtime.execution.finance = finance
        runtime.execution.model = budget
        runtime.execution.max_outcomes, runtime.execution.max_handoffs = 2, 1
        runtime.execution.privacy = child_runtime.execution.privacy = privacy
        child_runtime.execution.model = budget
        try:
            thread = await app.create(
                owner,
                fence.tracking_ref,
                fence.brief_ref,
                OpenConversation(idempotency_key="readiness"),
            )
            question = SubmitConversation(
                idempotency_key="answer",
                expected_revision=0,
                expression="\U0001f600" * 8000
                if mode == "oversize"
                else "Investigate the measured result"
                if mode == "zero-recovery"
                else "Explain the evidence and its limitations",
                mode="INVESTIGATE" if mode == "zero-recovery" else "QUESTION",
            )
            view = await app.submit(
                owner, fence.tracking_ref, fence.brief_ref, thread["id"], question
            )
            turn = view["turns"][0]["id"]
            first_turn = turn
            work = await app.repository.execution(owner, turn)
            first_run = work["run_ref"]
            first = await runtime.advance(work["run_ref"])
            if mode in {
                "context-deny",
                "continuation-deny",
                "continuation-review-deny",
                "public-research-deny",
                "oversize",
            }:
                assert first["status"] == "FAILED", first
                assert len(provider.calls) == (
                    0 if mode == "oversize" else 6 if mode == "continuation-review-deny" else 2
                )
                assert mode == "continuation-review-deny" or all(
                    output_type in {PrivacyDecision, TaskPrivacyDecision}
                    for _, output_type in provider.calls
                )
                if mode in {"continuation-deny", "continuation-review-deny"}:
                    saved = json.loads(path.read_text())
                    assert saved["conversation_campaign_stopped"] == (
                        "SEMANTIC_VETO" if mode == "continuation-review-deny" else "PRIVACY_VETO"
                    )
                    with pytest.raises(ValueError):
                        await finance.check(owner, turn)
                    assert len(saved["calls"]) == (8 if mode == "continuation-review-deny" else 4)
                return
            assert first["status"] == "COMPLETED", first
            context = await app.repository.artifact(owner, turn, "CONTEXT")
            canonical = next(
                e
                for e in context["manifest"]["entries"]
                if e["information_class"] == "CANONICAL_INTENT"
            )
            payload = json.loads(context["content"][canonical["entry_ref"]])
            assert "committed_by" not in payload and "authority_fingerprint" in payload
            count = len(provider.calls)
            app.repository = PostgresConversations(app.repository.database)
            await runtime.advance(work["run_ref"])
            await app.submit(owner, fence.tracking_ref, fence.brief_ref, thread["id"], question)
            assert len(provider.calls) == count
            view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
            assert view["turns"][0]["responses"]
            if mode != "zero-recovery":
                command = SubmitConversation(
                    idempotency_key="child",
                    expected_revision=view["revision"],
                    expression="Investigate the measured result",
                    mode="INVESTIGATE",
                )
                view = await app.submit(
                    owner, fence.tracking_ref, fence.brief_ref, thread["id"], command
                )
                turn = view["turns"][-1]["id"]
                work = await app.repository.execution(owner, turn)
                assert (await runtime.advance(work["run_ref"]))["status"] == "COMPLETED"
            child = (await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"]))[
                "turns"
            ][-1]["investigation"]
            launch = await children.sessions.launch(owner, child["id"])
            ops = PostgresRuntimeRepository(
                app.repository.database, child_runtime.repository.deployed_versions
            )
            child_runtime.repository = child_runtime.execution.operations = ops
            for _ in range(4):
                result = await child_runtime.advance(launch.start.agent_run_id)
                if result["status"] in {"COMPLETED", "FAILED"}:
                    break
            assert result["status"] == "COMPLETED", result
            if mode == "public-research":
                assert provider.public_reviews >= 3
            view = await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
            assert view["turns"][-1]["investigation"]["findings"]
            assert await finance.settled(owner, turn)
            saved = json.loads(path.read_text())
            assert len(saved["calls"]) - prefix_calls <= 36 and all(
                c["status"] == "COMPLETED" for c in saved["calls"]
            )
            print(
                "C6_OFFLINE_JOURNEY",
                json.dumps(
                    {
                        "raw_fixture_calls": len(saved["calls"]) - prefix_calls,
                        "retained_original_calls": prefix_calls,
                        "max_raw_input_bytes": max(
                            c["reserved_input_bytes"] for c in saved["calls"]
                        ),
                        "max_raw_output_cap": max(
                            c["reserved_output_tokens"] for c in saved["calls"]
                        ),
                        "context_bytes": len(json.dumps(context).encode()),
                        "all_known_usage": True,
                    }
                ),
            )
            count = len(provider.calls)
            await child_runtime.advance(launch.start.agent_run_id)
            assert len(provider.calls) == count
            # A retained briefing is not authority to keep new full-passage copies
            # after the underlying source run is definitively revoked.
            parent = await app.briefs.repository.get(owner, fence.tracking_ref, fence.brief_ref)
            async with app.repository.database.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.research_runs SET revoked_at=clock_timestamp() "
                    "WHERE owner_scope=%s AND run_ref=%s",
                    (owner_scope(owner), parent.run_ref),
                )
                row = await (
                    await cx.execute(
                        "SELECT pii.conversation_execution_live(%s,%s) AS live",
                        (owner_scope(owner), first_run),
                    )
                ).fetchone()
                assert not row["live"]
            with pytest.raises((ProductError, PortError)):
                await app.repository.artifact(owner, first_turn, "CONTEXT")
            async with app.repository.database.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pii_evidence_lifecycle")
                await cx.execute(
                    "SELECT pii.purge_expired_evidence(%s,%s)",
                    (owner_scope(owner), "original-source-copy-purge"),
                )
            assert (
                await app.briefs.repository.get(owner, fence.tracking_ref, fence.brief_ref)
                == parent
            )
            async with app.repository.database.transaction() as cx:
                found = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.conversation_artifacts "
                        "WHERE owner_scope=%s AND turn_ref=%s",
                        (owner_scope(owner), first_turn),
                    )
                ).fetchone()
                assert found is None
                invalidation = await (
                    await cx.execute(
                        "SELECT 1 FROM pii.conversation_invalidations "
                        "WHERE owner_scope=%s AND turn_ref=%s",
                        (owner_scope(owner), first_turn),
                    )
                ).fetchone()
                assert invalidation is not None
                operations = await (
                    await cx.execute(
                        "SELECT record FROM pii.operations WHERE run_id=%s",
                        (first_run,),
                    )
                ).fetchall()
                assert operations and all(
                    row["record"].get("result") is None
                    and row["record"].get("request_snapshot") is None
                    for row in operations
                )
            with pytest.raises((ProductError, PortError)):
                await app.repository.store_artifact(
                    owner,
                    first_turn,
                    "CONTEXT",
                    context,
                    ContextManifest.model_validate(context["manifest"]),
                )
            assert json.loads(path.read_text()) == saved
            app.briefs.rights.allowed = False
            with pytest.raises(ProductError):
                await app.read(owner, fence.tracking_ref, fence.brief_ref, thread["id"])
            assert len(provider.calls) == count
        finally:
            finance._writer_lease.close()

    run(exercise())


@pytest.mark.parametrize("defect", ["content", "omission", "time_scope", "thread"])
def test_saved_privacy_attestation_reconstructs_authority_not_annotation(defect):
    async def exercise():
        app, owner, fence, _, _, _, _ = await prepared()
        thread = await app.create(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            OpenConversation(idempotency_key="attestation"),
        )
        view = await app.submit(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            thread["id"],
            SubmitConversation(
                idempotency_key="turn", expected_revision=0, expression="Explain the evidence"
            ),
        )
        turn = view["turns"][0]["id"]
        original = await app.context(owner, turn)
        from pib.agents.conversation.semantic import SelectedContext

        saved = SelectedContext.model_validate_json(original.model_dump_json())
        assert saved._privacy_document is None
        recovered = await app.attest_context(owner, turn, saved)
        assert recovered._privacy_document is not None
        assert recovered._privacy_document.digest == original._privacy_document.digest
        assert recovered.model_dump(mode="json") == original.model_dump(mode="json")
        value = saved.model_dump(mode="json")
        if defect == "content":
            key = next(iter(value["content"]))
            value["content"][key] += " secret narrative"
            next(e for e in value["manifest"]["entries"] if e["entry_ref"] == key)[
                "content_sha256"
            ] = fingerprint(value["content"][key])
        elif defect == "omission":
            value["manifest"]["omissions"] = ["forged missing policy instructions"]
        elif defect == "time_scope":
            value["manifest"]["question_time_scope"] = "CURRENT"
        else:
            value["manifest"]["thread_ref"] = "forged-thread"
        forged = SelectedContext.model_validate(value)
        with pytest.raises(ProductError):
            await app.attest_context(owner, turn, forged)

    run(exercise())
