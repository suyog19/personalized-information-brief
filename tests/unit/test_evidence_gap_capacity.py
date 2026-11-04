"""Real specialization bindings at bounded recovery's application admission boundary."""

import json

import pytest

from pib.model.capacity import input_bytes
from pib.runtime.policy import fingerprint
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from pib.specialization.consumption import SkillSelection, SpecializationSession
from pib.specialization.domains import domain_skill_catalog
from tests.presentation_support import run
from tests.unit.test_evidence_gap_recovery import configured
from tests.unit.test_specialization_consumption import authorized


async def capacity_fixture(
    monkeypatch, *, version="v0.2", max_calls=7, selectors=True, gap_version="v0.1"
):
    execution, record, sessions, semantic, tools = await configured(
        monkeypatch, "finish", gap_version=gap_version
    )
    versions = record.snapshot.versions.model_copy(
        update={
            "capability_versions": {
                **sessions.value.start.versions.capability_versions,
                "research-finishing-capacity": version,
            }
        }
    )
    sessions.value = sessions.value.model_copy(
        update={"start": sessions.value.start.model_copy(update={"versions": versions})}
    )
    record = record.model_copy(
        update={
            "snapshot": record.snapshot.model_copy(update={"versions": versions}),
            "limits": record.limits.model_copy(update={"max_model_calls": max_calls}),
        }
    )
    current = [record]
    receipts = {}

    class Operations:
        async def get(self, principal, run_ref):
            return current[0]

        async def operation(self, principal, run_ref, operation_ref):
            return receipts.get(operation_ref)

    execution.operations = Operations()

    def gateway(**kwargs):
        class CheckedModel:
            async def generate(self, request, output_type):
                if kwargs.get("admission_check"):
                    await kwargs["admission_check"](request, output_type)
                return await kwargs["provider"].generate(request, output_type)

        return CheckedModel()

    monkeypatch.setattr("pib.bootstrap.research_execution.DurableModelGateway", gateway)

    class CountingModel:
        def __init__(self):
            self.requests = []

        async def generate(self, request, output_type):
            self.requests.append((request, output_type))
            if output_type is SkillSelection:
                from pib.model.models import ModelResponse, ModelUsage

                response = ModelResponse(
                    output={"references": [], "rationale": "Generic processing suffices."},
                    provider="synthetic",
                    model="fixture",
                    usage=ModelUsage(),
                )
            else:
                response = await semantic.generate(request, output_type)
            receipts[request.operation_ref] = RuntimeOperationRecord(
                agent_run_id=record.snapshot.agent_run_id,
                operation_ref=request.operation_ref,
                kind=OperationKind.MODEL,
                request_fingerprint=fingerprint(request.model_dump(mode="json")),
                status=OperationStatus.SUCCEEDED,
                request_snapshot=request.model_dump(mode="json"),
                result={"output": response.output},
                attribution={"specialization": request.specialization},
            )
            snapshot = current[0].snapshot
            current[0] = current[0].model_copy(
                update={
                    "snapshot": snapshot.model_copy(
                        update={
                            "usage": snapshot.usage.model_copy(
                                update={
                                    "model_calls": snapshot.usage.model_calls + 1,
                                }
                            ),
                        }
                    ),
                }
            )
            return response

    execution.model = CountingModel()
    session = (
        SpecializationSession(
            domain_skill_catalog(),
            ("ai-ml-research", "ai-ml-research-evaluation"),
            context_ref=record.snapshot.agent_run_id,
            check=authorized,
        )
        if selectors
        else None
    )

    async def specialization(principal, run_ref):
        return session

    execution.specialization_session = specialization
    return execution, record, sessions, semantic, current, tools


@pytest.mark.parametrize(
    "version,max_calls,admitted",
    [
        ("v0.1", 9, False),
        ("v0.2", 9, True),
        ("v0.2", 8, False),
    ],
)
def test_completed_selectors_are_not_reserved_again_at_gap_admission(
    monkeypatch, version, max_calls, admitted
):
    async def exercise():
        execution, record, sessions, _, current, _ = await capacity_fixture(
            monkeypatch,
            version=version,
            max_calls=max_calls,
        )
        result = await execution.step(record)
        # Two selectors + decision + synthesis + independent review consumed five.
        assert current[0].snapshot.usage.model_calls == 5
        event = next(e for e in sessions.events if e.kind == "research.gap-recovery.admission")
        assert event.data["reason"] == ("ADMITTED" if admitted else "MODEL_CALL_HEADROOM")
        assert (result.working_state.get("gap_recovery_original") is not None) == admitted

    run(exercise())


