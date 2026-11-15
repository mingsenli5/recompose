import { venuesAPI } from '../services/venues/api'
import type { Problem, VenuePhoto } from '../services/venues/types'

// One venue photo with a numbered box round each problem found on it, and its credit underneath.
// Boxes are [top, left, bottom, right], each 0-1000 of the photo, so they're placed in percent and stay
// in the right place at any size. The problems are also listed in words under the photo.
// firstNumber: the number of this photo's first box, so numbers count on across a place's photos
// (1 and 2 on one photo, then 3 on the next) instead of starting again at 1.
export function PhotoWithBoxes({ venueId, venueName, photo, problems, firstNumber = 1 }: {
  venueId: string
  venueName: string
  photo: VenuePhoto
  problems: Problem[]
  firstNumber?: number
}) {
  return (
    <figure className="venue-photo">
      <div className="venue-photo-frame">
        <img src={venuesAPI.photoURL(venueId, photo.file)} alt={`${venueName}, photo by ${photo.author}`} loading="lazy" />
        {problems.map((problem, i) => {
          const [top, left, bottom, right] = problem.box
          return (
            <div
              key={`${problem.label}-${i}`}
              className="problem-box"
              style={{ top: `${top / 10}%`, left: `${left / 10}%`, height: `${(bottom - top) / 10}%`, width: `${(right - left) / 10}%` }}
              aria-hidden="true"
            >
              <span className="problem-number">{firstNumber + i}</span>
            </div>
          )
        })}
      </div>
      {problems.length > 0 && (
        <ol className="problem-list" start={firstNumber}>
          {problems.map((problem, i) => (
            <li key={`${problem.label}-${i}`}>
              {problem.label} <span className="ai-label">(boxed by Gemini (AI){problem.by === 'ai_review' ? ', changed by an AI review' : ''})</span>
            </li>
          ))}
        </ol>
      )}
      <figcaption className="photo-credit">
        Photo: {photo.author},{' '}
        {photo.licence_url ? <a href={photo.licence_url} target="_blank" rel="noreferrer">{photo.licence}</a> : photo.licence}, taken{' '}
        {photo.date}
        {photo.source_url && (
          <>
            {' '}
            · <a href={photo.source_url} target="_blank" rel="noreferrer">where it's from</a>
          </>
        )}
      </figcaption>
    </figure>
  )
}
