import { placeStatus, RESULT_CLASS, usePlaceActions } from '../placeActions'
import { venuesAPI } from '../services/venues/api'
import { ADDED_ON_PAGE, type Venue } from '../services/venues/types'
import { TYPE_WORDS } from '../venueTypes'

// The small window that opens when a pin on the Places map is tapped. A "Photos" section shows the place's
// photos, each with a Delete button, and an "Add photos" button, with a line saying how. For a starting place
// it also says what changing its photos does (Gemini's new checklist replaces the checked one) and that
// "Reset to defaults" brings the original back (the back end changes a copy). Then Details and Delete place.
export function PlacePopup({ venue, onDetails }: { venue: Venue; onDetails: () => void }) {
  const added = venue.osm === ADDED_ON_PAGE
  const act = usePlaceActions(venue)
  const count = venue.photos.length
  return (
    <div className="place-popup">
      <strong className="place-popup-name">{venue.name}</strong>
      <span className="place-popup-meta">
        {TYPE_WORDS[venue.type]} · {placeStatus(venue)}
      </span>

      <section className="place-popup-section" aria-label={`Photos of ${venue.name}`}>
        <span className="place-popup-heading">Photos ({count})</span>
        {count > 0 && (
          <ul className="place-popup-photos">
            {venue.photos.map((photo, i) => (
              <li key={photo.file}>
                <img src={venuesAPI.photoURL(venue.id, photo.file)} alt={`Photo ${i + 1} of ${venue.name}`} loading="lazy" />
                <button
                  type="button"
                  disabled={act.busy}
                  onClick={() =>
                    window.confirm('Delete this photo? Gemini will check the rest again.') && act.deletePhoto.mutate(photo.file)
                  }
                >
                  Delete<span className="visually-hidden"> photo {i + 1}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        <label className="places-primary places-upload">
          {act.busy ? 'Gemini is looking at the photos…' : '＋ Add photos'}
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
        <span className="place-popup-meta">
          {count === 0
            ? 'No photos yet. Add some, and Gemini will check the place from them.'
            : 'Add more, or delete one: Gemini then checks all the photos again (up to half a minute).'}
        </span>
        {!added && (
          <span className="place-popup-meta">
            A starting place: changing its photos replaces its checked checklist with Gemini's new one. Reset to
            defaults brings the original back.
          </span>
        )}
        {act.result && <span className={RESULT_CLASS[act.result.gemini]}>{act.result.message}</span>}
        {act.error && <span className="error">{act.error}</span>}
      </section>

      <div className="place-popup-actions">
        <button type="button" onClick={onDetails}>
          Details
        </button>
        <button
          type="button"
          className="places-delete"
          disabled={act.remove.isPending}
          onClick={() =>
            window.confirm(added ? `Delete ${venue.name} and its photos?` : `Delete ${venue.name}? (Reset to defaults brings it back.)`) &&
            act.remove.mutate()
          }
        >
          Delete place
        </button>
      </div>
    </div>
  )
}
