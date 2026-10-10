# Dedicated fixture subdomain — exact publication proposal

Prepared2026-10-10. User selected `https://firecrawl-fixture.suyogjoshi.com` as the
proposed owned origin, with separate explicit approval required for repository,
Pages, DNS and publication. Nothing has been published or changed. The user
reports1,000 available Firecrawl credits from the dashboard; authorization remains
64 credits/$0 for the existing17 operations, subject to remaining safety checks.

## Read-only configuration inspection

Public DNS: authoritative NS are ns43.domaincontrol.com/ns44.domaincontrol.com;
apex A records are the four GitHub Pages addresses; www is a CNAME to
suyog19.github.io. Existing apex TXT records were inspected without storing their
values. The fixture name returned NXDOMAIN for CNAME and A; the CNAME query was
also checked against ns43.domaincontrol.com. Public observations are not a complete
DNS-provider zone inventory: recheck the exact name before addition and stop on
any conflicting existing record. A public GitHub domain-verification TXT was not
found; this does not establish the account's current verification state.

GitHub reports no `suyog19/firecrawl-atlas-fixture` repository. The existing user
site remains main:/ with cname suyogjoshi.com and HTTPS enforced. No changes to
that site, its configuration or existing DNS records are proposed.

## Exact requested changes — awaiting approval

| Setting | Proposed value |
| --- | --- |
| New public repository | suyog19/firecrawl-atlas-fixture |
| Default branch | main |
| Pages source | Deploy from branch main, folder / |
| Custom domain | firecrawl-fixture.suyogjoshi.com |
| Repository root CNAME file | firecrawl-fixture.suyogjoshi.com followed by LF |
| HTTPS | Enforce after GitHub certificate is provisioned and valid |
| One new DNS record | Type CNAME; Host firecrawl-fixture; Value suyog19.github.io; TTL3600seconds |
| Incremental hosting cost | $0 using a public GitHub Pages repository; no paid plan/service |

The DNS value has no repository suffix, protocol or path. It points to the user
Pages hostname; GitHub routes the new custom hostname to the dedicated repository.
Do not point it at suyogjoshi.com or modify apex/www/NS/TXT/MX/other records. Follow
[GitHub's custom-domain setup](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site):
configure the new repository domain before adding DNS. Certificate/propagation
can take time; no live tests run until verification completes. Any request for
additional DNS records, domain-verification tokens, paid features or changes to
the existing site is outside this exact proposal and requires separate review.

## Prepared file bundle

Local POC worktree: `.local/subdomain-publication-candidate/`.
Deploy only these files, excluding the review manifest and helper files:

```text
.nojekyll
CNAME
LICENSE
404.html
sitemap.xml
atlas-v1/index.html
atlas-v1/page-two.html
atlas-v1/sitemap.xml
```

The two intended HTML URLs are:

- https://firecrawl-fixture.suyogjoshi.com/atlas-v1/index.html
- https://firecrawl-fixture.suyogjoshi.com/atlas-v1/page-two.html

Both HTML files are byte-identical to the existing synthetic CC0 fixtures. Both
sitemap copies contain exactly those two URLs. The root404 template is a synthetic
error response, not an intended crawl URL. There is no missing.html file, root
home page, PDF, external resource, account data, personal information or action
integration in the deployment. Hashes and exact settings are in local
PUBLICATION-REVIEW.json; the source record in PR62 stores its SHA256. Do not bind
or replace `plan.json` until the published origin passes verification.

## Publication sequence after explicit permission

1. Recheck repository/name availability and DNS conflicts. Create only the new
   public repository, default main; no existing repository is overwritten.
2. Push the reviewed eight-file bundle as its initial main commit.
3. Create Pages with `{"build_type":"legacy","source":{"branch":"main","path":"/"}}`
   and set custom domain with `{"cname":"firecrawl-fixture.suyogjoshi.com"}`.
   Read back the new repository's Pages settings before adding DNS.
4. Add only the CNAME record above through the authorized DNS provider account.
   If DNS account access is unavailable, the user can add that exact record;
   do not infer access from the public nameservers or request a credential in chat.
5. Wait for correct public DNS and GitHub's certificate. Enable HTTPS on the new
   repository with `{"https_enforced":true}` when available.
6. Verify valid TLS, final host/path,200 text/html and exact fixture bytes for both
   pages;200 XML and exactly two URLs for both sitemaps;404 text/html with the
   synthetic marker for atlas-v1/missing.html. Direct HTTPS requests must not
   redirect to the personal site or another origin. If those conditions fail,
   stop; do not silently change origin, contents or ceilings.
7. Preserve deployment commit, settings, DNS/HTTP observations and hashes. Confirm
   remaining Free/no-card/no-top-up, tariff/entitlement/policy and concurrency
   conditions, then freeze the existing plan and admit the first provider case.

Rollback, if explicitly requested later: disable only the dedicated Pages site
and remove only its added fixture CNAME. Never remove existing apex/www records
or alter the personal website. No rollback or resource deletion is authorized now.

## Current approval boundary

Approval is requested for the exact new public repository, its Pages/custom-domain
configuration, one add-only CNAME and fixture publication described above. It is
not approval for existing-site edits or additional Firecrawl operations. Credits
reported1,000 are not permission to spend beyond64. No Firecrawl request, credit
reservation, DNS mutation, repository creation or publication occurred in this step.
