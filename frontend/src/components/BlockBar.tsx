import type { Block } from '../useBlocks'

// Above the plan map, once something is blocked: what's blocked, the detour it costs, and a clear way back to
// the original route (how to block is in MapHelp). The numbers come from the back end.
export function BlockBar({ blocks, detour, problem, pending, onUnblock, onClear }: {
  blocks: Block[]
  detour: { metres: number; minutes: number } | null
  problem: string | null
  pending: boolean
  onUnblock: (name: string) => void
  onClear: () => void
}) {
  if (blocks.length === 0 && !pending && !problem) return null
  return (
    <div className="block-bar big-map" role="status" aria-live="polite">
      {blocks.length > 0 && (
        <>
          <p>
            <strong>Blocked:</strong>{' '}
            {blocks.map((b) => (
              <span key={b.name} className="block-chip">
                {b.name}
                <button type="button" onClick={() => onUnblock(b.name)} aria-label={`Unblock ${b.name}`}>
                  ×
                </button>
              </span>
            ))}
          </p>
          {detour && <DetourWords metres={detour.metres} minutes={detour.minutes} />}
          <button type="button" className="back-to-original" onClick={onClear}>
            <span aria-hidden="true">↩</span> Back to the original route
          </button>
        </>
      )}
      {pending && <p className="block-hint">Finding a way round…</p>}
      {problem && (
        <p className="error" role="alert">
          {problem}
        </p>
      )}
    </div>
  )
}

// The router always takes the easiest way for you, so a way round is either longer or, if it isn't, harder
// (e.g. steeper): that's why the first route didn't take it. Said plainly, never as a minus detour.
function DetourWords({ metres, minutes }: { metres: number; minutes: number }) {
  const time = minutes > 0 ? `, about ${minutes} min more on the move` : ''
  if (metres > 0) {
    return (
      <p className="block-detour">
        Detour: <strong>+{metres.toLocaleString()} m</strong>
        {time}
      </p>
    )
  }
  return (
    <p className="block-detour">
      <strong>No longer</strong>
      {metres < 0 ? ` (${(-metres).toLocaleString()} m shorter)` : ''}, but <strong>harder for you</strong>
      {time}: that's why the first route didn't take it. See the verdict and Along the route.
    </p>
  )
}
