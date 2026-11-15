import {
  BoxGeometry,
  CapsuleGeometry,
  CylinderGeometry,
  Group,
  Mesh,
  MeshStandardMaterial,
  SphereGeometry,
  TorusGeometry,
  Vector3,
  type BufferGeometry,
} from 'three'
import type { Profile } from '../services/plan/types'

// The four profiles as small 3D figurines, built in code from simple shapes like clay toys: a big head on a
// small rounded body. All four share one body, in a neutral pose, and differ by what they use: a wheelchair,
// a walking stick, a long white cane, ear defenders. Each arm starts from a ball at the shoulder, so it's
// joined to the body. Sizes are in "figure units": a standing figure is about 2.3 tall, standing on y = 0
// and facing +z. Pictures only: nothing here is data.

type Hair = 'crop' | 'bun' | 'bob' | 'curls'
type Look = { skin: number; hair: number; style: Hair; top: number; legs: number; shoes: number; glasses?: boolean }

const LOOKS: Record<Profile, Look> = {
  wheelchair: { skin: 0x8d5a3b, hair: 0x1c1410, style: 'crop', top: 0xe9b949, legs: 0x2f3552, shoes: 0xf4f2f7 },
  walking_limited_energy: { skin: 0xe8b792, hair: 0xa9a4b6, style: 'bun', top: 0x2f8f9d, legs: 0x3b2a55, shoes: 0x7a4a26, glasses: true },
  blind_low_vision: { skin: 0xc98d62, hair: 0x4a2412, style: 'bob', top: 0x8a3d91, legs: 0x2b2f4a, shoes: 0xf4f2f7 },
  sensory: { skin: 0x5c3a26, hair: 0x15100d, style: 'curls', top: 0xd9643f, legs: 0x39405e, shoes: 0xf4f2f7 },
}

const DARK = 0x2a2233
const METAL = 0x5a5468
const HEAD_SIZE = 1.5 // the head is made small (see head) and then enlarged by this much for the toy look

type V = [number, number, number]

function part(geometry: BufferGeometry, colour: number, at: V, turn: V = [0, 0, 0], rough = 0.7) {
  const mesh = new Mesh(geometry, new MeshStandardMaterial({ color: colour, roughness: rough }))
  mesh.position.set(...at)
  mesh.rotation.set(...turn)
  return mesh
}

const ball = (radius: number, colour: number, at: V, squash: V = [1, 1, 1]) => {
  const mesh = part(new SphereGeometry(radius, 24, 18), colour, at)
  mesh.scale.set(...squash)
  return mesh
}

// A straight piece from one point to another with round ends (a stick, a cane, a tube of the chair).
function bone(from: V, to: V, radius: number, colour: number) {
  const a = new Vector3(...from)
  const along = new Vector3(...to).sub(a)
  const mesh = part(new CapsuleGeometry(radius, along.length(), 6, 16), colour, [0, 0, 0])
  mesh.position.copy(a).addScaledVector(along, 0.5)
  mesh.quaternion.setFromUnitVectors(new Vector3(0, 1, 0), along.normalize())
  return mesh
}

