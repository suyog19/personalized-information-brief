const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');

module.exports=async function r10(browser,root,evidence,{before=false}={}) {
  let assertions=0,externalRequests=0;const pageErrors=[],groups=[],traces=[];
  const check=(ok,label)=>{assertions++;assert.ok(ok,label);};
  for(const width of [1440,360,320]) {
    const cases=before ? ['closed','unavailable','running'] : ['closed','unavailable','running','removed','expired','revoked','brief-loss','topic-loss','active'];
    for(const kind of cases) {
      const ctx=await browser.newContext({viewport:{width,height:1000},reducedMotion:'reduce'});
      ctx.on('page',p=>p.on('pageerror',e=>pageErrors.push(e.message)));
      await ctx.route('**/*',r=>{if(/^https?:/.test(r.request().url())){externalRequests++;return r.abort();}return r.continue();});
      const p=await ctx.newPage();p.setDefaultTimeout(6000);
      const a=async name=>p.locator(`[data-action="${name}"]:visible`).first().click();
      const scenario=async(id,v)=>{await p.locator('details.review').last().evaluate(el=>el.open=true);await p.locator('#'+id).selectOption(v);};
      const direct=async hash=>p.evaluate(h=>{history.pushState(null,'',h);dispatchEvent(new PopStateEvent('popstate'));},hash);
      const text=async()=>p.locator('main').innerText();
      // Redeliver the original DOM action after the intervening projection update. This
      // exercises final admission even when the new rendering has hidden its button.
      const deliver=async button=>button.evaluate(el=>{document.querySelector('main').appendChild(el);el.click();el.remove();});
      const draft='An invented R10 focused question';
      try {
        await p.goto(pathToFileURL(path.join(root,'index.html')).href);await a('go:login');await p.locator('#email').fill('reader@example.test');await a('email');await p.locator('#code').fill('123456');await a('verify');await a('open:loan');await a('go:briefs');
        if(kind==='active'){await a('older');await a('read:earlier');}else await a('read:sufficient');
        await a('conversation:INVESTIGATE');await p.locator('#followup').fill(draft);
        if(kind==='active'){
          await a('message');check((await text()).includes('Confirm the earlier-brief context'),'Historical consent remains required before confirmation');await p.locator('#historicalConsent').check();
        }
        await a('message');const confirmation=new URL(p.url()).hash;
        const stale=await p.locator('[data-action=confirm-apply]').elementHandle();
        if(kind==='active') {
          await a('confirm-apply');check((await text()).includes('Working on this message'),'Valid active historical confirmation still admits');check(await p.locator('main ol li').count()===1,'Valid confirmation adds exactly one turn');
          await deliver(stale);check(await p.locator('main ol li').count()===1,'Repeated stale confirmation adds no parallel turn');check(await p.locator('#threadState').inputValue()==='running','Repeated action never reopens/overwrites running state');
        }else {
          const id=kind==='brief-loss' ? 'resourceState' : kind==='topic-loss' ? 'topicGrant' : 'threadState';
          await scenario(id,kind==='brief-loss' ? 'revoked' : kind==='topic-loss' ? 'unavailable' : kind);
          if(!before)check(await p.locator('[data-action=confirm-apply]').count()===0,`${kind} removes stale confirmation eligibility immediately`);
          if(!before&&['closed','unavailable','running'].includes(kind)){
            check((await text()).includes(draft),`${kind} blocked view keeps safe unsent question`);
            if(kind==='closed'){await p.locator('details.review').last().evaluate(el=>el.open=false);await p.screenshot({path:path.join(evidence,`r10-blocked-${width}.png`),fullPage:true});}
          }
          await deliver(stale);
          const admitted=(await text()).includes('Focused investigation requested in this demo');
          if(before){check(admitted,`Original R10 reproduced for ${kind}`);traces.push({width,state:kind,staleAdmitted:admitted});}
          else {
            check(!admitted,`${kind} final admission denies a stale DOM action`);check(await p.locator('main ol li').count()===0,`${kind} adds no turn/receipt`);
            if(['closed','unavailable','running'].includes(kind)) {
              check(await p.locator('#threadState').inputValue()===kind,`${kind} does not overwrite/reopen current state`);
              const retained=await p.locator('#followup').count() ? await p.locator('#followup').inputValue() : await text();
              check(retained.includes(draft),`${kind} retains unsent draft through denied admission`);
              await scenario('threadState','active');await direct(confirmation);check(await p.locator('[data-action=confirm-apply]').count()===0,`${kind} active restoration does not revive the old revision's confirmation`);
              await a('confirm-cancel');check(await p.locator('#followup').inputValue()===draft,`${kind} deliberate review restores same thread draft`);
              await a('message');check(await p.locator('[data-action=confirm-apply]').count()===1,`${kind} fresh review captures eligible revision`);await a('confirm-apply');check(await p.locator('main ol li').count()===1,`${kind} renewed review admits exactly one turn`);
            } else {
              check(!(await text()).includes(draft),`${kind} existing removal/access-loss clearing remains intact`);
            }
          }
        }
        if(!before)check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`R10 ${kind} reflows at ${width}`);
      }finally{await ctx.close();}
    }
    groups.push({finding:'UX-R10',width,result:before ? 'REPRODUCED' : 'PASS'});
  }
  check(externalRequests===0,'R10 makes zero external HTTP requests');check(pageErrors.length===0,`R10 has no JS errors: ${pageErrors.join('; ')}`);
  return {assertions,groups,traces,externalRequests,pageErrors};
};

if(require.main===module) (async()=>{
  const {execFileSync}=require('node:child_process');const {createRequire}=require('node:module');const os=require('node:os');
  const {chromium}=createRequire(path.resolve('web/package.json'))('@playwright/test');
  const sha='9773ed1f0fa0d54e80de4058160bf700de43c8ae',dir=fs.mkdtempSync(path.join(os.tmpdir(),'pib-r10-before-'));
  for(const name of ['index.html','prototype.css','prototype.js'])fs.writeFileSync(path.join(dir,name),execFileSync('git',['show',`${sha}:docs/product/consumer-ux-redesign-v1/prototype/${name}`]));
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    const result={candidate:sha,browser:await browser.version(),...await module.exports(browser,dir,null,{before:true})};
    if(process.argv.includes('--record')){const dest=path.join(__dirname,'..','evidence','v0.5');fs.mkdirSync(dest,{recursive:true});fs.writeFileSync(path.join(dest,'r10-before.json'),JSON.stringify(result,null,2)+'\n');}
    console.log(JSON.stringify(result,null,2));
  }finally{await browser.close();if(path.dirname(path.resolve(dir))!==path.resolve(os.tmpdir())||!path.basename(dir).startsWith('pib-r10-before-'))throw Error('Unexpected temp path');fs.rmSync(dir,{recursive:true});}
})().catch(e=>{console.error(e);process.exitCode=1;});
