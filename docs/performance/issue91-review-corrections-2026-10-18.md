# Issue 91 independent-review corrections

The historical [independent review](Issue91_Independent_Review_2026-10-18.md)
is preserved byte-for-byte, SHA-256
`6a0508b7e75203e3ad998f069e38e68f33df648fd7faab98199ce0cd92efa092`.
It reviewed `d64a39e7751ab7f65b751515801967652ef52bb9` and remains CHANGES
REQUIRED. This report is an author correction report, not independent acceptance.

## Corrections

| Finding | Correction and regression |
| --- | --- |
| Major: evidence files | Private run directory and operator/UID 10001 Linux ACL; Windows private DACL. Descriptor-relative NOFOLLOW I/O on POSIX; pinned Windows ancestors and reparse rejection. Reject symlinks, hard links and nonregular files; atomically replace reports. Regressions cover leaves, parents and a POSIX parent-swap race. |
| Major: ingress collision | Both networks are preflighted before build/Compose. A mocked foreign ingress proves no mutation is dispatched. All preexisting expected names are refused, including same-run names, because boot is single-attempt. |
| Major: resource identity | Typed receipt sections, allowlisted keys, complete IDs, exact inspected-ID agreement; volume creation/driver/options/scope/mountpoint/status receipts reject changed or unsupported backing. Regressions cover each attribute and malformed references. |
| Minor: case | Only Windows drive and Desktop-translated paths are case-folded; Linux paths retain case. |
| Minor: interruption | fsynced sibling/atomic replacement preserves the last valid manifest. Cleanup interrupted after removal stops without guessing; manual reconciliation remains an explicit operator decision. |
| Minor: diagnostics | Incremental capped subprocess collection, safe browser summary, sanitized errors/no snapshots, locked strict timing cap, bounded no-follow JUnit and pre-invocation UNKNOWN/caught TIMEOUT outcomes. |

The initial new regression run at the original implementation had **13 failed,
1 passed**; the original 30 controls passed. Before Docker mutations, additional
synthetic checks reproduced missing/short/foreign receipt acceptance, inspected-ID
disagreement, ingress mutation ordering, Linux case folding and timing overflow.
After correction the Windows focused run has **66 passed, 4 POSIX-only skipped**.
Focused Ruff/format, mypy over 198 production files and TypeScript/Vite build pass.
Final candidate lifecycle evidence must be attributed separately to its exact HEAD.
The first candidate's documented direct-script invocation exposed an import-path
regression before any build/start. It was fixed with an explicit script entrypoint
and a subprocess regression. Its two unstarted manifests remain as failed-attempt
evidence; they are not reused or relabelled as final-candidate manifests.
At candidate `e866d5b`, both TEST stacks booted; the HTTP witness and browser
journey after worker kill/start passed. Linux controls had 68 passes and one
failure because the image omitted the Compose template consumed by an original
control test. The image now includes that frozen, synthetic template. Failure
output is retained, and final verification uses fresh stacks at the next candidate.
Candidate `fba9287` passed 70 Linux controls, 66 Windows controls (four POSIX-only
skips), two live host-isolation tests, both HTTP journeys, the post-restart browser
journey and guarded disposal. A subsequent explicit type check of the TEST files
(outside the normal web build's include list) found an invalid `TestInfoError`
property assignment. Sanitization now removes all own error properties before
adding a fixed message, also covering nested causes and thrown values. Final
candidate verification is repeated after this correction; the earlier evidence
is not relabelled. Docker mount arrays are compared by unique destination because
inspection order can vary; complete original mappings remain in the receipts.

## Verification interpretation and limits

The restart witness establishes readiness and successful **new work after worker
restart**, not recovery of interrupted in-flight work. No expanded recovery scope
is authorized here. Network isolation is scoped: gateway has an egress-capable
interface; it is not universal network confinement.

Volumes expose no universally reliable immutable UUID. Available attributes can
detect many replacements but cannot prove nonreplacement when all observed values
match. A hostile Docker administrator or trusted-writer compromise remains outside
the guarantee. Image IDs are local identities, not registry provenance attestations.
Linux host ACL provisioning requires installed ACL tools/libacl; unsupported hosts
fail closed. Windows Desktop Linux coverage does not establish Linux-host ACL
deployment acceptance. No new Python/npm dependency or production behavior changed.

The final verification handoff records exact HEAD, context/image/dependency hashes,
Windows and Linux controls, two-stack identities, HTTP/browser/restart outcomes,
peer-preserving disposal and read-only DEV comparisons. Raw artifacts stay outside
Git in private operator temporary storage; no credentials or raw payloads belong
in this report. Earlier implementation evidence in `issue91-findings-v0.1.md` and
the old PR draft is historical and is not final-candidate verification.

No broad regressions, load/stress, WSL configuration changes, paid operations,
hosted CI, push, PR or merge occurred in that correction cycle. Its handoff left
independent delta/platform/security review pending. The subsequent
[owner decision](issue91-integration-preflight-2026-10-18.md) accepts the six
corrections for PR preparation and explicitly commissions no further independent
review cycle. This is an owner decision, not a new independent approval. GitHub CI,
explicit hosted-spend authorization and final owner merge approval remain required;
no unresolved material security failure or unsupported configuration is waived.
