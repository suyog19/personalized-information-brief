"""Closed PII-owned options pinned to the October 2026 Atlas Search captures."""

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator

from pib.core.types import Contract
from pib.tools.research import SearchRequest

FilterText = Annotated[str, Field(min_length=1, max_length=253, pattern=r"\S")]
QueryText = Annotated[str, Field(min_length=1, max_length=2000, pattern=r"\S")]


class TavilyOptions(Contract):
    topic: Literal["general", "news", "finance"] = "general"
    search_depth: Literal["basic", "advanced", "fast", "ultra-fast"] = "basic"
    include_domains: tuple[FilterText, ...] = Field(default=(), max_length=20)
    exclude_domains: tuple[FilterText, ...] = Field(default=(), max_length=20)
    include_domains_mode: Literal["prefer"] | None = None
    country: FilterText | None = None
    language: FilterText | None = None
    filter_by_language: bool = False
    exact_match: bool = False
    safe_search: bool = True
    start_date: date | None = None
    end_date: date | None = None
    filter_by_published_date: bool = False
    include_published_date: bool = False

    @model_validator(mode="after")
    def consistent_filters(self) -> Self:
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date must not follow end_date")
        if self.filter_by_language and not self.language:
            raise ValueError("language filtering requires language")
        if self.include_domains_mode and not self.include_domains:
            raise ValueError("domain preference requires include_domains")
        return self


class TavilySearchRequest(SearchRequest):
    options: TavilyOptions


class ParallelSourcePolicy(Contract):
    include_domains: tuple[FilterText, ...] = Field(default=(), max_length=20)
    exclude_domains: tuple[FilterText, ...] = Field(default=(), max_length=20)
    after_date: date | None = None


class ParallelFetchPolicy(Contract):
    max_age_seconds: int = Field(ge=0, le=86400, strict=True)
    timeout_seconds: int = Field(default=15, ge=1, le=60, strict=True)
    disable_cache_fallback: bool = True


class ParallelOptions(Contract):
    mode: Literal["basic", "advanced", "fast", "turbo"] = "fast"
    objective: QueryText | None = None
    additional_queries: tuple[QueryText, ...] = Field(default=(), max_length=2)
    location: Annotated[str, Field(pattern=r"^[a-z]{2}$")] | None = None
    source_policy: ParallelSourcePolicy | None = None
    fetch_policy: ParallelFetchPolicy | None = None
    max_chars_per_result: int = Field(default=500, ge=1, le=500, strict=True)
    max_chars_total: int = Field(default=1500, ge=1, le=1500, strict=True)


class ParallelSearchRequest(SearchRequest):
    options: ParallelOptions
