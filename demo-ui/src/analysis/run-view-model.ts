import type { ResearchView, RunEvent } from '../types'
import { UNKNOWN, num, usd } from './formatters'

export type StageId = 'intent' | 'research' | 'review' | 'attention' | 'composer' | 'fidelity' | 'publication'
export type StageStatus = 'COMPLETED' | 'WITHHELD' | 'FAILED' | 'IN_PROGRESS' | 'CANCELLED' | 'NOT_ENABLED' | 'NOT_REACHED' | 'NOT_OBSERVED' | 'NOT_EXPOSED'
export type Stage = { id: StageId; label: string; status: StageStatus; detail: string }

export const STATUS_LABEL: Record<StageStatus, string> = {
  COMPLETED: 'Completed', WITHHELD: 'Withheld', FAILED: 'Failed', IN_PROGRESS: 'In progress', CANCELLED: 'Cancelled',
  NOT_ENABLED: 'Not observed / not enabled', NOT_REACHED: 'Not reached', NOT_OBSERVED: 'Not observed',
  NOT_EXPOSED: 'Detail not available to this account',
}
export const active = (run: ResearchView) => run.status === 'QUEUED' || run.status === 'RUNNING'

// Recorded event actors map to a stage only when the actor names one. Anything else stays unclassified.
const ACTOR_STAGE: Record<string, StageId> = {
  researcher: 'research', tool: 'research', evaluator: 'review', attention: 'attention',
  composer: 'composer', fidelity: 'fidelity', publication: 'publication',
}
export const stageOfActor = (actor: string): StageId | null => ACTOR_STAGE[actor.toLowerCase()] ?? null

// Model/tool operation events carry the prompt family of the call. That names the stage exactly, so it is
// preferred over the actor; anything not named by either stays unclassified (never guessed).
function stageOfPrompt(prompt: string): StageId | null | undefined {
  if (/^brief-composition-v/.test(prompt)) return 'composer'
  if (/^brief-fidelity-v/.test(prompt)) return 'fidelity'
  if (/^(independent-(focused-)?research-review)-v/.test(prompt)) return 'review'
  if (/^attention-(proposal|review)-v/.test(prompt)) return 'attention'
  if (/^(research-(prompt-)?v|synthesis-research-(prompt-)?v)/.test(prompt)) return 'research'
  return undefined
}
export function stageOfEvent(event: RunEvent): StageId | null {
  const prompt = event.data?.prompt_version
  if (typeof prompt === 'string') { const stage = stageOfPrompt(prompt); if (stage) return stage }
  return stageOfActor(event.actor)
}
// "Key steps" hides only an explicit allow-list of ROUTINE events; everything else stays visible, including any
// runtime kind we have not seen. The runtime actor can emit material events (a failed directory lookup, a limited
// gap search, a blocked curated source), so hiding by actor would hide failures. Routine means exactly:
//   - runtime `action.started` and `execution.allowance` (per-iteration bookkeeping)
//   - runtime `curated-directory.lookup` whose status is present and does not name a failure
//   - a model/tool `operation.completed` receipt whose status is exactly SUCCEEDED
// Nothing is removed from the record: the full view always lists every event.
const FAILING_STATUS = /fail|error|unavailable|denied|blocked/i
const ROUTINE_RUNTIME_KINDS = new Set(['action.started', 'execution.allowance'])
export function isKeyEvent(event: RunEvent): boolean {
  const status = event.data?.status
  if (event.kind === 'operation.completed') return status !== 'SUCCEEDED'
  if (event.actor.toLowerCase() === 'runtime') {
    if (ROUTINE_RUNTIME_KINDS.has(event.kind)) return false
    if (event.kind === 'curated-directory.lookup') return typeof status === 'string' ? FAILING_STATUS.test(status) : true
    return true
  }
  return true
}

export function orderedEvents(run: ResearchView): RunEvent[] {
  return run.events.map((event, index) => ({ event, index }))
    .sort((a, b) => a.event.sequence - b.event.sequence || a.event.occurred_at.localeCompare(b.event.occurred_at) || a.index - b.index)
    .map(item => item.event)
}

