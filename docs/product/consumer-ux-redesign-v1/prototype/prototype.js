/* Design fixture v0.7. Selected static collage; existing onboarding/state guards retained. */
(() => {
  'use strict';
  const main = document.querySelector('main');
  const examples = [
    'Keep me updated about important home loan interest rate changes.',
    'Tell me about upcoming cultural events near me.',
    'Find reliable guidance for growing tomatoes in containers.'
  ];
  let sequence = 0;
  const newThread = (mode='QUESTION') => ({ id:`thread-${++sequence}`, revision:0,state:'active', grant:'available', turns:[], draft:'', mode, messageError:'',historicalConsent:false });
  function makeBrief(id,title,assessment,needVersion) {
    const thread = newThread();
    return {id,title,assessment,needVersion,grant:'available',entryMode:null,feedback:{kind:'RELEVANCE',expression:'',receipt:''},threads:[thread],selectedThread:thread.id};
  }
  const suppliedQuestion = (kind='single') => ({id:`question-${++sequence}`,kind,
    text:kind === 'text' ? 'Which area would you like to hear about?' : 'Which information would help you most?',
    options:kind === 'text' ? [] : [{id:'overview',label:'Key developments and a summary'},{id:'background',label:'Background and explanation'}],
    multiple:kind === 'multiple',allow_text:kind !== 'choices',allow_skip:kind === 'optional'});
  function makeTopic(id,title,text,overrides={}) {
    return {id,title,text,originalExpression:text,changes:[],state:'saved',question:null,needVersion:1,grant:'available',change:'',pendingChange:'',
      research:'available',eligible:false,briefs:[],selectedBrief:'',selectedVersion:null,
      monitoring:{status:'NOT_MONITORED',cadence:'One-time request',next:null,history:[],more:false},
      questionDrafts:{},historyMore:false,...overrides};
  }
  const initialTopics = () => [
    makeTopic('loan','Home loan interest rates',examples[0],{needVersion:2,
      briefs:[makeBrief('sufficient','How a rate change can affect repayments','sufficient',2),makeBrief('partial','Why the effect varies by loan','partial',2),makeBrief('inconclusive','Can we establish your next repayment?','inconclusive',2),makeBrief('earlier','Understanding the reset schedule','sufficient',1)],selectedBrief:'sufficient',selectedVersion:2,
      monitoring:{status:'ACTIVE',cadence:'Weekly checks (synthetic schedule)',next:'2026-11-12T08:00:00Z',more:false,history:[
        {date:'5 Nov 2026',status:'Completed',briefId:'sufficient',needVersion:2},
        {date:'29 Oct 2026',status:'Completed',briefId:null},
        {date:'22 Oct 2026',status:'Cancelled',briefId:null}]} }),
    makeTopic('garden','Growing tomatoes in containers',examples[2]),
    makeTopic('events','Cultural events near me',examples[1],{state:'needs_input',question:suppliedQuestion('text'),monitoring:{status:'UNSUPPORTED',cadence:'No supported schedule',next:null,history:[],more:false}})
  ];
  const state = { signed: false, route: 'landing', topic: 'loan', topics: initialTopics(),
    draft: '', email: '', correction: '', notice:'',operator:true,
    learn:false,use:false,knowledge:'available',review:'none',error:'offline',returnTo:'home',
    confirm:'',confirmContext:null,confirmSubmission:null,returnContext:null,routeInvalid:false,authError:'',wire:false,expanded:false };
  const sampleFixtures = {
    car:{area:'Everyday technology',title:'Is an electric car worth considering?',intent:'Understand the trade-offs before deciding what to investigate next.',choices:['Everyday convenience','What affects the cost'],findings:['Charging access can shape how convenient an electric car would be.','Purchase price alone would not explain the total cost.'],gap:'This sample cannot tell whether a car fits your circumstances. It has no local prices, charging data or personal details.',question:'What would I need to check first?',answer:'Start with charging access and typical journeys, then compare costs using sources relevant to you. This prepared answer does not recommend a purchase.',recurring:false},
    loan:{area:'Money & everyday decisions',title:'Keep me updated about home loan interest rates.',intent:'Follow meaningful changes in home loan rates and understand what they could mean.',choices:['Understand rate changes','Understand repayment effects'],findings:['A headline rate change may affect different loan agreements differently.','A reset clause would matter when checking when a change could apply.'],gap:'There are no current rates or lender sources in this sample. It cannot establish any repayment or provide financial advice.',question:'Would a rate change affect every loan?',answer:'Not necessarily. Agreement type and reset terms would need checking. This prepared answer does not predict a repayment.',recurring:true},
    garden:{area:'Everyday life',title:'How can I grow healthy vegetables in a small balcony?',intent:'Explore a practical starting point for growing vegetables on a small balcony, considering light, space and suitable containers.',choices:['Understanding the available light','Choosing suitable containers'],findings:['First note how much direct light reaches the balcony; that would help narrow the vegetables to investigate.','Check container space, drainage and safe placement before choosing plants. A real brief would need guidance suitable for the vegetables and conditions.'],gap:'This prepared example has not assessed your balcony, climate, building rules or suitable vegetables. It cannot promise a healthy crop or establish safe loads or placement.',question:'What if my balcony gets very little sunlight?',answer:'A real next step would be to check guidance for vegetables suited to the light available, or consider another growing location. This prewritten answer has not assessed your balcony or selected plants for you.',recurring:false},
    food:{area:'Food & daily life',title:'How can I plan meals with less waste?',intent:'Understand practical ways to use ingredients before they go unused.',choices:['Planning a few meals','Using what is already available'],findings:['Knowing what is available can help with planning.','Storage and food safety advice would need reliable sources.'],gap:'This is not a food-safety assessment or a diet plan. No allergies, facilities or dietary preferences are assumed.',question:'Where could I start?',answer:'A small inventory could be a starting point. For storage and safety, a real brief would need appropriate, up-to-date sources.',recurring:false},
    space:{area:'Science & discovery',title:'Help me follow discoveries about space.',intent:'Follow significant space discoveries and understand what the evidence supports.',choices:['Planetary discoveries','How discoveries are checked'],findings:['An early observation and a confirmed finding are different.','The source and limitations would help explain what a discovery means.'],gap:'No real discovery or current mission update is reported here. The source cards below are placeholders only.',question:'How would I know what is established?',answer:'A real brief should identify the observations, supporting sources and remaining uncertainty. This is a prepared explanation, not a current research result.',recurring:true},
    stories:{area:'Arts & culture',title:'Help me explore short stories.',intent:'Discover ways to explore short stories without assuming a language, budget or prior knowledge.',choices:['Try a new theme','Find a starting point'],findings:['A theme can provide a starting point for exploration.','Availability, language and source rights would need checking before recommending a specific text.'],gap:'No books, availability, prices or access rights have been checked. This sample does not promise access to a particular work.',question:'Do I need to know what I like already?',answer:'You could begin with a theme that interests you and refine the request later. This response is prewritten; it is not a personal recommendation.',recurring:false}
  };
  Object.assign(state,{sampleId:'garden',sampleProgress:{},inspiration:'',entryReturn:'landing',homeFixture:'returning'});
  const inspirationPrompts={career:'Which skills could help me explore a different career?',culture:'Keep me informed about cultural events that interest me.',travel:'What should I learn before visiting a new place?',wellbeing:'How can I make sense of general advice about sleep?'};
  const guestRoutes=['landing','ideas','sample','interpret','samplebrief','samplefollow','samplechecks','start'];
  const sample = () => sampleFixtures[state.sampleId];
  const sampleProgress = () => state.sampleProgress[state.sampleId] ||= {choice:'',answer:false};
  const h = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const button = (text, action, secondary = false, disabled = false) => `<button class="button${secondary ? ' secondary' : ''}" data-action="${h(action)}"${disabled ? ' disabled' : ''}>${h(text)}</button>`;
  const head = (eyebrow, title, text = '') => `<p class="eyebrow">${h(eyebrow)}</p><h1>${h(title)}</h1>${text ? `<p class="lead">${h(text)}</p>` : ''}`;
  const card = text => `<section class="card stack">${text}</section>`;
  const warning = text => `<div class="warning">${text}</div>`;
  const actions = text => `<div class="between section">${text}</div>`;
  const field = (id, label, value = '', max = 4000) => `<label class="field" for="${id}">${h(label)}</label><textarea class="textbox" id="${id}" maxlength="${max}" required>${h(value)}</textarea>`;
  const select = (id, label, options, value) => `<label class="field" for="${id}">${h(label)}</label><select class="textbox" id="${id}">${options.map(([key, text]) => `<option value="${key}"${key === value ? ' selected' : ''}>${h(text)}</option>`).join('')}</select>`;
  const topic = () => state.topics.find(t => t.id === state.topic);
  const selectedBrief = () => topic()?.briefs.find(b => b.id === topic().selectedBrief && b.needVersion === topic().selectedVersion);
  const selectedThread = () => selectedBrief()?.threads.find(t=>t.id === selectedBrief().selectedThread);
  const isHistorical = () => !!selectedBrief() && selectedBrief().needVersion !== topic()?.needVersion;
  const briefAllowed = b => !!topic() && topic().grant === 'available' && !!b && b.grant === 'available';
  function questionDraft() {
    const t=topic(),q=t?.question;
    if (!q) return null;
    return t.questionDrafts[q.id] ||= {choices:[],text:'',path:q.allow_text && !q.options.length ? 'text' : 'choices',error:''};
  }
  function routeContext() { return {topic:state.topic,brief:topic()?.selectedBrief,version:topic()?.selectedVersion,thread:selectedThread()?.id}; }
  function restoreContext(c) {
    if (!c) return; state.topic=c.topic;
    if (topic()) { topic().selectedBrief=c.brief; topic().selectedVersion=c.version;
      if(selectedBrief() && c.thread) selectedBrief().selectedThread=c.thread; }
  }
  function routeHash(route) {
    if(['sample','interpret','samplebrief','samplefollow','samplechecks'].includes(route))return '#'+route+'/'+state.sampleId;
    if(guestRoutes.includes(route))return '#'+route;
    const c=routeContext();
    return '#'+[route,c.topic,c.brief||'',c.version??'',c.thread||''].map(x=>encodeURIComponent(x)).join('/');
  }
  function selectBrief(id) {
    const b=topic()?.briefs.find(b=>b.id===id);
    if(b) { topic().selectedBrief=b.id; topic().selectedVersion=b.needVersion; }
    return b;
  }
  function clearBriefView(b) {
    if(!b) return;
    b.feedback={kind:'RELEVANCE',expression:'',receipt:''};
    b.entryMode=null;
    b.threads.forEach(t=>{t.turns=[];t.draft='';t.messageError='';t.historicalConsent=false;});
  }
  function routeAllowed() {
    if(state.routeInvalid)return false;
    const route=state.route === 'confirm' ? state.returnTo : state.route;
    if(['topic','clarify','capture','saved','edit','research','briefs','monitor','brief','sources','conversation','feedback'].includes(route) && (!topic() || topic().grant!=='available')) return false;
    if(['brief','sources','conversation','feedback'].includes(route) && !briefAllowed(selectedBrief())) return false;
    if(route === 'conversation' && selectedThread()?.grant === 'revoked') return false;
    return true;
  }
  const date = iso => new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' }).format(new Date(iso)) + ' (India time, UTC+05:30)';
  function go(route, notice = '') {
    state.route = route; state.notice = notice;
    const hash = routeHash(route);
    state.routeInvalid=!parseRoute(hash).valid;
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
  const captureLabel = t => ({working:'Understanding your request',needs_input:'One more detail needed',saved:'Request saved',error:'Request needs attention'}[t.state]);
  const topicCard = t => `<button class="item" data-action="open:${t.id}"><strong>${h(t.title)}</strong><span class="pill">${captureLabel(t)}</span><span>${h(t.text)}</span></button>`;
  function landing() {
    const topics=[
      ['Everyday life','How can I grow vegetables on a small balcony?','Explore once','sample-pick:garden','Prepared sample'],
      ['Money','What could a rate change mean for a home loan?','Follow over time','sample-pick:loan','Prepared sample'],
      ['Learning & career',inspirationPrompts.career,'Explore once','inspire:career','Draft an idea'],
      ['Culture',inspirationPrompts.culture,'Follow over time','inspire:culture','Draft an idea'],
      ['Science','Help me follow discoveries about space.','Follow over time','sample-pick:space','Prepared sample'],
      ['Technology','Is an electric car worth considering?','Explore once','sample-pick:car','Prepared sample'],
      ['Travel',inspirationPrompts.travel,'Explore once','inspire:travel','Draft an idea'],
      ['Wellbeing information',inspirationPrompts.wellbeing,'Explore once','inspire:wellbeing','Draft an idea']
    ];
    return '<section class="collage-hero" aria-labelledby="landing-title"><p class="eyebrow">Your information companion</p><h1 id="landing-title">Understand a question.<br><em>Follow what matters.</em></h1><p class="lead">Explore a question once, or stay informed about an interest over time. Start with what you want to know.</p>'+actions(button('Ask my own question','own-start')+button('See how PIB works','sample-pick:garden',true))+'<p class="small muted">Skip the examples, or try the short prepared tour. No sign-in needed to explore.</p></section>'+
      '<section class="stack topic-section" aria-labelledby="topic-collage-title"><div class="collage-heading"><div><p class="eyebrow">Many interests. One place.</p><h2 id="topic-collage-title">A few places to begin.</h2></div><p>From science and culture to travel and everyday life. Ideas, not required categories; availability varies.</p></div><p class="sample-label">Illustrative examples · no live answers or active checks</p><div class="topic-collage">'+topics.map(([area,prompt,mode,action,note],i)=>`<button class="topic-tile topic-tone-${i}" data-action="${action}"><span class="tile-top"><span class="tile-mark" aria-hidden="true">${['✳','◇','↗','♫','✦','⌘','↗','♡'][i]}</span><span class="tile-mode">${mode}</span></span><span class="eyebrow">${h(area)}</span><strong>${h(prompt)}</strong><span class="tile-action">${note} <span aria-hidden="true">→</span></span></button>`).join('')+'</div></section>'+
      '<section class="guided-sample" aria-labelledby="guided-title"><div><p class="eyebrow">One example, not the whole story</p><h2 id="guided-title">See a question become a clearer picture.</h2><p>Try the four-step balcony-gardening sample: your request, what was understood, a sample brief, then a prepared follow-up.</p></div><div>'+button('Try the guided example','sample-pick:garden')+'<p class="small">Prewritten sample. Nothing is researched, saved or switched on.</p></div></section>'+actions(button('Browse all prepared examples','go:ideas',true)+button('Start with my own request','own-start',true));
  }
  function sampleLinks(previous='landing',includeOwn=true) {
    return '<div class="sample-exits">'+button('Back','go:'+previous,true)+button('Try another example','go:ideas',true)+(includeOwn?button('Try with my own interest','own-start'):'')+button(state.signed?'Exit sample to Home':'Exit sample','go:'+(state.signed?'home':'landing'),true)+'</div>';
  }
  function sampleHeader(step,title,description) {
    return '<p class="sample-label">Sample content · prewritten, not live research</p>'+head(step,title,description);
  }
  function ideas() {
    return sampleHeader('Choose an example','What catches your interest?','No right starting point. Pick a prepared example or use your own words.')+'<div class="grid">'+Object.entries(sampleFixtures).map(([id,f])=>`<button class="card example" data-action="sample-pick:${id}"><span class="eyebrow">${h(f.area)}</span><strong>${h(f.title)}</strong><span class="small">${f.recurring?'Following over time':'Exploring once'} · Try sample →</span></button>`).join('')+'</div>'+sampleLinks();
  }
  function sampleRequest() {
    return sampleHeader('Tell · 1 of 4','Start with what matters to you.','In this example, someone begins with a simple request.')+card('<p class="eyebrow">Sample request</p><blockquote>'+h(sample().title)+'</blockquote><p>You would use your own words. This tour uses prepared requests so you can explore without an account.</p>'+button('See what PIB understood','go:interpret'))+sampleLinks('ideas');
  }
  function sampleInterpret() {
    const f=sample();
    return sampleHeader('Tell · 2 of 4','Is this the right direction?','Before anything starts, see how the request has been understood.')+card('<h2>What we understood</h2><p>'+h(f.intent)+'</p><p class="pill">'+(f.recurring?'Following over time':'A one-off exploration')+'</p><p>Saving this request would not start research or ongoing checks.</p>')+
      card('<fieldset><legend>Want to narrow this example? <span class="muted">Optional</span></legend><p id="sample-choice-help">Prepared choices for this sample only. In actual use, questions depend on what needs clarifying.</p>'+['Keep it broad',...f.choices].map((v,i)=>`<label class="radio"><input type="radio" name="sampleChoice" value="${i}" aria-describedby="sample-choice-help"${sampleProgress().choice===String(i)?' checked':''}>${h(v)}</label>`).join('')+'</fieldset>')+button('See the sample brief','go:samplebrief')+sampleLinks('sample');
  }
  function sampleBrief() {
    const f=sample(),focus=sampleProgress().choice&&sampleProgress().choice!=='0'?f.choices[Number(sampleProgress().choice)-1]:'A broad starting point';
    return sampleHeader('Discover · 3 of 4',f.title,'An illustrative partial brief. Nothing has been researched for you.')+card('<p class="pill">Sample · partial</p><p class="small muted">Illustrative publication time and evidence date: not applicable. No current evidence was collected.</p><h2>A starting point</h2><p>Example focus: '+h(focus)+'.</p><ul>'+f.findings.map(x=>'<li>'+h(x)+'</li>').join('')+'</ul><div class="warning"><h3>What we cannot establish</h3><p>'+h(f.gap)+'</p></div>')+
      card('<h2>Where supporting information would appear</h2><div class="source"><h3>Illustrative source card — not a citation</h3><p>In a real published brief, this card would identify the source, what it supports, when it was observed and any access limits.</p><p class="small">Sample placeholder only. No real source, link, author or date is asserted.</p></div>')+button('Explore a sample follow-up','go:samplefollow')+'<p class="small muted">A real request may be unsupported. A brief may be partial, unavailable or unable to reach a conclusion. Saving an interest does not guarantee a published brief.</p>'+sampleLinks('interpret');
  }
  function sampleFollow() {
    const f=sample();
    return sampleHeader('Explore · 4 of 4','There is room for another question.','Try a prepared follow-up about this sample brief. It is not a live chat.')+card('<h2>One example question</h2>'+button(f.question,'sample-answer',true)+(sampleProgress().answer?'<div role="status" class="sample-answer"><h3>Prepared sample answer</h3><p>'+h(f.answer)+'</p></div>':'<p>Choose the question to reveal its prewritten answer.</p>'))+actions(button(f.recurring?'See how following could work':'What if I wanted to follow this?','go:samplechecks'))+sampleLinks('samplebrief');
  }
  function sampleChecks() {
    return sampleHeader('Following over time','Saved does not mean switched on.','Some supported interests can be checked again. Others work better as a one-off question.')+card('<p class="pill">Sample only · no checks active</p><h2>You stay in control</h2><p>First save and review a real request. If ongoing checks are supported and available, the topic page shows its status and permitted controls.</p><p>New information appears in a brief only when one is published. There may be no new brief after a check.</p><p>No alerts, email or push notifications are promised. This sample has not scheduled anything.</p>')+sampleLinks('samplefollow');
  }
  function start() {
    return head('Your own interest','What would you like to explore?','Use your own words. This is an editable draft; nothing is sent from this screen.')+(state.inspiration?card('<h2>An idea to make your own</h2><p>'+h(inspirationPrompts[state.inspiration])+'</p><p>This idea has no prepared answer or tour. It does not guarantee support, advice or ongoing checks.</p>'+(state.draft?'<p>Your existing draft is kept below. You can edit it if you want to use this idea.</p>':button('Use this wording in my draft','use-inspiration',true))):'')+`<form class="composer" data-form="start-auth">${field('draft','Your request',state.draft,8000)}<p id="draft-scope" class="small muted">Kept only in this open tab while you explore or sign in. Refresh closes this temporary draft; copy it first if you need it.</p>${button(state.signed?'Review on Home':'Continue to sign in','start-auth')}</form>`+card('<h2>Why sign in?</h2><p>A real account lets the application keep a request associated with you. Here, the email-code step is a simulation. You will review your draft again before saving; research and ongoing checks do not start automatically.</p>')+sampleLinks(state.entryReturn,false);
  }
  function login() {
    return back('start', 'Back to your draft') + head('Sign in', 'Your interests, in one place.', 'Demo only. Use an invented email address; no email is sent. Your unsent request stays in this open tab; refresh resets it.') +
      card(`<form data-form="email"><label class="field" for="email">Email address</label><input class="textbox" id="email" type="email" required autocomplete="email" value="${h(state.email)}"><p>After signing in, review your draft before submitting it.</p>${button('Continue to email code','email')}</form>`) +
      button('Return to examples','go:ideas',true)+(state.authError ? warning(h(state.authError)) : '') + authScenarios();
  }
  function otp() {
    return back('login','Change email') + head('Sign in','Check your email', `Simulated code step for ${state.email}. Nothing was sent.`) +
      card(`<form data-form="otp"><label class="field" for="code">Six-digit email code</label><input class="textbox" id="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" required aria-describedby="codehelp"><p id="codehelp">Enter any six digits to explore this demo. Paste is supported. Refresh resets this simulation and its draft.</p>${button('Simulate sign-in','verify')}${button('Resend code','resend',true)}</form>`)+button('Return to examples','go:ideas',true) + (state.authError ? warning(h(state.authError)) : '') + authScenarios();
  }
  function authScenarios() {
    return `<details class="review"><summary>Design review: sign-in scenarios</summary>${select('authScenario','Simulated outcome',[['','Ready'],['invalid','Invalid code'],['expired','Expired code'],['limited','Too many requests'],['unknown','Account unavailable'],['outage','Sign-in unavailable']],'')}${button('Show sign-in outcome','auth-outcome',true)}</details>`;
  }
  function home() {
    const authorized=state.topics.filter(t=>t.grant==='available'),empty=state.topics.length===0;
    const needs=authorized.filter(t=>t.state==='needs_input'&&t.question);
    const available=authorized.map(t=>({t,b:t.briefs.find(b=>b.grant==='available')})).filter(x=>x.b);
    const composer=`<form class="composer" data-form="create">${field('draft','What would you like to know or follow?',state.draft,8000)}<p class="small muted">Submitting saves a request for understanding. It does not turn on research or ongoing updates.</p>${button('Continue','create')}</form>`;
    return head('Home',empty?'Start with something that matters to you.':'What matters to you?',empty?'Ask once, or tell us about an interest you may want to follow. You can review our understanding before choosing what happens next.':'Pick up a request, read an available brief, or start something new.')+
      (empty?card('<h2>Your first step</h2><p>Use the box below to describe one thing you would like to understand. No special wording needed.</p>')+composer+card('<h2>Need a starting point?</h2>'+button('Browse sample ideas','go:ideas',true)+'<p>Examples are separate from your saved requests.</p>'):
      button('Start a new request','focus-draft',true)+
      needs.map(t=>card(`<h2>One more detail needed</h2><p>${h(t.title)}</p>${button('Continue this request',`open:${t.id}`)}`)).join('')+
      '<section class="stack" aria-labelledby="home-briefs"><h2 id="home-briefs">Available briefs from your topics</h2><p class="small muted">A starting point from each topic. Open a topic to see its history.</p>'+ (available.length?available.map(({t,b})=>card('<p class="eyebrow">'+h(t.title)+'</p><h3>'+h(b.title)+'</h3><p class="pill">'+h({sufficient:'What we found',partial:'Some questions remain',inconclusive:'No conclusion'}[b.assessment])+' · '+(b.needVersion===t.needVersion?'Current request':'Earlier request version')+'</p>'+button('Read this brief','home-read:'+t.id+'~'+b.id,true))).join(''):'<p>No available briefs to show. A saved interest does not guarantee a new brief. Check a topic for its current status.</p>')+'</section>'+ '<h2 class="section">Start a new request</h2>'+composer)+
      button('How PIB works · revisit the sample','go:ideas',true)+'<h2 class="section">Things you follow</h2><div class="stack">'+(authorized.length?authorized.slice(0,2).map(topicCard).join(''):empty?'<p>You have no saved requests yet.</p>':'<p>No topics are available in this view. Access may have changed.</p>')+'</div>';
  }
  function following() {
    return head('Following','Your interests, at a glance.', 'One-time questions and ongoing interests live here. Open a topic to check its actual update status.') +
      '<div class="stack">' + (state.topics.some(t=>t.grant==='available') ? state.topics.filter(t=>t.grant==='available').map(topicCard).join('') : card('<h2>Nothing here yet</h2><p>Tell us what you would like to know.</p>')) + '</div>' + actions(button('Ask something new','go:home'));
  }
  function detail() {
    const t = topic(); if (!t) return unavailable();
    if(t.state !== 'saved') return capture();
    return back('following','Following') + head('Your request',t.title) + card(`<h2>What we understood</h2><p>${h(t.text)}</p><p class="small muted">Request saved. This alone does not mean research or ongoing updates are running.</p>${t.changed ? warning('Your request changed. Earlier briefs keep their original request context.') : ''}${button('Change this request','go:edit',true)}`) +
      card('<h2>Findings</h2><p>Check the investigation status or read briefs published for this topic.</p>' + actions(button('Check investigation','go:research') + button('Briefs & history','go:briefs',true))) +
      card('<h2>Ongoing updates</h2><p>See whether checks are active, paused or unavailable.</p>' + button('Manage ongoing updates','go:monitor',true)) + actions(button('Remove from Following','confirm:topic',true));
  }
  function clarify() {
    const t=topic(),q=t?.question,d=questionDraft();
    if(t?.state !== 'needs_input' || !q) return capture();
    const hasChoices=!!q.options.length;
    return head('Understanding your request','One more detail',t.title) + '<p>Demo question. We do not choose an answer for you.</p>' +
      card(`<form data-form="answer" novalidate><fieldset id="answer-group" tabindex="-1" aria-describedby="answer-help answer-error"${d.error ? ' aria-invalid="true"' : ''}><legend>${h(q.text)}</legend><p id="answer-help">${q.multiple ? 'Choose one or more supplied answers.' : hasChoices ? 'Choose one supplied answer.' : 'Answer in your own words.'}${hasChoices && q.allow_text ? ' You can use a typed answer instead; drafts are kept separately.' : ''}</p>${hasChoices && q.allow_text ? select('answerPath','How would you like to answer?',[['choices','Choose an answer'],['text','Use my own words']],d.path) : ''}${hasChoices && d.path === 'choices' ? q.options.map(o=>`<label class="radio"><input type="${q.multiple ? 'checkbox' : 'radio'}" name="answerChoice" value="${h(o.id)}"${d.choices.includes(o.id) ? ' checked' : ''}> ${h(o.label)}</label>`).join('') : ''}${q.allow_text && d.path === 'text' ? field('answer','Your answer',d.text,8000) : ''}<p id="answer-error" role="alert">${h(d.error)}</p></fieldset>${actions(button('Send answer','answer') + (q.allow_skip ? button('Skip for now','skip',true) : '') + back('home','Keep draft and return'))}</form>`);
  }
  function capture() {
    const t=topic();
    if(!t) return unavailable();
    if(t.state === 'needs_input' && t.question) return clarify();
    if(t.state === 'saved') return saved();
    return head('Your request',t.state === 'error' ? 'We could not understand this request right now' : 'Understanding your request',t.delayed ? 'This is taking longer. The same request is retained; no investigation has started.' : t.state === 'error' ? 'The request remains available to check. No investigation was started. Do not create a duplicate to retry.' : 'This is separate from an investigation. There is no promised completion time.') + card(`<p>${h(t.title)}</p><p role="status">${t.state === 'error' ? 'The last capture could not complete.' : 'Your request is being understood.'} You can return to Following to check this same request.</p>${button('Return to Following','go:following',true)}`) + `<details class="review" open><summary>Design review: simulated capture event</summary>${actions(button('Supply a question','capture-question',true) + button('Request saved','capture-saved') + button('Delay this capture','capture-delay',true) + button('Cannot complete','capture-failed',true))}</details>`;
  }
  function saved() {
    if(topic()?.state !== 'saved') return capture();
    return head('Request saved','Here is what we understood.') + card(`<h2>${h(topic()?.title)}</h2><p>${h(topic()?.text)}</p><h3>Still unspecified</h3><p>No additional preferences were provided in this synthetic example.</p><p>Ongoing updates have not been activated. Check what is available for this request.</p>${button('Open this request','go:topic')}`);
  }
  function edit() {
    if(topic()?.state !== 'saved') return capture();
    return back() + head('Change your request','What would you like to change?', 'We will review your change. Earlier briefs keep their original context.') + card(`<form data-form="edit">${field('change','Describe the change',topic().change,8000)}${actions(button('Review change','edit') + back('topic','Cancel'))}</form>`);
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
    revoked: ['This investigation is not available','Access to this attempt has changed. Separately authorized published briefs keep their own viewing rules.'],
    superseded: ['Your request has changed','This investigation concerns an earlier request. Check the current request before doing more.']
  };
  function research() {
    if(topic().state !== 'saved') return capture();
    const [title,text] = researchStates[topic().research];
    let controls = '';
    if (topic().research === 'available') controls = button('Request investigation','confirm:research');
    if (['queued','running','recovering'].includes(topic().research)) controls = button('Stop investigation','confirm:cancel',true);
    const published=topic().briefs.find(b=>b.assessment === (topic().research === 'published' ? 'sufficient' : topic().research) && briefAllowed(b));
    if (['published','partial','inconclusive'].includes(topic().research) && published) controls = button('Read published brief',`read:${published.id}`);
    if (['published','partial','inconclusive','failed'].includes(topic().research) && topic().eligible) controls += button('Investigate again','confirm:rerun',true);
    return back() + head('Investigation',title,text) + card('<p>This view uses a selected example state. Reading or refreshing never starts work.</p>' + actions(controls + button('Check current status','refresh',true))) + (topic().research !== 'revoked' ? button('Topic brief history','go:briefs',true) : '');
  }
  function briefs() {
    const all=topic().briefs.filter(briefAllowed),visible=topic().historyMore ? all : all.slice(0,3);
    return back() + head('Topic briefs','Read at your own pace.',topic().title) + (all.length ? '<div class="stack">'+visible.map(b=>`<button class="item" data-action="read:${h(b.id)}"><span class="pill">Invented sample · ${b.assessment === 'sufficient' ? 'What we found' : b.assessment === 'partial' ? 'Some questions remain' : 'No conclusion'}</span><strong>${h(b.title)}</strong><span>Published ${date('2026-11-05T08:00:00Z')}</span>${b.needVersion !== topic().needVersion ? '<span>Earlier request</span>' : ''}</button>`).join('')+(visible.length < all.length ? button('Show older briefs','older',true) : '<p>End of available example briefs.</p>')+'</div>' : card('<h2>No published briefs in this example</h2><p>No available published update is shown for this topic. This does not establish no change.</p>'+button('Check investigation','go:research',true)));
  }
  function brief() {
    const inconclusive = selectedBrief().assessment === 'inconclusive';
    const partial = selectedBrief().assessment === 'partial';
    return back('briefs','Topic brief history') + head('Illustrative brief',selectedBrief().title,topic().title) +
      card(`<article class="article"><span class="pill">${inconclusive ? 'We could not reach a conclusion' : partial ? 'Some questions remain' : 'What we found'}</span>${isHistorical() ? warning('<strong>Earlier request</strong><p>This brief answers a previous version of your request. It is not an update for your current request.</p>') : ''}<p class="small">Published ${date('2026-11-05T08:00:00Z')}<br>Evidence checked through ${date('2026-11-04T12:00:00Z')}</p><h2>In brief</h2><p>${inconclusive ? 'We cannot establish your next repayment from the information available in this example.' : 'A floating-rate loan may change after a rate reset. A fixed-rate loan can behave differently. Your loan terms determine the effect.'}</p>${warning('<strong>What remains uncertain</strong><p>' + (inconclusive ? 'The loan terms, reset date and current rate are missing. There is no supported numerical estimate.' : partial ? 'We do not have the reset schedule. This answer explains the mechanism but cannot predict when a change applies.' : 'This invented example makes no claim about current rates or your loan. Check your agreement before making a decision.') + '</p>')}<h2>What matters</h2><p>${inconclusive ? 'Missing evidence prevents a conclusion; it does not demonstrate no change.' : 'Look for the rate type and reset clause in the loan agreement. A change in the headline rate alone does not establish your repayment.'}</p><details><summary>More explanation</summary><p>Repayments can depend on term length, outstanding balance and lender rules. This is sample reading content, not financial guidance.</p></details><h2>Evidence & sources</h2><p>No real sources were retrieved. The source card below demonstrates attribution and a finding-to-source relationship using an invented record.</p><div class="source"><h3>Example loan agreement guide</h3><p>Supports: the distinction between fixed and floating rates.<br>Checked 4 Nov 2026 · Attribution: Synthetic editorial fixture.<br>Permission: invented text only; no source passages reproduced.</p>${button('Inspect source example','go:sources',true)}</div>${inconclusive ? '<p>There is no source for a numerical repayment claim. No estimate is shown.</p>' : ''}<p class="small">Available history is limited by access, retention and source rights. Dates describe this sample only.</p></article>`) +
      card('<h2>Explore this brief</h2><p>Questions use this brief’s evidence. Further investigation is a separate action requiring permission.</p>' + actions(button('Ask about this brief','conversation:QUESTION') + button('Look further','conversation:INVESTIGATE',true) + button('Give feedback','go:feedback',true)));
  }
  function sources() {
    return back('brief','Brief') + head('Evidence','Check the source context',selectedBrief().title+' · '+topic().title) + card('<h2>Example loan agreement guide</h2><p>Invented title · checked 4 Nov 2026 · supports the rate-type finding.</p><p>Attribution: Synthetic editorial fixture. No external content was fetched or licensed.</p><p>In the application, only permitted, validated HTTP(S) links may open. External destinations open in a new tab and are labelled.</p>' + button('Simulate unavailable source','source-missing',true)) + (state.notice ? '' : warning('Missing source mappings must read “Source unavailable”. Never substitute a search candidate or invent a citation.'));
  }
  const messageLimit=mode=>mode==='FEEDBACK' ? 2000 : 8000;
  function messageIssue(thread,requireText=false) {
    if(!['QUESTION','INVESTIGATE','FEEDBACK'].includes(thread.mode))return 'Choose what you would like to do.';
    if(requireText&&!thread.draft.trim())return 'Enter your message.';
    const count=Array.from(thread.draft).length,limit=messageLimit(thread.mode);
    return count>limit ? `This ${thread.mode==='FEEDBACK' ? 'feedback' : 'message'} has ${count.toLocaleString('en')} characters. Use ${limit.toLocaleString('en')} or fewer. Your full text is kept.` : '';
  }
  function messageField(thread) {
    const error=thread.messageError||messageIssue(thread);
    return `<label class="field" for="followup">Your message</label><textarea class="textbox" id="followup" required aria-describedby="message-help message-error"${error ? ' aria-invalid="true"' : ''}>${h(thread.draft)}</textarea><p id="message-help">${messageLimit(thread.mode).toLocaleString('en')} characters maximum for this action. Text is not shortened automatically.</p><p id="message-error" role="alert">${h(error)}</p>`;
  }
  function showMessageIssue(thread,focus=false) {
    state.notice='';document.querySelector('main>.banner')?.remove();document.querySelector('#announcer').textContent='';
    thread.messageError=messageIssue(thread,true);
    const input=document.querySelector('#followup'),error=document.querySelector('#message-error');
    if(error)error.textContent=thread.messageError;
    if(input){if(thread.messageError)input.setAttribute('aria-invalid','true');else input.removeAttribute('aria-invalid');if(focus&&thread.messageError)input.focus();}
    return !!thread.messageError;
  }
  function conversationAdmissionIssue() {
    const t=selectedThread();
    if(!routeAllowed()||!briefAllowed(selectedBrief())||!t||t.grant!=='available')return 'This conversation is not available. No message was sent.';
    return {closed:'This conversation is closed. No new investigation was requested.',unavailable:'Answers and investigations are unavailable right now. Your question has not been sent.',running:'This conversation is already working on a message. No additional investigation was requested.'}[t.state]||(t.state!=='active' ? 'This conversation cannot receive a new message. No investigation was requested.' : '');
  }
  function confirmationStateIssue() {
    return conversationAdmissionIssue()||(!state.confirmSubmission||state.confirmSubmission.revision!==selectedThread().revision ? 'This conversation changed. Review your question again before requesting investigation.' : '');
  }
  function investigationAdmissionIssue() {
    const issue=confirmationStateIssue();if(issue)return issue;
    const t=selectedThread(),s=state.confirmSubmission;
    if(!state.confirmContext||JSON.stringify(routeContext())!==JSON.stringify(state.confirmContext))return 'This conversation is not available. No investigation was requested.';
    if(t.mode!=='INVESTIGATE'||t.mode!==s.mode||t.draft!==s.draft||messageIssue(t,true))return 'Your message or action changed. Review it before requesting investigation.';
    if(isHistorical()&&!t.historicalConsent)return 'Confirm the earlier-brief context before requesting an investigation.';
    return '';
  }
  function conversation() {
    if(!selectedThread()) return unavailable();
    if (selectedThread().state === 'expired') return back('brief','Brief') + head('Conversation','Check access to continue', 'The viewing permission ended. Previous messages and drafts have been cleared from this view.') + button('Refresh access','thread-refresh');
    if (selectedThread().state === 'removed') return back('brief','Brief') + head('Conversation','Conversation removed', 'Removal from this view does not promise erasure of retained records.') + button('Start another conversation','thread-new');
    const active = selectedThread().state === 'running';
    const executionUnavailable = selectedThread().state === 'unavailable';
    return back('brief','Brief') + head('Explore','A conversation about this brief',selectedBrief().title+' · '+topic().title) + '<p>Earlier answers are conversation history. They do not update the original brief.</p>' +
      select('threadSelection','Conversation',selectedBrief().threads.map((t,i)=>[t.id,`Conversation ${i+1}${t.state === 'closed' ? ' (closed)' : ''}`]),selectedThread().id)+button('New conversation','thread-new',true,active) +
      (isHistorical() ? warning('You are discussing an earlier version of the request. Its evidence describes that earlier context.') : '') + card(`<h2>Messages</h2>${selectedThread().turns.length ? '<ol>' + selectedThread().turns.map(t => `<li><strong>You</strong><p>${h(t.text)}</p><strong>Example response</strong><p>${h(t.reply)}</p></li>`).join('') + '</ol>' : '<p>No messages yet.</p>'}${active ? '<p role="status">Working on this message. No other message can be sent yet.</p>' + button('Cancel remaining work','turn-cancel',true) : ''}${executionUnavailable ? warning('Answers and investigations are unavailable right now. Available history can still be read while access is valid.') : ''}${selectedThread().state === 'closed' && selectedThread().draft ? warning('<strong>Your unsent question</strong><p>'+h(selectedThread().draft)+'</p><p>Kept in this open tab. You can copy it before starting another conversation.</p>') : ''}${selectedThread().state === 'closed' ? '<p>This conversation is closed. Available history can still be read.</p>' + button('New conversation','thread-new') : `<form data-form="message" novalidate>${select('mode','What would you like to do?',[['QUESTION','Ask about this brief'],['INVESTIGATE','Investigate a focused question'],['FEEDBACK','Give conversational feedback']],selectedThread().mode)}${messageField(selectedThread())}${selectedThread().mode === 'INVESTIGATE' ? warning('This requests new investigation within approved permissions. It may use the available investigation allowance; it is not just a question about existing evidence.') : ''}${isHistorical() && selectedThread().mode === 'INVESTIGATE' ? '<label class="check"><input id="historicalConsent" type="checkbox"' + (selectedThread().historicalConsent ? ' checked' : '') + '> Investigate in the context of this earlier brief</label>' : ''}${actions(button(selectedThread().mode === 'INVESTIGATE' ? 'Review investigation request' : 'Send message','message',false,active || executionUnavailable) + button('Close conversation','confirm:close',true,active))}</form>`}${button('Remove conversation','confirm:thread-remove',true)}`);
  }
  function feedback() {
    return back('brief','Brief') + head('Feedback','How could this brief be better?',selectedBrief().title+' · '+topic().title) + '<p>Feedback is separate from questions and investigation. It does not automatically enable learning.</p>' + card(`<form data-form="feedback">${select('feedbackKind','What is your feedback about?',[['RELEVANCE','Relevance to my request'],['USEFULNESS','How useful it was'],['CORRECTNESS','Something may be inaccurate']],selectedBrief().feedback.kind)}${field('feedback','Tell us more',selectedBrief().feedback.expression,2000)}${button('Send feedback','feedback')}</form>${selectedBrief().feedback.receipt ? '<p role="status">'+h(selectedBrief().feedback.receipt)+'</p>' : ''}`);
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
    const [title,text] = monitorCopy[topic().monitoring.status];
    const enabled = state.operator;
    const controls = (['ACTIVE','ASSESSING','BLOCKED'].includes(topic().monitoring.status) ? button('Pause','monitor:PAUSED',true) : '') +
      (topic().monitoring.status === 'PAUSED' ? button('Resume','monitor:ACTIVE',false,!enabled) : '') +
      (['COMPLETED','BLOCKED'].includes(topic().monitoring.status) ? button('Reassess','monitor:ASSESSING',false,!enabled) : '') +
      (['ACTIVE','PAUSED'].includes(topic().monitoring.status) ? button('Finish ongoing updates','confirm:finish',true) : '');
    const m=topic().monitoring,rows=m.more ? m.history : m.history.slice(0,2);
    return back() + head('Ongoing updates',enabled ? title : 'Updates are not running right now',topic().title) + '<p>'+h(enabled ? text : 'Ongoing checks are temporarily disabled for everyone. Your request and history are preserved.')+'</p>' +
      card('<h2>Current status</h2><p>'+h(title)+'</p><p>'+h(m.cadence)+'</p>' + (enabled && m.status === 'ACTIVE' && m.next ? `<p>Next planned check: ${date(m.next)}. Timing is an example, not a delivery deadline.</p>` : '<p>No next check is promised in this state.</p>') + actions(controls)) +
      card('<h2>Check history</h2>'+(rows.length ? '<ol>'+rows.map(row=>{
        const b=topic().briefs.find(b=>b.id===row.briefId && b.needVersion===row.needVersion);
        return '<li>'+h(row.date+' · '+row.status)+' · '+(row.briefId ? briefAllowed(b) ? 'Published example brief. '+button('Read linked brief',`read:${b.id}`,true) : 'Linked brief is not available.' : 'No published update. No claim of “no change”.')+'</li>';
      }).join('')+'</ol>' : '<p>No scheduled checks for this topic.</p>')+(rows.length < m.history.length ? button('Show earlier checks','monitor-older',true) : '<p>End of example history.</p>'));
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
    return head('Let’s get you back',title,text) + card(actions(button(auth ? 'Sign in' : state.error === '409' ? 'Load latest version' : 'Check saved status', auth ? 'go:login' : 'recover',false,state.error === '429') + button('Return to Following','go:following',true,!state.signed))) + (state.error === '409' && topic()?.change ? card('<h2>Your unsent change</h2><p>' + h(topic().change) + '</p>') : '');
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
    if(!confirmations[state.confirm] || !state.confirmContext || JSON.stringify(routeContext()) !== JSON.stringify(state.confirmContext)) return unavailable();
    if(state.confirm==='investigate'){
      const issue=confirmationStateIssue();
      if(issue)return head('Request not sent','Review the current conversation',issue)+(selectedThread()?.grant==='available'&&selectedThread().draft ? card('<h2>Your unsent question</h2><p>'+h(selectedThread().draft)+'</p><p>Kept in this open tab. Return to the conversation to review its current state.</p>') : '')+button('Return to conversation','confirm-cancel',true);
    }
    const [title,text,label] = confirmations[state.confirm];
    return head('Please confirm',title,text) + (state.confirm === 'investigate' ? card('<h2>Your question</h2><p>' + h(selectedThread().draft) + '</p>') : '') + actions(button('Keep as is','confirm-cancel',true) + button(label,'confirm-apply'));
  }
  function reviewControls() {
    const t=topic(),b=state.routeInvalid ? null : selectedBrief(),thread=b ? selectedThread() : null;
    const resourceControls=t ? select('topicGrant','Topic viewing projection',[['available','Available'],['unavailable','Unavailable to this viewer']],t.grant)+
      select('researchState','Research attempt only',Object.entries(researchStates).map(([k,v])=>[k,v[0]]),t.research)+
      select('monitorState','This topic’s monitoring',Object.entries(monitorCopy).map(([k,v])=>[k,v[0]]),t.monitoring.status)+
      select('questionState','Simulate supplied question',[['single','Single choice or text'],['multiple','Multiple choice or text'],['text','Text only'],['choices','Choices only; no text'],['optional','Skip permitted']],t.question?.kind||'single')+
      (b ? select('resourceState','Selected published brief viewing grant',[['available','Available'],['revoked','Revoked access'],['expired','Retention/access ended']],b.grant) : '')+
      (thread ? select('threadState','Selected conversation state/grant',[['active','Active'],['unavailable','Execution unavailable'],['running','In progress'],['expired','Viewing permission expired'],['revoked','Viewing permission revoked'],['closed','Closed'],['removed','Removed']],thread.state) : '') : '';
    return `<details class="review"${state.expanded ? ' open' : ''}><summary>Design review scenarios · outside consumer navigation</summary><p>All events are invented. Attempt status, published-brief access and conversation grants are separate. Controls apply only to the selected topic/brief/thread; global ongoing-check availability is labelled separately.</p><div class="grid">${state.route==='home'?select('homeFixture','Synthetic account contents (resets example topics)',[['returning','Returning: sample saved topics'],['empty','First request: no saved topics'],['no-briefs','Returning: no available briefs'] ],state.homeFixture):''}${resourceControls}${select('knowledgeState','Information availability',[['available','Available'],['empty','Empty'],['unavailable','Unavailable']],state.knowledge)}${select('correctionState','Correction outcome',[['none','No review'],['pending','Pending'],['accepted','Applied'],['unchanged','No change'],['failed','Failed'],['denied','Privacy refused']],state.review)}${select('errorState','Interruption',Object.entries(errors).map(([k,v])=>[k,v[0]+' ('+k+')']),state.error)}</div><label class="check"><input id="operator" type="checkbox"${state.operator ? ' checked' : ''}> Ongoing checks enabled globally</label>${t ? '<label class="check"><input id="eligible" type="checkbox"'+(t.eligible ? ' checked' : '')+'> Service confirms this topic’s new attempt is eligible</label>' : ''}${actions(button('Show interruption','show-error',true)+button('Empty Following','empty',true)+button('Low-fidelity layout','wire',true)+button('RTL layout fixture','rtl',true)+button('Expand text fixture','expand-text',true)+(t?.state==='saved'&&t.briefs.length&&t.grant==='available' ? button('Simulate a current published brief','publish-current',true) : ''))}<p>Reload resets the demo. Persistent sessions, actual authority, retention, financial gates and network recovery remain implementation dependencies.</p></details>`;
  }
  const screens={landing,ideas,sample:sampleRequest,interpret:sampleInterpret,samplebrief:sampleBrief,samplefollow:sampleFollow,samplechecks:sampleChecks,start,login,otp,home,following,topic:detail,clarify,capture,saved,edit,research,briefs,brief,sources,conversation,feedback,monitor,privacy,knowledge,correction,error:errorView,confirm};
  function render() {
    if(!state.signed && ![...guestRoutes,'login','otp','error'].includes(state.route)) state.route='login';
    if(!screens[state.route]&&!state.routeInvalid) state.route=state.signed ? 'home' : 'landing';
    main.innerHTML=(state.notice ? `<div class="banner">${h(state.notice)}</div>` : '')+(routeAllowed() ? screens[state.route]() : unavailable())+(state.signed&&!guestRoutes.includes(state.route) ? reviewControls() : '');
    document.body.classList.toggle('guest',guestRoutes.includes(state.route)||['login','otp'].includes(state.route));
    document.body.classList.toggle('entry',['landing','ideas'].includes(state.route));
    document.body.classList.toggle('wire',state.wire); nav();
    document.title=`${main.querySelector('h1')?.textContent||'Your brief'} — Synthetic design demo`;
    document.querySelector('#announcer').textContent=state.notice;
    main.focus({preventScroll:true}); window.scrollTo(0,0);
  }
  function valid(id) {
    const el=document.getElementById(id);
    if(!el || !el.value.trim() || !el.checkValidity()) {el?.reportValidity();el?.focus();return false;}
    return true;
  }
  function answerError(text) {
    questionDraft().error=text;
    const group=document.querySelector('#answer-group');
    document.querySelector('#answer-error').textContent=text;
    group.setAttribute('aria-invalid','true'); group.focus();
  }
  function clearAnswerError() {
    if(questionDraft())questionDraft().error='';
    const error=document.querySelector('#answer-error');if(error)error.textContent='';
    document.querySelector('#answer-group')?.removeAttribute('aria-invalid');
  }
  function clearProtected() {
    Object.assign(state,{signed:false,topics:initialTopics(),topic:'loan',draft:'',email:'',correction:'',learn:false,use:false,review:'none',knowledge:'available',confirm:'',confirmContext:null,confirmSubmission:null,returnContext:null,routeInvalid:false,sampleId:'garden',sampleProgress:{},inspiration:'',entryReturn:'landing',homeFixture:'returning'});
  }
  function setConfirmation(value) {
    state.confirm=value;state.returnTo=state.route;state.confirmContext=routeContext();
    state.confirmSubmission=value==='investigate' ? {revision:selectedThread()?.revision,mode:selectedThread()?.mode,draft:selectedThread()?.draft} : null;
    return go('confirm');
  }
  function submit(kind) {
    if(!routeAllowed()) return;
    if(kind==='start-auth'){if(!valid('draft'))return;state.draft=document.querySelector('#draft').value;return go(state.signed?'home':'login','Your request is still a draft. Nothing has been submitted.');}
    if(kind==='email') {if(!valid('email'))return;state.email=document.querySelector('#email').value;state.authError='';return go('otp');}
    if(kind==='otp') {if(!valid('code'))return;state.signed=true;state.authError='';return go('home','Demo sign-in complete. Review your draft before continuing.');}
    if(!state.signed) return;
    if(kind==='create') {
      if(!valid('draft'))return;
      state.draft=document.querySelector('#draft').value;
      const id=`sample-${++sequence}`;
      state.topics.unshift(makeTopic(id,state.draft,state.draft,{state:'working'}));state.topic=id;
      state.draft='';return go('capture');
    }
    if(kind==='answer') {
      const t=topic(),q=t?.question,d=questionDraft();
      if(t?.state!=='needs_input'||!q)return;
      const allowed=new Set(q.options.map(o=>o.id));
      if(d.path==='choices' && (!d.choices.length || d.choices.some(id=>!allowed.has(id)) || (!q.multiple && d.choices.length!==1))) return answerError(q.multiple ? 'Choose at least one answer.' : 'Choose an answer.');
      if(d.path==='text' && (!q.allow_text||!d.text.trim()))return answerError('Enter your answer.');
      t.lastAnswer={questionId:q.id,...(d.path==='choices' ? {optionIds:[...d.choices]} : {message:d.text})};
      t.state='working';t.question=null;delete t.questionDrafts[q.id];return go('capture','Answer sent in this demo. The same request continues.');
    }
    if(kind==='edit') {if(topic()?.state!=='saved'||!valid('change'))return;topic().pendingChange=topic().change;topic().state='working';topic().question=null;return go('capture','Your change is being reviewed in this example.');}
    if(kind==='message') {
      const thread=selectedThread();
      if(conversationAdmissionIssue()||!document.querySelector('#followup'))return;
      thread.draft=document.querySelector('#followup').value;
      if(showMessageIssue(thread,true))return;
      if(isHistorical()&&thread.mode==='INVESTIGATE'&&!thread.historicalConsent)return go('conversation','Confirm the earlier-brief context before requesting an investigation.');
      if(thread.mode==='INVESTIGATE')return setConfirmation('investigate');
      thread.turns.push({text:thread.draft,reply:thread.mode==='FEEDBACK' ? 'Feedback received in the demo. No learning or adaptation is implied.' : 'Example answer: check the reset clause in your agreement. The sample source describes rate types, not your next repayment.'});
      thread.revision++;thread.draft='';return go('conversation','Example message recorded. No answer was generated.');
    }
    if(kind==='feedback') {
      if(!briefAllowed(selectedBrief())||!valid('feedback'))return;
      const f=selectedBrief().feedback;
      f.receipt=`${{RELEVANCE:'Relevance',USEFULNESS:'Usefulness',CORRECTNESS:'Correctness'}[f.kind]} feedback received for “${selectedBrief().title}” in this demo.`;
      f.expression='';return go('feedback','Feedback received in this demo. No real submission or learning occurred.');
    }
    if(kind==='correction') {if(!valid('correction'))return;state.review='pending';state.correction='';return go('knowledge','Correction sent for review in this demo.');}
  }
  function handle(action) {
    if(action==='skip-content') {main.focus();return;}
    if(action==='focus-draft'){const el=document.querySelector('#draft');el?.scrollIntoView({block:'center'});el?.focus();return;}
    const [kind,value]=action.split(':');
    if(kind==='go')return go(value);
    if(kind==='sample-pick'&&sampleFixtures[value]) {state.sampleId=value;return go('sample');}
    if(action==='sample-answer'){sampleProgress().answer=true;return render();}
    if(action==='own-start'){state.inspiration='';if(state.route!=='start')state.entryReturn=state.route;return go('start');}
    if(kind==='inspire'&&Object.hasOwn(inspirationPrompts,value)){state.inspiration=value;state.entryReturn='landing';return go('start');}
    if(action==='use-inspiration'&&Object.hasOwn(inspirationPrompts,state.inspiration)&&!state.draft){state.draft=inspirationPrompts[state.inspiration];return go('start','Example wording added to your draft. Edit it before continuing. Nothing was submitted.');}
    if(action==='start-auth')return submit('start-auth');
    if(kind==='home-read') {const [topicId,briefId]=value.split('~'),t=state.topics.find(t=>t.id===topicId&&t.grant==='available'),b=t?.briefs.find(b=>b.id===briefId&&b.grant==='available');if(!state.signed||!b)return;state.topic=t.id;selectBrief(b.id);return go('brief');}
    if(kind==='open') {state.topic=value;return go('topic');}
    if(kind==='read') {
      if(!topic()||topic().grant!=='available')return render();
      // A route may select a missing resource; it must never fall back to another brief.
      if(!selectBrief(value)) {topic().selectedBrief=value;topic().selectedVersion=null;}
      return go('brief');
    }
    if(action==='show-error') {state.returnTo=state.route;state.returnContext=routeContext();if(state.error==='401')clearProtected();return go('error');}
    if(action==='recover') {restoreContext(state.returnContext);return go(state.error==='409'&&state.returnTo==='edit' ? 'edit' : state.returnTo==='error' ? 'following' : state.returnTo,'Latest example state loaded. Review before submitting again.');}
    if(action==='wire') {state.wire=!state.wire;return render();}
    if(action==='rtl') {document.documentElement.dir=document.documentElement.dir==='rtl' ? 'ltr' : 'rtl';return render();}
    if(action==='expand-text') {document.body.classList.toggle('expanded');return render();}
    if(action==='empty') {state.topics=[];state.notice='';return go('following');}
    if(['signout','logout-uncertain'].includes(action)) {clearProtected();return go('landing',action==='signout' ? 'Signed out of this demo. No real session existed.' : 'Local demo content cleared. Server sign-out could not be confirmed; reconnect to finish signing out.');}
    if(!routeAllowed())return;
    if(action==='publish-current') {
      if(topic()?.state!=='saved'||!topic().briefs.length)return;
      const b=makeBrief(`published-${++sequence}`,`Updated example: ${topic().title}`,'sufficient',topic().needVersion);
      topic().briefs.unshift(b);selectBrief(b.id);return go('brief','A current-version publication event was simulated. This is invented content, not an actual result.');
    }
    if(kind==='conversation') {
      const t=selectedThread(),b=selectedBrief();if(!t||!['QUESTION','INVESTIGATE','FEEDBACK'].includes(value))return;
      b.entryMode=['closed','removed'].includes(t.state) ? value : null;
      if(!b.entryMode){t.mode=value;t.messageError=messageIssue(t);}
      return go('conversation');
    }
    if(kind==='monitor') {if(!topic()||(['ACTIVE','ASSESSING'].includes(value)&&!state.operator))return;topic().monitoring.status=value;return go('monitor','This topic’s ongoing update status changed in the demo.');}
    if(kind==='confirm')return setConfirmation(value);
    const forms={email:'email',verify:'otp',create:'create',answer:'answer',edit:'edit',message:'message',feedback:'feedback',correction:'correction'};
    if(forms[action])return submit(forms[action]);
    if(action==='capture-question') {topic().question=suppliedQuestion();topic().state='needs_input';return go('clarify');}
    if(action==='capture-delay') {topic().delayed=true;return go('capture');}
    if(action==='capture-saved') {
      if(!topic())return;
      const t=topic();
      if(t.pendingChange) {t.changes.push(t.pendingChange);t.text=t.pendingChange;t.pendingChange='';t.change='';t.changed=true;t.needVersion++;t.monitoring.status='SUPERSEDED';t.research='superseded';t.briefs.forEach(b=>b.threads.forEach(thread=>thread.historicalConsent=false));}
      t.state='saved';t.question=null;t.delayed=false;return go('saved');
    }
    if(action==='capture-failed') {topic().state='error';topic().question=null;topic().delayed=false;return go('capture');}
    if(action==='skip') {if(!topic()?.question?.allow_skip)return;topic().lastAnswer={questionId:topic().question.id,skip:true};topic().state='working';topic().question=null;return go('capture','Skipped only because this supplied sample question permits it.');}
    if(action==='refresh')return go(state.route,'Example status checked. No work was started.');
    if(action==='older') {topic().historyMore=true;return render();}
    if(action==='monitor-older') {topic().monitoring.more=true;return render();}
    if(action==='source-missing')return go('sources','Source unavailable. You can still read the brief with this limitation.');
    if(action==='turn-cancel') {if(selectedThread()?.grant!=='available')return;selectedThread().revision++;selectedThread().state='active';return go('conversation','Remaining work cancelled in the demo. Prior usage is not undone.');}
    if(action==='thread-new') {const b=selectedBrief(),t=newThread(b.entryMode||'QUESTION');b.entryMode=null;b.threads.push(t);b.selectedThread=t.id;return go('conversation');}
    if(action==='thread-refresh') {if(!selectedThread()||selectedThread().grant==='revoked')return;selectedThread().revision++;selectedThread().state='active';selectedThread().grant='available';return go('conversation','Access renewal simulated. No previous messages restored.');}
    if(action==='add-knowledge') {state.correction='';return go('correction');}
    if(action==='confirm-cancel') {restoreContext(state.confirmContext);return go(state.returnTo);}
    if(action==='confirm-apply') {
      if(!state.confirmContext||JSON.stringify(routeContext())!==JSON.stringify(state.confirmContext))return;
      const c=state.confirm;
      if(c==='topic') {topic().briefs.forEach(clearBriefView);state.topics=state.topics.filter(t=>t.id!==state.topic);return go('following','Removed from Following. Retained server records are not erased by this demo.');}
      if(['research','rerun'].includes(c)) {if(topic()?.state!=='saved'||(c==='rerun'&&!topic().eligible))return;topic().research='queued';return go('research');}
      if(c==='cancel') {topic().research='cancelled';return go('research');}
      if(c==='finish') {topic().monitoring.status='COMPLETED';return go('monitor');}
      if(['close','thread-remove','investigate'].includes(c) && (!selectedThread()||selectedThread().grant!=='available'))return;
      if(c==='close') {selectedThread().revision++;selectedThread().state='closed';return go('conversation');}
      if(c==='thread-remove') {selectedThread().revision++;selectedThread().state='removed';selectedThread().turns=[];selectedThread().draft='';selectedThread().messageError='';selectedThread().historicalConsent=false;return go('conversation');}
      if(['knowledge','clear'].includes(c)) {state.knowledge='empty';return go('knowledge','Active example information removed. Retained copies are not represented here.');}
      if(c==='investigate') {
        const t=selectedThread();
        const issue=investigationAdmissionIssue();if(issue)return go('conversation',issue);
        t.revision++;t.state='running';t.turns.push({text:t.draft,reply:'Focused investigation requested in this demo. No findings are available yet.'});t.draft='';return go('conversation');
      }
    }
    if(action==='resend')return go('otp','Nothing was sent. A confirmed real resend follows IAM expiry and throttling rules.');
    if(action==='auth-outcome') {const v=document.querySelector('#authScenario').value;state.authError={invalid:'That code did not work. Check the code or request another.',expired:'That code has expired. Request a new code.',limited:'Please wait before requesting another code.',unknown:'We could not complete sign-in for this account. Check the address or use the account support path.',outage:'Sign-in is unavailable right now. Please try later.'}[v]||'';return render();}
  }
  document.addEventListener('click',event=>{const target=event.target.closest('[data-action]');if(target){event.preventDefault();handle(target.dataset.action);}});
  document.addEventListener('submit',event=>{if(event.target.dataset.form){event.preventDefault();submit(event.target.dataset.form);}});
  document.addEventListener('input',event=>{
    const {id,value}=event.target;
    if(['draft','email','correction'].includes(id))state[id]=value;
    if(id==='change'&&topic())topic().change=value;
    if(id==='answer'&&questionDraft()){questionDraft().text=value;clearAnswerError();}
    if(id==='followup'&&selectedThread()?.grant==='available'){const t=selectedThread();t.draft=value;state.notice='';document.querySelector('main>.banner')?.remove();if(t.messageError||messageIssue(t))showMessageIssue(t);}
    if(id==='feedback'&&briefAllowed(selectedBrief()))selectedBrief().feedback.expression=value;
  });
  document.addEventListener('change',event=>{
    const el=event.target,t=topic(),b=selectedBrief(),thread=selectedThread();
    if(el.name==='sampleChoice'){sampleProgress().choice=el.value;return;}
    if(el.id==='homeFixture'){state.homeFixture=el.value;state.topics=el.value==='empty'?[]:initialTopics();state.topic='loan';if(el.value==='no-briefs')state.topics.forEach(t=>t.briefs=[]);return render();}
    if(el.name==='answerChoice'&&questionDraft()) {
      const d=questionDraft();d.choices=[...document.querySelectorAll('[name=answerChoice]:checked')].map(e=>e.value);clearAnswerError();return;
    }
    if(el.id==='answerPath'&&questionDraft()) {questionDraft().path=el.value;questionDraft().error='';render();document.querySelector('#answerPath')?.focus();return;}
    if(el.id==='feedbackKind'&&briefAllowed(b)) {b.feedback.kind=el.value;return;}
    if(el.id==='mode'&&thread) {thread.mode=el.value;thread.messageError=messageIssue(thread);state.notice='';render();document.querySelector(thread.messageError ? '#followup' : '#mode')?.focus();return;}
    if(['learn','use','operator'].includes(el.id)) {state[el.id]=el.checked;document.querySelector('#announcer').textContent='Choice updated in this demo.';if(el.id==='operator')render();return;}
    if(el.id==='eligible'&&t){t.eligible=el.checked;render();return;}
    if(el.id==='historicalConsent'&&thread){thread.historicalConsent=el.checked;return;}
    if(el.id==='researchState'&&t)t.research=el.value;
    else if(el.id==='monitorState'&&t)t.monitoring.status=el.value;
    else if(el.id==='questionState'&&t){t.question=suppliedQuestion(el.value);t.state='needs_input';state.notice='A new question was supplied in this scenario. Previous-question selections are not applied.';}
    else if(el.id==='resourceState'&&b){b.grant=el.value;if(b.grant!=='available'){clearBriefView(b);state.notice='';}}
    else if(el.id==='topicGrant'&&t){t.grant=el.value;if(t.grant!=='available'){t.briefs.forEach(clearBriefView);t.questionDrafts={};t.change='';state.notice='';}}
    else if(el.id==='threadState'&&thread){thread.revision++;thread.state=el.value;thread.grant=['expired','revoked'].includes(el.value)?el.value:'available';if(['expired','revoked','removed'].includes(el.value)){thread.turns=[];thread.draft='';thread.messageError='';thread.historicalConsent=false;state.notice='';}}
    else if(el.id==='threadSelection'&&b){b.selectedThread=el.value;return go('conversation');}
    else if(el.id==='knowledgeState')state.knowledge=el.value;
    else if(el.id==='correctionState')state.review=el.value;
    else if(el.id==='errorState')state.error=el.value;
    else return;
    state.expanded=true;render();
  });
  document.querySelector('#accountTop').addEventListener('click',()=>go(state.signed?'privacy':'login'));
  document.querySelector('#brand').addEventListener('click',e=>{e.preventDefault();go(state.signed?'home':'landing');});
  function parseRoute(hash) {
    if(hash===''||hash==='#')return {valid:true,route:state.signed?'home':'landing'};
    let parts;
    try{parts=hash.replace(/^#/,'').split('/').map(decodeURIComponent);}catch{return {valid:false};}
    const [route,id,briefId,version,threadId]=parts;
    if(parts.length>5||!Object.hasOwn(screens,route))return {valid:false,route,id};
    if(['sample','interpret','samplebrief','samplefollow','samplechecks'].includes(route))return {valid:parts.length===2&&Object.hasOwn(sampleFixtures,id),route,sampleId:id};
    const effective=route==='confirm' ? state.returnTo : route;
    const topicRoutes=['topic','clarify','capture','saved','edit','research','briefs','monitor','brief','sources','conversation','feedback'];
    const briefRoutes=['brief','sources','conversation','feedback'];
    const identifier=x=>typeof x==='string'&&/^[A-Za-z0-9_-]+$/.test(x);
    const t=state.topics.find(t=>t.id===id);
    if(topicRoutes.includes(effective)&&(!identifier(id)||!t))return {valid:false,route,id};
    let b;
    if(briefRoutes.includes(effective)){
      if(!identifier(briefId)||!(/^[1-9][0-9]*$/.test(version||''))||!Number.isSafeInteger(Number(version)))return {valid:false,route,id};
      b=t.briefs.find(b=>b.id===briefId&&b.needVersion===Number(version));
      if(!b)return {valid:false,route,id};
      if((effective==='conversation'&&!identifier(threadId))||(threadId&&!b.threads.some(t=>t.id===threadId)))return {valid:false,route,id};
    }
    return {valid:true,route,id,briefId,version,threadId,brief:b};
  }
  function readRoute() {
    const parsed=parseRoute(location.hash);
    state.route=parsed.route||'unavailable';state.notice='';state.routeInvalid=!parsed.valid;
    // Validate before touching saved selections. A missing segment is never a selection instruction.
    if(!parsed.valid){state.topic=parsed.id||'';return render();}
    if(parsed.sampleId)state.sampleId=parsed.sampleId;
    if(parsed.id)state.topic=parsed.id;
    if(parsed.brief){topic().selectedBrief=parsed.briefId;topic().selectedVersion=Number(parsed.version);if(parsed.threadId)selectedBrief().selectedThread=parsed.threadId;}
    render();
  }
  window.addEventListener('popstate',readRoute);
  window.addEventListener('hashchange',readRoute);
  // Refresh deliberately starts anonymous. #143 owns the separate real session bridge design.
  render();
})();
