# BRV-REST-web-freshness — actual response observations

Started: 2026-10-10T09:42:47.080381+00:00; elapsed 1420.85 ms.
HTTP: 200; transport error: None.

This record describes a real single invocation. Returned titles, URLs, dates and
excerpts were not retained: account-specific storage permission is unconfirmed
and standard Brave terms §3(b)(i) restrict durable search-result storage.
Raw response content existed in memory only. Hashes cannot recover discarded text.

## Returned web

Observed 3 entries.

| Rank | Title present | Date fields present | Snippet chunks | Fields |
| --- | --- | --- | ---: | --- |
| 1 | True | age, page_age | 0 | age, article, description, extra_snippets, family_friendly, is_live, is_source_both, is_source_local, language, meta_url, page_age, profile, subtype, thumbnail, title, type, url |
| 2 | True | age, page_age | 0 | age, article, description, extra_snippets, family_friendly, is_live, is_source_both, is_source_local, language, meta_url, page_age, profile, subtype, thumbnail, title, type, url |
| 3 | True | age, page_age | 0 | age, description, extra_snippets, family_friendly, faq, is_live, is_source_both, is_source_local, language, meta_url, page_age, profile, subtype, title, type, url |

## Interpretation and limits

See REPORT.md for investigator-authored comparisons across these exact calls.
Field presence and result counts establish response representation only.
No original source page was fetched by this workbench. A returned age is provider
metadata, not independent confirmation of publication or factual freshness.
Provider invoice cost is unverified; the full reservation remains held.
