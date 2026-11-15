import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { MapContainer, Polygon, TileLayer, useMapEvents } from 'react-leaflet'
import { areaAPI } from '../services/area/api'
import { venuesAPI } from '../services/venues/api'
import { venuesQueries } from '../services/venues/queries'
import { ADDED_ON_PAGE, type PhotoCheck, type Venue } from '../services/venues/types'
import { EndMarker } from './StartPicker'
import { VenueDetails } from './VenueDetails'

type LatLon = [number, number]

const TYPES: { id: Venue['type']; label: string }[] = [
  { id: 'cafe', label: 'Café' }, { id: 'food', label: 'Food' }, { id: 'attraction', label: 'Attraction' },
  { id: 'library', label: 'Library or study space' }, { id: 'shop', label: 'Shop' }, { id: 'station', label: 'Station' },
]

// Feature 18: add a place, choose where it is, add photos (Gemini fills its checklist and boxes the problems),
// delete places, and reset to the defaults. Folded away under the planner. Every change is kept on the server
// until "Reset to defaults"; anyone who can open the app can make them.
export function PlacesPage() {
  return (
    <details className="places-page">
      <summary>Places: add or remove places (team)</summary>
      <AddPlace />
      <PlaceList />
    </details>
  )
}

function useRefresh() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: venuesQueries.all() })
}

function AddPlace() {
  const refresh = useRefresh()
  const [name, setName] = useState('')
  const [type, setType] = useState<Venue['type']>('library')
  const [at, setAt] = useState<LatLon | null>(null)
  const [locationProblem, setLocationProblem] = useState<string | null>(null)
  const add = useMutation({
    mutationFn: venuesAPI.addVenue,
    onSuccess: () => {
      setName('')
      setAt(null)
      refresh()
    },
  })

  function useMyLocation() {
    setLocationProblem(null)
    if (!window.isSecureContext || !navigator.geolocation) {
      setLocationProblem("Your browser won't share your location on this page. Please tap the map instead.")
      return
    }
    navigator.geolocation.getCurrentPosition(
      (position) => setAt([position.coords.latitude, position.coords.longitude]),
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
          {TYPES.map((t) => (
            <option key={t.id} value={t.id}>
              {t.label}
            </option>
          ))}
        </select>
      </label>
      <p className="places-where">
        Where is it?{' '}
        <button type="button" onClick={useMyLocation}>
          Use my location
        </button>{' '}
        or tap the map. {at ? <strong>Location chosen.</strong> : 'No location chosen yet.'}
      </p>
      {locationProblem && (
        <p className="error" role="alert">
          {locationProblem}
        </p>
      )}
      <PlaceMap at={at} onChoose={setAt} />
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
          Added <strong>{add.data.name}</strong>. It's "not known" until it has photos: add some below.
        </p>
      )}
    </form>
  )
}

function PlaceMap({ at, onChoose }: { at: LatLon | null; onChoose: (at: LatLon) => void }) {
  const area = useQuery({ queryKey: ['area'], queryFn: areaAPI.getArea })
  if (!area.data) return null
  return (
    <MapContainer bounds={area.data.outline} zoomSnap={0.25} scrollWheelZoom className="places-map">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Polygon positions={area.data.outline} pathOptions={{ color: '#0b57d0', weight: 2, fill: false }} />
      <TapToChoose onChoose={onChoose} />
      {at && <EndMarker at={at} label="Here" />}
    </MapContainer>
  )
}

function TapToChoose({ onChoose }: { onChoose: (at: LatLon) => void }) {
  useMapEvents({ click: (e) => onChoose([e.latlng.lat, e.latlng.lng]) })
  return null
}

