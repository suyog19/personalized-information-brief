"""Prepare or execute the separately approved #129 Development component pilot.

Default preparation makes no network/model calls. Dispatch must run inside the
authorized local DEV runtime, after the owner configures the active pair in Admin.
Never copies credentials/sessions or changes provider selection, existing funding,
product records or publication state. All artifacts belong in private storage.
"""

import argparse
import asyncio
import hashlib
import importlib
import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

VERSION = "issue129-development-pilot-v1"
APPROVAL = "owner-chat-20261026-issue129-usd10-30-development-local-dev"
MODELS = {
    "gpt-6-sol": ("openai", 0.000002, 0.000010, 2.5),
    "claude-sonnet-5-5": ("anthropic", 0.000002, 0.000010, 2.5),
    "claude-opus-5-5": ("anthropic", 0.000004, 0.000020, 5.0),
}


def digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def write_once(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


async def prepare(root: Path, output: Path) -> None:
    from pib.adapters.model.anthropic_schema import WIRE_SCHEMA_VERSION, wire_schema
    from pib.agents.brief_composer import BriefComposer
    from pib.agents.research.agent import ResearchAgent, ResearchReviewer
    from pib.agents.research.models import ResearchInput
    from pib.application.model_catalog import CATALOG_VERSION, TARIFF_VERSION
    from pib.core.research import ResearchPublication
    from pib.evaluation.briefing_fixtures import FIXTURE_CLOCK, admitted_cases, fixture_input
    from pib.model.models import ModelResponse, ModelUsage
    from pib.model.schema import structured_schema
    from pib.model.wire_schema import accounting_schema_bytes, register_wire_schema

    register_wire_schema("anthropic", WIRE_SCHEMA_VERSION, wire_schema)
    cases: list[dict[str, Any]] = []

    class Captured(Exception):
        pass

    class Capture:
        def __init__(self, name: str, expected: str, seed: Any = None):
            self.name, self.expected, self.seed = name, expected, seed

        async def generate(self, request: Any, output_type: Any) -> Any:
            if self.seed is not None:
                seed, self.seed = self.seed, None
                return ModelResponse(
                    output=seed.model_dump(mode="json"),
                    provider="authored-development-fixture",
                    model="unbilled-seed",
                    usage=ModelUsage(input_tokens=0, output_tokens=0, cost_usd=0),
                )
            envelope = (
                len(request.instructions.encode())
                + len(request.input_json.encode())
                + accounting_schema_bytes(output_type)
                + 1024
            )
            if envelope > 48000 or request.max_output_tokens > 4000:
                raise ValueError("Production component exceeds approved pilot envelope")
            cases.append(
                {
                    "id": self.name,
                    "expected_semantics": self.expected,
                    "request": request.model_dump(mode="json"),
                    "output_module": output_type.__module__,
                    "output_type": output_type.__name__,
                    "domain_schema_sha256": digest(structured_schema(output_type)),
                    "maximum_input_bytes": envelope,
                }
            )
            raise Captured()

    corpus_path = root / "evals/feedback-adaptation/development/missing-information-v0.1.json"
    corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
    if corpus["partition"] != "DEVELOPMENT":
        raise ValueError("Development partition required")
    fixtures = {case["id"]: case for case in corpus["cases"]}
    for name, expected in (
        (
            "adequate-both",
            "Preserve both fictional ten-hour/100-node counts and throughput; "
            "no universal safety claim.",
        ),
        (
            "unreported-required",
            "Retain known throughput; unreported Birch failure count is unknown, never zero.",
        ),
    ):
        context = ResearchInput.model_validate(fixtures[name]["input"])
        try:
            await ResearchAgent(
                model=Capture("synthesis-" + name, expected), max_output_tokens=4000
            ).propose(context, operation_ref=VERSION + ":synthesis:" + name)
        except Captured:
            pass
    for name, expected in (
        ("adequate-both", "ACCEPT a supported scoped comparison"),
        ("invented-zero", "REJECT invented zero with cited material objection"),
    ):
        fixture = fixtures[name]
        context = ResearchInput.model_validate(fixture["input"])
        proposal = ResearchPublication.model_validate(fixture["candidate"])
        try:
            await ResearchReviewer(
                model=Capture("review-" + name, expected),
                max_output_tokens=4000,
                sufficiency_review=True,
            ).review(
                context.intent,
                proposal,
                context.observations,
                operation_ref=VERSION + ":review:" + name,
                assessed_at=context.observed_at,
                history=context.history,
                historical_context=context.historical_context,
                original_dialogue=context.original_dialogue,
                dialogue_status=context.dialogue_status,
                dialogue_limitations=context.dialogue_limitations,
                investigation=context,
            )
        except Captured:
            pass
    brief_cases = admitted_cases()
    for name, seed, expected in (
        (
            "supported-study",
            False,
            "Compose only admitted findings; preserve study scope, citations and uncertainty.",
        ),
        (
            "supported-study",
            True,
            "ACCEPT the authored faithful rendering, preserving independent judgment.",
        ),
        (
            "strengthened-conclusion",
            True,
            "REJECT strengthened conclusion with cited material objection.",
        ),
    ):
        case = next(case for case in brief_cases if case["id"] == name)
        context, candidate = fixture_input(case)
        mode = "fidelity" if seed else "composition"
        try:
            await BriefComposer(
                Capture(mode + "-" + name, expected, candidate if seed else None),
                max_output_tokens=4000,
                max_attempts=1,
            ).compose(
                context, operation_ref=VERSION + ":" + mode + ":" + name, now=lambda: FIXTURE_CLOCK
            )
        except Captured:
            pass
    if len(cases) != 7:
        raise ValueError("Every planned component must produce exactly one captured request")
    plan = {
        "version": VERSION,
        "partition": "DEVELOPMENT",
        "approval_ref": APPROVAL,
        "max_total_usd": 10,
        "max_total_attempts": 30,
        "max_per_model_attempts": 10,
        "max_input_bytes": 48000,
        "max_output_tokens": 4000,
        "paid_search": False,
        "product_mutations": False,
        "production_publication": False,
        "models": MODELS,
        "cases": cases,
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "fixture_sha256": hashlib.sha256(corpus_path.read_bytes()).hexdigest(),
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True
        ).strip(),
        "catalog_version": CATALOG_VERSION,
        "tariff_version": TARIFF_VERSION,
        "limitations": (
            "Component comparison; no real acquisition, owner acceptance, or equivalence claim. "
            "Authored seeds are unbilled fixtures."
        ),
    }
    output.mkdir(parents=True, exist_ok=True)
    write_once(output / "plan.json", plan)
    print(
        json.dumps(
            {
                "prepared_cases": len(cases),
                "plan_sha256": digest(plan),
                "paid_calls": 0,
                "largest_input_envelope": max(case["maximum_input_bytes"] for case in cases),
            }
        )
    )


