# C3 isolated candidate staging

16 November 2026 · **NOT FROZEN / NOT ADMITTED / NOT ACTIVE**.
No `active.json` or frozen release JSON is present here. The original T0 library,
its active pointer, immutable release and all assets remain unchanged.

Selected candidate: `ai-rebench-v2-candidate-v3`, document `ai-rebench-v2`, from
[arXiv 2602.23866v2](https://arxiv.org/abs/2602.23866v2). This is a formatting/extraction
version, not a new scientific-paper revision. Earlier draft v1/v2 text/metadata/assets
are retained and retired from future candidate membership: their formatter placed
table cells on separate lines; v3 preserves explicit rows/columns. No scientific
values were corrected or curator-written conclusions inserted.

| Artifact | Meaning |
| --- | --- |
| [capture.json](provenance/capture.json) | Original response URLs, actual UTC captures, SHA-256/lengths, licence href and retained-component selection |
| [original author component](originals/c3-sections-3-5.html) | Exact contiguous source HTML for complete sections 3–5; no appendix code/task excerpts, downloaded datasets/images or site chrome |
| [candidate-v3.txt](candidate-v3.txt) | 30,823-byte plain-text extract; methodology, all seven author tables and substantive limitations retained |
| [metadata](drafts/ai-rebench-v2-candidate-v3.json) | Existing SnapshotDocument schema; `eligible` describes candidate copyright/curation eligibility, not operational grants |
| [licence notice](notices/CC-BY-4.0.txt) | Actual CC BY 4.0 legal text; article/version page positively link this licence |
| [release proposal](proposal/release-proposal.json) / [inventory](proposal/inventory-v0.2.json) | Exact 19-member R0-plus-C3 proposal and hashes; stored outside `releases/`, with no freeze/activation |
| [prepare_candidate.py](prepare_candidate.py) / [verify_candidate.py](verify_candidate.py) | Offline reproducible extraction, exact author-content/table checks, PII schema/digest checks and structural policy/reservation arithmetic |

Original full HTTP article payload SHA-256:
`fc726f6f9991440ff65364d7c34beda8339709ed1236241d816b3c30c3ca6c72`
(1,391,367 bytes). It was fetched in memory for qualification, **not retained**;
the retained exact author component has hash
`e9d28499c1256b1ed9e5f5a175c599dc35849037f4eed1e105fef79309b75bef`.
Derived v3 hash:
`1194a49414199411d74b66bf7f08cfd11e335fa429e602f4776ba80c24dc9034`.

Actual article capture: **2026-11-16T12:41:17.784169+00:00**. Version submission:
**2026-06-01T13:27:28Z**; first submission 27 February 2026. HTTP Last-Modified
24 August 2026 is serving/rendering metadata, not an asserted scientific revision
or measurement date. Diagnostic execution dates are unknown. The paper reports
historical task coverage, not newly occurring November events.

`prepare_candidate.py` reuses `t0-text-v1` ArticleText with a local table-whitespace
adapter; visible author content is preserved ignoring whitespace. MathML visible
text is linearized once; alternate annotations/images/SVG/scripts/styles are excluded.
Tables retain explicit cell separators and original row order; no unit conversion,
summary or inference is added. Complete sections 3–5 are retained; abstract,
introduction/related work, conclusion, bibliography and appendices are omitted.
Appendix C.1 confidence intervals are not present; do not invent them in a numerical
comparison. The author methods/limitations explain the main inference boundaries.

The licence covers the selected author-controlled prose/tables. The retained
component has no script, SVG, image, preformatted-code or code nodes. Linked
datasets, repository code, Docker images, patches and third-party figures are not
acquired or licensed by this candidate. CC BY attribution/licence/change/no-endorsement
conditions apply; its licence is not an operational permit. Candidate expiry
31 December 2027 is a proposed local retention ceiling, not licence expiry or a
funded programme deadline. Actual installed grants must use the earlier applicable
programme/rights deadline after owner source review.

Reproduce from repository root with Python 3.11 and existing host dependencies:

```powershell
py -3.11 evals/capstone-demo/issue-189-staging-v0.1/prepare_candidate.py
<python-with-repository-dependencies> evals/capstone-demo/issue-189-staging-v0.1/verify_candidate.py
```

The existing Snapshot CLI `create` registered the local draft; it did not freeze
or activate it. Read-only `list/read` can inspect this staging root. `validate`
without a frozen release is intentionally not claimed; the offline candidate
verifier validates metadata, hashes and proposed membership directly. The two
byte-identical text copies are the reproducible extraction output and CLI's
content-addressed asset. No model, source-provider or Docker invocation is made
by these scripts. Coordinator materiality/rubric/expected alternatives live only
in the preparation package at commit `0903461e63ccf719875fa8cf520bb95a7bdf68b5`,
`docs/implementation/issue-189-preparation-2026-11-16/`, outside proposed source
membership. This implementation checkout imports the reviewed staging bytes only.
Its explicit engineering bundle may install the proposal into a fresh isolated
test installation; that does not accept/freeze the final evaluation asset.
