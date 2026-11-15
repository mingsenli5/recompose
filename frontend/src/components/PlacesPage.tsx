import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { MapContainer, Polygon, TileLayer, useMapEvents } from 'react-leaflet'
import { placeStatus, RESULT_CLASS, usePlaceActions } from '../placeActions'
import { areaAPI } from '../services/area/api'
import { venuesAPI } from '../services/venues/api'
import { venuesQueries } from '../services/venues/queries'
import { ADDED_ON_PAGE, type Venue } from '../services/venues/types'
import { PlacePopup } from './PlacePopup'
import { EndMarker } from './StartPicker'
import { VenueDetails } from './VenueDetails'
import { TYPE_WORDS } from '../venueTypes'
import { VenuePins, VenuePinsKey } from './VenuePins'

type LatLon = [number, number]

// Feature 18: add a place, choose where it is, add or delete its photos (Gemini checks them all together),
// delete places, and reset to the defaults. Folded away under the planner. The big map does both jobs: tap
// the map to choose where a new place is, or tap a pin to manage that place in its window. Every change is
// kept on the server until "Reset to defaults"; anyone who can open the app can make them.
export function PlacesPage() {
  const [open, setOpen] = useState<string | null>(null)
  const [at, setAt] = useState<LatLon | null>(null)
  return (
    <details className="places-page big-map">
      <summary>Places: add or remove places</summary>
      <div className="places-column">
        <AddPlace at={at} onAdded={() => setAt(null)} onChoose={setAt} />
      </div>
      <PlaceMap at={at} onChoose={setAt} onDetails={setOpen} />
      <div className="places-column">
        <PlaceList onDetails={setOpen} />
      </div>
      {open && <VenueDetails venueId={open} onClose={() => setOpen(null)} />}
    </details>
  )
}

function AddPlace({ at, onChoose, onAdded }: { at: LatLon | null; onChoose: (at: LatLon) => void; onAdded: () => void }) {
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [type, setType] = useState<Venue['type']>('library')
  const [locationProblem, setLocationProblem] = useState<string | null>(null)
  const add = useMutation({
    mutationFn: venuesAPI.addVenue,
    onSuccess: () => {
      setName('')
      onAdded()
      queryClient.invalidateQueries({ queryKey: venuesQueries.all() })
    },
  })

  function useMyLocation() {
    setLocationProblem(null)
    if (!window.isSecureContext || !navigator.geolocation) {
      setLocationProblem("Your browser won't share your location on this page. Please tap the map instead.")
      return
    }
    navigator.geolocation.getCurrentPosition(
      (position) => onChoose([position.coords.latitude, position.coords.longitude]),
      () => setLocationProblem("Your location wasn't shared. Please tap the map instead."),
      { enableHighAccuracy: true, timeout: 10_000 },
    )
  }

  return (
    <form
      className="places-add"
      onSubmit={(e) => {
        e.preventDefault()
        if (name.trim() && at) add.mutate({ name: name.trim(), type, lat: at[0], lon: at[1] })
      }}
    >
      <h3>Add a place</h3>
      <label>
        Name
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Teaching and Learning Centre" />
      </label>
      <label>
        Kind of place
        <select value={type} onChange={(e) => setType(e.target.value as Venue['type'])}>
          {Object.entries(TYPE_WORDS).map(([id, label]) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <p className="places-where">
        Where is it?{' '}
        <button type="button" onClick={useMyLocation}>
          Use my location
        </button>{' '}
        or tap the map below. {at ? <strong>Location chosen.</strong> : 'No location chosen yet.'}
      </p>
      {locationProblem && (
        <p className="error" role="alert">
          {locationProblem}
        </p>
      )}
      <button type="submit" className="places-primary" disabled={!name.trim() || !at || add.isPending}>
        {add.isPending ? 'Adding…' : 'Add place'}
      </button>
      {add.isError && (
        <p className="error" role="alert">
          {add.error.message}
        </p>
      )}
      {add.isSuccess && (
        <p className="places-done" role="status">
          Added <strong>{add.data.name}</strong>. It's "not known" until it has photos: tap its pin on the map to add some.
        </p>
      )}
    </form>
  )
}

function PlaceMap({ at, onChoose, onDetails }: {
  at: LatLon | null
  onChoose: (at: LatLon) => void
  onDetails: (venueId: string) => void
}) {
  const area = useQuery({ queryKey: ['area'], queryFn: areaAPI.getArea })
  if (!area.data) return null
  return (
    <div className="places-map-block">
      <p className="hint">Tap the map to choose where a new place is, or tap a pin to add or delete its photos, or delete it.</p>
      <MapContainer bounds={area.data.outline} zoomSnap={0.25} scrollWheelZoom className="places-map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Polygon positions={area.data.outline} pathOptions={{ color: '#0b57d0', weight: 2, fill: false }} />
        <TapToChoose onChoose={onChoose} />
        <VenuePins onOpenVenue={onDetails} popup={(venue) => <PlacePopup venue={venue} onDetails={() => onDetails(venue.id)} />} />
        {at && <EndMarker at={at} label="New place" />}
      </MapContainer>
      <VenuePinsKey />
    </div>
  )
}

function TapToChoose({ onChoose }: { onChoose: (at: LatLon) => void }) {
  useMapEvents({ click: (e) => onChoose([e.latlng.lat, e.latlng.lng]) })
  return null
}

// The same places as a list (the way in without the map, e.g. with a screen reader), and Reset to defaults.
function PlaceList({ onDetails }: { onDetails: (venueId: string) => void }) {
  const venues = useQuery(venuesQueries.list())
  const queryClient = useQueryClient()
  const reset = useMutation({
    mutationFn: venuesAPI.reset,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: venuesQueries.all() }),
  })
  const all = venues.data ?? []
  const added = all.filter((v) => v.osm === ADDED_ON_PAGE)
  return (
    <section className="places-list" aria-labelledby="places-list-heading">
      <h3 id="places-list-heading">The places ({all.length})</h3>
      <p className="hint">To add or delete a place's photos, tap its pin on the map above.</p>
      {added.length > 0 && (
        <ul className="places-added">
          {added.map((v) => (
            <AddedPlace key={v.id} venue={v} onDetails={() => onDetails(v.id)} />
          ))}
        </ul>
      )}
      <ul className="places-rows">
        {all
          .filter((v) => v.osm !== ADDED_ON_PAGE)
          .map((v) => (
            <PlaceRow key={v.id} venue={v} onDetails={() => onDetails(v.id)} />
          ))}
      </ul>
      <button
        type="button"
        className="places-reset"
        disabled={reset.isPending}
        onClick={() => {
          if (window.confirm('Reset to the defaults? Every place added here, its photos and every deletion will be gone.'))
            reset.mutate()
        }}
      >
        Reset to defaults
      </button>
      {reset.isSuccess && <p role="status">Back to the defaults: {reset.data.venues} places.</p>}
    </section>
  )
}

