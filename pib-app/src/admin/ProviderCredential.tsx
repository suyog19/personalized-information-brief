export type CredentialStatus = {
  status: 'configured' | 'not_configured' | 'unavailable'
  revision?: string
  changed_at?: string | null
}
export type CredentialDraft = { action: 'put' | 'delete'; value: string; revision: string }

export function ProviderCredential({ provider, status, draft, disabled, onChange }: {
  provider: string; status: CredentialStatus; draft?: CredentialDraft; disabled: boolean
  onChange: (value?: CredentialDraft) => void
}) {
  const configured = status.status === 'configured'
  return <div>
    <span>{configured ? 'Credential configured' : status.status === 'not_configured'
      ? 'Credential not configured' : 'Credential unavailable'}</span>
    {status.changed_at && <small> Changed {new Date(status.changed_at).toLocaleString()}</small>}
    {draft ? <>
      <p>{draft.action === 'delete' ? 'Removal pending' : configured ? 'Replacement pending' : 'Addition pending'}</p>
      {draft.action === 'put' && <input type="password" aria-label={`${provider} new credential`}
        autoComplete="off" spellCheck={false} maxLength={4096} required placeholder={`Paste ${provider} API key…`} value={draft.value}
        disabled={disabled} onChange={event => onChange({ ...draft, value: event.target.value.replace(/\s+/g, '') })} />}
      <button type="button" className="quiet" disabled={disabled}
        onClick={() => onChange()}>Cancel credential edit</button>
    </> : status.revision && <>
      <button type="button" className="quiet" disabled={disabled}
        onClick={() => onChange({ action: 'put', value: '', revision: status.revision! })}>
        {configured ? 'Replace credential' : 'Add credential'}</button>
      {configured && <button type="button" className="quiet" disabled={disabled}
        onClick={() => onChange({ action: 'delete', value: '', revision: status.revision! })}>Remove credential</button>}
    </>}
  </div>
}
