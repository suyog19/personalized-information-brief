/* Focused owner-selected landing integration check; no broad review campaign. */
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url'),{createHash}=require('node:crypto');
const {chromium}=createRequire(path.resolve('web/package.json'))('@playwright/test');
const root=__dirname,evidence=path.join(root,'..','evidence','v0.7');
const check=(v,label)=>{assertions++;assert.ok(v,label);};let assertions=0,requests=0;const errors=[],groups=[];
(async()=>{
 fs.mkdirSync(evidence,{recursive:true});const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
 for(const width of [1440,360,320]){
  const ctx=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});
  await ctx.route('**/*',r=>{if(/^https?:/.test(r.request().url())){requests++;return r.abort();}return r.continue();});
  const p=await ctx.newPage();p.on('pageerror',e=>errors.push(e.message));
  const a=async name=>p.locator(`[data-action="${name}"]:visible`).first().click();
  const text=()=>p.locator('main').innerText();
  const shot=async(name,fullPage=true)=>{await p.evaluate(()=>{document.activeElement?.blur();window.scrollTo(0,0);});await p.screenshot({path:path.join(evidence,`${name}-${width}.png`),fullPage});};
  try{
   await p.goto(pathToFileURL(path.join(root,'index.html')).href);
   check(await p.locator('.topic-tile').count()===8,'Eight stationary breadth-first cards');
   check((await text()).includes('Explore once')&&(await text()).includes('Follow over time'),'Both modes visible');
   check((await text()).includes('not required categories'),'Topics are inspiration, not required categories');
   check(await p.locator('main h1').count()===1,'Single landing h1');
   check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Landing reflows');
   for(const name of ['own-start','sample-pick:garden']){const box=await p.locator(`[data-action="${name}"]:visible`).first().boundingBox();check(box&&box.y+box.height<=900,'Own request and demo in first viewport');}
   check(await p.evaluate(()=>document.getAnimations().length===0),'Static reduced-motion rendering');
   const hash=new URL(p.url()).hash;await p.locator('.skip').focus();await p.keyboard.press('Enter');check(new URL(p.url()).hash===hash,'Skip does not navigate');check(await p.locator('main').evaluate(e=>e===document.activeElement),'Skip focuses main');
   await shot('landing-option-a');await shot('landing-option-a-viewport',false);
   await p.locator('[data-action="own-start"]').first().focus();await p.keyboard.press('Tab');
   check(await p.locator('[data-action="sample-pick:garden"]').first().evaluate(e=>e===document.activeElement),'Tab reaches guided CTA after own request');
   for(const tile of await p.locator('.topic-tile').all()){await p.keyboard.press('Tab');check(await tile.evaluate(e=>e===document.activeElement),'Native Tab order reaches each topic');}
   await p.locator('[data-action="sample-pick:garden"]').first().focus();await p.keyboard.press('Enter');
   check((await text()).includes('How can I grow healthy vegetables in a small balcony?'),'Gardening is the guided entry');
   check((await text()).includes('Sample content'),'Guest tour labelled prewritten');await a('go:interpret');await p.locator('[name=sampleChoice]').nth(1).focus();await p.keyboard.press('Space');await a('go:samplebrief');
   check((await text()).includes('Understanding the available light'),'Prepared focus retained');check((await text()).includes('not a citation')&&(await text()).includes('cannot promise a healthy crop'),'Source and substantive uncertainty remain visible');
   if(width!==320)await shot('gardening-brief');
   await p.goBack();check(await p.locator('[name=sampleChoice]').nth(1).isChecked(),'Back retains exact prepared choice');await p.goForward();await a('go:samplefollow');await a('sample-answer');check((await text()).includes('prewritten answer'),'Prepared follow-up, no live model');await a('go:samplechecks');check((await text()).includes('no checks active'),'One-off demo never enables monitoring');await a('go:landing');
   for(const id of ['loan','car','space']){await a('sample-pick:'+id);check(new URL(p.url()).hash==='#sample/'+id,'Exact optional prepared sample '+id);await a('go:landing');}
   await a('own-start');check(await p.locator('#draft').inputValue()==='','Own request does not copy gardening');await p.locator('#draft').fill('My invented prior draft');await a('go:landing');await a('inspire:career');check(await p.locator('#draft').inputValue()==='My invented prior draft','Inspiration never overwrites an existing draft');check(await p.locator('[data-action="use-inspiration"]').count()===0,'No hidden replace action on nonempty draft');
   for(const id of ['career','culture','travel','wellbeing']){
    await p.reload();await a('inspire:'+id);check((await text()).includes('no prepared answer or tour'),'Inspiration-only boundary '+id);check(await p.locator('#draft').inputValue()==='','Suggestion not automatically copied '+id);await a('use-inspiration');check((await p.locator('#draft').inputValue()).length>0,'Explicit wording use creates editable draft '+id);check((await text()).includes('Nothing was submitted'),'Explicit wording use never submits '+id);
    if(id==='career'&&width===360)await shot('inspiration-draft');
   }
   await a('start-auth');await p.locator('#email').fill('option-a@example.test');await a('email');await a('go:ideas');await a('own-start');const draft=await p.locator('#draft').inputValue();check(draft.length>0,'Abandoned OTP draft preserved');await a('start-auth');await a('email');await p.locator('#code').fill('123456');await a('verify');check(await p.locator('#draft').inputValue()===draft,'OTP restores exact draft for review');check((await text()).includes('Review your draft'),'Sign-in does not auto-create');
   groups.push({width,result:'PASS',scenarios:['static collage / both modes / first-viewport actions','keyboard and reflow','four-step gardening and optional samples','inspiration draft safety','OTP handoff']});
  }finally{await ctx.close();}
 }
 // Reuse only the existing onboarding compatibility module. Its screenshots go
 // to a separate OS-temp folder; no historic evidence is overwritten.
 const compatibilityDir=fs.mkdtempSync(path.join(os.tmpdir(),'pib-option-a-compat-'));
 const compatibility=await require('./onboarding-regressions.cjs')(browser,root,compatibilityDir);
 check(requests===0,'Focused run makes no external HTTP request');check(errors.length===0,'Focused run has no page errors');
 const result={result:'PASS',browser:await browser.version(),viewports:[1440,360,320],focusedAssertions:assertions,groups,onboardingCompatibility:{assertions:compatibility.assertions,groups:compatibility.groups},externalRequests:requests+compatibility.externalRequests,pageErrors:[...errors,...compatibility.pageErrors],notRun:'Full 1717-assertion suite and application/integration suites; bounded visual integration scope only'};
 fs.writeFileSync(path.join(evidence,'results.json'),JSON.stringify(result,null,2)+'\n');
 const hash=f=>createHash('sha256').update(fs.readFileSync(f)).digest('hex');
 const files=d=>Object.fromEntries(fs.readdirSync(d).sort().filter(n=>fs.statSync(path.join(d,n)).isFile()&&n!=='sha256.json').map(n=>[n,hash(path.join(d,n))]));
 fs.writeFileSync(path.join(evidence,'sha256.json'),JSON.stringify({algorithm:'sha256',prototype_sources:files(root),evidence:files(evidence)},null,2)+'\n');console.log(JSON.stringify(result,null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
