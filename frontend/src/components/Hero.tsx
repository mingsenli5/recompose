import { useState } from 'react'
import { currentTheme, setTheme, type Theme } from '../theme'
import './Hero.css'

// The top of the page: the name, one line on what it does, the light / dark switch, and a drawing of
// Durham's peninsula as a contour map (the river's loop, the hill, a route that draws itself to three
// stops). The drawing is decoration only: it's not a real map and screen readers skip it.
export function Hero() {
  const [theme, setThemeState] = useState<Theme>(currentTheme)
  const other: Theme = theme === 'dark' ? 'light' : 'dark'
  return (
    <header className="hero">
      <PeninsulaDrawing />
      <div className="hero-inner">
        <button
          type="button"
          className="theme-switch"
          onClick={() => {
            setTheme(other)
            setThemeState(other)
          }}
        >
          <span aria-hidden="true">{theme === 'dark' ? '☀' : '☾'}</span> {other === 'dark' ? 'Dark' : 'Light'} mode
        </button>
        <h1>Recompose</h1>
        <p className="hero-line">Days out in Durham, planned around what you can manage.</p>
      </div>
    </header>
  )
}

const ROUTE =
  'M560 215C520 205 480 170 436 150C400 138 370 160 340 150C318 142 296 128 300 105C304 80 330 70 322 40C318 22 300 14 285 20'

function PeninsulaDrawing() {
  return (
    <svg className="hero-art" viewBox="0 0 640 280" preserveAspectRatio="xMaxYMid meet" aria-hidden="true">
      <g className="hero-contours">
        <path d="M100 0C55 80 50 170 90 250" />
        <path d="M150 20C110 80 100 160 140 230C150 250 150 270 140 290" />
        <path d="M470 40C520 70 540 130 520 200C512 230 520 260 540 290" />
        <path d="M510 20C570 60 590 140 570 210C562 245 575 270 590 290" />
        <path d="M560 0C620 50 640 150 622 220" />
        <path d="M310 60C350 58 372 90 368 125C364 165 335 190 300 186C262 182 248 150 252 118C256 84 278 62 310 60Z" />
        <path d="M310 82C336 80 350 100 348 124C346 150 328 166 304 164C280 162 270 142 272 120C274 98 290 83 310 82Z" />
        <path d="M310 102C322 101 330 111 329 123C328 137 319 145 307 144C295 143 290 133 291 122C292 110 300 103 310 102Z" />
      </g>
      <path
        className="hero-river"
        pathLength={1}
        d="M215 -10C190 60 170 130 215 195C255 250 345 262 400 215C450 172 440 100 425 50C418 25 440 5 480 -10"
      />
      <path className="hero-route" pathLength={1} d={ROUTE} />
      <circle className="hero-start" cx="560" cy="215" r="7" />
      <g className="hero-stops">
        <circle cx="340" cy="150" r="9" />
        <circle cx="300" cy="105" r="9" />
        <circle cx="285" cy="20" r="9" />
      </g>
      <circle className="hero-walker" r="6" style={{ offsetPath: `path('${ROUTE}')` }} />
    </svg>
  )
}
