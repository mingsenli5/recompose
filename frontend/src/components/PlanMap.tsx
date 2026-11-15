import 'leaflet/dist/leaflet.css'
import { CircleMarker, MapContainer, Polyline, TileLayer, Tooltip } from 'react-leaflet'
import type { Plan } from '../services/plan/types'
import { StartMarker } from './StartPicker'

// The route line and numbered stops on an OpenStreetMap map.
// Circle markers are used instead of Leaflet's pin images, which often go missing in Vite builds.
export function PlanMap({ plan }: { plan: Plan }) {
  const points: [number, number][] = [plan.start, ...plan.route, ...plan.stops.map((s): [number, number] => [s.lat, s.lon])]

  return (
    <section aria-label="Map of the route. The same stops are listed under Your day.">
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
        <Polyline positions={plan.route} pathOptions={{ color: '#0b57d0', weight: 6, opacity: 0.8 }} />
        <StartMarker at={plan.start} />
        {plan.stops.map((stop, i) => (
          <CircleMarker
            key={`${stop.name}-${stop.arrive}`}
            center={[stop.lat, stop.lon]}
            radius={12}
            pathOptions={{ color: '#ffffff', weight: 3, fillColor: '#0b57d0', fillOpacity: 1 }}
          >
            <Tooltip direction="center" permanent className="stop-label">
              {i + 1}
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>
    </section>
  )
}
