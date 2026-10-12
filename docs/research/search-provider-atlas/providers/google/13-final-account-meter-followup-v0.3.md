# Final account-meter follow-up

2026-10-12. After the URL call and final page reload, the explicitly selected
dedicated project's Free-tier AI Studio charts showed maximum values of 32 API
requests, 8 errors, 3 generation requests, 147 direct input tokens and 205 output
tokens. These are chart range maxima, supporting a daily aggregate interpretation
for this newly created project, not an invoice or a complete billing export.

The 32-request maximum matches the persistent campaign ledger. Its 8 errors are
the six expected deleted-file GET 403 and two deleted-store GET 404 checks, not
failed generation/import calls. Output 205 matches response usage. Direct input
147 remains one token above the 146 sum from responses; the 898 reported tool-use
input tokens are separately preserved and not visible in that chart's direct-input
number. File Search imports still expose no indexing-token usage meter.

[Non-sensitive observed metadata](account-meter-followup-v0.3.json) supplements,
without changing, the already sealed execution bundle and earlier two-call UI
observation. Billing was not activated. The invoice and indexing reconciliation
gaps, Search rights/entitlement/bounded-query blocker and initial source/wire capture
limitations remain explicit. No further provider request was made for this check.
