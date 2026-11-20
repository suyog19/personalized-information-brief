// Pass/fail verdict for acceptance/live-run-analysis.mjs, kept separate so it can be self-tested without a demo.
//
// Rules (a printed boolean alone is not a result):
//  - REQUIRED: the account has Workbench access, and at least one retained run was examined. Otherwise this check
//    did not test Run analysis at all, which is a failure, not a pass.
//  - Every APPLICABLE comparison boolean must be true; any nonzero `*Mismatches` count fails.
//  - Page errors and write requests fail.
//  - A request without a run is an expected skip. A string where a boolean could be (for example "no evaluation
//    recorded") is a not-applicable skip and is listed, not counted.
const REQUEST_SKIP = new Set(['n', 'id', 'hasRun'])
const REQUIRED_SECTIONS = ['outcome', 'stages', 'keySteps', 'allEvents', 'replay']

export function evaluate(report) {
  const failures = []; const skipped = []; let checked = 0
  const fail = message => failures.push(message)
  if (report?.workbenchCapability !== true) fail('Workbench access is required for this check; the account has none, so Run analysis was NOT tested')
  const requests = Array.isArray(report?.requests) ? report.requests : []
  const withRun = requests.filter(r => r.hasRun)
  if (withRun.length < 1) fail('at least one retained run is required; none was examined')
  const walk = (value, path) => {
    if (typeof value === 'boolean') { checked++; if (!value) fail(`${path} is false`) }
    else if (typeof value === 'number' && /Mismatches$/.test(path)) { checked++; if (value !== 0) fail(`${path} = ${value} (expected 0)`) }
    else if (typeof value === 'string') skipped.push(`${path} (not applicable: ${value.slice(0, 60)})`)
    else if (value && typeof value === 'object') for (const [k, v] of Object.entries(value)) walk(v, `${path}.${k}`)
  }
  for (const request of requests) {
    const label = `request ${request.n}`
    if (!request.hasRun) { skipped.push(`${label} (no retained run: expected skip)`); continue }
    for (const section of REQUIRED_SECTIONS) if (!request[section] || typeof request[section] !== 'object') fail(`${label}: section "${section}" is missing, so it was not checked`)
    for (const [k, v] of Object.entries(request)) if (!REQUEST_SKIP.has(k)) walk(v, `${label}.${k}`)
  }
  if (withRun.length) {
    if (!report.reducedMotion || typeof report.reducedMotion !== 'object') fail('the reduced-motion check did not run')
    else walk(report.reducedMotion, 'reducedMotion')
  }
  if ((report?.pageErrors ?? []).length) fail(`page errors: ${report.pageErrors.join('; ')}`)
  if ((report?.writesIssued ?? []).length) fail(`write requests were issued: ${report.writesIssued.join(', ')}`)
  return { ok: failures.length === 0, checked, failures, skipped }
}

export function summarize(verdict) {
  const lines = [verdict.ok ? `PASS: ${verdict.checked} applicable checks, 0 failures` : `FAIL: ${verdict.failures.length} failure(s) in ${verdict.checked} applicable checks`]
  for (const f of verdict.failures) lines.push(`  FAILED: ${f}`)
  if (verdict.skipped.length) lines.push(`  skipped ${verdict.skipped.length} not-applicable item(s)`)
  return lines.join('\n')
}

// CLI self-test hook: `node acceptance/lib/verdict.mjs < report.json` prints the verdict and exits 0 or 1.
import { pathToFileURL } from 'node:url'
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  let input = ''; process.stdin.setEncoding('utf8')
  for await (const chunk of process.stdin) input += chunk
  const verdict = evaluate(JSON.parse(input)); console.log(summarize(verdict)); process.exitCode = verdict.ok ? 0 : 1
}
