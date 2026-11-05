/* Run from repository root: node docs/product/consumer-ux-redesign-v1/prototype/check-prototype.cjs */
const { createRequire } = require('node:module');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const { chromium } = createRequire(path.resolve('web/package.json'))('@playwright/test');
const root = __dirname;
const url = pathToFileURL(path.join(root,'index.html')).href;
const evidence = path.join(root,'..','evidence','v0.6');
const failures = [];
let assertions = 0;
function check(value,message) { assertions++; assert.ok(value,message); }
(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  const context = await browser.newContext({viewport:{width:1440,height:1000},reducedMotion:'reduce'});
  context.on('page',p=>p.on('pageerror',e=>failures.push(e.message)));
  const page = await context.newPage();
  const external = [];
  await context.route('**/*', async route => {
    if (/^https?:/.test(route.request().url())) { external.push(route.request().url()); await route.abort(); }
    else await route.continue();
  });
  const action = async name => {
    const el = page.locator(`[data-action="${name}"]:visible`).first();
    if (name.startsWith('go:') && await el.count() === 0) {
      await page.evaluate(route => { const parts=location.hash.slice(1).split('/');parts[0]=route;history.pushState(null,'','#'+parts.join('/'));dispatchEvent(new PopStateEvent('popstate')); },name.slice(3));
    } else await el.click();
  };
  const text = async () => page.locator('main').innerText();
  const scenario = async (id,value) => {
    const review = page.locator('details.review').last();
    if (!(await review.evaluate(el => el.open))) await review.locator('summary').click();
    await page.locator(`#${id}`).selectOption(value);
  };
  const signIn = async () => {
    await action('go:login'); await page.locator('#email').fill('reader@example.test');
    await action('email'); await page.locator('#code').fill('123456'); await action('verify');
  };
  try {
    await page.goto(url);
    await action('own-start'); await page.locator('#draft').fill('Find reliable guidance for growing tomatoes in containers.'); await action('start-auth'); await page.locator('#email').fill('reader@example.test');
    await action('email'); await page.locator('#code').fill('12'); await action('verify');
    check(await page.locator('#code').count() === 1,'Invalid OTP format stays on form');
    await page.locator('#code').fill('123456'); await action('verify');
    check(await page.locator('#draft').inputValue() === 'Find reliable guidance for growing tomatoes in containers.','User-entered draft preserved through simulated sign-in');
    check(!(await page.locator('#side').innerText()).includes('Updates'),'No unsupported global Updates navigation');
    await action('create'); check((await text()).includes('Understanding your request'),'Capture is separate from research');
    await action('capture-question'); await scenario('questionState','multiple');
    await page.locator('input[name=answerChoice]').first().check(); await action('answer'); await action('capture-saved');
    check((await text()).includes('Ongoing updates have not been activated'),'Capture does not activate monitoring');
    await action('go:topic'); await action('go:edit'); await page.locator('#change').fill('Only evidence about tomatoes.');
    await scenario('errorState','409'); await action('show-error');
    check((await text()).includes('Only evidence about tomatoes.'),'Conflict retains unsent change');
    await action('recover'); check(await page.locator('#change').inputValue() === 'Only evidence about tomatoes.','Conflict recovery preserves draft');
    await action('edit'); await action('capture-saved'); await action('go:topic');
    check((await text()).includes('Only evidence about tomatoes.'),'Edited understanding reviewed');
    await action('go:briefs');
    check((await text()).includes('No published briefs in this example'),'No unrelated topic result is fabricated');
    await action('go:following'); await action('open:loan');
    await action('go:research'); await action('confirm:research'); await action('confirm-cancel');
    check((await text()).includes('Not investigated yet'),'Cancel confirmation does not start work');
    await action('confirm:research'); await action('confirm-apply');
    check((await text()).includes('Waiting to begin'),'Explicit start changes local state');
    await action('confirm:cancel'); await action('confirm-apply');
    check((await text()).includes('Investigation stopped'),'Cancellation state');
    for (const value of ['available','queued','running','recovering','published','partial','inconclusive','withheld','empty','failed','cancelled','unavailable','revoked','superseded']) {
      await scenario('researchState',value);
      check(await page.locator('main h1').count() === 1,`Research ${value} has a heading`);
      if (['withheld','revoked','empty'].includes(value)) check(await page.locator('[data-action^="read:"]').count() === 0,`No content link for ${value}`);
    }
    await scenario('researchState','failed');
    check(await page.locator('[data-action="confirm:rerun"]').count() === 0,'No ineligible rerun');
    await page.locator('#eligible').check(); await action('refresh');
    check(await page.locator('[data-action="confirm:rerun"]').count() === 1,'Eligible rerun offered');
    await scenario('researchState','published'); await action('go:briefs'); await action('read:inconclusive');
    check((await text()).includes('no supported numerical estimate'),'Inconclusive caveat visible');
    await action('go:briefs'); await action('older'); await action('read:earlier');
    check((await text()).includes('Earlier request'),'Historical warning');
    await action('conversation:INVESTIGATE'); await page.locator('#followup').fill('What else was known at the time?');
    await action('message'); check((await text()).includes('Confirm the earlier-brief context'),'Historical investigation requires explicit confirmation');
    await page.locator('#historicalConsent').check(); await action('message'); await action('confirm-apply');
    check((await text()).includes('Working on this message'),'Focused investigation lifecycle');
    check(await page.locator('[data-action=message]').isDisabled(),'No concurrent message');
    await action('turn-cancel'); await scenario('threadState','expired');
    check(!(await text()).includes('What else was known at the time?'),'Expiry clears conversation content');
    await action('thread-refresh'); await action('confirm:close'); await action('confirm-apply');
    check((await text()).includes('conversation is closed'),'Closed history state');
    await action('confirm:thread-remove'); await action('confirm-apply');
    check((await text()).includes('Conversation removed'),'Conversation removal');
    await action('go:brief'); await action('go:feedback'); await page.locator('#feedback').fill('The evidence date is useful.'); await action('feedback');
    check((await text()).includes('No real submission or learning occurred'),'Truthful feedback receipt');
    await action('go:monitor');
    for (const value of ['ACTIVE','ASSESSING','PAUSED','BLOCKED','UNSUPPORTED','EXPIRED','COMPLETED','SUPERSEDED','NOT_MONITORED']) {
      await scenario('monitorState',value); check(await page.locator('main h1').count() === 1,`Monitoring ${value}`);
    }
    await scenario('monitorState','PAUSED'); await page.locator('#operator').uncheck();
    check(await page.locator('[data-action="monitor:ACTIVE"]').isDisabled(),'Operator OFF prevents resume');
    check(!(await text()).includes('Next planned check:'),'Operator OFF suppresses next check');
    await action('monitor-older'); check((await text()).includes('22 Oct 2026'),'History pagination');
    await action('go:privacy'); await page.locator('#learn').check();
    check(!(await page.locator('#use').isChecked()),'Consent choices independent');
    await action('go:knowledge'); await action('go:correction'); await page.locator('#correction').fill('I grow herbs, not vegetables.'); await action('correction');
    check((await text()).includes('Reviewing your correction'),'Correction not immediately accepted');
    for (const value of ['accepted','unchanged','failed','denied']) { await scenario('correctionState',value); check(await page.locator('main h1').count() === 1,`Correction ${value}`); }
    await action('confirm:clear'); await action('confirm-cancel');
    check((await text()).includes('Interested in container gardening'),'Cancel preserves information');
    await action('confirm:clear'); await action('confirm-apply');
    check((await text()).includes('No active information'),'Confirmed clear');
    for (const value of ['400','offline','slow','403','404','409','429','5xx','capture']) {
      await scenario('errorState',value); await action('show-error'); check(await page.locator('main h1').count() === 1,`Error ${value}`); await action('go:home');
    }
    // Test each screen at desktop, phone and 320px reflow width. Review controls remain collapsed.
    fs.mkdirSync(evidence,{recursive:true});
    for (const width of [1440,360,320]) {
      await page.setViewportSize({width,height:1000});
      for (const route of ['home','following','topic','clarify','capture','saved','edit','research','briefs','brief','sources','conversation','feedback','monitor','privacy','knowledge','correction']) {
        await action(`go:${route}`).catch(async () => { await page.evaluate(r => { history.pushState(null,'',`#${r}/loan`); dispatchEvent(new PopStateEvent('popstate')); },route); });
        await page.locator('details.review').last().evaluate(el => el.open = false);
        check(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),`${route} reflows at ${width}`);
        check(await page.locator('main h1').count() === 1,`${route} has single h1 at ${width}`);
        if ([1440,360].includes(width) && ['home','brief','monitor','privacy'].includes(route)) await page.screenshot({path:path.join(evidence,`${route}-${width}.png`),fullPage:true});
      }
    }
    await page.setViewportSize({width:360,height:800}); await action('go:home');
    await page.locator('details.review').last().evaluate(el => el.open = true); await action('rtl'); await action('expand-text');
    const reflow = await page.evaluate(() => ({ok:document.documentElement.scrollWidth <= innerWidth,offenders:[...document.querySelectorAll('body *')].filter(el => el.getBoundingClientRect().right > innerWidth + 1 || el.getBoundingClientRect().left < -1).map(el=>({tag:el.tagName,cls:el.className,id:el.id,width:el.getBoundingClientRect().width,left:el.getBoundingClientRect().left})).slice(0,12)}));
    check(reflow.ok,`RTL expanded text fixture reflows: ${JSON.stringify(reflow.offenders)}`);
    await action('rtl'); await action('expand-text'); await action('go:home');
    await page.locator('#draft').fill('<script>alert("fixture")</script>'); await action('go:following'); await action('go:home');
    check(await page.locator('#draft').inputValue() === '<script>alert("fixture")</script>','Draft survives route navigation as text');
    await page.goBack(); check((await text()).includes('Your interests, at a glance.'),'Browser Back restores route');
    await page.goForward(); check((await text()).includes('What matters to you?'),'Browser Forward restores route');
    await action('go:privacy'); await action('signout'); await page.goBack();
    check(!(await text()).includes('Your information, your choice.'),'Back cannot reveal protected demo screen');
    await signIn(); await page.reload();
    check((await text()).includes('Make space for what matters.'),'Reload resets demo; no false persistent session claim');
    await page.locator('main').focus(); await page.keyboard.press('Tab');
    check(await page.locator(':focus').count() === 1,'Keyboard focus available');
    await page.locator('.skip').focus(); await page.keyboard.press('Enter');
    check(await page.locator('main').evaluate(el => el === document.activeElement),'Skip link reaches main');
    await signIn(); await action('open:loan'); await action('go:clarify');
    await scenario('questionState','choices');
    check(await page.locator('#answer').count() === 0,'Text prohibited in choices-only fixture');
    await scenario('questionState','optional'); check(await page.locator('[data-action=skip]').count() === 1,'Skip only in allowed fixture');
    await action('go:conversation'); await scenario('threadState','unavailable');
    check(await page.locator('[data-action=message]').isDisabled(),'Execution unavailable prevents sending');
    const atlas = await context.newPage();
    await atlas.goto(pathToFileURL(path.join(root,'wireframes.html')).href);
    check(await atlas.locator('#atlas section').count() === 30,'All 30 wireframe compositions rendered');
    await atlas.setViewportSize({width:1440,height:1000});
    await atlas.screenshot({path:path.join(evidence,'wireframes-1440.png')});
    await atlas.close();
    check(external.length === 0,'Zero external HTTP requests');
    check(failures.length === 0,`No page errors: ${failures.join(', ')}`);
    const corrections=await require('./correction-regressions.cjs')(browser,root,evidence);
    const targeted=await require('./targeted-regressions-v0.4.cjs')(browser,root,evidence);
    const r10=await require('./r10-regressions.cjs')(browser,root,evidence);
    const onboarding=await require('./onboarding-regressions.cjs')(browser,root,evidence);
    const pack=path.join(root,'..');let localLinks=0;
    for(const name of fs.readdirSync(pack).filter(n=>n.endsWith('.md'))) {
      const content=fs.readFileSync(path.join(pack,name),'utf8');
      for(const [,link] of content.matchAll(/\]\(([^)]+)\)/g)) {
        if(/^(https?:|#)/.test(link)) continue;
        assert.ok(fs.existsSync(path.resolve(pack,link.split('#')[0])),`${name}: missing local target ${link}`);localLinks++;
      }
    }
    const ids=[...fs.readFileSync(path.join(pack,'api-journey-audit.md'),'utf8').matchAll(/^\| (J\d\d) \|/gm)].map(m=>m[1]);
    assert.deepEqual(ids,Array.from({length:46},(_,i)=>'J'+String(i+1).padStart(2,'0')),'All journey IDs preserved once');
    assert.ok(!/\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|localStorage|sessionStorage)\s*[.(]/.test(fs.readFileSync(path.join(root,'prototype.js'),'utf8')),'No network or persistent browser-storage APIs in prototype');
    const result={result:'PASS',existingAssertions:assertions,correctionAssertions:corrections.assertions,targetedAssertions:targeted.assertions,r10Assertions:r10.assertions,onboardingAssertions:onboarding.assertions,totalAssertions:assertions+corrections.assertions+targeted.assertions+r10.assertions+onboarding.assertions,correctionGroups:corrections.groups,targetedGroups:targeted.groups,r10Groups:r10.groups,onboardingGroups:onboarding.groups,staticChecks:{localMarkdownTargets:localLinks,journeyIds:46,noNetworkOrPersistentStorageAPIs:true},browser:await browser.version(),viewports:[1440,360,320],externalRequests:external.length+corrections.externalRequests+targeted.externalRequests+r10.externalRequests+onboarding.externalRequests,pageErrors:failures.length+corrections.pageErrors.length+targeted.pageErrors.length+r10.pageErrors.length+onboarding.pageErrors.length};
    fs.writeFileSync(path.join(evidence,'browser-results.json'),JSON.stringify(result,null,2)+'\n');
    const digest=filename=>createHash('sha256').update(fs.readFileSync(filename)).digest('hex');
    const sourceDigests=Object.fromEntries(fs.readdirSync(root).sort().filter(n=>fs.statSync(path.join(root,n)).isFile()).map(n=>[n,digest(path.join(root,n))]));
    const evidenceDigests=Object.fromEntries(fs.readdirSync(evidence).sort().filter(n=>n!=='sha256.json'&&fs.statSync(path.join(evidence,n)).isFile()).map(n=>[n,digest(path.join(evidence,n))]));
    fs.writeFileSync(path.join(evidence,'sha256.json'),JSON.stringify({algorithm:'sha256',prototype_sources:sourceDigests,evidence:evidenceDigests},null,2)+'\n');
    console.log(JSON.stringify(result,null,2));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