@pytest.mark.parametrize(
    "version,max_calls,completed",
    [
        ("v0.1", 9, False),
        ("v0.2", 9, True),
        ("v0.2", 8, True),
    ],
)
def test_recovery_dispatch_counts_pending_and_consumed_selection_once(
    monkeypatch, version, max_calls, completed
):
    async def exercise():
        execution, record, sessions, model, current, _ = await capacity_fixture(
            monkeypatch,
            version=version,
            max_calls=max_calls,
            selectors=False,
        )
        first = await execution.step(record)
        assert current[0].snapshot.usage.model_calls == 3
        # A newly eligible scope has no binding yet. Exercise real selector callbacks,
        # then synthesis and independent review inside the six remaining calls.
        fresh = SpecializationSession(
            domain_skill_catalog(),
            ("ai-ml-research", "ai-ml-research-evaluation"),
            context_ref=record.snapshot.agent_run_id,
            check=authorized,
        )

        async def specialization(principal, run_ref):
            return fresh

        execution.specialization_session = specialization
        resumed = current[0].model_copy(
            update={
                "working_state": json.loads(json.dumps(first.working_state)),
            }
        )
        if completed:
            final = await execution.step(resumed)
            assert final.result_ref and model.reviews == 2
            assert current[0].snapshot.usage.model_calls == 8
        else:
            from pib.core.errors import PortError

            with pytest.raises(PortError, match="GAP_CAPACITY_MODEL_CALL_HEADROOM"):
                await execution.step(resumed)
            assert sessions.finished is None

    run(exercise())


def test_cold_session_restores_paid_selector_receipts_without_reselection(monkeypatch):
    async def exercise():
        execution, record, sessions, model, current, _ = await capacity_fixture(
            monkeypatch, max_calls=9
        )
        first = await execution.step(record)
        assert current[0].snapshot.usage.model_calls == 5

        async def load(ref):
            return await execution.operations.operation(
                record.principal, record.snapshot.agent_run_id, ref
            )

        restored = SpecializationSession(
            domain_skill_catalog(),
            ("ai-ml-research", "ai-ml-research-evaluation"),
            context_ref=record.snapshot.agent_run_id,
            check=authorized,
            load_record=load,
        )

        async def specialization(principal, run_ref):
            return restored

        execution.specialization_session = specialization
        final = await execution.step(
            current[0].model_copy(
                update={
                    "working_state": json.loads(json.dumps(first.working_state)),
                }
            )
        )
        # Unloaded receipts remain conservatively reserved at step entry. Loading
        # them must never dispatch the already-paid selections again.
        assert final.result_ref and len(restored.bindings) == 2
        assert current[0].snapshot.usage.model_calls == 7
        assert model.reviews == 2 and sessions.finished.disposition == "QUALIFIED"

    run(exercise())


def test_fully_supported_result_does_not_consume_recovery(monkeypatch):
    from pib.core.research import ResearchPublication

    async def exercise():
        execution, record, sessions, model, current, tools = await capacity_fixture(
            monkeypatch, max_calls=9
        )
        original_generate = model.generate

        async def generate(request, output_type):
            response = await original_generate(request, output_type)
            if output_type is ResearchPublication:
                response.output["outcome"]["assessment"] = "SUFFICIENT"
                response.output["outcome"]["unmet_requirements"] = []
            elif "sufficiency" in response.output:
                response.output["sufficiency"]["requirements"].pop()
                response.output["sufficiency"]["stopping"] = "JUSTIFIED"
                response.output["verdict"] = "ACCEPT"
            return response

        model.generate = generate
        result = await execution.step(record)
        assert result.result_ref and sessions.finished.disposition == "SUPPORTED"
        assert current[0].snapshot.usage.model_calls == 5
        assert not tools and not result.working_state.get("gap_recovery_used")
        assert not any(e.kind == "research.gap-recovery.admission" for e in sessions.events)

    run(exercise())


