"""Disposable PostgreSQL attention/research/publication/consent interactions, no live calls."""

import asyncio
import json
import os
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from pib.adapters.postgres.attention import PostgresAttentionRepository
from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.adapters.postgres.research import PostgresResearchRetention
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.application.attention import AttentionIntelligence
from pib.core.attention import AttentionNeed, AttentionReview, attention_selection
from pib.core.final_brief import (
    BriefComposition,
    composition_fingerprint,
    composition_input,
    fidelity_fingerprint,
)
from pib.identity.models import Principal
from pib.memory.personalization import AdvisoryContext
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.models import ConversationEvidence
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import RunStatus
from tests.integration.test_integrated_research_storage import (
    completion_fixture,
    integrated_fixture,
    program,
)
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.unit.test_attention import proposal_for
from tests.unit.test_final_brief import accepted

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


class FixtureModel:
    def __init__(self, action="SEND", communication="SEND", on_proposal=None):
        self.calls = []
        self.action, self.communication, self.on_proposal = action, communication, on_proposal

    async def generate(self, request, output_type):
        self.calls.append(request)
        data = json.loads(request.input_json)
        if issubclass(output_type, AttentionReview):
            data = data["full_context"]
            output = output_type(
                **(
                    {"checked_qualification_refs": data["expected_qualification_refs"]}
                    if "expected_qualification_refs" in data
                    else {}
                ),
                verdict="ACCEPT",
                summary="Synthetic contract fixture only.",
                checked_refs=tuple(data["expected_review_refs"]),
                objections=(),
            )
        else:
            context = SimpleNamespace(
                needs=[SimpleNamespace(need_ref=n["need_ref"]) for n in data["needs"]],
                candidates=data["candidate_index"],
                commitments=[SimpleNamespace(**c) for c in data["commitments"]],
                assembled_at=datetime.fromisoformat(data["assembled_at"]),
            )
            output = proposal_for(context, self.action, self.communication)
            judgments = []
            for judgment, need in zip(output.needs, data["needs"], strict=True):
                narratives = (need.get("advisory") or {}).get("narratives", [])
                if narratives:
                    judgment = judgment.model_copy(
                        update={
                            "personalization_influence": "Advisory influence: "
                            + narratives[0]["prose"],
                            "personalization_refs": (narratives[0]["id"],),
                        }
                    )
                judgments.append(judgment)
            output = output.model_copy(update={"needs": tuple(judgments)})
            if output.commitments and output.candidates:
                output = output.model_copy(
                    update={
                        "commitments": tuple(
                            c.model_copy(
                                update={
                                    "replacement_candidate_ref": output.candidates[0].candidate_ref
                                }
                            )
                            for c in output.commitments
                        )
                    }
                )
            if "qualification_catalog" in data:
                output = output_type.model_validate(
                    {
                        **output.model_dump(),
                        "qualification_coverage": [
                            {
                                "qualification_ref": q["qualification_ref"],
                                "scope": "GLOBAL"
                                if q["global_required"]
                                else "FINDINGS"
                                if q["minimum_finding_refs"]
                                else "UNKNOWN",
                                "finding_refs": []
                                if q["global_required"]
                                else q["minimum_finding_refs"],
                                "rationale": "Unpaid scope fixture; no semantic claim.",
                                "basis_refs": [q["qualification_ref"]],
                            }
                            for q in data["qualification_catalog"]
                        ],
                    }
                )
            if self.on_proposal:
                await self.on_proposal()
        return ModelResponse(
            output=output.model_dump(mode="json"),
            provider="fixture",
            model="unpaid",
            usage=ModelUsage(input_tokens=100, output_tokens=100, cost_usd=0),
        )


class Rights:
    async def revalidate_evidence(self, principal, run_ref):
        pass  # Synthetic IAM/source fixture, only in disposable tests.


class Telemetry:
    def emit(self, event):
        pass


async def prepared(personal=False, principal=None, feature_reference=True):
    approved = program().model_copy(
        update={
            "attention_approval_ref": "unpaid-fixture-only" if feature_reference else None,
            "brief_composition_approval_ref": "unpaid-fixture-only",
        }
    )
    values, sessions, launch, intent, permit = await integrated_fixture(
        approved, principal=principal, enable_composition=True
    )
    db, owner, _, _, record, admission, _, source, proposal = values
    now = datetime.now(UTC)
    proposal = proposal.model_copy(
        update={"outcome": proposal.outcome.model_copy(update={"evaluated_at": now})}
    )
    await sessions.store_source(owner, admission.run_ref, source, permit)
    completion = completion_fixture(intent, proposal, source)
    runtime = PostgresRuntimeRepository(db, launch.start.versions)
    conversation = record.start.input["conversation_id"]
    await runtime.create(
        launch.start,
        conversation,
        ConversationEvidence(
            evidence_ref="attention-fixture:" + uuid4().hex,
            conversation_id=conversation,
            role="user",
            original_expression="Synthetic attention need.",
        ),
        {},
    )
    created = await runtime.get(owner, admission.runtime_run_ref)
    await runtime.checkpoint(
        created.model_copy(
            update={
                "snapshot": created.snapshot.model_copy(
                    update={"status": RunStatus.RUNNING, "revision": 1}
                )
            }
        ),
        0,
    )
    repository = PostgresAttentionRepository(db)
    knowledge = PostgresUserKnowledgeRepository(db)
    personalization = None
    if personal:
        from tests.capability_support import set_capabilities

        await set_capabilities(db, enable_personalized_research=True)
        await knowledge.set_controls(owner, learning=True, personalization=True)
        await knowledge.commit(
            owner,
            narrative_id="synthetic-attention-preference",
            prose="Prefers careful uncertainty caveats in measurement explanations.",
            expected_version=None,
            idempotency_key="fixture-knowledge",
        )
        await knowledge.set_controls(owner, learning=False, personalization=True)

        class Personal:
            async def retrieve(self, principal, task_ref, purpose):
                generation = await knowledge.generation(principal)
                controls = await knowledge.controls(principal)
                narratives = (
                    await knowledge.list_active(principal, for_personalization=True)
                    if controls.personalization_enabled
                    else ()
                )
                return AdvisoryContext(
                    task_ref,
                    purpose,
                    "AVAILABLE"
                    if narratives
                    else "EMPTY"
                    if controls.personalization_enabled
                    else "DISABLED",
                    narratives=narratives,
                    generation=generation if controls.personalization_enabled else None,
                    snapshot_ref="synthetic-current-snapshot"
                    if controls.personalization_enabled
                    else None,
                )

            async def revalidate(self, principal, context):
                return (
                    await knowledge.controls(principal)
                ).personalization_enabled and context.generation == await knowledge.generation(
                    principal
                )

        personalization = Personal()
    service = AttentionIntelligence(
        repository,
        RetentionPolicy(),
        Rights(),
        personalization=personalization,
        capabilities=PostgresCapabilities(repository.database),
    )
    need = AttentionNeed(
        tracking_ref=record.id,
        edit_token=record.edit_token,
        brief=composition_input(intent, completion, (source,)),
    )
    gateway = DurableModelGateway(
        provider=FixtureModel(),
        repository=runtime,
        principal=owner,
        agent_run_id=admission.runtime_run_ref,
        conversation_id=conversation,
        versions=launch.start.versions,
        telemetry=Telemetry(),
    )
    return (
        values,
        sessions,
        launch,
        intent,
        completion,
        repository,
        service,
        need,
        gateway,
        knowledge,
    )


