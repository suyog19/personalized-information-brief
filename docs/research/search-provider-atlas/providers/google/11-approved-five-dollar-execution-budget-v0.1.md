# Google Atlas — USD $5 combined budget authorization

**Decision date:** 2026-10-12. Project owner explicitly approved **up to USD $5 total** for Google's Search Provider Capability Atlas live verification. This replaces the earlier USD $0 spend authorization within this research program and is **not an extra $5 added to any preceding proposed cap**.

## Budget scope
- **Aggregate ceiling: USD $5 gross conservative reserved exposure**, inclusive of Google model tokens, grounding search transactions, embedding/indexing, storage, resource lifetime, cloud/request fees, failed/ambiguous dispatch, taxes where applicable, and cleanup contingency. Count every admitted operation under one aggregate ledger; separate credits/quotas are not extra spend authority.
- Default first basket is [06-exact-live-verification-matrix-v0.2.md](06-exact-live-verification-matrix-v0.2.md) with its revised [POC plan](https://github.com/suyog19/personalized-information-brief/blob/23ef5bfea0ff94d025580f22558de21bd5313cdc/research-poc/search-provider-atlas/google/first-tranche-plan-v0.2.json): 2 owned-input generation calls, 1 owned URL, 1 File Search store, 3 tiny synthetic documents/imports, bounded status polling and independent cleanup. The $5 model includes $0.50 + $0.50 generations, $0.01 indexing and $3.99 contingency. These reservations must be validated against fresh account tariffs.
- Extra capabilities **are not automatically covered just because the aggregate cap is $5**. For Google Search grounding, Deep Research, Agent Search, Vertex/Workspace, Maps and other services, verify operative entitlement, per-operation bounded cost, output rights, actual model/tool behavior and resource controls. Prioritize grounding once a defensible bound and rights are available, but do not silently substitute a different model or permit unbounded internal search-query fan-out.
- No paid retries, no arbitrary task creation, no trial of unrelated projects, no card purchases/subscriptions, no provider-specific charges outside the scoped research campaign.

## Billing activation distinction

The dedicated **PII Atlas Google Research** project currently has billing **disabled**, and the Windows user key source is `PIB_GOOGLE_ATLAS_API_KEY`. A $5 experiment budget does **not** establish a provider-enforced hard $5 account cap. Billing activation may expose unrelated future or background usage; do not infer project-level hard-stop behavior from budget alerts, prepaid balances or application-only reservations.

**Do not enable billing/upgrade** until Codex has identified the exact project, pricing account, any existing charges, exact blast radius and the minimal reversible change, confirmed that Google applies adequate no-out-of-pocket safeguards (or obtained explicit informed owner acceptance of residual risk), and presented a concise go/no-go activation decision to the owner. Once that is resolved, execute the bounded basket without repetitive routine spending approvals.

## Live execution gates

- Verify the dedicated project/key association, model and endpoint availability, billing state, rights and safe evidence retention; never print/persist credentials. Do not use unrelated `GEMINI_API_KEY`.
- Persist approved exact requests and dollar reservations before transport; cross-process locks, one attempt/no paid retries, redirect guards and ambiguous-exposure retention.
- Owned HTTPS fixture publication requires separate authorization; no existing production/dev DNS or web project modifications.
- File Search requires one store, three owned documents, finite polling, independent cleanup identity, durable resource ownership records, exact delete/absence checks, and no duplicate creation after timeout.
- Enforce aggregate $5 reserved ceiling even if free allowances apply. Reconcile reported usage, account meter and actual invoice if available; classify uncertainties.
- Keep prior v0.1/v0.2 proposal and evidence immutable; append authorization and new execution evidence separately; no PII application changes.

## Exit

Run as many scoped, safely bounded provider cases as eligible. Distinguish actual EXECUTED from DOC/SRC/DISCOVERED/UNVERIFIED. Any unsupported search grounding/agent activity needs a precise vendor/limit blocker rather than an invented hard cap.

**Creating this documentation does not execute Google API calls or enable billing.**
