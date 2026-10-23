"""Bounded, digest-admitted metadata. No network, rights grants or evidence writes."""

import hashlib
import json
import os
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, StringConstraints, ValidationError, model_validator

from pib.core.types import Contract

Label = Annotated[str, StringConstraints(min_length=1, max_length=2000, pattern=r"\S")]
Identity = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]{1,79}$")]
Digest = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]


class DirectoryConfigurationError(ValueError):
    """Configured metadata is corrupt, unavailable or lacks exact operator admission."""


class DirectoryIntegrityError(DirectoryConfigurationError):
    """Live metadata changed without a version; reject the lookup, keep the old pin."""


class CuratedSource(Contract):
    source_id: Identity
    metadata_version: Label
    domain: Label
    topics: tuple[Label, ...] = Field(min_length=1, max_length=10)
    name: Label
    url: HttpUrl
    kind: Label
    classification: Literal["official", "reference", "publication", "feed"]
    relationship: Literal["original", "secondary", "aggregator", "discovery"]
    use_for: Label
    caution: Label
    origin_group: Label
    origin_limitation: Label
    verification: Label
    reviewed_on: date
    provenance_ref: Label
    governance_status: Literal["approved", "suspended", "deprecated", "retired"]
    ingestion_state: Literal["CURATED_NOT_ENABLED"] = "CURATED_NOT_ENABLED"
    usage_rights: Literal["REVIEW_REQUIRED"] = "REVIEW_REQUIRED"
    candidate_usage_rights: Label

    @property
    def digest(self) -> str:
        return hashlib.sha256(
            json.dumps(self.model_dump(mode="json"), sort_keys=True).encode()
        ).hexdigest()

    def attribution(self) -> dict[str, str]:
        return {
            "source_id": self.source_id,
            "metadata_version": self.metadata_version,
            "digest": self.digest,
            "origin_group": self.origin_group,
        }


class DirectorySnapshot(Contract):
    schema_version: Literal["curated-source-directory-v0.1"] = "curated-source-directory-v0.1"
    directory_version: Label = "v0.1"
    provenance_ref: Label = "empty optional directory"
    sources: tuple[CuratedSource, ...] = Field(default=(), max_length=32)

    @model_validator(mode="after")
    def identities(self) -> "DirectorySnapshot":
        if len({s.source_id for s in self.sources}) != len(self.sources):
            raise ValueError("duplicate curated source identity")
        if len({str(s.url) for s in self.sources}) != len(self.sources):
            raise ValueError("duplicate curated source URL")
        return self

    def for_url(self, url: str) -> CuratedSource | None:
        return next((s for s in self.sources if str(s.url) == url), None)


class SourceDirectory:
    """Strict metadata admission with an optional, fail-open discovery lookup.

    Exact byte digest is deployment configuration integrity, not source rights.
    Replacing an admitted file requires updating its operator-configured digest.
    Retain old version-controlled records and persisted per-run snapshots.
    """

    def __init__(
        self,
        path: Path | None = None,
        *,
        expected_digest: str | None = None,
        enabled: bool = True,
    ):
        self.path, self.expected_digest = path, expected_digest
        self.enabled = enabled

    def lookup(self) -> tuple[DirectorySnapshot, str]:
        """Optional discovery lookup only; snapshot admission itself remains strict."""
        if not self.enabled:
            return DirectorySnapshot(), "DISABLED"
        try:
            snapshot = self.snapshot()
        except DirectoryConfigurationError:
            return DirectorySnapshot(), "FAILED"
        if not snapshot.sources:
            return snapshot, "UNCONFIGURED" if self.path is None else "EMPTY"
        return snapshot, "AVAILABLE"

    def snapshot(self) -> DirectorySnapshot:
        if self.path is None:
            if self.expected_digest is not None:
                raise DirectoryConfigurationError("directory digest without a configured path")
            return DirectorySnapshot()
        try:
            raw = self.path.read_bytes()
            if len(raw) > 131072:
                raise DirectoryConfigurationError("directory exceeds configuration size bound")
            if hashlib.sha256(raw).hexdigest() != self.expected_digest:
                raise DirectoryConfigurationError("directory configuration digest not authorized")
            return DirectorySnapshot.model_validate_json(raw)
        except (OSError, ValidationError) as exc:
            raise DirectoryConfigurationError(
                "directory configuration unavailable or corrupt"
            ) from exc

    def condition(
        self, source: CuratedSource, *, current_snapshot: DirectorySnapshot | None = None
    ) -> str:
        current = next(
            (
                s
                for s in (current_snapshot or self.snapshot()).sources
                if s.source_id == source.source_id
            ),
            None,
        )
        if current is None:
            return "UNAVAILABLE"
        if current.governance_status != "approved":
            return current.governance_status.upper()
        # Version updates do not reinterpret pinned metadata. Replan if its locator changed.
        if current.url != source.url:
            return "LOCATOR_CHANGED"
        if current.metadata_version == source.metadata_version and current.digest != source.digest:
            raise DirectoryIntegrityError("source metadata changed without version increment")
        return "AVAILABLE" if current.digest == source.digest else "UPDATED_METADATA"


def configured_source_directory() -> SourceDirectory:
    path = os.environ.get("PIB_CURATED_SOURCE_DIRECTORY_PATH")
    directory = SourceDirectory(
        Path(path) if path else None,
        expected_digest=os.environ.get("PIB_CURATED_SOURCE_DIRECTORY_SHA256"),
        enabled=os.environ.get("PIB_CURATED_SOURCE_DIRECTORY_ENABLED", "").lower() == "true",
    )
    return directory
