import { useState } from 'react'
import { currentTheme, setTheme, type Theme } from '../theme'
import './Hero.css'

// The top of the page: the name, one line on what it does, the light / dark switch, and a drawing that
// plays on a loop: your day written as a piece of music (see ScoreDrawing). It can be paused, and it
// stays still for people whose device asks for less motion.
export function Hero() {
  const [theme, setThemeState] = useState<Theme>(currentTheme)
  const [paused, setPaused] = useState(false)
  const other: Theme = theme === 'dark' ? 'light' : 'dark'
  return (
    <header className={`hero${paused ? ' hero-paused' : ''}`}>
      <ScoreDrawing />
      <div className="hero-inner">
        <div className="hero-buttons">
          <button type="button" aria-pressed={paused} onClick={() => setPaused(!paused)}>
            <span aria-hidden="true">{paused ? '▶' : '❚❚'}</span> {paused ? 'Play' : 'Pause'} animation
          </button>
          <button
            type="button"
            onClick={() => {
              setTheme(other)
              setThemeState(other)
            }}
          >
            <span aria-hidden="true">{theme === 'dark' ? '☀' : '☾'}</span> {other === 'dark' ? 'Dark' : 'Light'} mode
          </button>
        </div>
        <h1>Recompose</h1>
        <p className="hero-line">Your day out in Durham, composed around what you can manage, and recomposed when a step gets in the way.</p>
      </div>
    </header>
  )
}

// The drawing: a day out in Durham, composed like music. From the back to the front:
// - Durham's skyline (the viaduct, the castle keep, the cathedral's three towers) drifts past slowly, with the
//   river along the bottom.
// - Five lines are both a musical stave and the contour lines of Durham's hills, rolling past like sheet
//   music laid on a hillside. Each bar's time signature is "1 over 12": the wheelchair slope limit, 1 in 12.
// - The grey dashed line is the ordinary shortest way: it goes straight over a flight of steps (marked red).
// - The gold line is the route we compose instead, dipping round the steps. Its stops are notes: coffee, the
//   library, the station. A wheelchair user rides it: behind them the line is solid (done), ahead it's dotted
//   (planned), and each stop rings as they reach it.
// Decoration only: screen readers skip it. Nothing here is real data.
// The numbers below must match Hero.css (BAR units scrolled every 8 seconds; the rider rises and falls by RISE).
const BAR = 400 // one bar of music: the drawing repeats every 400 units, so the loop has no visible join
const BARS = 6
const SECONDS = 8 // one bar takes this long to pass
const RIDER_X = 1000 // where the rider stays while the music rolls past
const MID = 140
const RISE = 60
const STAVE = [96, 118, 140, 162, 184]
const STOPS = [
  { at: 60, icon: '☕' },
  { at: 190, icon: '📚' },
  { at: 330, icon: '🚉' },
]
const STEPS_AT = 260 // where the ordinary way meets a flight of steps, in each bar

const routeY = (x: number) => MID - RISE * Math.sin((2 * Math.PI * x) / BAR)
const ordinaryY = (x: number) => MID + 14 * Math.sin((2 * Math.PI * x) / BAR)

// A wavy line across every bar, as an SVG path.
function wave(y: (x: number) => number, length = BAR * BARS) {
  let d = ''
  for (let x = 0; x <= length; x += 10) d += `${x === 0 ? 'M' : 'L'}${x} ${y(x).toFixed(1)}`
  return d
}

const ROUTE = wave(routeY)

// One stretch of skyline, 800 units wide: the railway viaduct's arches, roofs, the castle keep, the cathedral.
const SKYLINE =
  'M0 120V70H300V120Z' +
  Array.from({ length: 10 }, (_, i) => `M${5 + i * 30} 120V96a10 10 0 0 1 20 0V120Z`).join('') +
  'M300 120V92l14-12 14 12 12-14 14 14 14-11 14 11 12-13 12 13V120Z' +
  'M430 120V58h10v-7h10v7h10v-7h10v7h10v-7h10v7h10V120Z' +
  'M520 120V72H530V38l3-9 3 9h13l3-9 3 9V72h10V38l3-9 3 9h13l3-9 3 9V72H640V20l4-10 4 10h24l4-10 4 10V72H760V120Z'

