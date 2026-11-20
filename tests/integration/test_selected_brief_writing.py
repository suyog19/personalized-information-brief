"""Real PostgreSQL admission and Attention publication fences; deterministic unpaid models."""

import asyncio
import os

import pytest

from pib.adapters.postgres.final_briefs import PostgresFinalBriefs
from pib.agents.brief_composer import BriefComposer
from pib.application.research_capabilities import research_capability_snapshot
from pib.core.attention import attention_selection
from pib.core.brief_quotation import (
    QUOTATION_DELIVERY_CAPABILITY,
    QUOTATION_DELIVERY_VERSION,
    quotation_candidates,
)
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


@pytest.mark.parametrize("reviewed_delivery", [False, True])
def test_selected_quotation_is_bound_to_inspected_evidence_at_publication(
    monkeypatch, reviewed_delivery
):
    async def configured_fixture(*args, **kwargs):
        snapshot = research_capability_snapshot(
            reader_composition=False, inspection_denial_guard=True
        )
        snapshot["versions"]["brief-selected-writing"] = "v0.2"
        if reviewed_delivery:
            snapshot["versions"][QUOTATION_DELIVERY_CAPABILITY] = QUOTATION_DELIVERY_VERSION
        return await integrated_fixture(*args, **kwargs, research_capabilities=snapshot)

    monkeypatch.setattr("tests.integration.test_attention.integrated_fixture", configured_fixture)

    async def exercise():
        parts = await prepared()
        values, sessions, _, intent, completion, _, _, need, _, _ = parts
        db, owner, _, _, record, admission, *_ = values
        decision = await evaluate(parts, qualifications=True, qualification_partitions=True)
        selection = attention_selection(need, decision)
        input = need.brief
        quotes = quotation_candidates(
            input.outcome.findings,
            selection,
            input.assessments,
            input.observations,
            display_refs=frozenset(o.observation_ref for o in input.observations),
            exception_refs=frozenset(),
        )
        (quote,) = quotes
        source = next(s for s in input.observations if s.observation_ref == quote.observation_ref)
        package = rendering_package(
            input,
            selection,
            version="brief-rendering-package-v0.5",
            quotes=quotes,
        )
        briefing = completion.proposal.briefing
        content = FinalBriefContent(
            title=briefing.title,
            summary={"text": briefing.summary, "finding_refs": selection.selected_refs},
            findings=briefing.findings,
            uncertainties=package["required_uncertainties"],
            limitations=package["required_limitations"],
            unresolved_requirements=package["unresolved_requirements"],
        )
        draft = rendered(package, content)
        draft["result"]["quotations"] = [
            {"finding_ref": quote.finding_ref, "assessment_ref": quote.assessment_ref}
        ]
        model = ScriptedModel(
            [
                draft,
                {
                    **ACCEPT,
                    "quotation_judgments": [
                        {
                            "assessment_ref": quote.assessment_ref,
                            "verdict": "ACCEPT",
                            "purpose": None,
                            "work_ref": "fixture-work",
                            "work_title": source.source_title or str(source.source_url),
                            "author": None,
                            "reason": "Synthetic passage with standing display permission.",
                            "contains_computer_code": False,
                        }
                    ],
                },
            ]
        )
        composition = await BriefComposer(
            model,
            rendering_contract_enabled=True,
            rendering_package_version="brief-rendering-package-v0.4",
            selected_writing_version="v0.2",
        ).compose(
            input,
            selection=selection,
            operation_ref="quote-fixture",
            now=lambda: input.outcome.evaluated_at,
            quotation_candidates=quotes,
        )
        attempt = composition.attempts[-1]
        forged = quote.model_copy(update={"text": "This text was never inspected."})
        changed = composition.model_copy(
            update={"attempts": (attempt.model_copy(update={"quotations": (forged,)}),)}
        )
        with pytest.raises(ValueError, match="differs from its admitted inspected passage"):
            await sessions.finish(owner, admission.run_ref, intent, completion, changed)
        if reviewed_delivery:
            # An exact inspected and display-permitted quotation still needs a reviewed
            # delivery instruction on the new pin, even if a stored draft claims ACCEPT.
            with pytest.raises(ValueError, match="differs from its admitted inspected passage"):
                await sessions.finish(owner, admission.run_ref, intent, completion, composition)
            assert not await PostgresFinalBriefs(db).list(owner, record.id)
            return
        await sessions.finish(owner, admission.run_ref, intent, completion, composition)
        (brief,) = await PostgresFinalBriefs(db).list(owner, record.id)
        assert brief.composition.attempts[-1].quotations == quotes

    asyncio.run(exercise())
