"""Versioned guidance for existing agents, never a PDF parsing agent."""

PDF_EVIDENCE_GUIDANCE = """
PDF evidence v0.1: observation.pdf describes ONLY the inspected page/window.
Document/page-text digests establish identity, not truth or visual verification.
Pages with different document_sha256 values are different source revisions; never
stitch them into one unchanged document or claim whole-document coverage.
TEXT_LAYER_ONLY and VISUAL_LAYOUT_NOT_VERIFIED are material acquisition limits:
figures, images and visual context were not inspected. Do not infer table-cell,
column or figure relationships from uncertain text order. Reject or qualify any
claim whose support depends on such relationships; never invent reconstructed
tables, missing symbols, qualifications or unseen page contents. Preserve source
page attribution and material limitations through synthesis and communication.
Page count/next-page locators are navigation metadata, not evidence of their content.
"""

PDF_INSPECTION_GUIDANCE = (
    PDF_EVIDENCE_GUIDANCE
    + """
PDF inspection v0.1 uses the existing inspect action: section=null means page 1;
section="Page N" selects an integer page, with offset measured in that page's
extracted Unicode text. A continuation_offset stays on the SAME Page N. To inspect
another page use its Page N locator and offset=0. total_characters/truncated refer
only to the selected page, never whole-document coverage. Inspecting a page is
another ordinary bounded action, not an additional allowance. Fixed PDF failures
admit no evidence; OCR, decryption and ambiguous layout reconstruction are unavailable.
PDF_LIMIT can also mean local parser capacity was busy, not missing source facts.
Do not blindly repeat them or assume parser failure proves the source has no facts.
"""
)