@pytest.mark.parametrize(
    "subject,claim",
    [
        ("bridge vibration trials", "The comparison sample's measured displacement was 37 mm."),
        ("cold-chain packaging trials", "The comparison sample held 37 degrees C for 2 hours."),
        ("acoustic panel trials", "The comparison sample's measured reduction was 37 dB at 1 kHz."),
    ],
)
@pytest.mark.parametrize("gap_version", ["v0.1", "v0.2"])
@pytest.mark.parametrize("review_veto", [False, True])
def test_authorized_acquisition_can_change_reviewed_coverage_after_resumption(
    monkeypatch,
    subject,
    claim,
    gap_version,
    review_veto,
):
    import hashlib

    import httpx

    from pib.agents.research.models import ResearchDecision
    from pib.core.research import ResearchPublication
    from pib.model.models import ModelResponse, ModelUsage
    from pib.tools.models import ToolPolicy, ToolResponse
    from pib.tools.research import InspectRequest
    from tests.presentation_support import meaning
    from tests.unit.test_research_source_tools import inspector

    async def exercise():
        execution, record, sessions, model, current, _ = await capacity_fixture(
            monkeypatch,
            max_calls=9,
            gap_version=gap_version,
        )
        execution.canonical.intent = execution.canonical.intent.model_copy(
            update={
                "goal": meaning(f"Compare the two measured samples in {subject}, retaining units."),
            }
        )
        original_generate = model.generate
        inspection_calls = []
        acquired = []

        async def generate(request, output_type):
            payload = json.loads(request.input_json)
            if issubclass(output_type, ResearchDecision) and payload.get("gap_recovery"):
                if acquired:
                    return await original_generate(request, output_type)
                return ModelResponse(
                    provider="synthetic",
                    model="fixture",
                    usage=ModelUsage(),
                    output={
                        "action": "inspect",
                        "skill": "inspection",
                        "summary": "Inspect the comparison sample's authorized results section.",
                        "url": "https://source.example/report",
                        "section": "Results",
                        "gaps": ["An independently worded comparison rationale"]
                        if gap_version == "v0.2"
                        else ["Missing comparison"],
                        **(
                            {
                                "requirement_refs": [
                                    next(
                                        r["requirement_ref"]
                                        for r in payload["gap_recovery"]["requirements"]
                                        if r["requirement_ref"]
                                    )
                                ]
                            }
                            if gap_version == "v0.2"
                            else {}
                        ),
                    },
                )
            response = await original_generate(request, output_type)
            if acquired and output_type is ResearchPublication:
                output = response.output
                ref = acquired[0].observation_ref
                output["assessments"].append(
                    {
                        "assessment_ref": "assessment:comparison",
                        "observation_ref": ref,
                        "claim": claim,
                        "supporting_excerpt": claim,
                        "support": "SUPPORTED",
                    }
                )
                output["outcome"]["findings"].append(
                    {
                        "finding_ref": "finding:comparison",
                        "claim": claim,
                        "assessment_refs": ["assessment:comparison"],
                    }
                )
                output["briefing"]["findings"].append(
                    {
                        "finding_ref": "finding:comparison",
                        "text": claim,
                        "citation_observation_refs": [ref],
                    }
                )
                output["outcome"]["assessment"] = "SUFFICIENT"
                output["outcome"]["unmet_requirements"] = []
                # The separately scripted reviewer uses the revised publication.
                model.proposal = ResearchPublication.model_validate(output)
            elif acquired and output_type is not ResearchPublication:
                output = response.output
                missing = output["sufficiency"]["requirements"][-1]
                missing.update(
                    {
                        "status": "ESTABLISHED",
                        "observation_refs": [acquired[0].observation_ref],
                        "explanation": "The newly inspected measurement is explicitly cited.",
                    }
                )
                output["sufficiency"]["stopping"] = "JUSTIFIED"
                output["verdict"] = "REJECT" if review_veto else "ACCEPT"
            return response

        model.generate = generate

        def page(req):
            return (
                httpx.Response(200, text="User-agent: *\nAllow: /\n")
                if (req.url.path == "/robots.txt")
                else httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text=(
                        f"<html><title>Controlled {subject}</title><article>"
                        f"<h1>Results</h1><p>{claim}</p></article></html>"
                    ),
                )
            )

        class ControlledTool:
            def __init__(self, **kwargs):
                self.gate = kwargs["gate"]

            async def execute(self, req):
                await self.gate.check()
                inspection_calls.append(req)
                result = await inspector(page).inspect(
                    InspectRequest.model_validate(req.arguments),
                    req.operation_ref,
                )
                return ToolResponse(content=result.model_dump(mode="json"), cost_usd=0)

        async def store_source(principal, run_ref, observation, permit):
            assert permit.observation_ref == observation.observation_ref
            assert (
                observation.content_sha256
                == hashlib.sha256(observation.excerpt.encode()).hexdigest()
            )
            acquired.append(observation)
            sessions.sources = (*sessions.sources, observation)
            model.sources = sessions.sources

        sessions.store_source = store_source
        execution.tools.policy = lambda _: ToolPolicy(max_cost_usd=0, timeout_seconds=30)
        monkeypatch.setattr("pib.bootstrap.research_execution.RuntimeTool", ControlledTool)
        first = await execution.step(record)
        assert first.working_state["gap_recovery_original"]
        result = first
        for _ in range(3):
            resumed = current[0].model_copy(
                update={
                    "working_state": json.loads(json.dumps(result.working_state)),
                }
            )
            result = await execution.step(resumed)
            if result.result_ref:
                break
        assert result.result_ref and len(inspection_calls) == 1
        assert result.working_state["gap_recovery_actions"] == 1
        assert sessions.finished.disposition == ("WITHHELD" if review_veto else "SUPPORTED")
        assert not sessions.finished.proposal.outcome.unmet_requirements
        assert current[0].snapshot.usage.model_calls == 9
        assert model.reviews == 2
        # Continue the approved Research result through real Composer/Fidelity gates.
        from pib.agents.brief_composer import BriefComposer
        from pib.core.final_brief import FinalBriefContent, composition_input
        from tests.unit.test_final_brief import ScriptedModel

        if review_veto:
            with pytest.raises(ValueError):
                composition_input(execution.canonical.intent, sessions.finished, sessions.sources)
            return
        approved = composition_input(
            execution.canonical.intent, sessions.finished, sessions.sources
        )
        brief = FinalBriefContent(
            title="Controlled comparison",
            summary={
                "text": sessions.finished.proposal.briefing.summary,
                "finding_refs": [
                    f.finding_ref for f in sessions.finished.proposal.outcome.findings
                ],
            },
            findings=sessions.finished.proposal.briefing.findings,
            limitations=sessions.finished.proposal.briefing.limitations,
        )
        composer_model = ScriptedModel(
            [
                brief.model_dump(mode="json"),
                {"verdict": "ACCEPT", "summary": "Controlled independent Fidelity"},
            ]
        )
        composed = await BriefComposer(composer_model, max_attempts=1).compose(
            approved, operation_ref="controlled:compose", now=lambda: approved.outcome.evaluated_at
        )
        assert composed.disposition == "PUBLISHED" and len(composer_model.requests) == 2
        print(
            subject,
            "model_calls=9 tool_actions=1 input_byte_bound=",
            sum(input_bytes(req, output) for req, output in execution.model.requests),
        )

    run(exercise())


