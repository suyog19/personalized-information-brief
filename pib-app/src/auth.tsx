import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError, call, readSession } from './api'
import { academicDemo, browserSession, cloudDemo, localAuth } from './config'
import type { Session } from './types'
import { ErrorBox } from './components/ui'

type Props = {
  onSession: (session: Session) => void; notice: string
  verifyBrowser: (emailId: string, otp: string, verified: boolean, onVerified: () => void) => Promise<void>
}

export function Login({ onSession, notice, verifyBrowser }: Props) {
  const [email, setEmail] = useState('')
  const [otp, setOtp] = useState('')
  const [requested, setRequested] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const verifiedToken = useRef('')
  const verifiedCookie = useRef(false)
  const pending = useRef(false)
  const emailDemo = localAuth && academicDemo

  function resetCode() {
    verifiedToken.current = ''
    verifiedCookie.current = false
    setRequested(false)
    setOtp('')
    setError('')
  }

  async function submit(persona?: 'admin' | 'user') {
    if (pending.current) return
    pending.current = true
    setBusy(true)
    setError('')
    try {
      if (localAuth) {
        const value = await call<{ accessToken: string }>('/auth/local/login', undefined, {
          body: persona ? { persona } : { emailId: email },
        })
        onSession(await readSession(value.accessToken))
      } else if (!requested) {
        await call('/auth/otp/request', undefined, { body: { emailId: email } })
        setRequested(true)
      } else if (browserSession) {
        await verifyBrowser(email, otp, verifiedCookie.current, () => { verifiedCookie.current = true })
      } else {
        if (!verifiedToken.current) {
          const value = await call<{ accessToken: string }>('/auth/otp/verify', undefined, { body: { emailId: email, otp } })
          verifiedToken.current = value.accessToken
        }
        onSession(await readSession(verifiedToken.current))
      }
    } catch (cause) {
      const status = cause instanceof ApiError ? cause.status : undefined
      if (requested && (status === 401 || status === 403)) resetCode()
      setError(localAuth ? (cloudDemo
        ? 'Sign-in is unavailable. Open the Academic Demo at its HTTPS address and try again.'
        : 'Sign-in is unavailable. Check that the local demo is running on the expected loopback address.')
        : status === 429 ? 'Please wait before requesting another code.'
        : 'Sign-in could not be completed. Check your account or code and try again.')
    } finally {
      pending.current = false
      setBusy(false)
    }
  }

  function send(event: FormEvent) {
    event.preventDefault()
    void submit()
  }

  return <section className="narrow">
    <h1 tabIndex={-1}>{emailDemo ? 'Academic demo sign in' : localAuth ? 'Local development sign in'
      : requested ? 'Check your email' : 'Sign in'}</h1>
    {emailDemo ? <p>{cloudDemo ? 'Enter an email address. The Academic Demo does not verify email ownership.'
      : 'Enter any email address. The local Academic Demo does not verify it, and the backend limits this sign-in to localhost.'}</p>
      : !localAuth && <p>Use your authorized Platform DEV IAM account.</p>}
    {notice && <p role="status">{notice}</p>}
    {localAuth && !emailDemo ? <>
      <p>Select a simulated persona. No email or OTP is used.</p>
      <button type="button" disabled={busy} onClick={() => void submit('admin')}>Local Admin</button>{' '}
      <button type="button" disabled={busy} onClick={() => void submit('user')}>Local User</button>
    </> : <form onSubmit={send}>
      <label htmlFor="email">Email</label>
      <input id="email" type="email" autoComplete="email" value={email} required disabled={busy || requested}
        onChange={event => setEmail(event.target.value)} />
      {requested && <>
        <p>If your account can sign in, a code will be sent.</p>
        <label htmlFor="otp">Email code</label>
        <input id="otp" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6}
          required disabled={busy} value={otp} onChange={event => setOtp(event.target.value)} />
      </>}
      <p><button disabled={busy}>{busy ? (emailDemo ? 'Signing in…' : 'Please wait…')
        : emailDemo ? 'Sign in' : requested ? 'Verify code' : 'Send code'}</button></p>
    </form>}
    {requested && <button className="quiet" disabled={busy} onClick={resetCode}>Use another email or request a new code</button>}
    {error && <ErrorBox message={error} />}
    {browserSession ? <p className="note">This browser stays signed in for up to 30 days unless you sign out or access is revoked.</p>
      : <p className="note">Your session lives only in this tab’s memory. Refreshing signs you out, and nothing is stored in the browser.</p>}
  </section>
}
