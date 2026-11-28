"""One bounded, synthetic localhost acceptance run. Never a production entrypoint.

Serves the existing built React UI and RuntimeAPI; browser traffic is real HTTP.
Only authentication/privacy fixtures are local, reviewed synthetic policy. Semantic
calls use the existing agents and real OpenAI ModelPort. No paid grader or retries.
"""

import argparse
import asyncio
import hashlib
import json
import mimetypes
import os
import socket
import subprocess
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import uvicorn

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database, owner_scope
from pib.adapters.postgres.learning_evidence import PostgresLearningEvidence
from pib.adapters.postgres.restore_fence import PostgresRestoreFence
from pib.adapters.postgres.telemetry import PostgresTelemetry
from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import FormationPolicy, IntentFormationInput, UserInput
from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent
from pib.application.personalization import AuthorizedPersonalization
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.product_pilot import compose_product_pilot
from pib.bootstrap.user_understanding import semantic_learning_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.memory.learning import EvidenceContext, LearningSignal
from pib.memory.models import ContextResult
from pib.memory.user_knowledge import Narrative
from pib.observability.models import TelemetryEvent
from pib.runtime.models import ResourceLimits, RunRequest, StartRequest
from pib.runtime.policy import fail
from scripts.run_product_integration_demo import (
    INPUT_PRICE,
    MODEL,
    OUTPUT_PRICE,
    BudgetedModel,
    save,
)

SAMPLE = Path("evals/user-understanding/phase8/scenarios.json")
EPOCH = "phase8-local-synthetic"
EMAIL = "phase8@example.invalid"


def approval(args):
    if (
        not args.approved_usd.is_finite()
        or not Decimal(0) < args.approved_usd <= Decimal("0.50")
        or not 1 <= args.approved_calls <= 24
        or not args.approval_ref.strip()
    ):
        raise ValueError("Fresh explicit Phase 8 approval required, at most USD 0.50 / 24 calls")


class SyntheticPolicy:
    def __init__(self, principal, sample):
        self.principal, self.sample = principal, sample

    async def authenticate(self, token):
        if token != self.principal.user_id:
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, "SYNTHETIC_ONLY")
        return self.principal

    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.principal == self.principal,
            policy_version="phase8-local-synthetic",
            reason_code="SYNTHETIC_ONLY",
        )

    async def permit_narrative(self, principal, prose):
        # Deliberately narrow independent local policy, unsuitable for real users.
        # Technical secret screening also runs in the existing application service.
        return principal == self.principal and not any(
            word in prose.lower()
            for word in ("oncology", "cancer", "password", "credit card", "medical condition")
        )

    async def sanitize(self, principal, evidence):
        journey = self.sample["journey"]
        if principal == self.principal and evidence.original_expression == journey["message"]:
            return journey["excerpt"]
        return None  # No arbitrary-chat fallback.


class EmptyMemory:
    async def lookup(self, principal, request):
        return ContextResult(evidence=())


class Events:
    def __init__(self):
        self.events = []

    def emit(self, event: TelemetryEvent):
        self.events.append(event.model_dump(mode="json"))


async def wait(api, principal, run_id, runtime):
    async with asyncio.timeout(150):
        while True:
            result = await runtime.status(RunRequest(principal=principal, agent_run_id=run_id))
            if result.status in {"COMPLETED", "FAILED", "CANCELLED", "WAITING_FOR_USER"}:
                return result
            await asyncio.sleep(0.2)


async def reflection(api, db, principal, sample):
    repository = api.product.knowledge.capability.service.repository
    generation = await repository.generation(principal)
    ref = "phase8-reflection:" + uuid4().hex
    evidence = PostgresLearningEvidence(db)
    await evidence.append(
        principal,
        ref=ref,
        sanitized_excerpt=sample["journey"]["reflection"],
        source_ref=ref,
        source_occurred_at=datetime.now(UTC),
        expected_generation=generation,
    )
    request = StartRequest(
        principal=principal,
        agent_run_id=ref,
        idempotency_key="reflection",
        agent_definition="knowledge-learning-v0.1",
        versions=semantic_learning_versions("openai", MODEL),
        limits=ResourceLimits(max_model_calls=1, max_attempts=1, max_cost_usd=0.05),
        input={
            "mode": "REFLECTIVE",
            "event_ref": ref,
            "evidence_refs": [ref],
            "expected_generation": generation,
            "cursor_ref": ref,
            "reflection_checkpoint_ref": await evidence.checkpoint(principal),
        },
    )
    await api.learning.runtime.start(request)
    result = await wait(api, principal, ref, api.learning.runtime)
    record = await api.learning.runtime.repository.get(principal, ref)
    return {"status": result.model_dump(mode="json"), "outcome": record.working_state}


