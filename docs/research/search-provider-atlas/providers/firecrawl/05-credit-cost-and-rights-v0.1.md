# Firecrawl credit model, cash exposure and rights

Checked 2026-10-10. DOC/SRC only. No account settings were queried or changed.
Prices describe current published contracts, not a billing receipt or authority
to consume credits. Reconfirm operative tariffs before activating a tranche.

## Credit model

| Operation / modifier | Published credits | Admission consequence |
| --- | ---: | --- |
| Basic Scrape, Crawl, Batch | 1 per returned page | Bound every page and URL; target 404/403 documents can bill |
| Map | 1 per call | Bound URL output separately from price |
| Web/News/Images Search | 2 per 10 results, rounded upward | Multiple source limits apply per source; reserve each group's maximum |
| Search with scraping | Search fee + each page's scrape costs | Restrict source/result count; disable unknown PDF/provider-routing add-ons |
| Search end-to-end ZDR | 10 per 10 results | Enterprise entitlement; scrape ZDR additionally applies |
| Search anonymized ZDR | 2 per 10 results | Upstream can cache anonymized query; not full pipeline ZDR |
| Developer search | 2 per 10 results, rounded upward | k/passages bound output; repository scope is not a price waiver |
| Government Index | 0, including ZDR | Current phase still forbids provider dispatch |
| JSON format | +4 per page | Basic webpage JSON total 5 |
| question/query, highlights, audio, video | +4 per page/format | Stack modifiers; media output versus transcription docs differ |
| Scrape ZDR | +1 per page | Enterprise/team availability; no anonymous assumption |
| PDF parsing | +1 per PDF page in general billing | Parse feature says 1/page; reconcile base for /parse before live |
| PDF pages/blocks/pageMarkers | No extra beyond parsing | maxPages must be explicit; totalPages can exceed parsed pages |
| PII redaction | +4 per page; additional PDF pages also +4 | Redaction is not authorization to transfer sensitive input |
| Prompt-injection check | +4; failure after guard costs 5 | Charge can survive a failed scrape |
| Enhanced/auto proxy escalation | +0; escalation not separately charged | Historical premium-proxy assumptions are obsolete for this tariff |
| Lockdown | 5 on hit, 1 on miss | Cache-only is paid; implicit ZDR add-on waived |
| Change tracking | Basic/git-diff no extra; JSON 5/page | Persistent snapshots need retention approval |
| Threat scan | 2 per scanned URL, even blocked | Organization policy can add costs without explicit request opt-in |
| Browser/Interact code-only | 2/minute, minimum one minute | Session lifetime, not just code timeout, bounds expense |
| Browser/Interact with prompt | 7/minute | A prompt changes session tariff; disallow in code-only basket |
| Browser/Interact ZDR | +2/minute | Total 4 code-only or 9 prompt; profiles/recordings unavailable |
| Extract | One credit / 15 tokens per feature docs | No request hard token/credit cap established; blocked |
| Agent | Dynamic; 5 daily free runs advertised | maxCredits required; free run never treated as budget approval |
| Parallel Agent playground | Spark-2 Fast 10/cell claim | Separate surface; no fixed REST-Agent price inferred |
| Monitor | Underlying check fees + judge | Indefinite schedule has no finite lifetime bound |
| Page/site judging | +1 per changed page judged | Goal can enable by default; set judgeEnabled=false |
| Web monitoring | 2/10 results/check; judging +1/result judged | Dedup affects observed usage, not authorized worst case |
| Alexandria discovery | Free | Still requires account entitlement; no provider call this phase |
| Alexandria execution | Per capability contract | Up to 10 calls per Scrape; Agent exchange maxCalls applies separately |
| LinkedIn routed URLs | FullEnrich 5; Data Legion base 10/premium 40; Apollo 30 | Sum charged provider steps, format extras; personal data/terms gate |
| X/Grok route | 1+29=30/request; JSON total 34 | AI-processed X result, not ordinary raw Scrape |
| Research inspect/read/related, support, preview, unlisted formats | No complete per-operation tariff established | Do not manufacture a zero-credit or fixed-price estimate |

