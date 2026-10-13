# Research owner browser acceptance checklist v1

This checklist is for the owner to exercise the integrated browser journey. It is not user acceptance, live semantic evaluation evidence, or permission to enable paid operations. Synthetic frontend fixtures verify UI plumbing only.

Research execution is disabled by default. The saved item must show **Not researched yet** and **Research is currently unavailable** without a **Research now** action until the server verifies the required IAM, source rights and integrated-project budget. Do not enable execution solely to make the button appear.

## Local startup and admission commands

From the repository root, use the existing supported local composition. `up` requires the configured OpenAI credential and current PII DEV workload AWS session; it must not use personal credentials copied into models or source payloads.

```powershell
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 status
```

The API defaults to `http://127.0.0.1:8123`. Start the existing React app with
`npm --prefix web run dev` and open `http://127.0.0.1:5173` for browser acceptance.
Its configured proxies route owner login to platform DEV and Product API calls to
the local runtime. For approved live research, prepare the reviewed `local-dev-private/research/program.json` containing the immutable approved programme, verified tariffs/limits and exact source rights. An independently licensed original-source configuration can operate with Exa discovery disabled. Supply required model credentials only through the supported environment/configuration boundary and set `PIB_RESEARCH_CONFIGURATION=/research-configuration/program.json` for the runtime. Enable the DEV diagnostic owner gate only for the intended owner. These configuration changes are not substitutes for signed deployed IAM or the source permissions.

The exact configuration schema is `pib.bootstrap.research.ResearchConfiguration`.
Generate an unpaid schema for review using the repository virtual environment:

```powershell
.venv\Scripts\python.exe -c "import json; from pib.bootstrap.research import ResearchConfiguration; print(json.dumps(ResearchConfiguration.model_json_schema(), indent=2))"
```

The owner approved the integrated USD30 budget on 2026-10-13: USD28 for research
(including USD6 protected for UAT) and USD2 for unchanged Agent #1/other local
formation calls. This approval does not grant provider/source rights. Use
`max_cost_usd=1.40`, `max_attempts=1`, `max_model_calls=20`, `max_tool_calls=12`,
`max_steps=20`, `max_output_tokens=8000`, `max_total_tokens=300000` and an appropriate
operation timeout (120 seconds) for the research programme. Tariff units are dollars
**per token**, so input `0.000002` and output `0.000010`. Programme expiry must not
outlive the admitted original-source rights/retention. A source grant includes exact host/path,
fetch/retain/display permission, expiry, retention and applicable attribution notice.
Set `source_policy_ref` to `pib.runtime.policy.fingerprint` of the configured
`source_rights` JSON list after all fields/defaults are serialized by the schema.
The approved model must match the existing application model. Do not use template
approval/rights references as actual permission.

Register the approved integrated programme using its actual approval reference;
preserve the independent source admission gates. Create a **new** private acceptance
ledger for Agent #1 with the actual new approval reference, `max_usd: 2`,
`max_calls: 60`, and initially empty `calls`. Explicitly set
`PIB_LOCAL_ACCEPTANCE_LEDGER=/acceptance/integrated-iteration0-agent1-budget.json`.
For the new ledger, use input and output tariff ceilings `0.000005` and
`0.000020` per token to reserve conservatively for the unchanged Agent #1
SDK cache-writing and automatic service-tier behavior. Research separately uses
standard service tier and explicit caching without write breakpoints.
Preserve previous acceptance/PR #72 ledgers. Any other local non-research model
calls consume this same USD2 ceiling; do not fund them separately by accident.
No programme is registered and no ledger is created by these instructions alone.
Keep the selected ledger, research configuration and DEV diagnostic owner environment
settings present for every `up` or `restart-app`; the script restores its process
environment afterwards. An unset selection must not fall back to an older allowance
when executing the integrated study.

The owner's latest instruction authorizes bounded PIB retention and owner display of provider results under the trusted `OWNER_DIRECTED_PIB_RETENTION` policy. This supersedes the earlier operational `EXA_RESULT_RETENTION_DISPLAY_NOT_ADMITTED` gate recorded in the [rights assessment on PR #73](https://github.com/suyog19/personalized-information-brief/pull/73#issuecomment-6138686957). Record owner authority truthfully; this instruction does not establish verification of an external vendor licence or agreement. Provider-result metadata must retain its provider provenance and must not be relabelled as independently acquired original-source evidence. Existing privacy, owner scope, source access, bounded retention, revocation and security controls still apply.

