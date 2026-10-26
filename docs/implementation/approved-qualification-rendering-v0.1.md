# Approved qualification rendering - local DEV implementation

25 October 2026. Branch `feat/research-e2e-diagnostic-profile`, base/HEAD
`945e18f429731919d0380eadcd7d21c28cc1e37f`, plus uncommitted working changes.
Owner requested implementation, deployment to existing local DEV and a further
USD 5 authority at USD 3/run. Existing unrelated Microsoft atlas integrity work
and all historical evidence/financial records are preserved.

## Problem and correction

Run `res_94460a4f7e9c1c1b8d0b44a37378e1c3` passed independent research review and
Attention/independent Attention review. All five findings were selected. The composer
returned UNRENDERABLE because a required August-date qualification was separate from
the finding's claim. It interpreted the required date as unselected additional
information. No final fidelity review ran. Cost USD 0.621232 was fully settled;
remaining aggregate authority was USD 4.769042. Neither tokens nor funding stopped
that run. Its original result remains unchanged.

New optional capability `brief-qualified-rendering:v0.1` selects rendering package
`brief-rendering-package-v0.4`, composer prompt `brief-composition-v0.11`, and
independent fidelity `brief-fidelity-v0.13`. Package v0.3 remains reserved for the
existing quarantined semantic-meaning path; this change does not activate it.
The selected-only handoff explicitly identifies its scope as selected findings
WITH their reviewed applicable required qualifications, dates, attribution,
uncertainties and unmet requirements. Existing exact required arrays and supported
citation references are retained; no private Attention rationale or unselected
research evidence is added to the composer's context.

The composer expresses this complete approved message clearly for the user. Separate
storage of a selected finding's supported date/qualification is not itself an
UNRENDERABLE conflict. Genuine contradictions, unsupported information and necessary
disclosure of DEFER/SUPPRESS information remain reasons to withhold. Merely calling
something a qualification or accepting it upstream cannot authorize excluded facts.
Independent fidelity still receives full evidence, selection and qualification
coverage; it retains its factual/permission veto. Publication validators require the
matching v0.11/v0.13 pair, complete qualifiers, exact fingerprints, citations, timing
and independent ACCEPT without material objections. Source-passage, IAM, ownership,
retention, licensing, financial and World/publication gates are unchanged. Full-evidence
review objections are never fed back into a selected-only composer retry.

Files: `agents/brief_qualification_rendering.py` contains versioned guidance;
`agents/brief_composer.py` routes the existing rendering/fidelity calls;
`core/final_brief.py` binds v0.4 scope and validates the new version pair;
`application/research_capabilities.py` and `bootstrap/research_execution.py` select
it only under the pinned capability. Legacy optional snapshots remain supported.
Their overlay explicitly clears the new flag, so they cannot inherit it from a newer
programme envelope, including when Attention is disabled. Legacy package/prompts and
published records retain their original behavior. No migration, framework, additional
agent/model stage or Agent #1 change was introduced.

## Review and deterministic evidence

Independent implementation reviewer `/root/review_correction_plan` found a legacy
snapshot flag leak in the first draft. It was fixed with exact old/new snapshot
and Attention ON/OFF regressions. Final review found no remaining blockers.

Retained replay reconstructed the original BriefInput/selection and verified both the
archived composition-input fingerprint and package fingerprint
`e762fed4ec161c6f9f76eb63893013a3de806907729124a5cdcee581686491c6`.
The private bundle stays outside Git; SHA-256
`fd510806862d5be02740d3503e201e10e18e27bf2abf0570808ab211f466372e`.
New v0.4 package fingerprint:
`b9bda733a7970fad8b8f8ed5c4ad033111b0a41a91e60884ac847bcaaab384b4`.
Scripted replay retained the date and passed control validation after a fixture
Fidelity ACCEPT; removing the date withheld before review; a cited fixture Fidelity
REJECT withheld after review. Zero paid calls and zero publication writes occurred.
The local composition enum PUBLISHED in the positive replay is a control result,
not an actual published brief or real-model acceptance.

Generic tests also cover excluded facts/paraphrases across every output field,
shared inseparable qualifiers, missing qualifications, stale packages, independent
veto and no private-objection backchannel. Fixture success proves control behavior,
not whether a live model will render correctly. Final live/browser acceptance remains
for the owner after deployment. No hosted CI, deployment outside local DEV, paid
semantic replay or new research execution is performed by this task.

Final test totals, deployment identity and funding verification follow below.


