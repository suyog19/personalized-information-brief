// Deterministic static-artifact and public ingress boundary witness. Run npm ci in pib-app first.
import { createHash } from 'node:crypto'
import { readdir, readFile } from 'node:fs/promises'
import { resolve, relative, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
function build(script) {
  // Shell-free on Unix; npm.cmd needs Windows' command interpreter.
  if (process.platform === 'win32')
    execFileSync('cmd.exe', ['/d', '/s', '/c', `npm run ${script}`], {
      cwd: resolve(root, 'pib-app'),
      stdio: 'inherit'
    })
  else
    execFileSync('npm', ['run', script], {
      cwd: resolve(root, 'pib-app'),
      stdio: 'inherit'
    })
}
async function snapshot(directory) {
  const files = await readdir(directory, {
    recursive: true,
    withFileTypes: true
  })
  const output = {}
  for (const file of files.filter((f) => f.isFile())) {
    const path = resolve(file.parentPath, file.name)
    output[relative(directory, path).replaceAll('\\', '/')] = createHash(
      'sha256'
    )
      .update(await readFile(path))
      .digest('hex')
  }
  return output
}
const browser = resolve(root, 'pib-app/dist-browser')
const platform = resolve(root, 'pib-app/dist')

build('build:browser')
const browserBefore = await snapshot(browser)
build('build')
const platformBefore = await snapshot(platform)
assert.deepEqual(await snapshot(browser), browserBefore, 'Platform build changed public browser artifacts')
build('build:browser')
assert.deepEqual(await snapshot(platform), platformBefore, 'Browser build changed Platform artifacts')
assert.deepEqual(await snapshot(browser), browserBefore, 'Browser build is not reproducible in this workspace')

const browserAssets = Object.keys(browserBefore).filter(name => name.endsWith('.js'))
const publicBundle = (await Promise.all(browserAssets.map(name => readFile(resolve(browser, name), 'utf8')))).join('\n')
assert.ok(publicBundle.includes('/browser'), 'Public build must use the browser session bridge')
for (const content of ['/llm-traces/artifacts/', 'LLM Call Inspector', 'Provider administration is unavailable for this account']) {
  assert.ok(!publicBundle.includes(content), 'Public build includes operator inspection code: ' + content)
}
console.log(JSON.stringify({
  result: 'PASS',
  witness: 'Independent Platform and public browser ingress builds from the unified application',
  platform: platformBefore,
  browser: browserBefore,
}, null, 2))
