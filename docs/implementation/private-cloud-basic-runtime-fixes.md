# Private cloud-dev basic runtime corrections

This replaces the initial private candidate's unnecessary C6 brief-conversation
funding requirement. Scope remains private cloud-dev basic capture/research,
OpenAI/Exa, existing Local Admin/User separation, at most $10 exposure, no public
login exposure. Candidate is not deployed or merged; no live credentials or
managed network policy have changed.

## Basic funding rather than brief-follow-up activity

The prior candidate installed ConversationAllowance's activity guard on the shared
model. Standalone initial capture then failed with CONVERSATION_ACTIVITY_REQUIRED
before provider dispatch. Private basic mode now explicitly refuses a brief-
conversation binding or a ledger containing conversation activity state. Existing
C6/production semantics remain unchanged; no old ledger is migrated or reset.

The supported command is now:

```
python dev.py up --private-cloud-live --live-providers --ledger /private/cloud-dev/ledger.json --research-config /private/cloud-dev/research.json
```

Use the reviewed checkout's launcher at deployment time; the paths above describe
the required operator inputs, not files created by this work. Private mode now
renders proxy/CA settings itself. Managed Docker endpoint setup and the existing
knowledge-authority traversal preflight remain operational prerequisites. Any
external environment adapter must import this reviewed checkout, not another
worktree through a hardcoded path.
No --financial-binding, Platform IAM, AWS sign-in or extra consumer feature is
needed for basic capture/research.

The root model is the existing LocalAcceptanceBudget around a pinned Standard,
no-cache-write DatabaseControlledModel. It is passed unchanged into research even
without a C6 binding. Scoped composition checks continue to prohibit a raw fallback.
Canonicalization requires the existing intent.canonicalize action: private Local
User now receives that exact action; Admin/foreign identities and ordinary local
simulation do not gain it. All canonical validator and owner checks stay in place.

Positive model/research allocations remain immutable and sum to at most $10.
The root ledger bounds all model calls, including research. The registered programme
also globally bounds research model/tool exposure. Research model fees remain
conservatively counted twice; no refill, transfer, paid replay or hold release is
introduced. single_attempt_per_operation=true is mandatory.

Pins now use private-cloud-basic-campaign-v0.1: instance, exact Local User owner,
full research configuration fingerprint, capture_fingerprint of approval_ref,
max_usd, max_calls, single_attempt_per_operation and both token-price ceilings,
and decimal-string model_ceiling_usd/research_ceiling_usd. No mutable call receipts
are excluded from exposure or rewritten. Old candidate pins are not silently adopted.
The programme expiry/approval and conservative tariff checks continue to govern all
paid calls. Operator source-rights, tariff and account inputs remain prerequisites.

## Managed proxy compatibility without DNS/SSRF delegation

The earlier adapters' trust_env=false ignored the cloud proxy. The simple explicit
HTTPX proxy option fixed Exa but failed pinned source TLS: the installed httpcore
CONNECT implementation selects the pinned IP for certificate/SNI verification and
ignores the request's original-host SNI extension. A local CONNECT/TLS fixture
reproduced the failure, with no source request admitted.

Private composition now supplies explicit proxy and combined-CA options. Ordinary
composition stays direct. Source acquisition still validates every URL, resolves
and rejects any non-public address, CONNECTs to that exact public IP, uses the
original Host and verifies TLS against the original hostname. A small per-tunnel
SSLContext public wrap_bio hook handles that httpcore limitation; CERT_REQUIRED,
check_hostname and normal CA verification remain enabled. It refuses an unexpected
TLS destination and is never shared between hosts. It supports the managed HTTP
CONNECT proxy; unsupported proxy configurations fail closed. No custom HTTP stack,
DNS resolver, dependency, TLS-verification bypass or global proxy switch is added.

Fetch, robots and replay revalidation reuse the same configuration. Existing
source rights, redirects, response limits, cookie clearing and paid-ambiguity rules
are unchanged. HTTP/provider call counts are not increased; proxy tunnels may use
separate TLS sessions to preserve per-host isolation. Launcher mounts the existing
combined system CA read-only and sets SSL_CERT_FILE for OpenAI as well.

The private launcher explicitly renders HTTP_PROXY/HTTPS_PROXY and their lowercase
forms. It uses the managed Docker client configuration's `proxies.default` values
when present, because an outer-shell proxy alias need not resolve inside a
container; otherwise it forwards the inherited uppercase/lowercase settings.
This supported managed-cloud setup uses the default Docker proxy profile; custom
daemon/context-specific proxy profiles require separate configuration review.
No Docker settings or credentials are changed. Proxy values remain in the private
launcher overlay and are never echoed in configuration errors. Malformed Docker
configuration fails before launch without exposing its contents.

NO_PROXY, no_proxy and no_grpc_proxy retain the existing default exclusions and
add loopback plus this installation's Compose service names. BusyBox Dapr probes
use `wget -Y off` only for their fixed loopback health URLs. The launcher adds
these settings only under explicit private-cloud opt-in; normal modes and source
SSRF/DNS/redirect/rights enforcement are unchanged. Rendering proves wiring, not
provider reachability or authorization; those still require operational checks.