class LocalSurface:
    """Synthetic auth and static serving around the unchanged actual RuntimeAPI."""

    def __init__(self, api, db, principal, sample, evidence, output):
        self.api, self.db, self.principal = api, db, principal
        self.sample, self.evidence, self.output = sample, evidence, output

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.api(scope, receive, send)
        path = scope["path"]
        if path.startswith("/api/") or path == "/healthz":
            return await self.api(scope, receive, send)
        body, status, content_type = {}, 200, b"application/json"
        headers = dict(scope.get("headers", []))
        authenticated = (
            headers.get(b"authorization") == ("Bearer " + self.principal.user_id).encode()
        )
        user = {"emailId": EMAIL, "status": "ACTIVE", "roles": ["USER"]}
        if path == "/auth/otp/request":
            value = await self.api.product.body(receive)
            status = 200 if value.get("emailId") == EMAIL else 401
        elif path == "/auth/otp/verify":
            value = await self.api.product.body(receive)
            if value.get("emailId") == EMAIL and value.get("otp") == "888888":
                body = {"accessToken": self.principal.user_id, "user": user}
            else:
                status = 401
        elif path == "/me":
            body, status = {"user": user}, 200 if authenticated else 401
        elif path == "/auth/logout":
            status = 200 if authenticated else 401
        elif path == "/acceptance/reflection" and scope["method"] == "POST":
            if not authenticated:
                status = 401
            elif "reflection" in self.evidence:
                body = self.evidence["reflection"]  # Never repeat paid work.
            else:
                # Persist admission before awaiting, so a failed run cannot silently repeat.
                self.evidence["reflection"] = {"status": "STARTED"}
                save(self.output / "journey.json", self.evidence)
                body = await reflection(self.api, self.db, self.principal, self.sample)
                self.evidence["reflection"] = body
                save(self.output / "journey.json", self.evidence)
        elif scope["method"] == "GET" and not path.startswith(("/auth", "/acceptance")):
            root = Path("pib-app/dist").resolve()
            asset = (root / path.lstrip("/")).resolve()
            if not asset.is_relative_to(root):
                status = 404
            else:
                if not asset.is_file():
                    asset = root / "index.html"
                body = asset.read_bytes()
                content_type = (mimetypes.guess_type(str(asset))[0] or "text/plain").encode()
        else:
            status = 404
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", content_type), (b"cache-control", b"no-store")],
            }
        )
        await send({"type": "http.response.body", "body": data})


async def inspect_copies(db, principal):
    """Counts, never unredacted user content; physical backup/WAL purge unproven."""
    counts = {}
    async with db.transaction() as cx:
        for table in (
            "user_knowledge_narratives",
            "user_knowledge_history",
            "user_knowledge_batches",
            "learning_evidence_admission",
            "reflection_checkpoints",
            "runs",
            "learning_evidence",
            "operations",
            "conversation_learning_dispatches",
            "evidence",
            "canonical_versions",
            "audit",
            "tracking",
            "intent_presentations",
        ):
            exists = await (
                await cx.execute("SELECT to_regclass(%s) AS name", ("pii." + table,))
            ).fetchone()
            if not exists["name"]:
                counts[table] = "TABLE_ABSENT"
                continue
            # Whole-row search works across existing table-specific owner columns;
            # parameters remain bound, and output contains only aggregate counts.
            row = await (
                await cx.execute(
                    f"SELECT count(*) AS count FROM pii.{table} t WHERE "
                    "position(%s in row_to_json(t)::text)>0 "
                    "OR position(%s in row_to_json(t)::text)>0 "
                    "OR EXISTS(SELECT 1 FROM pii.runs r WHERE r.owner_scope=%s "
                    "AND position(r.run_id in row_to_json(t)::text)>0)",
                    (owner_scope(principal), principal.user_id, owner_scope(principal)),
                )
            ).fetchone()
            counts[table] = row["count"]
    return counts


