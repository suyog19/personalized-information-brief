import { test, expect, type Page } from '@playwright/test'
import { readFile, mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'
import { artifact, events, listing, titles, needId, requestOriginal, responseOriginal, runId, largeOriginal, malformedOriginal } from '../test-fixtures/admin-explorer'
import { operationKey } from '../src/trace-model'
import { explorerUrl } from '../src/ExecutionTraceAdmin'
const evidence = resolve(process.env.PIB_ADMIN_EVIDENCE_DIR || '../docs/implementation/evidence/admin-explorer-increment1')
const flags = Object.fromEntries(['allow_fetch_all_public','allow_inspect_all_public','allow_store_all_public','enable_brief_composition','enable_recurring_monitoring','enable_world_knowledge','enable_attention_intelligence','enable_personalized_research','enable_feedback_adaptation'].map(k=>[k,false]))
type Options = { paged?: boolean; artifactBody?: string | Uint8Array; forbidden?: number; user?: boolean; delayTitles?: boolean }
async function fixture(page: Page, options: Options = {}) {
 const requests: string[] = []; const unexpected: string[] = []
 let capture = { enabled: true, version: 2 }
 await page.route('**/*', async route => {
  const url = new URL(route.request().url()); const path = url.pathname; const method = route.request().method()
  if (!['/auth','/me','/api'].some(p=>path.startsWith(p))) return route.continue()
  requests.push(path + url.search)
  let body: unknown; let status = 200
  if (path === '/auth/otp/request' || path === '/auth/logout') body = {}
  else if (path === '/auth/otp/verify') body = { accessToken: 'synthetic-owner-only' }
  else if (path === '/me') body = { user: { emailId: 'admin@example.test', status: 'ACTIVE', roles: options.user ? ['USER'] : ['USER','ADMIN'] } }
  else if (path === '/api/v1/capabilities') body = { provider_administration: !options.user, llm_execution_trace: !options.user, research_workbench: true }
  else if (path === '/api/v1/tracking') { if (options.delayTitles) await new Promise(r=>setTimeout(r,400)); body = titles }
  else if (path === '/api/v1/admin/capabilities') body = { ...flags, version: 0 }
  else if (path === '/api/v1/admin/providers') body = { items: ['openai','anthropic'].map(provider=>({provider,enabled:false,budget_usd:'0',model_id:null,version:0})), supported_models: {openai:['fixture-model'],anthropic:[]}, active_llm: {provider:'openai',version:0} }
  else if (path.endsWith('/credential')) body = { status: 'not_configured', revision:'0' }
  else if (path.endsWith('/llm-traces/settings')) { if(method==='PATCH') capture = {enabled:route.request().postDataJSON().enabled,version:capture.version+1}; body = capture }
  else if (path.includes('/llm-traces/artifacts/')) { body = artifact(Number(path.split('/').at(-1)),options.artifactBody); status = options.forbidden ?? 200 }
  else if (path === '/api/v1/admin/llm-traces') {
   let rows = events.filter(e=>(!url.searchParams.get('tracking') || e.tracking_ref===url.searchParams.get('tracking')) && (!url.searchParams.get('run') || e.runtime_run_ref===url.searchParams.get('run')))
   const search=url.searchParams.get('q')
   if(search) rows=rows.filter(e => `${e.title || ''} ${e.tracking_ref || ''}`.toLowerCase().includes(search.toLowerCase()))
   if(options.paged) { const after=url.searchParams.has('after'); rows=after?[rows[0],...rows.slice(1)]:rows.slice(0,1); body=listing(rows,after?null:'opaque|cursor') }
   else body=listing(rows)
  } else { unexpected.push(path); status=404; body={} }
  await route.fulfill({status,contentType:'application/json',body:JSON.stringify(body)})
 })
 return {requests,unexpected}
}
async function login(page: Page, path = '/admin/executions') {
 await page.goto(path)
 await page.getByRole('button',{name:'Sign in',exact:true}).click()
 await page.getByLabel('Email',{exact:true}).fill('admin@example.test')
 await page.getByRole('button',{name:'Send code',exact:true}).click()
 await page.getByLabel('Email code').fill('123456')
 await page.getByRole('button',{name:'Verify code',exact:true}).click()
}
async function inspector(page: Page, index = 0, attempt = '') {
 await login(page, explorerUrl(needId,'*',operationKey(events[index]),attempt))
 await expect(page.getByRole('heading',{name:'LLM Call Inspector',exact:true})).toBeVisible()
}

test('owner walkthrough: needs, journey, retries, inspector, exact originals and deep-link history',async({page,context})=>{
 const {requests,unexpected}=await fixture(page)
 await context.grantPermissions(['clipboard-read','clipboard-write'])
 await page.addInitScript(() => {
  const write = navigator.clipboard.writeText.bind(navigator.clipboard)
  navigator.clipboard.writeText = async value => { (window as unknown as {copiedOriginal:string}).copiedOriginal=value; return write(value) }
 })
 await page.setViewportSize({width:1440,height:1000}); await mkdir(evidence,{recursive:true})
 await login(page)
 await expect(page.getByRole('link',{name:'AI research developments',exact:true})).toBeVisible()
 await page.screenshot({path:resolve(evidence,'information-needs.png'),fullPage:true})
 await page.getByRole('searchbox').fill('AI research')
 await page.getByRole('link',{name:'AI research developments',exact:true}).click()
 await expect(page.getByRole('heading',{name:'Journey details',exact:true})).toBeVisible()
 await expect(page.getByRole('link',{name:/Investigate the information need/})).toBeVisible()
 await expect(page.getByRole('link',{name:/Unclassified call/})).toBeVisible()
 await page.screenshot({path:resolve(evidence,'journey.png'),fullPage:true})
 const card=page.locator('article').filter({has:page.getByRole('link',{name:/Investigate the information need/})})
 await card.getByText(/2 attempt \/ lifecycle/).click()
 await card.getByRole('button',{name:'Inspect attempt 1',exact:true}).click()
 await expect(page.getByLabel('Attempt / invocation')).toHaveValue(JSON.stringify(['trace-b',1]))
 await expect(page.getByRole('heading',{name:'LLM Call Inspector',exact:true})).toBeVisible()
 await page.goBack()
 await expect(page.getByRole('heading',{name:'Journey details',exact:true})).toBeVisible()
 await page.goForward()
 await expect(page.getByLabel('Attempt / invocation')).toHaveValue(JSON.stringify(['trace-b',1]))
 await page.getByLabel('Attempt / invocation').selectOption(JSON.stringify(['trace-b',2]))
 expect(requests.some(p=>p.includes('/artifacts/'))).toBe(false)
 await page.getByRole('button',{name:'Load request and response originals'}).click()
 await expect(page.getByRole('region',{name:'Response original'})).toContainText('Supported synthetic finding')
 await page.screenshot({path:resolve(evidence,'call-inspector-readable.png'),fullPage:true})
 await page.getByLabel('Presentation mode').selectOption('raw')
 await page.getByLabel('Search response content').fill('Supported synthetic')
 await page.getByRole('region',{name:'Response original'}).getByRole('button',{name:'Find',exact:true}).click()
 await expect(page.locator('mark')).toContainText('Supported synthetic')
 await page.getByRole('button',{name:'Copy response original'}).click()
 expect(await page.evaluate(()=>(window as unknown as {copiedOriginal:string}).copiedOriginal)).toBe(responseOriginal)
 expect((await page.evaluate(()=>navigator.clipboard.readText())).replaceAll('\r\n','\n')).toBe(responseOriginal)
 for(const kind of ['request','response']) {
  const pending=page.waitForEvent('download'); await page.getByRole('button',{name:`Download ${kind} original`}).click()
  const file = await pending
  expect(await readFile((await file.path())!, 'utf8')).toBe(kind==='request'?requestOriginal:responseOriginal)
 }
 await page.screenshot({path:resolve(evidence,'call-inspector-raw.png'),fullPage:true})
 const deep=page.url(); await page.reload(); await loginAfterReload(page)
 await expect(page.getByRole('heading',{name:'LLM Call Inspector',exact:true})).toBeVisible(); expect(page.url()).toBe(deep)
 await page.getByRole('navigation',{name:'Administration',exact:true}).getByRole('link',{name:'LLM Execution Explorer',exact:true}).click()
 await expect(page).toHaveURL(/\/admin\/executions$/)
 await expect(page.getByRole('heading',{name:'LLM Execution Explorer',exact:true})).toBeVisible()
 expect(unexpected).toEqual([])
})
async function loginAfterReload(page:Page) {
 await page.getByRole('button',{name:'Sign in',exact:true}).click(); await page.getByLabel('Email',{exact:true}).fill('admin@example.test')
 await page.getByRole('button',{name:'Send code',exact:true}).click(); await page.getByLabel('Email code').fill('123456'); await page.getByRole('button',{name:'Verify code',exact:true}).click()
}

test('identical tracking references preserve selected owner through journeys, originals and history', async ({page}) => {
 await fixture(page)
 const seen: string[] = []
 const shared = 'shared-adversarial-reference'
 const cards = ['A','B'].map(owner => ({ owner_scope: `scope-${owner}`, ref: shared, title: `Owner ${owner} need`, user_id: `user-${owner}`, attempted_at: '2026-11-08T00:00:00Z', time_basis: 'ATTEMPT_STARTED', journeys: 1 }))
 await page.route('**/api/v1/admin/llm-traces**', async route => {
  const url = new URL(route.request().url()); seen.push(url.pathname + url.search)
  if(url.pathname.includes('/artifacts/')) {
   const id = Number(url.pathname.split('/').at(-1))
   return route.fulfill({ json: {capture_status:'COMPLETE',base64:Buffer.from(id >= 2000 ? 'Owner B exact original' : 'Owner A exact original').toString('base64')} })
  }
  const user = url.searchParams.get('user')
  if(!url.searchParams.has('tracking')) return route.fulfill({json:{...listing([]),cards,view:'needs'}})
  const owner = user === 'user-B' ? 'B' : 'A'
  const row = cards[owner === 'B' ? 1 : 0]
  if(url.searchParams.get('view') === 'journeys') return route.fulfill({json:{...listing([]),cards:[{...row,ref:`run-${owner}`}],view:'journeys',ambiguous_owner:!user}})
  const rows = events.slice(0,2).map((event,i)=>({...event,id:(owner==='B'?2001:1001)+i,runtime_run_ref:`run-${owner}`,trace_id:`trace-${owner}`,tracking_ref:shared,operation_ref:`operation-${owner}`,title:row.title}))
  return route.fulfill({json:{...listing(rows),cards:undefined,ambiguous_owner:!user}})
 })
 await login(page)
 await expect(page.getByLabel('User ID')).toHaveValue('')
 const selected = page.locator('.need-card').filter({hasText:'User ID: user-B'})
 await selected.getByRole('link',{name:'Choose journeys'}).click()
 await expect(page.getByRole('heading',{name:'Owner B need',exact:true})).toBeVisible()
 await expect(page.getByText('Owner A need',{exact:true})).toHaveCount(0)
 await expect(page.getByLabel('User ID')).toHaveValue('')
 expect(new URL(page.url()).searchParams.get('record_user')).toBe('user-B')
 await page.getByRole('link',{name:/^Journey - /}).click()
 await page.getByRole('link',{name:/Form the information need/}).click()
 await page.getByRole('button',{name:'Load request and response originals'}).click()
 await expect(page.getByRole('region',{name:'Response original'})).toContainText('Owner B exact original')
 expect(seen.filter(p=>p.includes('/artifacts/')).every(p=>/\/(2001|2002)$/.test(p))).toBe(true)
 expect(seen.filter(p=>new URL(p,'http://local').searchParams.has('tracking')).every(p=>new URL(p,'http://local').searchParams.get('user')==='user-B')).toBe(true)
 await page.goBack(); await expect(page.getByRole('region',{name:'Response original'})).toHaveCount(0)
 await page.goForward(); await expect(page.getByRole('button',{name:'Load request and response originals'})).toBeVisible()
 const deep = page.url(); await page.reload(); await loginAfterReload(page)
 await expect(page.getByRole('button',{name:'Load request and response originals'})).toBeVisible()
 expect(page.url()).toBe(deep)
 await page.getByRole('navigation',{name:'Explorer breadcrumbs'}).getByRole('link',{name:'Information needs',exact:true}).click()
 await expect(page.getByRole('link',{name:'Owner A need',exact:true})).toBeVisible()
 await expect(page.getByRole('link',{name:'Owner B need',exact:true})).toBeVisible()
 expect(new URL(page.url()).searchParams.has('record_user')).toBe(false)
})

test('pagination is single flight; missing pair becomes inspectable after loading more',async({page})=>{
 const {requests}=await fixture(page,{paged:true}); await inspector(page)
 await page.getByRole('button',{name:'Load request and response originals'}).click()
 await expect(page.getByRole('region',{name:'Response original'})).toContainText('No response event')
 await page.getByRole('button',{name:'Load more execution events'}).dblclick()
 await expect(page.getByRole('region',{name:'Response original'})).toContainText('Supported synthetic finding')
 expect(requests.filter(p=>p.includes('after='))).toHaveLength(1)
 await expect(page.getByText(/All currently indexed pages loaded/)).toBeVisible()
})

test('unknown attempt never silently substitutes latest',async({page})=>{
 await fixture(page); await inspector(page,0,'missing-attempt')
 await expect(page.getByText(/requested attempt is not in the loaded index/)).toBeVisible()
 await expect(page.getByRole('button',{name:'Load request and response originals'})).toHaveCount(0)
})

test('dedicated configuration screens guard dirty navigation and browser Back',async({page})=>{
 await fixture(page); await login(page,'/admin/trace-settings')
 await page.getByRole('checkbox').uncheck()
 let dialogs=0; page.on('dialog',async dialog=>{dialogs++;await dialog.dismiss()})
 await page.getByRole('link',{name:'Capabilities',exact:true}).click()
 await expect(page.getByRole('heading',{name:'Trace Settings',exact:true})).toBeVisible(); expect(dialogs).toBe(1)
 page.removeAllListeners('dialog'); page.once('dialog',dialog=>dialog.accept())
 await page.getByRole('link',{name:'Capabilities',exact:true}).click()
 await expect(page.getByRole('heading',{name:'Capabilities',exact:true})).toBeVisible()
 await page.getByLabel('Enable World Knowledge',{exact:false}).check()
 page.once('dialog',dialog=>dialog.dismiss()); await page.goBack()
 await expect(page).toHaveURL(/admin\/capabilities/)
 await expect(page.getByLabel('Enable World Knowledge',{exact:false})).toBeChecked()
 page.once('dialog',dialog=>dialog.accept()); await page.goBack()
 await expect(page.getByRole('heading',{name:'Trace Settings',exact:true})).toBeVisible()
 await page.getByRole('link',{name:'LLM Providers',exact:true}).click()
 await expect(page.getByRole('heading',{name:'LLM Providers',exact:true})).toBeVisible()
 await expect(page.getByRole('region',{name:'Capability settings'})).toHaveCount(0)
 await page.getByLabel('openai enabled',{exact:true}).check()
 page.once('dialog',dialog=>dialog.dismiss()); await page.getByRole('link',{name:'LLM Execution Explorer',exact:true}).click()
 await expect(page.getByLabel('openai enabled',{exact:true})).toBeChecked()
})

test('large, malformed and non-UTF8 artifacts keep exact downloads',async({page})=>{
 for(const body of [largeOriginal,malformedOriginal,new Uint8Array([255,0,128])]) {
  await page.unrouteAll({behavior:'wait'}); await fixture(page,{artifactBody:body}); await inspector(page)
  await page.getByRole('button',{name:'Load request and response originals'}).click()
  await expect(page.getByRole('button',{name:'Download response original'})).toBeVisible()
  if(typeof body!=='string') await expect(page.getByRole('button',{name:'Copy response original'})).toHaveCount(0)
  else {
   await page.getByLabel('Presentation mode').selectOption('raw')
   if(body===largeOriginal) {await page.getByLabel('Search response content').fill('EXACT-TAIL');await page.getByRole('region',{name:'Response original'}).getByRole('button',{name:'Find',exact:true}).click(); await expect(page.locator('mark')).toHaveText('EXACT-TAIL')}
  }
  const pending=page.waitForEvent('download');await page.getByRole('button',{name:'Download response original'}).click()
  const file=await pending;expect(await readFile((await file.path())!)).toEqual(typeof body==='string'?Buffer.from(body):Buffer.from(body))
 }
})

test('expired and unauthorized artifacts clear originals and do not permit alternate access',async({page})=>{
 for(const status of [401,403,404]) {
  await page.unrouteAll({behavior:'wait'});await fixture(page,{forbidden:status});await inspector(page)
  await page.getByRole('button',{name:'Load request and response originals'}).click()
  if(status===401) await expect(page.getByRole('heading',{name:'Sign in',exact:true})).toBeVisible()
  else await expect(page.getByText(/Sensitive content has been cleared/)).toBeVisible()
  await expect(page.getByRole('region',{name:'Request original'})).toHaveCount(0)
  await expect(page.getByText(/Purpose metadata: Form/)).toHaveCount(0)
 }
})

test('tablet layout, keyboard navigation, screenshots and user boundary',async({page})=>{
 await fixture(page); await page.setViewportSize({width:820,height:1180});await login(page)
 await page.getByRole('link',{name:'AI research developments',exact:true}).focus();await page.keyboard.press('Enter')
 await expect(page.getByRole('heading',{name:'Journey details',exact:true})).toBeFocused()
 await expect(page.getByRole('link',{name:/Unclassified call/})).toBeVisible()
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
 await page.screenshot({path:resolve(evidence,'journey-tablet.png'),fullPage:true})
 await page.getByRole('link',{name:'Trace Settings',exact:true}).focus();await page.keyboard.press('Enter')
 await expect(page.getByRole('heading',{name:'Trace Settings',exact:true})).toBeFocused()
 await expect(page.getByText('ON',{exact:true})).toBeVisible()
 await page.screenshot({path:resolve(evidence,'trace-settings.png'),fullPage:true})
 await page.getByRole('link',{name:'Capabilities',exact:true}).click();await expect(page.getByLabel('Enable World Knowledge',{exact:false})).toBeVisible();await page.screenshot({path:resolve(evidence,'capabilities.png'),fullPage:true})
 await page.getByRole('link',{name:'LLM Providers',exact:true}).click();await expect(page.getByLabel('openai enabled',{exact:true})).toBeVisible();await page.screenshot({path:resolve(evidence,'providers.png'),fullPage:true})
 await page.unrouteAll({behavior:'wait'});await fixture(page,{user:true});await login(page)
 await expect(page.getByRole('navigation',{name:'Administration',exact:true})).toHaveCount(0)
 await expect(page.getByText('Provider administration is unavailable.')).toBeVisible()
})

test('legacy workbench bookmarks translate into the dedicated explorer', async ({page}) => {
 await fixture(page)
 await login(page, '/admin/providers?' + new URLSearchParams({trace_tracking:needId,trace_run:runId}) + '#llm-traces')
 await expect(page).toHaveURL(/admin\/executions\?need=/)
 await expect(page.getByRole('heading',{name:'Journey details',exact:true})).toBeVisible()
 await expect(page.getByRole('link',{name:/Investigate the information need/})).toBeVisible()
})
test('search, view and capture filters survive a bookmarked refresh without re-fetching on each keystroke', async ({page}) => {
 const {requests} = await fixture(page)
 await login(page,explorerUrl(needId,'*'))
 await expect(page.getByRole('link',{name:/Unclassified call/})).toBeVisible()
 const before = requests.filter(p=>p.startsWith('/api/v1/admin/llm-traces')).length
 await page.getByRole('searchbox').fill('unclassified')
 await page.getByRole('combobox',{name:'View',exact:true}).selectOption('time')
 await page.getByLabel('Capture filter').selectOption('incomplete')
 await expect(page.getByRole('link',{name:/Unclassified call/})).toBeVisible()
 await expect(page.getByRole('link',{name:/Form the information need/})).toHaveCount(0)
 expect(requests.filter(p=>p.startsWith('/api/v1/admin/llm-traces')).length).toBe(before)
 const url=page.url();await page.reload();await loginAfterReload(page)
 await expect(page.getByRole('searchbox')).toHaveValue('unclassified')
 await expect(page.getByRole('combobox',{name:'View',exact:true})).toHaveValue('time')
 await expect(page.getByLabel('Capture filter')).toHaveValue('incomplete')
 expect(page.url()).toBe(url)
})
