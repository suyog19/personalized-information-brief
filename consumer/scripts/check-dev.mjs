// Nonintercepted, unauthenticated DEV ingress witness. No tokens or response bodies.
const frontend = process.env.PIB_CONSUMER_URL || 'http://127.0.0.1:5174'
const backend = process.env.PIB_API_TARGET || 'http://127.0.0.1:8123'
const tracking = '/api/v1/tracking/trk_00000000000000000000000000000000'
const results = []
for (const [origin, path, expected] of [
  [backend, '/healthz', 200],
  [backend, '/api/v1/tracking', 401],
  [frontend, '/', 200],
  [frontend, '/me', 401],
  [frontend, '/api/v1/tracking', 401],
  [frontend, `${tracking}/research`, 401],
  [frontend, `${tracking}/briefs`, 401]
]) {
  try {
    const response = await fetch(new URL(path, origin), {
      cache: 'no-store',
      redirect: 'error',
      signal: AbortSignal.timeout(15000)
    })
    results.push({
      origin,
      path,
      status: response.status,
      expected,
      result: response.status === expected ? 'PASS' : 'FAIL',
      cache_control: response.headers.get('cache-control')
    })
    await response.body?.cancel()
  } catch {
    results.push({ origin, path, expected, result: 'UNREACHABLE' })
  }
}
console.log(
  JSON.stringify(
    {
      observed_at: new Date().toISOString(),
      kind: 'LIVE_HTTP_NO_INTERCEPTION_NO_CREDENTIALS',
      results,
      authenticated_browser_acceptance: 'NOT_ESTABLISHED_BY_THIS_SCRIPT'
    },
    null,
    2
  )
)
if (results.some((result) => result.result !== 'PASS')) process.exitCode = 1
