// Fixed synthetic page only: no application, credentials or network request.
// Playwright retains its native host-dependency validation; never bypass it.
const assert = require('node:assert/strict')
const { chromium } = require('../pib-app/node_modules/playwright')
const installed = require('../pib-app/node_modules/playwright/package.json').version
const locked = require('../pib-app/package-lock.json').packages['node_modules/playwright'].version

async function main() {
  assert.equal(installed, locked, 'Playwright must match the committed npm lock')
  assert.ok(!process.env.PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS,
    'Native browser dependency validation must remain enabled')
  const browser = await chromium.launch({ timeout: 15000 })
  try {
    const page = await browser.newPage()
    page.setDefaultTimeout(5000)
    await page.setContent('<!doctype html><html lang="en"><button>Sign in</button></html>')
    assert.ok(await page.getByRole('button', { name: 'Sign in', exact: true }).isVisible())
    const png = await page.screenshot({ timeout: 5000 })
    assert.deepEqual(png.subarray(0, 8), Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))
    console.log(JSON.stringify({ stage: 'chromium-smoke', status: 'passed',
      playwright: installed, chromium: browser.version() }))
  } finally {
    await browser.close()
  }
}

main().catch(error => {
  // Only fixed-page launch/render diagnostics, never application payloads.
  console.error('CHROMIUM_SMOKE_FAILED', error)
  process.exitCode = 1
})
