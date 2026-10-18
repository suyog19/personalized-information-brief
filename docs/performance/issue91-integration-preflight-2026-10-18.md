# Issue 91 final PR preparation and integration preflight

18 October 2026. Implementation/evidence revision:
`fe0407b06586950f99a6407aa33866ef08fc4c9f` on
`feat/issue91-isolated-test-diagnostics`. The original preflight changed documentation only;
its documentation commit was reported separately. The subsequent owner-authorized
onboarding correction changes only the raw-byte guard, exact-file metadata, focused
tests and readiness notes. No rebase, branch merge, further independent review,
Docker operation or unrelated completed suite rerun is part of this work.

## Owner decision and supported scope

The owner explicitly accepts the six documented corrections as sufficiently
verified for PR-preparation purposes and directs that no further independent
review cycle be commissioned. Proceed toward controlled integration subject to
GitHub CI and final owner merge approval. This records the owner's decision; it is
not a new independent approval and does not change the original review's CHANGES
REQUIRED disposition. It does not waive an unresolved material security failure
or authorize unsupported configurations. The
[original review](Issue91_Independent_Review_2026-10-18.md) and all retained
correction evidence remain unchanged.

The supported operating workflow is the demonstrated Windows host with Docker
Desktop Linux containers. Linux filesystem controls have container test evidence;
**Linux-host ACL provisioning was not live-verified and is unsupported in this
milestone**. Docker volumes lack a universally immutable UUID; attribute comparison
does not guarantee detection of all replacements. Successful new work after worker
restart does not establish recovery of an interrupted in-flight durable operation.

## Preserved verification and scope

The final evidence index under
`%TEMP%/pii-issue91-delta-20261018-115901/final/index.json` binds 21 artifacts to the
implementation revision above. Every indexed file's size/hash was rechecked
without rerunning the tests; zero mismatches. Both retained manifests are disposed
with empty container/network/volume receipts and fingerprint the same implementation
revision. Per-stack evidence remains beside those manifests; the final index lists
their exact local paths. Raw evidence stays private, outside Git.

Preserved results: 70 Linux controls; 66 Windows controls plus four POSIX-only
skips; two host-isolation tests; two HTTP/durable journeys; owned worker kill/start,
readiness and subsequent browser journey; actual container/network/image/volume,
Dapr app/state and PostgreSQL/canonical ownership; partial retain simulation;
peer-preserving disposal; unchanged selected DEV identity/catalog receipts; and
Ruff/format, mypy, frontend build and explicit TEST-file TypeScript checks. These
are fixture control-path evidence, not real-model/IAM quality or production readiness.
The [correction report](issue91-review-corrections-2026-10-18.md) maps all six findings
to fixes. No production `src/`, historic migration, frozen evaluation partition,
Cluster 4 safeguard or Cluster 5/PR #90 file changes occur in the #91 diff.
The unrelated atlas edit is excluded and remains uncommitted.

Review SHA-256 in the checkout, Git and private evidence:
`6a0508b7e75203e3ad998f069e38e68f33df648fd7faab98199ce0cd92efa092`.
Both final source-context digests:
`5d75587a3e9b354ec59c7ede8b5684db736bcc78945b2eb1e707563f33ed51bf`
(302 consumed files). Both 49-package inventory digests:
`43d963a8748179e5131105e365078d4b518fa452061e4ad4897ef20f55e67f81`.
Dirty attribution includes the unrelated atlas edit; consumed implementation files
are at the stated revision. No live evidence is relabelled as the later docs tip.

## Integration compatibility

`git fetch origin sj-integrated` resolved the remote target to
`b3eceb32e1ccaa43ee196fcbb2d36770d8b19756`, the supplied PR #93 merge for Issue #92.
The merge base is `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`. At implementation HEAD,
the feature has seven unique commits and the target has four. Neither tip contains
the other; the feature history has not been rewritten or reconciled by merging.