// The owner-facing /research view is deliberately reduced: events, the independent evaluation, the composition
// receipt and source excerpts are only populated for Research Workbench reads. With detail=false those
// stages are NOT_EXPOSED, which is different from "nothing was recorded" and must never be reported as absence.
export function deriveStages(run: ResearchView, detail = true): Stage[] {
  const running = active(run)
  const researchDone = !!run.outcome
  const lastAttempt = run.composition?.attempts.at(-1)
  const compositionFailed = run.events.some(e => e.kind === 'brief.composition.failed')
  const finalPublished = run.events.some(e => e.kind === 'brief.publication.completed')
  const attentionFailed = run.events.some(e => e.kind === 'attention.failed')
  const attentionActivity = run.events.some(e => stageOfEvent(e) === 'attention')
  const attentionDecision = !!run.composition?.selection?.decision_ref
  const stages: Stage[] = []
  const add = (id: StageId, label: string, status: StageStatus, detail: string) => stages.push({ id, label, status, detail })

  add('intent', 'Intent', run.canonical_ref ? 'COMPLETED' : 'NOT_OBSERVED',
    run.canonical_ref ? `Accepted intent version ${run.canonical_version} bound to this run` : 'No accepted intent recorded on this run')

  if (running) add('research', 'Research', 'IN_PROGRESS', run.status === 'QUEUED' ? 'Queued' : 'Running')
  else if (researchDone) add('research', 'Research', 'COMPLETED', `Researcher's own assessment ${run.outcome!.assessment}; stop reason ${run.outcome!.stop_reason}. This is separate from the independent review.`)
  else if (!detail && run.status === 'COMPLETED') add('research', 'Research', 'NOT_EXPOSED', 'The run finished, but its outcome is not included in the view available to this account for results that were not published')
  else if (run.status === 'FAILED') add('research', 'Research', 'FAILED', run.error || 'Technical failure; no research outcome recorded')
  else if (run.status === 'CANCELLED') add('research', 'Research', 'CANCELLED', 'Cancelled before an outcome was recorded')
  else add('research', 'Research', 'NOT_OBSERVED', `Run status ${run.status}; no outcome recorded`)

  if (run.evaluation) add('review', 'Independent review', 'COMPLETED', `Reviewer verdict ${run.evaluation.verdict} (criteria ${run.evaluation.criteria_version})`)
  else if (!detail) add('review', 'Independent review', 'NOT_EXPOSED', 'The evaluation record is not included in the view available to this account')
  else if (running || run.status === 'FAILED' || run.status === 'CANCELLED') add('review', 'Independent review', 'NOT_REACHED', 'No review recorded')
  else add('review', 'Independent review', 'NOT_OBSERVED', 'Run ended without a recorded review')

  // Priority: failed > not reached (research review withheld) > completed (committed selection) > not observed.
  // A successful Attention model call alone is activity, not proof that a decision was committed.
  const stoppedAtAttention = run.publication_stopped_at === 'ATTENTION'
  if (attentionFailed || (stoppedAtAttention && run.error)) {
    add('attention', 'Attention', 'FAILED', 'Attention failed; research retained without a final brief')
  } else if (stoppedAtAttention) add('attention', 'Attention', 'WITHHELD', 'Publication stopped at Attention')
  else if (!detail) add('attention', 'Attention', 'NOT_EXPOSED', 'Run events are not included in the view available to this account')
  else if (attentionDecision) add('attention', 'Attention', 'COMPLETED', 'Attention selection recorded on the composition')
  else if (running) add('attention', 'Attention', attentionActivity ? 'IN_PROGRESS' : 'NOT_REACHED', attentionActivity ? 'Attention activity recorded' : 'Not reached yet')
  else if (!attentionActivity && run.publication.disposition === 'WITHHELD' && run.final_brief_status !== 'WITHHELD' && !run.composition) {
    add('attention', 'Attention', 'NOT_REACHED', 'Withheld upstream, before Attention was reached')
  } else add('attention', 'Attention', 'NOT_OBSERVED',
    attentionActivity ? 'Attention model activity was recorded, but no committed Attention decision is visible' : 'No Attention evidence recorded')

  if (run.final_brief_status === 'PUBLISHED') add('composer', 'Composer', 'COMPLETED', 'Final brief composed')
  else if (run.final_brief_status === 'WITHHELD') add('composer', 'Composer', 'WITHHELD', lastAttempt?.withholding_reason || 'No faithful final brief could be composed')
  else if (run.composition) add('composer', 'Composer', 'COMPLETED', `Composition ${run.composition.disposition}`)
  else if (compositionFailed) add('composer', 'Composer', 'FAILED', 'Composition was attempted and failed; no final brief was produced')
  else if (run.final_brief_status === 'NOT_COMPOSED') add('composer', 'Composer', 'NOT_REACHED', 'No final brief was composed for this run')
  else if (!detail) add('composer', 'Composer', 'NOT_EXPOSED', 'The composition receipt is not included in the view available to this account')
  else if (running) add('composer', 'Composer', 'NOT_REACHED', 'Not reached yet')
  else add('composer', 'Composer', 'NOT_OBSERVED', 'No composition receipt recorded')

  const fidelity = [...(run.composition?.attempts ?? [])].reverse().find(a => a.fidelity)?.fidelity
  if (fidelity) add('fidelity', 'Fidelity', 'COMPLETED', `Fidelity verdict ${fidelity.verdict}${fidelity.objections.length ? `; ${fidelity.objections.length} objection(s)` : ''}`)
  else if (run.final_brief_status === 'NOT_COMPOSED') add('fidelity', 'Fidelity', 'NOT_REACHED', 'No final brief was composed for this run')
  else if (!detail) add('fidelity', 'Fidelity', 'NOT_EXPOSED', 'The fidelity review is not included in the view available to this account')
  else if (running) add('fidelity', 'Fidelity', 'NOT_REACHED', 'Not reached yet')
  else add('fidelity', 'Fidelity', 'NOT_OBSERVED', 'No fidelity review recorded')

  const pub = run.publication
  if (run.final_brief_status === 'WITHHELD' || pub.disposition === 'WITHHELD') add('publication', 'Publication', 'WITHHELD', pub.reason || 'Publication withheld')
  // publication.disposition PUBLISHED alone is only research eligibility. Final publication needs the composition
  // receipt to be PUBLISHED as well, and (where events are visible) the recorded brief.publication.completed event.
  else if (pub.disposition === 'PUBLISHED' && run.final_brief_status === 'PUBLISHED' && (!detail || finalPublished)) add('publication', 'Publication', 'COMPLETED', pub.reason || 'Published')
  else if (pub.disposition === 'PUBLISHED' && !running && run.status !== 'FAILED') {
    add('publication', 'Publication', run.final_brief_status === 'NOT_COMPOSED' ? 'NOT_REACHED' : 'NOT_OBSERVED',
      run.final_brief_status === 'NOT_COMPOSED' ? 'Research was eligible for publication, but no final brief was composed or published' : 'Research was eligible for publication; final publication is not confirmed by the recorded evidence')
  }
  else if (running) add('publication', 'Publication', 'NOT_REACHED', 'Not reached yet')
  else if (run.status === 'FAILED') add('publication', 'Publication', 'FAILED', run.error || 'Run failed before publication')
  else add('publication', 'Publication', 'NOT_REACHED', 'Publication was not evaluated')
  return stages
}