async def pair(api, model, principal, case, task_ref, personalized):
    events = Events()
    value = IntentFormationInput(
        principal=principal,
        agent_run_id=case["id"] + (":personalized" if personalized else ":neutral"),
        conversation_id="phase8-pair:" + uuid4().hex,
        latest_user_input=UserInput(
            kind="NATURAL_LANGUAGE",
            evidence_ref="turn:current",
            original_expression=case["expression"],
        ),
        policy=FormationPolicy(),
        versions=deployed_versions("openai", MODEL),
    )
    agent = IntentFormationAgent(
        model=model,
        memory=EmptyMemory(),
        telemetry=events,
        personalization=AuthorizedPersonalization(api.product.knowledge.capability)
        if personalized
        else None,
        personalization_task_ref=task_ref if personalized else None,
    )
    result = await agent.step(value)
    return {"agent_step": result.model_dump(mode="json"), "events": events.events}


async def execute(args):
    approval(args)
    # Windows localhost forwarding may expose HTTP but not WSL's gRPC listener.
    # Fail before creating an allowance or blocking in synchronous worker startup.
    with socket.create_connection((args.dapr_host, int(args.dapr_port)), timeout=5):
        pass
    # No resume/repeat: a failed paid stage is preserved for explicit review.
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "ledger.json"
    with path.open("x", encoding="utf-8") as claim:
        claim.write("{}\n")
    sample_bytes = SAMPLE.read_bytes()
    sample = json.loads(sample_bytes)
    ledger = {
        "phase": 8,
        "approval_ref": args.approval_ref,
        "approved_usd": str(args.approved_usd),
        "max_calls": args.approved_calls,
        "model": MODEL,
        "current_stage": "local-journey",
        "calls": [],
        "sample_sha256": hashlib.sha256(sample_bytes).hexdigest(),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source_sha256": {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path("src").rglob("*.py")) + sorted(Path("src").rglob("*.txt"))
        },
        "pricing_source": "https://developers.openai.com/api/docs/models/gpt-4.1-mini",
        "grader_calls": 0,
        "human_review": "PENDING",
    }
    save(path, ledger)
    (args.output / "sample.json").write_bytes(sample_bytes)
    db = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
    async with db.transaction() as cx:
        name = await (await cx.execute("SELECT current_database() AS name")).fetchone()
        if not name["name"].endswith("_tests"):
            raise ValueError("Use an isolated disposable *_tests database")
    await db.migrate_all(Path("migrations"))
    async with db.transaction() as cx:
        previous = await (await cx.execute("SELECT count(*) AS count FROM pii.tracking")).fetchone()
        if previous["count"]:
            raise ValueError("Use a fresh acceptance database; prior presentations must not spend")
        await cx.execute(
            "INSERT INTO pii.knowledge_restore_gate VALUES(true,%s) "
            "ON CONFLICT(singleton) DO UPDATE SET epoch=EXCLUDED.epoch",
            (EPOCH,),
        )
    principal = Principal(user_id="synthetic-phase8:" + uuid4().hex)
    policy = SyntheticPolicy(principal, sample)
    model = BudgetedModel(None, ledger, path)
    api = compose_product_pilot(
        database=db,
        model=model,
        authentication=policy,
        authorization=policy,
        privacy=policy,
        sanitizer=policy,
        restore_fence=PostgresRestoreFence(db, EPOCH),
        telemetry=PostgresTelemetry(db.dsn),
        provider_name="openai",
        model_name=MODEL,
        input_token_price_usd=float(INPUT_PRICE),
        output_token_price_usd=float(OUTPUT_PRICE),
        learning_limits=ResourceLimits(max_model_calls=1, max_attempts=1, max_cost_usd=0.05),
        dapr_host=args.dapr_host,
        dapr_port=args.dapr_port,
    )
    evidence = {"principal": principal.model_dump(), "synthetic": True}
    surface = LocalSurface(api, db, principal, sample, evidence, args.output)
    server = uvicorn.Server(
        uvicorn.Config(
            surface,
            host="127.0.0.1",
            port=args.port,
            log_level="warning",
            access_log=False,
        )
    )
    serving = asyncio.create_task(server.serve())
    try:
        async with asyncio.timeout(30):
            while not server.started:
                if serving.done():
                    await serving
                    raise RuntimeError("Local server exited before startup")
                await asyncio.sleep(0.1)
        # psycopg requires SelectorEventLoop on Windows; that loop cannot spawn
        # asyncio subprocesses. A thread keeps HTTP/worker reconciliation running.
        browser = await asyncio.to_thread(
            subprocess.run,
            [args.node, "scripts/phase8_browser_demo.mjs", str(args.port), str(args.output)],
            check=False,
            timeout=900,
        )
        if browser.returncode != 0:
            raise RuntimeError("Browser journey failed; preserve outputs, no automatic rerun")
        browser_evidence = json.loads((args.output / "browser.json").read_text())
        evidence["browser"] = browser_evidence
        repo = api.product.knowledge.capability.service.repository
        task = await api.product.service.owned(principal, browser_evidence["personalized_task"])
        canonical = await PostgresCanonicalIntentRepository(db).get_version(
            principal,
            str(task.start.input["conversation_id"]),
            1,
        )
        evidence["personalized_canonical"] = canonical.model_dump(mode="json")
        # The browser has already exercised opt-outs, individual delete and clear.
        evidence["copies_after_clear"] = await inspect_copies(db, principal)
        evidence["restore_gate"] = {
            "matching_epoch": await PostgresRestoreFence(db, EPOCH).verify(),
            "wrong_epoch": await PostgresRestoreFence(db, "old-epoch").verify(),
        }
        save(args.output / "journey.json", evidence)
        ledger["current_stage"] = "paired-acceptance"
        for case in sample["pairs"]:
            outputs = {"case": case}
            try:
                outputs["neutral"] = await pair(api, model, principal, case, task.id, False)
                if case["id"].startswith("DEV"):
                    # Same expression, actual earlier canonical with learned knowledge.
                    outputs["personalized"] = evidence["personalized_canonical"]
                    if browser_evidence.get("personalized_confirmation"):
                        outputs["comparison_limit"] = (
                            "Canonical includes additional user confirmation"
                        )
                        outputs["personalized_initial_view"] = browser_evidence[
                            "personalized_initial_view"
                        ]
                else:
                    # Explicitly reviewed synthetic knowledge for the independent pair;
                    # this is fixture context, not evidence of automatic learning.
                    await repo.set_controls(principal, learning=True, personalization=True)
                    await repo.commit(
                        principal,
                        narrative_id="paired-fixture",
                        prose=case["knowledge"],
                        expected_version=None,
                        idempotency_key="pair",
                    )
                    outputs["personalized"] = await pair(api, model, principal, case, task.id, True)
                    await repo.clear_all(principal)
            except PortError as error:
                outputs["error"] = error.error.model_dump(mode="json")
            save(args.output / (case["id"] + ".json"), outputs)
        ledger["current_stage"] = "fresh-learning"
        for case in sample["learning"]:
            refs = tuple(case["id"] + ":" + str(i) for i in range(len(case["excerpts"])))
            signal = LearningSignal(
                event_ref=case["id"],
                evidence_refs=refs,
                mode=case["mode"],
                expected_generation=0,
                sanitized_excerpts=tuple(case["excerpts"]),
                current_narratives=tuple(
                    Narrative(**{**n, "evidence_refs": tuple(n["evidence_refs"])})
                    for n in case["initial"]
                ),
                evidence_context=tuple(
                    EvidenceContext(ref, datetime.now(UTC).isoformat()) for ref in refs
                )
                if case["mode"] == "REFLECTIVE"
                else (),
                reflection_as_of=datetime.now(UTC).isoformat()
                if case["mode"] == "REFLECTIVE"
                else None,
            )
            observation = {"case": case}
            try:
                proposals = await KnowledgeLearningAgent(model).evaluate(principal, signal)
                observation["proposals"] = [asdict(p) for p in proposals]
            except PortError as error:
                observation["error"] = error.error.model_dump(mode="json")
            save(args.output / (case["id"] + ".json"), observation)
        ledger["status"] = "OBSERVATIONS_COMPLETE_PENDING_REVIEW"
    except BaseException as error:
        ledger["status"] = "FAILED"
        ledger["failure_type"] = type(error).__name__
        raise
    finally:
        server.should_exit = True
        await serving
        save(args.output / "journey.json", evidence)
        save(path, ledger)
        print(
            json.dumps(
                {
                    "status": ledger["status"],
                    "calls": len(ledger["calls"]),
                    "accounted_usd": str(
                        sum((Decimal(c["accounted_usd"]) for c in ledger["calls"]), Decimal(0))
                    ),
                }
            )
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-usd", type=Decimal, required=True)
    parser.add_argument("--approved-calls", type=int, required=True)
    parser.add_argument("--approval-ref", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8138)
    parser.add_argument("--node", default="node")
    parser.add_argument("--dapr-host", default="127.0.0.1")
    parser.add_argument("--dapr-port", default="50001")
    args = parser.parse_args()
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(execute(args))


if __name__ == "__main__":
    main()
