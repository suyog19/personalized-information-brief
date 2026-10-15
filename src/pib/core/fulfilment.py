"""Executable proposals are separate from authoritative information-need semantics."""

import hashlib
import json
from datetime import UTC, datetime, time, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from pib.core.research import Finding
from pib.core.types import Contract

FULFILMENT_VERSION = "fulfilment-v0.1"


class Recurrence(Contract):
    kind: Literal["INTERVAL", "CALENDAR"]
    timezone: str = Field(min_length=1, max_length=100)
    starts_at: AwareDatetime
    expires_at: AwareDatetime | None
    interval_minutes: int | None = Field(ge=60, le=527040)
    local_hour: int | None = Field(ge=0, le=23)
    local_minute: int | None = Field(ge=0, le=59)
    weekdays: tuple[int, ...] = Field(max_length=7)
    recovery: Literal["LATEST_ONLY"]
    daylight_policy: Literal["SKIP_GAP_FIRST_FOLD"]

    @model_validator(mode="after")
    def coherent(self) -> "Recurrence":
        ZoneInfo(self.timezone)
        if self.expires_at is not None and self.expires_at <= self.starts_at:
            raise ValueError("expiry must follow activation")
        if self.kind == "INTERVAL":
            if self.interval_minutes is None or self.local_hour is not None or self.weekdays:
                raise ValueError("interval has no wall-clock constraints")
            if self.local_minute is not None:
                raise ValueError("interval has no local minute")
        elif (
            self.interval_minutes is not None
            or self.local_hour is None
            or self.local_minute is None
            or not self.weekdays
            or len(set(self.weekdays)) != len(self.weekdays)
            or any(day < 0 or day > 6 for day in self.weekdays)
        ):
            raise ValueError("calendar requires distinct weekdays and local time")
        return self

    def next_after(self, after: datetime, *, inclusive: bool = False) -> datetime | None:
        """Return UTC due time; calendar recurrences follow wall time through DST."""
        lower = max(after.astimezone(UTC), self.starts_at.astimezone(UTC))
        if self.kind == "INTERVAL":
            step = timedelta(minutes=self.interval_minutes or 60)
            origin = self.starts_at.astimezone(UTC)
            count = max(0, (lower - origin) // step)
            candidate = origin + count * step
            if candidate < lower or (candidate == after and not inclusive):
                candidate += step
        else:
            zone = ZoneInfo(self.timezone)
            day = lower.astimezone(zone).date()
            for _ in range(15):
                local = datetime.combine(
                    day, time(self.local_hour or 0, self.local_minute or 0), zone
                )
                candidate = local.astimezone(UTC)
                if (
                    day.weekday() in self.weekdays
                    and candidate.astimezone(zone).replace(tzinfo=None)
                    == local.replace(tzinfo=None)
                    and candidate >= lower
                    and (candidate != after or inclusive)
                ):
                    break
                day += timedelta(days=1)
            else:
                raise ValueError("no eligible calendar occurrence")
        return candidate if self.expires_at is None or candidate < self.expires_at else None


class FulfilmentProposal(Contract):
    assessment: Literal["FEASIBLE", "BLOCKED", "UNSUPPORTED"]
    explanation: str = Field(min_length=1, max_length=3000)
    strategy: str = Field(min_length=1, max_length=4000)
    required_capabilities: tuple[str, ...] = Field(max_length=20)
    limitations: tuple[str, ...] = Field(max_length=20)
    recurrence: Recurrence | None
    basis_refs: tuple[str, ...] = Field(min_length=1, max_length=40)

    @model_validator(mode="after")
    def executable(self) -> "FulfilmentProposal":
        if self.assessment == "FEASIBLE" and self.recurrence is None:
            raise ValueError("feasible recurrence requires an executable proposal")
        return self


def occurrence_ref(schedule_ref: str, due: datetime) -> str:
    return (
        "occ_"
        + hashlib.sha256(
            json.dumps([schedule_ref, due.astimezone(UTC).isoformat()]).encode()
        ).hexdigest()[:32]
    )


class HistoricalEvidenceReference(Contract):
    observation_ref: str
    source_url: HttpUrl
    observed_at: AwareDatetime
    attribution_notice: str | None
    license_url: HttpUrl | None


class HistoricalResearchContext(Contract):
    """Past results are untrusted context; never current-run evidence."""

    run_ref: str
    canonical_ref: str
    canonical_version: int
    observed_at: AwareDatetime
    findings: tuple[Finding, ...] = Field(max_length=20)
    limitations: tuple[str, ...] = Field(max_length=40)
    unresolved_questions: tuple[str, ...] = Field(default=(), max_length=20)
    selection_limitations: tuple[str, ...] = (
        "At most three recent completed investigations from this tracking item are selected.",
        "At most twenty findings per investigation are included; oversized context is omitted.",
    )
    evidence_refs: tuple[str, ...] = Field(max_length=40)
    observation_times: tuple[AwareDatetime, ...] = Field(max_length=40)
    source_attribution: tuple[HistoricalEvidenceReference, ...] = Field(default=(), max_length=40)
    brief_refs: tuple[str, ...] = Field(max_length=20)
    published_briefs: tuple[str, ...] = Field(max_length=20)
    status: str
    authority: Literal["HISTORICAL_CONTEXT_ONLY"] = "HISTORICAL_CONTEXT_ONLY"
