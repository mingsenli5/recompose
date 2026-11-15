import {
  ACESFilmicToneMapping,
  DirectionalLight,
  HemisphereLight,
  Mesh,
  PCFSoftShadowMap,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  ShadowMaterial,
  WebGLRenderer,
  type Group,
} from 'three'
import type { Profile } from '../services/plan/types'
import { buildFigure } from './figures'

// One hidden 3D drawing surface shared by every figurine on the page. Each frame it draws each figurine in
// turn and copies the picture onto that figurine's own (ordinary, 2D) canvas. Browsers only allow a handful
// of 3D surfaces per page, so four separate ones would start to fail; one never does.

export const FIGURE_WIDTH = 180 // the size of each figurine's picture on the page, in CSS pixels
export const FIGURE_HEIGHT = 190
const SECONDS_A_TURN = 12

type Entry = { paper: CanvasRenderingContext2D; scene: Scene; figure: Group; onScreen: boolean }

const entries = new Set<Entry>()
const camera = new PerspectiveCamera(28, FIGURE_WIDTH / FIGURE_HEIGHT, 0.1, 50)
camera.position.set(0, 1.75, 5.6)
camera.lookAt(0, 1.13, 0)

// The shared 3D surface: made the first time it's needed; null if this device can't do 3D.
let renderer: WebGLRenderer | null | undefined
export function getRenderer() {
  if (renderer === undefined) {
    try {
      renderer = new WebGLRenderer({ antialias: true, alpha: true })
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
      renderer.setSize(FIGURE_WIDTH, FIGURE_HEIGHT, false)
      // Real shadows, and film-like contrast, for the stage lighting below.
      renderer.shadowMap.enabled = true
      renderer.shadowMap.type = PCFSoftShadowMap
      renderer.toneMapping = ACESFilmicToneMapping
      renderer.toneMappingExposure = 1.25
    } catch {
      renderer = null
    }
  }
  return renderer
}

export const canDo3D = () => getRenderer() !== null

const wantsStill = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

function draw(entry: Entry, now: number) {
  const surface = getRenderer()
  if (!surface) return
  // Every figure uses the same clock, so they all turn together. Still (a three-quarter view) for less motion.
  entry.figure.rotation.y = wantsStill() ? -0.5 : (now / 1000 / SECONDS_A_TURN) * Math.PI * 2
  surface.render(entry.scene, camera)
  const { canvas } = entry.paper
  entry.paper.clearRect(0, 0, canvas.width, canvas.height)
  entry.paper.drawImage(surface.domElement, 0, 0, canvas.width, canvas.height)
}

function frame(now: number) {
  for (const entry of entries) if (entry.onScreen) draw(entry, now)
}

// Starts drawing this profile's figurine on this canvas, turning for ever. Returns how to stop.
export function showFigure(canvas: HTMLCanvasElement, profile: Profile): () => void {
  const surface = getRenderer()
  const paper = canvas.getContext('2d')
  if (!surface || !paper) return () => {}
  const ratio = surface.getPixelRatio()
  canvas.width = FIGURE_WIDTH * ratio
  canvas.height = FIGURE_HEIGHT * ratio

  const scene = new Scene()
  // Stage lighting, which stays put while the figure turns through it: very little light all round; a strong
  // warm key light from the upper right, which casts the shadows; a cool rim light from behind, which
  // outlines the figure against the dark; and a faint pink fill from the left so the shaded side isn't black.
  scene.add(new HemisphereLight(0xbfa8ff, 0x1a0f20, 0.45))
  const key = new DirectionalLight(0xffdcae, 4.2)
  key.position.set(3.4, 4.6, 3.2)
  key.castShadow = true
  key.shadow.mapSize.set(1024, 1024)
  key.shadow.camera.left = key.shadow.camera.bottom = -2.4
  key.shadow.camera.right = key.shadow.camera.top = 2.4
  key.shadow.camera.far = 14
  key.shadow.bias = -0.0005
  key.shadow.normalBias = 0.03
  scene.add(key)
  const rim = new DirectionalLight(0x9db6ff, 3.6)
  rim.position.set(-3, 3.2, -4)
  scene.add(rim)
  const fill = new DirectionalLight(0xff9fd0, 0.55)
  fill.position.set(-4, 1.5, 3)
  scene.add(fill)
  // The ground only shows the figure's shadow.
  const ground = new Mesh(new PlaneGeometry(9, 9), new ShadowMaterial({ opacity: 0.5 }))
  ground.rotation.x = -Math.PI / 2
  ground.receiveShadow = true
  scene.add(ground)
  const figure = buildFigure(profile)
  figure.traverse((thing) => {
    thing.castShadow = !thing.userData.noShadow
    thing.receiveShadow = true
  })
  scene.add(figure)

  const entry: Entry = { paper, scene, figure, onScreen: true }
  entries.add(entry)
  draw(entry, performance.now())
  if (!wantsStill()) surface.setAnimationLoop(frame)
  // Off the screen, a figurine isn't drawn (it saves the battery).
  const watcher = new IntersectionObserver(([seen]) => {
    entry.onScreen = seen.isIntersecting
  })
  watcher.observe(canvas)

  return () => {
    watcher.disconnect()
    entries.delete(entry)
    if (entries.size === 0) surface.setAnimationLoop(null)
    scene.traverse((thing) => {
      if (thing instanceof Mesh) {
        thing.geometry.dispose()
        thing.material.dispose()
      }
    })
  }
}
