import { DirectionalLight, HemisphereLight, PerspectiveCamera, Scene } from 'three'
import type { Profile } from '../services/plan/types'
import { buildHead } from './figures'
import { getRenderer } from './stage'

// A still picture of a profile's face (the same 3D head as its figurine in step 1), for the bubble that
// follows your dot in Watch the walk. Drawn once per profile on the shared 3D surface and kept as an image.

const SIZE = 128 // the picture's width and height, in pixels
const camera = new PerspectiveCamera(28, 180 / 190, 0.1, 50)
camera.position.set(0, 0.35, 3.5)
camera.lookAt(0, 0.08, 0)

const pictures = new Map<Profile, string | null>()

// The picture as a data URL, or null if this device can't do 3D.
export function facePicture(profile: Profile): string | null {
  if (!pictures.has(profile)) pictures.set(profile, takePicture(profile))
  return pictures.get(profile) ?? null
}

function takePicture(profile: Profile) {
  const surface = getRenderer()
  const paper = document.createElement('canvas')
  paper.width = paper.height = SIZE
  const pen = paper.getContext('2d')
  if (!surface || !pen) return null

  const scene = new Scene()
  // Soft, even light (no stage drama): a face this small has to be easy to read.
  scene.add(new HemisphereLight(0xffffff, 0x8a7f99, 1.6))
  const key = new DirectionalLight(0xfff1dc, 2.4)
  key.position.set(2, 3, 4)
  scene.add(key)
  const head = buildHead(profile)
  head.rotation.y = -0.25 // turned a little, so it looks like a head and not a flat disc
  scene.add(head)

  surface.render(scene, camera)
  // Copy the middle square of the 3D surface (it's a little taller than wide).
  const from = surface.domElement
  pen.drawImage(from, 0, (from.height - from.width) / 2, from.width, from.width, 0, 0, SIZE, SIZE)
  scene.traverse((thing) => {
    const mesh = thing as { geometry?: { dispose(): void }; material?: { dispose(): void } }
    mesh.geometry?.dispose()
    mesh.material?.dispose()
  })
  return paper.toDataURL()
}