export type Disposition = 'NOT_RESEARCHED' | 'ACTIVE' | 'PUBLISHED_SUFFICIENT' | 'PUBLISHED_PARTIAL' | 'PUBLISHED_INCONCLUSIVE' | 'RESEARCH_WITHHELD'
  | 'FINAL_WITHHELD' | 'FAILED' | 'CANCELLED' | 'SUPERSEDED' | 'REVOKED' | 'PUBLISHED_FINAL' | 'COMPLETED_UNPUBLISHED'
// Mirrors the owner-facing meaning of the existing result states; never derived from HTTP success alone.
export function disposition(run: ResearchView | null | undefined): Disposition {
  if (!run) return 'NOT_RESEARCHED'
  if (active(run)) return 'ACTIVE'
  if (run.status === 'SUPERSEDED') return 'SUPERSEDED'
  if (run.status === 'REVOKED') return 'REVOKED'
  if (run.status === 'CANCELLED') return 'CANCELLED'
  if (run.status === 'FAILED') return run.publication_stopped_at === 'ATTENTION' ? 'COMPLETED_UNPUBLISHED' : 'FAILED'
  if (run.final_brief_status === 'WITHHELD') return 'FINAL_WITHHELD'
  // Eligibility is not publication: a final brief must be PUBLISHED, and when events are visible the recorded
  // brief.publication.completed event must exist (same rule as the Publication stage). Reduced views have no events.
  const finalPublished = run.final_brief_status === 'PUBLISHED'
    && (run.events.length === 0 || run.events.some(e => e.kind === 'brief.publication.completed'))
  const published = finalPublished && run.publication.eligible && run.publication.disposition === 'PUBLISHED'
    && run.knowledge_commit !== 'CONFLICT' && run.knowledge_commit !== 'WITHHELD'
  if (!published) return run.publication.disposition === 'WITHHELD' ? 'RESEARCH_WITHHELD' : 'COMPLETED_UNPUBLISHED'
  // The owner-facing view can omit the internal outcome (source-passage screening) even though the final brief is
  // durably published. Never infer an assessment from absent fields: use a neutral published state instead.
  if (!run.outcome) return 'PUBLISHED_FINAL'
  return run.outcome.assessment === 'SUFFICIENT' ? 'PUBLISHED_SUFFICIENT' : run.outcome.assessment === 'PARTIAL' ? 'PUBLISHED_PARTIAL' : 'PUBLISHED_INCONCLUSIVE'
}
export const DISPOSITION_TEXT: Record<Disposition, { label: string; tone: 'ok' | 'caution' | 'bad' | 'neutral' | 'busy' }> = {
  NOT_RESEARCHED: { label: 'Not researched yet', tone: 'neutral' },
  ACTIVE: { label: 'Research in progress', tone: 'busy' },
  PUBLISHED_SUFFICIENT: { label: 'Supported result', tone: 'ok' },
  PUBLISHED_PARTIAL: { label: 'Qualified result — some questions remain', tone: 'caution' },
  PUBLISHED_INCONCLUSIVE: { label: 'Inconclusive result', tone: 'caution' },
  RESEARCH_WITHHELD: { label: 'Publication withheld', tone: 'bad' },
  FINAL_WITHHELD: { label: 'Reviewed; no faithful final brief could be published', tone: 'bad' },
  FAILED: { label: 'Research failed', tone: 'bad' },
  CANCELLED: { label: 'Research cancelled', tone: 'neutral' },
  SUPERSEDED: { label: 'Superseded by a newer version of this need', tone: 'neutral' },
  REVOKED: { label: 'Access to this research has been revoked', tone: 'bad' },
  PUBLISHED_FINAL: { label: 'Published', tone: 'neutral' },
  COMPLETED_UNPUBLISHED: { label: 'Research completed; not published', tone: 'bad' },
}