// The head: one smooth, slightly long ball (a single shape, so there's no seam under the chin) with ears, eyes with whites, brows, a nose and a small smile, then hair.
function head(look: Look, earDefenders: boolean) {
  const group = new Group()
  group.add(ball(0.27, look.skin, [0, 0, 0], [1, 1.15, 1.03]))
  // The small parts of the face cast no shadows: at this size their shadows only smudge the face.
  const face = (mesh: Mesh) => {
    mesh.userData.noShadow = true
    group.add(mesh)
  }
  for (const side of [-1, 1]) {
    group.add(ball(0.055, look.skin, [side * 0.265, -0.02, 0], [0.5, 1, 0.8]))
    face(ball(0.043, 0xffffff, [side * 0.1, 0.035, 0.238], [1.25, 0.8, 0.5]))
    face(ball(0.024, 0x2b1a12, [side * 0.1, 0.035, 0.258], [1, 1, 0.5]))
    face(bone([side * 0.055, 0.108, 0.262], [side * 0.15, 0.1, 0.24], 0.011, look.hair))
  }
  face(ball(0.032, look.skin, [0, -0.04, 0.272], [0.85, 1.1, 1]))
  // A gentle smile: the lower part of a ring.
  face(part(new TorusGeometry(0.07, 0.01, 8, 20, Math.PI * 0.5), 0x8a4640, [0, -0.085, 0.266], [0.2, 0, Math.PI * 1.25]))
  if (look.glasses) {
    for (const side of [-1, 1]) face(part(new TorusGeometry(0.058, 0.009, 8, 24), DARK, [side * 0.1, 0.035, 0.27]))
    face(bone([-0.042, 0.04, 0.275], [0.042, 0.04, 0.275], 0.008, DARK))
  }

  // Hair: the top of a slightly bigger ball, tipped back so the face shows, plus each style's own shapes.
  const cap = part(new SphereGeometry(0.288, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.52), look.hair, [0, 0.03, -0.015], [-0.42, 0, 0], 0.9)
  cap.scale.set(1, 1.15, 1.05)
  group.add(cap)
  if (look.style === 'bun') {
    group.add(ball(0.12, look.hair, [0, 0.29, -0.17]))
    group.add(ball(0.2, look.hair, [0, -0.02, -0.14], [1.15, 1.1, 0.8]))
  }
  if (look.style === 'bob') {
    for (const side of [-1, 1]) group.add(ball(0.13, look.hair, [side * 0.21, -0.1, -0.03], [0.7, 1.5, 1.1]))
    group.add(ball(0.24, look.hair, [0, -0.08, -0.12], [1.1, 1.25, 0.75]))
  }
  if (look.style === 'curls') {
    // Small balls spread over the top and back of the head.
    for (let i = 0; i < 26; i++) {
      const up = 0.15 + (i / 26) * 1.25 // angle down from the crown
      const round = i * 2.4
      const at: V = [0.3 * Math.sin(up) * Math.cos(round), 0.07 + 0.33 * Math.cos(up), -0.03 + 0.3 * Math.sin(up) * Math.sin(round)]
      if (at[2] > 0.17 && at[1] < 0.2) continue // keep the face clear
      group.add(ball(0.095, look.hair, at))
    }
  }
  if (earDefenders) {
    for (const side of [-1, 1]) {
      group.add(part(new CylinderGeometry(0.115, 0.115, 0.09, 24), 0xffd166, [side * 0.3, -0.01, 0], [0, 0, Math.PI / 2], 0.4))
      group.add(part(new CylinderGeometry(0.08, 0.08, 0.1, 24), DARK, [side * 0.295, -0.01, 0], [0, 0, Math.PI / 2]))
    }
    group.add(part(new TorusGeometry(0.325, 0.028, 8, 32, Math.PI), DARK, [0, 0, 0]))
  }
  group.scale.setScalar(HEAD_SIZE)
  return group
}

// One arm: a ball at the shoulder, the arm hanging from it, and the hand.
function arm(look: Look, side: number, shoulderY: number, lean: number) {
  const group = new Group()
  const reach = 0.06 + lean * 0.3 // how far out from the body the hand ends up
  group.add(ball(0.11, look.top, [side * 0.33, shoulderY, 0]))
  group.add(part(new CapsuleGeometry(0.085, 0.36, 8, 16), look.top, [side * (0.33 + reach), shoulderY - 0.19, 0], [0, 0, side * lean]))
  group.add(ball(0.095, look.skin, [side * (0.33 + reach * 2), shoulderY - 0.45, 0]))
  return group
}

function shoe(look: Look, at: V) {
  return ball(0.13, look.shoes, at, [1, 0.6, 1.4])
}

function standing(look: Look, earDefenders = false) {
  const group = new Group()
  for (const side of [-1, 1]) {
    group.add(part(new CapsuleGeometry(0.11, 0.32, 8, 16), look.legs, [side * 0.15, 0.32, 0]))
    group.add(shoe(look, [side * 0.15, 0.08, 0.05]))
    group.add(arm(look, side, 1.13, 0.2))
  }
  group.add(part(new CapsuleGeometry(0.3, 0.4, 8, 24), look.top, [0, 0.87, 0]))
  const top = head(look, earDefenders)
  top.position.y = 1.72
  group.add(top)
  return group
}

