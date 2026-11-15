"""Immutable, PII-owned local replay attribution; no permission or semantic answer."""

from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.types import Contract

Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
SnapshotId = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")]
SNAPSHOT_HOST = "pib-snapshot.invalid"


class ResearchSourceBinding(Contract):
    version: Literal["research-source-binding-v0.1"] = "research-source-binding-v0.1"
    mode: Literal["LIVE", "SNAPSHOT"]
    release_sha256: Digest | None = None

    @model_validator(mode="after")
    def coherent(self) -> "ResearchSourceBinding":
        if (self.mode == "SNAPSHOT") != (self.release_sha256 is not None):
            raise ValueError("Snapshot mode requires exactly one immutable release")
        return self


class SnapshotProvenance(Contract):
    version: Literal["snapshot-provenance-v0.1"] = "snapshot-provenance-v0.1"
    release_sha256: Digest
    document_id: SnapshotId
    version_id: SnapshotId
    asset_sha256: Digest
    kind: Literal["captured_original", "authorized_excerpt", "synthetic_fixture"]
    original_url: HttpUrl | None
    captured_at: AwareDatetime | None
    published_at: AwareDatetime | None
    extraction_version: Literal["snapshot-text-v0.1"] = "snapshot-text-v0.1"

    @property
    def locator(self) -> str:
        return f"https://{SNAPSHOT_HOST}/releases/{self.release_sha256}/documents/{self.version_id}"
