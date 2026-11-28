import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, call, readSession } from './api'
import { browserSession } from './config'
import type { Session } from './types'

// Keep the existing storage keys and cross-tab protocol for already-open Platform DEV tabs.
const logoutKey = 'pib-consumer-logout-pending-v1'
const channelName = 'pib-consumer-session-v1'
const sessionLock = 'pib-consumer-session-mutation-v1'

function logoutPending() {
  try { return localStorage.getItem(logoutKey) === '1' } catch { return false }
}

function browserReady() {
  try {
    if (!navigator.locks) return false
    const key = 'pib-consumer-session-storage-probe'
    localStorage.setItem(key, '1')
    const available = localStorage.getItem(key) === '1'
    localStorage.removeItem(key)
    return available
  } catch { return false }
}

export function useBrowserSession(session: Session | null, install: (session: Session | null) => void) {
  const [loading, setLoading] = useState(browserSession)
  const [blocked, setBlocked] = useState(browserSession && logoutPending())
  const [error, setError] = useState('')
  const channel = useRef<BroadcastChannel | null>(null)
  const generation = useRef(0)
  const latest = useRef(session)
  latest.current = session

  const restore = useCallback(async (signal?: AbortSignal) => {
    const id = ++generation.current
    if (!browserReady()) {
      install(null)
      setError('This browser needs Web Locks over HTTPS and site storage to sign in safely.')
      setLoading(false)
      return
    }
    if (logoutPending()) {
      install(null)
      setBlocked(true)
      setLoading(false)
      return
    }
    // Clear the owner-scoped tree before revalidation, invalidating pending UI writes.
    install(null)
    setLoading(true)
    setError('')
    try {
      const next = await readSession('', signal)
      if (!signal?.aborted && id === generation.current && !logoutPending()) install(next)
    } catch (cause) {
      if (!signal?.aborted && id === generation.current && !(cause instanceof ApiError && cause.status === 401))
        setError('Your sign-in could not be confirmed. Please try again.')
    } finally {
      if (!signal?.aborted && id === generation.current) setLoading(false)
    }
  }, [install])

  useEffect(() => {
    if (!browserSession) return
    const controller = new AbortController()
    const invalidate = (pending: boolean) => {
      generation.current++
      install(null)
      setBlocked(pending)
      setLoading(false)
    }
    const storage = (event: StorageEvent) => {
      if (event.key === logoutKey) invalidate(event.newValue === '1')
    }
    const revalidate = () => {
      if (document.visibilityState === 'visible' && latest.current) void restore(controller.signal)
    }
    if (typeof BroadcastChannel !== 'undefined') {
      channel.current = new BroadcastChannel(channelName)
      channel.current.onmessage = event => {
        if (event.data === 'logout-pending') invalidate(true)
        else if (event.data === 'signed-out') invalidate(false)
        else if (event.data === 'signed-in') void restore(controller.signal)
      }
    }
    addEventListener('storage', storage)
    addEventListener('focus', revalidate)
    addEventListener('pageshow', revalidate)
    document.addEventListener('visibilitychange', revalidate)
    void restore(controller.signal)
    return () => {
      controller.abort()
      channel.current?.close()
      channel.current = null
      removeEventListener('storage', storage)
      removeEventListener('focus', revalidate)
      removeEventListener('pageshow', revalidate)
      document.removeEventListener('visibilitychange', revalidate)
    }
  }, [install, restore])

  useEffect(() => {
    if (!browserSession || !session?.expiresAt) return
    const expiresAt = Date.parse(session.expiresAt)
    let timer: ReturnType<typeof setTimeout>
    const check = () => {
      const remaining = expiresAt - Date.now()
      if (!Number.isFinite(remaining) || remaining <= 0) {
        generation.current++
        install(null)
        setError('Your sign-in has expired. Please sign in again.')
      } else timer = setTimeout(check, Math.min(remaining, 2147483647))
    }
    check()
    return () => clearTimeout(timer)
  }, [session, install])

  async function verify(emailId: string, otp: string, verified: boolean, onVerified: () => void) {
    if (!browserReady() || logoutPending()) throw new ApiError(403)
    await navigator.locks.request(sessionLock, async () => {
      const id = ++generation.current
      if (logoutPending()) throw new ApiError(403)
      if (!verified) {
        await call('/auth/otp/verify', undefined, { body: { emailId, otp } })
        onVerified()
      }
      const next = await readSession('')
      if (id !== generation.current || logoutPending()) return
      setError('')
      install(next)
      channel.current?.postMessage('signed-in')
    })
  }

  async function logout() {
    generation.current++
    install(null)
    setBlocked(true)
    setLoading(false)
    setError('')
    try {
      localStorage.setItem(logoutKey, '1')
      channel.current?.postMessage('logout-pending')
      await navigator.locks.request(sessionLock, async () => {
        const result = await call<{ status: string }>('/auth/logout', undefined, { body: {} })
        if (result?.status !== 'logged_out') throw new Error('Logout not confirmed')
        localStorage.removeItem(logoutKey)
        setBlocked(false)
        channel.current?.postMessage('signed-out')
      })
    } catch {
      setError('Sign-out could not be confirmed. Retry sign-out before using this browser session.')
    }
  }

  return { loading, blocked, error, logout, verify }
}
