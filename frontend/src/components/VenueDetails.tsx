import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'
import { venuesQueries } from '../services/venues/queries'
import type { Venue } from '../services/venues/types'
import { PhotoWithBoxes } from './PhotoWithBoxes'
import { VenueChecklist } from './VenueChecklist'

// One place's details: its photos with the problems boxed, the checklist, each photo's credit and date,
// or "not known" with the reason when we have no photo. Opened from a pin, "Your day" or the breakdown.
export function VenueDetails({ venueId, onClose }: { venueId: string; onClose: () => void }) {
  const { status, data, error } = useQuery(venuesQueries.detail(venueId))
  const heading = useRef<HTMLHeadingElement>(null)

  // Bring it into view and move the screen reader there when a place is opened.
  useEffect(() => {
    heading.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    heading.current?.focus()
  }, [venueId, status])

  // Escape closes the panel, like its Close button.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  // Shown as a panel that slides in over the side of the page (from the bottom on a phone).
  return (
    <section className="venue-details" aria-labelledby="venue-heading">
      <div className="venue-details-top">
        <h2 id="venue-heading" ref={heading} tabIndex={-1}>
          {data?.name ?? 'Place details'}
        </h2>
        <button type="button" onClick={onClose}>
          Close
        </button>
      </div>
      {status === 'pending' ? (
        <p>Loading…</p>
      ) : status === 'error' ? (
        <p className="error" role="alert">{error.message}</p>
      ) : (
        <VenueBody venue={data} />
      )}
    </section>
  )
}

function VenueBody({ venue }: { venue: Venue }) {
  if (venue.photos.length === 0) {
    return (
      <p className="not-known">
        <strong>Not known.</strong> {venue.no_photo_reason ?? 'We have no photo of this place yet.'}
      </p>
    )
  }
  const problems = venue.checklist?.problems ?? []
  // Photos with a problem boxed come first; the rest fold away, so a phone doesn't load them all at once.
  const withProblems = venue.photos.filter((p) => problems.some((pr) => pr.photo === p.file))
  const first = withProblems.length > 0 ? withProblems : venue.photos.slice(0, 1)
  const rest = venue.photos.filter((p) => !first.includes(p))
  // Box numbers count on across the photos shown first (only those have boxes), so no two boxes share a number.
  const firstNumber = new Map<string, number>()
  let next = 1
  for (const p of first) {
    firstNumber.set(p.file, next)
    next += problems.filter((pr) => pr.photo === p.file).length
  }
  const photo = (p: Venue['photos'][number]) => (
    <PhotoWithBoxes key={p.file} venueId={venue.id} venueName={venue.name} photo={p}
      problems={problems.filter((pr) => pr.photo === p.file)} firstNumber={firstNumber.get(p.file) ?? 1} />
  )
  return (
    <>
      {first.map(photo)}
      {rest.length > 0 && (
        <details className="more-photos">
          <summary>
            {rest.length} more photo{rest.length === 1 ? '' : 's'}
          </summary>
          {rest.map(photo)}
        </details>
      )}
      {venue.checklist ? <VenueChecklist checklist={venue.checklist} /> : <p className="not-known">No checklist yet.</p>}
    </>
  )
}
