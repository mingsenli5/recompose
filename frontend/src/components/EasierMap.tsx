import 'leaflet/dist/leaflet.css'
import { useEffect, useMemo } from 'react'
import { CircleMarker, MapContainer, Polyline, TileLayer, Tooltip, useMap } from 'react-leaflet'
import { CANNOT_USE, EASIER_OTHER, ORDINARY, STEEPNESS } from '../grades'
import type { Plan } from '../services/plan/types'
import { StopPins, WarningMarkers } from './MapMarkers'
import { EndMarker, StartMarker } from './StartPicker'
import { WalkDots, type WalkLine } from './WalkDots'

// One easier option on the map: the day with an easier place instead of one stop.
export type MapOption = {
  id: string // the stop it replaces
  name: string // the easier place
  plan: Plan
  at: [number, number] // where the easier place is
  replaced: { name: string; lat: number; lon: number }
}

// The Easier options map. Your route now is a dashed grey line (like the ordinary shortest way on Your route).
// Every easier option is on the map: the chosen one coloured by steepness, piece by piece, with a red edge and a
// numbered ⚠ where you can't go on your own, and a hollow pin on the place it replaces; the others as plain
// purple lines with a pin on their easier place. Tap another option's line or pin to choose it.
// With nothing chosen (no easier options), your route now is coloured by steepness instead.
// walk: while the demo walk runs, a dot per route (your plan, and each option), `walked` metres along.
export function EasierMap({ current, options, chosen, onChoose, onOpenVenue, walk }: {
  current: Plan
  options: MapOption[]
  chosen: MapOption | null
  onChoose: (id: string) => void
  onOpenVenue: (venueId: string) => void
  walk: { lines: WalkLine[]; walked: number } | null
}) {
  const shown = chosen?.plan ?? current
  const points = useMemo(
    (): [number, number][] => [...current.route, ...options.flatMap((o) => o.plan.route)],
    [current, options],
  )
  return (
    <MapContainer bounds={points} boundsOptions={{ padding: [24, 24] }} zoomSnap={0.25} scrollWheelZoom className="easier-map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {chosen && (
        <Polyline
          positions={current.route}
          pathOptions={{ color: ORDINARY.color, weight: ORDINARY.weight, dashArray: ORDINARY.dash, opacity: 0.9 }}
          interactive={false}
        />
      )}
      {options
        .filter((o) => o !== chosen)
        .map((o) => (
          <Polyline
            key={`other-${o.id}`}
            positions={o.plan.route}
            pathOptions={{ color: EASIER_OTHER, weight: 6, opacity: 0.55 }}
            eventHandlers={{ click: () => onChoose(o.id) }}
          >
            <Tooltip sticky>Instead of {o.replaced.name}: {o.name} (tap to see it)</Tooltip>
          </Polyline>
        ))}
      {shown.route_pieces.map((piece, i) => (
        <Polyline
          key={`edge-${i}`}
          positions={piece.line}
          pathOptions={{
            color: piece.cannot_use.length ? CANNOT_USE.color : '#ffffff',
            weight: STEEPNESS[piece.steepness].weight - 1 + (piece.cannot_use.length ? 10 : 4),
            opacity: 0.9,
          }}
          interactive={false}
        />
      ))}
      {shown.route_pieces.map((piece, i) => {
        const steep = STEEPNESS[piece.steepness]
        return (
          <Polyline
            key={`piece-${i}`}
            positions={piece.line}
            pathOptions={{ color: steep.color, weight: steep.weight - 1, dashArray: steep.dash, lineCap: steep.dash ? 'butt' : 'round' }}
            interactive={false}
          />
        )
      })}
      {options
        .filter((o) => o !== chosen)
        .map((o) => (
          <CircleMarker
            key={`pin-${o.id}`}
            center={o.at}
            radius={9}
            pathOptions={{ color: '#ffffff', weight: 2, fillColor: EASIER_OTHER, fillOpacity: 1 }}
            bubblingMouseEvents={false}
            eventHandlers={{ click: () => onChoose(o.id) }}
          >
            <Tooltip direction="top">
              {o.name}, instead of {o.replaced.name} (tap to see it)
            </Tooltip>
          </CircleMarker>
        ))}
      {chosen && (
        <CircleMarker
          center={[chosen.replaced.lat, chosen.replaced.lon]}
          radius={11}
          pathOptions={{ color: '#57606a', weight: 3, dashArray: '3 3', fillColor: '#ffffff', fillOpacity: 0.9 }}
        >
          <Tooltip direction="top" permanent>
            Instead of {chosen.replaced.name}
          </Tooltip>
        </CircleMarker>
      )}
      <WarningMarkers warnings={shown.warnings} showLabels={false} />
      <StartMarker at={shown.start} />
      {shown.route.length > 0 && <EndMarker at={shown.route[shown.route.length - 1]} />}
      <StopPins plan={shown} onOpenVenue={onOpenVenue} showLabels={false} />
      <FitTo points={points} />
      {walk && <WalkDots lines={walk.lines} walked={walk.walked} />}
    </MapContainer>
  )
}

// Zooms to these points whenever they change (a different set of options).
function FitTo({ points }: { points: [number, number][] }) {
  const map = useMap()
  useEffect(() => {
    if (points.length > 0) map.fitBounds(points, { padding: [24, 24] })
  }, [map, points])
  return null
}
