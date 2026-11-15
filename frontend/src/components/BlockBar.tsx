import type { Block } from '../useBlocks'

// Above the plan map: the parts the user has blocked, the detour they cost, and a way to unblock each.
// Or, if nothing's blocked yet, how to block one. The numbers come from the back end.
export function BlockBar({ blocks, detour, problem, pending, onUnblock, onClear }: {
  blocks: Block[]
  detour: { metres: number; minutes: number } | null
  problem: string | null
  pending: boolean
  onUnblock: (name: string) => void
  onClear: () => void
}) {
  return (
    <div className="block-bar" role="status" aria-live="polite">
      {blocks.length === 0 ? (
        <p className="block-hint">
          Roadworks or a lift that's out? Tap that part of the route on the map and choose <strong>Block this part</strong>.
        </p>
      ) : (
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
          <button type="button" className="block-clear" onClick={onClear}>
            Unblock all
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
