# Issue #161 independent review and correction

8 November 2026. PR [#162](https://github.com/suyog19/personalized-information-brief/pull/162)
targets `main` at `6bd56d99121fd0d637e42227833a322845be5ac2`.
Original reviewed HEAD: `2fada5d76f81bee4af427e81df00283c2da0634c`.
The commit introducing this record contains the corrected implementation.

## Review method and findings

At the owner's explicit request, two separate reviewer agents independently
inspected actual source and tests, without writing implementation changes:
`/root/product_review` (Product/Platform) and `/root/privacy_review`
(security/privacy). Both inspected the original revision, then the corrected
working tree. Their review is distinct from author self-review and does not
constitute a human GitHub approval or formal owner acceptance.

| Finding | Original evidence | Disposition |
| --- | --- | --- |
| Major: owner omitted from ordinary need-card links | Two owners with the same tracking reference and blank user filter generated the same URL. Subsequent requests could combine owners and select the wrong title/journey/original. Both reviewers independently confirmed this; Product/Platform executed the source-derived link expression. | Corrected: every need/journey card carries its actual user via `record_user`; server requests map it into the existing user selector. Global user/search filters remain separate. Breadcrumbs, calls, pagination and originals retain selected identity. |
| Minor: journey-list header falsely said title unavailable | The UI compared a tracking reference to journey cards' runtime-run references, even though correctly scoped titles were present. Product/Platform executed the actual title projection against journey data. | Corrected: journey metadata resolves within the selected user scope and view. |

The correction also blocks ambiguous ownerless legacy deep links. A full-filter
`ambiguous_owner` signal detects another owner even beyond the first event page;
the UI suppresses titles, calls and originals until explicit selection. Conflicting
global and selected users are refused before fetching. This addresses the generic
identity-loss class without changing IAM grants, migrations, production config,
capture policy, lifecycle authority, dependencies or ordinary USER APIs.

## Independent re-review

Both reviewer agents confirmed the original Major was closed in actual source.
Product/Platform also confirmed the Minor title correction. Each independently ran
`npm test -- src/ExecutionTraceAdmin.test.tsx`: **21 passed**. Neither identified
an additional confirmed Critical/Major defect. Recommendations were explicitly
conditional on final committed source and required CI/browser results.

Security/privacy independently inspected the unchanged ADMIN check, exact stored
tenant selection, actual Admin audit actor, owner/canonical-version title join,
shared financial/gap selection, stored-owner lifecycle locks and
`pii.llm_trace_live` protections. It inspected existing cross-owner serving-role
expiry, erasure, consent, source-rights and restore fixtures.

## New adversarial verification

- UI unit test: start with A then B cards sharing the same reference and blank
  global filters; select B, resolve B's journey title, open only B event IDs and
  originals, and verify root navigation restores the blank global filter.
- Browser test: actual Explorer traversal across identical references, B's
  distinguishable title/run/original, Back/Forward and authenticated refresh;
  asserts all selected-record requests target B and only B artifact IDs are read.
- PostgreSQL test: 101 events from A precede B's event with the same reference;
  first event page contains only A, but ambiguity is reported for the full set.
  Explicit user selection returns only that user's run and clears ambiguity.
- Unit tests: ambiguous legacy deep links and conflicting selected/global users
  do not render a call/original or infer another owner's title.

Local correction evidence: 21 focused UI tests, 9 discovery PostgreSQL tests,
the full five-module PostgreSQL trace collection (**41 passed**), the full web
collection (**194 passed**), both TypeScript/Vite builds and **12 browser tests**
pass; Ruff/format and Linux-target mypy pass. Commands are the baseline report's
same collections, with the added adversarial cases included.
Original baseline evidence and limitations remain in the
[implementation report](issue-161-admin-explorer.md).

PR creation is deliberately draft while corrections finish. The repository's
Foundation gate rejects drafts by design; that initial draft failure is not a
test regression. The corrected ready-for-review head must pass its own Foundation
and applicable PR-triggered checks. No acceptance gate is removed or weakened.
GitHub collaborator review requests are separate from these completed agent
reviews. Merge and deployment remain subject to the owner's explicit approval.

## Required CI bootstrap dependency

Ready-head run [42468168995](https://github.com/suyog19/personalized-information-brief/actions/runs/42468168995)
on `c04fa50f028a350d74cf2efbf706c5717a179cfd` passed hosted Fast Python,
Fast Web, onboarding and the eight-user cohort. PostgreSQL, Runtime and Recurring
partitions failed **before tests**, in the unchanged `start_runtime_tests.sh`
download of pinned Dapr v1.18.4 archives/checksums: curl exit 22, HTTP 504 through
all existing retries. The Foundation gate correctly rejected those failures.
This is an evidenced shared acquisition failure, not a product-test regression.

Official release metadata confirmed the assets exist. The direct checksum URLs
also returned 504 in a separate local probe. Both author and independent
Product/Platform reviewer verified the same official checksum asset is available
through GitHub's public release-asset API using `Accept: application/octet-stream`.
The [official asset API](https://docs.github.com/en/rest/releases/assets?apiVersion=2022-11-28#get-a-release-asset)
supports that route without new credentials or permissions.

The isolated dependency correction keeps direct acquisition first and adds an
official API fallback only after acquisition failure. It validates stable,
non-draft tag v1.18.4, unique exact permitted filename, positive integer asset ID
and official Dapr API origin. Requests are HTTPS-only with bounded timeouts and
retries. Existing mandatory `sha256sum --check` before extraction is unchanged;
checksum mismatch never triggers another acquisition route. No runtime upgrade,
software package, mirror, token, IAM grant, migration or production configuration
change is introduced. If both official routes fail, bootstrap remains failed.

Fourteen deterministic tests exercise actual Linux Bash with fake transport,
including the production bootstrap download/check/extract block and negative
checksum case. Author and Product/Platform reviewer each ran them in an existing
Python 3.11 Linux container with read-only checkout and **network disabled**:
**14 passed** each. Security/privacy independently inspected the implementation
and tests. Both reviewers found no confirmed Critical/Major defect and accepted
the narrow dependency correction, subject to final-head hosted CI.

A live invocation of the actual helper also recovered the pinned daprd checksum
after direct-route 504 and returned the expected official checksum file. No paid
PIB provider call was involved. The old failed jobs were not blindly rerun; the
corrected source head receives the required PR-triggered verification. Full latest
head results remain in PR #162 so recording CI does not itself trigger another run.
