import { chromium, expect } from '../../pib-app/node_modules/@playwright/test/index.mjs'
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const base = 'https://localhost:18443'
const deep = '/following/trk_' + 'a'.repeat(32)
const profile = await mkdtemp(join(tmpdir(), 'pib-https-profile-'))
const results = []
let context
async function check(name, action) { try { await action() } catch(error) { console.log('FAIL', name, await context.pages()[0]?.locator('body').innerText()); console.log('COOKIE FLAGS', (await context.cookies()).map(({value,...rest})=>rest)); throw error }; results.push(name); console.log('PASS', name) }
async function launch() { const result=await chromium.launchPersistentContext(profile, { headless: true, ignoreHTTPSErrors: true, ...(process.env.PIB_TEST_CHROMIUM ? {executablePath:process.env.PIB_TEST_CHROMIUM} : {}) }); result.on('page',page=>page.on('pageerror',e=>console.log('PAGE ERROR',e.message))); for(const page of result.pages()) page.on('pageerror',e=>console.log('PAGE ERROR',e.message)); return result }
async function login(page) {
  await page.goto(base + '/')
  await page.getByLabel('Email', {exact:true}).fill('synthetic@example.test')
  await page.getByRole('button', {name:'Send code', exact:true}).click()
  await page.getByLabel('Email code', {exact:true}).fill('123456')
  const verified = page.waitForResponse(r => r.url().endsWith('/browser/auth/otp/verify'))
  await page.getByRole('button', {name:'Verify code', exact:true}).click()
  const response = await verified
  expect(await response.text()).not.toContain('sj_sess_')
  expect(response.headers()['cache-control']).toBe('private, no-store')
  await expect(page.getByRole('button', {name:'Sign out',exact:true})).toBeVisible()
}
try {
  context = await launch(); let page = context.pages()[0]
  await check('actual HTTPS OTP bridge strips token and persists secure HttpOnly cookie', async()=>{
    await login(page)
    const cookie = (await context.cookies()).find(c=>c.name==='__Host-pib_session')
    expect(cookie).toBeTruthy(); expect(cookie.secure).toBe(true); expect(cookie.httpOnly).toBe(true); expect(cookie.sameSite).toBe('Strict'); expect(cookie.path).toBe('/'); expect(cookie.expires).toBeGreaterThan(Date.now()/1000 + 29*86400)
    expect(await page.evaluate(()=>document.cookie)).not.toContain('__Host-pib_session')
    expect(await page.evaluate(()=>JSON.stringify({...localStorage,...sessionStorage}))).not.toContain('sj_sess_')
  })
  await check('reload restores session through actual cookie bridge',async()=>{ await page.reload(); await expect(page.getByRole('button',{name:'Sign out',exact:true})).toBeVisible() })
  await check('browser process close and persistent-profile reopen restores saved deep link',async()=>{ await context.close(); context=await launch(); page=context.pages()[0]; await page.goto(base+deep); await expect(page.getByRole('heading',{name:'Synthetic private request',exact:true})).toBeVisible() })
  await check('second tab restores same profile and sign-out clears both',async()=>{
    const second=await context.newPage(); await second.goto(base+deep); await expect(second.getByRole('heading',{name:'Synthetic private request',exact:true})).toBeVisible()
    await page.getByRole('button',{name:'Sign out',exact:true}).click()
    await expect(second.getByRole('heading',{name:'Synthetic private request',exact:true})).toHaveCount(0)
    await expect.poll(async()=> (await context.cookies()).some(c=>c.name==='__Host-pib_session')).toBe(false)
    await second.close()
  })
  await check('missing or hostile Origin POST rejected over HTTPS',async()=>{
    for(const headers of [{}, {Origin:'https://hostile.invalid'}]) { const response=await context.request.post(base+'/browser/auth/otp/verify',{headers:{'Content-Type':'application/json',...headers},data:{emailId:'synthetic@example.test',otp:'123456'}}); expect(response.status()).toBe(403) }
  })
  await check('revoked authority rejected on next protected request',async()=>{ await login(page); await page.goto(base+'/__control/revoke'); const response=await context.request.get(base+'/browser/api/v1/tracking'); expect(response.status()).toBe(401); await page.goto(base+deep); await expect(page.getByRole('heading',{name:'Synthetic private request',exact:true})).toHaveCount(0) })
  await check('disabled authority rejected on next protected request',async()=>{ await login(page); await page.goto(base+'/__control/disable'); expect((await context.request.get(base+'/browser/api/v1/tracking')).status()).toBe(401); await page.goto(base+deep); await expect(page.getByRole('heading',{name:'Synthetic private request',exact:true})).toHaveCount(0) })
  await check('failed logout retains cookie and reload blocks restore until retry',async()=>{
    await login(page); await context.request.get(base+'/__control/logout-fail'); await page.getByRole('button',{name:'Sign out',exact:true}).click(); await expect(page.getByRole('button',{name:'Retry sign-out',exact:true})).toBeVisible(); expect((await context.cookies()).some(c=>c.name==='__Host-pib_session')).toBe(true)
    await page.reload(); await expect(page.getByRole('button',{name:'Retry sign-out',exact:true})).toBeVisible(); await context.request.get(base+'/__control/logout-recover'); await page.getByRole('button',{name:'Retry sign-out',exact:true}).click(); await expect(page.getByRole('button',{name:'Retry sign-out',exact:true})).toHaveCount(0); expect((await context.cookies()).some(c=>c.name==='__Host-pib_session')).toBe(false)
  })
  const evidence = new URL('../../pib-app/test-results/', import.meta.url)
  await mkdir(evidence, { recursive: true })
  await writeFile(new URL('browser-session-https.json', evidence),JSON.stringify({passed:results.length,checks:results,boundary:'Real local HTTPS and Chromium persistent profile; synthetic authority/product fixture, self-signed certificate accepted in test context. Not DEV acceptance.'},null,2)+'\n')
} finally { if(context) await context.close(); await rm(profile,{recursive:true,force:true}) }
