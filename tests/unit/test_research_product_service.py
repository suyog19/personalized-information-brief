"""Research product commands/read authorization; no paid or semantic-quality calls."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.application.models import ProductError
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.application.services.research import ResearchApplicationService
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.persistence.research_execution import (
    ResearchFinancialStatus,
    ResearchLaunch,
    ResearchTokenCapacity,
)
from pib.runtime.models import ResourceUsage
from pib.runtime.policy import fingerprint
from tests.integration.test_integrated_research_storage import program
from tests.presentation_support import OWNER, canonical, run
from tests.unit.test_research_review import proposal_fixture, review_fixture


class Tracking:
    def __init__(self, record):
        self.record = record

    async def get(self, principal, identity):
        return (
            self.record
            if principal == OWNER and self.record and identity == self.record.id
            else None
        )


class Canonical:
    def __init__(self):
        self.value = canonical()
        self.calls = []

    async def get_version(self, principal, conversation, version):
        self.calls.append((principal, conversation, version))
        return self.value


class Authorization:
    def __init__(self):
        self.denied = set()
        self.calls = []

    async def authorize(self, request):
        self.calls.append(request)
        return AuthorizationDecision(
            allowed=request.action not in self.denied,
            policy_version="fixture",
            reason_code="fixture",
        )


class Rights:
    def __init__(self):
        self.enabled = True
        self.denied = False
        self.calls = 0

    def ready(self):
        return self.enabled

    async def revalidate_evidence(self, principal, run_ref):
        self.calls += 1
        if self.denied:
            raise PortError(
                ControlError(
                    category=ErrorCategory.AUTHORIZATION_DENIED, code="fixture-rights-denied"
                )
            )


class Sessions:
    def __init__(self):
        self.approved = True
        self.value = None
        self.launches = {}
        self.runtimes = {}
        self.live = True
        self.execution_live = True
        self.admits = 0
        self.result = None
        self.sources = ()
        self.source_permits = ()
        self.finance = ResearchFinancialStatus(
            operation_count=1,
            unsettled_operation_count=0,
            unresolved_operation_count=0,
            actual_cost_usd=0.01,
            unresolved_cost_usd=0,
            all_operations_succeeded=True,
            exact_settlement_complete=True,
        )

    @property
    def runtime(self):
        return self.runtimes.get(self.value.admission.run_ref) if self.value else None

    @runtime.setter
    def runtime(self, value):
        self.runtimes[self.value.admission.run_ref] = value

    async def program_ready(self, policy):
        return self.approved

    async def admit(self, principal, value):
        self.admits += 1
        prior = self.launches.get(value.admission.run_ref)
        if prior is not None:
            assert prior == value
        self.value = value
        self.launches[value.admission.run_ref] = value
        return value

    async def latest(self, principal, identity, *, on_demand_only=False):
        if on_demand_only and self.value and self.value.start.input.get("execution_key"):
            return None
        return self.value

    async def launch(self, principal, run_ref):
        return self.launches.get(run_ref)

    async def runtime_record(self, principal, run_ref):
        return self.runtimes.get(run_ref)

    async def financial_status(self, principal, run_ref):
        return self.finance

    async def live_record(self, principal, run_ref):
        await self.retained_record(principal, run_ref)
        if not self.execution_live:
            raise PortError(
                ControlError(category=ErrorCategory.INVALID_OPERATION, code="paused-execution")
            )

    async def retained_record(self, principal, run_ref):
        if not self.live:
            raise PortError(
                ControlError(
                    category=ErrorCategory.AUTHORIZATION_DENIED, code="fixture-retention-revoked"
                )
            )

    async def completion(self, principal, run_ref):
        return self.result

    async def observations(self, principal, run_ref):
        return self.sources

    async def permits(self, principal, run_ref):
        return self.source_permits

    async def events(self, principal, run_ref):
        return ({"sequence": 1, "event_ref": "event:1", "summary": "Public decision"},)


class Orchestrator:
    def __init__(self, sessions):
        self.sessions = sessions
        self.calls = []
        self.lose_ack = False
        self.no_runtime_ack = False

    async def start_research(self, start):
        self.calls.append(start)
        if not self.no_runtime_ack:
            self.sessions.runtime = SimpleNamespace(
                working_state={},
                snapshot=SimpleNamespace(
                    status="RUNNING", usage=ResourceUsage(), error=None, dependency_wait=None
                ),
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
        if self.lose_ack:
            self.lose_ack = False
            raise PortError(ControlError(category=ErrorCategory.TIMEOUT, code="lost-start-ack"))


def service_fixture():
    versions = deployed_versions("fixture", "fixture")
    record = ApplicationOrchestrator(None, versions).create_record(OWNER, "Original need")
    intent = canonical()
    record = record.model_copy(
        update={
            "state": "saved",
            "canonical_ref": intent.canonical_ref,
            "canonical_version": intent.version,
        }
    )
    tracking, reader, sessions, authorization, rights = (
        Tracking(record),
        Canonical(),
        Sessions(),
        Authorization(),
        Rights(),
    )
    orchestrator = Orchestrator(sessions)
    service = ResearchApplicationService(
        tracking=tracking,
        canonical=reader,
        sessions=sessions,
        orchestrator=orchestrator,
        authorization=authorization,
        rights=rights,
        program=program(),
        versions=versions,
    )
    return service, record, tracking, reader, sessions, orchestrator, authorization, rights


def test_new_research_uses_selected_model_and_replay_keeps_original_versions():
    async def exercise():
        service, record, _, _, sessions, orchestrator, *_ = service_fixture()
        original = service.program.model_dump(mode="json")
        selected = "gpt-6-sol"

        async def current_versions():
            return service.versions.model_copy(
                update={"model_provider": "openai", "model": selected}
            )

        service.version_resolver = current_versions
        first = await service.start(OWNER, record.id, record.edit_token)
        saved = sessions.value
        assert first["versions"]["model"] == "gpt-6-sol"

        selected = "gpt-6.2-sol"
        replay = await service.start(OWNER, record.id, record.edit_token)
        assert replay["run_id"] == first["run_id"]
        assert replay["versions"] == first["versions"]
        assert len(orchestrator.calls) == 1

        sessions.runtime.snapshot.status = "COMPLETED"
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(
                OWNER,
                record.id,
                record.edit_token,
                rerun_of=first["run_id"],
                expected_versions_fingerprint=fingerprint(first["versions"]),
            )
        assert sessions.admits == 1
        second = await service.start(OWNER, record.id, record.edit_token, rerun_of=first["run_id"])
        assert second["run_id"] != first["run_id"]
        assert second["versions"]["model"] == "gpt-6.2-sol"
        assert orchestrator.calls[-1].versions.model == "gpt-6.2-sol"
        assert sessions.value.program.model_dump(mode="json") == original
        assert sessions.launches[first["run_id"]] == saved

    run(exercise())


@pytest.mark.parametrize("token_limit", [500_000, 2_000_000])
def test_token_capacity_changes_only_future_run_tokens_and_retains_authority(token_limit):
    async def exercise():
        service, record, tracking, reader, sessions, orchestrator, authorization, rights = (
            service_fixture()
        )
        original = service.program.model_dump(mode="json")
        capacity = ResearchTokenCapacity(
            program_ref=service.program.program_ref,
            program_fingerprint=fingerprint(original),
            approval_ref="fixture-owner-token-amendment",
            expires_at=service.program.expires_at,
            max_total_tokens=token_limit,
        )
        amended = ResearchApplicationService(
            tracking=tracking,
            canonical=reader,
            sessions=sessions,
            orchestrator=orchestrator,
            authorization=authorization,
            rights=rights,
            program=service.program,
            versions=service.versions,
            token_capacity=capacity,
        )
        await amended.start(OWNER, record.id, record.edit_token)
        launch = sessions.value
        assert launch.start.limits.max_total_tokens == token_limit
        assert launch.start.limits.model_dump(exclude={"max_total_tokens"}) == (
            service.program.limits.model_dump(exclude={"max_total_tokens"})
        )
        assert launch.program.model_dump(mode="json") == original
        assert launch.start.versions == service.versions
        assert launch.start.input["research_token_capacity"] == capacity.model_dump(mode="json")
        assert ResearchLaunch.model_validate_json(launch.model_dump_json()) == launch
        tampered = launch.model_dump(mode="json")
        tampered["start"]["limits"]["max_cost_usd"] += 1
        with pytest.raises(ValueError, match="exact token-capacity authority"):
            ResearchLaunch.model_validate(tampered)
        await amended.start(OWNER, record.id, record.edit_token)
        assert len(orchestrator.calls) == 1 and sessions.admits == 1

    run(exercise())


def test_token_amendment_does_not_revive_or_retest_failed_legacy_launch():
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        first = await service.start(OWNER, record.id, record.edit_token)
        retained = sessions.value.model_dump_json()
        sessions.runtime.snapshot.status = "FAILED"
        sessions.runtime.snapshot.error = ControlError(
            category=ErrorCategory.RESOURCE_LIMIT_REACHED, code="TOKEN_LIMIT"
        )
        service.token_capacity = ResearchTokenCapacity(
            program_ref=service.program.program_ref,
            program_fingerprint=fingerprint(service.program.model_dump(mode="json")),
            approval_ref="fixture-later-owner-token-amendment",
            expires_at=service.program.expires_at,
            max_total_tokens=2_000_000,
        )
        assert (await service.start(OWNER, record.id, record.edit_token))["run_id"] == first[
            "run_id"
        ]
        assert sessions.value.model_dump_json() == retained
        assert "token_capacity" not in sessions.value.model_dump(mode="json")
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=first["run_id"])
        assert len(orchestrator.calls) == 1

    run(exercise())


@pytest.mark.parametrize("defect", ["program", "fingerprint", "expiry", "no-increase", "money"])
def test_token_amendment_cannot_expand_other_programme_authority(defect):
    approved = program()
    value = {
        "program_ref": approved.program_ref,
        "program_fingerprint": fingerprint(approved.model_dump(mode="json")),
        "approval_ref": "fixture-owner-capacity",
        "expires_at": approved.expires_at,
        "max_total_tokens": 2_000_000,
    }
    if defect == "program":
        value["program_ref"] = "different-program"
    elif defect == "fingerprint":
        value["program_fingerprint"] = "f" * 64
    elif defect == "expiry":
        value["expires_at"] += timedelta(seconds=1)
    elif defect == "no-increase":
        value["max_total_tokens"] = approved.limits.max_total_tokens
    else:
        value["max_cost_usd"] = 100
    with pytest.raises(ValueError):
        ResearchTokenCapacity.model_validate(value).limits_for(approved)


@pytest.mark.parametrize(
    "defect", ["untrusted", "expired", "money", "unamended", "malformed", "orphan-pin"]
)
def test_postgres_token_capacity_ingress_denies_before_any_database_access(defect):
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        await service.start(OWNER, record.id, record.edit_token)
        capacity = ResearchTokenCapacity(
            program_ref=service.program.program_ref,
            program_fingerprint=fingerprint(service.program.model_dump(mode="json")),
            approval_ref="fixture-owner-token-capacity",
            expires_at=datetime.now(UTC) - timedelta(seconds=1)
            if defect == "expired"
            else service.program.expires_at,
            max_total_tokens=2_000_000,
        )
        payload = sessions.value.model_dump(mode="json")
        payload["start"]["input"].update(
            research_token_capacity=capacity.model_dump(mode="json"),
            research_token_capacity_fingerprint=fingerprint(capacity.model_dump(mode="json")),
        )
        payload["start"]["limits"] = capacity.limits_for(service.program).model_dump()
        launch = ResearchLaunch.model_validate(payload)
        if defect == "money":
            launch = launch.model_copy(
                update={
                    "start": launch.start.model_copy(
                        update={
                            "limits": launch.start.limits.model_copy(update={"max_cost_usd": 99})
                        }
                    )
                }
            )
        elif defect == "unamended":
            launch = launch.model_copy(
                update={
                    "start": launch.start.model_copy(
                        update={
                            "input": {
                                key: value
                                for key, value in launch.start.input.items()
                                if key
                                not in {
                                    "research_token_capacity",
                                    "research_token_capacity_fingerprint",
                                }
                            }
                        }
                    )
                }
            )
        elif defect in {"malformed", "orphan-pin"}:
            changed = dict(launch.start.input)
            if defect == "malformed":
                changed["research_token_capacity"] = []
            else:
                del changed["research_token_capacity"]
            launch = launch.model_copy(
                update={"start": launch.start.model_copy(update={"input": changed})}
            )
        # None is a database sentinel: any access would fail this test.
        store = PostgresResearchSessions(
            None, token_capacity=None if defect == "untrusted" else capacity
        )
        with pytest.raises(PortError, match="RESEARCH_(TOKEN_CAPACITY|LIMITS)_"):
            await store.admit(OWNER, launch)

    run(exercise())


def test_duplicate_start_and_reload_bind_exact_identity_no_second_dispatch():
    async def exercise():
        service, record, _, reader, sessions, orchestrator, _, _ = service_fixture()
        first = await service.start(OWNER, record.id, record.edit_token)
        second = await service.start(OWNER, record.id, record.edit_token)
        assert first["run_id"] == second["run_id"]
        assert len(orchestrator.calls) == 1
        assert sessions.admits == 1
        assert len(reader.calls) == 1
        assert orchestrator.calls[0].input["canonical_ref"] == record.canonical_ref
        assert orchestrator.calls[0].input["canonical_version"] == record.canonical_version
        assert (await service.current(OWNER, record.id))["run"]["run_id"] == first["run_id"]

    run(exercise())


@pytest.mark.parametrize("runtime_committed", [True, False])
def test_lost_start_acknowledgement_replays_only_same_immutable_command(runtime_committed):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        orchestrator.lose_ack = True
        orchestrator.no_runtime_ack = not runtime_committed
        with pytest.raises(PortError, match="lost-start-ack"):
            await service.start(OWNER, record.id, record.edit_token)
        original = orchestrator.calls[0]
        await service.start(OWNER, record.id, record.edit_token)
        assert sessions.admits == 1
        assert len(orchestrator.calls) == (1 if runtime_committed else 2)
        assert all(command == original for command in orchestrator.calls)

    run(exercise())


@pytest.mark.parametrize(
    "gate", ["owner", "tenant", "etag", "context", "execute", "program", "rights"]
)
def test_failed_admission_never_dispatches_or_admits(gate):
    async def exercise():
        service, record, _, _, sessions, orchestrator, authorization, rights = service_fixture()
        principal, token = OWNER, record.edit_token
        if gate == "owner":
            principal = Principal(user_id="other")
        elif gate == "tenant":
            principal = OWNER.model_copy(update={"tenant_id": "other"})
        elif gate == "etag":
            token = "stale"
        elif gate in {"context", "execute"}:
            authorization.denied.add(
                "pii.context.read" if gate == "context" else "pii.research.execute"
            )
        elif gate == "program":
            sessions.approved = False
        else:
            rights.enabled = False
        with pytest.raises(ProductError):
            await service.start(principal, record.id, token)
        assert not orchestrator.calls
        assert sessions.admits == 0

    run(exercise())


@pytest.mark.parametrize("gate", ["retention", "source_rights"])
def test_revoked_lost_ack_replay_cannot_dispatch(gate):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, rights = service_fixture()
        orchestrator.no_runtime_ack = True
        await service.start(OWNER, record.id, record.edit_token)
        if gate == "retention":
            sessions.live = False
        else:
            rights.denied = True
        with pytest.raises(PortError):
            await service.start(OWNER, record.id, record.edit_token)
        assert len(orchestrator.calls) == 1

    run(exercise())


def test_ordinary_projection_omits_passages_evaluation_and_diagnostic_events():
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        await service.start(OWNER, record.id, record.edit_token)
        intent, proposal, observations = proposal_fixture()
        review = review_fixture(intent, proposal, observations)
        sessions.sources = observations
        from pib.persistence.research_execution import SourcePermit

        sessions.source_permits = tuple(
            SourcePermit(
                observation_ref=o.observation_ref,
                rights_ref=o.source_origin_ref or "fixture",
                expires_at=sessions.value.program.expires_at,
                display_excerpt=True,
                offset=0,
                source_type="text",
                truncated=False,
            )
            for o in observations
        )
        sessions.result = SimpleNamespace(proposal=proposal, review=review, disposition="SUPPORTED")
        run_ref = sessions.value.admission.run_ref
        ordinary = await service.read(OWNER, record.id, run_ref)
        assert "excerpt" not in ordinary["observations"][0]
        assert ordinary["evaluation"] is None and ordinary["events"] == []
        assert ordinary["briefing"] and ordinary["publication"]["eligible"]
        diagnostic = await service.read(OWNER, record.id, run_ref, diagnostics=True)
        assert diagnostic["observations"][0]["excerpt"]
        assert diagnostic["evaluation"]["verdict"] == "ACCEPT"
        assert diagnostic["events"]

    run(exercise())


def test_rights_or_iam_revocation_removes_result_payload():
    async def exercise():
        service, record, _, _, sessions, _, authorization, rights = service_fixture()
        view = await service.start(OWNER, record.id, record.edit_token)
        rights.denied = True
        denied = await service.read(OWNER, record.id, view["run_id"], diagnostics=True)
        assert denied["status"] == "REVOKED"
        assert denied["observations"] == [] and denied["evaluation"] is None
        rights.denied = False
        authorization.denied.add("pii.context.read")
        with pytest.raises(ProductError):
            await service.read(OWNER, record.id, view["run_id"])

    run(exercise())


def test_retained_evaluation_read_needs_context_permission_but_cannot_execute():
    async def exercise():
        service, record, _, _, sessions, orchestrator, authorization, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        intent, proposal, observations = proposal_fixture()
        sessions.sources = observations
        sessions.result = SimpleNamespace(
            proposal=proposal,
            review=review_fixture(intent, proposal, observations),
            disposition="SUPPORTED",
        )
        sessions.runtime.snapshot.status = "COMPLETED"
        sessions.execution_live = False
        authorization.denied.add("pii.research.execute")
        before = (sessions.admits, len(orchestrator.calls))
        view = await service.read(OWNER, record.id, original["run_id"], diagnostics=True)
        assert view["status"] == "COMPLETED"
        assert view["evaluation"]["verdict"] == "ACCEPT" and view["observations"]
        assert not view["rerun_eligible"]
        with pytest.raises(ProductError):
            await service.start(OWNER, record.id, record.edit_token)
        assert (sessions.admits, len(orchestrator.calls)) == before

    run(exercise())


def test_current_owned_no_run_is_truthful_not_evaluated():
    service, record, _, _, _, _, _, _ = service_fixture()
    assert run(service.current(OWNER, record.id)) == {"available": True, "run": None}


def test_withheld_proposal_is_diagnostic_only_and_never_looks_published():
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        await service.start(OWNER, record.id, record.edit_token)
        intent, proposal, observations = proposal_fixture()
        review = review_fixture(
            intent,
            proposal,
            observations,
            issues=[
                {
                    "severity": "MATERIAL",
                    "category": "support",
                    "summary": "Mandatory evidence absent",
                }
            ],
        )
        sessions.sources = observations
        sessions.result = SimpleNamespace(proposal=proposal, review=review, disposition="WITHHELD")
        run_ref = sessions.value.admission.run_ref
        ordinary = await service.read(OWNER, record.id, run_ref)
        assert ordinary["outcome"] is None and ordinary["briefing"] is None
        assert ordinary["publication"]["disposition"] == "WITHHELD"
        assert not ordinary["publication"]["eligible"]
        diagnostic = await service.read(OWNER, record.id, run_ref, diagnostics=True)
        assert diagnostic["outcome"] and diagnostic["briefing"]
        assert diagnostic["evaluation"]["issues"][0]["severity"] == "MATERIAL"
        assert not diagnostic["publication"]["eligible"]

    run(exercise())


def test_completed_linked_rerun_is_deterministic_and_default_post_reuses_successor():
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = "COMPLETED"
        successor = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert successor["run_id"] != original["run_id"]
        assert original["rerun_of"] is None
        assert successor["rerun_of"] == original["run_id"]
        assert len(orchestrator.calls) == 2
        repeated = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert repeated["run_id"] == successor["run_id"]
        assert len(orchestrator.calls) == 2
        current = await service.start(OWNER, record.id, record.edit_token)
        assert current["run_id"] == successor["run_id"]
        assert current["rerun_of"] == original["run_id"]
        assert len(orchestrator.calls) == 2
        assert orchestrator.calls[1].input["canonical_version"] == record.canonical_version
        assert orchestrator.calls[0].principal == orchestrator.calls[1].principal == OWNER

    run(exercise())


@pytest.mark.parametrize("code", ["RESEARCH_OUTPUT_INVALID", "PLATFORM_AUTHORIZATION_UNAVAILABLE"])
def test_explicit_settled_failed_retest_starts_new_identity_after_version_change(code):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        predecessor = sessions.value
        old_runtime = sessions.runtime
        old_runtime.snapshot.status = "FAILED"
        old_runtime.snapshot.error = ControlError(
            category=ErrorCategory.INVALID_OPERATION, code=code
        )
        assert not (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"]
        update = (
            {
                "capability_versions": {
                    **service.versions.capability_versions,
                    "platform-iam": "v0.2",
                }
            }
            if code == "PLATFORM_AUTHORIZATION_UNAVAILABLE"
            else {"prompt": "improved-research-vNext"}
        )
        service.versions = service.versions.model_copy(update=update)
        assert (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"]
        successor = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        repeated = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert successor["run_id"] == repeated["run_id"] != original["run_id"]
        assert successor["rerun_of"] == original["run_id"]
        assert len(orchestrator.calls) == 2
        assert sessions.launches[original["run_id"]] == predecessor
        assert sessions.runtimes[original["run_id"]] is old_runtime
        assert old_runtime.snapshot.status == "FAILED"
        assert old_runtime.snapshot.error.code == code
        assert orchestrator.calls[-1].versions == service.versions
        assert orchestrator.calls[-1].input["canonical_ref"] == record.canonical_ref

    run(exercise())


@pytest.mark.parametrize(
    "defect",
    [
        "unchanged_version",
        "failed_receipt",
        "unsettled",
        "unknown_charge",
        "schema",
        "provider",
        "timeout",
        "authorization_denied",
    ],
)
def test_failed_retest_denies_unsafe_or_unimproved_predecessors_without_start(defect):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = "FAILED"
        code = {
            "schema": "provider_schema_rejected",
            "provider": "provider_unavailable",
            "timeout": "model_timeout",
            "authorization_denied": "PLATFORM_AUTHORIZATION_DENIED",
        }.get(defect, "RESEARCH_OUTPUT_INVALID")
        sessions.runtime.snapshot.error = ControlError(
            category=ErrorCategory.INVALID_OPERATION, code=code
        )
        if defect != "unchanged_version":
            service.versions = service.versions.model_copy(
                update={"schema_version": "improved-research-vNext"}
            )
        if defect == "failed_receipt":
            sessions.finance = sessions.finance.model_copy(
                update={"all_operations_succeeded": False}
            )
        if defect in {"unsettled", "unknown_charge"}:
            sessions.finance = sessions.finance.model_copy(
                update={
                    "exact_settlement_complete": False,
                    "unsettled_operation_count": 1,
                    "unresolved_cost_usd": 0.105736 if defect == "unknown_charge" else 0,
                }
            )
        view = await service.read(OWNER, record.id, original["run_id"])
        assert view["rerun_eligible"] is False
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == 1
        assert sessions.admits == 1

    run(exercise())


def test_unknown_programme_exposure_is_visible_when_runtime_reservation_is_zero():
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = "FAILED"
        sessions.runtime.snapshot.error = ControlError(
            category=ErrorCategory.INVALID_OPERATION, code="provider_schema_rejected"
        )
        sessions.finance = sessions.finance.model_copy(
            update={
                "actual_cost_usd": 0,
                "unsettled_operation_count": 1,
                "unresolved_operation_count": 1,
                "unresolved_cost_usd": 0.105736,
                "exact_settlement_complete": False,
            }
        )
        view = await service.read(OWNER, record.id, original["run_id"])
        assert view["usage"]["reserved_cost_usd"] == 0
        assert view["usage"]["programme_unresolved_cost_usd"] == 0.105736
        assert view["usage"]["programme_unsettled_operation_count"] == 1
        assert view["rerun_eligible"] is False

    run(exercise())


@pytest.mark.parametrize(
    "status,reservation",
    [
        ("CREATED", 0),
        ("RUNNING", 0),
        ("FAILED", 0),
        ("CANCELLED", 0),
        ("COMPLETED", 0.1),
    ],
)
def test_linked_rerun_blocks_active_failed_cancelled_and_uncertain_charged_runs(
    status, reservation
):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = status
        sessions.runtime.snapshot.usage = ResourceUsage(reserved_cost_usd=reservation)
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == 1
        assert sessions.admits == 1

    run(exercise())


@pytest.mark.parametrize("defect", ["unknown_run", "different_item", "canonical_version", "token"])
def test_linked_rerun_cannot_select_arbitrary_or_stale_predecessor(defect):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = "COMPLETED"
        predecessor_ref = original["run_id"]
        predecessor = sessions.value
        if defect == "unknown_run":
            predecessor_ref = "arbitrary-browser-run"
        elif defect == "different_item":
            admission = predecessor.admission.model_copy(update={"tracking_ref": "other-item"})
            sessions.launches[predecessor_ref] = predecessor.model_copy(
                update={"admission": admission}
            )
        elif defect == "canonical_version":
            admission = predecessor.admission.model_copy(
                update={
                    "intent": predecessor.admission.intent.model_copy(
                        update={"canonical_version": 2}
                    ),
                }
            )
            sessions.launches[predecessor_ref] = predecessor.model_copy(
                update={"admission": admission}
            )
        else:
            admission = predecessor.admission.model_copy(update={"expected_edit_token": "stale"})
            sessions.launches[predecessor_ref] = predecessor.model_copy(
                update={"admission": admission}
            )
        with pytest.raises(ProductError):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=predecessor_ref)
        assert len(orchestrator.calls) == 1
        assert sessions.admits == 1

    run(exercise())


def test_linked_rerun_lost_ack_reuses_exact_successor_without_restarting_completed_predecessor():
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = "COMPLETED"
        orchestrator.lose_ack = True
        with pytest.raises(PortError, match="lost-start-ack"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        successor_command = orchestrator.calls[-1]
        result = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert result["run_id"] == successor_command.input["run_ref"]
        assert len(orchestrator.calls) == 2
        assert sessions.runtimes[original["run_id"]].snapshot.status == "COMPLETED"

    run(exercise())


def test_scheduled_admission_does_not_consume_the_on_demand_identity(tmp_path):
    async def exercise():
        service, record, _, _, _, orchestrator, _, _ = service_fixture()
        from unittest.mock import AsyncMock

        from pib.application.capabilities import CapabilitySettings

        service.capabilities = SimpleNamespace(
            current=AsyncMock(return_value=CapabilitySettings(enable_recurring_monitoring=True))
        )
        service.demo_source_root = tmp_path
        scheduled = await service.start(
            OWNER, record.id, record.edit_token, execution_key="occ_fixture"
        )
        availability = await service.current(OWNER, record.id)
        assert availability["run"]["run_id"] == scheduled["run_id"]
        assert availability["on_demand_run_id"] is None
        manual = await service.start(OWNER, record.id, record.edit_token)
        repeated = await service.start(OWNER, record.id, record.edit_token)
        assert (await service.current(OWNER, record.id))["on_demand_run_id"] == manual["run_id"]
        assert scheduled["run_id"] != manual["run_id"] == repeated["run_id"]
        assert scheduled["scheduled"] and not manual["scheduled"]
        assert len(orchestrator.calls) == 2

    run(exercise())


@pytest.mark.parametrize("key", ["attention-proposal-prompt", "attention-correction"])
@pytest.mark.parametrize("defect", [None, "unsettled", "unchanged", "unapproved", "irrelevant"])
def test_failed_attention_retest_needs_explicit_corrected_component_and_settlement(defect, key):
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        service.program = service.program.model_copy(
            update={
                "attention_approval_ref": "fixture",
                "brief_composition_approval_ref": "fixture",
            }
        )
        service.versions = service.versions.model_copy(
            update={
                "capability_versions": {
                    **service.versions.capability_versions,
                    "attention": "v0.1",
                    key: "v0.2",
                }
            }
        )
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = "FAILED"
        sessions.runtime.snapshot.error = ControlError(
            category=ErrorCategory.INVALID_OPERATION, code="RESEARCH_OUTPUT_INVALID"
        )
        if defect != "unchanged":
            service.versions = service.versions.model_copy(
                update={
                    "capability_versions": {
                        **service.versions.capability_versions,
                        ("irrelevant" if defect == "irrelevant" else key): "v0.3",
                    }
                }
            )
        if defect == "unsettled":
            sessions.finance = sessions.finance.model_copy(
                update={"exact_settlement_complete": False}
            )
        if defect == "unapproved":
            service.program = service.program.model_copy(update={"attention_approval_ref": None})
        assert (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"] == (
            defect is None
        )

    run(exercise())


@pytest.mark.parametrize(
    "defect", [None, "unchanged", "unsettled", "uncertain", "reserved", "different_error"]
)
@pytest.mark.parametrize(
    "key",
    [
        "discovery-metadata",
        "supporting-quote-whitespace",
        "research-review-audit-repair",
        "research-reference-repair",
    ],
)
def test_metadata_fix_only_enables_explicit_settled_failed_retest(defect, key):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        original = await service.start(OWNER, record.id, record.edit_token)
        sessions.runtime.snapshot.status = "FAILED"
        sessions.runtime.snapshot.error = ControlError(
            category=ErrorCategory.INVALID_OPERATION,
            code="TOKEN_LIMIT" if defect == "different_error" else "RESEARCH_OUTPUT_INVALID",
        )
        if defect != "unchanged":
            service.versions = service.versions.model_copy(
                update={
                    "capability_versions": {
                        **service.versions.capability_versions,
                        key: "v0.1",
                    }
                }
            )
        if defect == "unsettled":
            sessions.finance = sessions.finance.model_copy(
                update={"exact_settlement_complete": False}
            )
        if defect == "uncertain":
            sessions.finance = sessions.finance.model_copy(
                update={"all_operations_succeeded": False}
            )
        if defect == "reserved":
            sessions.runtime.snapshot.usage = sessions.runtime.snapshot.usage.model_copy(
                update={"reserved_cost_usd": 0.01}
            )
        assert (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"] == (
            defect is None
        )
        assert len(orchestrator.calls) == 1  # read never starts a run
        if defect is None:
            successor = await service.start(
                OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
            )
            repeated = await service.start(
                OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
            )
            assert successor["run_id"] == repeated["run_id"] != original["run_id"]
            assert len(orchestrator.calls) == 2

    run(exercise())


@pytest.mark.parametrize(
    "category", ["INDEPENDENT_REVIEW_VETO", "ATTENTION_CORRECTION_MODEL_CALL_HEADROOM"]
)
def test_reviewed_research_without_final_brief_has_authorized_stage_projection(category):
    async def exercise():
        service, record, _, _, sessions, _, _, rights = service_fixture()
        await service.start(OWNER, record.id, record.edit_token)
        intent, proposal, observations = proposal_fixture()
        sessions.sources = observations
        sessions.result = SimpleNamespace(
            proposal=proposal,
            review=review_fixture(intent, proposal, observations),
            disposition="SUPPORTED",
        )
        sessions.runtime.snapshot.status = "FAILED"

        async def events(principal, run_ref):
            return ({"kind": "attention.failed", "data": {"failure_category": category}},)

        sessions.events = events
        view = await service.read(OWNER, record.id, sessions.value.admission.run_ref)
        assert view["publication_stopped_at"] == "ATTENTION"
        assert "no final brief was published" in view["error"]
        assert "technical failure" not in view["error"]
        assert view["events"] == []  # No diagnostic payload is exposed by the product read.
        rights.denied = True
        revoked = await service.read(OWNER, record.id, sessions.value.admission.run_ref)
        assert revoked["status"] == "REVOKED"
        assert not revoked.get("publication_stopped_at")

    run(exercise())
