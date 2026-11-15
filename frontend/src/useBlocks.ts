import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { planAPI } from './services/plan/api'
import type { MapPiece, Plan, RerouteAnswer } from './services/plan/types'

// Feature 13: parts of the route the user has blocked (e.g. roadworks, a lift that's out), and the plan
// re-routed round them by the back end, with the detour it costs. Belongs to one plan: when a different
// plan is shown, its blocks are gone (they're kept with the plan they were made on).
export type Block = { name: string; edges: string[] }

export function useBlocks(base: Plan | null) {
  const [state, setState] = useState<{ base: Plan; blocks: Block[]; answer: RerouteAnswer } | null>(null)
  const [problem, setProblem] = useState<{ base: Plan; message: string } | null>(null)
  const current = state && state.base === base ? state : null
  const mutation = useMutation({ mutationFn: planAPI.reroute })

  function reroute(blocks: Block[]) {
    if (!base) return
    setProblem(null)
    if (blocks.length === 0) {
      setState(null)
      return
    }
    const stays = Object.fromEntries(base.stops.filter((s) => s.stay_minutes != null).map((s) => [s.venue_id, s.stay_minutes!]))
    mutation.mutate(
      {
        profile: base.profile,
        text: base.request_text,
        start: base.start,
        venue_ids: base.stops.map((s) => s.venue_id),
        blocked: blocks.flatMap((b) => b.edges),
        start_time: base.timing?.start ?? '10:00',
        start_asked: base.timing?.start_asked ?? false,
        stays,
        arrive_by: base.timing?.arrive_by ?? {},
      },
      {
        onSuccess: (answer) => setState({ base, blocks, answer }),
        onError: (error) => setProblem({ base, message: error.message }),
      },
    )
  }

  const blocks = current?.blocks ?? []
  return {
    plan: current?.answer.plan ?? null, // the re-routed plan, or null (nothing blocked)
    blocks,
    detour: current ? { metres: current.answer.detour_m, minutes: current.answer.detour_minutes } : null,
    problem: problem && problem.base === base ? problem.message : null,
    pending: mutation.isPending,
    block: (block: Block) => reroute([...blocks.filter((b) => b.name !== block.name), block]),
    unblock: (name: string) => reroute(blocks.filter((b) => b.name !== name)),
    clear: () => reroute([]),
  }
}

// The stretch of route to block when a part is tapped: the run of pieces on the same street in the same
// leg around it, so blocking "Saddler Street" blocks the whole of it on this route, not a few metres.
export function stretchAround(pieces: MapPiece[], index: number): Block {
  const { name, leg } = pieces[index]
  const same = (i: number) => i >= 0 && i < pieces.length && pieces[i].name === name && pieces[i].leg === leg
  let first = index
  let last = index
  while (same(first - 1)) first--
  while (same(last + 1)) last++
  return { name, edges: pieces.slice(first, last + 1).flatMap((p) => (p.edge ? [p.edge] : [])) }
}
