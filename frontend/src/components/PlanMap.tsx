import 'leaflet/dist/leaflet.css'
import type L from 'leaflet'
import { useEffect, useMemo, useState } from 'react'
import { MapContainer, Polyline, Popup, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import { BUSY_ROAD, CANNOT_USE, GRADES, ORDINARY, STEEPNESS } from '../grades'
import { DETAIL_ZOOM, LAYER_WORDS, PROFILE_MAP, type Layer, type MapView } from '../mapLayers'
import type { MapPiece, Plan } from '../services/plan/types'
import { stretchAround, type Block } from '../useBlocks'
import { MapControls } from './MapControls'
import { BenchMarkers, PointMarkers, StopPins, ToiletMarkers, WarningMarkers } from './MapMarkers'
import { RouteKey } from './RouteKey'
import { RouteNotes } from './RouteNotes'
import { WalkControls, WalkDots, type WalkLine } from './WalkDots'
import { WalkStatus } from './WalkStatus'
import { lengthOf, useWalk } from '../walk'
import { EndMarker, StartMarker } from './StartPicker'

// The plan's map: the route piece by piece, coloured by steepness or by how sure we are (both decided by
// the back end), with layers on top: parts you can't use, the ordinary shortest way, crossings and kerbs,
// benches, toilets, busy roads. Each profile starts with the view and layers that matter to it.
// shownLeg: a leg chosen in the score breakdown, which the map zooms to while the other legs fade.
// onBlock: block the street a tapped part is on (feature 13); the page re-routes round it.
// onBackToOriginal: given while something is blocked, so a button on the map brings the original route back.
export function PlanMap({ plan, shownLeg, onOpenVenue, onBlock, onBackToOriginal }: {
  plan: Plan
  shownLeg: number | null
  onOpenVenue: (venueId: string) => void
  onBlock: (block: Block) => void
  onBackToOriginal?: () => void
}) {
  const [view, setView] = useState<MapView>(PROFILE_MAP[plan.profile].view)
  const [layers, setLayers] = useState<Layer[]>(PROFILE_MAP[plan.profile].layers)
  const points = useMemo(
    (): [number, number][] => [plan.start, ...plan.route, ...plan.stops.map((s): [number, number] => [s.lat, s.lon])],
    [plan],
  )
  const legPoints = useMemo(
    () => (shownLeg === null ? null : plan.route_pieces.filter((p) => p.leg === shownLeg).flatMap((p) => p.line)),
    [plan, shownLeg],
  )
  const faded = (leg: number) => shownLeg !== null && leg !== shownLeg
  const showing = (layer: Layer) => layers.includes(layer)
  const [map, setMap] = useState<L.Map | null>(null)
  const [zoom, setZoom] = useState(0)
  // The demo walk: you on this route, and someone on the ordinary shortest way, at the same speed.
  const walkLines = useMemo((): WalkLine[] => [
    { id: 'ours', label: 'You', line: plan.route, colour: '#0b57d0' },
    { id: 'ordinary', label: 'Ordinary way', line: plan.ordinary_route.line, colour: '#57606a' },
  ], [plan])
  const walk = useWalk(Math.max(...walkLines.map((l) => lengthOf(l.line))), JSON.stringify(plan.route))
  const detailed = zoom >= DETAIL_ZOOM
  // Layers that only show when zoomed in, so the hint can say what zooming in would show.
  const hidden = (['points', 'benches', 'toilets'] as Layer[]).filter((l) => showing(l) && !detailed)
  // "Along the route" beside the map (under it on a phone), which can be folded away to give the map room.
  const [notesOpen, setNotesOpen] = useState(true)
  // The map's box changes size when the list opens or folds, so Leaflet has to measure it again.
  useEffect(() => {
    map?.invalidateSize()
  }, [map, notesOpen])

  return (
    <section id="plan-map" className="big-map" aria-label="Map of the route. The same stops are listed under Your day.">
      <MapControls view={view} onView={setView} layers={layers} onLayers={setLayers} />
      <WalkControls lines={walkLines} walk={walk} mPerMin={plan.timing?.walk_m_per_min || undefined} />
      <div className={`map-with-notes${notesOpen ? ' notes-open' : ''}`}>
      <div className="map-frame">
      {onBackToOriginal && (
        <button type="button" className="back-to-original map-back" onClick={onBackToOriginal}>
          <span aria-hidden="true">↩</span> Back to the original route
        </button>
      )}
      {walk.started && <WalkStatus pieces={plan.route_pieces} walked={walk.walked} who="You" />}
      {hidden.length > 0 && !walk.started && (
        <p className="zoom-hint">Zoom in to see {listInWords(['labels', ...hidden.map((l) => LAYER_WORDS[l].toLowerCase())])}</p>
      )}
      <MapContainer
        // MapContainer only reads its settings once, so a new plan gets a new map.
        key={JSON.stringify(plan.route)}
        ref={setMap}
        bounds={points}
        boundsOptions={{ padding: [24, 24] }}
        zoomSnap={0.25}
        scrollWheelZoom // scroll (or pinch) on the map to zoom in and out
        className="plan-map"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {showing('busy') &&
          plan.route_pieces
            .filter((p) => p.busy_road !== null)
            .map((piece, i) => (
              <Polyline
                key={`busy-${i}`}
                positions={piece.line}
                pathOptions={{ color: BUSY_ROAD.color, weight: piece.busy_road === 'very_close' ? BUSY_ROAD.very_close : BUSY_ROAD.close, opacity: 0.35 }}
                interactive={false}
              />
            ))}
        {showing('ordinary') && (
          <Polyline
            positions={plan.ordinary_route.line}
            pathOptions={{ color: ORDINARY.color, weight: ORDINARY.weight, dashArray: ORDINARY.dash, opacity: 0.9 }}
            interactive={false}
          />
        )}
        {/* An edge under every piece, so it stands out from the streets behind: white, or a wide red edge
            where this profile can't use the piece (when that layer is on). */}
        {plan.route_pieces.map((piece, i) => {
          const cantUse = showing('warnings') && piece.cannot_use.length > 0
          return (
            <Polyline
              key={`edge-${i}`}
              positions={piece.line}
              pathOptions={{
                color: cantUse ? CANNOT_USE.color : '#ffffff',
                weight: lineWeight(piece, view) + (cantUse ? 10 : 4),
                opacity: faded(piece.leg) ? 0.25 : 0.9,
              }}
              interactive={false}
            />
          )
        })}
        {plan.route_pieces.map((piece, i) => {
          const grade = GRADES[piece.grade]
          const steep = STEEPNESS[piece.steepness]
          const dash = view === 'sure' ? grade.dash : steep.dash
          // In the steepness view, a slope we're not sure of is drawn paler.
          const unsure = view === 'steep' && !piece.slope_sure && piece.steepness !== 'steps'
          return (
            <Polyline
              key={`piece-${i}`}
              positions={piece.line}
              pathOptions={{
                color: view === 'sure' ? grade.color : steep.color,
                weight: lineWeight(piece, view),
                opacity: faded(piece.leg) ? 0.3 : unsure ? 0.55 : 1,
                dashArray: dash,
                lineCap: dash ? 'butt' : 'round',
              }}
            >
              <Popup>
                <PieceWords piece={piece} />
                {piece.edge && (
                  <>
                    <button
                      type="button"
                      className="block-button"
                      onClick={() => {
                        map?.closePopup()
                        onBlock(stretchAround(plan.route_pieces, i))
                      }}
                    >
                      Block this part
                    </button>
                    <span className="block-note">e.g. roadworks, or a lift that's out: we'll find a way round</span>
                  </>
                )}
              </Popup>
            </Polyline>
          )
        })}
        {showing('points') && detailed && <PointMarkers points={plan.points} />}
        {showing('benches') && detailed && <BenchMarkers line={plan.route} />}
        {showing('toilets') && detailed && <ToiletMarkers line={plan.route} />}
        {showing('warnings') && <WarningMarkers warnings={plan.warnings} showLabels={detailed} />}
        <FitTo points={legPoints ?? points} />
        {walk.started && <WalkDots lines={walkLines} walked={walk.walked} />}
        <WatchZoom onZoom={setZoom} />
        <StartMarker at={plan.start} />
        {plan.route.length > 0 && <EndMarker at={plan.route[plan.route.length - 1]} />}
        <StopPins plan={plan} onOpenVenue={onOpenVenue} showLabels={detailed} />
      </MapContainer>
      </div>
      <RouteNotes
        plan={plan}
        open={notesOpen}
        onToggle={() => setNotesOpen(!notesOpen)}
        onShow={(at) => {
          map?.flyTo(at, Math.max(DETAIL_ZOOM + 1.5, zoom))
          document.getElementById('plan-map')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
        }}
      />
      </div>
      <RouteKey view={view} layers={layers} plan={plan} />
    </section>
  )
}

// What a piece's tap box says: street, what you can't use, slope, grade, and the back end's details.
function PieceWords({ piece }: { piece: MapPiece }) {
  const grade = GRADES[piece.grade]
  return (
    <>
      <strong>{piece.name}</strong> (leg {piece.leg})
      {piece.cannot_use.map((what) => (
        <p key={what} className="piece-cannot-use">
          {CANNOT_USE.icon} You can't use this: {what}
        </p>
      ))}
      <br />
      {STEEPNESS[piece.steepness].label}
      {piece.steepness !== 'steps' && piece.slope_percent !== 0 && (
        <>
          : {Math.abs(piece.slope_percent)}% {piece.slope_percent > 0 ? 'uphill' : 'downhill'} this way
        </>
      )}
      {piece.steepness !== 'steps' && !piece.slope_sure && ' (slope not sure)'}
      <br />
      {grade.icon} {grade.label}
      {[...piece.notes, ...piece.details].length > 0 && (
        <ul className="piece-notes">
          {[...piece.notes, ...piece.details].map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      )}
    </>
  )
}

// Line width: 6 for "how sure"; in the steepness view, wider for steeper (so not by colour alone).
function lineWeight(piece: MapPiece, view: MapView) {
  return view === 'sure' ? 6 : STEEPNESS[piece.steepness].weight
}

// "a, b and c"
function listInWords(items: string[]) {
  return items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`
}

// Tells the plan map its zoom level, now and whenever it changes.
function WatchZoom({ onZoom }: { onZoom: (zoom: number) => void }) {
  const map = useMapEvents({ zoomend: () => onZoom(map.getZoom()) })
  useEffect(() => onZoom(map.getZoom()), [map, onZoom])
  return null
}

// Zooms the map to these points whenever they change (a leg chosen, or back to the whole day).
// The points are kept with useMemo above, so the map doesn't jump back while you move it yourself.
function FitTo({ points }: { points: [number, number][] }) {
  const map = useMap()
  useEffect(() => {
    if (points.length > 0) map.fitBounds(points, { padding: [24, 24] })
  }, [map, points])
  return null
}
