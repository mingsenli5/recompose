import 'leaflet/dist/leaflet.css'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { CircleMarker, MapContainer, Polygon, TileLayer, Tooltip, useMapEvents } from 'react-leaflet'
import { areaAPI } from '../services/area/api'
import { VenueDetails } from './VenueDetails'
import { VenuePins, VenuePinsKey } from './VenuePins'

type LatLon = [number, number]

// Where the day starts: a tap on the map, or the phone's location. Kept only while the page is open
// (never saved): a location is more sensitive than a profile. The back end decides whether a start is
// inside the area we cover; this map only draws the outline it sends.
// To go straight somewhere without typing a request: switch taps to "End" and tap the map, then Go; or tap a
// place's pin and choose "Go here". Both are planned by code (onGo), not by Gemini.
export function StartPicker({ value, onChange, end, onEnd, onGo, going }: {
  value: LatLon | null
  onChange: (start: LatLon) => void
  end: LatLon | null
  onEnd: (end: LatLon | null) => void
  onGo: (to: { end: LatLon } | { venueId: string }) => void
  going: boolean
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
    <fieldset className="start-picker">
      <legend>2. Where are you starting from?</legend>
      <button type="button" onClick={askForLocation}>
        Use my location
      </button>
      {locationProblem && (
        <p className="error" role="alert">
          {locationProblem}
        </p>
      )}
      <p className="hint">
        Or tap the map. The outlined area is the part of Durham we cover; the pins are the places we can plan with
        (tap one for its details, or <strong>Go here</strong> to go straight there). To go straight to any point,
        switch to <strong>End</strong>, tap the map, then <strong>Go</strong>.
      </p>
      <div className="tap-sets" role="radiogroup" aria-label="Tapping the map sets">
        <span>Tapping the map sets:</span>
        {(['start', 'end'] as const).map((which) => (
          <button key={which} type="button" role="radio" aria-checked={tapSets === which}
            className={tapSets === which ? 'active' : ''} onClick={() => setTapSets(which)}>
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
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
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
        <p className="start-status" aria-live="polite">
          {value ? 'Start chosen.' : 'No start chosen yet.'} {end ? 'End chosen.' : ''}
        </p>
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
      {openVenue && <VenueDetails venueId={openVenue} onClose={() => setOpenVenue(null)} />}
    </fieldset>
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
