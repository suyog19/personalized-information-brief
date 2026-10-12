# Tavily fixture: isolated Cloudflare Pages proposal

Prepared 2026-10-10 UTC. Publication requires explicit owner approval. No new
Cloudflare resource, account change or Tavily call has been made during preparation.

Read-only dashboard inspection found one existing project, `suyogjoshi-dev`, with
its `suyogjoshi-dev.pages.dev` default hostname and one other domain. Its project
settings were not opened. The current Workers plan is Free ($0), and the separate
Pages Direct Upload creation form is accessible. The proposed project does not
exist in this account inventory. The Pages name form accepts the proposed name and displays its exact pages.dev hostname; creation/deployment and the actual URL remain unverified.

Create only `tavily-atlas-fixture-20261010`, using **Continue to Pages Ã¢â€ â€™ Drag and
drop your files Ã¢â€ â€™ Get started**. Avoid the main Worker static-upload workflow.
Proposed origin: `https://tavily-atlas-fixture-20261010.pages.dev`; it is not yet a
published or verified URL. Stop if Cloudflare assigns a different name/origin.

Upload the seven-file package pinned in PR #64 under
`hosting/cloudflare-pages-v1/`: six reviewed CC0 fixture files byte-for-byte
unchanged, plus a 209-byte CC0 synthetic top-level `404.html`. Total: 1,866 bytes.
Only these assets are published. There is no Git connection, build step, Functions,
Worker code, binding, variable, secret or custom domain. No DNS, CNAME, proxy,
routing, existing project, account-wide or billing modification is permitted.
`dev.suyogjoshi.com`, `suyogjoshi.com` and all existing resources remain untouched.

[Cloudflare pricing](https://developers.cloudflare.com/pages/functions/pricing/)
makes static asset requests free and unlimited when no Function is invoked. The
package fits [Free limits](https://developers.cloudflare.com/pages/platform/limits/).
[Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/)
supports prebuilt assets without a repository integration. This configuration has
$0 incremental hosting charges under the published tariff and observed Free plan.
Stop if creation requires an upgrade, payment or new contractual/security approval.

[Pages routing](https://developers.cloudflare.com/pages/configuration/serving-pages/)
redirects `.html` aliases to extensionless paths; top-level `404.html` disables
SPA fallback. Exact remaining requests use `/atlas/`, `/atlas/a`, `/atlas/b` and
`/atlas/table`. Existing internal HTML links remain unchanged and their same-host
canonical redirects are checked explicitly. The missing-page URLs must return 404
with the expected fixture body. No automatic redirect following is permitted.

After approval, record deployment ID, actual origin and the approved package hashes.
Verify strict TLS hostname/certificate validation, HTTPS enforcement to the same
host, all five canonical page/robots hashes, robots permissions, table/calibration
contents, bounded graph, HTML aliases and four missing/private paths. Reinspect
inventory to confirm only the new project was added. Any failed check blocks paid use.

The replacement Core proposal contains precisely eight unexecuted original cases:
three Extract (5 credits), two Map (3), two bounded Crawl (9), local MCP Extract (1).
Only fixture origin/canonical paths/domain regex change. Nine historical Search
executions are excluded; their sealed evidence and 11-credit debit remain unchanged.
11 historical + 18 Core + 220 Research = 249 credits, with cash $0. A fresh immutable
execution ledger is required after account and transport activation checks; the
prepared empty floor grants no dispatch authority.

Current blockers: publication approval; actual hostname/TLS/content verification;
fresh Tavily account recheck and remaining-case adapter activation; Research-specific
guarantees in [the vendor question register](19-research-contract-guarantees-and-vendor-questions-v0.1.md).
This is an infrastructure proposal, not a final Tavily closure or execution result.

Offline validation: 42 deterministic tests, Ruff/format, strict typing (22 workbench
files), 134 source/evidence artifact hashes and credential-pattern scans pass.
Historical ledger and original evidence equality pass. Nine original MCP wire
checks and four additional prepared Pages MCP Extract checks run with denied
networking and synthetic success/error responses; none is provider execution
evidence. Documentation integrity verifies 23 registered source/reference artifacts
and local links. Updated Windows/Linux and Foundation CI runs are requested on both
PR heads; report their actual status separately. Full application tests were not
rerun for this isolated documentation/static-fixture preparation.
