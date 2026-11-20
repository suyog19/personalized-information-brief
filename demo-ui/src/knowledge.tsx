import { createContext, useContext, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError } from './api'
import { useAuth, useLoad } from './hooks'
import type { KnowledgeChange, KnowledgeCorrection } from './types'

type Command = { change: KnowledgeChange; generation: number; key: string }
type Submission = 'accepted' | 'rejected' | 'uncertain'

function useKnowledgeState(visible: boolean) {
  const { api, expire } = useAuth()
  const load = useLoad(visible ? signal => api.knowledge(signal) : null, [visible])
  const value = load.data
  const controls = value?.status !== 'UNAVAILABLE' ? value?.controls : undefined
  const view = visible && value && (value.status === 'AVAILABLE' || value.status === 'EMPTY') &&
    typeof controls?.learning_enabled === 'boolean' && typeof controls.personalization_enabled === 'boolean' &&
    Number.isSafeInteger(controls.revision) && Number.isSafeInteger(value.generation) && Array.isArray(value.narratives) ? value : null
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [uncertain, setUncertain] = useState<Command | null>(null)
  const [pending, setPending] = useState<KnowledgeCorrection | null>(null)
  const [pollFailed, setPollFailed] = useState(false)
  const [pollAttempt, setPollAttempt] = useState(0)
  const write = useRef<AbortController | null>(null)
  useEffect(() => () => write.current?.abort(), [])

  useEffect(() => {
    if (!pending) return
    const { id } = pending
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout> | undefined
    async function poll() {
      try {
        const result = await api.correction(id, controller.signal)
        if (controller.signal.aborted) return
        if (!['COMPLETED', 'FAILED', 'CANCELLED'].includes(result.status)) {
          timer = setTimeout(poll, 1000)
          return
        }
        setPending(null)
        load.reload()
        if (result.status === 'COMPLETED' && result.outcome === 'COMMITTED') {
          setNotice('Your information was reviewed and saved.')
        } else if (result.status === 'COMPLETED' && result.outcome === 'NO_CHANGE') {
          setNotice('Review complete. No knowledge change was needed.')
        } else if (result.outcome === 'STALE') {
          setError('Your knowledge changed during review. Review the refreshed list before trying again.')
        } else {
          setError('The review did not confirm a saved change. Check your current knowledge before submitting again.')
        }
      } catch (cause) {
        if (controller.signal.aborted) return
        if (cause instanceof ApiError && cause.status === 401) expire()
        else setPollFailed(true)
      }
    }
    void poll()
    return () => { controller.abort(); clearTimeout(timer) }
  }, [api, expire, pending, pollAttempt])

  async function submit(command: Command): Promise<Submission> {
    if (write.current) return 'rejected'
    const controller = new AbortController()
    write.current = controller
    setSaving(true); setError(''); setNotice('')
    try {
      const result = await api.changeKnowledge(command.change, command.generation, command.key, controller.signal)
      if (controller.signal.aborted) return 'rejected'
      setUncertain(null)
      if ('id' in result) {
        setPollFailed(false)
        setPending(result)
      } else if ('knowledge' in result) {
        setNotice('Removed from active knowledge. Source records, execution copies and backups may still be retained pending cleanup.')
      } else {
        setNotice('Personalization settings saved.')
      }
      load.reload()
      return 'accepted'
    } catch (cause) {
      if (controller.signal.aborted) return 'rejected'
      if (cause instanceof ApiError) {
        if (cause.status === 401) { expire(); return 'rejected' }
        if (cause.status === 409) {
          setUncertain(null)
          setError('Your knowledge or settings changed. Review the refreshed state before trying again.')
          load.reload()
          return 'rejected'
        }
        if (cause.status < 500 || cause.code === 'PROVIDER_CONFIGURATION_REQUIRED') {
          setUncertain(null)
          if (cause.status === 422) setError('Privacy review declined this information. No knowledge was saved.')
          else if (cause.code === 'PROVIDER_CONFIGURATION_REQUIRED') setError('Knowledge review is unavailable. Configure an enabled model and provider credential in Administration.')
          else setError('PIB declined this change. Check your access and the information you entered.')
          return 'rejected'
        }
      }
      setUncertain(command)
      setError('PIB could not confirm this change. Retry the same operation to check its result.')
      load.reload()
      return 'uncertain'
    } finally {
      if (!controller.signal.aborted) { write.current = null; setSaving(false) }
    }
  }

  function change(fields: KnowledgeChange) {
    if (!view || load.loading || uncertain || (pending && fields.kind === 'corrections')) {
      return Promise.resolve<Submission>('rejected')
    }
    return submit({ change: fields, generation: view.generation, key: crypto.randomUUID() })
  }

  return {
    view, loading: load.loading, loadError: load.error, refresh: load.reload,
    saving, error, notice, pending: !!pending, pollFailed, uncertain: !!uncertain,
    retryWrite: () => { if (uncertain) void submit(uncertain) },
    retryPoll: () => { setPollFailed(false); setPollAttempt(n => n + 1) },
    change,
  }
}

const KnowledgeContext = createContext<ReturnType<typeof useKnowledgeState> | null>(null)

export function KnowledgeProvider({ visible, children }: { visible: boolean; children: ReactNode }) {
  const state = useKnowledgeState(visible)
  return <KnowledgeContext.Provider value={state}>{children}</KnowledgeContext.Provider>
}

export function useKnowledge() {
  const state = useContext(KnowledgeContext)
  if (!state) throw new Error('Knowledge view rendered without a session')
  return state
}
