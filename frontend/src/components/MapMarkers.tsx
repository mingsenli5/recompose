import { useQuery } from '@tanstack/react-query'
import L from 'leaflet'
import { CircleMarker, Marker, Popup, Tooltip } from 'react-leaflet'
import { BAND_LABELS } from '../bands'
import { crossingHTML, POINT_LEVEL } from '../grades'
import { BENCHES_WITHIN_M, TOILETS_WITHIN_M } from '../mapLayers'
import { facilitiesAPI } from '../services/facilities/api'
import type { MapPoint, MapWarning, Plan } from '../services/plan/types'

// The markers on the plan map, each a small piece: stops, warnings, crossings and kerbs, benches, toilets.
// Words come from the back end; markers use a shape or symbol as well as colour.

const escape = (text: string) =>
  text.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c] ?? c)

// The stops: a numbered pin, tap for details. Zoomed in, the place's name and its score from the breakdown
// show next to it; zoomed out, only the number (the names are under "Your day").
export function StopPins({ plan, onOpenVenue, showLabels }: {
  plan: Plan
  onOpenVenue: (venueId: string) => void
  showLabels: boolean
}) {
  return plan.stops.map((stop, i) => {
    const part = plan.score.parts.find((p) => p.venue_id === stop.venue_id)
    const score = !part || part.percent === null || part.band === null ? 'not known' : `${part.percent}% · ${BAND_LABELS[part.band]}`
    const label = showLabels ? `<span>${escape(stop.name)}: ${escape(score)}</span>` : ''
    const icon = L.divIcon({
      className: '',
      html: `<span class="stop-pin band-${part?.band ?? 'unknown'}"><b>${i + 1}</b>${label}</span>`,
      iconSize: [34, 34],
      iconAnchor: [17, 17],
    })
    return (
      <Marker
        key={stop.venue_id + i}
        position={[stop.lat, stop.lon]}
        icon={icon}
        zIndexOffset={1000} // stops stay on top of warnings and other markers
        eventHandlers={{ click: () => onOpenVenue(stop.venue_id) }}
        title={`Stop ${i + 1}: ${stop.name}, ${score}`}
      />
    )
  })
}

// Places this profile can't use: a numbered red ⚠ for each street, in walking order (the same numbers as
// "Along the route" beside the map). Zoomed in, each one's label shows next to it.
export function WarningMarkers({ warnings, showLabels }: { warnings: MapWarning[]; showLabels: boolean }) {
  return warnings.map((warning, i) => {
    const icon = L.divIcon({
      className: '',
      html: `<span class="warning-pin"><b>⚠ ${i + 1}</b>${showLabels ? `<span>${escape(warning.label)}</span>` : ''}</span>`,
      iconSize: [40, 24],
      iconAnchor: [20, 12],
    })
    return (
      <Marker key={warning.label} position={[warning.lat, warning.lon]} icon={icon} zIndexOffset={500}>
        <Popup>
          ⚠ {i + 1}. You can't use this: {warning.label}
        </Popup>
      </Marker>
    )
  })
}

// Crossings, kerbs and barriers on the route: a zebra-crossing icon in a ring coloured by the back end's
// level (green fine, amber take care, grey nothing mapped, with a "?"), so it never looks like a warning.
export function PointMarkers({ points }: { points: MapPoint[] }) {
  return points.map((point, i) => (
    <Marker key={`${point.lat}-${point.lon}-${i}`} position={[point.lat, point.lon]} icon={crossingIcon(point.level)}>
      <Popup>
        {point.label} ({POINT_LEVEL[point.level].words})
      </Popup>
    </Marker>
  ))
}

const crossingIcon = (level: MapPoint['level']) =>
  L.divIcon({ className: '', html: crossingHTML(level), iconSize: [22, 22], iconAnchor: [11, 11] })

// Benches within 50 m of the route: small brown dots.
export function BenchMarkers({ line }: { line: [number, number][] }) {
  const benches = useQuery({
    queryKey: ['facilities', 'bench', BENCHES_WITHIN_M, line],
    queryFn: () => facilitiesAPI.nearRoute(line, BENCHES_WITHIN_M, 'bench'),
  })
  return (benches.data ?? []).map(({ facility }, i) => (
    <CircleMarker
      key={`${facility.lat}-${facility.lon}-${i}`}
      center={[facility.lat, facility.lon]}
      radius={4}
      pathOptions={{ color: '#ffffff', weight: 1, fillColor: '#7d4e24', fillOpacity: 1 }}
    >
      <Tooltip>Bench</Tooltip>
    </CircleMarker>
  ))
}

// Toilets within 200 m of the route, with whether a wheelchair user can use them (or not known).
export function ToiletMarkers({ line }: { line: [number, number][] }) {
  const toilets = useQuery({
    queryKey: ['facilities', 'toilets', TOILETS_WITHIN_M, line],
    queryFn: () => facilitiesAPI.nearRoute(line, TOILETS_WITHIN_M, 'toilets'),
  })
  return (toilets.data ?? []).map(({ facility, distance_m }, i) => {
    const access = facility.wheelchair === 'yes' ? 'wheelchair accessible' : facility.wheelchair === null ? 'access not known' : `wheelchair: ${facility.wheelchair}`
    const icon = L.divIcon({
      className: '',
      html: `<span class="toilet-pin${facility.wheelchair === 'yes' ? ' accessible' : ''}">🚻</span>`,
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    })
    return (
      <Marker key={`${facility.lat}-${facility.lon}-${i}`} position={[facility.lat, facility.lon]} icon={icon}>
        <Popup>
          Toilets{facility.name ? `: ${facility.name}` : ''} · {access} · {Math.round(distance_m)} m from the route
        </Popup>
      </Marker>
    )
  })
}
