// Reproduce the reviewed defects from immutable Git bytes without checking out or editing them.
const { execFileSync } = require('node:child_process');
const { createRequire } = require('node:module');
const { pathToFileURL } = require('node:url');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { chromium } = createRequire(path.resolve('web/package.json'))('@playwright/test');
const sha = 'fee8b622ca7846fea6bbc822caedd155212d8e4a';
(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(),'pib-reviewed-'));
  for (const name of ['index.html','prototype.css','prototype.js']) fs.writeFileSync(path.join(dir,name),execFileSync('git',['show',`${sha}:docs/product/consumer-ux-redesign-v1/prototype/${name}`]));
  const browser = await chromium.launch({channel:'chrome',headless:true});
  const results = []; let external = 0; const errors = [];
  const cases = {
    'UX-R01': async ({p,a,nav}) => { await nav('brief'); const before = await p.locator('h1').innerText(); await p.locator('.skip').focus(); await p.keyboard.press('Enter'); return before !== await p.locator('h1').innerText(); },
    'UX-R02': async ({p,a,nav}) => { await nav('briefs'); await a('read:sufficient'); await a('conversation:QUESTION'); await p.locator('#followup').fill('Distinctive first brief question'); await a('message'); await nav('briefs'); await a('read:partial'); await a('conversation:QUESTION'); const crossBrief=(await p.locator('main').innerText()).includes('Distinctive first brief question');await nav('topic');await a('go:edit');await p.locator('#change').fill('Limit the request to fixed-rate loans');await a('edit');await a('capture-saved');await nav('briefs');await a('read:sufficient');const missingHistorical=!(await p.locator('main').innerText()).includes('Earlier request');return {reproduced:crossBrief&&missingHistorical,variants:{crossBrief,missingHistorical}}; },
    'UX-R03': async ({p,a}) => { await p.locator('#draft').fill('An invented information request'); await a('create'); await a('go:following'); await p.locator('[data-action^="open:sample-"]').click(); return (await p.locator('main').innerText()).includes('A detail is still needed'); },
    'UX-R04': async ({p,a,nav,scenario}) => { await nav('sources');await scenario('researchState','revoked');const staleSource=(await p.locator('main').innerText()).includes('Example loan agreement guide');await nav('conversation');await p.locator('#followup').fill('An invented message after revoked attempt');await a('message');const childSend=(await p.locator('main').innerText()).includes('An invented message after revoked attempt');await scenario('researchState','published');await nav('topic'); await a('confirm:topic'); await a('confirm-apply'); await nav('brief'); const removedChild=await p.locator('[data-action="conversation:QUESTION"]').count() === 1;return {reproduced:staleSource&&childSend&&removedChild,variants:{staleSource,childSend,removedChild},qualification:'Original fixture conflates attempt and brief access; corrected scenarios separate them, not revoke independently authorized history.'}; },
    'UX-R05': async ({p,a,nav,scenario}) => { await nav('clarify'); await scenario('questionState','choices');await a('answer');const silentEmpty=await p.locator('#answer-error,[aria-invalid=true]').count()===0;await p.locator('[name=answerChoice]').first().check(); await nav('home'); await nav('clarify'); const lostSelection=!(await p.locator('[name=answerChoice]').first().isChecked());return {reproduced:silentEmpty&&lostSelection,variants:{silentEmpty,lostSelection}}; },
    'UX-R06': async ({p,a,nav}) => { await a('open:garden'); await nav('monitor'); await a('read:sufficient'); return (await p.locator('main').innerText()).includes('No published briefs in this example'); },
    'UX-R07': async ({p,a,nav}) => { await nav('feedback'); await p.locator('#feedbackKind').selectOption('CORRECTNESS'); await p.locator('#feedback').fill('An invented accuracy concern'); await nav('brief'); await nav('feedback'); return await p.locator('#feedbackKind').inputValue() === 'RELEVANCE' && await p.locator('#feedback').inputValue() !== ''; }
  };
  try {
    for (const [id,test] of Object.entries(cases)) {
      const ctx = await browser.newContext({viewport:{width:360,height:900}});
      await ctx.route('**/*',r => { if (/^https?:/.test(r.request().url())) { external++; return r.abort(); } return r.continue(); });
      const p = await ctx.newPage(); p.on('pageerror',e => errors.push(e.message));
      const a = async action => p.locator(`[data-action="${action}"]:visible`).first().click();
      const nav = async route => p.evaluate(r => { const id = location.hash.split('/')[1] || 'loan'; history.pushState(null,'',`#${r}/${id}`); dispatchEvent(new PopStateEvent('popstate')); },route);
      const scenario = async (id,v) => { await p.locator('details.review').last().evaluate(el=>el.open=true); await p.locator('#'+id).selectOption(v); };
      await p.goto(pathToFileURL(path.join(dir,'index.html')).href); await a('go:login'); await p.locator('#email').fill('reader@example.test'); await a('email'); await p.locator('#code').fill('123456'); await a('verify');
      const outcome=await test({p,a,nav,scenario});results.push({finding:id,...(typeof outcome==='boolean' ? {reproduced:outcome} : outcome)}); await ctx.close();
    }
    const report = {candidate:sha,browser:await browser.version(),width:360,results,externalRequests:external,pageErrors:errors};
    if(process.argv.includes('--record')) {
      const dest=path.join(__dirname,'..','evidence','v0.3');fs.mkdirSync(dest,{recursive:true});
      fs.writeFileSync(path.join(dest,'original-reproduction.json'),JSON.stringify(report,null,2)+'\n');
    }
    console.log(JSON.stringify(report,null,2));
    if (results.some(r=>!r.reproduced) || external || errors.length) process.exitCode=1;
  } finally {
    await browser.close();
    if(path.dirname(path.resolve(dir))!==path.resolve(os.tmpdir()) || !path.basename(dir).startsWith('pib-reviewed-')) throw new Error('Unexpected temporary evidence directory');
    fs.rmSync(dir,{recursive:true});
  }
})().catch(e=>{console.error(e);process.exitCode=1;});
