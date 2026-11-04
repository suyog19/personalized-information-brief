# Bounded PDF source inspection v0.1

F03/F07 Correction 3 on `fix/f03-f07-product-improvements`, starting at
`3bcf7b7333913f96ef318f261775dfceb947ede5`. Remote main remains the PR #133 merge
`d3f6c2224d69ab272d438378fd45d6e090f2f35d`. No individual PR, deployment, DEV data
change, paid provider operation or historical retry is part of this increment.

## Assessment before implementation

The existing inspector already owns acquisition, bounded text windows, section
locators, technical feedback and source permission/retention dependencies. Page
selection can use its existing `section`/`offset` interface; no second research
pipeline, action type, recovery allowance or database migration is required.

No suitable PDF dependency existed in the runtime. Selected **pypdf 6.21.4**, pinned
in the runtime extra and hash-locked for deployment: pure Python, BSD-3-Clause,
Python 3.11 compatible, no required transitive dependency on 3.11. Its installed
wheel retains its licence notice. Other evaluated options: pdfminer.six has a
permissive MIT licence but more dependencies/layout machinery; PyMuPDF introduces
native parsing and AGPL/commercial licensing considerations. No parser is custom
written or vendored. Fixtures are written using pypdf's writer, not a test parser.

Primary evidence: [PyPI release/dependency/licence metadata](https://pypi.org/project/pypdf/6.21.4/),
[text extraction limitations](https://pypdf.readthedocs.io/en/6.21.4/user/extract-text.html),
[security advisories](https://github.com/py-pdf/pypdf/security/advisories),
[fixed infinite-loop advisory](https://github.com/py-pdf/pypdf/security/advisories/GHSA-5849-834g-hvw5),
[pdfminer licence](https://github.com/pdfminer/pdfminer.six/blob/master/LICENSE),
[PyMuPDF licence](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright).

The library explicitly warns that decompressed streams can require far more RAM
than the input file. The 6.21.4 release fixes the cited incomplete-xref infinite
loop, but a maintained dependency is not a resource bound or a security sandbox.
The independent pre-implementation challenge (`pdf_boundary_review`) found no
architectural blocker and required bounded child execution, failure metadata
withholding, cross-boundary provenance, legacy identity and layout safeguards.

## Capability and contracts

New optional admission snapshots pin `pdf-inspection:v0.1`. Execution adds
`InspectRequest.pdf_version:v0.1`; old snapshots cannot inherit it. Old PDF requests
remain unsupported, and old HTML/plain-text/Markdown requests and receipts retain
their established shape/semantics. Shared Runtime/programme envelopes are unchanged.

For `application/pdf`, one ordinary inspection reads **one page**:

- `section=null` selects page 1; `section="Page N"` selects a known numeric page.
- `offset` and `total_characters` address that page's extracted Unicode text.
- Existing excerpt bounds remain 6,000 characters by default, 12,000 maximum.
- Current/next `Page N` locators are navigation, never inspected content.
- Page-local continuation remains on that page. Reaching its end produces no
  continuation offset; another page starts with offset 0 in another ordinary action.
- A complete selected page does not establish whole-document coverage.

The extraction version is `pdf-text-v0.1`. Optional PIB-owned `PdfPageProvenance`
records raw-document SHA-256, full selected-page text SHA-256, page number/count,
page-local offset/length and fixed text-layer/visual-verification limitations.
The admitted excerpt retains its own existing content digest. PDF observation
identity additionally includes document digest and page number, avoiding collisions
between identical passages on different pages or revisions. Legacy identity logic
is unchanged. Page titles are deterministic technical attribution (`PDF page N of
M (text layer)`), not unverified PDF metadata or a filename presented as evidence.

Provenance travels result → observation → permit → durable inspection window.
Validators/storage checks reject divergent page metadata. Historical observations,
digests, permits and receipts are not rewritten. Before model release, duplicate
window provenance is omitted only after exact reference/provenance equality with
an admitted observation that remains in the same context. Full observation data
and all other window fields remain; durable state is written from raw windows.
Research and independent Reviewer bind the same projected windows.

Research receives versioned page-navigation guidance after a PDF outcome exists,
so non-PDF investigations do not repeatedly pay for it. Independent Research Review
and Fidelity receive full admitted page provenance/limitations. Composer's reduced
contexts receive technical PDF metadata only for selected, supported citations;
deferred source metadata is not reintroduced. Existing review and publication vetoes
remain binding; no new model call or correction pass is added. Different document
digests identify different revisions and must not be stitched into one unchanged PDF.

## Resource and trust boundaries

Only Linux enables parsing. Other platforms, missing/wrong parser versions and
spawn denial fail closed. The adapter invokes a trusted standalone Python child
with isolated Python mode, a fixed script path, no shell, closed inherited file
descriptors and only LANG/PATH in its environment. PDF bytes use stdin; no raw
document temporary file/cache is created. Parser warnings/exceptions are not
released as source text, model feedback or sensitive operational detail.

Limits are installed **inside the child before importing pypdf**, not through
`preexec_fn` in an asynchronous/threaded parent:

| Limit | Bound |
| --- | --- |
| Acquired document | Existing 1,000,000-byte cap, unchanged |
| Page tree/document | At most 200 pages; additional tree/depth/dictionary limits |
| Selected-page decoded stream | 2,000,000 bytes, with bounded decoder/work settings |
| Selected-page text | 50,000 characters; excessive text withheld |
| Child address space | 256 MiB |
| Child CPU / parent wall deadline | 3 CPU seconds / 5 wall seconds |
| Returned parser output | 60,000 accepted bytes, read incrementally |
| Concurrent parsers | Two children per application process, no queue |

Nonblocking capacity admission returns existing `PDF_LIMIT` feedback when busy;
it is not evidence that a source lacks facts. Release follows cleanup/reaping on
success, failure, spawn denial, timeout and cancellation. The two child limits
sum to 512 MiB address space **per application process**, not a deployment-wide RSS
guarantee. Existing host/container/process limits remain relevant across workers.

Core dumps and regular-file writes are disabled; file-descriptor limits apply.
The parent kills and reaps incomplete children. It drains/discards remaining pipe
data after killing before waiting, avoiding the asyncio paused-pipe cleanup hang
found and corrected by the excessive-output regression. No source text is logged.

These are resource controls, **not filesystem/network sandboxing**. The maintained
parser runs only in-memory reading/text APIs. No document JavaScript, actions,
attachments, embedded/external links, image decoder or OCR engine is executed;
the optional external JBIG2 decoder is explicitly disabled. Keeping the parser
patched remains necessary; the exact pin/version must be reviewed when updated.

## Honest fidelity and failure behavior

Accept simple usable text layers. Preserve library-extracted numerical strings,
units, paragraphs and qualifications; do not reconstruct semantic tables.
Encrypted files are rejected even if an empty password could open them. Missing/
tiny/unusable text, corrupt files, over-limit inputs, rotations, form XObjects,
unsupported fonts and demonstrated positional ambiguity are withheld.

Conservative geometry checks reject reversed/ambiguous text order and separated
same-row text cells/columns. These checks are not a general visual-layout proof.
They can reject legitimate mixed positioning and miss unusual layouts. Every
admitted page explicitly retains TEXT_LAYER_ONLY and VISUAL_LAYOUT_NOT_VERIFIED;
independent reviewers must not infer uncertain table, column or figure relations.
No OCR, visual figure reading, decryption or general layout/table reconstruction.

PDF failures return fixed technical categories/reasons with **no observation,
source-derived menu/page count or fabricated observation reference**. This avoids
creating retained source metadata outside Correction 1's authority envelope.
Its bounded attempt feedback, advisory duplicate identity and 12,288-byte feedback
budget remain unchanged; page/version parameters distinguish inspections.

Rights, robots, privacy, retention and owner controls are reused. Parsing yields
control, so lineage rights are checked again before content release. Existing SQL
storage/checkpoint and model admission fences reject revoked/expired dependencies
and preserve accounting/immutable operation identity. Correct retained historical
read behavior is unchanged; revocation never grants a new dispatch or paid retry.

## Scenario / test / evidence matrix

| Requirement / prohibited outcome | Controlled verification |
| --- | --- |
| Multipage reports/scientific numbers and qualifications | `test_page_provenance_navigation_digests_and_bounded_excerpt`, numerical/unit fixtures |
| Long documents; bounded page-local continuation | 100/200-page fixtures; actual two-action Research/checkpoint test |
| Tables/columns must not become reliable prose | Separated and narrow table-cell fixtures, column fixture, unsupported-layout category |
| Scanned/metadata-only/encrypted/corrupt inputs | Image-only page, title-only metadata, encrypted and broken-xref fixtures; no evidence admitted |
| Malicious expansion/page tree/actions | 8 MB compressed expansion, cyclic tree, document actions/attachment fixtures; bounded or ignored appropriately |
| Hard resource controls and cleanup | Real CPU/address-space probes; oversized output, timeout/cancellation, spawn failure, two-slot admission and later explicit inspection |
| Page/digest identity and persistence | Distinct page IDs for identical excerpts; real Linux-parser/PostgreSQL reload, exact receipt replay and owner isolation |
| Revocation/expiry/races | Permission changes during parsing and before receipt/model/checkpoint; retained receipts/accounting unchanged |
| Research/Reviewer/Composer/Fidelity limits | PDF metadata/context tests and material Fidelity veto; no extra model/tool calls |
| Bounded model context, no lost durable provenance | Actual 40-observation JSON byte delta, exact duplicate removal, missing/mismatched reference and JSON checkpoint tests |
| Corrections 1/2 and legacy compatibility | Existing feedback/auth/HTML suites, old request digests and byte-identical non-PDF successful receipt fixtures |

Focused Linux tests and isolated PostgreSQL integration passed during development.
Exact-head final verification/review and any skipped suites are recorded at delivery.
An initial broad read-only Windows-worktree mount failed 19 quality-provenance
tests because its `.git` pointer referenced a Windows path inside Linux; the failure
was reproduced as `git ls-files` exit 128, not changed production behavior. Final
FAST uses a proper fresh Linux clone rather than modifying those tests.

## Measurements and remaining acceptance

Synthetic CPU/memory sample, real child and mocked HTTP transport, no model/provider
calls; post-exec VmHWM sampled every 5 ms (observed peak, not a production guarantee):

| Document | Bytes | Selected-page yield | Result bytes | Wall time | Observed peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 page | 1,166 | 198 characters | 1,973 | 0.297 s | 37,548 KiB |
| 20 pages | 15,263 | 198 characters | 1,981 | 0.274 s | 37,436 KiB |
| 200 pages | 149,437 | 198 characters | 1,989 | 0.298 s | 38,336 KiB |

Forty-PDF context fixture: baseline 25,043 JSON bytes; naive duplicated provenance
54,957; projected input **40,797**, a PDF metadata delta of **15,754 bytes**, avoiding
14,160 repeated bytes. Full excerpts/metadata can still hit existing context/token/
financial admission limits; no allowances were increased and mandatory review
context is never silently discarded. Guidance adds bounded text only once relevant.

No new LLM calls, source discovery providers, research actions/allowances, agents,
recovery loops or database tables. One parser dependency, one short-lived child per
admitted page action, small version/provenance fields and existing JSON persistence.
Each explicit page action refetches under existing rights checks; no new cache or
automatic page scan. Actual tokenizer, end-to-end latency and inclusive cost remain
unmeasured without separately authorized product execution.

Legacy runs remain on their pinned behavior. New records need PDF-aware readers;
keep the v0.1 reader/worker for admitted sessions if reverting new admission. An
older binary is not a supported downgrade for new fields. Never reinterpret offsets,
reset ambiguous operations or rewrite historical source evidence to roll back.

Browser-first acceptance remains required for unrelated real text PDFs, citation
page readability, realistic fonts/layouts, useful partials/withholding, concurrent
load, source revision changes, independent semantic review, latency and cost. No
fixture pass establishes actual information-need fulfilment.