function PlaceList() {
  const venues = useQuery(venuesQueries.list())
  const refresh = useRefresh()
  const [open, setOpen] = useState<string | null>(null)
  const reset = useMutation({ mutationFn: venuesAPI.reset, onSuccess: refresh })
  const all = venues.data ?? []
  const added = all.filter((v) => v.osm === ADDED_ON_PAGE)
  return (
    <section className="places-list" aria-labelledby="places-list-heading">
      <h3 id="places-list-heading">The places ({all.length})</h3>
      {added.length > 0 && (
        <ul className="places-added">
          {added.map((v) => (
            <AddedPlace key={v.id} venue={v} onDetails={() => setOpen(v.id)} />
          ))}
        </ul>
      )}
      <ul className="places-rows">
        {all
          .filter((v) => v.osm !== ADDED_ON_PAGE)
          .map((v) => (
            <PlaceRow key={v.id} venue={v} onDetails={() => setOpen(v.id)} />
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
      {open && <VenueDetails venueId={open} onClose={() => setOpen(null)} />}
    </section>
  )
}

function status(v: Venue) {
  if (!v.checklist) return v.photos.length ? 'Photos not checked yet' : 'Not known: no photo yet'
  return v.checklist.checked_by ? 'Checked from photos' : 'Filled in by Gemini, not checked yet'
}

function PlaceRow({ venue, onDetails }: { venue: Venue; onDetails: () => void }) {
  const refresh = useRefresh()
  const remove = useMutation({ mutationFn: () => venuesAPI.deleteVenue(venue.id), onSuccess: refresh })
  return (
    <li>
      <span className="places-name">
        <strong>{venue.name}</strong> · {TYPES.find((t) => t.id === venue.type)?.label} · {status(venue)}
      </span>
      <button type="button" onClick={onDetails}>
        Details<span className="visually-hidden"> about {venue.name}</span>
      </button>
      <button
        type="button"
        className="places-delete"
        disabled={remove.isPending}
        onClick={() => window.confirm(`Delete ${venue.name}? (Reset to defaults brings it back.)`) && remove.mutate()}
      >
        Delete<span className="visually-hidden"> {venue.name}</span>
      </button>
    </li>
  )
}

// A place added here: add photos (Gemini fills the checklist), ask again if it failed, or use the TLC's
// ready-made result as a backup.
function AddedPlace({ venue, onDetails }: { venue: Venue; onDetails: () => void }) {
  const refresh = useRefresh()
  const [result, setResult] = useState<PhotoCheck | null>(null)
  const upload = useMutation({ mutationFn: (files: File[]) => venuesAPI.addPhotos(venue.id, files), onSuccess: (r) => { setResult(r); refresh() } })
  const again = useMutation({ mutationFn: () => venuesAPI.checkAgain(venue.id), onSuccess: (r) => { setResult(r); refresh() } })
  const backup = useMutation({ mutationFn: () => venuesAPI.useBackup(venue.id), onSuccess: () => { setResult(null); refresh() } })
  const remove = useMutation({ mutationFn: () => venuesAPI.deleteVenue(venue.id), onSuccess: refresh })
  const busy = upload.isPending || again.isPending
  const problems = venue.checklist?.problems.length ?? 0
  return (
    <li className="places-added-card">
      <p className="places-name">
        <strong>{venue.name}</strong> · added here · {status(venue)}
        {venue.checklist && ` · ${problems} problem${problems === 1 ? '' : 's'} boxed`}
      </p>
      <div className="places-actions">
        <label className="places-primary places-upload">
          {busy ? 'Gemini is looking at the photos…' : 'Add photos'}
          <input
            type="file"
            accept="image/*"
            multiple
            disabled={busy}
            onChange={(e) => {
              const files = [...(e.target.files ?? [])]
              if (files.length) upload.mutate(files)
              e.target.value = ''
            }}
          />
        </label>
        {venue.photos.length > 0 && !venue.checklist && (
          <button type="button" disabled={busy} onClick={() => again.mutate()}>
            Ask Gemini again
          </button>
        )}
        <button type="button" onClick={onDetails}>
          Details
        </button>
        <button type="button" disabled={backup.isPending} onClick={() => backup.mutate()}>
          Use the TLC's ready-made result
        </button>
        <button
          type="button"
          className="places-delete"
          onClick={() => window.confirm(`Delete ${venue.name} and its photos?`) && remove.mutate()}
        >
          Delete
        </button>
      </div>
      {busy && <p className="hint">This takes about half a minute: Gemini looks at all the photos together.</p>}
      {result && (
        <p className={{ done: 'places-done', backup: 'places-note', failed: 'error' }[result.gemini]} role="status">
          {result.message}
        </p>
      )}
      {backup.isSuccess && (
        <p className="places-done" role="status">
          Loaded the TLC's ready-made result: photos and checklist made earlier (filled by Gemini, checked by an AI review),
          not live.
        </p>
      )}
      {[upload, again, backup, remove].map((m, i) =>
        m.isError ? (
          <p key={i} className="error" role="alert">
            {m.error.message}
          </p>
        ) : null,
      )}
    </li>
  )
}
