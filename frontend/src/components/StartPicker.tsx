import 'leaflet/dist/leaflet.css'
import { BaseTiles } from './BaseTiles'
import { useQuery } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { CircleMarker, MapContainer, Polygon, Tooltip, useMapEvents } from 'react-leaflet'
import { areaAPI } from '../services/area/api'
import { VenueDetails } from './VenueDetails'
import { VenuePins, VenuePinsKey } from './VenuePins'

type LatLon = [number, number]

// Where the day starts: a tap on the map, or the phone's location. Kept only while the page is open
// (never saved): a location is more sensitive than a profile. The back end decides whether a start is
// inside the area we cover; this map only draws the outline it sends.
// To go straight somewhere without typing a request: switch taps to "End" and tap the map, then Go; or tap a
// place's pin and choose "Go here". Both are planned by code (onGo), not by Gemini.
export function StartPicker({ value, onChange, end, onEnd, onGo, going, children }: {
  value: LatLon | null
  onChange: (start: LatLon) => void
  end: LatLon | null
  onEnd: (end: LatLon | null) => void
  onGo: (to: { end: LatLon } | { venueId: string }) => void
  going: boolean
  children?: ReactNode // problems with Go, shown by its button
}) {
  const area = useQuery({ queryKey: ['area'], queryFn: areaAPI.getArea })
  const [locationProblem, setLocationProblem] = useState<string | null>(null)
  const [tapSets, setTapSets] = useState<'start' | 'end'>('start')
  // A place opened from its pin on this map (a venue id), or null.
  const [openVenue, setOpenVenue] = useState<string | null>(null)

  function askForLocation() {
    setLocationProblem(null)
    // Browsers only share a location with https pages or localhost.
    if (!window.isSecureContext || !navigator.geolocation) {
      setLocationProblem("Your browser won't share your location on this page. Please tap the map instead.")
      return
    }
    navigator.geolocation.getCurrentPosition(
      (position) => onChange([position.coords.latitude, position.coords.longitude]),
      () => setLocationProblem("Your location wasn't shared. Please tap the map instead."),
      { enableHighAccuracy: true, timeout: 10_000 },
    )
  }

  return (
    <div className="start-picker">
      <ul className="start-howto">
        <li>
          <strong>Tap the map</strong> to set your start (inside the blue outline: the part of Durham we cover), or{' '}
          <button type="button" className="link-button" onClick={askForLocation}>
            use my location
          </button>
          .
        </li>
        <li>
          <strong>Tap a pin</strong> for that place's details, or <strong>Go here</strong> to go straight there.
        </li>
        <li>
          <strong>Going to any other point?</strong> Switch taps to <strong>End</strong>, tap the map, then{' '}
          <strong>Go</strong>.
        </li>
      </ul>
      {locationProblem && (
        <p className="error" role="alert">
          {locationProblem}
        </p>
      )}
      <div className="tap-sets" role="radiogroup" aria-label="Tapping the map sets">
        <span>Tapping the map sets:</span>
        {(['start', 'end'] as const).map((which) => (
          <button key={which} type="button" role="radio" aria-checked={tapSets === which}
            className={tapSets === which ? 'active' : ''} onClick={() => setTapSets(which)}>
            <span className={`tap-dot tap-dot-${which}`} aria-hidden="true" />
            {which === 'start' ? 'Start' : 'End'}
          </button>
        ))}
      </div>
      {area.isError && <p className="error">{area.error.message}</p>}
      {area.data && (
        <div className="big-map">
          <MapContainer
            bounds={area.data.outline}
            // Zoom in quarter steps, so the outlined area fills the big map instead of leaving countryside round it.
            zoomSnap={0.25}
            scrollWheelZoom // scroll (or pinch) on the map to zoom in and out
            className="start-map"
          >
            <BaseTiles />
            <Polygon positions={area.data.outline} pathOptions={{ color: '#0b57d0', weight: 2, fill: false }} />
            <TapToChoose onChange={(at) => (tapSets === 'start' ? onChange(at) : onEnd(at))} />
            <VenuePins onOpenVenue={setOpenVenue} onGo={(venueId) => onGo({ venueId })} />
            {value && <StartMarker at={value} />}
            {end && <EndMarker at={end} />}
          </MapContainer>
          <VenuePinsKey />
        </div>
      )}
      <div className="start-go">
        <ul className="start-status" aria-live="polite">
          <li className={value ? 'set' : ''}>
            <span className="tap-dot tap-dot-start" aria-hidden="true" />
            Start: {value ? 'chosen' : 'not chosen yet'}
          </li>
          <li className={end ? 'set' : ''}>
            <span className="tap-dot tap-dot-end" aria-hidden="true" />
            End: {end ? 'chosen' : 'none (optional)'}
          </li>
        </ul>
        {end && (
          <>
            <button type="button" className="places-primary" disabled={going} onClick={() => onGo({ end })}>
              {going ? 'Finding the way…' : 'Go: from start to end'}
            </button>
            <button type="button" onClick={() => onEnd(null)}>
              Clear the end
            </button>
          </>
        )}
      </div>
      {children}
      {openVenue && <VenueDetails venueId={openVenue} onClose={() => setOpenVenue(null)} />}
    </div>
  )
}

function TapToChoose({ onChange }: { onChange: (start: LatLon) => void }) {
  useMapEvents({ click: (e) => onChange([e.latlng.lat, e.latlng.lng]) })
  return null
}

// The start, drawn the same way on the start map and the plan map.
export function StartMarker({ at }: { at: LatLon }) {
  return (
    <CircleMarker
      center={at}
      radius={10}
      pathOptions={{ color: '#ffffff', weight: 3, fillColor: '#1a7f37', fillOpacity: 1 }}
    >
      <Tooltip direction="top" permanent>
        Start
      </Tooltip>
    </CircleMarker>
  )
}

// The end of the route on the plan map: drawn like the start, but dark, with its label below so it
// doesn't cover the last stop's pin and name.
export function EndMarker({ at, label = 'End' }: { at: LatLon; label?: string }) {
  return (
    <CircleMarker
      center={at}
      radius={10}
      pathOptions={{ color: '#ffffff', weight: 3, fillColor: '#1f2328', fillOpacity: 1 }}
    >
      <Tooltip direction="bottom" offset={[0, 10]} permanent>
        {label}
      </Tooltip>
    </CircleMarker>
  )
}
