# Shared Academic Demo web discovery

Owner approval: 19 November 2026, to enable discovery persistently within the
existing USD100 / 1,000-call allowance, with no paid agent verification.

Previously Admin could enable Exa while the demo programme configuration disabled
discovery. The backend intentionally refused personalized paid discovery because
source-provider fees were outside its inclusive model/privacy ledger. This change
includes paid discovery in that same ledger before allowing the combination.

Fresh demo initialization records `web_discovery: shared-exa-v1` and enables Exa
in the existing provider controls. It does not create a credential or call Exa.
Missing credentials or disabled provider controls still make search unavailable.
The agent chooses when to search; a known URL may still be inspected directly.
Snapshot searches remain offline and do not consume paid-discovery reservations.

Historical settings decode without the new field and retain discovery OFF.
An explicit root operator amendment stages settings, research configuration and
their readiness digests together, archives the original bytes and leaves a pending
marker that blocks serving if interrupted. It preserves the immutable programme,
expiry, funding limits, source-policy witness, user data, credentials and ledger.
The new versioned discovery admission binds the exact programme fingerprint and
original allowance. It supplements the historical no-discovery grant reference
without rewriting it or changing any source-content rights.

Retained Exa-only installations keep the provider grants in their saved configuration.
Startup verifies both the receipt and the complete programme against the saved profile.
A later capacity amendment carries the saved provider grants forward.

## Existing installation

Update the clean managed installation through its normal main update first. Then
use Python 3.11 (Windows `py -3.11`; macOS `python3.11`):

```powershell
py -3.11 pib-local.py enable-web-discovery --directory C:/path/to/pib-demo
```

The command stops serving, verifies retained authority and idle execution, applies
the explicit amendment using the existing container operator, and restarts the
runtime and classic UI. Normal startup/update subsequently preserve the enabled
setting; they do not silently amend an older installation. The standalone demo UI
continues using the same API. Retained pending/uncertain financial work prevents
the amendment; never reset that history to make it pass.

## Accounting and checks

Paid discovery serializes with model reservations under the same stable local
dispatch lock. Its conservative server-owned maximum is reserved durably before
dispatch. Returned cost is retained exactly; tools record zero model tokens and
one allowance call. The ledger stores operation hashes and tool versions, not
queries, credentials, candidate text or provider response bodies. Runtime and the
Research programme keep their independent receipt, owner, version, source and
publication checks. Successful Runtime replay does not redispatch a provider.
Exceptions, cancellation, malformed results and tariff overruns retain exposure
and block fresh dispatch after restart. No automatic paid retry is introduced.

Unpaid verification covers shared model/tool spend, exhausted money/call limits,
concurrent adapter instances, unknown-charge and restart guards, actual Exa
adapter behavior through a deterministic HTTP transport, programme-bound grants,
fresh defaults, retained amendment/restart idempotency and interrupted amendment
refusal. These fixtures establish control behavior, not live provider readiness
or semantic-quality acceptance. Exact test counts and local activation evidence
are recorded in the publication/activation checkpoint below.


## Publication checkpoint

- 143 focused configuration, accounting, rights and discovery tests passed.
- 87 launcher/bootstrap tests passed on Windows; one POSIX-only case skipped.
- 38 focused demo/shared-accounting tests passed after launcher controls were added.
- Seven isolated PostgreSQL operator tests passed, including fresh initialization,
  explicit retained enablement, repeat startup and interrupted-amendment refusal.
- Ruff lint/format and full-source mypy passed (332 source files).
- The local Exa credential store reports configured metadata; no key was read into
  tool output and validity/credit were not tested.
- Initial fixture checks caught a stale SimpleNamespace configuration fixture,
  an incorrect test import and a factory transport argument; all were corrected
  before the passing focused runs. No real provider calls were made.

Native Linux Python 3.11 unit snapshot: **4,667 passed, four Windows-only skips**,
15 existing serializer warnings. Snapshot SHA256:
`428988ccc8239993ffed682ed00a1ddd1382c25bcdd0208e2d9bae37a55a2834`.
The later accounting-version metadata tag was checked in the focused final suite.
Isolated PostgreSQL Runtime/replay and programme-freeze checks: **34 passed**.
Hosted latest-head Foundation remains required before integration. No independent
engineering reviewer or real-model/source-provider acceptance is claimed.
