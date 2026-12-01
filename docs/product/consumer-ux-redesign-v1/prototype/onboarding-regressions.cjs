const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
module.exports=async function onboarding(browser,root,evidence){
  let assertions=0,externalRequests=0;const pageErrors=[],groups=[];
  const check=(v,s)=>{assertions++;assert.ok(v,s);};
  for(const width of [1440,360,320]){
    const ctx=await browser.newContext({viewport:{width,height:1000},reducedMotion:'reduce'});
    await ctx.route('**/*',r=>{if(/^https?:/.test(r.request().url())){externalRequests++;return r.abort();}return r.continue();});
    const p=await ctx.newPage();p.on('pageerror',e=>pageErrors.push(e.message));
    const a=async x=>p.locator(`[data-action="${x}"]:visible`).first().click();
    const text=()=>p.locator('main').innerText();
    const shot=async name=>{if(await p.locator('details.review').count())await p.locator('details.review').last().evaluate(e=>e.open=false);await p.evaluate(()=>document.activeElement?.blur());await p.screenshot({path:path.join(evidence,`${name}-${width}.png`),fullPage:true});};
    const layout=async label=>{check(await p.locator('main h1').count()===1,label+' single heading');check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),label+' reflows');};
    try{
      await p.goto(pathToFileURL(path.join(root,'index.html')).href);
      check((await text()).includes('Explore once')&&(await text()).includes('Follow over time')&&await p.locator('.topic-tile').count()===8,'Static collage retains both everyday modes and broad example choices');
      await layout('Landing');await shot('onboarding-landing');
      await p.locator('[data-action="sample-pick:car"]').focus();await p.keyboard.press('Enter');
      check((await text()).includes('Sample content'),'Keyboard entry is a clearly labelled sample');await shot('onboarding-request');await a('go:interpret');
      await p.locator('[name=sampleChoice]').nth(1).focus();await p.keyboard.press('Space');await shot('onboarding-interpretation');await a('go:samplebrief');
      check((await text()).includes('Everyday convenience'),'Prepared clarification appears in brief focus');check((await text()).includes('not a citation')&&(await text()).includes('What we cannot establish'),'Visible source/uncertainty boundaries');check(await p.locator('main a[href^="http"]').count()===0,'No fabricated live source links');
      await layout('Sample brief');await shot('onboarding-brief');await p.goBack();check(await p.locator('[name=sampleChoice]').nth(1).isChecked(),'Clarification survives Back');await p.goForward();check((await text()).includes('Everyday convenience'),'Forward keeps sample context');
      await a('go:samplefollow');await p.locator('[data-action="sample-answer"]').focus();await p.keyboard.press('Enter');check((await text()).includes('Prepared sample answer'),'Follow-up explicitly prewritten and keyboard operable');await shot('onboarding-followup');await a('go:samplechecks');check((await text()).includes('no checks active')&&(await text()).includes('No alerts, email or push'),'Recurrence is not silently enabled or notifications promised');await layout('Following sample');await shot('onboarding-checks');
      await a('go:ideas');await shot('onboarding-ideas');
      for(const id of ['loan','garden','food','space','stories']){
        await a('sample-pick:'+id);await a('go:interpret');check(await p.locator('[name=sampleChoice]:checked').count()===0,id+' inherits no other sample choice');await a('go:samplebrief');await layout(id+' brief');await a('go:samplefollow');await a('sample-answer');check((await text()).includes('Prepared sample answer'),id+' deterministic follow-up');await a('go:ideas');
      }
      await a('sample-pick:car');await a('go:interpret');check(await p.locator('[name=sampleChoice]').nth(1).isChecked(),'Revisiting own sample preserves its choice');
      await a('own-start');check(await p.locator('#draft').inputValue()==='','Own-interest composer never blindly inherits sample');
      const draft='My invented interest, kept as a draft';await p.locator('#draft').fill(draft);await shot('onboarding-own');await a('start-auth');check((await text()).includes('Nothing has been submitted'),'Auth boundary explicitly unsent');await p.locator('#email').fill('sample-reader@example.test');await shot('onboarding-signin');await a('email');await shot('onboarding-code');
      await a('go:ideas');await a('sample-pick:loan');await a('own-start');check(await p.locator('#draft').inputValue()===draft,'Abandoned sign-in and other sample retain own draft');await a('start-auth');await a('email');await p.locator('#code').fill('123456');await a('verify');
      check(await p.locator('#draft').inputValue()===draft,'Sign-in restores editable draft');check((await text()).includes('Review your draft'),'Sign-in never auto-creates request');
      await layout('Returning Home');check(await p.locator('#home-briefs').count()===1,'Returning Home prioritizes per-topic briefs');check(await p.locator('[data-action="open:events"]').count()>0,'Needs-input request remains actionable');await shot('onboarding-returning');
      const selected=await p.locator('[data-action^="home-read:"]').first().getAttribute('data-action');await a(selected);check((await text()).includes('How a rate change can affect repayments'),'Home opens exact authorized brief');await a('go:home');
      await a('focus-draft');check(await p.locator('#draft').evaluate(e=>e===document.activeElement),'Returning shortcut reaches composer without navigation');
      await p.locator('details.review').last().evaluate(e=>e.open=true);await p.locator('#resourceState').selectOption('revoked');check(await p.locator('[data-action="home-read:loan~sufficient"]').count()===0,'Home suppresses revoked brief');check(await p.locator('[data-action="home-read:loan~partial"]').count()===1,'Home uses available same-topic alternative');
      await p.locator('details.review').last().evaluate(e=>e.open=true);await p.locator('#topicGrant').selectOption('unavailable');check(await p.locator('[data-action^="home-read:loan~"]').count()===0,'Home suppresses unavailable topic');
      await p.locator('details.review').last().evaluate(e=>e.open=true);await p.locator('#homeFixture').selectOption('no-briefs');check((await text()).includes('No available briefs to show'),'Returning empty briefs are truthful');await shot('onboarding-no-briefs');
      await p.locator('details.review').last().evaluate(e=>e.open=true);await p.locator('#homeFixture').selectOption('empty');check((await text()).includes('Your first step'),'Empty account has first-request guidance');check(await p.locator('#draft').inputValue()===draft,'Home fixture changes do not submit or erase draft');await layout('First request Home');await shot('onboarding-first-home');
      await a('go:ideas');await a('go:home');check(await p.locator('#draft').inputValue()===draft,'How it works revisit leaves draft intact');
      await a('create');check((await text()).includes('Understanding your request'),'Only explicit Continue creates capture');check(!(await text()).includes('Researching'),'Creating request does not start investigation');
      await a('go:privacy');await a('signout');await p.goBack();check(!(await text()).includes(draft),'Signed-out Back does not reveal protected request');
      await p.reload();check((await text()).includes('Understand a question.'),'Reload honestly resets to anonymous landing');await a('own-start');check(await p.locator('#draft').inputValue()==='','Reload restores no private draft or persistent session');
      groups.push({scenario:'Example-led onboarding and Home',width,result:'PASS'});
    }finally{await ctx.close();}
  }
  check(externalRequests===0,'Onboarding zero external requests');check(pageErrors.length===0,'Onboarding no page errors');
  return {assertions,groups,externalRequests,pageErrors};
};
