"""Pinned reviewed replay, prepared only by the existing empty-demo initializer."""

import os
from datetime import datetime
from pathlib import Path
from typing import Literal

from pib.application.source_policy import SourcePolicyService
from pib.identity.models import Principal
from pib.snapshots import SnapshotLibrary
from pib.tools.research import DiscoveryRightsGrant, SourceRightsGrant
from pib.tools.source_policy import GrantVersion, SourcePolicy, SourceRule

PILOT_RELEASE = "2adde6d08ad2a539b0d56570e4c60ac8a127e5fc740c19b692ac141a56b6bb88"
# The Docker application owns /app as WORKDIR; installed packages live elsewhere.
# Source execution follows the existing repository-root launcher convention.
BUNDLED_LIBRARY = Path("evals/capstone-demo")
T0_RELEASE = "5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4"
COMPLETE_T0_RELEASE = "f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9"
SnapshotChoice = Literal["pilot-v1", "t0-v1", "t0-v2"]
DEFAULT_SNAPSHOT_CHOICE: SnapshotChoice = "t0-v2"
APPROVED_RELEASES = {
    "pilot-v1": PILOT_RELEASE,
    "t0-v1": T0_RELEASE,
    "t0-v2": COMPLETE_T0_RELEASE,
}


def academic_snapshot_environment() -> bool:
    return (
        os.environ.get("PIB_DEV_LAUNCHER") == "1"
        and os.environ.get("PIB_ACADEMIC_DEMO") == "1"
        and os.environ.get("PIB_DEV_AUTH") == "simulated_email"
        and os.environ.get("PIB_DEPLOYMENT_ENVIRONMENT") == "DEV"
        and not any(
            os.environ.get(name)
            for name in ("PIB_CLOUD_LIVE", "PIB_CLOUD_WORKLOAD", "PIB_BROWSER_ORIGIN")
        )
    )


def pilot_library() -> SnapshotLibrary:
    library = SnapshotLibrary(BUNDLED_LIBRARY, PILOT_RELEASE)
    library.validate()
    if any(d.kind != "synthetic_fixture" for d in library.release.documents):
        raise ValueError("Automatic setup admits only the preapproved authored pilot")
    return library


def approved_library(choice: SnapshotChoice) -> SnapshotLibrary:
    if choice == "pilot-v1":
        return pilot_library()
    library = SnapshotLibrary(BUNDLED_LIBRARY / "t0", APPROVED_RELEASES[choice])
    library.validate()
    if any(d.kind != "authorized_excerpt" for d in library.release.documents):
        raise ValueError("Reviewed T0 release requires authorized extracts")
    return library


def replay_rules(library: SnapshotLibrary, deadline: datetime) -> tuple[SourceRule, ...]:
    # This is used only after explicit library/source approval, never by the curator CLI.
    return tuple(
        SourceRule(
            positive=True,
            restrictions=True,
            version=GrantVersion(
                grant_id=f"snapshot-{library.digest[:16]}-{d.version_id}",
                revision=1,
                grant=SourceRightsGrant(
                    rights_ref=f"snapshot:{library.digest}:{d.version_id}",
                    host="pib-snapshot.invalid",
                    path_prefix=f"/releases/{library.digest}/documents/{d.version_id}",
                    path_exact=True,
                    expires_at=min(deadline, d.expires_at),
                    retention_until=min(deadline, d.expires_at),
                    allow_fetch=True,
                    allow_retain=True,
                    allow_display=d.allow_display,
                    acquisition_origin="CONTROLLED_FIXTURE",
                    attribution_notice=d.attribution,
                    source_mapping_url=d.original_url,
                ),
            ),
        )
        for d in library.release.documents
    )


def local_discovery_grant(deadline: datetime) -> DiscoveryRightsGrant:
    return DiscoveryRightsGrant(
        rights_ref="academic-demo:snapshot-metadata-v0.1",
        expires_at=deadline,
        retention_until=deadline,
        allow_query_submission=True,
        allow_metadata_retention=True,
        allow_metadata_display=True,
    )


async def prepare_replay_policy(
    service: SourcePolicyService, actor: Principal, library: SnapshotLibrary, deadline: datetime
) -> None:
    """New empty installation only, following exact baseline enrollment; no retained repair."""
    state = await service.read()
    if state is None or state.epoch != 1 or state.policy.rules:
        raise ValueError("Snapshot initialization requires the newly enrolled empty baseline")
    if library.digest not in APPROVED_RELEASES.values():
        raise ValueError("Automatic setup requires an exact reviewed bundled release")
    library.validate()
    choice = next(name for name, digest in APPROVED_RELEASES.items() if digest == library.digest)
    policy = SourcePolicy(
        policy_id=state.policy.policy_id, revision=2, rules=replay_rules(library, deadline)
    )
    await service.stage(actor, policy)
    await service.change(
        actor,
        kind="ACTIVATE",
        expected_epoch=1,
        idempotency_key="academic-snapshot-pilot-v1"
        if library.digest == PILOT_RELEASE
        else f"academic-snapshot-{choice}",
        policy=policy,
        approval_ref="epic-187:owner-approved-authored-local-pilot-v1"
        if library.digest == PILOT_RELEASE
        else "issue-194:reviewed-licensed-t0-eligible-v1"
        if choice == "t0-v1"
        else "issue-194:owner-revised-initial-baseline-reviewed-v2",
        reason="Automatic clean academic-demo setup; exact reviewed local replay release",
    )
