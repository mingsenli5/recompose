import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { CircleMarker, Popup } from 'react-leaflet'
import { venuesQueries } from '../services/venues/queries'
import type { Venue } from '../services/venues/types'
import { TYPE_WORDS } from '../venueTypes'

// The places we can plan with, as pins on a map: filled where we have a checklist from photos, hollow and
// grey where we have no photo (not known). Tapping a pin shows its name and a Details button.
// Pins don't pass their tap on to the map, so tapping one doesn't also choose the start there.
// popup: what the pin's window shows instead (the Places map uses it to manage the place).
// onGo: given on the first map, the window also has "Go here" (straight from the start to this place).
export function VenuePins({ onOpenVenue, popup, onGo }: {
  onOpenVenue: (venueId: string) => void
  popup?: (venue: Venue) => ReactNode
  onGo?: (venueId: string) => void
}) {
  const venues = useQuery(venuesQueries.list())
  if (!venues.data) return null
  return venues.data.map((venue) => {
    const checked = venue.checklist !== null
    return (
      <CircleMarker
        key={venue.id}
        center={[venue.lat, venue.lon]}
        radius={8}
        pathOptions={
          checked
            ? { color: '#ffffff', weight: 2, fillColor: '#6639ba', fillOpacity: 1 }
            : { color: '#57606a', weight: 2, dashArray: '3 3', fillColor: '#ffffff', fillOpacity: 0.9 }
        }
        bubblingMouseEvents={false}
      >
        <Popup>
          {popup ? popup(venue) : <DefaultPopup venue={venue} checked={checked} onOpenVenue={onOpenVenue} onGo={onGo} />}
        </Popup>
      </CircleMarker>
    )
  })
}

function DefaultPopup({ venue, checked, onOpenVenue, onGo }: {
  venue: Venue
  checked: boolean
  onOpenVenue: (venueId: string) => void
  onGo?: (venueId: string) => void
}) {
  return (
    <>
          <strong>{venue.name}</strong>
          <br />
          {TYPE_WORDS[venue.type]}
          <br />
          {checked ? 'Checked from photos' : 'Not known: we have no photo of it'}
          <br />
          <span className="pin-actions">
            {onGo && (
              <button type="button" className="pin-go" onClick={() => onGo(venue.id)}>
                Go here
              </button>
            )}
            <button type="button" className="pin-details" onClick={() => onOpenVenue(venue.id)}>
              Details
            </button>
          </span>
    </>
  )
}

// The key for the pins, in words as well as colour.
export function VenuePinsKey() {
  return (
    <ul className="pins-key">
      <li>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <circle cx="10" cy="10" r="7" fill="#6639ba" stroke="#ffffff" strokeWidth="2" />
        </svg>
        A place we can plan with, checked from photos
      </li>
      <li>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <circle cx="10" cy="10" r="7" fill="#ffffff" stroke="#57606a" strokeWidth="2" strokeDasharray="3 3" />
        </svg>
        A place we can plan with, but have no photo of (not known)
      </li>
    </ul>
  )
}
