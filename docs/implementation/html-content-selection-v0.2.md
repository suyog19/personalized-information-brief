# HTML content and locator selection v0.2

F03/F07 Correction 2, based on remote main
`d3f6c2224d69ab272d438378fd45d6e090f2f35d` (merged PR #133).
Work belongs to `fix/f03-f07-product-improvements`; no individual PR, deployment,
DEV changes, external acquisition, provider calls or historical retries.

## Demonstrated problem and capability boundary

The existing inspector flattened visible page text in source order and capped
headings at 50 and links at 300 during parsing. The first 20 eligible links then
became navigation locators. A controlled page with 320 site-menu headings/links
reproduces all three symptoms: the first 6,000-character passage misses the
measurement, the 50-section menu misses the article heading and the 20 locators
miss the study link. No semantic model is needed to demonstrate this failure.

Inspection also overwrote same-URL candidate provenance and tail-selected the last
40 candidates. Navigation could evict established discovery leads both immediately
and after a subsequent discovery action. These are acquisition/projection defects,
not evidence that the source lacks the requested facts.

The correction stays in the existing source inspector and bounded Research context.
It changes neither semantic planning nor independent review/publication authority.
Independent Gate A challenge (`html_boundary_challenge`) passed after requiring
mixed-prose protection, partition separators, version-pinned continuation and
candidate protection at both merge sites. Final code review is separate.

## Conservative deterministic behavior

New optional admissions pin `html-inspection:v0.2`; Runtime/programme envelopes
remain unchanged. Execution passes `InspectRequest.extraction_version:v0.2`.
Absent opt-in uses the original parser and original candidate-merge behavior.

The new stdlib parser retains visible content outside `main` as well as inside it.
It moves only link-dominated, unprotected structural regions after other text:
at least three links and 50% linked visible characters for navigation regions;
70% for header/footer/aside regions (including equivalent navigation/banner/
contentinfo roles). Article/main regions, including declared roles, protect their
contents. Non-link-heavy navigation prose remains in its original position.
All deferred text remains inspectable. This is structural priority, not a claim
that other text is irrelevant. Script/style/noscript/template remain excluded.

Text order remains stable within each priority. Newline separators prevent source
phrases on opposite sides of a moved region being concatenated. Inline text nodes
are not padded with invented spaces: numerical fragments such as `1<span>.5</span>`
remain `1.5`. Pre/code whitespace, table-cell separators and list/block boundaries
are retained. Hostile visible source instructions remain untrusted source content;
extraction does not turn them into instructions, authority or evidence acceptance.

Headings and links are structurally prioritized before existing 50/300/20 output
limits. Exact section lookup considers all parsed headings, including legitimate
sections outside the displayed menu. Locators still require existing URL/privacy/
rights admission and remain non-evidence. No new source fetch is introduced.

New inspection navigation receives optional structured `navigation_locator:true`
attribution. It does not overwrite a same-URL candidate. At both context merge
sites, the existing 40-candidate bound prioritizes discovery/other established
leads, filling remaining slots with navigation. A later discovery hit clears the
navigation-only attribution. Selection is deterministic, not LLM ranking.

## Fidelity, persistence and continuation

Offsets address the **versioned extracted Unicode text**, never raw HTML byte
positions. Changed whitespace/order legitimately changes new passage digests and
observation IDs. The existing digest/reference algorithms are unchanged. Result,
source permit and inspection window carry the optional extraction version so
passage coordinates remain attributable through retention/checkpoint reload.
Legacy fields serialize identically when the version is absent. No historical
observation, permit, receipt, digest, grant or operation identity is rewritten.

The extraction version participates in normalized inspection-attempt identity:
different coordinate systems cannot be mistaken for the same window. Existing
rights, redirects, robots, privacy and financial gates remain binding. Failed
menus still carry Correction 1 dependencies, never observations; its 12,288-byte
cumulative feedback bound and omission/deduplication rules are unchanged.

Legacy snapshots remain accepted and cannot inherit the new component from a
version envelope. Old requests retain omitted additive fields, the old extraction
and old post-tool/checkpoint projection; ambiguous paid operations remain fenced.
No database migration or new store is needed. Rollback requires a reader that
understands newly admitted v0.2 records; blindly reverting to an older binary is
not a supported downgrade. Keep v0.2 available for admitted executions even if
new-admission selection is reverted. Never reinterpret old offsets using v0.2.

## Scenario / test / evidence matrix

| Scenario / prohibited outcome | Deterministic evidence |
| --- | --- |
| Navigation consumes passage/menu/locator capacity | `test_original_navigation_displacement_and_new_selection_before_limits`: paired legacy/new fixture; measurement, article section and study link accessible |
| Restricting extraction to main loses evidence | `test_article_outside_main_and_qualifications_survive`: main/article/role/main-less variants, before/after qualifications |
| Code, numerical fragments, tables or caveats corrupted | `test_tables_lists_code_and_hostile_source_are_faithful_not_instructions`, article variants |
| Tag-only suppression loses prose in navigation | `test_prose_navigation_is_not_indiscriminately_discarded_or_moved` |
| Moved regions create joined claims | `test_moved_regions_do_not_splice_separate_claims` |
| Legitimate section beyond menu cannot be inspected | `test_many_legitimate_sections_support_exact_lookup_beyond_menu` |
| Malformed/deep/void markup crashes or recurses | `test_malformed_deep_and_void_html_remains_bounded_and_deterministic`: 5,000-deep and unmatched-tag input |
| Offsets, digests, refs or retention attribution diverge | `test_offsets_digests_provenance_and_coordinates_are_reproducible`, `test_versioned_html_permit_and_observation_survive_session_reload` |
| Navigation overwrites/evicts leads on inspect or later search | `test_inspection_then_discovery_keeps_leads_and_versioned_coordinates`: real three-step execution, checkpoint serialization, legacy/new paths and exact action counts |
| Old admissions silently change semantics | optional-admission test, paired legacy tests and original `test_inspection_feedback_legacy.py` request digests |
| Correction 1 metadata becomes unbounded or unauthorized | selected-menu/budget fixture; `test_inspection_metadata_storage.py` runs both extraction versions through SQL permission race, expiry/revocation, owner, checkpoint/model-release and immutable receipt checks |

Commands: `python -m pytest tests/unit/test_html_content_selection.py
tests/unit/test_html_research_execution.py tests/unit/test_inspection_feedback.py
tests/unit/test_inspection_feedback_bounds.py tests/unit/test_inspection_feedback_legacy.py -q`;
run the named PostgreSQL modules with a fresh isolated `PIB_TEST_POSTGRES_DSN`;
`python scripts/verify.py fast --part python` on Linux. Exact commit, final results
and independent review outcome belong in the delivery report.

Local focused verification: 64 Research/HTML/acquisition-feedback/gap-recovery
tests passed; 69 tests passed on fresh isolated PostgreSQL, including both
extraction versions at the failed-menu authority boundary, successful permit
reload, checkpoint/Runtime ambiguity and financial accounting. Ruff/format and
Linux-targeted mypy (292 sources) passed. The broad native Windows pass exposed
one test-double signature mismatch for the new optional discovery keyword; the
fixture now explicitly asserts the unchanged legacy setting and its suite passes.
Final fresh-clone FAST and independent exact-head review are recorded at delivery.

## Overhead and limitations

No added LLM calls, tool actions, research allowances, dependencies, workflows or
tables. Candidate and locator counts are unchanged. Optional versions/attribution
add a few bytes per record; transformed passage lengths may differ. Parser event
storage is bounded by the unchanged one-MB acquisition cap, not by section-menu
size. Stack/tag indexes avoid recursion and repeated deep-stack scans; content is
processed once and rendered once.

One local synthetic measurement (Python 3.11, wall clock without tracing; separate
tracemalloc pass, not a production guarantee):

| Input | Legacy time / peak | v0.2 time / peak |
| --- | --- | --- |
| 546,740-byte page with 10,000 navigation links/headings | 191 ms / 1.71 MiB | 235 ms / 12.14 MiB |
| 440,005-byte page with 40,000 nested blocks | 283 ms / 0.37 MiB | 333 ms / 11.46 MiB |

The memory increase enables selection before caps and deterministic coordinates;
it is not a model-context increase. No live latency/cost or usefulness claim is
made. JavaScript-rendered text, PDF and remote source limitations are unchanged.
Nonsemantic markup may still place navigation first. Legitimate material in a
link-dominated outer header/footer can move later; main-protected navigation can
still consume a window. A page consisting only of navigation keeps it. Many
legitimate sections/links remain bounded; omission is not evidence of absence.
Malformed markup is handled deterministically, not by a browser DOM repair engine.
An unrelated outer closing tag cannot expose content within an unclosed hidden
region; explicit regression fixtures cover template/noscript/script/style.
These limitations favor retained content over aggressive boilerplate removal.

Engineering fixtures span marine surveys, computation, measurements and generic
documentation rather than RAG/solar-specific rules. Real browser-first evaluation
of user fulfilment, independent review, latency and inclusive execution cost
remains separately authorized acceptance work.