async def evaluate(
    parts,
    model=None,
    operation_key="first",
    need=None,
    qualifications=False,
    qualification_partitions=False,
    commitment_authority=False,
):
    values, _, launch, _, _, repository, service, original, gateway, _ = parts
    return await service.evaluate(
        values[1],
        (need or original,),
        model=model or gateway,
        qualifications=qualifications,
        qualification_partitions=qualification_partitions,
        qualification_source_scopes=qualification_partitions,
        commitment_authority=commitment_authority,
        operation_key=operation_key,
        runtime_run_ref=launch.start.agent_run_id,
        expires_at=await repository.deadline(values[1], values[5].run_ref),
    )


def test_real_runtime_decision_replay_then_atomic_publication_exposure_and_fulfilment():
    async def exercise():
        parts = await prepared()
        values, sessions, _, intent, completion, repository, _, need, gateway, _ = parts
        db, owner, _, _, record, admission, _, _, _ = values
        decision = await evaluate(parts)
        assert not decision.personalized
        assert len(gateway.provider.calls) == 2
        assert await evaluate(parts) == decision
        assert len(gateway.provider.calls) == 2
        exposures, pending, _ = await repository.history(owner, (record.id,))
        assert not exposures and len(pending) == 1 and pending[0].state == "OPEN"
        content = completion.proposal.briefing
        from pib.core.final_brief import FinalBriefContent

        final = FinalBriefContent(
            title=content.title,
            summary={
                "text": content.summary,
                "finding_refs": [f.finding_ref for f in content.findings],
            },
            findings=content.findings,
        )
        selection = attention_selection(need, decision)
        composition = accepted(need.brief, final)
        last = composition.attempts[0]
        review = last.fidelity.model_copy(
            update={
                "version": "brief-fidelity-v0.5",
                "input_fingerprint": fidelity_fingerprint(need.brief, final, selection),
            }
        )
        composition = BriefComposition.model_validate(
            {
                **composition.model_dump(),
                "selection": selection,
                "prompt_version": "brief-composition-v0.3",
                "fidelity_version": "brief-fidelity-v0.5",
                "schema_version": "selected-brief-content-v0.1",
                "input_fingerprint": composition_fingerprint(need.brief, selection),
                "attempts": [last.model_copy(update={"fidelity": review})],
            }
        )
        # Inject a failure after final insertion/association, inside the real
        # research-completion transaction, then recover without another model call.
        from unittest.mock import patch

        import pib.adapters.postgres.final_briefs as final_adapter

        original = final_adapter.attention_published

        async def fail_after_association(*args):
            await original(*args)
            raise ValueError("synthetic publication failure")

        with patch.object(final_adapter, "attention_published", fail_after_association):
            with pytest.raises(ValueError, match="publication failure"):
                await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        assert not (await repository.history(owner, (record.id,)))[0]
        assert len((await repository.history(owner, (record.id,)))[1]) == 1
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        exposures, pending, _ = await repository.history(owner, (record.id,))
        assert len(exposures) == 1 and not pending
        assert (await PostgresFinalBriefs(db).list(owner, record.id))[
            0
        ].composition.selection == selection
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.attention_transitions WHERE owner_scope=%s ORDER BY "
                    "version",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert [r["body"]["state"] for r in rows] == ["OPEN", "FULFILLED"]

    run(exercise())


@pytest.mark.parametrize(
    "qualifications,qualification_partitions", [(False, False), (True, False), (True, True)]
)
def test_consent_change_during_provider_work_prevents_review_commit_and_replay(
    qualifications, qualification_partitions
):
    async def exercise():
        parts = await prepared(personal=True)
        owner, knowledge = parts[0][1], parts[-1]

        async def withdraw():
            await knowledge.set_controls(owner, learning=False, personalization=False)

        model = FixtureModel(on_proposal=withdraw)
        with pytest.raises(ValueError, match="snapshot stale"):
            await evaluate(
                parts,
                model,
                qualifications=qualifications,
                qualification_partitions=qualification_partitions,
            )
        assert len(model.calls) == 1
        with pytest.raises(ValueError, match="dependencies unavailable"):
            await evaluate(
                parts,
                FixtureModel(),
                qualifications=qualifications,
                qualification_partitions=qualification_partitions,
            )
        async with parts[0][0].transaction() as cx:
            count = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.attention_decisions WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchone()
        assert count["n"] == 0

    run(exercise())


