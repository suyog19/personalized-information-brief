import { expect, type Page } from '@playwright/test'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'

export const independentAdmin = process.env.PIB_TEST_WEB_ARTIFACT === 'admin'

// Absolute fixture URLs bypass Playwright's baseURL. Verify the actual document
// matches the selected build so a legacy fixture cannot pass the admin suite.
export async function openBuiltFixture(page: Page, url: string) {
  const response = await page.goto(url)
  expect(response?.status()).toBe(200)
  const expected = await readFile(resolve(independentAdmin ? 'dist-admin/index.html' : 'dist/index.html'), 'utf8')
  expect(await response!.text()).toBe(expected)
  await expect(page).toHaveTitle(independentAdmin ? 'PIB Administration' : 'Things I follow')
  if (independentAdmin) await expect(page.locator('.admin-shell')).toBeVisible()
}

export async function openAdministration(page: Page) {
  if (independentAdmin) {
    await expect(page.getByRole('navigation', { name: 'Administration', exact: true })).toBeVisible()
  } else {
    await page.getByRole('button', { name: 'Administration', exact: true }).click()
  }
}