Issue #92 adds 14 files only under `docs/quality/`, `scripts/quality/` and its own
unit-test module. Intersection with #91's changed paths is empty. A three-tree
`git merge-tree <base> <feature> <target>` simulation reports no conflicts and does
not alter branches, index or working files. The 16 distinct declared SHA-256
references in the accepted registry/NFR inputs match the prospective combined
files. The validator checks declared references and does not enumerate unrelated
tests; #91's new controls do not invalidate coverage or silently become mapped
scenarios. Its report input hashes do not include #91's modified documentation.

Issue #92 changes no workflow, CI router, verification wrapper, production contract,
shared fixture, launcher or dependency declaration. Its own unit module will join
the existing FAST Python job; its validator remains host-side read-only tooling,
not an added TEST runtime stage. No #92 file or pinned reference needs modification.
Compatibility is supported by ancestry/path/reference checks, not a claim that a
combined-tree regression or live TEST-stack run was performed.

## Historical onboarding blockers and authorized raw-byte correction

The existing onboarding guard was run because the preserved review and newly
prepared documentation have not previously received this gate. It exits 1 with
**nine broken local editor links**, all in the unchanged historical review.
The workflow's exact committed-diff formatting check exits 2 with **92 whitespace
notices**, also only in that byte-preserved CRLF review (including its original
Markdown hard breaks). These are predictable onboarding CI failures, independent
of Issue #92 compatibility and the six owner-accepted safety corrections.

At that preflight, PR readiness was **BLOCKED** pending a preservation-compatible
metadata correction. The owner subsequently authorized the narrow correction
without another independent review. The historical nine links and 92 whitespace
notices above remain recorded; the historical review itself is never rewritten.

The original proposal (historical, not applied) was:

1. Register only this immutable review in the existing
   `copied_document_links` map in
   [onboarding scan metadata](../../scripts/onboarding-scan-review.json), using its
   newline-normalized SHA-256
   `b4374e915bd142bf6d1304d44658ef61973845942a27b002fe27cc157c35c906`
   and explaining that the absolute editor locators are historical, not portable
   checkout links. This existing mechanism continues all credential-pattern checks
   and rejects a changed document digest; no broad link-check exemption is proposed.
2. Amend only the review's existing [.gitattributes](../../.gitattributes) entry to
   `-text whitespace=-blank-at-eol,cr-at-eol`, retaining its bytes while recognizing
   original CRLF/hard-break formatting. A command-only, file-scoped simulation of
   that whitespace handling exits 0. No global whitespace-policy relaxation or
   history rewrite is proposed.

The complete proposed patch is preserved privately at
`%TEMP%/pii-issue91-pr-preflight-20261018/proposed-onboarding-preservation.patch`.
`git apply --check` on that patch exits 0; it has not been applied. The companion
`preflight.json` records the target/implementation revisions, preserved evidence
checks, failure counts and proposed unapproved CI allowance.

The normalized proposal failed a focused byte-preservation regression: CRLF-to-LF
modification retained the normalized digest and incorrectly passed onboarding. That
failure is retained under `%TEMP%/pii-issue91-onboarding-scope-20261018/`; it is not
relabeled as a success.

The owner then explicitly authorized SHA-256 over raw bytes. The applied correction
registers only the exact review path with `raw_sha256` equal to
`6a0508b7e75203e3ad998f069e38e68f33df648fd7faab98199ce0cd92efa092`.
It does not use the normalized digest for this review. The scanner verifies raw
bytes before text decoding; changed bytes, including line endings and invalid UTF-8,
fail closed. Existing registrations retain their normalized digest behavior and all
ordinary link/credential checks. The exact-file Git whitespace attribute preserves
the historical CRLF/hard breaks; it is path-scoped, while the onboarding raw-byte
guard rejects modified content at that path. No other file's whitespace policy changes.

