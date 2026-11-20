# Academic Demo Attention input capacity, 18 November 2026

The owner requested generous Attention input headroom after a retained run failed
with `MODEL_INPUT_CAPACITY` at `attention-proposal-v0.8`. Research had disposition
`SUPPORTED`, but Attention could not dispatch and no final brief was published.
Read-only admission/runtime inspection confirmed that the larger cloud-derived
Research limits were present. Attention proposals use the existing schema-owned
`planning` role, which still had a 56,000-byte input ceiling. No private request,
response, identity or credential is included here; the failed request's exact
accounted size was not retained.

## Bounded amendment

The new local profile `academic-attention-20261118` raises planning input capacity
to **240,000 bytes**, the existing policy maximum (over four times the old bound).
The Attention payload guard remains 192,000 bytes; the input allowance additionally
covers instructions, JSON escaping, schema and protocol margin. The shared planning
classification also covers other planning requests. No prompt, Agent #1 semantics,
role classification, payload guard or public DEV/cloud default changes.

All other role input/output bounds stay as before: decision 160,000/4096,
synthesis 192,000/8192, evaluation 224,000/4096, composition 96,000/4096,
Fidelity 112,000/4096, and privacy/conversation/learning/presentation/general
56,000/4096 (input bytes/output tokens). USD4/run, the shared funding allowance,
token/call/step/tool/attempt limits, expiry, owner/consent/source authority,
independent review and publication vetoes are unchanged. Larger admitted input
can require a larger conservative reservation within the same financial ceiling;
it is not permission to exceed that ceiling or release prior charges.

Historical `base-v1` and `pib-dev-20261114` configurations retain their exact
serialization, approval references and limits. Ordinary startup/update verifies
the retained profile and never silently amends it. Fresh installations select the
new profile. The existing stopped/idle root `demo-setup --upgrade-limits` operator
procedure explicitly amends future admissions, verifies unchanged programme/source
authority, and archives the preceding settings/configuration/readiness bytes in
`limits-before-academic-attention-20261118`. Earlier amendment archives survive.
Pending/interrupted updates continue to block startup; old runs are neither
rewritten nor automatically retried. Privacy correction admission remains separate.

## Other limits

No other increase is included. Attention's independent review already uses the
224,000-byte evaluation allowance. The Composer and Fidelity allowances are
96,000 and 112,000 bytes; revisit them only if retained input measurements show
pressure. Privacy remains at 56,000 bytes: inspect bounded payload construction
and minimization before considering any increase. Output, global token, tool,
attempt and financial limits have no demonstrated connection to this failure.

## Verification

The first hosted Foundation run exposed a separate legacy task-output metadata
false positive. Its preserved failure, minimal privacy correction and review
boundary are [documented separately](pr230-privacy-ci-blocker.md). The running
demo is unchanged pending review and a passing latest-head Foundation gate.

Unpaid unit regressions use the actual Attention schema with a synthetic request
above the old limit, verify acceptance under the new policy, and retain rejection
above the new ceiling. They verify only planning changes and financial/source
authority remains equal. Privileged disposable PostgreSQL tests cover explicit
upgrade from both prior profiles, idempotent retained startup, preserved funding,
witness and earlier archives, and interruption failure. These fixtures establish
control behavior, not real-model Attention quality. No paid retry is authorized.

Local evidence: 54 focused unit tests and all five privileged PostgreSQL operator
cases passed. Ruff lint/format and Linux-target mypy passed; onboarding and
traceability checks passed (38 existing traceability warnings). The disposable
database initially lacked the standard `pii_app` fixture role and the container
lacked the approved snapshot assets; supplying those test prerequisites resolved
the setup failures without changing application safeguards. Windows-native mypy
reports the existing POSIX-only operator APIs; the Linux-target check is applicable
to this container-only command. Hosted Foundation/Onboarding are required before
integration; no real-model quality or paid execution evidence is claimed.
