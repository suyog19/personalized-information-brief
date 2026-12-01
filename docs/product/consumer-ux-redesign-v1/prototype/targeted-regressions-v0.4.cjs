const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');

module.exports=async function targeted(browser,root,evidence) {
  let assertions=0,externalRequests=0;const pageErrors=[],groups=[];
  const check=(ok,label)=>{assertions++;assert.ok(ok,label);};
  for(const width of [1440,360,320]) {
    async function run(id,test) {
      const ctx=await browser.newContext({viewport:{width,height:1000},reducedMotion:'reduce'});
      ctx.on('page',p=>p.on('pageerror',e=>pageErrors.push(e.message)));
      await ctx.route('**/*',r=>{if(/^https?:/.test(r.request().url())){externalRequests++;return r.abort();}return r.continue();});
      const p=await ctx.newPage();p.setDefaultTimeout(6000);
      const a=async name=>p.locator(`[data-action="${name}"]:visible`).first().click();
      const direct=async hash=>p.evaluate(h=>{history.pushState(null,'',h);dispatchEvent(new PopStateEvent('popstate'));},hash);
      const nav=async route=>{const parts=new URL(p.url()).hash.split('/');parts[0]='#'+route;await direct(parts.join('/'));};
      const scenario=async(id,v)=>{await p.locator('details.review').last().evaluate(el=>el.open=true);await p.locator('#'+id).selectOption(v);};
      const read=async id=>{await nav('briefs');if(id==='earlier'&&await p.locator('[data-action=older]:visible').count())await a('older');await a('read:'+id);};
      const text=async()=>p.locator('main').innerText();
      await p.goto(pathToFileURL(path.join(root,'index.html')).href);await a('go:login');await p.locator('#email').fill('reader@example.test');await a('email');await p.locator('#code').fill('123456');await a('verify');await a('open:loan');
      try {
        await test({p,a,direct,nav,scenario,read,text,check});
        check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`${id} reflows at ${width}`);
        groups.push({finding:id,width,result:'PASS'});
      }finally{await ctx.close();}
    }
    await run('UX-R02-strict-routes',async({p,a,direct,nav,read,text,check})=>{
      await read('sufficient');const briefA=p.url();await a('conversation:QUESTION');await p.locator('#followup').fill('ALPHA message');await a('message');await p.locator('#followup').fill('ALPHA draft');const threadA=p.url();const tidA=new URL(threadA).hash.split('/')[4];
      await direct('#brief/loan');check((await p.locator('h1').innerText())==='This item is not available','Missing brief identity is unavailable after sufficient');
      await direct(new URL(briefA).hash);await read('partial');await a('conversation:QUESTION');await p.locator('#followup').fill('BETA message');await a('message');const threadB=p.url(),tidB=new URL(threadB).hash.split('/')[4];
      await direct('#brief/loan');check((await p.locator('h1').innerText())==='This item is not available','Same incomplete URL is unavailable after partial');
      await direct(new URL(threadA).hash);await direct('#conversation/loan/sufficient/2');check((await p.locator('h1').innerText())==='This item is not available','Missing thread cannot choose ALPHA');
      await direct(new URL(threadA).hash);await a('thread-new');await p.locator('#followup').fill('GAMMA message');await a('message');await direct('#conversation/loan/sufficient/2');check((await p.locator('h1').innerText())==='This item is not available','Same missing-thread URL cannot choose GAMMA');
      const malformed=[
        '#brief','#brief/','#brief/loan','#brief//sufficient/2', '#brief/loan/sufficient', '#brief/loan/sufficient/',
        '#sources/loan','#sources/loan/sufficient','#feedback/loan','#feedback/loan/sufficient',
        '#conversation/loan','#conversation/loan/sufficient','#conversation/loan/sufficient/2','#conversation/loan/sufficient/2/',
        `#conversation/loan/sufficient/2/${tidB}`,`#brief/loan/sufficient/2/${tidB}`,
        '#brief/garden/sufficient/2','#brief/loan/missing/2','#topic/','#research/', '#monitor/',
        '#brief/loan/sufficient/0','#brief/loan/sufficient/02','#brief/loan/sufficient/-1','#brief/loan/sufficient/2.0','#brief/loan/sufficient/2e0','#brief/loan/sufficient/NaN','#brief/loan/sufficient/9007199254740992',
        '#brief/loan/sufficient/%202',`#conversation/loan/sufficient/2/${tidA}/extra`,'#brief/%E0%A4%A/sufficient/2','#brief/loan%2Fother/sufficient/2','#__proto__/loan'
      ];
      for(const hash of malformed){await direct(hash);check((await p.locator('h1').innerText())==='This item is not available',`Incomplete/mismatched URL denied: ${hash}`);check(await p.locator('#followup,#feedback,[data-action=message],[data-action=feedback],article').count()===0,`No child content or execution for ${hash}`);}
      await direct(new URL(threadA).hash);check((await text()).includes('ALPHA message'),'Exact ALPHA thread remains intact after invalid navigation');check(await p.locator('#followup').inputValue()==='ALPHA draft','Rejected route never overwrites scoped draft');check(!(await text()).includes('BETA message'),'Rejected route cannot mix contexts');
      await direct(new URL(threadB).hash);await p.goBack();check(p.url()===threadA,'Back restores exact ALPHA URL');await p.goForward();check(p.url()===threadB,'Forward restores exact BETA URL');
      for(const route of ['brief','sources','feedback']){await direct(`#${route}/loan/sufficient/2`);check(!(await text()).includes('This item is not available'),`${route} needs brief/version but not a thread`);check((await text()).includes('How a rate change can affect repayments'),`${route} resolves explicit identity deterministically`);}
      await nav('privacy');await a('signout');await p.goBack();check(await p.locator('#followup').count()===0,'Signed-out Back does not reveal a thread');
    });
    await run('UX-R08-mode-length',async({p,a,direct,nav,scenario,read,text,check})=>{
      await read('sufficient');await a('conversation:QUESTION');
      for(const length of [2000,2001,2500]) {
        await p.locator('#mode').selectOption('QUESTION');const draft='x'.repeat(length);await p.locator('#followup').fill(draft);await p.locator('#mode').selectOption('FEEDBACK');
        check(await p.locator('#followup').inputValue()===draft,`${length} mode switch preserves complete text`);check(await p.locator('#mode').inputValue()==='FEEDBACK',`${length} retains selected feedback mode`);
        const before=await p.locator('main ol li').count();
        if(length===2000){await a('message');check(await p.locator('#followup').inputValue()==='','2000 feedback characters accepted');check(await p.locator('main ol li').count()===before+1,'Accepted feedback adds one turn');continue;}
        check((await p.locator('#message-error').innerText()).includes('2,000'),`${length} mode switch explains limit`);check(await p.locator('#followup').evaluate(el=>el===document.activeElement),`${length} mode switch focuses relevant input`);check((await p.locator('#followup').getAttribute('aria-describedby')).includes('message-error'),`${length} error programmatically associated`);
        await p.locator('[data-action=message]').focus();await p.keyboard.press('Enter');
        check(await p.locator('#followup').inputValue()===draft,`${length} keyboard submit preserves full text`);check(await p.locator('main ol li').count()===before,`${length} rejected feedback adds no turn`);check(await p.locator('#followup').getAttribute('aria-invalid')==='true',`${length} input marked invalid`);check(!(await p.locator('main>.banner').count()),`${length} no new success banner`);
        await a('go:brief');await p.goBack();check(await p.locator('#followup').inputValue()===draft,`${length} Back restores invalid draft`);check(await p.locator('#mode').inputValue()==='FEEDBACK',`${length} Back restores mode`);
        await scenario('errorState','offline');await a('show-error');await a('recover');check(await p.locator('#followup').inputValue()===draft,`${length} interruption preserves text`);check((await p.locator('#message-error').innerText()).includes('2,000'),`${length} recovery still marks invalid text`);
        await p.locator('#mode').selectOption('QUESTION');check(await p.locator('#message-error').innerText()==='',`${length} allowed question mode clears length error`);check(await p.locator('#followup').inputValue()===draft,`${length} switching back does not truncate`);
        await p.locator('#mode').selectOption('FEEDBACK');await p.locator('form[data-form=message]').evaluate(form=>form.requestSubmit());check(await p.locator('main ol li').count()===before,`${length} form submit also rejected`);
      }
      const first=p.url();await read('partial');await a('conversation:QUESTION');check(await p.locator('#followup').inputValue()==='','Other brief does not inherit long draft');check(await p.locator('#message-error').innerText()==='','Other brief does not inherit error');await direct(new URL(first).hash);check(await p.locator('#followup').inputValue()==='x'.repeat(2500),'Original brief retains full long draft');
      await a('thread-new');check(await p.locator('#followup').inputValue()==='','New thread has independent text');check(await p.locator('#message-error').innerText()==='','New thread has independent validation');
      for(const mode of ['QUESTION','INVESTIGATE']){await p.locator('#mode').selectOption(mode);await p.locator('#followup').fill('y'.repeat(8001));await a('message');check((await p.locator('#message-error').innerText()).includes('8,000'),`${mode} explicit 8000-character limit`);check(await p.locator('#followup').inputValue()==='y'.repeat(8001),`${mode} excessive text retained`);check(await p.locator('[data-action=confirm-apply]').count()===0,`${mode} invalid input cannot enter confirmation`);}
      await p.locator('#mode').selectOption('FEEDBACK');await p.locator('#followup').fill('🌱'.repeat(2000));await a('message');check(await p.locator('#followup').inputValue()==='','Unicode code-point count matches Python service limit');
      await a('thread-new');await p.locator('#mode').selectOption('QUESTION');await p.locator('#followup').fill('A'.repeat(2500));await p.locator('#mode').selectOption('FEEDBACK');await p.locator('details.review').last().evaluate(el=>el.open=false);await p.screenshot({path:path.join(evidence,`feedback-limit-${width}.png`),fullPage:true});
    });
    await run('UX-R09-entry-action',async({p,a,direct,nav,scenario,read,text,check})=>{
      for(const brief of ['sufficient','earlier'])for(const terminal of ['close','thread-remove'])for(const mode of ['QUESTION','INVESTIGATE']) {
        await read(brief);await a('conversation:QUESTION');await a('thread-new');
        if(brief==='earlier'){await p.locator('#mode').selectOption('INVESTIGATE');await p.locator('#historicalConsent').check();}
        await a('confirm:'+terminal);await a('confirm-apply');await a('go:brief');await a('conversation:'+mode);
        check(await p.locator('#followup').count()===0,`${brief}/${terminal}/${mode} terminal thread has no composer`);await a('thread-new');
        check(await p.locator('#mode').inputValue()===mode,`${brief}/${terminal} carries explicit ${mode} into new thread`);check(await p.locator('#followup').inputValue()==='','No former thread draft carried into new thread');check(await p.locator('main ol li').count()===0,'No former thread messages carried');
        if(mode==='INVESTIGATE'){
          if(brief==='earlier')check(!(await p.locator('#historicalConsent').isChecked()),'Historical consent never inherited by new thread');
          await p.locator('#followup').fill('An invented focused question');await a('message');
          if(brief==='earlier'){check((await text()).includes('Confirm the earlier-brief context'),'Historical permission still required');await p.locator('#historicalConsent').check();await a('message');}
          check(await p.locator('[data-action=confirm-apply]').count()===1,'Explicit investigation confirmation still required');await a('confirm-cancel');check(!(await text()).includes('Working on this message'),'Cancel does not start work');
        }
      }
      await a('thread-new');check(await p.locator('#mode').inputValue()==='QUESTION','Neutral new-thread action may default to Question');
      await p.locator('#mode').selectOption('INVESTIGATE');await p.locator('#followup').fill('Original confirmation text');await p.locator('#historicalConsent').check();await a('message');await p.goBack();await p.locator('#mode').selectOption('QUESTION');await p.goForward();await a('confirm-apply');check((await text()).includes('Your message or action changed'),'Old confirmation cannot override a changed action');check(!(await text()).includes('Working on this message'),'Changed-action confirmation starts no work');
      await p.locator('#mode').selectOption('INVESTIGATE');await a('message');await p.goBack();await p.locator('#followup').fill('Changed confirmation text');await p.goForward();await a('confirm-apply');check((await text()).includes('Your message or action changed'),'Old confirmation cannot submit changed text');
      await a('message');await scenario('resourceState','revoked');check(await p.locator('[data-action=confirm-apply]').count()===0,'Brief authority still blocks confirmation');
    });
  }
  check(externalRequests===0,'v0.4 target groups make no external HTTP requests');check(pageErrors.length===0,`No v0.4 JavaScript errors: ${pageErrors.join('; ')}`);
  return {assertions,groups,externalRequests,pageErrors};
};
