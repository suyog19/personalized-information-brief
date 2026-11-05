import { useEffect, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import { ApiError, request } from './api'
import { briefPath, briefUrl, safeSourceUrl } from './research-api'
import type { BriefHeader, BriefBlock, PublishedBrief } from './research-api'
type Page = { briefs: BriefHeader[]; next_cursor: string | null }
type Access = { id: string; token: string; onDenied: (cause: ApiError) => void }
const errorText = (cause: unknown) =>
  cause instanceof ApiError && cause.status === 404
    ? 'This brief is unavailable, expired or no longer authorized.'
    : 'Published briefs could not be loaded. Refresh to check current access.'
export function Briefs({
  id,
  token,
  onDenied,
  navigate
}: Access & { navigate: (path: string) => void }) {
  const [page, setPage] = useState<Page | null>(null),
    [error, setError] = useState(''),
    [revision, setRevision] = useState(0),
    [busy, setBusy] = useState(false)
  const denied = useRef(onDenied)
  denied.current = onDenied
  const moreController = useRef<AbortController | null>(null),
    moreLocked = useRef(false)
  function failure(cause: unknown) {
    setPage(null)
    if (cause instanceof ApiError && [401, 403].includes(cause.status))
      denied.current(cause)
    else setError(errorText(cause))
  }
  useEffect(() => {
    const controller = new AbortController()
    moreController.current?.abort()
    moreLocked.current = false
    setBusy(false)
    setPage(null)
    setError('')
    void request<Page>(briefPath(id), token, undefined, controller.signal)
      .then((next) => {
        if (!controller.signal.aborted) setPage(next)
      })
      .catch((cause) => {
        if (!controller.signal.aborted) failure(cause)
      })
    return () => {
      controller.abort()
      moreController.current?.abort()
    }
  }, [id, token, revision])
  // Periodic revalidation refreshes the authorized collection, including expiry.
  useEffect(() => {
    const timer = setInterval(() => setRevision((n) => n + 1), 30000)
    return () => clearInterval(timer)
  }, [])
  async function more() {
    if (!page?.next_cursor || moreLocked.current) return
    moreLocked.current = true
    setBusy(true)
    const controller = new AbortController()
    moreController.current = controller
    try {
      const next = await request<Page>(
        `${briefPath(id)}?before=${encodeURIComponent(page.next_cursor)}`,
        token,
        undefined,
        controller.signal
      )
      if (!controller.signal.aborted)
        setPage((previous) => ({
          briefs: [
            ...new Map(
              [...(previous?.briefs || []), ...next.briefs].map((item) => [
                item.brief_id,
                item
              ])
            ).values()
          ],
          next_cursor: next.next_cursor
        }))
    } catch (cause) {
      if (!controller.signal.aborted) failure(cause)
    } finally {
      if (!controller.signal.aborted) {
        moreLocked.current = false
        setBusy(false)
      }
    }
  }
  function choose(event: MouseEvent<HTMLAnchorElement>, path: string) {
    if (
      !event.ctrlKey &&
      !event.metaKey &&
      !event.shiftKey &&
      event.button === 0
    ) {
      event.preventDefault()
      navigate(path)
    }
  }
  return (
    <section aria-labelledby="briefs-heading">
      <h2 id="briefs-heading">Published briefs</h2>
      {error ? (
        <p role="alert">{error}</p>
      ) : !page ? (
        <p role="status">Loading published briefs…</p>
      ) : (
        <>
          {!page.briefs.length && (
            <p>
              {page.next_cursor
                ? 'No readable briefs on this page. You can check older briefs.'
                : 'No published briefs are currently available.'}
            </p>
          )}
          <ul>
            {page.briefs.map((brief) => (
              <li key={brief.brief_id}>
                <a
                  href={briefUrl(id, brief.brief_id)}
                  onClick={(e) => choose(e, briefUrl(id, brief.brief_id))}
                >
                  {brief.title}
                </a>
                <small>
                  Published {new Date(brief.published_at).toLocaleString()}
                  {!brief.current_need && ' · Earlier version of this need'}
                </small>
              </li>
            ))}
          </ul>
          {page.next_cursor && (
            <button disabled={busy} onClick={() => void more()}>
              Show older briefs
            </button>
          )}
        </>
      )}
      <button disabled={busy} onClick={() => setRevision((n) => n + 1)}>
        Refresh briefs
      </button>
    </section>
  )
}
export function Brief({
  id,
  token,
  briefId,
  onDenied,
  navigate
}: Access & { briefId: string; navigate: (path: string) => void }) {
  const [brief, setBrief] = useState<PublishedBrief | null>(null),
    [error, setError] = useState(''),
    [revision, setRevision] = useState(0)
  const denied = useRef(onDenied)
  denied.current = onDenied
  useEffect(() => {
    function revalidate() {
      if (document.visibilityState !== 'visible') return
      setBrief(null)
      setRevision((n) => n + 1)
    }
    addEventListener('focus', revalidate)
    document.addEventListener('visibilitychange', revalidate)
    return () => {
      removeEventListener('focus', revalidate)
      document.removeEventListener('visibilitychange', revalidate)
    }
  }, [])
  useEffect(() => {
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    setBrief(null)
    setError('')
    async function read() {
      try {
        const next = await request<PublishedBrief>(
          briefPath(id, briefId),
          token,
          undefined,
          controller.signal
        )
        if (controller.signal.aborted) return
        // A list header or research draft cannot substitute for an exact publication read.
        const deadline = Date.parse(next.retention_until)
        if (
          next.brief_id !== briefId ||
          !next.content ||
          !Number.isFinite(deadline) ||
          deadline <= Date.now()
        )
          throw new ApiError(404)
        setBrief(next)
        timer = setTimeout(
          () => {
            setBrief(null)
            void read()
          },
          Math.min(15000, deadline - Date.now())
        )
      } catch (cause) {
        if (!controller.signal.aborted) {
          setBrief(null)
          if (cause instanceof ApiError && [401, 403].includes(cause.status))
            denied.current(cause)
          else setError(errorText(cause))
        }
      }
    }
    void read()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [id, token, briefId, revision])
  useEffect(() => {
    if (brief) document.getElementById('brief-title')?.focus()
  }, [brief?.brief_id])
  function citations(refs: string[]) {
    return (
      <ul>
        {[...new Set(refs)].map((ref) => {
          const source = brief!.sources.find(
              (item) => item.observation_ref === ref
            ),
            url = source && safeSourceUrl(source.source_url)
          return (
            <li key={ref}>
              {url ? (
                <a href={url} target="_blank" rel="noopener noreferrer">
                  {source?.source_title || new URL(url).hostname}
                </a>
              ) : (
                'Source unavailable'
              )}
            </li>
          )
        })}
      </ul>
    )
  }
  function block(value: BriefBlock) {
    return (
      <>
        <p>{value.text}</p>
        {citations(
          value.finding_refs.flatMap(
            (ref) =>
              brief!.content.findings.find((f) => f.finding_ref === ref)
                ?.citation_observation_refs || []
          )
        )}
      </>
    )
  }
  return (
    <section>
      <a
        href={`/following/${id}`}
        onClick={(e) => {
          if (!e.ctrlKey && !e.metaKey && !e.shiftKey && e.button === 0) {
            e.preventDefault()
            navigate(`/following/${id}`)
          }
        }}
      >
        Back to saved request
      </a>
      {error ? (
        <>
          <h1 tabIndex={-1}>Brief unavailable</h1>
          <p role="alert">{error}</p>
          <button onClick={() => setRevision((n) => n + 1)}>
            Refresh brief
          </button>
        </>
      ) : !brief ? (
        <p role="status">Checking published brief access…</p>
      ) : (
        <article aria-label="Published brief">
          <p className="eyebrow">Published brief</p>
          <h1 id="brief-title" tabIndex={-1}>
            {brief.content.title}
          </h1>
          <p>Published {new Date(brief.published_at).toLocaleString()}</p>
          {!brief.current_need && (
            <p>
              This brief answers an earlier version of your information need.
            </p>
          )}
          <p>
            {brief.assessment === 'PARTIAL'
              ? 'Partial result: some questions remain.'
              : brief.assessment === 'INCONCLUSIVE'
                ? 'Inconclusive: we could not reach a conclusion.'
                : 'Supported result'}
          </p>
          {block(brief.content.summary)}
          <h2>Key findings</h2>
          <ol>
            {brief.content.findings.map((finding) => (
              <li key={finding.finding_ref}>
                <p>{finding.text}</p>
                {citations(finding.citation_observation_refs)}
              </li>
            ))}
          </ol>
          {!!brief.content.explanation.length && (
            <>
              <h2>More context</h2>
              {brief.content.explanation.map((value, i) => (
                <div key={i}>{block(value)}</div>
              ))}
            </>
          )}
          {(
            [
              ['What remains uncertain', brief.content.uncertainties],
              ['Limitations', brief.content.limitations],
              [
                'Questions still unanswered',
                brief.content.unresolved_requirements
              ]
            ] as const
          ).map(
            ([title, texts]) =>
              !!texts.length && (
                <section key={title}>
                  <h2>{title}</h2>
                  <ul>
                    {texts.map((text, i) => (
                      <li key={i}>{text}</li>
                    ))}
                  </ul>
                </section>
              )
          )}
          <p>
            Evidence checked through{' '}
            {new Date(brief.evidence_cutoff).toLocaleString()}.
          </p>
          <h2>Sources</h2>
          <ul>
            {brief.sources.map((source) => (
              <li key={source.observation_ref}>
                {safeSourceUrl(source.source_url) ? (
                  <a
                    href={safeSourceUrl(source.source_url)}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    {source.source_title || new URL(source.source_url).hostname}
                  </a>
                ) : (
                  'Source unavailable'
                )}
                <small>
                  Checked {new Date(source.retrieved_at).toLocaleString()}
                </small>
                {source.attribution_notice && (
                  <p>{source.attribution_notice}</p>
                )}
                {source.license_url && safeSourceUrl(source.license_url) && (
                  <p>
                    <a
                      href={safeSourceUrl(source.license_url)}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      Source licence
                    </a>
                  </p>
                )}
                {source.source_mapping_url &&
                  safeSourceUrl(source.source_mapping_url) && (
                    <p>
                      <a
                        href={safeSourceUrl(source.source_mapping_url)}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Original source
                      </a>
                    </p>
                  )}
              </li>
            ))}
          </ul>
        </article>
      )}
    </section>
  )
}
