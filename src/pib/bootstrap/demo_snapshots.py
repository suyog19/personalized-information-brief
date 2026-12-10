"""Pinned reviewed replay, prepared only by the existing empty-demo initializer."""

import os
from datetime import datetime
from pathlib import Path
from typing import Literal

from pib.application.source_policy import SourcePolicyService
from pib.identity.models import Principal
from pib.snapshots import SnapshotDocument, SnapshotLibrary, SnapshotRelease, safe_file
from pib.tools.research import DiscoveryRightsGrant, SourceRightsGrant
from pib.tools.source_policy import GrantVersion, SourcePolicy, SourceRule

PILOT_RELEASE = "2adde6d08ad2a539b0d56570e4c60ac8a127e5fc740c19b692ac141a56b6bb88"
# The Docker application owns /app as WORKDIR; installed packages live elsewhere.
# Source execution follows the existing repository-root launcher convention.
BUNDLED_LIBRARY = Path("evals/capstone-demo")
T0_RELEASE = "5ae229c632b0a528d204f8ee9bf96b3fb1c36329818534713a3c74f7a96da0a4"
COMPLETE_T0_RELEASE = "f6e5bf2975016634639d84b0cf24d285e7ff9286fc82994776ceaa913fb5a5c9"
DUAL_CHOICE: Literal["t0-rebench-engineering-v1"] = "t0-rebench-engineering-v1"
REBENCH_RELEASE = "fa50e6a72d901d99397f8685c08dc6ee15b030b05891d6f60494e39ae9976e38"
E001_CHOICE: Literal["companion-e001-python-t0-v1"] = "companion-e001-python-t0-v1"
E001_RELEASE = "2fec2c905f14543ac2e575989da8cf89e1b9f3dc418773d6e705cf14862b2119"
SnapshotChoice = Literal[
    "pilot-v1", "t0-v1", "t0-v2", "t0-rebench-engineering-v1", "companion-e001-python-t0-v1"
]
DEFAULT_SNAPSHOT_CHOICE: SnapshotChoice = "t0-v2"
APPROVED_RELEASES = {
    "pilot-v1": PILOT_RELEASE,
    "t0-v1": T0_RELEASE,
    "t0-v2": COMPLETE_T0_RELEASE,
    DUAL_CHOICE: COMPLETE_T0_RELEASE,
    E001_CHOICE: E001_RELEASE,
}


class _EngineeringCandidate(SnapshotLibrary):
    """Read the hash-pinned staging proposal; this does not freeze evaluation assets."""

    def __init__(self, baseline: SnapshotLibrary) -> None:
        self.root = BUNDLED_LIBRARY / "issue-189-staging-v0.1"
        self.digest = REBENCH_RELEASE
        self.release = SnapshotRelease.model_validate_json(
            safe_file(self.root, "proposal/release-proposal.json", 131072)
        )
        if self.release.digest != self.digest:
            raise ValueError("Engineering candidate differs from the approved fixture")
        self.baseline = baseline
        originals = {d.version_id: d for d in baseline.release.documents}
        if (
            len(self.release.documents) != 19
            or len({d.asset_sha256 for d in self.release.documents}) != 19
            or any(d not in self.release.documents for d in originals.values())
        ):
            raise ValueError("Engineering bundle must preserve all eighteen original members")
        self.validate()

    def text(self, document: SnapshotDocument) -> str:
        if document in self.baseline.release.documents:
            return self.baseline.text(document)
        return super().text(document)


def bundle_digests(choice: SnapshotChoice) -> tuple[str, ...]:
    initial = APPROVED_RELEASES[choice]
    return (initial, REBENCH_RELEASE) if choice == DUAL_CHOICE else (initial,)


def approved_libraries(choice: SnapshotChoice) -> tuple[SnapshotLibrary, ...]:
    initial = approved_library(choice)
    return (initial, _EngineeringCandidate(initial)) if choice == DUAL_CHOICE else (initial,)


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
    service: SourcePolicyService,
    actor: Principal,
    library: SnapshotLibrary,
    deadline: datetime,
    *,
    additional: tuple[SnapshotLibrary, ...] = (),
) -> None:
    """New empty installation only, following exact baseline enrollment; no retained repair."""
    state = await service.read()
    if state is None or state.epoch != 1 or state.policy.rules:
        raise ValueError("Snapshot initialization requires the newly enrolled empty baseline")
    if library.digest not in APPROVED_RELEASES.values():
        raise ValueError("Automatic setup requires an exact reviewed bundled release")
    library.validate()
    if additional:
        if (library.digest, *(item.digest for item in additional)) != bundle_digests(DUAL_CHOICE):
            raise ValueError("Only the exact dual-release engineering bundle is supported")
        for item in additional:
            item.validate()
    choice = next(name for name, digest in APPROVED_RELEASES.items() if digest == library.digest)
    policy = SourcePolicy(
        policy_id=state.policy.policy_id,
        revision=2,
        rules=tuple(
            rule for item in (library, *additional) for rule in replay_rules(item, deadline)
        ),
    )
    await service.stage(actor, policy)
    await service.change(
        actor,
        kind="ACTIVATE",
        expected_epoch=1,
        idempotency_key=f"academic-snapshot-{DUAL_CHOICE}"
        if additional
        else "academic-snapshot-pilot-v1"
        if library.digest == PILOT_RELEASE
        else f"academic-snapshot-{choice}",
        policy=policy,
        approval_ref=f"issue-189:engineering-only:{COMPLETE_T0_RELEASE}:{REBENCH_RELEASE}"
        if additional
        else "epic-187:owner-approved-authored-local-pilot-v1"
        if library.digest == PILOT_RELEASE
        else "companion:epic-3:e001:frozen-witnesses:fc42eae"
        if choice == E001_CHOICE
        else "issue-194:reviewed-licensed-t0-eligible-v1"
        if choice == "t0-v1"
        else "issue-194:owner-revised-initial-baseline-reviewed-v2",
        reason="Automatic clean academic-demo setup; exact reviewed local replay release",
    )