Independently licensed original-source execution remains an optional capability when discovery is disabled or unavailable. With signed IAM, admitted source grants and the approved registered budget, the ordinary page may offer **Research now** without requiring every discovery provider. The agent can inspect authorized original sources directly and follow admitted source paths; source-only access does not establish general-web discovery coverage. Workbench attribution and acquisition/provenance must identify the actual acquisition path and any source licence/notice supplied by its registered grant. Signed owner IAM preflight still precedes paid execution.

Once those approvals and the reviewed configuration exist:

```powershell
.\scripts\local-dev.ps1 install-research
.\scripts\local-dev.ps1 restart-app
.\scripts\local-dev.ps1 research-preflight
```

`research-preflight` prompts for the current owner bearer session using hidden input and verifies signed allow/deny, programme registration, provider/source configuration and diagnostic owner admission without a paid model/provider dispatch. Do not paste a session token into a command line. A failed preflight blocks live execution; preserve the failure evidence and resolve the external gate.

The protected UAT reserve remains unavailable to development. Only after the owner's explicit authorized UAT phase release, record its approval reference using the existing operator command. This release does not increase or replenish the approved aggregate budget:

```powershell
.\scripts\local-dev.ps1 release-research-uat -ApprovalReference '<actual owner UAT release reference>'
```

For an unpaid browser/API wiring check, first build the frontend, then run the isolated fixture below. It uses real HTTP, PostgreSQL and Dapr, with synthetic identity/model/source adapters; it proves no live intelligence or source rights and supplies no live approval:

```powershell
npm --prefix web run build
.\scripts\test-research-browser.ps1 -Case supported
.\scripts\test-research-browser.ps1 -Case partial
.\scripts\test-research-browser.ps1 -Case source-only
```

## Preconditions

- Use the existing application and an authorized owner account. Never place credentials in URLs or browser storage.
- Confirm current deployed IAM permits research execution and the DEV owner diagnostic capability. Confirm denied identities remain denied.
- Confirm approved provider/source rights, retention and budget gates before a live research request. This document supplies none of those approvals.
- Select a saved accepted intent whose conversation and canonical version can be inspected. Keep a second owner account for isolation checks.

## Ordinary saved-item journey

1. Sign in and open the saved item. Verify its description, requirements and accepted intent still reflect the original Agent #1 interaction.
2. When approved execution is available, click **Research now** twice quickly. There must be one opaque research run and one logical start, not two charged runs.
3. Observe **Research queued** or **Research in progress** only while active. Navigate away and return. Refresh and sign in again; the retained run must reload without another start.
4. Check that a published result states **Supported result**, **Partial result** or **Inconclusive result** according to its retained outcome. Partial results must retain unresolved requirements and material limitations. Technical failure, cancellation, supersession, revoked access and withheld publication must remain distinguishable.
5. Inspect briefing findings and source links. Links open an HTTP(S) source safely; source text never executes as HTML. An unavailable source must not become a fabricated citation.
6. Confirm the normal saved page omits diagnostic event payloads, source excerpts, evaluator internals and cost/token counters.
7. Only when the server marks a completed run eligible and execution remains approved, **Research again** offers a new paid run with a budget notice. A settled semantic-output failure may also become eligible after a relevant deployed research-version improvement and server financial checks; its notice must explicitly state that the server confirmed settlement. Clicking explicitly links the predecessor. Double-clicking must create one successor; refresh/relogin must read that successor without another rerun. Unsettled, cancelled, superseded, active or revoked runs must never offer this action or retry automatically. Missing eligibility is a denial, not permission inferred from a terminal label.

## Five owner Workbench views

Use **View research details** when the server grants diagnostics. Verify keyboard activation of every view, focus on its heading, readable text at approximately 360 px and desktop width, and no horizontal overflow outside the expandable JSON pane.

