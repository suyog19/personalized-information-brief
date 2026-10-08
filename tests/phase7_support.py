"""Fixed-output DEV infrastructure fixtures; never semantic-quality evidence."""

from pib.application.user_knowledge_learning import NarrativeProposal
from pib.bootstrap.product_pilot import compose_product_pilot
from pib.identity.models import AuthorizationDecision, Principal
from pib.memory.knowledge_changes import NarrativeRef
from pib.runtime.models import ResourceLimits
from tests.runtime.support import TestModel


class Authority:
    async def authenticate(self, token):
        return Principal(user_id="runtime-test:" + token)

    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.principal.user_id.startswith("runtime-test:"),
            policy_version="test",
            reason_code="FIXTURE",
        )


class Privacy:
    async def permit_narrative(self, principal, prose):
        return True

    async def sanitize(self, principal, evidence):
        return evidence.original_expression


class Fence:
    ready = True

    async def verify(self):
        return self.ready


class Learner:
    def __init__(self, database=None):
        self.database = database
        self.calls = 0
        self.before_response = None

    async def evaluate(self, principal, signal):
        self.calls += 1
        if self.database:
            async with self.database.transaction() as cx:
                await cx.execute(
                    "CREATE TABLE IF NOT EXISTS pii.test_phase7_learning_calls "
                    "(event_ref text, mode text)"
                )
                await cx.execute(
                    "INSERT INTO pii.test_phase7_learning_calls VALUES (%s,%s)",
                    (signal.event_ref, signal.mode),
                )
        if self.before_response:
            await self.before_response(principal)
        if signal.mode == "CORRECTION":
            n = signal.current_narratives[0]
            return (
                NarrativeProposal(
                    n.id,
                    "Prefers detailed explanations.",
                    n.version,
                    fidelity_accepted=True,
                    operation="REFINE",
                    affected=(NarrativeRef(n.id, n.version),),
                ),
            )
        return (
            NarrativeProposal(
                "synthetic-style",
                "Prefers concise explanations.",
                None,
                fidelity_accepted=True,
                evidence_refs=signal.evidence_refs,
            ),
        )


def pilot(database, telemetry, *, learner=None, fence=None):
    return compose_product_pilot(
        database=database,
        model=TestModel(database),
        authentication=Authority(),
        authorization=Authority(),
        privacy=Privacy(),
        sanitizer=Privacy(),
        restore_fence=fence or Fence(),
        telemetry=telemetry,
        provider_name="test",
        model_name="test",
        input_token_price_usd=0.0000004,
        output_token_price_usd=0.0000016,
        learning_limits=ResourceLimits(max_model_calls=1, max_cost_usd=0.1, max_output_tokens=2500),
        semantics=learner or Learner(database),
    )


async def complete(api, run_id):
    for _ in range(12):
        result = await api.application.runtime.advance(run_id)
        if result["status"] in {"COMPLETED", "FAILED", "CANCELLED", "WAITING_FOR_USER"}:
            return result["status"]
    raise AssertionError("Runtime did not reach terminal/wait state")
