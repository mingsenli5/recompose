import type { NewVenue, PhotoCheck, Venue } from './types'

// Every call to the back end about venues goes through here.
export const venuesAPI = {
  getVenues: async (): Promise<Venue[]> => {
    const response = await fetch('/api/venues')
    if (!response.ok) throw new Error(`Couldn't load the places we know (error ${response.status}).`)
    return await response.json()
  },
  getVenue: async (id: string): Promise<Venue> => {
    const response = await fetch(`/api/venues/${encodeURIComponent(id)}`)
    if (!response.ok) throw new Error(`Couldn't load this place's details (error ${response.status}).`)
    return await response.json()
  },
  // Feature 18: the Places page.
  addVenue: (venue: NewVenue) => send<Venue>('/api/venues', 'POST', JSON.stringify(venue)),
  deleteVenue: (id: string) => send<{ removed: string }>(`/api/venues/${encodeURIComponent(id)}`, 'DELETE'),
  addPhotos: (id: string, files: File[]) => {
    const form = new FormData()
    files.forEach((file) => form.append('photos', file))
    return send<PhotoCheck>(`/api/venues/${encodeURIComponent(id)}/photos`, 'POST', form)
  },
  deletePhoto: (id: string, file: string) =>
    send<PhotoCheck>(`/api/venues/${encodeURIComponent(id)}/photos/${encodeURIComponent(file)}`, 'DELETE'),
  checkAgain: (id: string) => send<PhotoCheck>(`/api/venues/${encodeURIComponent(id)}/check`, 'POST'),
  useBackup: (id: string) => send<Venue>(`/api/venues/${encodeURIComponent(id)}/backup`, 'POST'),
  reset: () => send<{ venues: number }>('/api/venues/reset', 'POST'),
  // A photo is shown with an <img>, so this only builds its address.
  photoURL: (venueId: string, file: string) =>
    `/api/venues/${encodeURIComponent(venueId)}/photos/${encodeURIComponent(file)}`,
}

// A change on the Places page; the back end's refusals (e.g. "outside the area we cover") are shown as they are.
async function send<T>(url: string, method: string, body?: string | FormData): Promise<T> {
  const headers = typeof body === 'string' ? { 'Content-Type': 'application/json' } : undefined
  const response = await fetch(url, { method, body, headers })
  if (!response.ok) {
    const answer = await response.json().catch(() => null)
    throw new Error(typeof answer?.detail === 'string' ? answer.detail : `That didn't work (error ${response.status}).`)
  }
  return await response.json()
}