## Final verification and deployment

- Full unit command `.venv-ci/Scripts/python.exe -m pytest tests/unit -q --tb=short`:
  **2,939 PASS / 67 platform-prerequisite SKIP**, two existing warnings, 220.78 seconds.
  Focused qualification/disclosure/rendering controls: **56 PASS**.
- Ruff check/format PASS; Linux-target mypy PASS, 276 source files; diff whitespace
  checks PASS. Frozen corpora and quality-source digests were not changed.
- Isolated PostgreSQL tests: **30 PASS** across `test_final_briefs.py`,
  `test_research_history_context.py`, `test_research_financial_status.py` and
  `test_research_budget_freeze.py` (122.30 seconds).
- Real isolated Dapr/PostgreSQL workflow modes `attention`, `attention-world`,
  `attention-unrenderable` and `correction-attention-world` all pass the existing
  final-history/inbox/replay/owner/supersession checks. `attention` now specifically
  carries an approved historical date outside the claim through final publication.
  The conflict case remains withheld without a draft or fidelity call. The first
  campaign caught a fixture that incorrectly copied its date limitation into unmet
  requirements; this fixture was corrected. A second-run poll also timed out during
  concurrent verification. Both affected cases passed on repeat without changing
  production limits/timeouts: two PASS in 160.87 seconds. All four distinct modes
  have passing results; the initial failures are not live platform executions.
- Frontend: 161 tests PASS / 14 files; TypeScript/Vite build PASS. No UI code changes.
  No hosted CI, complete integration campaign, fresh-clone test, paid semantic call
  or manual authenticated browser acceptance was performed.

Deployed to the existing installation at 17:39 IST on 25 October 2026:
`C:/Users/ADMIN/repositories/pib-dev-main-fresh-20261024`, project
`pib-dev-eb623b6bf9eb`. Runtime image
`pib-dev-eb623b6bf9eb-runtime:approved-qualifications-v0.1`, immutable ID
`sha256:71ff08717db1c67acde3e133cb8856b6986a502d156a6987242f0b103acf4d11`.
Installed guidance SHA-256
`eb6166ffc4f887ef4078d9fc8960c58c2a31058903b7e42cc2df297f6e6ec25b`
matches this workspace. Previous image and private saved overlay are retained for
rollback; no migrations or storage replacement were required.

All six services are healthy; API `/healthz` and UI return HTTP 200. A normal
DEV-IAM-authorized read with model dispatch forbidden verifies retained result reads,
`research_available=true` and `rerun_eligible=true`, plus the newly loaded capability.
The earlier withheld run remains COMPLETED/WITHHELD; it is not rewritten or published.

## Additional funding and owner testing

The owner explicitly approved a **further USD 5** with **USD 3/run** in this request.
New immutable programme `research-e2e-diagnostic-v0.1-500k-usd3-20261025-04` was
installed with the existing approved-operator `install_program` mechanism and selected
by the private local configuration. New approval reference:
`owner-chat-20261025-second-additional-usd5-per-run-usd3`.
The predecessor held USD 5.390274 authority and USD 0.621232 settled exposure:
`5.390274 - 0.621232 + 5 = USD 9.769042` available in the active successor.
The prior programme is superseded in active configuration, not amended/replenished.
All historical programme/operation rows and prior private JSON bytes were verified
unchanged by before/after digests. The USD 0.155866 and USD 0.368622 historical
reservations remain unsettled. No UAT release or historical reconciliation occurred.

Active per-run limits: USD 3, 500,000 total tokens, 20,000 output tokens, 20 model
calls, 12 tools, 30 steps, one attempt per operation, 300-second operation timeout.
The source/model/privacy/publication configuration and expiry are unchanged:
26 October 2026 04:10:01 UTC / 09:40:01 IST. The tracked limits JSON remains the
reproducible USD 2 baseline; the owner-specific private programme carries USD 3/run.
Active configuration SHA-256:
`8af0871a96eac992187cb4b3d8b31b8c0981cd3f361fe351a1b07ae813160a63`.
A private approval receipt records arithmetic and predecessor exposure. Current
requests remain subject to normal token, monetary and independent publication gates;
finishing headroom is not a promise that every future payload fits.

No paid operation or new research run was triggered by implementation, replay,
funding installation, deployment or readiness checks. Recurring monitoring remains
OFF. The owner can refresh http://127.0.0.1:5174 and select Research again on the
completed run. That live run and final manual browser acceptance remain outstanding.