export type Tile = { label: string; value: string; note?: string }
export function usageTiles(run: ResearchView): Tile[] {
  const u = run.usage as Partial<ResearchView['usage']> | undefined
  return [
    { label: 'Model calls', value: num(u?.model_calls) },
    { label: 'Tool calls', value: num(u?.tool_calls) },
    { label: 'Input tokens', value: num(u?.input_tokens) },
    { label: 'Output tokens', value: num(u?.output_tokens) },
    { label: 'Runtime recorded cost', value: usd(u?.cost_usd), note: 'Runtime accounting for this run; not an invoice' },
    { label: 'Current reservation ceiling', value: usd(u?.reserved_cost_usd), note: 'A limit, not money spent' },
  ]
}
export const unresolvedExposure = (run: ResearchView) =>
  (run.usage?.programme_unresolved_cost_usd ?? 0) > 0 || (run.usage?.programme_unsettled_operation_count ?? 0) > 0

// Qualifiers that must sit next to a result so green never stands alone.
export function qualifiers(run: ResearchView): string[] {
  const out: string[] = []
  if (run.outcome?.assessment === 'PARTIAL') out.push('Research assessment is PARTIAL.')
  if (run.outcome?.assessment === 'INCONCLUSIVE') out.push('Research assessment is INCONCLUSIVE.')
  if (run.publication.disposition === 'WITHHELD') out.push(`Publication WITHHELD: ${run.publication.reason}`)
  if (run.final_brief_status === 'WITHHELD') out.push('Composer/Fidelity withheld the final brief.')
  if (run.waiting_for_authority) out.push('Paused temporarily: authorization is unavailable.')
  if (run.observations.length === 0 && run.outcome) out.push('No inspected sources are available for this run.')
  if (unresolvedExposure(run)) out.push('Some charges are unresolved; exposure is a conservative amount, not settled spend.')
  return out
}
export { UNKNOWN }
