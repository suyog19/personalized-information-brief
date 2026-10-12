# Owner billing actions and verification

No account settings were changed in this recovery. The prior signed-in Billing
observation (sealed tranche) showed PAYGO selected twice, Set limit off, usage10/1500,
PAYGO0/unlimited and Auto upgrade off/disabled. This is not a fresh billing observation.

Preferred route (owner only):

1. Sign in to https://app.tavily.com/billing and select the same Personal/workspace
   account as the environment key. Verify the key association privately; do not share
   the key or display it in evidence. Open the Plan view.
2. In the Pay as you go section, switch Pay as you go OFF. Complete only a prompt
   explicitly confirming PAYGO disablement. Do not buy credits, upgrade, add a card,
   cancel an unrelated subscription or accept a changed paid plan. The visible toggle
   is established; the post-toggle confirmation dialog is not inspected or assumed.
3. Reload Billing. Confirm both displayed PAYGO controls are OFF, Auto upgrade remains
   OFF, and the free/prepaid plan remains active with >=29 available credits (>=11 for
   the proposed Search-only tranche). Record nonidentifying timestamped settings and
   allowance facts. Independently verify the environment key belongs to this account
   and has enough headroom; account-level credits alone are insufficient.
4. Verify persisted disablement and provider behavior/documented enforcement: no
   billable overflow, automatic top-up or charge accrual. A card absence, notification,
   $40 invoice threshold, or local ledger ceiling is not a provider-side $0 cap.
   If the UI still shows enabled/unlimited, or disabling only affects the next cycle,
   stop and obtain Tavily confirmation before any API use. No exhaustion experiment.

Alternative only if PAYGO must stay enabled: use Set limit ON, inspect the field's
units/minimum, enter exactly0 only if accepted, and Confirm. Reload to verify a
persisted zero allowance. Do not substitute a positive amount or the free-plan total.
Official instructions describe monthly usage limits and alerts, but do not establish
zero acceptance, immediate effectiveness or hard no-overrun enforcement. This route
remains BLOCKED until those properties are explicitly documented or confirmed.
Cancellation of a paid subscription can leave PAYGO enabled; it is not equivalent.

Question for owner to put to support if needed (not sent by this agent):
?Can this account retain existing free credits while disabling all billable overflow
immediately? If PAYGO limit0 is supported, is it a hard provider-enforced zero additional
cash/accrual ceiling, including concurrent/in-flight requests, or an alert/soft limit?
What nonbillable account fields prove the persisted state??

Sources retrieved2026-10-10; dated/hash references in public-register.json:
- [Limit steps](https://help.tavily.com/articles/8280756099-how-to-set-a-limit-for-pay-as-you-go-option)
- [PAYGO resets and charging](https://help.tavily.com/articles/3950309978-understanding-pay-as-you-go-and-billing-resets)
- [Cancellation can retain PAYGO](https://help.tavily.com/articles/6650653032-how-to-cancel-your-current-plan-and-keep-the-pay-as-you-go-plan-active)
- [Pricing/free exhaustion](https://www.tavily.com/pricing)
- [Usage contract fields](https://docs.tavily.com/documentation/api-reference/endpoint/usage)

Usage documents account plan_usage/plan_limit, paygo_usage/paygo_limit and key usage/
limit. It does not expose a contractual PAYGO enabled boolean or guarantee that a
zero value proves disablement. No usage API call is made or approved in this recovery.
