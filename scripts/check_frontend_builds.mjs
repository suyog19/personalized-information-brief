// Deterministic artifact/skew witness. Requires each app's own npm ci first.
import { createHash } from 'node:crypto'
import { readdir, readFile } from 'node:fs/promises'
import { resolve, relative, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { execFileSync } from 'node:child_process'
import assert from 'node:assert/strict'
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
function build(app, script) {
  // Shell-free on Unix; npm.cmd needs Windows' command interpreter.
  if (process.platform === 'win32')
    execFileSync('cmd.exe', ['/d', '/s', '/c', `npm run ${script}`], {
      cwd: resolve(root, app),
      stdio: 'inherit'
    })
  else
    execFileSync('npm', ['run', script], {
      cwd: resolve(root, app),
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
const consumer = resolve(root, 'consumer/dist'),
  admin = resolve(root, 'web/dist-admin')
build('consumer', 'build')
const before = await snapshot(consumer)
build('web', 'build:admin')
assert.deepEqual(
  await snapshot(consumer),
  before,
  'Admin build changed consumer artifacts'
)
const adminBefore = await snapshot(admin)
build('consumer', 'build')
assert.deepEqual(
  await snapshot(admin),
  adminBefore,
  'Consumer build changed admin artifacts'
)
assert.deepEqual(
  await snapshot(consumer),
  before,
  'Consumer build is not reproducible in this workspace'
)
console.log(
  JSON.stringify(
    {
      result: 'PASS',
      witness: 'Rebuild one frontend while retaining the other frozen artifact',
      consumer: before,
      admin: adminBefore
    },
    null,
    2
  )
)
