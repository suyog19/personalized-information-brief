"""PII-owned bounded options from the dated October 2026 Atlas contracts.

These discovery-only contracts deliberately exclude generated answers, managed
research, Firecrawl acquisition/extraction, enterprise features and subscriptions.
"""

from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import Field, field_validator, model_validator

from pib.core.types import Contract
from pib.tools.research import SearchRequest

Domain = Annotated[str, Field(min_length=1, max_length=253, pattern=r"^-?[A-Za-z0-9.-]+$")]
Language = Annotated[str, Field(min_length=2, max_length=2)]
ProviderDate = Annotated[str, Field(pattern=r"^[0-9]{2}/[0-9]{2}/[0-9]{4}$")]


class BraveWebOptions(Contract):
    country: str | None = Field(default=None, min_length=2, max_length=2)
    search_lang: str | None = Field(default=None, min_length=2, max_length=10)
    safesearch: Literal["off", "moderate", "strict"] = "strict"
    freshness: str | None = Field(default=None, min_length=1, max_length=50)


class BraveNewsOptions(Contract):
    country: str | None = Field(default=None, min_length=2, max_length=2)
    search_lang: str | None = Field(default=None, min_length=2, max_length=10)
    freshness: str | None = Field(default=None, min_length=1, max_length=50)


class BraveWebRequest(SearchRequest):
    options: BraveWebOptions


class BraveNewsRequest(SearchRequest):
    options: BraveNewsOptions


class PerplexityOptions(Contract):
    search_type: Literal["web", "fast"] = "web"
    search_domain_filter: tuple[Domain, ...] = Field(default=(), max_length=20)
    search_recency_filter: Literal["hour", "day", "week", "month", "year"] | None = None
    search_language_filter: tuple[Language, ...] = Field(default=(), max_length=20)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    max_tokens: int = Field(default=900, ge=1, le=10000, strict=True)
    max_tokens_per_page: int = Field(default=300, ge=1, le=10000, strict=True)
    search_after_date_filter: ProviderDate | None = None
    search_before_date_filter: ProviderDate | None = None
    last_updated_after_filter: ProviderDate | None = None
    last_updated_before_filter: ProviderDate | None = None

    @field_validator(
        "search_after_date_filter",
        "search_before_date_filter",
        "last_updated_after_filter",
        "last_updated_before_filter",
    )
    @classmethod
    def calendar_date(cls, value: str | None) -> str | None:
        if value is not None:
            datetime.strptime(value, "%m/%d/%Y")
        return value

    @model_validator(mode="after")
    def ordered_dates(self) -> Self:
        for after, before in (
            (self.search_after_date_filter, self.search_before_date_filter),
            (self.last_updated_after_filter, self.last_updated_before_filter),
        ):
            if (
                after
                and before
                and datetime.strptime(after, "%m/%d/%Y") > datetime.strptime(before, "%m/%d/%Y")
            ):
                raise ValueError("Date lower bound follows upper bound")
        return self


class PerplexityRequest(SearchRequest):
    options: PerplexityOptions


class FirecrawlOptions(Contract):
    sources: tuple[Literal["web", "news"], ...] = Field(
        default=("web",), min_length=1, max_length=2
    )
    include_domains: tuple[Domain, ...] = Field(default=(), max_length=20)
    exclude_domains: tuple[Domain, ...] = Field(default=(), max_length=20)
    categories: tuple[Literal["developer", "gov", "research", "pdf"], ...] = Field(
        default=(), max_length=4
    )
    tbs: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, min_length=1, max_length=200)
    country: str | None = Field(default=None, min_length=2, max_length=2)
    safe: bool = True

    @model_validator(mode="after")
    def distinct_sources(self) -> Self:
        if len(set(self.sources)) != len(self.sources):
            raise ValueError("Duplicate discovery source family")
        return self


class FirecrawlRequest(SearchRequest):
    query: Annotated[str, Field(min_length=1, max_length=500, pattern=r"\S")]
    options: FirecrawlOptions