The proxy's destination policy must admit pinned source IPs: a hostname allowlist
alone may not authorize CONNECT to an IP literal. This code does not change policy
or silently let the proxy resolve a different destination. Verify the supported
policy for each approved source; if it cannot admit the pin, stop inspection and
report that limitation. Do not add broad access or bypass the managed proxy.

## Evidence and limits

Focused unit tests cover basic dispatch without C6, denial of old conversation
state/bindings, immutable caps, scoped factories, unchanged default/production
rejection, Local User-only canonicalization and proxy security. Local CONNECT/TLS
fixtures assert public-IP CONNECT, original Host and SNI, robots handling, private
redirect/DNS denial, source-rights denial and failure on an untrusted CA. Exa's
exact metadata request shape and published pre-dispatch reservation are unchanged.

The PostgreSQL integration test test_private_cloud_bootstrap constructs the actual
private product graph, persists an initial request through real Runtime services,
commits its canonical intent, renders a saved view, signs out/in as Local User,
reopens it and starts research through the same funded model. The research step
reaches the stubbed Exa transport and checks both ledgers' exposure. Model judgments,
search responses and Dapr delivery are controlled fixtures; a published brief or
live semantic outcome is not fabricated. The test uses an isolated disposable
PostgreSQL database, not the existing cloud-dev data. No provider traffic is sent.

Before live activation: independent review of this revision; real account tariff
applicability, campaign and source/retention authority; supported provisioning of
current secret bindings; approved provider/source network destinations including
CONNECT pins; production UID mount checks; then explicit deployment and bounded
verification approval. The $10 ceiling is not an authorization to reset or replace
financial history. Current simulated cloud-dev remains running and independent of
the owner's computer. Task-teardown persistence is still unverified.

Final focused verification before independent review: **220 unit tests passed**,
including the three local proxy/TLS tests; **one real-PostgreSQL stubbed bootstrap
passed** through saved capture, re-login and research transport. Ruff lint and
format checks passed for the ten changed Python files; mypy passed for five
changed source modules. Full repository CI and a live Dapr sidecar/provider test
were not run. No source/provider call was added to the product path solely for
verification. New network activity in tests was limited to loopback proxy/TLS
fixtures and the isolated PostgreSQL container.

## Proxy-wiring follow-up verification, 5 November 2026

Nine launcher proxy cases pass, including actual Compose rendering, unchanged
normal-mode overlays, malformed-config sanitization and HTTPX loopback routing.
A BusyBox health probe also succeeds with a deliberately unusable proxy and no
container network. The three existing CONNECT/TLS source-protection fixtures pass.
Ruff lint/format and mypy across all 304 source files pass.

The initial related launcher/private-mode run passed 90 cases. After adding the
normal platform-mode case, the combined 94-case run recorded 92 passes and two
five-second multiprocessing startup/barrier failures. Without changing assertions
or timeouts, the complete eight-case concurrency module then passed on both main
and candidate in isolated runs. Native UID-dependent checks remain unchanged;
these results do not assert a fully green repository FAST/INTEGRATION profile.

Matched fresh-database comparisons against main 2f3c78df passed the two previously
failing PostgreSQL cases and both recurring/sidecar-restart Runtime cases on each
revision. Candidate Dapr bootstrap first hit its own PostgreSQL state-migration
deadline before pytest started; recovery using the retained owned state passed
without changing timeouts. The PDF resource-limit case passed on main and on the
candidate rerun after an earlier candidate timeout. The relevant PDF, database
and regression-test files are byte-identical to main. These observations do not
establish a candidate regression or explain every earlier intermittent failure.
No provider calls, deployment, credential changes or network-policy changes were
performed, and disposable comparison services were removed.

## Literal proxy dollars: serialization correction

Independent review of 671e60b found that a raw proxy value containing `$NAME` or
`${NAME}` was interpolated by Compose, including when `--no-env-resolution` was
used. The correction deep-copies the overlay only at the private Compose JSON
serialization boundary and quotes dollars in HTTP_PROXY, HTTPS_PROXY, their
lowercase forms and the three local-exclusion variables. Raw proxy selection and
in-memory values remain unchanged. Other environment values, including intended
`${PIB_LOCAL_POSTGRES_PASSWORD}` templates, retain their existing behavior.

Real Compose-render regression cases cover `$NAME`, `${NAME}` and `$$NAME`, each
with a synthetic variable defined and unset. They check all four runtime proxy
variables and exclusions on every service, plus repeat serialization without
accumulating escapes. Interpolation remains enabled. Compose v2.40.3 re-escapes
dollars when writing canonical `config` output; the assertions decode that one
output layer before comparing with raw literals, as confirmed in its
[config serializer](https://github.com/docker/compose/blob/v2.40.3/cmd/compose/config.go#L159-L175).
An initial six-case assertion compared encoded output directly with raw values;
that failed attempt is retained, and the corrected assertions do not disable
interpolation or change product behavior to obtain a pass.

Final checks: 16 proxy tests passed (3.29s), including six real-render dollar
cases; 77 related private-mode, launcher and source-protection regressions passed
(2.37s). Ruff lint/format passed for the two changed Python files; mypy passed all
304 source files. Test credentials and proxy URLs were synthetic. No provider
calls, service creation, Docker/network configuration changes, publication,
deployment or merge were performed for this correction. Earlier full-profile
and native UID limitations remain recorded above; this is focused verification.