1. **Conversation:** original retained utterances in order, with explicit historical gaps and available timestamps. It must not regenerate missing history.
2. **Finalized intent:** exact accepted canonical reference/version, readable semantic fields, requirements and unresolved information; expandable trusted canonical JSON and provenance.
3. **Research activity:** current version-bound opaque run, truthful status, chronological persisted actions, references, authorized inspected passages, and recorded usage. Distinguish Runtime accounting/reservations from the programme's known committed cost and conservative unresolved-charge exposure for this run; zero Runtime reservation does not prove every provider charge has settled. The current-run selector must not invent historical runs. Expand relevant action data to inspect decisions, gaps and stopping evidence. Inspect the source's independently acquired or controlled-fixture origin, source mapping and licence link when the registered grant supplies them. The attribution notice must remain readable plain text and refer to the actual original source; it must not relabel unadmitted provider results as licensed evidence.
4. **Final result:** the actual published briefing, citations and limitations. A withheld proposal must be marked diagnostic-only and must not appear as an approved briefing. Revoked or superseded runs must not expose a current result.
5. **Evaluation:** independent verdict, review criteria/time, end-to-end summary and caveats when available, material objections, observed checkpoint assessments and explicit publication eligibility/reason. **Not evaluated** must never resemble approval.

Use **Export research record** only in the DEV owner Workbench to save an authorized JSON projection for a private independent audit. Each explicit click performs a fresh exact-version server read before creating the download; stale, denied or expired source-bearing records must not download cached data. The JSON contains the permitted conversation, accepted intent, research observations, timeline and review, never browser credentials. Store exports outside Git and keep them owner-private. Follow the authoritative `research.retention_until` deadline in the record and remove local audit copies when it expires or their access is revoked; a downloaded file cannot enforce server revocation itself.

## Source-to-claim audit

For at least one supported finding and each material caveat, open the cited original source and compare the exact authorized inspected passage with the claim. Audit **every assertion in the briefing summary** as well; supported findings cannot certify an unsupported summary. Check scope, dates, numbers, causality and exclusions. Search snippets and titles do not establish support. Check an honest partial/inconclusive case as well. Record any automated evaluator acceptance of a materially unsupported claim as a defect; an empty objection list is not human gold.

## Lifecycle and recovery drills

- Cancel an active run. The UI must stop reporting activity once cancellation is terminal; late callbacks must not publish a result.
- Edit the saved intent while research is active. Reopen the item and Workbench: the new accepted version must not display the old briefing as current. Inspect any explicitly superseded read without reactivating it.
- Delete an item while research is active. It must disappear from the list; reopening its URL must conceal research and must not resurrect the item.
- Verify owner B cannot read owner A's research or Workbench. A disabled diagnostic capability must remove access even if the Workbench URL is known.
- Refresh/relogin after completed, failed and cancelled runs. Recovered reads must preserve status and must not silently resubmit an uncertain charged operation.
- Revoke source/research authorization or expire retention under an approved operator drill, then perform a fresh read. Protected briefing/passages must disappear with a truthful unavailable/revoked state.
- Exercise a real runtime/API restart using the delivery register's commands. Preserve run identity and check persisted actions/results after reconnection; never repair by blindly starting a second paid run.

Record the accepted canonical version, opaque run ID, outcome/publication disposition, source-audit observations and any UX defects. Explicitly confirm owner browser acceptance only after completing the applicable live checks. Until then, user acceptance remains pending; live gates and budget may still block these exercises.


## Secure operator live-study command

After local startup and programme admission, the approved owner can run
`./scripts/research-live-study.ps1 -Email '<owner email>' -Dispatch`. The command
requests an OTP, accepts it only in a hidden local console prompt, keeps the
bearer in memory, verifies signed preflight and dispatches the fixed six-case DEV
batch through the real Product API. Without `-Dispatch` it prints a plan and
makes no HTTP or paid calls. The Gmail connector may withhold authentication
codes, in which case enter the code from your own inbox locally.

If Agent #1 asks for clarification, answer in the normal browser, then run the
same command with `-Resume`. It will read the existing item/run, not recreate
an uncertain mutation. Independent source and summary audits remain mandatory
before semantic acceptance. Journals and source-bearing exports stay under
ignored `local-dev-private/research-study`; purge them by their recorded
`retention_until`. For retests use `-Mode retest -BaselineJournal` with the exact
completed, settled baseline journal; fresh validation uses `-Mode validation`.
These modes do not release or borrow the protected UAT reserve.