@pytest.mark.parametrize(
    "qualifications,qualification_partitions", [(False, False), (True, False), (True, True)]
)
def test_deletion_purges_private_and_runtime_copies_without_destroying_control_receipts(
    qualifications,
    qualification_partitions,
):
    async def exercise():
        parts = await prepared(personal=True)
        decision = await evaluate(
            parts, qualifications=qualifications, qualification_partitions=qualification_partitions
        )
        values, _, _, _, _, repository, _, _, gateway, knowledge = parts
        db, owner = values[:2]
        await knowledge.clear_all(owner)
        with pytest.raises(ValueError, match="dependencies unavailable"):
            await repository.revalidate(owner, decision.decision_ref)
        retention = PostgresResearchRetention(db, RetentionPolicy())
        first = await retention.expire(owner, "attention-purge")
        assert await retention.expire(owner, "attention-purge") == first
        async with db.transaction() as cx:
            private = await (
                await cx.execute(
                    "SELECT body FROM pii.attention_private WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchall()
            operations = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s", (gateway.agent_run_id,)
                )
            ).fetchall()
            receipts = await (
                await cx.execute(
                    "SELECT fingerprint FROM pii.attention_decisions WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert not private and receipts
        assert operations and all(o["record"]["result"] is None for o in operations)
        assert all(o["record"]["usage"]["input_tokens"] == 100 for o in operations)
        assert len(gateway.provider.calls) == 2

    run(exercise())


def test_concurrent_decisions_reject_stale_epoch_without_lost_commitment():
    async def exercise():
        parts = await prepared()
        first, second = await asyncio.gather(
            evaluate(parts, FixtureModel(), "concurrent-a"),
            evaluate(parts, FixtureModel(), "concurrent-b"),
            return_exceptions=True,
        )
        results = [first, second]
        assert sum(not isinstance(r, BaseException) for r in results) == 1
        history = await parts[5].history(parts[0][1], (parts[7].tracking_ref,))
        assert len(history[1]) == 1

    run(exercise())


def test_duplicate_changed_operations_and_foreign_owner_fail_closed():
    async def exercise():
        parts = await prepared()
        await evaluate(parts)
        changed = parts[7].model_copy(
            update={"communication": "OPTIONAL", "protected_finding_refs": ()}
        )
        with pytest.raises(ValueError, match="idempotency"):
            await evaluate(parts, need=changed)
        assert await parts[5].history(Principal(user_id="foreign"), (parts[7].tracking_ref,)) == (
            (),
            (),
            (),
        )

    run(exercise())


async def next_investigation(parts):
    values, sessions, launch, intent, _, repository, service, _, _, knowledge = parts
    db, owner, _, _, record, original, _, source, proposal = values
    suffix = uuid4().hex
    admission = original.model_copy(
        update={
            "run_ref": "res_" + suffix,
            "runtime_run_ref": "runtime_" + suffix,
            "idempotency_key": suffix,
        }
    )
    start = launch.start.model_copy(
        update={
            "agent_run_id": admission.runtime_run_ref,
            "idempotency_key": suffix,
            "input": {**launch.start.input, "run_ref": admission.run_ref},
        }
    )
    launch = launch.model_copy(update={"admission": admission, "start": start})
    await sessions.admit(owner, launch)
    now = datetime.now(UTC)
    source = source.model_copy(update={"retrieved_at": now})
    permit = (await sessions.permits(owner, original.run_ref))[0]
    await sessions.store_source(owner, admission.run_ref, source, permit)
    outcome_ref = "outcome:" + suffix
    proposal = proposal.model_copy(
        update={
            "outcome": proposal.outcome.model_copy(
                update={
                    "run_ref": admission.run_ref,
                    "outcome_ref": outcome_ref,
                    "evaluated_at": now,
                }
            ),
            "briefing": proposal.briefing.model_copy(
                update={
                    "run_ref": admission.run_ref,
                    "outcome_ref": outcome_ref,
                    "observed_through": now,
                }
            ),
        }
    )
    completion = completion_fixture(intent, proposal, source)
    runtime = PostgresRuntimeRepository(db, start.versions)
    conversation = record.start.input["conversation_id"]
    await runtime.create(
        start,
        conversation,
        ConversationEvidence(
            evidence_ref="next:" + suffix,
            conversation_id=conversation,
            role="user",
            original_expression="Synthetic longitudinal continuation.",
        ),
        {},
    )
    created = await runtime.get(owner, admission.runtime_run_ref)
    await runtime.checkpoint(
        created.model_copy(
            update={
                "snapshot": created.snapshot.model_copy(
                    update={"status": RunStatus.RUNNING, "revision": 1}
                )
            }
        ),
        0,
    )
    need = AttentionNeed(
        tracking_ref=record.id,
        edit_token=record.edit_token,
        brief=composition_input(intent, completion, (source,)),
    )
    gateway = DurableModelGateway(
        provider=FixtureModel(),
        repository=runtime,
        principal=owner,
        agent_run_id=admission.runtime_run_ref,
        conversation_id=conversation,
        versions=start.versions,
        telemetry=Telemetry(),
    )
    values = (*values[:5], admission, values[6], source, proposal)
    return (
        values,
        sessions,
        launch,
        intent,
        completion,
        repository,
        service,
        need,
        gateway,
        knowledge,
    )


async def publish(parts, decision):
    from pib.core.final_brief import FinalBriefContent, required_qualifications

    values, sessions, _, intent, completion, _, _, need, _, _ = parts
    selection = attention_selection(need, decision)
    source = completion.proposal.briefing
    uncertainties, limitations, unmet = required_qualifications(need.brief)
    selected = tuple(f for f in source.findings if f.finding_ref in selection.selected_refs)
    content = FinalBriefContent(
        title=source.title,
        summary={"text": source.summary, "finding_refs": [f.finding_ref for f in selected]},
        findings=selected,
        uncertainties=tuple(uncertainties),
        limitations=tuple(limitations),
        unresolved_requirements=tuple(unmet),
    )
    base = accepted(need.brief, content)
    last = base.attempts[0]
    review = last.fidelity.model_copy(
        update={
            "version": "brief-fidelity-v0.5",
            "input_fingerprint": fidelity_fingerprint(need.brief, content, selection),
        }
    )
    composition = BriefComposition.model_validate(
        {
            **base.model_dump(),
            "selection": selection,
            "prompt_version": "brief-composition-v0.3",
            "fidelity_version": "brief-fidelity-v0.5",
            "schema_version": "selected-brief-content-v0.1",
            "input_fingerprint": composition_fingerprint(need.brief, selection),
            "attempts": [last.model_copy(update={"fidelity": review})],
        }
    )
    await sessions.finish(values[1], values[5].run_ref, intent, completion, composition)


@pytest.mark.parametrize("commitment_authority", [False, True])
def test_three_investigations_defer_reconsider_publish_then_justified_silence(commitment_authority):
    async def exercise():
        first = await prepared()
        owner, tracking = first[0][1], first[7].tracking_ref
        optional = first[7].model_copy(
            update={"communication": "OPTIONAL", "protected_finding_refs": ()}
        )
        deferred = await evaluate(first, FixtureModel("DEFER", "SILENT"), "A", optional)
        assert not attention_selection(optional, deferred).communicate
        assert len((await first[5].history(owner, (tracking,)))[1]) == 1
        second = await next_investigation(first)
        sent = await evaluate(second, operation_key="B", commitment_authority=commitment_authority)
        assert len(sent.proposal.commitments) == 1
        assert sent.proposal.commitments[0].replacement_candidate_ref is not None
        provider = second[8].provider
        assert provider.calls[0].output_schema_version == (
            "attention-v0.1-commitment-authority-v0.1" if commitment_authority else "attention-v0.1"
        )
        replay = await evaluate(
            second, operation_key="B", commitment_authority=commitment_authority
        )
        assert replay.model_dump_json() == sent.model_dump_json() and len(provider.calls) == 2
        exposure, outstanding, _ = await second[5].history(owner, (tracking,))
        assert not exposure and all(c.state == "OPEN" for c in outstanding)
        await publish(second, sent)
        exposure, outstanding, _ = await second[5].history(owner, (tracking,))
        assert len(exposure) == 1 and not outstanding
        third = await next_investigation(second)
        optional = third[7].model_copy(
            update={"communication": "OPTIONAL", "protected_finding_refs": ()}
        )
        silent = await evaluate(third, FixtureModel("SUPPRESS", "SILENT"), "C", optional)
        assert not attention_selection(optional, silent).communicate
        assert silent.proposal.candidates[0].user_novelty == "UNKNOWN"
        assert len((await third[5].history(owner, (tracking,)))[0]) == 1
        async with first[0][0].transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.attention_transitions WHERE owner_scope=%s ORDER BY "
                    "commitment_ref,version",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert any(r["body"]["version"] == 3 and r["body"]["state"] == "FULFILLED" for r in rows)

    run(exercise())


def test_repeated_optional_deferrals_continue_one_commitment_without_accumulating_copies():
    async def exercise():
        parts = await prepared()
        original_ref = None
        for index in range(5):
            optional = parts[7].model_copy(
                update={"communication": "OPTIONAL", "protected_finding_refs": ()}
            )
            await evaluate(parts, FixtureModel("DEFER", "SILENT"), f"defer-{index}", optional)
            pending = (await parts[5].history(parts[0][1], (optional.tracking_ref,)))[1]
            assert len(pending) == 1
            original_ref = original_ref or pending[0].commitment_ref
            assert pending[0].commitment_ref == original_ref
            assert pending[0].version == index + 1
            if index < 4:
                parts = await next_investigation(parts)

    run(exercise())


def test_recovery_publication_cannot_fulfil_a_different_decisions_unpublished_findings():
    async def exercise():
        from pib.core.attention import AttentionProposal, candidate_ref

        parts = await prepared()
        values, sessions, launch, intent, _, repository, service, need, gateway, knowledge = parts
        proposal = parts[4].proposal
        second_ref = "finding:second"
        proposal = proposal.model_copy(
            update={
                "outcome": proposal.outcome.model_copy(
                    update={
                        "findings": (
                            *proposal.outcome.findings,
                            proposal.outcome.findings[0].model_copy(
                                update={"finding_ref": second_ref}
                            ),
                        )
                    }
                ),
                "briefing": proposal.briefing.model_copy(
                    update={
                        "findings": (
                            *proposal.briefing.findings,
                            proposal.briefing.findings[0].model_copy(
                                update={"finding_ref": second_ref}
                            ),
                        )
                    }
                ),
            }
        )
        completion = completion_fixture(intent, proposal, values[7])
        need = need.model_copy(
            update={
                "brief": composition_input(intent, completion, (values[7],)),
                "communication": "OPTIONAL",
                "protected_finding_refs": (),
            }
        )
        parts = (
            (*values[:-1], proposal),
            sessions,
            launch,
            intent,
            completion,
            repository,
            service,
            need,
            gateway,
            knowledge,
        )
        first_ref = next(iter(need.brief.outcome.findings)).finding_ref

        class Selective(FixtureModel):
            def __init__(self, selected):
                super().__init__()
                self.selected = candidate_ref(need.brief.outcome.run_ref, selected)

            async def generate(self, request, output_type):
                response = await super().generate(request, output_type)
                if output_type is AttentionProposal:
                    output = AttentionProposal.model_validate(response.output)
                    output = output.model_copy(
                        update={
                            "candidates": tuple(
                                c.model_copy(
                                    update={
                                        "action": "SEND"
                                        if c.candidate_ref == self.selected
                                        else "DEFER",
                                        "reconsider_at": need.brief.outcome.evaluated_at
                                        + timedelta(hours=1),
                                    }
                                )
                                for c in output.candidates
                            ),
                            "commitments": tuple(
                                c.model_copy(update={"replacement_candidate_ref": None})
                                for c in output.commitments
                            ),
                        }
                    )
                    response = response.model_copy(
                        update={"output": output.model_dump(mode="json")}
                    )
                return response

        first = await evaluate(parts, Selective(first_ref), "publish-recovery-A")
        await evaluate(parts, Selective(second_ref), "reconsider-B")
        await publish(
            parts, first
        )  # Recovery of an already composed, still authorized publication.
        exposure, pending, _ = await repository.history(values[1], (need.tracking_ref,))
        assert exposure[0].finding_refs == (candidate_ref(need.brief.outcome.run_ref, first_ref),)
        assert first_ref not in json.dumps(exposure[0].model_dump(mode="json"))
        assert any(
            c.candidate_ref == candidate_ref(need.brief.outcome.run_ref, second_ref)
            for c in pending
        )

    run(exercise())


def test_continuing_a_blocked_need_preserves_each_required_occurrence():
    async def exercise():
        parts = await prepared()
        for index in range(2):
            blocked = parts[7].model_copy(update={"communication": "REQUIRED", "permitted": False})
            await evaluate(parts, FixtureModel("BLOCK", "BLOCKED"), f"occurrence-{index}", blocked)
            exposure, pending, _ = await parts[5].history(parts[0][1], (blocked.tracking_ref,))
            assert not exposure and len(pending) == index + 1
            if index == 0:
                parts = await next_investigation(parts)

    run(exercise())


def test_required_inconclusive_occurrence_publishes_qualifications_and_fulfils_need_only():
    async def exercise():
        from pib.core.research import ResearchAssessment, StopReason

        parts = await prepared()
        (
            values,
            sessions,
            launch,
            intent,
            completion,
            repository,
            service,
            need,
            gateway,
            knowledge,
        ) = parts
        limitation = "The required measurement remains unavailable; change cannot be determined."
        proposal = completion.proposal.model_copy(
            update={
                "outcome": completion.proposal.outcome.model_copy(
                    update={
                        "assessment": ResearchAssessment.INCONCLUSIVE,
                        "stop_reason": StopReason.EVIDENCE_INSUFFICIENT,
                        "findings": (),
                        "unmet_requirements": (limitation,),
                        "limitations": (limitation,),
                    }
                ),
                "briefing": completion.proposal.briefing.model_copy(
                    update={
                        "findings": (),
                        "summary": limitation,
                        "limitations": (limitation,),
                    }
                ),
            }
        )
        completion = completion_fixture(intent, proposal, values[7])
        need = need.model_copy(
            update={
                "brief": composition_input(intent, completion, (values[7],)),
                "communication": "REQUIRED",
            }
        )
        parts = (
            values,
            sessions,
            launch,
            intent,
            completion,
            repository,
            service,
            need,
            gateway,
            knowledge,
        )
        decision = await evaluate(parts)
        assert not decision.proposal.candidates
        pending = (await repository.history(values[1], (need.tracking_ref,)))[1]
        assert len(pending) == 1 and pending[0].candidate_ref == need.need_ref
        await publish(parts, decision)
        exposure, pending, _ = await repository.history(values[1], (need.tracking_ref,))
        assert len(exposure) == 1 and not exposure[0].finding_refs and not pending
        brief = (await PostgresFinalBriefs(values[0]).list(values[1], need.tracking_ref))[0]
        assert brief.content.unresolved_requirements == (limitation,)
        assert (
            brief.content.summary.text == limitation and brief.outcome.assessment == "INCONCLUSIVE"
        )

    run(exercise())


def test_false_rejection_keeps_original_review_usage_and_outstanding_obligation():
    async def exercise():
        first = await prepared()
        optional = first[7].model_copy(
            update={"communication": "OPTIONAL", "protected_finding_refs": ()}
        )
        await evaluate(first, FixtureModel("DEFER", "SILENT"), "valid-deferral", optional)
        original = (await first[5].history(first[0][1], (optional.tracking_ref,)))[1]
        second = await next_investigation(first)
        optional = second[7].model_copy(
            update={"communication": "OPTIONAL", "protected_finding_refs": ()}
        )

        class FalseReject(FixtureModel):
            async def generate(self, request, output_type):
                response = await super().generate(request, output_type)
                if output_type is AttentionReview:
                    response = response.model_copy(
                        update={
                            "output": {
                                **response.output,
                                "verdict": "REJECT",
                                "summary": "Injected false rejection of a permissible deferral.",
                            }
                        }
                    )
                return response

        gateway = second[8]
        gateway.provider = FalseReject("DEFER", "SILENT")
        with pytest.raises(ValueError, match="independent review veto"):
            await evaluate(second, gateway, "false-rejection", optional)
        exposure, pending, _ = await second[5].history(second[0][1], (optional.tracking_ref,))
        assert not exposure and pending == original
        async with second[0][0].transaction() as cx:
            operations = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s", (gateway.agent_run_id,)
                )
            ).fetchall()
        assert len(operations) == 2
        rejected = [
            o["record"]
            for o in operations
            if o["record"]["result"]["output"].get("verdict") == "REJECT"
        ]
        assert len(rejected) == 1 and rejected[0]["usage"]["input_tokens"] == 100
        assert len(gateway.provider.calls) == 2

    run(exercise())