Sources: [billing](https://docs.firecrawl.dev/billing),
[Search](https://docs.firecrawl.dev/features/search),
[Developer](https://docs.firecrawl.dev/features/developer),
[Government](https://docs.firecrawl.dev/features/gov),
[Parse](https://docs.firecrawl.dev/features/parse),
[Extract](https://docs.firecrawl.dev/features/extract),
[Agent](https://docs.firecrawl.dev/features/agent),
[Monitor](https://docs.firecrawl.dev/features/monitoring),
[Lockdown](https://docs.firecrawl.dev/features/lockdown).

For bounded ordinary webpages: C(page) = 1 + sum(enabled documented modifiers).
For Search: sum over source groups of 2*ceil(group result cap/10), plus all
scraped-page maxima. For Crawl/Batch: page cap * C(page). For code-only standalone
browser: 2*max(1, TTL_seconds/60), with documented second prorating; reserve twice
that successful tariff as contingency. A 60s TTL reserves four credits regardless
of early deletion. These formulas exclude team threat scans, external providers,
media/PDF auto-detection and unreviewed features; account/fixture preflight must
establish that exclusion. Client retry multiplies attempts, not only successes.
All reservations remain held after errors/free usage/refunds; no automatic paid retry.

Failure without any document is generally unbilled, with exceptions: threat scans,
prompt checks, FIRE-1 navigation, lockdown misses, monitor errors and browser time.
Crawl/Batch bill asynchronously as pages finish. Polling/status for those jobs
is documented nonbillable. Agent cancellation is cooperative; interim usage can
continue, and failed-run refunds are a provider claim requiring final reconciliation.
Feedback may refund a credit but cannot release local reservations or fund more
tests. Cost metadata and account balance are not invoice verification.

## Cash and account controls

Free plan: 1000 monthly credits, two concurrent browsers, no card and no pay-as-you-go;
insufficient credits yield 402. Paid allotments/concurrency: Hobby 5000/5,
Standard 100000/25, Growth 500000/50, Scale 1000000/100; queue maximum 50,000.
Rate limits are shared by team keys. Free Scrape/Map/Search are 10/min,
Crawl/Agent/Interact 2/min; status routes have separate higher limits. Batch rate
sharing conflicts: billing says Scrape while the rate page says Crawl. The browser
guide's 20-session launch allowance also differs from plan concurrency. Use the
more restrictive documented assumption, not a tested enforcement claim.
[Rate limits](https://docs.firecrawl.dev/rate-limits).

Pay-as-you-go purchases **$5 increments**: Hobby 1000, Standard 2000, Growth 2500,
Scale 5000 credits. Monthly cash limit rounds down to $5 increments; blank can
mean uncapped. Manual purchases are outside that cap. Overages allow work while
top-ups settle (1500/30000/150000/600000 credits by paid plan); a balance check is
not a hard invoice ceiling. Per-key limits are credit caps by day/week/month,
not dollar caps or necessarily atomic outstanding-job reservations.

The first-tranche proposal requires **64 credits reserved, $0 incremental cash**,
existing sufficient balance and Free/no-card or confirmed pay-as-you-go disabled.
An existing paid subscription's renewal is outside this incremental experiment
budget. If cash billing is enabled or balance/entitlement unknown, stop: no $5
purchase or plan change is authorized. Equivalent tariff value of 64 purchased
credits would be $0.32/$0.16/$0.128/$0.064 by plan, but those are **not** cash-charge
ceilings because purchases occur in increments. No subscription is required for
the proposed core basket under the published Free-plan availability.

## Rights and privacy

The October 7, 2026 terms require lawful use and respect for third-party IP;
commercial permission and provider-specific terms may apply. Submitted content
and feedback carry a broad continuing license to Firecrawl. Third-party data
conditions are incorporated and may require authorized acceptance. Public results
do not grant unrestricted retention, redistribution or training rights. Negotiated
order-form pricing can supersede web prices; refunds are not generally promised.
Keep this internal research synthetic and preserve only licensed fixture content
or factual metadata and authored observations. [Terms](https://www.firecrawl.dev/terms-of-service).

The December 26, 2024 privacy policy describes caching/indexing, product improvement,
analytics and US storage/transfers; personal data may remain until written deletion
request. It names service/analytics processors and does not establish a blanket
API no-training promise. This policy is not an account DPA or a precise TTL for
every job/artifact. Request endpoint-specific retention, processor and training
terms before transferring private data. [Privacy](https://www.firecrawl.dev/privacy-policy).

Enterprise ZDR is endpoint-specific and must be enabled. Search end-to-end and
anonymized variants differ; Scrape flag alone does not retroactively protect a
query. Browser ZDR excludes recordings/profiles and cannot retrofit a session.
Free plan does not include a DPA. Agent API result expiry (24h) does not erase
dashboard history; change snapshots explicitly do not expire; monitor history
has retentionDays; browser profile deletion needs separate contract verification.
These limitations prevent a general short-retention or ZDR claim.
[Enterprise](https://docs.firecrawl.dev/enterprise),
[change tracking](https://docs.firecrawl.dev/features/change-tracking).

The [actual third-party catalogue](https://www.firecrawl.dev/terms/third-party-data)
and all nine linked schedules were fetched, versioned and hashed. A guessed URL
returned 404; it is not evidence that the terms are absent. Supplemental general
terms can bind through presented access/use and allow an account owner to configure
agent acceptance of updates. No such configuration or acceptance occurred. Each
schedule overrides more permissive general rules. Their implications for evidence:

| Schedule captured | Research/evidence restriction |
| --- | --- |
| [General 2.0.0](https://www.firecrawl.dev/terms/third-party-data/general/2.0.0) | Account owner covers credential users; third-party personal data makes the customer an independent controller; schedule-specific deletion and downstream obligations apply |
| [FullEnrich A-2.0.0](https://www.firecrawl.dev/terms/third-party-data/fullenrich/A-2.0.0) | Own B2B professional purposes; preserve attribution; no sensitive input; deletion within ten days on access end/notice |
| [Particle B-1.0.0](https://www.firecrawl.dev/terms/third-party-data/particle/B-1.0.0) | Session-only content; no reuse for another query and no AI training, fine-tuning or validation; preserve creator/episode links; takedown within 48h |
| [Benzinga C-1.0.0](https://www.firecrawl.dev/terms/third-party-data/benzinga/C-1.0.0) | Public surfaces restricted to headline/attribution/link; full articles require authenticated product; no raw dataset accumulation; deletion within 30 days of end notice |
| [Fiscal.ai D-1.0.0](https://www.firecrawl.dev/terms/third-party-data/fiscal-ai/D-1.0.0) | Financial-data license and application limits; retained pre-termination data differs from newly obtained data; no accuracy/investment-advice guarantee |
| [Shopify E-1.0.0](https://www.firecrawl.dev/terms/third-party-data/shopify/E-1.0.0) | No storage beyond request, including agent memory; retain only IDs; no image downloads or training; delete IDs within ten days after access ends |
| [Apollo F-1.0.2](https://www.firecrawl.dev/terms/third-party-data/apollo/F-1.0.2) | Internal business use only; enrichment input may improve Apollo's database; no model improvement or external sharing; provider terms separately incorporated; opt-outs survive |
| [Similarweb G-1.0.0](https://www.firecrawl.dev/terms/third-party-data/similarweb/G-1.0.0) | No permanent metric retention/index; active-query/session use only; attribution and downstream equivalent terms; no base-model development |
| [Data Legion H-1.1.0](https://www.firecrawl.dev/terms/third-party-data/datalegion/H-1.1.0) | Internal business-system retention permitted, including after termination; no redistribution/bulk export; personal data remains controller responsibility |
| [People Data Labs I-1.0.0](https://www.firecrawl.dev/terms/third-party-data/people-data-labs/I-1.0.0) | No third-party sharing or generative-model training; extensive prohibited uses/yearly limit; summaries still provider data; deletion/opt-out rules apply |

Apollo's catalogue links F-1.0.2, but that page labels itself retained and calls
F-1.0.0 current. Do not resolve this legal-version conflict by guesswork. Capture
the presented account contract and incorporated Apollo terms before activation.
Particle/Shopify/Similarweb restrictions conflict with permanent full-response
atlas storage; any experiment needs a permitted metadata-only projection or
written permission. A generic redactor cannot grant retention rights. No data
provider was activated. Code licenses do not license scraped content. No real
personal state, CanonicalIntent, login cookies or private documents are inputs.
