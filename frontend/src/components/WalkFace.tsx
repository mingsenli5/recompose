import { divIcon } from 'leaflet'
import { useMemo } from 'react'
import { Marker } from 'react-leaflet'
import { facePicture } from '../avatars/face'
import type { Profile } from '../services/plan/types'

const CIRCLE = 46 // the circle's width, in pixels
const POINTER = 9 // the triangle's height under it
const GAP = 15 // from the triangle's tip down to the middle of the dot (the dot's edge is 12.5 from its middle)

// Inside a map: the chosen profile's face in a circle with a triangle under it (like a speech bubble),
// sitting just above your dot and moving with it. Decoration: the dot's label says whose it is.
// Shows nothing if the device can't do 3D (the dot is still there).
export default function WalkFace({ profile, at, colour }: { profile: Profile; at: [number, number]; colour: string }) {
  const icon = useMemo(() => {
    const picture = facePicture(profile)
    if (!picture) return null
    return divIcon({
      className: 'walk-face',
      html: `<div class="walk-face-bubble" style="--walk-colour: ${colour}" aria-hidden="true"><img src="${picture}" alt=""></div>`,
      iconSize: [CIRCLE, CIRCLE + POINTER],
      iconAnchor: [CIRCLE / 2, CIRCLE + POINTER + GAP],
    })
  }, [profile, colour])

  if (!icon) return null
  return <Marker position={at} icon={icon} interactive={false} keyboard={false} zIndexOffset={1000} />
}
