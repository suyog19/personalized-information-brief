// Claim -> source graph built ONLY from exact citation_observation_refs matching observation_ref.
// No similarity, no inferred strength, no URL for unavailable sources.
export type ClaimInput = { ref: string; text: string; citations: string[] }
export type SourceInput = { ref: string; title?: string | null; url?: string | null; retrievedAt?: string; excerpt?: string | null; attribution?: string | null; snapshotKind?: string }
export type ClaimNode = { id: string; kind: 'claim'; text: string; index: number; sourceIds: string[] }
export type SourceNode = { id: string; kind: 'source'; ref: string; available: boolean; input?: SourceInput; index: number; claimIds: string[] }
export type Edge = { id: string; claimId: string; sourceId: string }
export type EvidenceGraph = { claims: ClaimNode[]; sources: SourceNode[]; edges: Edge[]; uncitedClaims: string[]; unavailableRefs: string[] }

export const GRAPH_NODE_LIMIT = 20

export function buildEvidenceGraph(claims: ClaimInput[], sources: SourceInput[]): EvidenceGraph {
  const known = new Map<string, SourceInput>()
  for (const s of sources) if (!known.has(s.ref)) known.set(s.ref, s)
  const sourceNodes = new Map<string, SourceNode>()
  const ensure = (ref: string) => {
    let node = sourceNodes.get(ref)
    if (!node) {
      const input = known.get(ref)
      node = { id: `s:${ref}`, kind: 'source', ref, available: !!input, input, index: sourceNodes.size, claimIds: [] }
      sourceNodes.set(ref, node)
    }
    return node
  }
  // Inspected sources first (stable order), then cited-but-unavailable stubs in claim order.
  for (const ref of known.keys()) ensure(ref)
  const claimNodes: ClaimNode[] = []
  const edges: Edge[] = []
  const seenClaims = new Set<string>()
  for (const claim of claims) {
    if (seenClaims.has(claim.ref)) continue
    seenClaims.add(claim.ref)
    const node: ClaimNode = { id: `c:${claim.ref}`, kind: 'claim', text: claim.text, index: claimNodes.length, sourceIds: [] }
    for (const ref of new Set(claim.citations)) {
      const source = ensure(ref)
      node.sourceIds.push(source.id); source.claimIds.push(node.id)
      edges.push({ id: `${node.id}->${source.id}`, claimId: node.id, sourceId: source.id })
    }
    claimNodes.push(node)
  }
  const sourceList = [...sourceNodes.values()]
  return {
    claims: claimNodes, sources: sourceList, edges,
    uncitedClaims: claimNodes.filter(c => !c.sourceIds.length).map(c => c.id),
    unavailableRefs: sourceList.filter(s => !s.available).map(s => s.ref),
  }
}
export const tooLargeForGraph = (g: EvidenceGraph) => g.claims.length > GRAPH_NODE_LIMIT || g.sources.length > GRAPH_NODE_LIMIT

export function highlight(graph: EvidenceGraph, selected: string | null): { nodes: Set<string>; edges: Set<string> } {
  const nodes = new Set<string>(); const edges = new Set<string>()
  if (!selected) return { nodes, edges }
  nodes.add(selected)
  for (const e of graph.edges) if (e.claimId === selected || e.sourceId === selected) { edges.add(e.id); nodes.add(e.claimId); nodes.add(e.sourceId) }
  return { nodes, edges }
}

// Structural citation-link metrics for the DISPLAYED, authorized population only. A link is a recorded
// finding-reference + observation-reference pair, matched exactly and de-duplicated (graph edges are already
// unique per pair). A resolved link proves a recorded structural relationship, not semantic entailment, factual
// correctness or independent corroboration. Unresolved references are counted, never discarded.
export type CitationIntegrity = { findings: number; citedFindings: number; links: number; resolvedLinks: number; unresolvedLinks: number; citedShare: number | null }
export function citationIntegrity(graph: EvidenceGraph): CitationIntegrity {
  const unavailable = new Set(graph.sources.filter(s => !s.available).map(s => s.id))
  const unresolvedLinks = graph.edges.filter(e => unavailable.has(e.sourceId)).length
  const findings = graph.claims.length; const citedFindings = graph.claims.length - graph.uncitedClaims.length
  return { findings, citedFindings, links: graph.edges.length, resolvedLinks: graph.edges.length - unresolvedLinks, unresolvedLinks,
    citedShare: findings === 0 ? null : citedFindings / findings }
}
