const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');

// User-visible assertions only: no test-only window state or fixture-specific mutation access.
module.exports = async function correctionRegressions(browser,root,evidence) {
  let assertions=0,externalRequests=0;
  const pageErrors=[],groups=[];
  const check=(ok,message)=>{assertions++;assert.ok(ok,message);};
  for(const width of [1440,360,320]) {
    async function run(id,test) {
      const ctx=await browser.newContext({viewport:{width,height:1000},reducedMotion:'reduce'});
      ctx.on('page',p=>p.on('pageerror',e=>pageErrors.push(e.message)));
      await ctx.route('**/*',r=>{if(/^https?:/.test(r.request().url())){externalRequests++;return r.abort();}return r.continue();});
      const p=await ctx.newPage();p.setDefaultTimeout(5000);
      const a=async name=>p.locator(`[data-action="${name}"]:visible`).first().click();
      // Direct entry models saved URL/history; keeps complete resource context, unlike v0.2's topic-only routes.
      const nav=async route=>p.evaluate(r=>{const parts=location.hash.slice(1).split('/');parts[0]=r;history.pushState(null,'','#'+parts.join('/'));dispatchEvent(new PopStateEvent('popstate'));},route);
      const direct=async hash=>p.evaluate(h=>{history.pushState(null,'',h);dispatchEvent(new PopStateEvent('popstate'));},hash);
      const text=async()=>p.locator('main').innerText();
      const scenario=async(id,value)=>{await p.locator('details.review').last().evaluate(el=>el.open=true);await p.locator('#'+id).selectOption(value);};
      const login=async()=>{await a('go:login');await p.locator('#email').fill('reader@example.test');await a('email');await p.locator('#code').fill('123456');await a('verify');};
      const open=async id=>{await nav('following');await a('open:'+id);};
      const read=async id=>{await nav('briefs');await a('read:'+id);};
      await p.goto(pathToFileURL(path.join(root,'index.html')).href);
      try {
        await test({p,a,nav,direct,text,scenario,login,open,read,check});
        check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`${id} no overflow at ${width}`);
        groups.push({finding:id,width,result:'PASS'});
      } finally {await ctx.close();}
    }
    await run('UX-R01',async({p,a,nav,login,open,read,check})=>{
      async function skip(id,input) {
        const before={url:p.url(),heading:await p.locator('h1').innerText(),history:await p.evaluate(()=>history.length),value:input ? await p.locator(input).inputValue() : ''};
        await p.locator('.skip').focus();await p.keyboard.press('Enter');
        check(p.url()===before.url,`${id} skip preserves exact resource URL`);
        check(await p.locator('h1').innerText()===before.heading,`${id} skip preserves task`);
        check(await p.evaluate(()=>history.length)===before.history,`${id} skip adds no history entry`);
        check(await p.locator('main').evaluate(el=>el===document.activeElement),`${id} skip focuses main`);
        if(input)check(await p.locator(input).inputValue()===before.value,`${id} skip preserves draft`);
      }
      await skip('landing');await a('go:login');await p.locator('#email').fill('reader@example.test');await a('email');await p.locator('#code').fill('123456');await skip('OTP','#code');await a('verify');
      await open('events');await p.locator('#answer').fill('An invented area');await skip('clarification','#answer');
      await open('loan');await a('go:edit');await p.locator('#change').fill('An unsent change');await skip('edit','#change');
      await read('sufficient');await skip('brief');await a('conversation:QUESTION');await p.locator('#followup').fill('An unsent question');await skip('conversation','#followup');
      const from=p.url();await nav('brief');const to=p.url();await p.goBack();check(p.url()===from,'Back returns to same conversation');await p.goForward();check(p.url()===to,'Forward returns to same brief');
    });
    await run('UX-R02',async({p,a,nav,direct,text,scenario,login,open,read,check})=>{
      await login();await open('loan');await read('sufficient');await a('conversation:QUESTION');
      check(!(await text()).includes('earlier version'),'Current fixture not labelled historical before edit');
      await p.locator('#followup').fill('Message only for first brief');await a('message');await p.locator('#followup').fill('Draft only for first brief');const first=p.url();
      await read('partial');await a('conversation:QUESTION');
      check(!(await text()).includes('Message only for first brief'),'Partial brief never inherits sufficient turns');
      check(await p.locator('#followup').inputValue()==='','Partial starts with its own draft');
      check((await text()).includes('Why the effect varies by loan'),'Conversation labels exact selected brief');
      await p.locator('#followup').fill('Message only for second brief');await a('message');await p.locator('#followup').fill('Second brief draft');const second=p.url();
      await direct(first);check((await text()).includes('Message only for first brief'),'Exact first thread restored');check(!(await text()).includes('Message only for second brief'),'Second turns isolated');check(await p.locator('#followup').inputValue()==='Draft only for first brief','First draft restored by exact route');
      await p.goBack();check(p.url()===second,'Browser Back restores second exact resource URL');check(await p.locator('#followup').inputValue()==='Second brief draft','Back restores second draft');await p.goForward();check(p.url()===first,'Forward restores first resource URL');
      await a('thread-new');check(!(await text()).includes('Message only for first brief'),'New thread distinct from existing thread');await p.locator('#followup').fill('New thread draft');
      const opts=await p.locator('#threadSelection option').evaluateAll(es=>es.map(e=>e.value));check(opts.length===2,'Two independent threads available');await p.locator('#threadSelection').selectOption(opts[0]);check((await text()).includes('Message only for first brief'),'Switching threads restores its own history');check(await p.locator('#followup').inputValue()==='Draft only for first brief','Thread draft scoped independently');await p.locator('#threadSelection').selectOption(opts[1]);check(await p.locator('#followup').inputValue()==='New thread draft','Second thread draft retained');
      await open('loan');await a('go:edit');await p.locator('#change').fill('Limit the request to fixed-rate loans');await a('edit');await a('capture-saved');await a('go:topic');await nav('briefs');await a('older');
      for(const id of ['sufficient','partial','inconclusive','earlier']) {await a('read:'+id);check((await text()).includes('Earlier request'),`${id} pre-edit brief historical automatically`);await nav('briefs');}
      await a('read:sufficient');await a('conversation:INVESTIGATE');await p.locator('#followup').fill('Investigate in the original context');await p.locator('#historicalConsent').check();await read('partial');await a('conversation:INVESTIGATE');check(!(await p.locator('#historicalConsent').isChecked()),'Historical consent cannot transfer between briefs');
      await a('go:brief');await a('go:sources');check((await text()).includes('Why the effect varies by loan'),'Source context labels exact selected brief');
      const exact=p.url();await direct(exact.replace('/partial/2/','/partial/999/'));check((await text()).includes('This item is not available'),'Wrong version cannot silently select a different brief');
      await direct(exact);await p.locator('details.review').last().evaluate(el=>el.open=true);await a('publish-current');check(!(await text()).includes('Earlier request'),'New current-version publication is not historical');check((await text()).includes('Updated example: Home loan interest rates'),'Current publication has its own identity/title');
    });
    await run('UX-R03',async({p,a,nav,text,scenario,login,open,check})=>{
      await login();await p.locator('#draft').fill('Track a completely invented information need');await a('create');const hash=p.url(),id=decodeURIComponent(new URL(hash).hash.split('/')[1]);
      const count=async()=>{await nav('following');return p.locator(`[data-action="open:${id}"]`).count();};
      check(await count()===1,'Capture creates one retained item');await a('open:'+id);check((await p.locator('h1').innerText())==='Understanding your request','Working reopens as working');check(await p.locator('[name=answerChoice],#answer').count()===0,'No question fabricated while working');
      await a('capture-delay');await nav('following');await a('open:'+id);check((await text()).includes('This is taking longer'),'Delayed state persists on same item');
      await scenario('errorState','offline');await a('show-error');await a('recover');check((await text()).includes('Understanding your request'),'Interruption returns to same working capture');check(await count()===1,'Recovery creates no second item');
      await a('open:'+id);await a('capture-question');check(await p.locator('#answer-group').count()===1,'Question appears only on explicit supplied event');await nav('following');await a('open:'+id);check((await text()).includes('One more detail'),'Supplied question survives reopening');
      await p.locator('[name=answerChoice]').first().check();await a('answer');check((await p.locator('h1').innerText())==='Understanding your request','Same item continues working after answer');
      await a('capture-failed');await nav('following');await a('open:'+id);check((await text()).includes('We could not understand this request right now'),'Capture failure survives reopening');check(await p.locator('[name=answerChoice],#answer').count()===0,'Failure does not invent question');
      await a('capture-saved');await nav('following');await a('open:'+id);check((await text()).includes('Request saved.'),'Saved reopens with accepted understanding');check(await count()===1,'Saved item identity retained');await a('open:'+id);await a('go:research');check((await text()).includes('Not investigated yet'),'No automatic investigation from capture');
    });
    await run('UX-R04',async({p,a,nav,direct,text,scenario,login,open,read,check})=>{
      await login();await open('loan');await read('sufficient');await a('conversation:QUESTION');await p.locator('#followup').fill('Protected invented conversation');await a('message');await p.locator('#followup').fill('Protected invented draft');const threadURL=p.url();
      await scenario('researchState','revoked');check((await text()).includes('Protected invented conversation'),'Attempt revocation does not revoke independent published brief');await nav('brief');check((await text()).includes('How a rate change can affect repayments'),'Authorized retained brief survives attempt revocation');await a('go:sources');check((await text()).includes('Example loan agreement guide'),'Independently authorized source context retained');
      await scenario('resourceState','revoked');
      for(const route of ['brief','sources','conversation','feedback']) {await nav(route);check((await text()).includes('This item is not available'),`${route} obeys exact brief revocation`);check(!(await text()).includes('Example loan agreement guide'),'No stale source body');check(!(await text()).includes('Protected invented'),'No stale turns or draft');check(await p.locator('[data-action=message],[data-action=feedback],[data-action="conversation:INVESTIGATE"]').count()===0,'No child execution action');}
      await scenario('resourceState','available');await direct(threadURL);check(!(await text()).includes('Protected invented'),'Cleared view not restored by access scenario');
      await p.locator('#followup').fill('Grant expiry draft');await scenario('threadState','expired');check(!(await text()).includes('Grant expiry draft'),'Expired thread clears its draft');check(await p.locator('#followup,[data-action=message]').count()===0,'Expired grant has no send surface');await a('thread-refresh');check(await p.locator('#followup').inputValue()==='','Explicit simulated renewal returns no stale draft');
      await scenario('threadState','revoked');await direct(threadURL);check((await text()).includes('This item is not available'),'Revoked conversation denied via exact direct route');await nav('brief');check((await text()).includes('How a rate change can affect repayments'),'Revoked conversation does not revoke parent brief');
      await scenario('resourceState','expired');for(const route of ['brief','sources','conversation','feedback']) {await nav(route);check((await text()).includes('This item is not available'),`${route} obeys ended brief access`);}
      await scenario('resourceState','available');await scenario('topicGrant','unavailable');await nav('sources');check((await text()).includes('This item is not available'),'Topic authority applies to child route');await nav('following');check(await p.locator('[data-action="open:loan"]').count()===0,'Unavailable topic removed from projected list');
      await scenario('topicGrant','available');await open('loan');await read('partial');const briefURL=p.url();await nav('topic');await a('confirm:topic');await a('confirm-apply');
      await direct(briefURL);check((await text()).includes('This item is not available'),'Removed topic cannot be read by exact old brief URL');for(const route of ['sources','conversation','feedback','monitor','research','capture','edit']) {await nav(route);check((await text()).includes('This item is not available'),`Removed topic denies ${route}`);}
      await p.goBack();check((await text()).includes('This item is not available'),'History entry cannot revive removed topic');
      await nav('privacy');await a('signout');await p.goBack();check(!(await text()).includes('Your information, your choice.'),'Sign-out still clears protected view on Back');
    });
    await run('UX-R05',async({p,a,nav,text,scenario,login,open,check})=>{
      await login();await open('events');
      for(const kind of ['single','multiple','choices','text','optional']) {
        await scenario('questionState',kind);await a('answer');
        check((await p.locator('#answer-error').innerText()).length>0,`${kind} missing answer is explained`);check(await p.locator('#answer-group').getAttribute('aria-invalid')==='true',`${kind} group invalid`);check(await p.locator('#answer-group').evaluate(el=>el===document.activeElement),`${kind} focuses error group`);check((await p.locator('#answer-group').getAttribute('aria-describedby')).includes('answer-error'),`${kind} error associated`);
        if(kind==='text') {await p.locator('#answer').fill('A typed area');await nav('home');await nav('clarify');check(await p.locator('#answer').inputValue()==='A typed area','Same-question typed draft retained');}
        else {await p.locator('[name=answerChoice]').first().check();if(kind==='multiple')await p.locator('[name=answerChoice]').nth(1).check();const selected=await p.locator('[name=answerChoice]:checked').count();await nav('home');await p.goBack();check(await p.locator('[name=answerChoice]:checked').count()===selected,`${kind} Back preserves selected IDs`);await p.goForward();await nav('clarify');check(await p.locator('[name=answerChoice]:checked').count()===selected,`${kind} route return preserves selected IDs`);}
        await scenario('errorState','offline');await a('show-error');await a('recover');check(await p.locator('#answer-group').count()===1,`${kind} question restored after interruption`);await a('answer');check((await p.locator('h1').innerText())==='Understanding your request',`${kind} valid supplied answer accepted`);
      }
      await scenario('questionState','optional');await a('skip');check((await p.locator('h1').innerText())==='Understanding your request','Skip only explicitly supplied optional question');
      await scenario('questionState','single');check(await p.locator('[data-action=skip]').count()===0,'Required question has no skip');await p.locator('[name=answerChoice]').first().check();
      await p.locator('#answerPath').selectOption('text');await p.locator('#answer').fill('Independent typed path');await p.locator('#answerPath').selectOption('choices');check(await p.locator('[name=answerChoice]').first().isChecked(),'Switching answer path preserves choice draft');await a('answer');check((await p.locator('h1').innerText())==='Understanding your request','Only active choice path submitted even with dormant text draft');
      await scenario('questionState','single');await p.locator('[name=answerChoice]').first().check();await scenario('questionState','single');check(await p.locator('[name=answerChoice]:checked').count()===0,'Replacement question never reuses prior selections');check((await text()).includes('Previous-question selections are not applied'),'Changed question recovery explicit');
      await open('loan');await scenario('questionState','choices');check(await p.locator('[name=answerChoice]:checked').count()===0,'Other tracking item cannot inherit question draft');
      await p.locator('details.review').last().evaluate(el=>el.open=false);await a('answer');await p.screenshot({path:path.join(evidence,`choice-error-${width}.png`),fullPage:true});
    });
    await run('UX-R06',async({p,a,nav,text,scenario,login,open,read,check})=>{
      await login();await open('loan');await a('go:monitor');check((await text()).includes('Home loan interest rates'),'Monitoring names its topic');check((await text()).includes('Weekly checks'),'Cadence scoped to recurring topic');
      await a('monitor:PAUSED');await open('garden');await a('go:monitor');check((await text()).includes('No ongoing updates'),'One-shot topic not recurring');check(!(await text()).includes('Weekly checks'),'One-shot does not inherit loan cadence');check(await p.locator('[data-action^="read:"]').count()===0,'One-shot has no invented publication');check((await text()).includes('No scheduled checks'),'One-shot has no loan history');
      await open('events');await nav('monitor');check((await text()).includes('not supported for this request'),'Unsupported topic distinct');check(await p.locator('[data-action^="read:"]').count()===0,'Unsupported has no invented brief link');
      await open('loan');await a('go:monitor');check((await p.locator('main h1').innerText())==='Paused','Loan pause survived other topics unchanged');await a('read:sufficient');check((await p.locator('main h1').innerText())==='How a rate change can affect repayments','History opens exact matching brief');const idURL=p.url();await nav('sources');check((await text()).includes('How a rate change can affect repayments'),'Linked brief keeps source identity');await nav('monitor');await a('read:sufficient');check(p.url()===idURL,'Exact history association stable across returns');
      await scenario('resourceState','revoked');await nav('monitor');check(await p.locator('[data-action^="read:"]').count()===0,'No link for unauthorized history brief');check((await text()).includes('Linked brief is not available'),'Missing history target explained');await scenario('resourceState','available');
      await scenario('monitorState','BLOCKED');await p.locator('#operator').uncheck();check(await p.locator('[data-action="monitor:ASSESSING"]').isDisabled(),'Global OFF blocks reassess');check(!(await text()).includes('Next planned check:'),'OFF suppresses next date');await scenario('monitorState','PAUSED');check(await p.locator('[data-action="monitor:ACTIVE"]').isDisabled(),'OFF blocks resume');await scenario('monitorState','ACTIVE');check(!(await text()).includes('Next planned check:'),'OFF overrides active next check');await p.locator('#operator').check();check((await text()).includes('Next planned check:'),'Own active schedule date restored only with availability');
      await nav('home');await p.locator('#draft').fill('A brand new one-time question');await a('create');await a('capture-saved');await a('go:topic');await a('go:monitor');check((await text()).includes('No ongoing updates'),'New request has no inherited monitoring');check(await p.locator('[data-action^="read:"]').count()===0,'New request has no inherited history brief');
    });
    await run('UX-R07',async({p,a,nav,text,scenario,login,open,read,check})=>{
      await login();await open('loan');await read('sufficient');await a('go:feedback');
      for(const kind of ['CORRECTNESS','USEFULNESS','RELEVANCE']) {
        await p.locator('#feedbackKind').selectOption(kind);await p.locator('#feedback').fill(`Draft for ${kind}`);await a('go:brief');await p.goBack();check(await p.locator('#feedbackKind').inputValue()===kind,`${kind} Back preserves category`);check(await p.locator('#feedback').inputValue()===`Draft for ${kind}`,`${kind} Back preserves expression`);await p.goForward();await a('go:feedback');
        await scenario('errorState','offline');await a('show-error');await a('recover');check(await p.locator('#feedbackKind').inputValue()===kind,`${kind} safe recovery preserves category`);check(await p.locator('#feedback').inputValue()===`Draft for ${kind}`,`${kind} recovery preserves expression`);
      }
      await read('partial');await a('go:feedback');check(await p.locator('#feedbackKind').inputValue()==='RELEVANCE','Different brief gets independent feedback category');check(await p.locator('#feedback').inputValue()==='','Different brief gets independent expression');await p.locator('#feedbackKind').selectOption('CORRECTNESS');await p.locator('#feedback').fill('A partial-brief concern');
      await read('sufficient');await a('go:feedback');check(await p.locator('#feedback').inputValue()==='Draft for RELEVANCE','First brief draft restored');await p.locator('#feedbackKind').selectOption('CORRECTNESS');await a('feedback');check((await text()).includes('Correctness feedback received for “How a rate change can affect repayments”'),'Receipt matches selected kind and exact brief');check(!(await text()).includes('system learned'),'No learning promise');
      await read('partial');await a('go:feedback');check(await p.locator('#feedback').inputValue()==='A partial-brief concern','Submitting first brief does not clear another draft');
    });
  }
  check(externalRequests===0,'Correction cases make zero external HTTP requests');
  check(pageErrors.length===0,`Correction cases have no JavaScript errors: ${pageErrors.join('; ')}`);
  return {assertions,groups,externalRequests,pageErrors};
};
