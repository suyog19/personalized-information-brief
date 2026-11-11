# Browser-first knowledge entry ? 3 November 2026

The empty Knowledge page now offers **Add information**. It reuses authenticated
`POST /api/v1/knowledge/corrections`, the existing immutable owner statement,
generation/idempotency fences, independent privacy and semantic/Fidelity reviews,
and durable knowledge runtime. Explicit review-and-save submission authorizes
reviewed storage; it does not enable automatic learning or use consent.

Only the authenticated correction's pre-write `CORRECTION_PRIVACY_DENIED` veto is
mapped to HTTP422 / `KNOWLEDGE_PRIVACY_DENIED`. The UI explains that no knowledge was
saved, preserves the original statement, and does not automatically resubmit.
Other authorization denials remain opaque HTTP404. No denied prose or inferred
reason is returned. This distinguishes a known admission veto from a missing item;
it does not alter, retry or override that judgment.

No model prompt/schema, knowledge policy, canonical intent, retention, financial
admission, source right or independent publication authority changes. Synthetic
profiles still require normal admission; a successful fixture is not live quality
evidence. Two separately authorized DEV identities and matching nonempty source
access remain prerequisites for the browser A/B experiment. Local-only candidate;
no push/merge. Test and browser acceptance evidence is recorded separately.

## Focused verification

- `npm test -- --run src/Knowledge.test.tsx`:6 passed; `npm run build` passed.
- `pytest tests/unit/test_knowledge_product.py -q`:5 passed.
- `pytest tests/integration/test_product_knowledge_journey.py -q`:8 passed on
  retained disposable TEST PostgreSQL, including first CREATE with learning/use
  off and a pre-write privacy veto with no new run or knowledge mutation.
- `pytest tests/runtime/test_product_knowledge_workflow.py -q`:2 passed against
  real disposable PostgreSQL/Dapr, including worker crash/recovery and replay.
- Ruff check/format and mypy for the changed API passed.
- Independent privacy/authority review found no blocking issue. Its requested
  wording clarification, "No knowledge was saved," is included; metered receipts
  may still exist. No paid calls were used for these engineering checks.

Browser-first acceptance remains separate: a live profile and A/B pair must pass
normal authentication, explicit owner consent, privacy and financial admission.
