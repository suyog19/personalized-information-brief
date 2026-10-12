# Google Atlas isolated offline workbench

No Google execution is authorized. `dispatch_provider()` always rejects; no
credential acquisition or provider HTTP/SDK/CLI/MCP transport exists. Tests deny
network connections. Standard library only at runtime; Ruff/mypy are pinned dev
tools. No production PII import or prior evidence mutation.

Based on main independently of documentation PR
[#68](https://github.com/suyog19/personalized-information-brief/pull/68). Contract
subsets retain source URL/hash and transitive types. `proposed-cases.json` contains
proposals/placeholders/blockers, never executed request/response records. Discovery
checks validate names/types/enums, not natural-language required fields, oneofs,
backend compatibility, annotations, service constraints or provider acceptance.

The general failure class addressed is admitting expected costs/free quotas while
fan-out, retries, persistent resources and unknown outcomes remain uncontrolled.
SQLite serialized transactions reserve gross USD, credit USD, tokens, queries,
calls, byte-hours and pages before synthetic dispatch. Credits never offset gross
exposure. Holds never refund on failure. Identity drift, duplicate payloads,
concurrent writers, ambiguous outcomes, cap drift and ordinary history rollback
fail closed. An fsynced external head detects ledger truncation/divergence; an
attacker replacing both DB and head is outside this control.

Resource owner/identity/expiry are immutable. Reserve storage and cleanup before
creation; expired resources fence workload. Cleanup can continue after ambiguous
workload. Deletion submission is not absence: two distinct synthetic observation
IDs are required. Real execution needs independent cleanup process/identity and
provider absence/inventory/LRO observations; none is deployed here.

Readable owned synthetic outputs preserve file membership/hash linkage. Sensitive
keys, credential/email patterns and URL query/fragment/userinfo are redacted.
This scrub is not sufficient for arbitrary personal data or licensed grounding
outputs. Real evidence needs provider-specific rights admission and reviewed
projections. No fixture authorizes storing live grounded results.

## Current actual campaign

[First-pass closeout](FIRST-PASS-CLOSURE-v1.md) records the sealed historical
campaign, future capture safeguards and final documented gaps. No new phase starts.

[Execution v0.3](EXECUTION-v0.3.md) records the owner-approved coordinated $5
campaign, real generation/URL Context/File Search, shared ledger and independent
cleanup. The prior offline proposals below remain dated and unchanged.
The [final account meter](ACCOUNT-METER-v0.3.md) is an append-only follow-up.

## First proposal, not authorization

The dated proposal below is preserved. The current proposal is
[first-tranche readiness v0.2](READINESS-v0.2.md), with an isolated Free-tier key,
owned URL/File Search basket, separate integrity manifest and zero workload authority.

`first-plan.json` proposes a **$5 gross USD ceiling**, assumes **zero credits/free
quota**, selects two Gemini 2.5 Flash grounded prompts, one owned public URL request,
one owned 2-KiB indexed file and one file retrieval, with 30-minute cleanup lease.
Four generation holds at $0.50, indexing $0.01 and cleanup/contingency $2.99 total
$5. Worst-context grounded-request list-price estimate: $0.3521328. Refresh model
limits/tariffs before approval. Internal query maximum, actual account eligibility,
output rights and exact identity bindings remain blockers. This is not a proven
provider-enforced global $5 cap. Authorized workload: **$0**.

Cloud/Workspace/website/RAG/Maps/managed research cases are separately blocked and
excluded from the first tranche. Exact upload artifacts, actual HTTPS fixture,
ACL users and Document AI PDF need binding before approval. Sample base64 PDF is
shape-only, not a valid PDF. No environment-variable substitution can enable live
dispatch. Formal closure requires separately authorized Google execution evidence.

## Offline verification

From this directory:

```powershell
python contracts.py
python -m unittest discover -v
python -m ruff check .
python -m ruff format --check .
python -m mypy --config-file mypy.ini .
```

CI: Windows/Linux, Python 3.11. Local: Python 3.14. No production semantics changed;
no real-model semantic evaluation applies. Explicit regeneration:
`python build_proposals.py` or `python prepare_assets.py <PR-68-source-directory>`.
Review generated changes and rebuild integrity manifest explicitly. Verification
never silently updates frozen hashes. No automatic merge or provider execution.
