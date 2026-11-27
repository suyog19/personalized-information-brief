// Emit only counts and duration. Never serialize Playwright errors or payloads.
module.exports = class SafeReporter {
  constructor() { this.counts = { passed: 0, failed: 0, skipped: 0 } }
  onTestEnd(test, result) {
    const key = result.status === 'passed' ? 'passed' : result.status === 'skipped' ? 'skipped' : 'failed'
    this.counts[key]++
  }
  onEnd(result) {
    process.stdout.write(JSON.stringify({ status: result.status, duration_ms: result.duration, ...this.counts }))
  }
}
