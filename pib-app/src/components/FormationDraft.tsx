import type { Tracking } from './product-api'

export function retainedText(value: Tracking | null): string {
  const recovery = value?.recovery?.version === 'formation-recovery-v0.1' ? value.recovery : null
  const draft = recovery?.draft
  return draft?.kind === 'user_input' && draft.run_id === recovery?.run_id && draft.revision === recovery?.revision ? draft.text : ''
}

export function FormationDraft({ value }: { value: Tracking }) {
  const recovery = value.recovery?.version === 'formation-recovery-v0.1' ? value.recovery : null
  const draft = recovery?.draft
  const eligible = draft?.kind === 'user_input' && draft.run_id === recovery?.run_id && draft.revision === recovery?.revision
  return <aside aria-label="Request progress" aria-live="polite">
    {value.message && <p>{value.message}</p>}
    {eligible ? <><h2>Your retained request</h2><p>Draft input, not yet saved as an understood request.</p><blockquote style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{draft.text}</blockquote></> : <p>A draft understanding is not available.</p>}
    {recovery?.diagnostic_ref && <p>Reference: {recovery.diagnostic_ref}</p>}
  </aside>
}
export function canRecover(value: Tracking | null, action: string) {
  return value?.recovery?.version === 'formation-recovery-v0.1' && Array.isArray(value.recovery.actions) && value.recovery.actions.includes(action)
}
