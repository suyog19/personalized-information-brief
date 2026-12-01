// Immutable before traces for R02/R08/R09. Never checks out or rewrites the old candidate.
const {execFileSync}=require('node:child_process');
const {createRequire}=require('node:module');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {chromium}=createRequire(path.resolve('web/package.json'))('@playwright/test');
const sha='6bda8a12e0acd1b3c4d36668c07bb28195c1e513';
(async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'pib-v03-before-'));
  for(const name of ['index.html','prototype.css','prototype.js'])fs.writeFileSync(path.join(dir,name),execFileSync('git',['show',`${sha}:docs/product/consumer-ux-redesign-v1/prototype/${name}`]));
  const browser=await chromium.launch({channel:'chrome',headless:true});
  const results=[],errors=[];let external=0;
  try {
    for(const width of [1440,360,320])for(const id of ['UX-R02','UX-R08','UX-R09']) {
      const ctx=await browser.newContext({viewport:{width,height:1000}});
      ctx.on('page',p=>p.on('pageerror',e=>errors.push(e.message)));
      await ctx.route('**/*',r=>{if(/^https?:/.test(r.request().url())){external++;return r.abort();}return r.continue();});
      const p=await ctx.newPage();p.setDefaultTimeout(5000);
      const a=async name=>p.locator(`[data-action="${name}"]:visible`).first().click();
      const direct=async hash=>p.evaluate(h=>{history.pushState(null,'',h);dispatchEvent(new PopStateEvent('popstate'));},hash);
      const nav=async route=>{const parts=new URL(p.url()).hash.split('/');parts[0]='#'+route;await direct(parts.join('/'));};
      const read=async brief=>{await nav('briefs');await a('read:'+brief);};
      await p.goto(pathToFileURL(path.join(dir,'index.html')).href);await a('go:login');await p.locator('#email').fill('reader@example.test');await a('email');await p.locator('#code').fill('123456');await a('verify');await a('open:loan');
      let variants;
      if(id==='UX-R02') {
        await read('sufficient');await direct('#brief/loan');const first=await p.locator('h1').innerText();await read('partial');await direct('#brief/loan');const second=await p.locator('h1').innerText();
        await read('sufficient');await a('conversation:QUESTION');await p.locator('#followup').fill('ALPHA');await a('message');await direct('#conversation/loan/sufficient/2');const alpha=(await p.locator('main').innerText()).includes('ALPHA');await a('thread-new');await p.locator('#followup').fill('BETA');await a('message');await direct('#conversation/loan/sufficient/2');const beta=(await p.locator('main').innerText()).includes('BETA');
        variants={sameBriefURLResolvesDifferentContent:first!==second,missingThreadAdoptsPriorSelection:alpha&&beta};
      } else if(id==='UX-R08') {
        await read('sufficient');await a('conversation:QUESTION');await p.locator('#followup').fill('x'.repeat(2500));await p.locator('#mode').selectOption('FEEDBACK');
        const nativeValid=await p.locator('#followup').evaluate(el=>el.value.length===2500&&el.checkValidity()&&!el.validity.tooLong);
        await a('message');variants={nativeValidityMissesRetainedLength:nativeValid,falseSuccessClearsDraft:await p.locator('#followup').inputValue()===''&&(await p.locator('main').innerText()).includes('Feedback received in the demo')};
      } else {
        await read('sufficient');await a('conversation:QUESTION');await a('confirm:close');await a('confirm-apply');await a('go:brief');await a('conversation:INVESTIGATE');await a('thread-new');
        variants={explicitInvestigationResetsToQuestion:await p.locator('#mode').inputValue()==='QUESTION'};
      }
      results.push({finding:id,width,variants,reproduced:Object.values(variants).every(Boolean)});await ctx.close();
    }
    const result={candidate:sha,browser:await browser.version(),results,externalRequests:external,pageErrors:errors};
    if(process.argv.includes('--record')){const dest=path.join(__dirname,'..','evidence','v0.4');fs.mkdirSync(dest,{recursive:true});fs.writeFileSync(path.join(dest,'v0.3-reproduction.json'),JSON.stringify(result,null,2)+'\n');}
    console.log(JSON.stringify(result,null,2));if(results.some(r=>!r.reproduced)||external||errors.length)process.exitCode=1;
  }finally{
    await browser.close();if(path.dirname(path.resolve(dir))!==path.resolve(os.tmpdir())||!path.basename(dir).startsWith('pib-v03-before-'))throw Error('Unexpected temp path');fs.rmSync(dir,{recursive:true});
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
