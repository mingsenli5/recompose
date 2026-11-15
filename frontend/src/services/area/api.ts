// The area we cover, decided by the back end (router/area.py). The page only draws it.
export type Area = {
  outline: [number, number][] // [lat, lon] points, a closed ring
}

export const areaAPI = {
  getArea: async (): Promise<Area> => {
    const response = await fetch('/api/area')
    if (!response.ok) throw new Error(`Couldn't load the map area (error ${response.status}).`)
    return await response.json()
  },
}
