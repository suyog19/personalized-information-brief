"""Incremental acknowledgment through the existing PostgreSQL publication transaction."""

import hashlib
import os
from datetime import UTC, datetime

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.core.attention import attention_selection
from pib.core.final_brief import composition_input
from pib.core.research_review import review_fingerprint
from tests.integration.test_attention import (
    FixtureModel,
    evaluate,
    next_investigation,
    prepared,
    publish,
)
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


@pytest.mark.parametrize("reject", [False, True])
def test_incremental_acknowledgment_uses_reviewed_publication_and_preserves_the_baseline(reject):
    from pib.agents.brief_composer import BriefComposer
    from pib.application.research_capabilities import research_capability_snapshot
    from pib.application.services.briefs import brief_projection
    from pib.core.attention import AttentionProposalV03, IncrementalAttentionProposal
    from pib.core.final_brief import FinalBriefContent, rendering_package
    from tests.unit.test_brief_rendering import ACCEPT, rendered
    from tests.unit.test_final_brief import ScriptedModel

    async def exercise():
        initial = await prepared()
        db, owner, _, _, record = initial[0][:5]
        briefs = PostgresFinalBriefs(db)
        await publish(initial, await evaluate(initial))
        baseline = (await briefs.list(owner, record.id))[0]

        snapshot = research_capability_snapshot(
            reader_composition=False, selected_writing_version="v0.3"
        )
        initial_launch = initial[2]
        followup_start = initial_launch.start.model_copy(
            update={"input": {**initial_launch.start.input, "research_capabilities": snapshot}}
        )
        followup_seed = (
            *initial[:2],
            initial_launch.model_copy(update={"start": followup_start}),
            *initial[3:],
        )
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
            _,
        ) = await next_investigation(followup_seed)
        source = values[7]
        # This inspection supports the comparison only, without a finding assessment.
        excerpt = "The comparison inspected the same result within the same scope."
        comparison = source.model_copy(
            update={
                "observation_ref": "source:comparison-only",
                "tool_operation_ref": "inspect:comparison-only",
                "excerpt": excerpt,
                "content_sha256": hashlib.sha256(excerpt.encode()).hexdigest(),
            }
        )
        permit = (await sessions.permits(owner, launch.admission.run_ref))[0]
        comparison_permit = permit.model_copy(
            update={"observation_ref": comparison.observation_ref}
        )
        await sessions.store_source(owner, launch.admission.run_ref, comparison, comparison_permit)
        sources = await sessions.observations(owner, launch.admission.run_ref)
        completion = completion.model_copy(
            update={
                "review": completion.review.model_copy(
                    update={
                        "summary": "A matched comparison establishes no meaningful change.",
                        "input_fingerprint": review_fingerprint(
                            intent, completion.proposal, sources
                        ),
                    }
                )
            }
        )
        brief_input = composition_input(
            intent, completion, sources, include_investigation_summary=True
        )
        need = need.model_copy(update={"brief": brief_input})

        class AcknowledgmentModel(FixtureModel):
            async def generate(self, request, output_type):
                if not issubclass(output_type, IncrementalAttentionProposal):
                    return await super().generate(request, output_type)
                response = await super().generate(request, AttentionProposalV03)
                data = response.output
                data["needs"][0].update(
                    policy_status="ASSESSED",
                    policy_basis_refs=[intent.canonical_ref],
                    communication_obligation="REQUIRED",
                    incremental={
                        "kind": "NO_MEANINGFUL_CHANGE",
                        "baseline_brief_ref": baseline.brief_ref,
                        "observation_refs": [comparison.observation_ref],
                        "omitted_historical_parts": [],
                    },
                )
                return response

        gateway.provider = AcknowledgmentModel("SUPPRESS", "SEND")
        decision = await service.evaluate(
            owner,
            (need,),
            model=gateway,
            operation_key="acknowledgment",
            runtime_run_ref=launch.start.agent_run_id,
            expires_at=await repository.deadline(owner, launch.admission.run_ref),
            qualifications=True,
            qualification_partitions=True,
            qualification_source_scopes=True,
            commitment_authority=True,
            incremental_communication=True,
        )
        selection = attention_selection(need, decision)
        assert selection.incremental.baseline_brief_ref == baseline.brief_ref
        assert not selection.selected_refs
        assert await briefs.list(owner, record.id) == (baseline,)
        content = FinalBriefContent(
            title="No significant change in the reviewed evidence",
            summary={
                "text": "The comparison found no significant change in the evidence reviewed.",
                "finding_refs": [],
            },
            findings=(),
        )
        package = rendering_package(brief_input, selection, version="brief-rendering-package-v0.4")
        review = (
            ACCEPT
            if not reject
            else {
                "verdict": "REJECT",
                "summary": "The fixture exercises an independent veto.",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "CERTAINTY",
                        "message": "Insufficient comparison.",
                        "context_refs": [brief_input.outcome.outcome_ref],
                    }
                ],
            }
        )
        model = ScriptedModel([rendered(package, content), review])
        composition = await BriefComposer(
            model,
            rendering_contract_enabled=True,
            rendering_package_version="brief-rendering-package-v0.4",
            selected_writing_version="v0.3",
        ).compose(
            brief_input,
            selection=selection,
            operation_ref="acknowledgment",
            now=lambda: datetime.now(UTC),
        )
        await sessions.finish(owner, launch.admission.run_ref, intent, completion, composition)
        await sessions.finish(owner, launch.admission.run_ref, intent, completion, composition)
        result = await briefs.list(owner, record.id)
        assert result[-1] == baseline
        assert await briefs.get(owner, record.id, baseline.brief_ref) == baseline
        assert await sessions.launch(owner, initial[2].admission.run_ref) == initial[2]
        if reject:
            assert result == (baseline,) and composition.disposition == "WITHHELD"
        else:
            assert len(result) == 2 and result[0].run_ref == launch.admission.run_ref
            assert comparison.observation_ref not in {
                a.observation_ref for a in result[0].assessments
            }
            assert comparison.model_copy(update={"excerpt": None}) in result[0].observations
            assert comparison_permit in result[0].permits
            view = brief_projection(result[0], record)
            assert (
                view["brief_id"] != baseline.brief_ref
                and view["content"]["summary"]["text"] == content.summary.text
            )

    run(exercise())


def test_publication_remains_exposure_for_a_new_intent_version():
    async def exercise():
        parts = await prepared()
        db, owner, _, _, record = parts[0][:5]
        await publish(parts, await evaluate(parts))
        baseline = (await PostgresFinalBriefs(db).list(owner, record.id))[0]
        new_version = baseline.intent.model_copy(
            update={"canonical_version": baseline.intent.canonical_version + 1}
        )
        repository = parts[5]
        (earlier,), _, _ = await repository.history(
            owner, (record.id,), comparison_intent=new_version
        )
        assert earlier.brief_ref == baseline.brief_ref and earlier.finding_refs
        assert earlier.same_intent_version is False

    run(exercise())
