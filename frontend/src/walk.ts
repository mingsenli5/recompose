import { useCallback, useEffect, useRef, useState } from 'react'
import type { MapPiece } from './services/plan/types'

// The demo walk (like WalkSafe's Simulation): dots move along routes at the same speed, sped up so the
// longest route takes WALK_SECONDS. Same speed, so a longer route arrives later: the detour you can see.

export const WALK_SECONDS = 10
type LatLon = [number, number]

// Metres between two points (haversine; plenty accurate across a city).
export function metres([lat1, lon1]: LatLon, [lat2, lon2]: LatLon): number {
  const r = 6_371_000
  const toRad = (d: number) => (d * Math.PI) / 180
  const dLat = toRad(lat2 - lat1)
  const dLon = toRad(lon2 - lon1)
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2
  return 2 * r * Math.asin(Math.sqrt(a))
}

export function lengthOf(line: LatLon[]): number {
  let total = 0
  for (let i = 1; i < line.length; i++) total += metres(line[i - 1], line[i])
  return total
}

// The point this far (in metres) along the line; the end if it's further than the line is long.
export function pointAlong(line: LatLon[], along: number): LatLon {
  if (line.length === 0) return [0, 0]
  let left = along
  for (let i = 1; i < line.length; i++) {
    const step = metres(line[i - 1], line[i])
    if (left <= step && step > 0) {
      const f = left / step
      return [line[i - 1][0] + (line[i][0] - line[i - 1][0]) * f, line[i - 1][1] + (line[i][1] - line[i - 1][1]) * f]
    }
    left -= step
  }
  return line[line.length - 1]
}

// The piece of the route this far along it (by the pieces' own lines), or null past the end.
export function pieceAt(pieces: MapPiece[], along: number): MapPiece | null {
  let left = along
  for (const piece of pieces) {
    const length = lengthOf(piece.line)
    if (left <= length) return piece
    left -= length
  }
  return null
}

// The walk's clock: metres walked so far by every dot (they all walk at the same speed), and its controls.
// longest: the longest route in metres, which takes WALK_SECONDS. A different `key` (e.g. another plan) counts
// as a fresh walk: the run remembers which key it belongs to, so nothing has to reset it.
export function useWalk(longest: number, key: string) {
  const [run, setRun] = useState({ key, walked: 0, playing: false })
  const mine = run.key === key
  const walked = mine ? run.walked : 0
  const playing = mine && run.playing
  const done = walked >= longest && longest > 0
  const last = useRef<number | null>(null)

  useEffect(() => {
    if (!playing) {
      last.current = null
      return
    }
    let frame = 0
    const speed = longest / (WALK_SECONDS * 1000) // metres per millisecond, sped up
    const tick = (now: number) => {
      const step = last.current === null ? 0 : now - last.current
      last.current = now
      setRun((r) => {
        if (r.key !== key) return r
        const next = Math.min(longest, r.walked + step * speed)
        return { key, walked: next, playing: next < longest }
      })
      frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [playing, longest, key])

  const play = useCallback(() => setRun({ key, walked: done ? 0 : walked, playing: true }), [key, done, walked])
  const pause = useCallback(() => setRun({ key, walked, playing: false }), [key, walked])
  const stop = useCallback(() => setRun({ key, walked: 0, playing: false }), [key])
  return { walked, playing, started: walked > 0 || playing, done, play, pause, stop }
}

// "45 s", "12 min 05 s", "1 h 5 min": the walking time `metres` take at `mPerMin` metres a minute. Seconds under an
// hour, so two routes a few metres apart don't both read "22 min".
export function walkingTime(metresWalked: number, mPerMin: number): string {
  const seconds = Math.round((metresWalked / mPerMin) * 60)
  if (seconds < 60) return `${seconds} s`
  if (seconds < 3600) return `${Math.floor(seconds / 60)} min ${String(seconds % 60).padStart(2, '0')} s`
  const minutes = Math.round(seconds / 60)
  return `${Math.floor(minutes / 60)} h${minutes % 60 ? ` ${minutes % 60} min` : ''}`
}
