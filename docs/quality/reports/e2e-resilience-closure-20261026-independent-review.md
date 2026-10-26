# E2E resilience closure — independent engineering review

26 October 2026. Reviewer: separate Codex review agent, independently examining
the implementation author's working changes. Baseline:
`58b09f1b5658c19df47fb88d3a8f5064df6dea6e`, branch
`fix/e2e-boundary-resilience`. The reviewed source hashes below identify the
uncommitted code precisely; they do not identify an independently accepted release.

## Scope and method

Reviewed the source diff and relevant contracts for Attention correction,
independent review, evidence membership, current authority/rights revalidation,
durable operations, resource/financial admission, capability-version compatibility,
failure projection and final-publication vetoes. Independently ran focused unpaid
unit controls and a concrete evidence-integrity counterexample. No paid/provider
calls, hosted CI, DEV mutations or historical evidence changes were performed.

## Findings and disposition

| Severity | Before correction | Final disposition |
| --- | --- | --- |
| Major | `src/pib/core/research.py` collapsed every ASCII whitespace run, accepting a supporting quote that moved `withhold()` inside an authorization block by changing Python indentation. This exceeded demonstrated harmless layout tolerance. | **RESOLVED.** Matching now normalizes CRLF to LF and caps LF runs of three or more at two LF. It preserves horizontal whitespace, indentation and single-line versus paragraph boundaries. Regression controls reject indentation, tab/space, horizontal-count and single-LF/paragraph changes. The retained-shaped SPACE+17-LF versus SPACE+13-LF case remains accepted without rewriting either original. |
| Minor | `src/pib/agents/research/attention.py` emitted `attention.correction.started` before checking the complete-feedback byte bound, then could decline without a correction model request. | **RESOLVED.** The started event follows feedback-size admission. The overflow regression observes requested/declined only and exactly two original proposal/review calls. |

The quote-policy containment also adds an opt-in
`ResearchReviewer(quote_layout=True)` supplement, selected by application-owned
`supporting-quote-whitespace:v0.2`, with a distinct prompt suffix. Legacy reviewer
instructions remain unchanged. The supplement distinguishes layout membership
from entailment, examines original source and quote, and preserves the independent
material-objection veto. Its capture tests verify original strings and versioned
guidance; a literal-data material objection remains WITHHELD even with ACCEPT.

Attention correction remains one bounded proposal/re-review attempt. The original
veto cannot authorize continuation. Only a corrected proposal receiving fresh,
full-context independent acceptance can form the committed Attention decision.
Critical/privacy objections and missing/foreign mandatory context remain blocked.
Distinct durable operation identities, unchanged atomic Runtime reservations and
current rights/context revalidation remain authoritative. No new agent, service,
framework, canonical authority or financial ceiling was introduced.

## Independent verification

Exact command, from repository root:

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit/test_attention_correction.py tests/unit/test_supporting_quote_whitespace.py tests/unit/test_capability_research_admission.py tests/unit/test_research_product_service.py tests/unit/test_brief_approved_qualifications.py tests/unit/test_discovery_metadata_recovery.py tests/unit/test_world_review_authority.py tests/unit/test_research_review.py -q --tb=short
```

Result: **162 PASS / 0 FAIL / 0 SKIP**, 1.52 seconds. These include the three
previous Composer-date, optional-metadata and World-authority controls, corrected
Attention scope/re-review and persistent veto, resource refusal, structural
whitespace rejection, original-string preservation and independent material veto.
These are deterministic control-path results, not real-model quality measurements.

Reviewed production source SHA256:

| Repository-relative file | SHA256 |
| --- | --- |
| `src/pib/agents/research/agent.py` | `15e20f87c2c0a44c12c71422c8fbf0c74d64bb7e93fabdc4757394f7ecb38201` |
| `src/pib/agents/research/attention.py` | `c2feeca2b20e09b33247cbae1bb588893512aa2bc99aea683264976f3f292d41` |
| `src/pib/application/attention.py` | `91c54bf6e973e69472e349c1b93ab5c94c226c129099a9067589d7b0155dd806` |
| `src/pib/application/research_capabilities.py` | `91820d8fb8b384cfe1651242f533614d254de16602131f0224c78090228e544b` |
| `src/pib/application/services/research.py` | `5b48c138597aac92bebc731ef5297ebcc9c64dc4ea7da8ed2b0a214aa30faaf1` |
| `src/pib/bootstrap/research_execution.py` | `bcc8d413dbbc82a896358d68029bbca3889dc4841283399c5a97d0fdd7fa6ffe` |
| `src/pib/core/research.py` | `ddc9d5728b119deaf412e3055e6b4fd138adc5f5dabd60ccc475726d1b37d04e` |

## Verdict and limits

**No remaining Critical/Major code findings in the reviewed stabilization scope.**
Both reported code findings are resolved. The final
`docs/contracts/research-sufficiency-v0.1.md` policy footer matches the narrow v0.2
implementation, original-source reviewer supplement and literal-data limitations.
No remaining blocking code/documentation finding was identified in this review.

Blank-line counts can remain semantically significant inside literal or structured
data. Bounded layout membership therefore does not prove semantic equivalence;
originals remain available to the binding independent reviewer. The fixture proves
that a material objection blocks publication, not that a real reviewer will detect
every such defect. The original historical Attention review is unavailable; its
six-finding/shared-caveat regression is constructed, not an exact historical replay.

This is independent engineering review by a separate Codex agent. It does not
replace the repository's five human capability review lanes, native/integration
closure evidence, financial readiness checks, live semantic evaluation or the
owner's manual browser/functional acceptance. It grants no deployment, paid-run,
merge or remote-publication authority.
