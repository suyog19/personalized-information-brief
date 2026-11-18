"""Real PostgreSQL admission and Attention publication fences; deterministic unpaid models."""

import asyncio
import os

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.agents.brief_composer import BriefComposer
from pib.application.research_capabilities import research_capability_snapshot
from pib.core.attention import attention_selection
from pib.core.errors import PortError
from pib.core.final_brief import FinalBriefContent, rendering_package
from tests.integration.test_attention import evaluate, prepared
from tests.integration.test_integrated_research_storage import integrated_fixture
from tests.unit.test_brief_rendering import ACCEPT, rendered
from tests.unit.test_final_brief import ScriptedModel

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


@pytest.mark.parametrize(
    "pin,returned,fault",
    [
        (False, False, None),
        (True, True, None),
        (False, True, None),
        (True, False, None),
        (True, True, "schema"),
        (True, True, "fidelity"),
        (True, True, "review"),
    ],
)
@pytest.mark.parametrize("withheld", [False, True])
def test_selected_writing_requires_exact_immutable_admission_for_retention_and_publication(
    monkeypatch, pin, returned, fault, withheld
):
    # Keep the registered Attention test module's bytes intact. Inject only the
    # immutable launch configuration; real admission, review and storage still run.
    async def configured_fixture(*args, **kwargs):
        return await integrated_fixture(
            *args,
            **kwargs,
            research_capabilities=research_capability_snapshot(
                selected_writing=pin, reader_composition=False
            ),
        )

    monkeypatch.setattr("tests.integration.test_attention.integrated_fixture", configured_fixture)

    async def exercise():
        parts = await prepared()
        values, sessions, _, intent, completion, repository, _, need, _, _ = parts
        db, owner, _, _, record, admission, *_ = values
        decision = await evaluate(parts, qualifications=True, qualification_partitions=True)
        selection = attention_selection(need, decision)
        package = rendering_package(need.brief, selection, version="brief-rendering-package-v0.4")
        briefing = completion.proposal.briefing
        content = FinalBriefContent(
            title=briefing.title,
            summary={"text": briefing.summary, "finding_refs": selection.selected_refs},
            findings=briefing.findings,
            uncertainties=package["required_uncertainties"],
            limitations=package["required_limitations"],
            unresolved_requirements=package["unresolved_requirements"],
        )
        review = (
            ACCEPT
            if not withheld
            else {
                "verdict": "REJECT",
                "summary": "Unpaid independent veto fixture.",
                "objections": [
                    {
                        "severity": "MATERIAL",
                        "category": "PRESENTATION",
                        "message": "Synthetic objection retained privately.",
                        "context_refs": [need.brief.outcome.outcome_ref],
                    }
                ],
            }
        )
        model = ScriptedModel([rendered(package, content), review])
        composition = await BriefComposer(
            model,
            rendering_contract_enabled=True,
            rendering_package_version="brief-rendering-package-v0.4",
            selected_writing_version="v0.1" if returned else None,
        ).compose(
            need.brief,
            selection=selection,
            operation_ref="selected-profile",
            now=lambda: need.brief.outcome.evaluated_at,
        )
        assert len(model.requests) == 2
        if fault == "schema":
            composition = composition.model_copy(
                update={"schema_version": "final-brief-content-v0.2"}
            )
        elif fault == "fidelity":
            composition = composition.model_copy(
                update={"fidelity_version": "brief-fidelity-v0.16"}
            )
        elif fault == "review":
            last = composition.attempts[-1]
            composition = composition.model_copy(
                update={
                    "attempts": (
                        last.model_copy(
                            update={
                                "fidelity": last.fidelity.model_copy(
                                    update={"version": "brief-fidelity-v0.16"}
                                )
                            }
                        ),
                    )
                }
            )
        if pin != returned or fault:
            code = (
                "BRIEF_SELECTED_WRITING_VERSION_MISMATCH"
                if fault
                else "BRIEF_SELECTED_WRITING_NOT_ADMITTED"
            )
            with pytest.raises(PortError, match=code):
                await sessions.finish(owner, admission.run_ref, intent, completion, composition)
            assert not await PostgresFinalBriefs(db).list(owner, record.id)
            assert not (await repository.history(owner, (record.id,)))[0]
        else:
            await sessions.finish(owner, admission.run_ref, intent, completion, composition)
            briefs = await PostgresFinalBriefs(db).list(owner, record.id)
            assert len(briefs) == (0 if withheld else 1)
            if briefs:
                assert briefs[0].composition == composition
            assert len((await repository.history(owner, (record.id,)))[0]) == (0 if withheld else 1)

    asyncio.run(exercise())
