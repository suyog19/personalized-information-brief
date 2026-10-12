# Fixture publication and DNS identity gate

The user explicitly authorized the document11 publication proposal. The new
public [fixture repository](https://github.com/suyog19/firecrawl-atlas-fixture)
contains only the reviewed eight files at commit
`0b368ca33361c5df3e2d2e94d0533666da6dec0a`. Source SHA256 checks passed before
publication. GitHub Pages built that commit successfully from main:/ with custom
domain firecrawl-fixture.suyogjoshi.com. No payment or extra DNS record was requested.

The authenticated DNS dashboard showed47 records and no conflicting fixture
record. One CNAME addition was staged: firecrawl-fixture -> suyog19.github.io,
TTL3600seconds. Save was clicked once. GoDaddy then required **Continue & Verify**
to verify the user's identity before updating one record. This is an unresolved
authentication gate, not a confirmed DNS addition; the authoritative CNAME query
still returned NXDOMAIN. The user must complete verification in the open tab.
No existing record was edited. Existing user-site Pages settings were read back:
main:/, cname suyogjoshi.com, HTTPS enforced, unchanged.

At2026-10-10T12:59:06Z, the new Pages certificate was null and HTTPS enforcement
false. Public TLS, redirects, exact two-page content, sitemap and404 checks remain
pending. Do not bind the execution plan or send Firecrawl requests until all pass.
The published HTML sources have no external dependencies; this is a source fact,
not yet a verified deployment outcome.

The credential is locally available without disclosure. The user reports1,000
dashboard credits. Free/no-card, cash/top-ups, tariff/entitlements/add-ons and
exclusive key/team use remain unconfirmed. Authorization remains the same17
operations, maximum64 existing credits and $0 incremental cash.

PR62 preserves `sources/fixture-publication-20261010.json`. Earlier preflight and
proposal observations remain historical evidence. Firecrawl requests0,
reservations0, cash$0, provider jobs0. The financial tranche has not started;
no executed tranche is falsely sealed. Capability matrix outcomes remain unchanged.

## Continuation after user verification

At2026-10-10T13:01:40Z, the user had completed GoDaddy verification. The dashboard
and authoritative nameserver confirm the exact CNAME addition, TTL3600. No other
record was changed. Both HTML pages returned HTTP200/text/html; both sitemaps
HTTP200/application/xml; missing.html HTTP404/text/html. All five response bodies
exactly matched reviewed source SHA256 values and had no redirects. The identical
HTML has no external dependencies. These HTTP observations do not establish HTTPS.

Normal TLS verification fails with hostname mismatch. GitHub still reports a null
certificate and HTTPS enforcement false. Its domain health reports InvalidDNSError
despite authoritative resolution; propagation/cache is a possible explanation,
not an established cause. No additional DNS changes or TLS bypass are justified.

The user now confirms Free plan, no card, no cash spending, no top-ups, exclusive
key/team use during the tranche and no team pricing add-ons. Balance is user-reported
1,000; approved exposure remains64/$0. The HTTPS fixture prerequisite blocks plan
binding and provider dispatch. New PR62 receipt:
`sources/fixture-dns-and-tls-preflight-20261010.json`.