def test_holistic_two_intent_context_requires_each_tasks_authorization():
    async def exercise():
        from pib.core.attention import AttentionProposal

        first = await prepared()
        second = await prepared(principal=first[0][1])
        owner, service = first[0][1], first[6]

        class Grouped(FixtureModel):
            async def generate(self, request, output_type):
                response = await super().generate(request, output_type)
                if output_type is AttentionProposal:
                    proposal = AttentionProposal.model_validate(response.output)
                    proposal = proposal.model_copy(
                        update={
                            "candidates": tuple(
                                c.model_copy(update={"group_ref": "shared-private-grouping"})
                                for c in proposal.candidates
                            )
                        }
                    )
                    response = response.model_copy(
                        update={"output": proposal.model_dump(mode="json")}
                    )
                return response

        deadline = min(
            await first[5].deadline(owner, first[0][5].run_ref),
            await second[5].deadline(owner, second[0][5].run_ref),
        )
        decision = await service.evaluate(
            owner,
            (first[7], second[7]),
            model=Grouped(),
            operation_key="coordinated",
            runtime_run_ref=first[2].start.agent_run_id,
            expires_at=deadline,
        )
        assert len(decision.proposal.needs) == 2 and len(decision.proposal.candidates) == 2
        assert (
            len((await first[5].history(owner, (first[7].tracking_ref, second[7].tracking_ref)))[1])
            == 2
        )
        tasks = (first[7].tracking_ref, second[7].tracking_ref)
        await publish(first, decision)
        exposure, pending, _ = await first[5].history(owner, tasks)
        assert len(exposure) == 1 and len(pending) == 1
        assert pending[0].tracking_ref == second[7].tracking_ref
        await publish(second, decision)
        exposure, pending, _ = await first[5].history(owner, tasks)
        assert len(exposure) == 2 and not pending
        briefs = PostgresFinalBriefs(first[0][0])
        a = (await briefs.list(owner, tasks[0]))[0]
        b = (await briefs.list(owner, tasks[1]))[0]
        assert a.brief_ref != b.brief_ref
        assert (
            a.composition.selection.coverage[0].group_ref
            == b.composition.selection.coverage[0].group_ref
        )
        assert "shared-private-grouping" not in a.model_dump_json()
        assert "shared-private-grouping" not in b.model_dump_json()
        from pib.identity.models import AuthorizationDecision

        class DenySecond:
            async def authorize(self, request):
                return AuthorizationDecision(
                    allowed=request.resource_ref != second[7].tracking_ref,
                    policy_version="fixture",
                    reason_code="SCOPED",
                )

        service.authorization = DenySecond()
        model = FixtureModel()
        with pytest.raises(ValueError, match="authorization denied"):
            await service.evaluate(
                owner,
                (first[7], second[7]),
                model=model,
                operation_key="denied",
                runtime_run_ref=first[2].start.agent_run_id,
                expires_at=deadline,
            )
        assert not model.calls

    run(exercise())


