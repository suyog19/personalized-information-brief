export type Verdict = { ok: boolean; checked: number; failures: string[]; skipped: string[] }
export function evaluate(report: unknown): Verdict
export function summarize(verdict: Verdict): string
