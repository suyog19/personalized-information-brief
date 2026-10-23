"""Real PostgreSQL boundary; fixed model/IAM fixtures, no semantic quality claims."""

import json
import os
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.agents.brief_composer import BriefComposer
from pib.application.services.briefs import BriefApplicationService
from pib.core.attention import AttentionReviewV04, attention_selection
from pib.core.final_brief import (
    FinalBriefContent,
    semantic_publication_sources,
    semantic_rendering_package,
)
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.final_briefs import publication_source_catalog
from pib.persistence.research_execution import utc_now
from tests.integration.test_attention import prepared
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.unit.test_attention import proposal_for
from tests.unit.test_brief_rendering import rendered
from tests.unit.test_final_brief import ScriptedModel

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


class MeaningFixtureModel:
    async def generate(self, request, output_type):
        data = json.loads(request.input_json)
        if output_type is AttentionReviewV04:
            source = data["full_context"]
            output = output_type(
                verdict="ACCEPT",
                summary="Unpaid fixture judgment only.",
                checked_refs=source["expected_review_refs"],
                checked_qualification_refs=source["expected_qualification_refs"],
                checked_meaning_refs=[n["need_ref"] for n in source["needs"]],
                objections=(),
            )
        else:
            context = SimpleNamespace(
                needs=[SimpleNamespace(need_ref=n["need_ref"]) for n in data["needs"]],
                candidates=data["candidate_index"],
                commitments=[],
                assembled_at=datetime.fromisoformat(data["assembled_at"]),
            )
            base = proposal_for(context)
            output = output_type.model_validate(
                {
                    **base.model_dump(mode="json"),
                    "communication_meanings": [
                        {
                            "need_ref": n["need_ref"],
                            "status": "READY",
                            "blocked_reason": None,
                            "statements": [
                                {
                                    "finding_ref": f["finding_ref"],
                                    "meaning": f["claim"],
                                    "assessment_refs": f["assessment_refs"],
                                    "essential_qualifications": [f["uncertainty"]]
                                    if f.get("uncertainty")
                                    else [],
                                }
                                for f in n["brief"]["outcome"]["findings"]
                            ],
                            "essential_qualifications": n["brief"]["review_caveats"],
                            "unresolved_requirements": n["brief"]["outcome"]["unmet_requirements"],
                            "basis_refs": [n["need_ref"], n["brief"]["outcome"]["outcome_ref"]],
                        }
                        for n in data["needs"]
                    ],
                }
            )
        return ModelResponse(
            provider="fixture",
            model="unpaid",
            output=output.model_dump(mode="json"),
            usage=ModelUsage(input_tokens=100, output_tokens=100, cost_usd=0),
        )


def test_semantic_admission_atomic_publication_exposure_commitment_and_safe_projection():
    async def exercise():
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
        ) = await prepared()
        db, owner, tracking, _, record, admission, _, source, _ = values
        permits = await sessions.permits(owner, admission.run_ref)
        brief = need.brief.model_copy(
            update={"publication_sources": publication_source_catalog((source,), permits)}
        )
        need = need.model_copy(update={"brief": brief})
        gateway.provider = MeaningFixtureModel()
        decision = await service.evaluate(
            owner,
            (need,),
            model=gateway,
            operation_key="semantic-publication",
            runtime_run_ref=launch.start.agent_run_id,
            expires_at=await repository.deadline(owner, admission.run_ref),
            semantic_meaning=True,
        )
        assert decision.review_version == "attention-review-v0.6"
        await db.migrate_all(Path("migrations"))
        async with db.transaction() as cx:
            fence = await (
                await cx.execute(
                    "SELECT pg_get_functiondef("
                    "'pii.guard_attention_decision()'::regprocedure) AS body"
                )
            ).fetchone()
            assert "attention-v0.4" in fence["body"]
        exposure, pending, _ = await repository.history(owner, (record.id,))
        assert not exposure and pending and all(c.state == "OPEN" for c in pending)
        selection = attention_selection(need, decision)
        meaning = decision.proposal.communication_meanings[0]
        original = completion.proposal.briefing
        content = FinalBriefContent(
            title=original.title,
            summary={
                "text": original.summary,
                "finding_refs": [f.finding_ref for f in original.findings],
            },
            findings=original.findings,
        )
        package = semantic_rendering_package(brief, selection, meaning)
        model = ScriptedModel(
            [
                rendered(package, content),
                {"verdict": "ACCEPT", "summary": "Unpaid fixture.", "objections": []},
            ]
        )
        composition = await BriefComposer(model).compose(
            brief,
            selection=selection,
            communication_meaning=meaning,
            operation_ref="semantic-final",
            now=utc_now,
        )
        assert composition.disposition == "PUBLISHED"
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        exposures, pending, _ = await repository.history(owner, (record.id,))
        assert len(exposures) == 1 and not pending
        briefs = PostgresFinalBriefs(db)
        published = (await briefs.list(owner, record.id))[0]
        assert published.composition == composition

        class Rights:
            async def revalidate_brief(self, value):
                pass

        api = BriefApplicationService(tracking, briefs, RetentionPolicy(), Rights())
        private = AsyncMock(side_effect=AssertionError("private rationale must not be published"))
        api.attention = SimpleNamespace(explain=private)
        view = await api.read(owner, record.id, published.brief_ref)
        assert view["attention"] is None and view["feedback_available"]
        assert not private.called
        assert view["sources"] == [
            s.model_dump(mode="json") for s in semantic_publication_sources(brief, selection)
        ]

    run(exercise())
