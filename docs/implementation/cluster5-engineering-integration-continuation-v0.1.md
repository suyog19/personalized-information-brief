# Cluster 5 engineering integration continuation v0.1

17 October 2026. The owner explicitly approves the eight-path formatting exception
and a separate **USD0.50 maximum for one ready-PR hosted verification cycle**.
This supersedes the two approval blockers recorded in the
[initial integration record](cluster5-engineering-integration-v0.1.md); prior failed
preflight and reviews remain preserved. No model/search allowance is transferred.

**Cluster 5 - Integrated for development; functional acceptance pending.**
This is the intended integration disposition, not a claim of a completed merge
before required checks pass. No semantic fix, prompt change, frozen expectation
change, model call or longitudinal study is authorized or performed.

## Exact byte-preserving correction

Only eight fully anchored paths are appended to `.gitattributes`, each with
`-text whitespace=trailing-space,space-before-tab,cr-at-eol`. This prevents newline
conversion, recognizes existing CRLF and preserves trailing-space/space-before-tab
detection. Existing rules and unrelated paths are unchanged. No frozen file is
rewritten, staged or normalized. Original working bytes equal committed bytes;
SHA-256 before and after is identical for each:

| Frozen path under evals/feedback-adaptation/ | Unchanged SHA-256 |
| --- | --- |
| calibration-manifest-v0.1.json | `954e28a3bdfe16c43f5895a225bb37da8a36b0be2d1467849a348d182b56b6be` |
| calibration-manifest-v0.2.json | `a1ce14b1555d0fc95474a28b5d10fc60694d3034557f90e2b81f26f62a8c6dbc` |
| calibration-review-approval-v0.2.json | `8cce8382a32f1e92a16738b66867455d20bcec89b1055c5f7b9d279963445b12` |
| development/calibration-v0.1.json | `d8205b4bf33938f4c79b1f74bf61e33833ffc0475d4a1f20dd79b7f4a511601f` |
| development/calibration-v0.2.json | `a1154d337fcf28c28237cc1852f8273de9a5ed91bac8cc5d43cbafc4784201ae` |
| development/research-recovery-v0.1.json | `afe51763890c77147d1b51bd20f8c98a83a4054be191890c4f70016305f552c9` |
| research-recovery-approval-v0.1.json | `d48ac2c9ae6e48cbdcfd3bc902276309689325a1e9ebb6cb1b4a0b226105ee0b` |
| research-recovery-manifest-v0.1.json | `445f450440ed1b302a2a44f5c8b6032b62b28d54fe8535c53d0eae5e5e664aec` |

Focused [independent correction review](cluster5-engineering-attributes-review-v0.1.md)
must approve the actual change and preservation before push/PR. The original
base-to-head onboarding diff check now passes locally with these attributes; staged
formatting and repository-integrity/link preflight must also pass before dispatch.
Broad previously passing implementation suites are not repeated. The prior independent
cross-boundary review remains applicable because production code, migrations, schemas,
workbook, prompts and tests are unchanged.

## One-cycle CI and merge controls

The complete feature diff selects FAST Python, FAST web and INTEGRATION plus Foundation
scope/gate and Onboarding. No FULL/manual dispatch, rerun or second paid cycle. No
provider credential is supplied to hosted CI. The private approval/usage record is
separate from the unchanged model ledger. Workflow timeout sum37 Linux job-minutes;
43 rounded/setup minutes at the documented USD0.006/minute is USD0.258 estimated
runner exposure, with margin to USD0.50 for artifacts/measurement. Actual included
minutes and invoice are unknown. Monitor run IDs, elapsed jobs and artifact size;
cancel unexpected work/stop if the ceiling is insufficient. Do not treat the ceiling
as measured cost or a platform-enforced cap.

Create one ready PR to `sj-integrated` only after the local correction gates pass.
Verify latest-head Foundation and Onboarding, routed job results, independent review,
exact source SHA and unchanged/up-to-date target. On any new required-check failure
or Critical/Major issue, stop without fixing/rerunning under this authorization.
Use normal merge without admin bypass or direct target push. Preserve the source
branch. PR URL, hosted job results, merge SHA and measured/estimated CI usage belong
in the actual final report after execution; none is predicted as already successful.

The unrelated atlas integrity work remains uncommitted and excluded. No change to
`main`, deployment, private records, financial ledger or functional workbook status.
Gate C NOT PASS; remaining cases unrun; Gate D blocked; integrated C5-BM unestablished;
C5-BE undemonstrated. C4 quarantine and authorization/privacy/CanonicalIntent/World/
publication safeguards remain intact. Model spend remains USD0.144314 settled,
USD0 unresolved/reserved, USD9.855686 remaining under the existing USD10 ceiling.