function PlaceRow({ venue, onDetails }: { venue: Venue; onDetails: () => void }) {
  const act = usePlaceActions(venue)
  return (
    <li>
      <span className="places-name">
        <strong>{venue.name}</strong> · {TYPE_WORDS[venue.type]} · {placeStatus(venue)}
      </span>
      <button type="button" onClick={onDetails}>
        Details<span className="visually-hidden"> about {venue.name}</span>
      </button>
      <button
        type="button"
        className="places-delete"
        disabled={act.remove.isPending}
        onClick={() => window.confirm(`Delete ${venue.name}? (Reset to defaults brings it back.)`) && act.remove.mutate()}
      >
        Delete<span className="visually-hidden"> {venue.name}</span>
      </button>
    </li>
  )
}

// A place added here, in the list: add photos, ask Gemini again, use the TLC's ready-made result, or delete.
// (Photos can also be deleted one by one from its pin's window on the map.)
function AddedPlace({ venue, onDetails }: { venue: Venue; onDetails: () => void }) {
  const act = usePlaceActions(venue)
  const problems = venue.checklist?.problems.length ?? 0
  return (
    <li className="places-added-card">
      <p className="places-name">
        <strong>{venue.name}</strong> · added here · {placeStatus(venue)}
        {venue.checklist && ` · ${problems} problem${problems === 1 ? '' : 's'} boxed`}
      </p>
      <div className="places-actions">
        <label className="places-primary places-upload">
          {act.busy ? 'Gemini is looking at the photos…' : 'Add photos'}
          <input
            type="file"
            accept="image/*"
            multiple
            disabled={act.busy}
            onChange={(e) => {
              const files = [...(e.target.files ?? [])]
              if (files.length) act.upload.mutate(files)
              e.target.value = ''
            }}
          />
        </label>
        {venue.photos.length > 0 && !venue.checklist && (
          <button type="button" disabled={act.busy} onClick={() => act.again.mutate()}>
            Ask Gemini again
          </button>
        )}
        <button type="button" onClick={onDetails}>
          Details
        </button>
        <button type="button" disabled={act.backup.isPending} onClick={() => act.backup.mutate()}>
          Use the TLC's ready-made result
        </button>
        <button
          type="button"
          className="places-delete"
          onClick={() => window.confirm(`Delete ${venue.name} and its photos?`) && act.remove.mutate()}
        >
          Delete
        </button>
      </div>
      {act.busy && <p className="hint">This takes up to half a minute: Gemini looks at all the photos together.</p>}
      {act.result && (
        <p className={RESULT_CLASS[act.result.gemini]} role="status">
          {act.result.message}
        </p>
      )}
      {act.backup.isSuccess && (
        <p className="places-note" role="status">
          Loaded the TLC's ready-made result: photos and checklist made earlier (filled by Gemini, checked by an AI review),
          not live.
        </p>
      )}
      {act.error && (
        <p className="error" role="alert">
          {act.error}
        </p>
      )}
    </li>
  )
}