def test_private_personal_derivations_are_purged_but_factual_final_history_survives():
    async def exercise():
        parts = await prepared(personal=True)
        decision = await evaluate(parts)
        assert decision.personalized
        values, _, _, _, _, repository, service, need, _, knowledge = parts
        db, owner = values[:2]
        await publish(parts, decision)
        briefs = PostgresFinalBriefs(db)
        original = (await briefs.list(owner, need.tracking_ref))[0]
        explanation = await service.explain(owner, need.tracking_ref, decision.decision_ref)
        assert "Prefers careful uncertainty" in explanation["personalization_influence"]
        assert "Prefers careful uncertainty" not in original.model_dump_json()
        await knowledge.clear_all(owner)
        assert await service.explain(owner, need.tracking_ref, decision.decision_ref) is None
        await PostgresResearchRetention(db, RetentionPolicy()).expire(
            owner, "private-derived-purge"
        )
        assert await briefs.get(owner, need.tracking_ref, original.brief_ref) == original
        async with db.transaction() as cx:
            controls = await (
                await cx.execute(
                    "SELECT controls FROM pii.attention_decisions WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchall()
        serialized = json.dumps(controls)
        assert "Prefers careful uncertainty" not in serialized
        assert need.brief.outcome.findings[0].finding_ref not in serialized

    run(exercise())


def test_intent_edit_supersedes_pending_commitments_in_the_tracking_transaction():
    async def exercise():
        parts = await prepared()
        await evaluate(parts)
        db, owner, tracking, orchestrator, record, *_ = parts[0]
        from pib.application.models import ChangeCommand

        await tracking.change(
            owner,
            ChangeCommand(
                tracking_id=record.id,
                expected_token=record.edit_token,
                message_fingerprint="new-synthetic-need",
                record=orchestrator.change_record(record, "Edited synthetic need"),
            ),
        )
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT DISTINCT ON(commitment_ref) body FROM pii.attention_transitions "
                    "WHERE owner_scope=%s ORDER BY commitment_ref,version DESC",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert rows and all(r["body"]["state"] == "SUPERSEDED" for r in rows)
        assert all(r["body"]["resolution"] == "VERSION_CHANGED" for r in rows)

    run(exercise())


def test_existing_unpaid_sweep_expires_one_shot_commitments_without_model_calls():
    async def exercise():
        from pib.core.attention import AttentionCommitment

        parts = await prepared()
        need = parts[7].model_copy(
            update={"communication": "OPTIONAL", "protected_finding_refs": ()}
        )
        model = FixtureModel("DEFER", "SILENT")
        await evaluate(parts, model, need=need)
        db, owner = parts[0][:2]
        commitment = (await parts[5].history(owner, (need.tracking_ref,)))[1][0]
        expired = AttentionCommitment.model_validate(
            {
                **commitment.model_dump(),
                "version": 2,
                "expires_at": datetime.now(UTC) - timedelta(seconds=1),
                "reconsider_at": datetime.now(UTC) - timedelta(hours=1),
            }
        )
        async with db.transaction() as cx:
            await parts[5]._transition(cx, owner_scope(owner), expired)
        state = None
        for _ in range(10):
            await parts[6].sweep()
            async with db.transaction() as cx:
                row = await (
                    await cx.execute(
                        "SELECT body->>'state' AS state FROM pii.attention_transitions WHERE "
                        "owner_scope=%s AND commitment_ref=%s ORDER BY version DESC LIMIT 1",
                        (owner_scope(owner), commitment.commitment_ref),
                    )
                ).fetchone()
            state = row["state"]
            if state == "EXPIRED":
                break
        assert state == "EXPIRED" and len(model.calls) == 2
        assert not (await parts[5].history(owner, (need.tracking_ref,)))[0]

    run(exercise())


def test_historical_brief_feedback_retains_original_scope_without_execution_authority():
    async def exercise():
        from pib.application.models import ChangeCommand
        from pib.core.attention import AttentionFeedback

        parts = await prepared()
        decision = await evaluate(parts)
        await publish(parts, decision)
        db, owner, tracking, orchestrator, record, *_ = parts[0]
        brief = (await PostgresFinalBriefs(db).list(owner, record.id))[0]
        await tracking.change(
            owner,
            ChangeCommand(
                tracking_id=record.id,
                expected_token=record.edit_token,
                message_fingerprint="new-feedback-scope",
                record=orchestrator.change_record(record, "New need"),
            ),
        )
        feedback = AttentionFeedback(
            feedback_ref="atf_fixture",
            brief_ref=brief.brief_ref,
            kind="USEFULNESS",
            expression="Helpful for the original question.",
            recorded_at=datetime.now(UTC),
        )
        await parts[5].feedback(owner, feedback)
        await parts[5].feedback(
            owner, feedback.model_copy(update={"recorded_at": datetime.now(UTC)})
        )
        await PostgresResearchRetention(db, RetentionPolicy()).expire(
            owner, "historical-feedback-purge"
        )
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.attention_feedback WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert len(rows) == 1 and rows[0]["body"]["scope"] == "BRIEF"
        assert rows[0]["body"]["expression"] == feedback.expression

    run(exercise())


def test_publication_of_old_outcome_cannot_fulfil_a_revised_outcomes_commitments():
    async def exercise():
        parts = await prepared()
        original = await evaluate(parts, operation_key="original-outcome")
        need = parts[7]
        revised_outcome = need.brief.outcome.model_copy(
            update={
                "findings": (
                    need.brief.outcome.findings[0].model_copy(
                        update={"uncertainty": "The measurement requires a new qualification."}
                    ),
                )
            }
        )
        revised = need.model_copy(
            update={"brief": need.brief.model_copy(update={"outcome": revised_outcome})}
        )
        await evaluate(parts, FixtureModel(), "revised-outcome", revised)
        await publish(parts, original)
        exposure, pending, _ = await parts[5].history(parts[0][1], (need.tracking_ref,))
        assert len(exposure) == 1 and len(pending) == 2
        assert all(c.state in {"OPEN", "BLOCKED"} and c.publication_ref is None for c in pending)

    run(exercise())


@pytest.mark.parametrize("partitioned", [False, True])
@pytest.mark.parametrize(
    "rendering",
    [
        "legacy",
        "rendered",
        "unrenderable",
        "disclosure-rendered",
        "disclosure-unrenderable",
        "disclosure-reject",
    ],
)
def test_qualification_v02_persists_selection_publication_exposure_and_deferred_trace(
    partitioned, rendering
):
    from pib.agents.brief_composer import BriefComposer
    from pib.core.final_brief import required_qualifications
    from tests.unit.test_final_brief import ScriptedModel

    async def exercise():
        parts = await prepared()
        values, sessions, launch, intent, completion, repository, service, need, gateway, _ = parts
        db, owner, _, _, record, admission, _, source, _ = values
        original = completion.proposal
        compound = "Primary error remains bounded. Primary method remains uncertain."
        first = original.outcome.findings[0].model_copy(
            update={"uncertainty": compound if partitioned else "Primary estimate is qualified."}
        )
        second = first.model_copy(
            update={"finding_ref": "finding:ancillary", "uncertainty": "Ancillary-only limitation."}
        )
        proposal = original.model_copy(
            update={
                "outcome": original.outcome.model_copy(update={"findings": (first, second)}),
                "briefing": original.briefing.model_copy(
                    update={
                        "limitations": (
                            *original.briefing.limitations,
                            first.uncertainty,
                            second.uncertainty,
                        ),
                        "findings": (
                            *original.briefing.findings,
                            original.briefing.findings[0].model_copy(
                                update={"finding_ref": "finding:ancillary"}
                            ),
                        ),
                    }
                ),
            }
        )
        completion = completion_fixture(intent, proposal, source)
        need = need.model_copy(
            update={
                "brief": composition_input(intent, completion, (source,)),
                "communication": "REQUIRED",
                "protected_finding_refs": (first.finding_ref,),
            }
        )

        class Partial(FixtureModel):
            async def generate(self, request, output_type):
                response = await super().generate(request, output_type)
                if "qualification_catalog" in json.loads(request.input_json):
                    output = output_type.model_validate(response.output)
                    candidates = output.candidates
                    candidates = tuple(
                        c.model_copy(
                            update={
                                "action": "DEFER",
                                "reconsider_at": need.brief.outcome.evaluated_at
                                + timedelta(hours=1),
                            }
                        )
                        if i == 1
                        else c
                        for i, c in enumerate(candidates)
                    )
                    if partitioned:
                        from pib.core.brief_qualifications import QualificationPartitionJudgment

                        coverage = tuple(
                            QualificationPartitionJudgment.model_validate(
                                {
                                    "qualification_ref": q.qualification_ref,
                                    "scope": "PARTITIONED",
                                    "parts": [
                                        {
                                            "text": text,
                                            "scope": "FINDINGS",
                                            "finding_refs": [ref],
                                            "rationale": "Unpaid independent clause fixture.",
                                            "basis_refs": [q.qualification_ref],
                                        }
                                        for text, ref in (
                                            ("Primary error remains bounded.", first.finding_ref),
                                            (
                                                "Primary method remains uncertain.",
                                                first.finding_ref,
                                            ),
                                        )
                                    ],
                                }
                            )
                            if next(
                                v
                                for v in json.loads(request.input_json)["qualification_catalog"]
                                if v["qualification_ref"] == q.qualification_ref
                            )["text"]
                            == compound
                            else q
                            for q in output.qualification_coverage
                        )
                        output = output.model_copy(update={"qualification_coverage": coverage})
                    response = response.model_copy(
                        update={
                            "output": output.model_copy(
                                update={"candidates": candidates}
                            ).model_dump(mode="json")
                        }
                    )
                return response

        gateway.provider = Partial()
        decision = await service.evaluate(
            owner,
            (need,),
            model=gateway,
            operation_key="qualified:scope",
            runtime_run_ref=launch.start.agent_run_id,
            expires_at=await repository.deadline(owner, admission.run_ref),
            qualifications=True,
            qualification_partitions=partitioned,
            qualification_source_scopes=partitioned,
        )
        assert decision.version == ("attention-v0.3" if partitioned else "attention-v0.2")
        selection = attention_selection(need, decision)
        uncertainty, limitations, unmet = required_qualifications(need.brief, selection)
        from pib.core.final_brief import FinalBriefContent

        content = FinalBriefContent(
            title=proposal.briefing.title,
            summary={"text": proposal.briefing.summary, "finding_refs": [first.finding_ref]},
            findings=(proposal.briefing.findings[0],),
            uncertainties=tuple(sorted(uncertainty)),
            limitations=tuple(sorted(limitations)),
            unresolved_requirements=tuple(sorted(unmet)),
        )
        assert "Ancillary-only limitation." not in content.uncertainties
        if partitioned:
            assert compound in content.uncertainties
        response = content.model_dump(mode="json")
        package_version = (
            "brief-rendering-package-v0.2"
            if rendering.startswith("disclosure-")
            else "brief-rendering-package-v0.1"
        )
        if rendering != "legacy":
            from pib.core.final_brief import rendering_package

            package = rendering_package(need.brief, selection, version=package_version)
            response = {
                "result": {
                    "outcome": "RENDERED",
                    "package_fingerprint": package["package_fingerprint"],
                    "content": response,
                }
            }
            if rendering.endswith("unrenderable"):
                response = {
                    "result": {
                        "outcome": "UNRENDERABLE",
                        "package_fingerprint": package["package_fingerprint"],
                        "affected_refs": [first.finding_ref, need.brief.intent.canonical_ref],
                        "conflict": "Synthetic cited rendering conflict; reassessment required.",
                    }
                }
        review = {"verdict": "ACCEPT", "summary": "Unpaid fidelity fixture", "objections": []}
        if rendering == "disclosure-reject":
            response["result"]["content"]["title"] += " Ancillary-only detail disclosed."
            review = {
                "verdict": "REJECT",
                "summary": "Unauthorized deferred detail.",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "PRESENTATION",
                        "message": "Title discloses deferred information.",
                        "context_refs": [need.brief.outcome.outcome_ref],
                    }
                ],
            }
        model = ScriptedModel([response, review])
        composition = await BriefComposer(
            model,
            rendering_contract_enabled=rendering != "legacy",
            rendering_package_version=package_version,
        ).compose(
            need.brief,
            operation_ref="qualified:compose",
            now=lambda: need.brief.outcome.evaluated_at,
            selection=selection,
        )
        if rendering.endswith("unrenderable") or rendering == "disclosure-reject":
            assert composition.disposition == "WITHHELD"
            assert len(model.requests) == (2 if rendering == "disclosure-reject" else 1)
            assert composition.selection == selection
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
            exposures, commitments, _ = await repository.history(owner, (record.id,))
            assert not exposures and len(commitments) == 2
            assert all(
                c.publication_ref is None and c.state in {"OPEN", "BLOCKED"} for c in commitments
            )
            assert await PostgresFinalBriefs(db).list(owner, record.id) == ()
            assert (await repository.private(owner, decision.decision_ref))[0] == decision
            return
        assert composition.disposition == "PUBLISHED"
        assert len((await repository.history(owner, (record.id,)))[1]) == 2
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        exposures, commitments, _ = await repository.history(owner, (record.id,))
        assert len(exposures) == 1 and exposures[0].finding_refs
        assert len(commitments) == 1 and commitments[0].state == "OPEN"
        published = (await PostgresFinalBriefs(db).list(owner, record.id))[0]
        assert published.composition.selection == selection
        assert "rationale" not in selection.model_dump_json()
        private = await repository.private(owner, decision.decision_ref)
        assert private is not None and private[0].proposal.qualification_coverage

    run(exercise())


