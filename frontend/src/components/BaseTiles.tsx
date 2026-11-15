import { useState } from 'react'
import { TileLayer } from 'react-leaflet'

// The map background (OpenStreetMap's map images), the same on every map. They come from the internet: with the
// network off, only those the browser has kept from earlier show. OpenStreetMap's rules forbid downloading them
// in bulk for offline use, so we don't; instead, if some can't load, the map says so plainly. Routes, pins and
// warnings are drawn by the app and still show.
export function BaseTiles() {
  const [failed, setFailed] = useState(false)
  return (
    <>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        eventHandlers={{ tileerror: () => setFailed(true), load: () => setFailed(false) }}
      />
      {failed && (
        <p className="tiles-offline" role="status">
          Some of the map's background can't load (no internet?). The routes, pins and warnings are still right.
        </p>
      )}
    </>
  )
}