function seatedInWheelchair(look: Look) {
  const group = new Group()
  const seat = 0.56
  // The chair: seat cushion, backrest, frame tubes, push handles, big wheels with spokes and gold push rims,
  // small front wheels, a footplate.
  group.add(part(new BoxGeometry(0.62, 0.07, 0.56), DARK, [0, seat - 0.06, 0.06]))
  group.add(part(new BoxGeometry(0.6, 0.5, 0.05), DARK, [0, seat + 0.3, -0.24]))
  group.add(part(new BoxGeometry(0.46, 0.03, 0.2), METAL, [0, 0.1, 0.56], [0, 0, 0], 0.4))
  for (const side of [-1, 1]) {
    const x = side * 0.4
    const axle: V = [x, 0.45, -0.06]
    group.add(part(new TorusGeometry(0.42, 0.045, 12, 48), DARK, axle, [0, Math.PI / 2, 0]))
    group.add(part(new TorusGeometry(0.36, 0.016, 8, 48), 0xffd166, [x + side * 0.05, 0.45, -0.06], [0, Math.PI / 2, 0], 0.35))
    group.add(part(new CylinderGeometry(0.06, 0.06, 0.08, 20), METAL, axle, [0, 0, Math.PI / 2], 0.4))
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2
      group.add(bone(axle, [x, 0.45 + 0.4 * Math.sin(a), -0.06 + 0.4 * Math.cos(a)], 0.008, METAL))
    }
    group.add(bone([side * 0.31, seat - 0.06, 0.3], [side * 0.3, 0.14, 0.5], 0.02, METAL))
    group.add(bone([side * 0.31, seat - 0.06, -0.24], [side * 0.31, seat + 0.62, -0.26], 0.02, METAL))
    group.add(bone([side * 0.31, seat + 0.62, -0.26], [side * 0.31, seat + 0.62, -0.38], 0.028, DARK))
    group.add(part(new TorusGeometry(0.075, 0.03, 8, 24), DARK, [side * 0.3, 0.105, 0.42], [0, Math.PI / 2, 0]))
    // The person: thighs along the seat, shins down to the footplate, hands by the wheels.
    group.add(part(new CapsuleGeometry(0.11, 0.3, 8, 16), look.legs, [side * 0.15, 0.66, 0.25], [Math.PI / 2, 0, 0]))
    group.add(part(new CapsuleGeometry(0.1, 0.28, 8, 16), look.legs, [side * 0.15, 0.4, 0.48]))
    group.add(shoe(look, [side * 0.15, 0.2, 0.54]))
    group.add(arm(look, side, 1.3, 0.3))
  }
  group.add(part(new CapsuleGeometry(0.3, 0.4, 8, 24), look.top, [0, 1.05, 0]))
  const top = head(look, false)
  top.position.y = 1.9
  group.add(top)
  group.scale.setScalar(0.93) // sitting in the chair, about as tall as the others standing
  return group
}

// Only the head, centred on the origin and facing +z (for the face bubble on the map: see face.ts).
export function buildHead(profile: Profile): Group {
  return head(LOOKS[profile], profile === 'sensory')
}

export function buildFigure(profile: Profile): Group {
  const look = LOOKS[profile]
  if (profile === 'wheelchair') return seatedInWheelchair(look)
  const figure = standing(look, profile === 'sensory')
  if (profile === 'walking_limited_energy') {
    // A walking stick by the right hand, with a handle and a dark foot.
    figure.add(bone([0.5, 0.02, 0.1], [0.5, 0.72, 0.1], 0.024, 0x7a4a26))
    figure.add(bone([0.42, 0.74, 0.1], [0.56, 0.74, 0.1], 0.03, 0x5a3418))
    figure.add(ball(0.035, DARK, [0.5, 0.02, 0.1]))
  }
  if (profile === 'blind_low_vision') {
    // A long white cane from the right hand to the ground ahead, with a black grip and its red end.
    const hand: V = [0.46, 0.7, 0.05]
    const tip: V = [0.52, 0.03, 0.9]
    const mix = (t: number): V => [hand[0] + (tip[0] - hand[0]) * t, hand[1] + (tip[1] - hand[1]) * t, hand[2] + (tip[2] - hand[2]) * t]
    figure.add(bone(mix(-0.08), mix(0.12), 0.022, DARK))
    figure.add(bone(mix(0.12), mix(0.8), 0.016, 0xffffff))
    figure.add(bone(mix(0.8), tip, 0.018, 0xcf222e))
    figure.add(ball(0.035, 0xffffff, tip))
  }
  return figure
}
