"""Explicit local experiment composition; no automatic provider or budget enablement."""

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.model.research_experiment_budget import ExperimentBudget, ExperimentModel
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.research import PostgresResearchRepository
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.agents.research.models import AGENT_VERSION, PROMPT_VERSION, SCHEMA_VERSION
from pib.application.research import ResearchApplicationService
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.research import compose_research_application, compose_research_tools
from pib.bootstrap.research_execution import ResearchExecution
from pib.identity.ports import AuthorizationPort
from pib.model.ports import ModelPort
from pib.observability.ports import TelemetryPort
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fingerprint


def compose_adaptive_research(
    *,
    database: Database,
    runtime: DaprAgentRuntimeAdapter,
    model: ModelPort,
    model_name: str,
    api_key: str,
    budget: ExperimentBudget,
    authorization: AuthorizationPort,
    telemetry: TelemetryPort,
    limits: ResourceLimits,
    input_price: float,
    output_price: float,
    review_model: ModelPort,
    review_model_name: str,
    review_input_price: float,
    review_output_price: float,
    prompt_version: str = PROMPT_VERSION,
) -> ResearchApplicationService:
    versions = deployed_versions(
        "openai",
        model_name,
        configuration=fingerprint(
            {
                "input_price": input_price,
                "output_price": output_price,
                "experiment_phase": budget.phase,
                "limits": limits.model_dump(mode="json"),
                "review_model": review_model_name,
                "review_input_price": review_input_price,
                "review_output_price": review_output_price,
            }
        ),
    ).model_copy(
        update={
            "agent_definition": AGENT_VERSION,
            "prompt": prompt_version,
            "schema_version": SCHEMA_VERSION,
        }
    )
    operations = PostgresRuntimeRepository(database, versions)
    repository = PostgresResearchRepository(database)
    execution = ResearchExecution(
        prompt_version=prompt_version,
        model=ExperimentModel(model, budget, input_price, output_price),
        review_model=ExperimentModel(review_model, budget, review_input_price, review_output_price),
        review_input_price=review_input_price,
        review_output_price=review_output_price,
        tools=lambda record: compose_research_tools(
            api_key=api_key,
            record=record,
            research_run_ref=str(record.working_state["research_run_ref"]),
            repository=repository,
            operations=operations,
            authorization=authorization,
            telemetry=telemetry,
            experiment_budget=budget,
        ),
        repository=repository,
        operations=operations,
        authorization=authorization,
        telemetry=telemetry,
        input_token_price_usd=input_price,
        output_token_price_usd=output_price,
    )
    return compose_research_application(
        database=database,
        runtime=runtime,
        execution=execution,
        authorization=authorization,
        telemetry=telemetry,
        versions=versions,
        limits=limits,
    )
