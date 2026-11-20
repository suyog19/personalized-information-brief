"""PIB-owned page provenance, not a parser or a claim of visual verification."""

from typing import Literal

from pydantic import Field, model_validator

from pib.core.types import Contract

PDF_LIMITATIONS = ("TEXT_LAYER_ONLY", "VISUAL_LAYOUT_NOT_VERIFIED")
PdfFailureCategory = Literal[
    "PDF_ENCRYPTED",
    "PDF_NO_TEXT",
    "PDF_LAYOUT_UNSUPPORTED",
    "PDF_LIMIT",
    "PDF_UNREADABLE",
    "PDF_PAGE_UNAVAILABLE",
    "PDF_PARSER_UNAVAILABLE",
]


class PdfPageProvenance(Contract):
    version: Literal["pdf-text-v0.1"] = "pdf-text-v0.1"
    document_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    page_text_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    page_number: int = Field(ge=1, le=200, strict=True)
    page_count: int = Field(ge=1, le=200, strict=True)
    page_characters: int = Field(ge=1, le=50_000, strict=True)
    text_offset: int = Field(ge=0, le=50_000, strict=True)
    limitations: tuple[Literal["TEXT_LAYER_ONLY", "VISUAL_LAYOUT_NOT_VERIFIED"], ...] = (
        "TEXT_LAYER_ONLY",
        "VISUAL_LAYOUT_NOT_VERIFIED",
    )

    @model_validator(mode="after")
    def coherent(self) -> "PdfPageProvenance":
        if self.page_number > self.page_count or self.text_offset >= self.page_characters:
            raise ValueError("PDF page coordinates differ")
        if self.limitations != PDF_LIMITATIONS:
            raise ValueError("PDF extraction limitations must be retained")
        return self
