# Cloudflare Pages isolated publication proposal

Status: prepared offline; publication and provider dispatch are disabled.

Create only the new Pages project `tavily-atlas-fixture-20261010` using dashboard
Direct Upload. Proposed origin: `https://tavily-atlas-fixture-20261010.pages.dev`.
The origin is not deployed or verified. Stop if its name is unavailable or a
different origin is assigned; do not choose a substitute automatically.

Upload precisely the seven files under `assets/`, at archive root: the six reviewed
CC0 fixture files unchanged, plus the new CC0 `404.html`. Total uncompressed size:
1,866 bytes. `package-manifest.json` records the reproducible ZIP and individual
SHA-256 hashes. The ZIP is prepared locally in `.local/tavily-cloudflare-pages-v1.zip`.
No source code, keys, configuration, user information or production data is uploaded.

Choose Pages static Direct Upload, not a Worker deployment. No Git connection, build
command, Functions, `_worker.js`, bindings, variables, secrets or custom domain.
No DNS, routing, account setting, billing, existing project or website changes.
`suyogjoshi-dev`, `dev.suyogjoshi.com`, `suyogjoshi.com` and the GitHub/Firecrawl
fixtures remain untouched. Record existing project inventory before and after.

Published tariff: static asset requests are free and unlimited when no Function is
invoked. The package is below Free upload/file limits. Stop on any upgrade, payment,
new agreement, unexpected access grant, isolation violation or nonzero cash path.
Sources: [pricing](https://developers.cloudflare.com/pages/functions/pricing/),
[limits](https://developers.cloudflare.com/pages/platform/limits/),
[Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/).

After explicit approval, create/deploy only this project and record the actual URL
and deployment identity. Write a separate deployment receipt bound to `plan.json`.
Use `python fixture_pages.py verify-public --output <new-file>` to verify strict
certificate/hostname validation, exact content hashes, robots permissions, same-host
HTTPS enforcement, canonical pages, bounded links and genuine 404s. No redirect is
automatically followed. Any failure blocks Tavily use.

Pages redirects `.html` aliases to extensionless paths. `core18-cases.json` changes
only the approved fixture origin, canonical page paths and matching domain regex;
all other original case inputs and reservations are preserved. A top-level 404
prevents SPA fallback. See [routing](https://developers.cloudflare.com/pages/configuration/serving-pages/).

Eight remaining operations reserve 18 credits: Extract basic 1, advanced 2, multi
2; Map basic 1, instructions 2; Crawl basic 3, advanced 6; local MCP Extract 1.
Nine historical Search executions and their sealed 11-credit ledger are excluded.
Budget partition: 11 historical + 18 remaining Core + 220 Research = 249; cash $0.
The empty ledger floor here is a proposal, not an authorized active ledger. A fresh
execution activation still requires verified hosting, refreshed Tavily account and
immutable adapter/request pins, replay protection and reliable MCP interception.

Reproduce offline: `python fixture_pages.py offline`; `python -m unittest -v
test_fixture_pages`. Neither command contacts Cloudflare or Tavily. This preparation
does not grant authority to create/publish; explicit owner approval is required.

Prepared MCP Extract interception: `python verify_fixture_mcp.py` runs the pinned
local package with denied networking and synthetic success/429/500/timeout
responses. Its four transcripts are explicitly SYNTHETIC and show exactly one
adapter invocation with the prepared Pages URL. They are not live provider evidence.
