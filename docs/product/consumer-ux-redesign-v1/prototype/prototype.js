/* Design fixture v0.2. No API, authentication, storage, timers or external assets. */
(() => {
  'use strict';
  const main = document.querySelector('main');
  const examples = [
    'Keep me updated about important home loan interest rate changes.',
    'Tell me about upcoming cultural events near me.',
    'Find reliable guidance for growing tomatoes in containers.'
  ];
  const initialTopics = () => [
    { id: 'loan', title: 'Home loan interest rates', text: examples[0], needs: false },
    { id: 'garden', title: 'Growing tomatoes in containers', text: examples[2], needs: false },
    { id: 'events', title: 'Cultural events near me', text: examples[1], needs: true }
  ];
  const state = { signed: false, route: 'landing', topic: 'loan', topics: initialTopics(),
    draft: '', email: '', change: '', answer: '', followup: '', correction: '', feedback: '',
    notice: '', research: 'available', monitor: 'ACTIVE', operator: true, eligible: false,
    brief: 'sufficient', older: false, historyMore: false, monitorMore: false,
    learn: false, use: false, knowledge: 'available', review: 'none', thread: 'active',
    mode: 'QUESTION', turns: [], question: 'single', error: 'offline', returnTo: 'home',
    confirm: '', historicalConsent: false, authError: '', wire: false, expanded: false };
  const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const button = (text, action, secondary = false, disabled = false) => `<button class="button${secondary ? ' secondary' : ''}" data-action="${h(action)}"${disabled ? ' disabled' : ''}>${h(text)}</button>`;
  const head = (eyebrow, title, text = '') => `<p class="eyebrow">${h(eyebrow)}</p><h1>${h(title)}</h1>${text ? `<p class="lead">${h(text)}</p>` : ''}`;
  const card = text => `<section class="card stack">${text}</section>`;
  const warning = text => `<div class="warning">${text}</div>`;
  const actions = text => `<div class="between section">${text}</div>`;
  const field = (id, label, value = '', max = 4000) => `<label class="field" for="${id}">${h(label)}</label><textarea class="textbox" id="${id}" maxlength="${max}" required>${h(value)}</textarea>`;
  const select = (id, label, options, value) => `<label class="field" for="${id}">${h(label)}</label><select class="textbox" id="${id}">${options.map(([key, text]) => `<option value="${key}"${key === value ? ' selected' : ''}>${h(text)}</option>`).join('')}</select>`;
  const topic = () => state.topics.find(t => t.id === state.topic);
  const date = iso => new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' }).format(new Date(iso)) + ' (India time, UTC+05:30)';
  function go(route, notice = '') {
    state.route = route; state.notice = notice;
    const hash = `#${route}/${state.topic}`;
    if (location.hash !== hash) history.pushState(null, '', hash);
    render();
  }
  const back = (route = 'topic', label = 'Back to topic') => button(`← ${label}`, `go:${route}`, true);
  function nav() {
    const links = [['home','Home'],['following','Following'],['privacy','Account & privacy']];
    const current = ['home','following','privacy'].includes(state.route) ? state.route : ['knowledge','correction'].includes(state.route) ? 'privacy' : 'following';
    const markup = links.map(([route, label]) => `<button data-action="go:${route}"${route === current ? ' aria-current="page"' : ''}>${label}</button>`).join('');
    document.querySelector('#side').innerHTML = state.signed ? markup : '';
    document.querySelector('#bottom').innerHTML = state.signed ? markup : '';
    document.querySelector('#accountTop').textContent = state.signed ? 'Account' : 'Sign in';
  }
  const topicCard = t => `<button class="item" data-action="open:${t.id}"><strong>${h(t.title)}</strong><span class="pill">${t.needs ? 'One more detail needed' : 'Request saved'}</span><span>${h(t.text)}</span></button>`;
  function landing() {
    return head('Tell → Discover → Explore', 'Make space for what matters.', 'Ask a question. Follow an interest. Understand what we found and what is still uncertain.') +
      actions(button('Get started', 'go:login') + '<span class="muted">Sign in with an email code</span>') +
      '<h2>A little inspiration</h2><p>Example requests, not live results.</p><div class="grid triple">' + examples.map((e,i) => `<button class="card example" data-action="example:${i}"><span class="eyebrow">${['Stay informed','Explore nearby','Understand more'][i]}</span><strong>${h(e)}</strong><span>Try this example →</span></button>`).join('') + '</div>' +
      card('<h2>More than an answer</h2><p>Read a clear brief, see the evidence and ask a follow-up. Availability depends on your request and access. Updates appear here when published.</p>');
  }
  function login() {
    return back('landing', 'Back') + head('Sign in', 'Your interests, in one place.', 'Demo only. Use an invented email address; no email is sent.') +
      card(`<form data-form="email"><label class="field" for="email">Email address</label><input class="textbox" id="email" type="email" required autocomplete="email" value="${h(state.email)}"><p>After signing in, review your draft before submitting it.</p>${button('Continue to email code','email')}</form>`) +
      (state.authError ? warning(h(state.authError)) : '') + authScenarios();
  }
  function otp() {
    return back('login','Change email') + head('Sign in','Check your email', `Simulated code step for ${state.email}. Nothing was sent.`) +
      card(`<form data-form="otp"><label class="field" for="code">Six-digit email code</label><input class="textbox" id="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" required aria-describedby="codehelp"><p id="codehelp">Enter any six digits to explore this demo. Paste is supported.</p>${button('Simulate sign-in','verify')}${button('Resend code','resend',true)}</form>`) + (state.authError ? warning(h(state.authError)) : '') + authScenarios();
  }
  function authScenarios() {
    return `<details class="review"><summary>Design review: sign-in scenarios</summary>${select('authScenario','Simulated outcome',[['','Ready'],['invalid','Invalid code'],['expired','Expired code'],['limited','Too many requests'],['unknown','Account unavailable'],['outage','Sign-in unavailable']],'')}${button('Show sign-in outcome','auth-outcome',true)}</details>`;
  }
  function home() {
    const needs = state.topics.find(t => t.needs);
    return head('Home','What matters to you?', 'Start with your own words. You can review our understanding before choosing what happens next.') +
      (needs ? card(`<h2>One more detail needed</h2><p>${h(needs.title)}</p>${button('Continue this request',`open:${needs.id}`)}`) : '') +
      `<form class="composer" data-form="create">${field('draft','What would you like to know or follow?',state.draft,8000)}<p class="small muted">Submitting saves a request for understanding. It does not turn on ongoing updates.</p>${button('Continue','create')}</form>` +
      '<h2 class="section">Things you follow</h2><div class="stack">' + (state.topics.length ? state.topics.slice(0,2).map(topicCard).join('') : '<p>You have no saved requests. Start with a question above.</p>') + '</div>';
  }
  function following() {
    return head('Following','Your interests, at a glance.', 'One-time questions and ongoing interests live here. Open a topic to check its actual update status.') +
      '<div class="stack">' + (state.topics.length ? state.topics.map(topicCard).join('') : card('<h2>Nothing here yet</h2><p>Tell us what you would like to know.</p>')) + '</div>' + actions(button('Ask something new','go:home'));
  }
  function detail() {
    const t = topic(); if (!t) return unavailable();
    return back('following','Following') + head('Your request',t.title) + card(`<h2>What we understood</h2><p>${h(t.text)}</p><p class="small muted">${t.needs ? 'A detail is still needed before this request can be saved.' : 'Request saved. This alone does not mean research or ongoing updates are running.'}</p>${t.changed ? warning('Your request changed. Earlier briefs answer the previous request.') : ''}${button(t.needs ? 'Answer the question' : 'Change this request',t.needs ? 'go:clarify' : 'go:edit',true)}`) +
      card('<h2>Findings</h2><p>Check the investigation status or read briefs published for this topic.</p>' + actions(button('Check investigation','go:research') + button('Briefs & history','go:briefs',true))) +
      card('<h2>Ongoing updates</h2><p>See whether checks are active, paused or unavailable.</p>' + button('Manage ongoing updates','go:monitor',true)) + actions(button('Remove from Following','confirm:topic',true));
  }
  function clarify() {
    const multiple = state.question === 'multiple';
    const typed = state.question === 'text';
    const textAllowed = state.question !== 'choices';
    return head('Understanding your request','One more detail', 'Synthetic question fixture. The real interface must show only the question and choices supplied by the service.') + card(`<form data-form="answer"><fieldset><legend>${typed ? 'Which area would you like to hear about?' : 'Which information would help you most?'}</legend>${typed ? field('answer','Your area',state.answer) : ['Changes to repayments','How rate changes work'].map((label,i) => `<label class="radio"><input type="${multiple ? 'checkbox' : 'radio'}" name="answerChoice" value="${i}"> ${label}</label>`).join('')}${!typed && textAllowed ? field('answer','Or answer in your own words',state.answer,8000).replace(' required','') : ''}</fieldset><p>No answer is selected for you.</p>${actions(button('Send answer','answer') + (state.question === 'optional' ? button('Skip for now','skip',true) : '') + back('home','Keep draft and return'))}</form>`);
  }
  function capture() {
    return head('Your request','Understanding your request', 'This is separate from an investigation. There is no promised completion time.') + card('<p role="status">Your request is being understood. You can return to Following to check it.</p>' + button('Return to Following','go:following',true)) + `<details class="review" open><summary>Design review: capture outcome</summary>${actions(button('Needs a detail','go:clarify',true) + button('Request saved','capture-saved') + button('Cannot complete','capture-failed',true))}</details>`;
  }
  function saved() {
    return head('Request saved','Here is what we understood.') + card(`<h2>${h(topic()?.title)}</h2><p>${h(topic()?.text)}</p><h3>Still unspecified</h3><p>No additional preferences were provided in this synthetic example.</p><p>Ongoing updates have not been activated. Check what is available for this request.</p>${button('Open this request','go:topic')}`);
  }
  function edit() {
    return back() + head('Change your request','What would you like to change?', 'We will review your change. Earlier briefs keep their original context.') + card(`<form data-form="edit">${field('change','Describe the change',state.change,8000)}${actions(button('Review change','edit') + back('topic','Cancel'))}</form>`);
  }
  const researchStates = {
    available: ['Not investigated yet','Your request is saved. You can deliberately request an investigation when access is available.'],
    queued: ['Waiting to begin','Your investigation has been accepted. You can leave this page and check back.'],
    running: ['Looking into it','Work is in progress. No completion time is promised.'],
    recovering: ['Temporarily waiting','Progress is retained while access is checked. Do not submit another investigation.'],
    published: ['An update is ready','Read the published brief with its evidence dates and limitations.'],
    partial: ['Some questions remain','A published brief gives a qualified answer. Read the missing evidence before using it.'],
    inconclusive: ['We could not establish an answer','A published brief explains the evidence gaps. This does not mean nothing changed.'],
    withheld: ['No publishable update is available','This attempt did not produce a published brief. This does not establish that nothing changed.'],
    empty: ['No published briefs yet','No published update is available here. A saved request is not a completed investigation.'],
    failed: ['We could not complete this investigation','No new brief was published by this attempt. Check its retained status before trying again.'],
    cancelled: ['Investigation stopped','Previously published briefs remain subject to their access rules. Stopping does not undo work already performed.'],
    unavailable: ['Investigation is unavailable','Your request is saved. Required access or operating permissions are unavailable.'],
    revoked: ['This result is not available','Access may have changed. No result content is shown.'],
    superseded: ['Your request has changed','This investigation concerns an earlier request. Check the current request before doing more.']
  };
  function research() {
    const [title,text] = researchStates[state.research];
    let controls = '';
    if (state.research === 'available') controls = button('Request investigation','confirm:research');
    if (['queued','running','recovering'].includes(state.research)) controls = button('Stop investigation','confirm:cancel',true);
    if (['published','partial','inconclusive'].includes(state.research)) controls = button('Read published brief',`read:${state.research === 'published' ? 'sufficient' : state.research}`);
    if (['published','partial','inconclusive','failed'].includes(state.research) && state.eligible) controls += button('Investigate again','confirm:rerun',true);
    return back() + head('Investigation',title,text) + card('<p>This view uses a selected example state. Reading or refreshing never starts work.</p>' + actions(controls + button('Check current status','refresh',true))) + (state.research !== 'revoked' ? button('Topic brief history','go:briefs',true) : '');
  }
  function briefs() {
    if (state.topic !== 'loan') return back() + head('Topic briefs','No published briefs in this example',topic()?.title || '') + card('<p>This request has no reading fixture. Do not mistake a different topic’s sample for its result.</p>' + button('Open home loan sample topic','open:loan',true));
    const blocked = ['revoked','withheld','empty'].includes(state.research);
    return back() + head('Topic briefs','Read at your own pace.', topic()?.title || '') + (blocked ? card('<h2>No available published briefs</h2><p>This does not mean there were no changes. Check the investigation status for this request.</p>' + button('Check investigation','go:research',true)) : '<div class="stack">' + [['sufficient','How a rate change can affect repayments'],['partial','Why the effect varies by loan'],['inconclusive','Can we establish your next repayment?']].map(([key,title]) => `<button class="item" data-action="read:${key}"><span class="pill">Invented sample · ${key === 'sufficient' ? 'What we found' : key === 'partial' ? 'Some questions remain' : 'No conclusion'}</span><strong>${title}</strong><span>Published ${date('2026-11-05T08:00:00Z')}</span></button>`).join('') + (state.historyMore ? `<button class="item" data-action="historical"><strong>Earlier brief: understanding the reset schedule</strong><span>Earlier version of your request · 1 Nov 2026</span></button>` : button('Show older briefs','older',true)) + '</div>');
  }
  function brief() {
    if (state.topic !== 'loan') return briefs();
    if (state.research === 'revoked') return unavailable();
    const inconclusive = state.brief === 'inconclusive';
    const partial = state.brief === 'partial';
    return back('briefs','Topic brief history') + head('Illustrative brief', inconclusive ? 'Can we establish your next repayment?' : 'How rate changes affect a home loan', topic()?.title || '') +
      card(`<article class="article"><span class="pill">${inconclusive ? 'We could not reach a conclusion' : partial ? 'Some questions remain' : 'What we found'}</span>${state.older ? warning('<strong>Earlier request</strong><p>This brief answers a previous version of your request. It is not an update for your current request.</p>') : ''}<p class="small">Published ${date('2026-11-05T08:00:00Z')}<br>Evidence checked through ${date('2026-11-04T12:00:00Z')}</p><h2>In brief</h2><p>${inconclusive ? 'We cannot establish your next repayment from the information available in this example.' : 'A floating-rate loan may change after a rate reset. A fixed-rate loan can behave differently. Your loan terms determine the effect.'}</p>${warning('<strong>What remains uncertain</strong><p>' + (inconclusive ? 'The loan terms, reset date and current rate are missing. There is no supported numerical estimate.' : partial ? 'We do not have the reset schedule. This answer explains the mechanism but cannot predict when a change applies.' : 'This invented example makes no claim about current rates or your loan. Check your agreement before making a decision.') + '</p>')}<h2>What matters</h2><p>${inconclusive ? 'Missing evidence prevents a conclusion; it does not demonstrate no change.' : 'Look for the rate type and reset clause in the loan agreement. A change in the headline rate alone does not establish your repayment.'}</p><details><summary>More explanation</summary><p>Repayments can depend on term length, outstanding balance and lender rules. This is sample reading content, not financial guidance.</p></details><h2>Evidence & sources</h2><p>No real sources were retrieved. The source card below demonstrates attribution and a finding-to-source relationship using an invented record.</p><div class="source"><h3>Example loan agreement guide</h3><p>Supports: the distinction between fixed and floating rates.<br>Checked 4 Nov 2026 · Attribution: Synthetic editorial fixture.<br>Permission: invented text only; no source passages reproduced.</p>${button('Inspect source example','go:sources',true)}</div>${inconclusive ? '<p>There is no source for a numerical repayment claim. No estimate is shown.</p>' : ''}<p class="small">Available history is limited by access, retention and source rights. Dates describe this sample only.</p></article>`) +
      card('<h2>Explore this brief</h2><p>Questions use this brief’s evidence. Further investigation is a separate action requiring permission.</p>' + actions(button('Ask about this brief','conversation:QUESTION') + button('Look further','conversation:INVESTIGATE',true) + button('Give feedback','go:feedback',true)));
  }
  function sources() {
    return back('brief','Brief') + head('Evidence','Check the source context', 'Illustrative records only. This prototype opens no external source.') + card('<h2>Example loan agreement guide</h2><p>Invented title · checked 4 Nov 2026 · supports the rate-type finding.</p><p>Attribution: Synthetic editorial fixture. No external content was fetched or licensed.</p><p>In the application, only permitted, validated HTTP(S) links may open. External destinations open in a new tab and are labelled.</p>' + button('Simulate unavailable source','source-missing',true)) + (state.notice ? '' : warning('Missing source mappings must read “Source unavailable”. Never substitute a search candidate or invent a citation.'));
  }
  function conversation() {
    if (state.thread === 'expired') return back('brief','Brief') + head('Conversation','Check access to continue', 'The viewing permission ended. Previous messages and drafts have been cleared from this view.') + button('Refresh access','thread-refresh');
    if (state.thread === 'removed') return back('brief','Brief') + head('Conversation','Conversation removed', 'Removal from this view does not promise erasure of retained records.') + button('Start another conversation','thread-new');
    const active = state.thread === 'running';
    const unavailable = state.thread === 'unavailable';
    return back('brief','Brief') + head('Explore','A conversation about this brief', 'Earlier answers are conversation history. They do not update the original brief.') +
      (state.older ? warning('You are discussing an earlier version of the request. Its evidence describes that earlier context.') : '') + card(`<h2>Messages</h2>${state.turns.length ? '<ol>' + state.turns.map(t => `<li><strong>You</strong><p>${h(t.text)}</p><strong>Example response</strong><p>${h(t.reply)}</p></li>`).join('') + '</ol>' : '<p>No messages yet.</p>'}${active ? '<p role="status">Working on this message. No other message can be sent yet.</p>' + button('Cancel remaining work','turn-cancel',true) : ''}${unavailable ? warning('Answers and investigations are unavailable right now. Available history can still be read while access is valid.') : ''}${state.thread === 'closed' ? '<p>This conversation is closed. Available history can still be read.</p>' + button('New conversation','thread-new') : `<form data-form="message">${select('mode','What would you like to do?',[['QUESTION','Ask about this brief'],['INVESTIGATE','Investigate a focused question'],['FEEDBACK','Give conversational feedback']],state.mode)}${field('followup','Your message',state.followup,state.mode === 'FEEDBACK' ? 2000 : 8000)}${state.mode === 'INVESTIGATE' ? warning('This requests new investigation within approved permissions. It may use the available investigation allowance; it is not just a question about existing evidence.') : ''}${state.older && state.mode === 'INVESTIGATE' ? '<label class="check"><input id="historicalConsent" type="checkbox"' + (state.historicalConsent ? ' checked' : '') + '> Investigate in the context of this earlier brief</label>' : ''}${actions(button(state.mode === 'INVESTIGATE' ? 'Review investigation request' : 'Send message','message',false,active || unavailable) + button('Close conversation','confirm:close',true,active))}</form>`}${button('Remove conversation','confirm:thread-remove',true)}`);
  }
  function feedback() {
    return back('brief','Brief') + head('Feedback','How could this brief be better?', 'Feedback is separate from questions and investigation. It does not automatically enable learning.') + card(`<form data-form="feedback">${select('feedbackKind','What is your feedback about?',[['RELEVANCE','Relevance to my request'],['USEFULNESS','How useful it was'],['CORRECTNESS','Something may be inaccurate']],'RELEVANCE')}${field('feedback','Tell us more',state.feedback,2000)}${button('Send feedback','feedback')}</form>`);
  }
  const monitorCopy = {
    ACTIVE: ['Keeping an eye on this','Checks are active in this example. A check is not a promise of a new published brief.'],
    ASSESSING: ['Checking whether we can follow this','Ongoing updates are not active while the request is assessed.'],
    PAUSED: ['Paused','Future scheduled work is paused. Previous briefs keep their existing access rules.'],
    BLOCKED: ['Ongoing updates need attention','A required permission or operating condition prevents new checks.'],
    UNSUPPORTED: ['Ongoing updates are not supported for this request','Your saved request and available briefs remain accessible.'],
    EXPIRED: ['Monitoring period ended','The allowed monitoring window has ended. No further checks are promised.'],
    COMPLETED: ['Finished','No further checks are scheduled. Reassessment is required before monitoring can start again.'],
    SUPERSEDED: ['Your request changed','The earlier schedule does not establish monitoring for the new request.'],
    NOT_MONITORED: ['No ongoing updates','A one-time request does not create an ongoing schedule.']
  };
  function monitor() {
    const [title,text] = monitorCopy[state.monitor];
    const enabled = state.operator;
    const controls = (['ACTIVE','ASSESSING','BLOCKED'].includes(state.monitor) ? button('Pause','monitor:PAUSED',true) : '') +
      (state.monitor === 'PAUSED' ? button('Resume','monitor:ACTIVE',false,!enabled) : '') +
      (['COMPLETED','BLOCKED'].includes(state.monitor) ? button('Reassess','monitor:ASSESSING',false,!enabled) : '') +
      (['ACTIVE','PAUSED'].includes(state.monitor) ? button('Finish ongoing updates','confirm:finish',true) : '');
    return back() + head('Ongoing updates',enabled ? title : 'Updates are not running right now',enabled ? text : 'Ongoing checks are temporarily disabled for everyone. Your request and history are preserved.') +
      card('<h2>Current status</h2><p>' + h(title) + '</p>' + (enabled && state.monitor === 'ACTIVE' ? `<p>Next planned check: ${date('2026-11-12T08:00:00Z')}. Timing is an example, not a delivery deadline.</p>` : '<p>No next check is promised in this state.</p>') + actions(controls)) +
      card('<h2>Check history</h2><ol><li>5 Nov 2026 · Completed · Published example brief. ' + button('Read linked brief','read:sufficient',true) + '</li><li>29 Oct 2026 · Completed · No published update. No claim of “no change”.</li>' + (state.monitorMore ? '<li>22 Oct 2026 · Cancelled · No brief.</li>' : '') + '</ol>' + (state.monitorMore ? '<p>End of example history.</p>' : button('Show earlier checks','monitor-older',true)));
  }
  function privacy() {
    return head('Account & privacy','Your information, your choice.', 'Remembering context and using it are separate choices. Both start off in this demo.') + card(`<h2>Personalization</h2><label class="check"><input id="learn" type="checkbox"${state.learn ? ' checked' : ''}><span><strong>Remember useful context</strong><br>Allow eligible interactions to contribute context. Turning off stops pending learning writes.</span></label><label class="check"><input id="use" type="checkbox"${state.use ? ' checked' : ''}><span><strong>Use remembered context</strong><br>Turning off stops its use, while keeping stored context.</span></label><p>Neither choice changes the other. Turning off is different from deleting stored context.</p>${button('Review remembered information','go:knowledge',true)}`) +
      card('<h2>Sign-in</h2><p>This is a temporary demo session. The proposed browser experience reuses Platform IAM sessions; staying signed in across browser restarts is not implemented here.</p>' + actions(button('Sign out of demo','signout',true) + button('Show interrupted sign-out','logout-uncertain',true)));
  }
  function knowledge() {
    const empty = state.knowledge === 'empty';
    return back('privacy','Account & privacy') + head('Remembered information','Review what is remembered', 'All records here are invented. Correcting a record does not enable automatic learning or use.') +
      (state.knowledge === 'unavailable' ? card('<h2>Information is unavailable</h2><p>We cannot confirm your saved information or choices. Refresh to check; no change has been made.</p>' + button('Refresh information','refresh',true)) :
        card(`<h2>${empty ? 'No active information' : 'Interested in container gardening'}</h2>${empty ? '<p>There is no active context in this example.</p>' : '<p>Basis: inferred from an eligible conversation. This interpretation may be incomplete.</p><p>Applies to gardening requests; not a general assumption about you.</p>' + actions(button('Correct this','go:correction',true) + button('Remove this information','confirm:knowledge',true))}${button('Add information for review','add-knowledge',true)}${!empty ? button('Clear all remembered information','confirm:clear',true) : ''}`)) +
      (state.review !== 'none' ? warning(`<strong>${h({pending:'Reviewing your correction',accepted:'Correction applied',unchanged:'Review completed without a change',failed:'We could not complete the review',denied:'This information cannot be stored under the privacy rules'}[state.review])}</strong><p>${state.review === 'pending' ? 'The review continues if you leave. Check here for its outcome.' : 'Your choices about learning and use have not changed.'}</p>`) : '');
  }
  function correction() {
    return back('knowledge','Remembered information') + head('Your information','What should we understand?', 'Your statement will be reviewed before it changes stored information.') + card(`<form data-form="correction">${field('correction','Your correction or information',state.correction)}${button('Send for review','correction')}</form>`);
  }
  const errors = {
    '400': ['Check your answer before continuing','A required detail is missing or the answer is not valid for the current question. Review the latest question; your unsent answer remains in this tab.'],
    offline: ['You appear to be offline','We cannot confirm the latest state. Your typed draft stays only in this open demo tab. Reconnect, then check status before resending.'],
    slow: ['This is taking longer','The last action may still be processing. Check the saved status instead of submitting it again.'],
    '401': ['Please sign in again','Your session ended. Protected content and drafts have been cleared. Sign in and check the request before repeating an action.'],
    '403': ['This action is not available','Your current access does not allow this action. No result is shown.'],
    '404': ['This item is not available','It may no longer be accessible. Return to Following to see available requests.'],
    '409': ['This changed while you were editing','Your draft is still in this tab. Load the latest version and review it before applying your change. Nothing was overwritten.'],
    '429': ['Please wait before trying again','There have been too many requests. Try later; do not keep submitting. Follow a retry time only when the service provides one.'],
    '5xx': ['We cannot confirm what happened','The action may have been accepted. Check its saved status before trying again.'],
    capture: ['We could not understand this request right now','Your request remains available to check. No investigation was started. Return to Following; do not create a duplicate to retry.']
  };
  function errorView() {
    const [title,text] = errors[state.error];
    const auth = state.error === '401';
    return head('Let’s get you back',title,text) + card(actions(button(auth ? 'Sign in' : state.error === '409' ? 'Load latest version' : 'Check saved status', auth ? 'go:login' : 'recover',false,state.error === '429') + button('Return to Following','go:following',true,!state.signed))) + (state.error === '409' && state.change ? card('<h2>Your unsent change</h2><p>' + h(state.change) + '</p>') : '');
  }
  function unavailable() { return head('Unavailable','This item is not available', 'Return to Following to see requests you can access.') + button('Following','go:following'); }
  const confirmations = {
    topic: ['Remove this request?','It will leave Following. This does not erase retained history, evidence or execution records.','Remove request'],
    research: ['Request an investigation?','This is a deliberate new investigation within existing permissions and allowance. It does not enable ongoing monitoring.','Request investigation'],
    rerun: ['Investigate again?','Eligibility must be confirmed by the service. This creates a new attempt; it does not replay uncertain work.','Start eligible investigation'],
    cancel: ['Stop this investigation?','Remaining work can be stopped. Work already performed and associated usage cannot be undone.','Stop remaining work'],
    finish: ['Finish ongoing updates?','No further checks will be scheduled. Starting again requires reassessment. Earlier briefs remain subject to access rules.','Finish updates'],
    close: ['Close this conversation?','You will no longer send messages in this conversation. Available history can still be read.','Close conversation'],
    'thread-remove': ['Remove this conversation?','It will leave this view. Retained records are governed by existing retention rules.','Remove conversation'],
    knowledge: ['Remove this information?','After confirmed removal, it stops being used. Source records, execution copies and backups may remain until cleanup is completed and verified.','Remove information'],
    clear: ['Clear all remembered information?','After confirmation, active context stops being used. Retained copies may remain until cleanup is completed and verified. This does not change your learning or use choices.','Clear information'],
    investigate: ['Investigate this focused question?','This starts a separate investigation when permitted. The original brief remains unchanged. No real work takes place in this demo.','Request focused investigation']
  };
  function confirm() {
    const [title,text,label] = confirmations[state.confirm];
    return head('Please confirm',title,text) + (state.confirm === 'investigate' ? card('<h2>Your question</h2><p>' + h(state.followup) + '</p>') : '') + actions(button('Keep as is','confirm-cancel',true) + button(label,'confirm-apply'));
  }
  function reviewControls() {
    return `<details class="review"${state.expanded ? ' open' : ''}><summary>Design review scenarios · outside consumer navigation</summary><p>These select invented states. They are not capabilities, operations or a security test.</p><div class="grid">${select('researchState','Investigation state',Object.entries(researchStates).map(([k,v]) => [k,v[0]]),state.research)}${select('monitorState','Monitoring state',Object.entries(monitorCopy).map(([k,v]) => [k,v[0]]),state.monitor)}${select('questionState','Question constraints',[['single','Single choice or text'],['multiple','Multiple choice or text'],['text','Text only'],['choices','Choices only; no text'],['optional','Skip permitted']],state.question)}${select('threadState','Conversation state',[['active','Active'],['unavailable','Execution unavailable'],['running','In progress'],['expired','Viewing permission expired'],['closed','Closed'],['removed','Removed']],state.thread)}${select('knowledgeState','Information availability',[['available','Available'],['empty','Empty'],['unavailable','Unavailable']],state.knowledge)}${select('correctionState','Correction outcome',[['none','No review'],['pending','Pending'],['accepted','Applied'],['unchanged','No change'],['failed','Failed'],['denied','Privacy refused']],state.review)}${select('errorState','Interruption',Object.entries(errors).map(([k,v]) => [k,v[0] + ' (' + k + ')']),state.error)}</div><label class="check"><input id="operator" type="checkbox"${state.operator ? ' checked' : ''}> Ongoing checks enabled</label><label class="check"><input id="eligible" type="checkbox"${state.eligible ? ' checked' : ''}> Service confirms a new attempt is eligible</label>${actions(button('Show interruption','show-error',true) + button('Empty Following','empty',true) + button('Low-fidelity layout','wire',true) + button('RTL layout fixture','rtl',true) + button('Expand text fixture','expand-text',true))}<p>Persistent sessions, real ownership checks, source rights and network recovery are specified, not implemented. Reload deliberately resets the demo.</p></details>`;
  }
  const screens = {landing,login,otp,home,following,topic:detail,clarify,capture,saved,edit,research,briefs,brief,sources,conversation,feedback,monitor,privacy,knowledge,correction,error:errorView,confirm};
  function render() {
    if (!state.signed && !['landing','login','otp','error'].includes(state.route)) state.route = 'login';
    if (!screens[state.route]) state.route = state.signed ? 'home' : 'landing';
    main.innerHTML = (state.notice ? `<div class="banner">${h(state.notice)}</div>` : '') + screens[state.route]() + (state.signed ? reviewControls() : '');
    document.body.classList.toggle('wire',state.wire);
    nav(); document.title = `${main.querySelector('h1')?.textContent || 'Your brief'} — Synthetic design demo`;
    document.querySelector('#announcer').textContent = state.notice;
    main.focus({preventScroll:true}); window.scrollTo(0,0);
  }
  function valid(id) { const el = document.getElementById(id); if (!el || !el.value.trim() || !el.checkValidity()) { el?.reportValidity(); el?.focus(); return false; } return true; }
  function clearProtected() {
    Object.assign(state,{signed:false,topics:initialTopics(),draft:'',email:'',change:'',answer:'',followup:'',correction:'',feedback:'',turns:[],learn:false,use:false,thread:'active',review:'none',knowledge:'available',older:false,historicalConsent:false});
  }
  function submit(kind) {
    if (kind === 'email') { if (!valid('email')) return; state.email = document.querySelector('#email').value; state.authError = ''; return go('otp'); }
    if (kind === 'otp') { if (!valid('code')) return; state.signed = true; state.authError = ''; return go('home','Demo sign-in complete. Review your draft before continuing.'); }
    if (kind === 'create') {
      if (!valid('draft')) return;
      state.draft = document.querySelector('#draft').value;
      const id = 'sample-' + (state.topics.filter(t => t.id.startsWith('sample-')).length + 1);
      state.topics.unshift({id,title:state.draft,text:state.draft,needs:true}); state.topic = id;
      return go('capture');
    }
    if (kind === 'answer') {
      const choices = [...document.querySelectorAll('input[name="answerChoice"]:checked')];
      if (choices.length && document.querySelector('#answer')?.value.trim()) return go('clarify','Choose the supplied choices or a typed answer, so your response is unambiguous.');
      if (!choices.length && !valid('answer')) return;
      if (topic()) topic().needs = false;
      return go('capture','Answer sent in this demo. The same request continues.');
    }
    if (kind === 'edit') { if (!valid('change')) return; state.change = document.querySelector('#change').value; return go('capture','Your change is being reviewed in this example.'); }
    if (kind === 'message') {
      if (state.thread !== 'active' || !valid('followup')) return;
      if (state.older && state.mode === 'INVESTIGATE' && !state.historicalConsent) return go('conversation','Confirm the earlier-brief context before requesting an investigation.');
      state.followup = document.querySelector('#followup').value;
      if (state.mode === 'INVESTIGATE') { state.confirm = 'investigate'; state.returnTo = 'conversation'; return go('confirm'); }
      state.turns.push({text:state.followup, reply:state.mode === 'FEEDBACK' ? 'Feedback received in the demo. No learning or adaptation is implied.' : 'Example answer: check the reset clause in your agreement. The sample source describes rate types, not your next repayment.'});
      state.followup = ''; return go('conversation','Example message recorded. No answer was generated.');
    }
    if (kind === 'feedback') { if (!valid('feedback')) return; state.feedback = ''; return go('feedback','Feedback received in this demo. No real submission or learning occurred.'); }
    if (kind === 'correction') { if (!valid('correction')) return; state.review = 'pending'; state.correction = ''; return go('knowledge','Correction sent for review in this demo.'); }
  }
  function handle(action) {
    const [kind,value] = action.split(':');
    if (kind === 'go') return go(value);
    if (kind === 'example') { state.draft = examples[Number(value)]; return go(state.signed ? 'home' : 'login'); }
    if (kind === 'open') { state.topic = value; return go('topic'); }
    if (kind === 'read') { state.brief = value; state.older = false; return go('brief'); }
    if (kind === 'conversation') { state.mode = value; return go('conversation'); }
    if (kind === 'monitor') { if (['ACTIVE','ASSESSING'].includes(value) && !state.operator) return; state.monitor = value; return go('monitor','Ongoing update status changed in the demo.'); }
    if (kind === 'confirm') { state.confirm = value; state.returnTo = state.route; return go('confirm'); }
    const forms = {email:'email',verify:'otp',create:'create',answer:'answer',edit:'edit',message:'message',feedback:'feedback',correction:'correction'};
    if (forms[action]) return submit(forms[action]);
    if (action === 'capture-saved') {
      if (topic()) { topic().needs = false; if (state.change) { topic().text = state.change; topic().changed = true; state.change = ''; } }
      state.draft = ''; return go('saved');
    }
    if (action === 'capture-failed') { state.error = 'capture'; state.returnTo = 'following'; return go('error'); }
    if (action === 'skip') return go('capture','Skipped only because this sample question permits it.');
    if (action === 'refresh') return go(state.route,'Example status checked. No work was started.');
    if (action === 'older') { state.historyMore = true; return render(); }
    if (action === 'historical') { state.older = true; state.brief = 'sufficient'; return go('brief'); }
    if (action === 'monitor-older') { state.monitorMore = true; return render(); }
    if (action === 'source-missing') return go('sources','Source unavailable. You can still read the brief with this limitation.');
    if (action === 'turn-cancel') { state.thread = 'active'; return go('conversation','Remaining work cancelled in the demo. Prior usage is not undone.'); }
    if (action === 'thread-new') { state.thread = 'active'; state.turns = []; return go('conversation'); }
    if (action === 'thread-refresh') { state.thread = 'active'; return go('conversation','Access rechecked in this demo; no previous messages restored.'); }
    if (action === 'add-knowledge') { state.correction = ''; return go('correction'); }
    if (action === 'confirm-cancel') return go(state.returnTo);
    if (action === 'confirm-apply') {
      const c = state.confirm;
      if (c === 'topic') { state.topics = state.topics.filter(t => t.id !== state.topic); return go('following','Request removed from the demo collection.'); }
      if (['research','rerun'].includes(c)) { if (c === 'rerun' && !state.eligible) return go('research','A new attempt is not eligible.'); state.research = 'queued'; return go('research'); }
      if (c === 'cancel') { state.research = 'cancelled'; return go('research'); }
      if (c === 'finish') { state.monitor = 'COMPLETED'; return go('monitor'); }
      if (c === 'close') { state.thread = 'closed'; return go('conversation'); }
      if (c === 'thread-remove') { state.thread = 'removed'; state.turns = []; state.followup = ''; return go('conversation'); }
      if (['knowledge','clear'].includes(c)) { state.knowledge = 'empty'; return go('knowledge','Active example information removed. Retained copies are not represented here.'); }
      if (c === 'investigate') { state.thread = 'running'; state.turns.push({text:state.followup,reply:'Focused investigation requested in this demo. No findings are available yet.'}); state.followup = ''; return go('conversation'); }
    }
    if (action === 'show-error') {
      state.returnTo = state.route;
      if (state.error === '401') clearProtected();
      return go('error');
    }
    if (action === 'recover') return go(state.error === '409' ? 'edit' : state.returnTo === 'error' ? 'following' : state.returnTo,'Latest example state loaded. Review before submitting again.');
    if (action === 'empty') { state.topics = []; return go('following'); }
    if (action === 'wire') { state.wire = !state.wire; return render(); }
    if (action === 'rtl') { document.documentElement.dir = document.documentElement.dir === 'rtl' ? 'ltr' : 'rtl'; return render(); }
    if (action === 'expand-text') { document.body.classList.toggle('expanded'); return render(); }
    if (action === 'resend') return go('otp','A new code would invalidate the previous code when confirmed by IAM. Nothing was sent in this demo.');
    if (action === 'auth-outcome') {
      const v = document.querySelector('#authScenario').value;
      state.authError = {invalid:'That code did not work. Check the code or request another.',expired:'That code has expired. Request a new code.',limited:'Please wait before requesting another code.',unknown:'We could not complete sign-in for this account. Check the address or use the account support path.',outage:'Sign-in is unavailable right now. Please try later.'}[v] || '';
      return render();
    }
    if (['signout','logout-uncertain'].includes(action)) { clearProtected(); return go('landing',action === 'signout' ? 'Signed out of this demo. No real session existed.' : 'Local demo content cleared. Server sign-out could not be confirmed; reconnect to finish signing out.'); }
  }
  document.addEventListener('click', event => {
    const target = event.target.closest('[data-action]');
    if (target) { event.preventDefault(); handle(target.dataset.action); }
  });
  document.addEventListener('submit', event => { if (event.target.dataset.form) { event.preventDefault(); submit(event.target.dataset.form); } });
  document.addEventListener('input', event => {
    const id = event.target.id;
    if (['draft','email','change','answer','followup','correction','feedback'].includes(id)) state[id] = event.target.value;
  });
  document.addEventListener('change', event => {
    const el = event.target;
    const map = {researchState:'research',monitorState:'monitor',questionState:'question',threadState:'thread',knowledgeState:'knowledge',correctionState:'review',errorState:'error'};
    if (map[el.id]) { state[map[el.id]] = el.value; state.expanded = true;
      if (el.id === 'threadState' && el.value === 'expired') { state.turns = []; state.followup = ''; }
      if (el.id === 'researchState' && el.value === 'revoked') state.turns = [];
      return render();
    }
    if (['learn','use','operator','eligible','historicalConsent'].includes(el.id)) { state[el.id] = el.checked; document.querySelector('#announcer').textContent = 'Choice updated in this demo.'; if (el.id === 'operator') render(); }
    if (el.id === 'mode') { state.mode = el.value; render(); }
  });
  document.querySelector('#accountTop').addEventListener('click',() => go(state.signed ? 'privacy' : 'login'));
  document.querySelector('#brand').addEventListener('click',e => { e.preventDefault(); go(state.signed ? 'home' : 'landing'); });
  window.addEventListener('popstate',() => {
    const [route,id] = location.hash.slice(1).split('/');
    state.route = route || (state.signed ? 'home' : 'landing'); if (id) state.topic = id; render();
  });
  // Refresh is intentionally anonymous. The real session bridge is tracked in #143.
  render();
})();
