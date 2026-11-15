import type { Venue } from './types'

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
  // A photo is shown with an <img>, so this only builds its address.
  photoURL: (venueId: string, file: string) =>
    `/api/venues/${encodeURIComponent(venueId)}/photos/${encodeURIComponent(file)}`,
}
