# Copy and behavior catalogue — candidate v0.6

**Selected landing integration v0.7:** [Option A visual pack and focused checks](landing-option-a-review.md), following [owner decision](landing-option-a-decision.md). Static breadth-first collage, gardening guided sample and unchanged downstream journeys. Pending owner visual review; no full design acceptance.


**Current milestone: Issue #144, interactive example-led onboarding (candidate v0.6).** [Owner visual/product review pack, walkthrough, acceptance matrix and open decisions](onboarding-v0.6.md). Approved concept, design-only prototype; no production implementation or new broad review cycle.

**DESIGN CANDIDATE — PENDING OWNER VISUAL/PRODUCT REVIEW.**

Prior correction history: [v0.4 record](correction-cycle-v0.4.md), [R10 record](correction-r10-v0.5.md) and [bounded R10 behavioral verification with provenance limitation](https://github.com/suyog19/personalized-information-brief/issues/141#issuecomment-6656112171). R01–R09 closures are preserved. No independent acceptance is newly claimed for this onboarding design.

Use approved human-facing fields unchanged for questions, request descriptions, findings and qualifications. These strings describe presentation behavior, not a new semantic interpretation layer. Prototype scenarios are invented; no model writes UI copy on reads.

| Context | Heading / message | Action / interaction rule |
|---|---|---|
| Landing | Understand a question. Follow what matters. | Ask my own question / See how PIB works; eight static ideas with Explore once / Follow over time; no rotation |
| Draft-only inspiration | An idea to make your own | No prepared answer; explicit Use this wording only on empty draft; existing draft is never overwritten |
| Anonymous sample | Sample content - prewritten, not live research | Six prepared requests and answers, optional focus; no real submission or invented citation |
| Own-interest handoff | What would you like to explore? | Blank editable composer; exact entered draft kept in open tab through OTP; sign-in then deliberate review/submit |
| Following sample | Saved does not mean switched on. | No active checks; no notification promise; actual support and permissions gate controls |
| Home returning | Available briefs from your topics | Needs-input first, authorized per-topic preview, top Start a new request shortcut; no read/unread or global latest claim |
| Home no briefs | No available briefs to show. | No phantom updates; topic status/history fallback |
| Home first request | Start with something that matters to you. | Loaded empty collection only; guidance, composer and How PIB works revisit |
| Email | Sign in with an email code. | Email address; Continue; enter/paste allowed; required valid format |
| Code invalid / expired | That code did not work. / That code has expired. | Check or request new code; no raw IAM details |
| Account unavailable | We could not complete sign-in for this account. | Check address or use approved account support path; do not promise account provisioning |
| Rate limit | Please wait before trying again. | Respect returned retry time; no fake countdown; do not auto resend |
| Sign-in outage | Sign-in is unavailable right now. | Try later; retain only safe anonymous draft while tab stays open |
| Empty Home | What would you like to know or follow? | Visible label, no category/frequency wizard |
| Capture accepted | Understanding your request | One local in-flight operation; return to owned item; no research spinner |
| Capture delayed | This is taking longer. | Check saved status; don't create a second request |
| Capture failed | We could not understand this request right now. | Return to Following; recover exact item; never claim successful interpretation |
| Question | One more detail | Exact supplied question, choices and constraints; no default answer; skip only if supplied |
| Stale question | This question changed. Review the latest question before answering. | Keep unsent answer only in safe open-tab state; never apply to a new question silently |
| Simulated replacement question | A new question was supplied in this scenario. Previous-question selections are not applied. | New question identity; do not reuse earlier option IDs |
| Empty choice / text | Choose an answer. / Choose at least one answer. / Enter your answer. | Visible alert associated with focused fieldset; preserve same-question draft |
| Answer path | How would you like to answer? | Choose an answer / Use my own words; inactive draft stays separate and is not submitted |
| Skip navigation | Skip to content | Focus existing main without changing route, selection, history or draft |
| Saved | Here is what we understood. | Title/description/details/unresolved information from approved presentation; Open this request |
| Edit | What would you like to change? | Natural language, 8,000-character cap, re-review changed understanding; no direct canonical fields |
| Edit conflict | This changed while you were editing. | Preserve unsent change, load latest, explicitly review before reapplying; never overwrite |
| Remove | Remove this request? | Explain collection removal versus erasure; Keep as is / Remove request; no unsupported undo |
| Research untouched | Not investigated yet | Request investigation only if available; explicit confirmation |
| Queued / running | Waiting to begin / Looking into it | Return safely; stop eligible work; no estimate or percent |
| Recovering | Temporarily waiting | Progress retained; check status; no automatic replay or provider fallback |
| Start confirmation | Request an investigation? | Distinct from reading and monitoring; permission and allowance notice; no exact price invented |
| Eligible manual rerun | Investigate again? | Only settled eligible terminal manual attempt, available capability and current version; creates new attempt |
| Scheduled terminal attempt | Your scheduled check has finished. You may request a separate investigation if available. | Existing scheduled-terminal new-start path, current ETag. No `rerun_of` for scheduled attempt; specified variant, not separate prototype control |
| Failed | We could not complete this investigation | Check retained status; new attempt only with confirmed eligibility |
| Cancelled | Investigation stopped | Work already performed and usage not undone; old published briefs remain separate |
| No published update | No published briefs yet | No available brief; do not imply no change |
| Withheld | No publishable update is available | No rejected result body, evidence or diagnostics; no fabricated “nothing changed” |
| Sufficient | What we found | Summary, findings and source mapping; still show material limits |
| Partial | Some questions remain | Missing evidence visible before secondary explanation |
| Inconclusive | We could not reach a conclusion | Explicit inability to answer; no supported estimate; distinct from withheld |
| Superseded brief | Earlier request | Preserved original dates/context; current need link; no re-date as current |
| Revoked / inaccessible / expired retention | This item is not available | Clear protected content; Following; do not distinguish another owner's resource from absence |
| Incomplete or mismatched private URL | This item is not available | Do not guess prior brief/version/thread; same safe outcome regardless of prior navigation |
| Revoked research attempt | This investigation is not available | Do not show that attempt's result; separately authorized published history retains its own access rules |
| Unavailable history target | Linked brief is not available. | Keep permitted check-history facts; no reading action unless exact brief/version is accessible |
| Source missing / unsafe URL | Source unavailable | No substituted search result; show limitation; retry read only if safe |
| Source external | [Descriptive source title] — opens in new tab | Safe URL, attribution, checked date, rights/license/mapping where authorized; no link in this offline fixture |
| Ask | Ask about this brief | Existing evidence; readable thread; response qualifications next to claims |
| Investigate | Investigate a focused question | Separate action and confirmation; explicit earlier-brief context when historical; new work subject to permission |
| Conversation feedback | Give conversational feedback | A receipt is not an answer or learning result |
| Conversation input limit | 2,000 characters maximum for this action. Text is not shortened automatically. | Feedback limit is 2,000; Question/Investigate 8,000; explicit code-point validation, complete text and mode retained |
| Overlength message | This feedback has 2,500 characters. Use 2,000 or fewer. Your full text is kept. | Counts and mode label vary; associated visible alert, invalid field and focus; no turn/receipt/success |
| Required message | Enter your message. | Associated error and focus, no submission |
| Closed/removed entry action | Ask about this brief / Look further | Carry chosen action to new thread; no inherited consent or automatic investigation |
| Changed pending confirmation | Your message or action changed. Review it before requesting investigation. | Keep current draft/mode, require renewed review; no stale submission |
| R10 stale state | Review the current conversation | Explain Closed / unavailable / already working; no new investigation requested; safe unsent question retained in authorized open tab |
| R10 changed revision | This conversation changed. Review your question again before requesting investigation. | Active restoration cannot revive old confirmation; Return to conversation and explicitly review again |
| R10 closed unsent question | Your unsent question | Kept in this open tab; may be copied before a new conversation; do not reopen or transfer consent automatically |
| Conversation running | Working on this message | Disable another message; Cancel remaining work |
| Conversation execution unavailable | Answers and investigations are unavailable right now. | Do not enable send; available history may remain readable while viewing grant is valid |
| Conversation viewing grant ended | Check access to continue | Clear messages and draft; refresh authority, never retain stale protected thread |
| Conversation closed / removed | This conversation is closed. / Conversation removed. | Closed history readable only while authorized; removal is not retained-record erasure |
| Structured feedback | How could this brief be better? | Relevance / usefulness / correctness + explicit expression; stable operation receipt; no “we learned” claim |
| Scoped synthetic feedback receipt | Correctness / Usefulness / Relevance feedback received for “[brief title]” in this demo. | Match retained kind and exact brief; no real submission or learning occurred |
| Monitoring active | Keeping an eye on this | Show next investigation time only when returned and operator enabled; no delivery promise |
| Monitoring assessing | Checking whether we can follow this | Not active yet; eligible pause only |
| Monitoring paused | Paused | Future work paused; resume only when current authority permits |
| Monitoring blocked | Ongoing updates need attention | Current reason through approved copy; pause/reassess only if allowed |
| Monitoring unsupported | Ongoing updates are not supported for this request | Preserve request and briefs; no fake activation CTA |
| Monitoring expired | Monitoring period ended | No next check; no blanket resume |
| Monitoring completed | Finished | Reassessment before activation; not just unpause |
| Monitoring superseded | Your request changed | Prior schedule is not current activation |
| One-shot / unavailable service | No ongoing updates | A saved one-time question does not imply a schedule |
| Operator OFF | Updates are not running right now | Preserve schedule/history; suppress next check and activation/resume; no automatic restoration claim |
| History no publication | No published update | Not synonymous with no changes; only link actual authorized brief identities |
| Learn toggle | Remember useful context | Off by default; allow eligible interactions; off stops pending learning writes |
| Use toggle | Use remembered context | Independent; off stops use, keeps stored context |
| Explicit / observed / inferred / mixed context | Based on what you said / Based on past interactions / An interpretation, which may be uncertain / A mix of statements and interpretation | Include applicability and material limitations, do not overstate confidence |
| Knowledge empty / unavailable | No active information / Information is unavailable | Unavailable does not mean empty or that preferences are off; refresh |
| Correction pending | Reviewing your correction | Can leave and check later; no automatic acceptance |
| Correction applied / no change | Correction applied / Review completed without a change | Exact reviewed receipt, unchanged learning/use choices |
| Correction failure / privacy veto | We could not complete the review / This information cannot be stored under the privacy rules | Keep prior state unless actual receipt says otherwise; privacy refusal distinct from network error |
| Delete / clear | Remove this information? / Clear all remembered information? | Confirm active-use effect; retained source/execution/backups may await verified cleanup; no total-erasure claim |
| Consent/delete uncertain | We cannot confirm the change yet. | Reload generation/state; retain mutation identity and receipt, don't issue a fresh logical mutation |
| Offline / slow / 5xx | You appear to be offline / This is taking longer / We cannot confirm what happened | Draft in open tab; check state before replay, no implied success |
| 400 | Check your answer before continuing. | Field-level explanation, focus first invalid field; preserve content |
| 401 | Please sign in again | Clear protected drafts/content; restore only safe owned route after fresh authority; no copied session |
| 403 / 404 | This action is not available / This item is not available | No privileged or owner/existence disclosure |
| 409 | This changed while you were editing | Load latest, review draft; generation/revision authoritative |
| 429 | Please wait before trying again | Do not auto repeat; supplied retry time only |
| Sign out confirmed | Signed out | Revoke existing IAM session, clear local state/cookie across tabs, Back cannot reveal protected data; fixture says “of this demo” |
| Sign out uncertain | Local content cleared. Server sign-out could not be confirmed; reconnect to finish signing out. | Never assert revocation without receipt; persistent retry plan requires #143 design |
| Session on shared browser | Sign out when you finish on a shared device. | No cross-device promise, no bearer in browser storage; server expiry/revocation always authoritative |

Recovery policies are design requirements. The fixture changes local state and does not exercise HTTP, server receipts, permission revocation, retries, timing, retention or financial authorization. No email/push/team/billing/diagnostics consumer screens are proposed. See the [audit](api-journey-audit.md) for supported versus proposed boundaries.
