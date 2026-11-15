import { STEEPNESS } from '../grades'
import type { MapPiece } from '../services/plan/types'
import { lengthOf, pieceAt } from '../walk'

// Over the map while your dot walks (like WalkSafe's warning bar): where you are and how steep it is; red when
// it's a part you can't do on your own. From the route's own pieces, so it says what the map shows.
export function WalkStatus({ pieces, walked, who }: { pieces: MapPiece[]; walked: number; who: string }) {
  const total = pieces.reduce((sum, p) => sum + lengthOf(p.line), 0)
  // (2 m to spare: the route's line and its pieces' lines can differ by a metre or so where pieces join)
  const piece = walked >= total - 2 ? null : pieceAt(pieces, walked)
  if (!piece) return <p className="walk-status">{who}: arrived.</p>
  const steep = STEEPNESS[piece.steepness]
  const slope = piece.steepness !== 'steps' && piece.slope_percent !== 0 ? `, ${Math.abs(piece.slope_percent)}%` : ''
  if (piece.cannot_use.length) {
    return (
      <p className="walk-status walk-status-warning" role="status">
        <span aria-hidden="true">⚠</span> {who} on {piece.name}: you can't do this part on your own, {piece.cannot_use[0]}
      </p>
    )
  }
  return (
    <p className="walk-status">
      {who} on {piece.name} · {steep.label.toLowerCase()}
      {slope}
    </p>
  )
}