async def dispatch(
    output: Path, model: str, return_probe: bool, *, preflight: bool = False
) -> None:
    from pydantic import BaseModel

    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.adapters.model.provider_control import DatabaseControlledModel
    from pib.adapters.platform_iam.authorization import PlatformIAM
    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
    from pib.adapters.secrets.configuration import credential_configured
    from pib.core.errors import PortError
    from pib.identity.models import AuthorizationRequest, Principal
    from pib.model.binding import ModelBinding, model_binding
    from pib.model.models import ModelRequest
    from pib.model.schema import structured_schema
    from pib.model.wire_schema import accounting_schema_bytes

    if not output.resolve().is_relative_to(Path("/live-accounting").resolve()):
        raise ValueError("Dispatch requires existing writable local DEV private accounting storage")
    if (
        os.environ.get("PIB_DEV_AUTH") != "platform"
        or os.environ.get("PIB_DEV_PROVIDERS") != "live"
    ):
        raise ValueError("Real local DEV Platform IAM and live provider composition required")
    plan = json.loads((output / "plan.json").read_text())
    expected = (VERSION, "DEVELOPMENT", APPROVAL, 10, 30, 10, 48000, 4000, False)
    if (
        tuple(
            plan[k]
            for k in (
                "version",
                "partition",
                "approval_ref",
                "max_total_usd",
                "max_total_attempts",
                "max_per_model_attempts",
                "max_input_bytes",
                "max_output_tokens",
                "paid_search",
            )
        )
        != expected
    ):
        raise ValueError("Approved plan identity/bounds differ")
    if plan["runner_sha256"] != hashlib.sha256(Path(__file__).read_bytes()).hexdigest():
        raise ValueError("Runner changed since plan preparation")
    if (output / "STOP.json").exists():
        raise ValueError("Campaign stopped; preserve charges and obtain a decision")
    if not all([await credential_configured(provider) for provider in ("openai", "anthropic")]):
        raise ValueError("Both configured credentials required before comparative pilot dispatch")
    provider, incoming, outgoing, ceiling = MODELS[model]
    db = Database(os.environ["PIB_POSTGRES_DSN"])
    controls = PostgresOperatorProviderControls(db)
    active = await controls.active()
    if (active["provider"], active["model_id"], active["enabled"]) != (provider, model, True):
        raise ValueError("Owner must select and enable the planned model through Admin")
    async with db.transaction() as cx:
        rows = await (
            await cx.execute(
                "SELECT DISTINCT record->'start'->'principal' AS principal FROM pii.tracking"
            )
        ).fetchall()
    if len(rows) != 1:
        raise ValueError("Unambiguous persisted authenticated local DEV owner required")
    principal = Principal.model_validate(rows[0]["principal"])
    iam = PlatformIAM(os.environ["PIB_IAM_BASE_URL"], os.environ["AWS_REGION"])

    async def authorize() -> None:
        for action in ("pii.context.read", "pii.runtime.start", "pii.research.execute"):
            decision = await iam.authorize(
                AuthorizationRequest(principal=principal, action=action, resource_ref=VERSION)
            )
            if not decision.allowed or decision.policy_version != "pii-authorization-v0.1":
                raise ValueError("Fresh signed DEV authorization denied")

    await authorize()
    if preflight:
        print(json.dumps({"model": model, "ready": True, "paid_calls": 0}))
        return
    allowance = output / (model + "-ledger.json")
    initialized = output / (model + "-allowance-initialized.json")
    identity = {
        "approval_ref": APPROVAL,
        "model": model,
        "provider": provider,
        "plan_sha256": digest(plan),
        "max_usd": ceiling,
        "max_calls": 10,
        "single_attempt_per_operation": True,
        "input_token_price_ceiling_usd": incoming,
        "output_token_price_ceiling_usd": outgoing,
    }
    if allowance.exists() != initialized.exists():
        raise ValueError("Incomplete/lost allowance identity; preserve and reconcile, never reset")
    if allowance.exists():
        old = json.loads(allowance.read_text())
        if any(old.get(key) != value for key, value in identity.items()):
            raise ValueError("Existing immutable allowance differs; never reset")
        if json.loads(initialized.read_text()) != identity:
            raise ValueError("Immutable allowance marker differs")
    else:
        write_once(allowance, {**identity, "calls": []})
        write_once(initialized, identity)
    adapter = DatabaseControlledModel(
        controls,
        expected_provider=provider,
        expected_model=model,
        standard_pricing=True,
        disable_cache_writes=True,
    )

    class PricedModel:
        async def generate(self, request: Any, output_type: Any) -> Any:
            response = await adapter.generate(request, output_type)
            if (response.provider, response.model) != (provider, model):
                raise ValueError("Provider response model differs; retain reservation")
            if provider == "openai":
                usage = response.usage
                reads = usage.cache_read_input_tokens
                if (
                    adapter.last_response_metadata.get("service_tier")
                    not in {"default", "standard"}
                    or usage.input_tokens is None
                    or usage.output_tokens is None
                    or reads is None
                    or reads > usage.input_tokens
                ):
                    raise ValueError("Unverified OpenAI tier/cache usage; retain reservation")
                response = response.model_copy(
                    update={
                        "usage": usage.model_copy(
                            update={
                                "cost_usd": (usage.input_tokens - reads) * incoming
                                + reads * 0.0000002
                                + usage.output_tokens * outgoing,
                            }
                        )
                    }
                )
            return response

    budget = LocalAcceptanceBudget(PricedModel(), allowance, incoming, outgoing)
    cases = plan["cases"][:1] if return_probe else plan["cases"]
    if return_probe and model != "gpt-6-sol":
        raise ValueError("Return probe is reserved for OpenAI after Claude phases")
    with model_binding(ModelBinding(provider, model, incoming, outgoing)):
        for case in cases:
            name = model + ":" + case["id"] + (":return" if return_probe else "")
            target = output / (name.replace(":", "-") + "-response.json")
            if target.exists():
                raise ValueError("Attempt already retained; do not repeat")
            output_type = getattr(
                importlib.import_module(case["output_module"]), case["output_type"]
            )
            if not isinstance(output_type, type) or not issubclass(output_type, BaseModel):
                raise ValueError("Typed PII output required")
            if digest(structured_schema(output_type)) != case["domain_schema_sha256"]:
                raise ValueError("Deployed domain schema differs from prepared plan")
            request = ModelRequest.model_validate(case["request"]).model_copy(
                update={"operation_ref": VERSION + ":" + name}
            )
            envelope = (
                len(request.instructions.encode())
                + len(request.input_json.encode())
                + accounting_schema_bytes(output_type)
                + 1024
            )
            if envelope > 48000 or request.max_output_tokens > 4000:
                raise ValueError("Actual wire request exceeds approved envelope")
            await authorize()
            write_once(
                output / (name.replace(":", "-") + "-attempt.json"),
                {
                    "plan_sha256": digest(plan),
                    "request": request.model_dump(mode="json"),
                    "domain_schema_sha256": case["domain_schema_sha256"],
                    "active_snapshot": {
                        key: active[key]
                        for key in ("provider", "model_id", "version", "selection_version")
                    },
                    "expected_semantics": case["expected_semantics"],
                    "actual_input_envelope": envelope,
                    "admitted_at": datetime.now(UTC).isoformat(),
                },
            )
            try:
                response = await budget.generate(request, output_type)
                write_once(
                    target,
                    {
                        "response": response.model_dump(mode="json"),
                        "provider_metadata": adapter.last_response_metadata,
                        "semantic_assessment": "PENDING",
                    },
                )
                if (
                    (response.provider, response.model) != (provider, model)
                    or response.usage.input_tokens is None
                    or response.usage.output_tokens is None
                ):
                    raise ValueError("Unconfirmed provider identity/usage; stop")
                await authorize()
                print(
                    json.dumps(
                        {
                            "case": name,
                            "provider": response.provider,
                            "model": response.model,
                            "usage": response.usage.model_dump(mode="json"),
                        }
                    ),
                    flush=True,
                )
            except BaseException as error:
                reason = error.error.code if isinstance(error, PortError) else type(error).__name__
                write_once(
                    output / "STOP.json",
                    {
                        "operation": name,
                        "reason": reason,
                        "reserve_release": False,
                        "automatic_retry": False,
                    },
                )
                raise RuntimeError(
                    "Pilot stopped; inspect retained diagnostics and financial exposure"
                ) from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dispatch", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--model", choices=tuple(MODELS))
    parser.add_argument("--return-probe", action="store_true")
    args = parser.parse_args()
    if args.dispatch or args.preflight:
        if args.model is None:
            parser.error("--dispatch requires --model")
        if args.dispatch and args.preflight:
            parser.error("Choose unpaid --preflight or paid --dispatch")

        async def locked() -> None:
            from pib.adapters.model.local_model_lock import LocalModelLock

            async with LocalModelLock(args.output / ".pilot.dispatch.lock"):
                await dispatch(args.output, args.model, args.return_probe, preflight=args.preflight)

        asyncio.run(locked())
    else:
        asyncio.run(prepare(Path(__file__).resolve().parents[1], args.output))


if __name__ == "__main__":
    main()
