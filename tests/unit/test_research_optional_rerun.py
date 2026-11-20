"""Offline regressions for explicitly retesting a corrected research component."""

import pytest

from pib.application.models import ProductError
from pib.application.research_capabilities import research_capability_snapshot
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.identity.models import Principal
from tests.presentation_support import OWNER, run
from tests.unit.test_research_product_service import service_fixture


def snapshot(*, quote=False, isolation=False):
    return research_capability_snapshot(quote_source_span=quote, evidence_isolation=isolation)


async def failed_predecessor(*, old=None, code="RESEARCH_OUTPUT_INVALID"):
    service, record, _, _, sessions, orchestrator, authorization, rights = service_fixture()
    service.research_capabilities = snapshot() if old is None else old
    original = await service.start(OWNER, record.id, record.edit_token)
    sessions.runtime.snapshot.status = "FAILED"
    sessions.runtime.snapshot.error = ControlError(
        category=ErrorCategory.INVALID_OPERATION, code=code
    )
    return service, record, sessions, orchestrator, authorization, rights, original


@pytest.mark.parametrize(
    "new", [snapshot(quote=True), snapshot(isolation=True), snapshot(quote=True, isolation=True)]
)
def test_new_pinned_repair_allows_one_explicit_idempotent_retest(new):
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        prior = sessions.value
        service.research_capabilities = new
        assert (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"]
        assert len(orchestrator.calls) == 1
        first = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        second = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert first["run_id"] == second["run_id"] != original["run_id"]
        assert first["rerun_of"] == original["run_id"]
        assert len(orchestrator.calls) == 2
        assert sessions.launches[original["run_id"]] == prior
        assert prior.start.input["research_capabilities"] == snapshot()
        assert orchestrator.calls[-1].input["research_capabilities"] == new

    run(exercise())


@pytest.mark.parametrize(
    "defect",
    [
        "unchanged",
        "removed",
        "unsupported",
        "different_error",
        "unsettled",
        "reserved",
        "failed_receipt",
    ],
)
def test_unsafe_or_unimproved_retest_is_denied(defect):
    async def exercise():
        old = snapshot(quote=True) if defect == "removed" else snapshot()
        code = "TOKEN_LIMIT" if defect == "different_error" else "RESEARCH_OUTPUT_INVALID"
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor(
            old=old, code=code
        )
        service.research_capabilities = (
            snapshot() if defect in {"unchanged", "removed"} else snapshot(quote=True)
        )
        if defect == "unsupported":
            current = snapshot(quote=True)
            current["versions"]["research-quote-source-span"] = "v9.9"
            service.research_capabilities = current
        if defect == "unsettled":
            sessions.finance = sessions.finance.model_copy(
                update={"exact_settlement_complete": False}
            )
        if defect == "failed_receipt":
            sessions.finance = sessions.finance.model_copy(
                update={"all_operations_succeeded": False}
            )
        if defect == "reserved":
            sessions.runtime.snapshot.usage = sessions.runtime.snapshot.usage.model_copy(
                update={"reserved_cost_usd": 0.01}
            )
        assert not (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"]
        with pytest.raises(ProductError):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == sessions.admits == 1

    run(exercise())


@pytest.mark.parametrize("gate", ["owner", "token", "rights", "execute", "retention"])
def test_new_pin_does_not_bypass_owner_or_authorization(gate):
    async def exercise():
        (
            service,
            record,
            sessions,
            orchestrator,
            authorization,
            rights,
            original,
        ) = await failed_predecessor()
        service.research_capabilities = snapshot(quote=True)
        principal, token = OWNER, record.edit_token
        if gate == "owner":
            principal = Principal(user_id="other")
        elif gate == "token":
            token = "wrong-token"
        elif gate == "rights":
            rights.denied = True
        elif gate == "execute":
            authorization.denied.add("pii.research.execute")
        else:
            sessions.live = False
        with pytest.raises((ProductError, PortError)):
            await service.start(principal, record.id, token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == sessions.admits == 1

    run(exercise())


@pytest.mark.parametrize("key", ["research-quote-source-span", "research-evidence-isolation"])
def test_future_historical_pin_does_not_authorize_downgrade(key):
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        predecessor = sessions.launches[original["run_id"]]
        historical = snapshot()
        historical["versions"][key] = "v0.2"
        start = predecessor.start.model_copy(
            update={"input": {**predecessor.start.input, "research_capabilities": historical}}
        )
        sessions.launches[original["run_id"]] = predecessor.model_copy(update={"start": start})
        service.research_capabilities = snapshot(quote=True, isolation=True)
        assert not (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"]
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == sessions.admits == 1

    run(exercise())


def test_existing_legacy_successor_blocks_new_pin_identity():
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        service.versions = service.versions.model_copy(update={"prompt": "improved-prompt"})
        legacy = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        service.research_capabilities = snapshot(quote=True)
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == sessions.admits == 2
        assert sessions.launches[legacy["run_id"]].start.input["rerun_of"] == original["run_id"]

    run(exercise())


def test_matching_legacy_successor_is_reused_without_new_dispatch():
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        service.versions = service.versions.model_copy(update={"prompt": "improved-prompt"})
        service.research_capabilities = snapshot(quote=True)
        legacy = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        repeated = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert repeated["run_id"] == legacy["run_id"]
        assert len(orchestrator.calls) == sessions.admits == 2

    run(exercise())


def test_completed_predecessor_preserves_identity_and_rejects_changed_snapshot():
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        sessions.runtime.snapshot.status = "COMPLETED"
        sessions.runtime.snapshot.error = None
        first = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        repeated = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert repeated["run_id"] == first["run_id"]
        service.research_capabilities = snapshot(quote=True, isolation=True)
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == sessions.admits == 2

    run(exercise())


def test_staged_recovery_rollout_cannot_dispatch_second_successor():
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        # An independent prompt change makes even the unpinned configuration
        # eligible, exercising the same-identity snapshot conflict fence.
        service.versions = service.versions.model_copy(update={"prompt": "improved-prompt"})
        service.research_capabilities = snapshot(quote=True)
        first = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        for later in (snapshot(quote=True, isolation=True), snapshot()):
            service.research_capabilities = later
            with pytest.raises(ProductError, match="CONFLICT"):
                await service.start(
                    OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
                )
            assert len(orchestrator.calls) == sessions.admits == 2
        assert sessions.launches[first["run_id"]].start.input["research_capabilities"] == snapshot(
            quote=True
        )

    run(exercise())


def test_lost_ack_same_pin_recovers_existing_successor():
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        service.research_capabilities = snapshot(quote=True)
        orchestrator.lose_ack = True
        with pytest.raises(PortError, match="lost-start-ack"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        saved = orchestrator.calls[-1]
        result = await service.start(
            OWNER, record.id, record.edit_token, rerun_of=original["run_id"]
        )
        assert result["run_id"] == saved.input["run_ref"]
        assert len(orchestrator.calls) == sessions.admits == 2

    run(exercise())


def test_concurrent_different_pin_admission_is_rejected_before_dispatch():
    async def exercise():
        service, record, sessions, orchestrator, _, _, original = await failed_predecessor()
        service.research_capabilities = snapshot(quote=True)

        async def competing_admission(principal, requested):
            # Simulate a winner committed after lookup but before admission.
            competing_start = requested.start.model_copy(
                update={
                    "input": {
                        **requested.start.input,
                        "research_capabilities": snapshot(isolation=True),
                    }
                }
            )
            return requested.model_copy(update={"start": competing_start})

        sessions.admit = competing_admission
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == 1

    run(exercise())


@pytest.mark.parametrize("key", ["research-quote-source-span", "research-evidence-isolation"])
def test_legacy_envelope_future_pin_cannot_be_downgraded(key):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        service.versions = service.versions.model_copy(
            update={"capability_versions": {**service.versions.capability_versions, key: "v0.2"}}
        )
        service.research_capabilities = None
        original = await service.start(OWNER, record.id, record.edit_token)
        assert "research_capabilities" not in sessions.value.start.input
        sessions.runtime.snapshot.status = "FAILED"
        sessions.runtime.snapshot.error = ControlError(
            category=ErrorCategory.INVALID_OPERATION, code="RESEARCH_OUTPUT_INVALID"
        )
        service.research_capabilities = snapshot(
            quote=key == "research-quote-source-span",
            isolation=key == "research-evidence-isolation",
        )
        assert not (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"]
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == sessions.admits == 1

    run(exercise())


@pytest.mark.parametrize("key", ["research-quote-source-span", "research-evidence-isolation"])
def test_legacy_future_pin_with_other_new_capability_cannot_be_downgraded(key):
    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        service.versions = service.versions.model_copy(
            update={"capability_versions": {**service.versions.capability_versions, key: "v0.2"}}
        )
        service.research_capabilities = None
        original = await service.start(OWNER, record.id, record.edit_token)
        assert "research_capabilities" not in sessions.value.start.input
        sessions.runtime.snapshot.status = "FAILED"
        sessions.runtime.snapshot.error = ControlError(
            category=ErrorCategory.INVALID_OPERATION, code="RESEARCH_OUTPUT_INVALID"
        )
        service.research_capabilities = snapshot(quote=True, isolation=True)
        assert not (await service.read(OWNER, record.id, original["run_id"]))["rerun_eligible"]
        with pytest.raises(ProductError, match="CONFLICT"):
            await service.start(OWNER, record.id, record.edit_token, rerun_of=original["run_id"])
        assert len(orchestrator.calls) == sessions.admits == 1

    run(exercise())
