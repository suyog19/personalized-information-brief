import { useEffect, useRef, useState } from 'react'
import { ApiError, request } from './api'
import { active, researchPath } from './research-api'
import type { ResearchAvailability } from './research-api'

export function Research({
  id,
  token,
  etag,
  onDenied,
  refreshItem
}: {
  id: string
  token: string
  etag?: string
  onDenied: (cause: ApiError) => void
  refreshItem: () => void
}) {
  const [value, setValue] = useState<ResearchAvailability | null>(null)
  const [error, setError] = useState(''),
    [busy, setBusy] = useState(false),
    [revision, setRevision] = useState(0)
  const locked = useRef(false),
    command = useRef<AbortController | null>(null)
  const denied = useRef(onDenied)
  denied.current = onDenied
  useEffect(() => () => command.current?.abort(), [])
  function failure(cause: unknown) {
    setValue(null)
    if (cause instanceof ApiError && [401, 403].includes(cause.status))
      denied.current(cause)
    else
      setError(
        cause instanceof ApiError && cause.status === 409
          ? 'This request has changed. Refresh the saved request before researching.'
          : cause instanceof ApiError && cause.status === 404
            ? 'This research is no longer accessible.'
            : cause instanceof ApiError && cause.status === 429
              ? 'Please wait, then refresh research to check the retained run.'
              : 'Research is unavailable. The last action may have reached PIB. Refresh to check the retained run before deciding what to do next.'
      )
  }
  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    setValue(null)
    setError('')
    async function read() {
      try {
        const next = await request<ResearchAvailability>(
          researchPath(id),
          token,
          undefined,
          controller.signal
        )
        if (controller.signal.aborted) return
        setValue(next)
        timer = setTimeout(read, active(next.run) ? 5000 : 15000)
      } catch (cause) {
        if (!controller.signal.aborted) failure(cause)
      }
    }
    void read()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [id, token, etag, revision])
  async function act(action: 'start' | 'rerun' | 'cancel') {
    if (
      locked.current ||
      !value ||
      (action !== 'cancel' && (!value.available || !etag))
    )
      return
    const run = value.run
    if (action === 'cancel' && !active(run)) return
    if (
      action === 'rerun' &&
      !(
        run?.rerun_eligible &&
        !run.scheduled &&
        ['COMPLETED', 'FAILED'].includes(run.status)
      )
    )
      return
    locked.current = true
    setBusy(true)
    setError('')
    const controller = new AbortController()
    command.current = controller
    try {
      await request(
        action === 'cancel'
          ? `${researchPath(id)}/${run!.run_id}/cancel`
          : researchPath(id),
        token,
        action === 'rerun' ? { rerun_of: run!.run_id } : {},
        controller.signal,
        action === 'cancel' ? undefined : { etag }
      )
      if (!controller.signal.aborted) setRevision((n) => n + 1)
    } catch (cause) {
      if (!controller.signal.aborted) failure(cause)
    } finally {
      if (!controller.signal.aborted) {
        locked.current = false
        setBusy(false)
      }
    }
  }
  const run = value?.run
  const canStart =
    value?.available &&
    (!run ||
      (run.scheduled &&
        ['COMPLETED', 'FAILED', 'CANCELLED', 'REVOKED'].includes(run.status)))
  return (
    <section aria-labelledby="research-heading" aria-busy={busy}>
      <h2 id="research-heading">Research</h2>
      {error ? (
        <>
          <p role="alert">{error}</p>
          <button disabled={busy} onClick={() => setRevision((n) => n + 1)}>
            Refresh research
          </button>
          <button disabled={busy} onClick={refreshItem}>
            Refresh saved request
          </button>
        </>
      ) : !value ? (
        <p role="status">Checking research availability…</p>
      ) : (
        <>
          {!run && <p>Not researched yet.</p>}
          {run && (
            <>
              <p role="status">
                {run.waiting_for_authority
                  ? 'Research is waiting for authorization; progress is retained.'
                  : {
                      QUEUED: 'Research queued',
                      RUNNING: 'Research in progress',
                      COMPLETED: 'Research completed',
                      FAILED: 'Research failed',
                      CANCELLED: 'Research cancelled',
                      SUPERSEDED:
                        'Research belongs to an earlier request version',
                      REVOKED: 'Research access has been revoked'
                    }[run.status]}
              </p>
              {run.status === 'COMPLETED' && run.outcome && (
                <p>
                  {run.outcome.assessment === 'SUFFICIENT'
                    ? 'Research found a supported result.'
                    : run.outcome.assessment === 'PARTIAL'
                      ? 'Partial result: some questions remain.'
                      : 'Inconclusive result: a conclusion could not be reached.'}
                </p>
              )}
              {run.publication.disposition === 'WITHHELD' && (
                <p>Publication withheld. {run.publication.reason}</p>
              )}
              {run.final_brief_status === 'WITHHELD' && (
                <p>A final brief could not be published faithfully.</p>
              )}
              {run.final_brief_status === 'NOT_COMPOSED' && (
                <p>A final brief was not composed.</p>
              )}
              {run.final_brief_status === 'PUBLISHED' && (
                <p>
                  A final brief was published. Open an available brief below to
                  check current access.
                </p>
              )}
              {run.status === 'COMPLETED' && !run.final_brief_status && (
                <p>
                  No final brief publication is confirmed here. Check the
                  available published briefs below.
                </p>
              )}
              {!!run.outcome?.unmet_requirements.length && (
                <>
                  <h3>Questions still unanswered</h3>
                  <ul>
                    {run.outcome.unmet_requirements.map((text, i) => (
                      <li key={i}>{text}</li>
                    ))}
                  </ul>
                </>
              )}
              {!!run.outcome?.limitations.length && (
                <>
                  <h3>Research limitations</h3>
                  <ul>
                    {run.outcome.limitations.map((text, i) => (
                      <li key={i}>{text}</li>
                    ))}
                  </ul>
                </>
              )}
            </>
          )}
          {!value.available && (
            <p>
              Starting research is unavailable under the current permission,
              source-access or budget controls. Retained briefs may still be
              readable.
            </p>
          )}
          {canStart && (
            <>
              <p>
                Start deliberately using your authorized research budget.
                Publication depends on evidence and independent review.
              </p>
              <button
                disabled={busy || !etag}
                onClick={() => void act('start')}
              >
                Research now
              </button>
            </>
          )}
          {active(run) && (
            <button disabled={busy} onClick={() => void act('cancel')}>
              Cancel research
            </button>
          )}
          {value.available &&
            run?.rerun_eligible === true &&
            !run.scheduled &&
            ['COMPLETED', 'FAILED'].includes(run.status) && (
              <>
                <p>
                  PIB has confirmed this run is eligible for another attempt
                  within the authorized budget.
                </p>
                <button
                  disabled={busy || !etag}
                  onClick={() => void act('rerun')}
                >
                  Research again
                </button>
              </>
            )}
        </>
      )}
    </section>
  )
}
