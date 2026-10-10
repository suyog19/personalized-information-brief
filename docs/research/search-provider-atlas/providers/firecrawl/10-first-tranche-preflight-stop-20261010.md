# First-tranche preflight stop — 2026-10-10

The user authorized exactly17 operations with64 existing credits and$0 incremental
cash. This supersedes the historical zero-authorization statements for the
approved scope, while all publication/account/host safety gates remain mandatory.
The original `plan.json` and operation IDs remain unchanged and unbound.

## Observed before any Firecrawl request

- Authenticated GitHub identity is `suyog19`. GitHub returned404 for
  `suyog19/firecrawl-atlas-fixture`; no repository was created.
- Existing user Pages configuration returned cname `suyogjoshi.com`, HTTPS
  enforced and built status. No settings, DNS or personal-site files changed.
- Independent unauthenticated HEAD to the proposed
  `https://suyog19.github.io/firecrawl-atlas-fixture/atlas-v1/` returned301 with
  Location `https://suyogjoshi.com/firecrawl-atlas-fixture/atlas-v1/`.
  The redirect was not followed. This establishes a host mismatch, not fixture
  availability or successful publication.
- GitHub's [custom-domain documentation](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/about-custom-domains-and-github-pages)
  confirms user-site custom-domain inheritance by project sites. The proposed
  default project host cannot satisfy the approved isolation assumptions as-is.
- The Windows user environment contains a nonempty `FIRECRAWL_API_KEY`. Only an
  availability boolean was reported; the secret was neither printed nor saved.
  Validity, account identity and permissions were not tested with provider calls.
- Independently checked plan count/reservations:17 operations,64 credits,$0.
  This arithmetic does not prove account tariffs or endpoint entitlements.

## Reviewable offline publication candidate

Prepared locally in PR62's worktree at
`research-poc/search-provider-atlas/firecrawl/.local/publication-candidate/`:
the original two CC0 HTML pages, two-URL sitemap at root and atlas-v1, `.nojekyll`,
synthetic404 template, license and SHA256 publication manifest. The404 template
is an error response rather than an intended crawl URL. No external dependencies,
CNAME or hosting settings are included. Candidate sitemap URLs are explicitly
unverified and must be re-reviewed if the approved origin changes. Nothing was
deployed or pushed to a new fixture repository.

## Safety outcome and unresolved conditions

**Provider requests0; consumed credits0; retained financial exposure0; cash$0;
jobs/sessions0.** The existing dispatch ledger has no reservations or open jobs
and was not mutated. No execution tranche was initialized, so there is no
dispatched financial tranche to seal. The immutable preflight record and artifact
hashes preserve this stop without disabling future authorized resumption or
inventing execution evidence. Do not initialize/bind/activate the live tranche
until the host and account conditions are resolved.

Free/no-card, current balance>=64, no cash top-ups, team policy/add-ons, operation
entitlements and absence of concurrent unrelated consumption remain unverified.
No speculative provider request was used as an account check. A user-verified
dashboard or independently established nonbillable methods are required.

Publication permission is still required by the handoff. First obtain an explicitly
reviewed suitable owned origin; do not substitute `suyogjoshi.com`, remove its
custom domain, create another account/organization, configure DNS or activate
another hosting service automatically. After origin review, ask permission for
the exact repository/Pages/publication actions and verify deployed HTTP results.

All Firecrawl capability outcomes remain UNVERIFIED. No budget was increased,
second tranche started, other provider invoked or production PII code changed.