function ScoreDrawing() {
  const bars = Array.from({ length: BARS }, (_, bar) => bar * BAR)
  return (
    <div className="hero-art" aria-hidden="true">
      <svg className="hero-backdrop" viewBox="0 0 1600 280" preserveAspectRatio="xMidYMid slice">
        <defs>
          <linearGradient id="hero-ground" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#5b2c65" />
            <stop offset="1" stopColor="#5b2c65" stopOpacity="0" />
          </linearGradient>
        </defs>
        <g className="hero-skyline">
          {[0, 800, 1600].map((x) => (
            <path key={x} d={SKYLINE} fillRule="evenodd" transform={`translate(${x} 4)`} />
          ))}
        </g>
        <rect x="0" y="123" width="1600" height="110" fill="url(#hero-ground)" />
        <g className="hero-river">
          <path d={`${wave((x) => 262 - 5 * Math.sin((2 * Math.PI * x) / 200), 2000)}V290H0Z`} />
        </g>
      </svg>
      <svg className="hero-sheet" viewBox="0 0 1600 280" preserveAspectRatio="xMidYMid slice">
        <defs>
          <clipPath id="hero-done">
            <rect x="0" y="0" width={RIDER_X} height="280" />
          </clipPath>
          <clipPath id="hero-ahead">
            <rect x={RIDER_X} y="0" width={BAR * BARS} height="280" />
          </clipPath>
        </defs>
        <g className="hero-scroll">
          {STAVE.map((line) => (
            <path key={line} className="hero-stave" d={wave((x) => line - 9 * Math.sin((2 * Math.PI * (x + 130)) / BAR))} />
          ))}
          {bars.map((x) => (
            <g key={x}>
              <path className="hero-stave" d={`M${x} ${STAVE[0] + 7}V${STAVE[4] + 7}`} />
              <text className="hero-time" x={x + 30} y="138">1</text>
              <text className="hero-time" x={x + 30} y="182">12</text>
            </g>
          ))}
          <path className="hero-ordinary" d={wave(ordinaryY)} />
          {bars.map((x) => (
            <g key={x} className="hero-steps" transform={`translate(${x + STEPS_AT} ${ordinaryY(STEPS_AT).toFixed(1)})`}>
              <path d="M-20 14h10v-9h10v-9h10v-9h10" />
              <circle cy="-34" r="12" />
              <text y="-28">!</text>
            </g>
          ))}
        </g>
        <g clipPath="url(#hero-ahead)">
          <g className="hero-scroll">
            <path className="hero-route hero-route-ahead" d={ROUTE} />
          </g>
        </g>
        <g clipPath="url(#hero-done)">
          <g className="hero-scroll">
            <path className="hero-route" d={ROUTE} />
          </g>
        </g>
        <g className="hero-scroll">
          {bars.flatMap((bar) =>
            STOPS.map(({ at, icon }) => {
              // When this stop reaches the rider, as a part of the 8 seconds; a negative delay starts mid-loop.
              const reached = (((at - RIDER_X) % BAR) + BAR) % BAR / BAR
              const delay = { animationDelay: `${(reached - 1) * SECONDS}s` }
              return (
                <g key={bar + at} transform={`translate(${bar + at} ${routeY(at).toFixed(1)})`}>
                  <circle className="hero-ring" r="18" style={delay} />
                  <g className="hero-note" style={delay}>
                    <path d="M17 -4V-58" />
                    <circle r="18" />
                    <text y="7">{icon}</text>
                  </g>
                </g>
              )
            }),
          )}
        </g>
        <g transform={`translate(${RIDER_X} ${MID})`}>
          <g className="hero-rider">
            <circle r="20" />
            <g transform="translate(-12 -12)">
              <circle cx="16" cy="4" r="1" />
              <path d="m18 19 1-7-6 1M5 8l3-3 5.5 3-2.36 3.5M4.24 14.5a5 5 0 0 0 6.88 6M13.76 17.5a5 5 0 0 0-6.88-6" />
            </g>
          </g>
        </g>
      </svg>
    </div>
  )
}
