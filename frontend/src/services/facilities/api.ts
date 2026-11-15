// Benches and toilets near a route, from our saved OpenStreetMap data (POST /api/facilities/near-route).
export type Facility = {
  kind: 'bench' | 'picnic_table' | 'toilets'
  lat: number
  lon: number
  name: string | null
  wheelchair: string | null // toilets: "yes", "no", "limited", or null (not known)
}

export type FacilityNearby = { facility: Facility; distance_m: number }

export const facilitiesAPI = {
  nearRoute: async (line: [number, number][], withinM: number, kind: Facility['kind']): Promise<FacilityNearby[]> => {
    const response = await fetch('/api/facilities/near-route', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ line, within_m: withinM, kind }),
    })
    if (!response.ok) throw new Error(`Couldn't load ${kind} near the route (error ${response.status}).`)
    return await response.json()
  },
}
