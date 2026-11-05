# Private cloud-dev local identity and live-provider candidate

Owner-approved scope: private, single-developer cloud-dev; OpenAI and Exa;
$10 total verification ceiling. This is an isolated candidate, not deployed,
merged, or evidence of live end-to-end acceptance. It is based on main
`3a6a9c952140c9e0ff95644523fdc006954bb6bc` (consumer increment A / #145).
No consumer/admin frontend source changes are included.

## Explicit activation

The supported launcher gains `up --private-cloud-live --live-providers`, requiring
all three existing explicit arguments: `--ledger`, `--financial-binding`, and
`--research-config`. `--platform-iam` cannot be combined with this exception.
The launcher persists `PIB_PRIVATE_CLOUD_LIVE=1` only for this explicit selection.
Default startup remains simulated. Shared/production entrypoints reject developer
configuration. Keep both published ports on loopback and use the private cloud
browser; do not publish or forward the local login publicly. Host/Origin checks
are defense in depth, not authorization to expose this mode on an ingress.

Local Admin retains configuration screens and cannot start paid activities.
Local User is the sole paid owner and retains its installation-specific identity.
Other installations/principals remain denied. Existing resource-owner checks,
consent, source rights, provider enablement, publication vetoes and single-attempt
accounting remain binding. No AWS sign-in or workload identity is needed in this
specific mode. Existing Platform IAM paths are unchanged.

## Conservative combined exposure

This candidate deliberately uses fixed, non-transferable allocations instead of
building another budget engine:

- The existing persistent LocalAcceptanceBudget has `0 < max_usd <= 8` and pays
  all model operations, including formation, privacy, research and review.
- One approved, immutable ResearchProgram has `0 < approved_budget_usd <= 2`.
  Existing PostgreSQL programme locking/reservation/settlement controls bound its
  entire research exposure globally, including Exa and research model operations.
- Research model fees are therefore conservatively counted in both allocations.
  Unused model headroom cannot fund extra search, or vice versa.
- The sum cannot exceed $10. Existing uncertain/failed reservations remain held;
  there is no automatic refill, reset, new programme, reserve release or paid retry.

The existing model ledger must additionally contain `private_cloud_campaign`:
`version=private-cloud-campaign-v0.1`, the exact installation `instance`,
`research_fingerprint` of the full ResearchConfiguration JSON model dump,
`binding_fingerprint` of the ConversationFinancialBinding JSON model dump,
and decimal-string `model_ceiling_usd` / `research_ceiling_usd` matching the
respective configured amounts. Use the existing `fingerprint` function.
The exact approved binding, programme and ledger approval references must match;
the binding owner must be this installation's Local User, with OpenAI and the
same selected model/programme. Only the existing Exa metadata discovery path is
permitted; additional provider discovery authority is rejected. Pins prevent an
ordinary configuration swap from silently introducing a fresh search allowance.
Missing, malformed, expired or mismatched authority fails closed.

The pin is checked on startup, conversation/research composition, and under the
model dispatch lock before reservation/provider execution. Research tools retain
existing current-configuration/rights checks and PostgreSQL aggregate admission.
The binding's `paid_non_model_tools=False` still describes its model allowance;
Exa is separately funded by the explicitly pinned $2 research allocation under
this exception, never by claiming the model ledger includes search fees.

## Deployment and verification limits

Provisioning the programme, existing ledger and matching pins is an operator
funding action; implementation does not create them automatically. Source licence,
retention and tariff authority must come from approved real inputs, not fixtures.
Credentials must follow separately approved secure configuration. The current
launcher intentionally strips inherited provider variables and uses encrypted
credential storage; do not assume published host variables enter the runtime.
Network access and credential changes require separate action-time approval.

Do not deploy this candidate before independent review and owner approval.
Do not make paid calls before authoritative campaign and current credentials /
network permissions have been verified. The current cloud instance still serves
the earlier simulated build. Its browser journeys cannot establish live acceptance.
The saved environment is reusable; instance teardown persistence remains unverified.
This mode requires no process running on the owner's personal computer.

Rollback: do not reset volumes or ledgers. Retain all financial history and switch
to normal `up` simulated startup after approved deployment rollback; the launcher
stops the old worker when changing the exception flag as well as other modes.