@pytest.mark.parametrize("version,admitted", [("v0.1", True), ("v0.2", False)])
def test_exhausted_action_allowance_does_not_admit_zero_acquisition_pass(
    monkeypatch, version, admitted
):
    async def exercise():
        execution, record, sessions, model, current, tools = await capacity_fixture(
            monkeypatch,
            version=version,
            max_calls=20,
            selectors=False,
        )
        record = record.model_copy(
            update={
                "limits": record.limits.model_copy(update={"max_steps": 50}),
                "working_state": {**record.working_state, "iteration": 29},
            }
        )
        current[0] = record
        result = await execution.step(record)
        event = next(e for e in sessions.events if e.kind == "research.gap-recovery.admission")
        assert event.data["reason"] == ("ADMITTED" if admitted else "ACTION_HEADROOM")
        if admitted:
            result = await execution.step(
                current[0].model_copy(
                    update={
                        "working_state": json.loads(json.dumps(result.working_state)),
                    }
                )
            )
        assert result.result_ref
        assert model.reviews == (2 if admitted else 1)
        assert not tools
        assert sessions.finished.disposition == "QUALIFIED"
        print(
            version,
            "exhausted calls=",
            current[0].snapshot.usage.model_calls,
            "input_byte_bound=",
            sum(input_bytes(req, output) for req, output in execution.model.requests),
        )

    run(exercise())
