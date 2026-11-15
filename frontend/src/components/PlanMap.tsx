import 'leaflet/dist/leaflet.css'
import { useEffect, useMemo } from 'react'
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer, Tooltip, useMap } from 'react-leaflet'
import { CANNOT_USE, GRADES } from '../grades'
import type { Plan } from '../services/plan/types'
import { RouteKey } from './RouteKey'
import { StartMarker } from './StartPicker'

// The route, piece by piece in the pattern of its grade (✅ / 🟡 / ⚪, decided by the back end), and the
// numbered stops, on an OpenStreetMap map, with a key in words underneath. shownLeg: a leg chosen in the
// score breakdown, which the map zooms to while the other legs fade. Tapping a stop opens its details.
// Circle markers are used instead of Leaflet's pin images, which often go missing in Vite builds.
export function PlanMap({ plan, shownLeg, onOpenVenue }: {
  plan: Plan
  shownLeg: number | null
  onOpenVenue: (venueId: string) => void
}) {
  const points = useMemo(
    (): [number, number][] => [plan.start, ...plan.route, ...plan.stops.map((s): [number, number] => [s.lat, s.lon])],
    [plan],
  )
  const legPoints = useMemo(
    () => (shownLeg === null ? null : plan.route_pieces.filter((p) => p.leg === shownLeg).flatMap((p) => p.line)),
    [plan, shownLeg],
  )
  const faded = (leg: number) => shownLeg !== null && leg !== shownLeg

  return (
    <section id="plan-map" aria-label="Map of the route. The same stops are listed under Your day.">
      <MapContainer
        // MapContainer only reads its settings once, so a new plan gets a new map.
        key={JSON.stringify(plan.route)}
        bounds={points}
        boundsOptions={{ padding: [24, 24] }}
        scrollWheelZoom={false}
        className="plan-map"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {/* An edge under every piece, so the dashes stand out from the streets behind: white, or a wide red
            edge where this profile can't use the piece. */}
        {plan.route_pieces.map((piece, i) => (
          <Polyline
            key={`edge-${i}`}
            positions={piece.line}
            pathOptions={
              piece.cannot_use.length > 0
                ? { color: CANNOT_USE.color, weight: 16, opacity: faded(piece.leg) ? 0.25 : 0.9 }
                : { color: '#ffffff', weight: 10, opacity: faded(piece.leg) ? 0.25 : 0.9 }
            }
            interactive={false}
          />
        ))}
        {plan.route_pieces.map((piece, i) => {
          const grade = GRADES[piece.grade]
          return (
            <Polyline
              key={`piece-${i}`}
              positions={piece.line}
              pathOptions={{
                color: grade.color,
                weight: 6,
                opacity: faded(piece.leg) ? 0.3 : 1,
                dashArray: grade.dash,
                lineCap: grade.dash ? 'butt' : 'round',
              }}
            >
              <Popup>
                <strong>{piece.name}</strong> (leg {piece.leg})
                <br />
                {piece.cannot_use.map((what) => (
                  <p key={what} className="piece-cannot-use">
                    {CANNOT_USE.icon} You can't use this: {what}
                  </p>
                ))}
                {grade.icon} {grade.label}
                {piece.notes.length > 0 && (
                  <ul className="piece-notes">
                    {piece.notes.map((note) => (
                      <li key={note}>{note}</li>
                    ))}
                  </ul>
                )}
              </Popup>
            </Polyline>
          )
        })}
        <FitTo points={legPoints ?? points} />
        <StartMarker at={plan.start} />
        {plan.stops.map((stop, i) => (
          <CircleMarker
            key={`${stop.name}-${stop.arrive}`}
            center={[stop.lat, stop.lon]}
            radius={12}
            pathOptions={{ color: '#ffffff', weight: 3, fillColor: '#0b57d0', fillOpacity: 1 }}
            eventHandlers={{ click: () => onOpenVenue(stop.venue_id) }}
          >
            <Tooltip direction="center" permanent className="stop-label">
              {i + 1}
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>
      <RouteKey showCannotUse={plan.route_pieces.some((p) => p.cannot_use.length > 0)} />
    </section>
  )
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