Focused validation: **16 passed**, including the five existing scanner tests,
changed LF/CR/content/whitespace/invalid-UTF8 rejection, exact-path rejection,
continued credential scanning, unchanged legacy normalization and exact-path-only
Git attributes. The original review and unrelated atlas edit remain byte-identical.
Only focused tests, onboarding verification, affected lint/format and diff checks
are used; no completed Docker/live or unrelated suite is repeated. PR preparation
is **READY** for the required hosted-spend authorization: onboarding verification
passes over 4,275 tracked paths and 1,127 relative links (40 copied-source links;
five reviewed non-secret patterns), and the affected/full-PR diff formatting checks
pass. These results do not authorize push, PR, CI or merge. No additional independent
review was commissioned.

## One ready-PR hosted CI proposal (not authorized)

Current target and feature workflow/router/wrapper contents are identical. The
actual #91 path scope selects Python, web and integration. A ready PR to
`sj-integrated` selects:

| Workflow / job | Configured timeout, minutes |
| --- | ---: |
| Foundation / verification scope | 2 |
| Foundation / fast Python | 5 |
| Foundation / fast web | 5 |
| Foundation / PostgreSQL/Dapr integration and browser | 20 |
| Foundation / Foundation gate | 2 |
| Onboarding / repository integrity | 3 |
| Total | 37 |

No path-filtered provider/atlas workflow matches this PR scope. The unrelated atlas
edit is not part of it. No new #92 workflow exists. The Foundation integration job
runs its existing integration/runtime and browser suites; it does not execute the
new opt-in two-manifest lifecycle. Its 20-minute deadline remains a risk, not a
passing forecast. No timeout or routing change is proposed.

Expected rounded aggregate usage remains **15-25 Linux runner-minutes**, a planning
estimate without a measured merged-tree hosted run. Proposed conservative allowance
is **43 Linux runner-minutes** (37 configured minutes plus six minutes of per-job
rounding/setup contingency), not a wall-clock prediction or platform-enforced cap.

GitHub's published standard Linux x64 overage rate, checked 18 October 2026, is
USD0.006/minute, with per-job minute rounding:
[runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing).
Expected compute is USD0.09-0.15; 43 minutes is **USD0.258**. No free/public-repository
allowance or account entitlement is assumed in this conservative proposal.

Proposed total authorization ceiling: **USD0.40** for one ready-PR cycle, including
USD0.142 storage/measurement contingency. This revises the older USD0.30 proposal
because the current artifact upload sets neither a byte cap nor retention days;
the former USD0.042 margin is not an unconditional storage bound. Published overage
rates are USD0.25/GiB-month for artifacts and USD0.07/GiB-month for cache, accrued
over time: [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
For scale, 100 MiB of artifacts plus 100 MiB of billable cache for 90 days is about
USD0.094, yielding USD0.352 with the compute allowance. This is an assumption for
planning; actual artifact size, repository retention and included storage are not
verified. No workflow setting or account budget was changed to impose a hard cap.

Before triggering CI, the owner must explicitly authorize spending and accept or
reconcile these storage assumptions. Another decision is required for extra pushes,
synchronize/reopen/ready transitions or reruns causing another cycle; FULL/manual
runs; more than 43 minutes or USD0.40; larger/longer-lived billable artifacts/caches;
workflow/timeout changes; a changed integration target requiring code reconciliation;
or any expanded paid/provider/deployment scope. A CI failure or timeout is preserved
and reported, not automatically retried. Final owner merge approval remains separate.

## Prepared handoff

The [final PR description](issue91-pr-draft-v0.1.md) is local only, targeting
`sj-integrated`. No code reconciliation is necessary on the fetched target. The
historical onboarding preservation blockers above are resolved by the authorized
raw-byte guard; explicit spending authorization is still required before push/PR/CI.
No further independent review is requested or represented as required by this owner
decision. All original review/correction evidence and residual limitations remain.
