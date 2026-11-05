# Admin Explorer — synthetic browser evidence

Captured on 5 November 2026 from the candidate frontend using
`web/browser-tests/admin-explorer.spec.ts`. Every auth/API route in that spec is
intercepted before navigation. The screenshots contain synthetic information needs,
models, accounting and content; they are not DEV acceptance records. No real account,
database, provider request or financial allowance was used.

| Screen | Screenshot |
| --- | --- |
| Information needs | [Desktop overview](information-needs.png) |
| Journey by stage | [Desktop journey](journey.png) |
| Journey on tablet | [820 px layout](journey-tablet.png) |
| Call Inspector, Readable | [Paired request and response](call-inspector-readable.png) |
| Call Inspector, Raw | [Search, original copy and download](call-inspector-raw.png) |
| LLM Providers | [Dedicated provider screen](providers.png) |
| Capabilities | [Dedicated capability screen](capabilities.png) |
| Trace Settings | [Dedicated capture settings](trace-settings.png) |

[Verification and SHA-256 manifest](verification.json) records command results and
the source/screenshot hashes. The [implementation report](../../admin-explorer-increment1.md)
contains the walkthrough, independent review results, performance observations,
financial limitations and Increment 2 recommendations.

The existing isolated PostgreSQL/Dapr acceptance tests were adapted to navigation,
but were not executed for this UI increment. One selected browser test explicitly
skipped because its separately isolated encrypted-store server was not configured.
Real IAM/browser and model semantic acceptance remain unclaimed. No merge or rollout.