def test_attention_reuses_authorized_published_history_and_retains_its_source_dependency():
    async def exercise():
        from pib.application.research_history import ResearchHistory
        from pib.application.services.briefs import BriefApplicationService
        from pib.application.services.research import ResearchApplicationService
        from tests.integration.test_communication_meaning_publication import MeaningFixtureModel
        from tests.integration.test_research_history_context import Rights as HistoryRights

        first = await prepared()
        await publish(first, await evaluate(first))
        second = await next_investigation(first)
        values, sessions, launch, _, _, repository, service, need, _, _ = second
        db, owner, tracking, orchestrator, record, admission, *_ = values
        rights = HistoryRights()
        history_service = ResearchApplicationService(
            tracking=tracking,
            canonical=None,
            sessions=sessions,
            orchestrator=orchestrator,
            authorization=RetentionPolicy(),
            rights=rights,
            program=program(),
            versions=record.start.versions,
            briefs=BriefApplicationService(
                tracking, PostgresFinalBriefs(db), RetentionPolicy(), rights
            ),
        )
        service.history = ResearchHistory(history_service, sessions)

        class Capture(MeaningFixtureModel):
            calls = []

            async def generate(self, request, output_type):
                self.calls.append(request)
                return await super().generate(request, output_type)

        model = Capture()
        decision = await service.evaluate(
            owner,
            (need,),
            model=model,
            operation_key="history-B",
            runtime_run_ref=launch.start.agent_run_id,
            expires_at=await repository.deadline(owner, admission.run_ref),
            semantic_meaning=True,
        )
        proposed = json.loads(model.calls[0].input_json)
        reviewed = json.loads(model.calls[1].input_json)["full_context"]
        assert proposed == reviewed
        assert proposed["historical_context"][0]["published_briefs"]
        assert first[7].brief.outcome.run_ref in {
            h["run_ref"] for h in proposed["historical_context"]
        }
        prior = (await repository.history(owner, (record.id,)))[0][0]
        assert prior.brief_ref in proposed["historical_context"][0]["brief_refs"]
        assert set(prior.finding_refs).issubset(proposed["historical_candidate_index"])
        async with db.transaction() as cx:
            deps = await (
                await cx.execute(
                    "SELECT run_ref FROM pii.attention_dependencies "
                    "WHERE owner_scope=%s AND decision_ref=%s",
                    (owner_scope(owner), decision.decision_ref),
                )
            ).fetchall()
        assert {r["run_ref"] for r in deps} == {admission.run_ref, first[0][5].run_ref}
        rights.denied = True
        blocked = Capture()
        blocked.calls = []
        with pytest.raises(ValueError, match="historical meaning unavailable"):
            await service.evaluate(
                owner,
                (need,),
                model=blocked,
                operation_key="history-denied",
                runtime_run_ref=launch.start.agent_run_id,
                expires_at=await repository.deadline(owner, admission.run_ref),
                semantic_meaning=True,
            )
        assert not blocked.calls

    run(exercise())
