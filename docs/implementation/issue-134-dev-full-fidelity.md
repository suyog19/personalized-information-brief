# Issue #134 DEV full-fidelity correction

Baseline: `c4cb9f157be37f0feb1c34906a7b7c9cba010cd0` on draft PR #136.
The owner's 4 November 2026 correction supersedes the earlier approved blanket
thinking, credential-pattern, privacy-schema, post-response veto and passage
display withholding for isolated DEV originals. See the
[v0.2 diagnostic contract](../contracts/dev-llm-execution-trace-v0.2.md).

## Impact and implementation

- Capture actual serialized HTTP request bodies, rather than JSON representations
  of SDK arguments. Retain original response bodies before any parse/validation.
  Authentication headers and transport credentials are never recorder inputs.
- Remove diagnostic content screening, privacy-schema exclusions, post-response
  veto hooks and the outward-product passage-display fence. Keep normal PIB policy
  errors, independent judgments and known fees unchanged. Returned encrypted
  thinking is preserved as opaque bytes, not decrypted.
- Separate business eligibility from retention: normal generation/revision,
  stale/cancelled state and supersession no longer erase diagnostic history.
  Explicit deletion, withdrawal, expiry, source-rights withdrawal and restore
  remain enforced. Additive 0055/0056 preserve historic migrations and enforce
  narrow application privileges after bootstrap grants.
- Bind erasure counters before execution. Authoritative owner mutation statements
  record delete/clear/withdrawal counters atomically; conversation removal records
  an explicit marker. This is necessary because an optional cleanup function can
  fail before advancing its own cached epoch. Failed cleanup does not block PIB,
  while the authoritative counter still denies old and buffered trace copies.
  Existing expiry purges inaccessible payloads later.
- Keep centralized failure isolation, outer-scope buffering, executor processing,
  exact owner correlation, read-only financial projections and no paid replay.
  The UI preserves exact downloads of non-UTF-8 bodies and does not offer lossy
  decoded text as an exact copy.

No DEV data/schema, deployment, merge, production logging policy, provider call or
financial reservation was changed. Only disposable synthetic PostgreSQL fixtures
were used. This is an engineering candidate for owner review, not live acceptance.

## Verification and review

Final-head results and independent review are recorded on draft PR #136. Coverage:

| Check | Result |
| --- | --- |
| Focused capture, deadline and failure-isolation tests | 43 passed; 9.08 s |
| Unit suite / evaluation suite | 3,447 passed, 83 platform skips, two existing serializer warnings; 112.48 s / 20 passed; 2.06 s |
| Affected isolated PostgreSQL / conversation / source suites | 44 passed; 191.56 s |
| Frontend tests | 172 passed across 15 files |
| TypeScript / Vite build | Passed |
| Chrome / PostgreSQL trace boundary | One passed; 7.4 s |
| Ruff / format / mypy Linux target | Passed; 1,563 Python files / 302 source files |
| Populated synthetic upgrade 54 -> 56 | Original bytes/event preserved; bootstrap privileges remained narrow |

Python commands use `.venv-ci/Scripts/python.exe` (3.11). Targeted unit command:
`python -m pytest tests/unit/test_execution_trace.py tests/unit/test_execution_trace_deadlines.py tests/unit/test_dev_trace_fidelity.py -q --tb=short`.
PostgreSQL coverage runs `test_dev_trace_retention.py`, all three existing
`test_execution_trace_*` integration modules, conversation execution/conversation,
personalization consumption and global-source storage tests with importlib mode.
Frontend commands: `npm test -- --reporter=dot`, `npm run build`, and
`npm run test:browser -- execution-trace.spec.ts`.

- Byte-for-byte comparisons with independent OpenAI/Anthropic HTTP transports.
- Valid responses, malformed success envelopes, non-UTF-8 bytes and HTTP errors
  retained even when the existing adapter raises. SDK error types are left intact.
- Thinking/redacted-thinking, sensitive-looking payloads, privacy-admission schemas
  and post-response privacy rejection retained without accepting them into PIB.
- Serialization/hash work outside provider deadlines, unchanged one-attempt
  settlement/replay, processing/write/settings/flush fault injection and no late
  worker persistence.
- Ordinary generation mutation preserves originals; delete/clear/withdrawal and
  restore deny them. Missing cleanup-function injection proves PIB owner actions
  still succeed while old and buffered data remains unreadable and expiry purges it.
- Existing owner/ADMIN denial, exact correlation/cardinality, source deadlines,
  protected application privileges, Chrome download and frontend behavior.
- Parentless background privacy admission (positional and keyword calls), cached
  admission without another model call, and legacy separate privacy/sanitizer
  instances sharing the same centralized recorder.

Deadline measurements inject 0.3 s serialization/hash work around 0.15 s provider
and 0.2 s enclosing execution limits. The result, one attempt, financial settlement
and replay remain unchanged; a blocked worker also permits concurrent execution.
These are deterministic timeout-isolation measurements, not throughput benchmarks.

An early retention predicate caused PostgreSQL JIT/planning to exceed the bounded
diagnostic write timeout. The final predicate materializes its dependency set once
and disables JIT locally for that diagnostic function; business query settings are
unchanged. The final fresh-schema run, not that failing intermediate, is the
verification candidate. No timeout ceiling was raised to hide it.

Provider documentation reviewed: [Anthropic thinking guidance](https://platform.claude.com/docs/en/docs/build-with-claude/extended-thinking).
No provider-wide restriction on retaining returned thinking was established.
Unavailable hidden reasoning cannot be captured; encrypted blocks stay encrypted.
Source-specific contractual restrictions remain subject to their actual terms;
PIB acceptance/display flags are not presented as proof of a legal prohibition.

Remaining limits: no real-IAM/paid-provider acceptance, installed DEV upgrade,
populated disaster restore, fresh-clone readiness or new Dapr/FULL hosted run.
Capture can still have explicit operational gaps, and threads do not isolate host
resource exhaustion. Historical missing/withheld bytes are not reconstructed.
Raw diagnostics may now contain rejected/sensitive content, making existing owner
access, private storage, audit, retention and independent backup controls essential.
Erasure counter identity rows remain as monotonic metadata tombstones; deleting or
decreasing those counters is denied. Schema and API/worker upgrades must be
coordinated so owner mutations write the new authoritative counters. Mixed old
application writers are not an accepted deployment mode for this candidate.
No public sharing or production-policy approval follows from this DEV correction.

## Final hosted readiness follow-up

See [migration correction and stopped-writer deployment procedure](issue-136-merge-readiness.md). Append-only0057 preserves historical denial after failed cleanup on populated legacy schemas. Final hosted results and exact-HEAD independent review are recorded in PR #136. No deployment was performed.
