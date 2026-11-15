// Shown while a plan is being made (Gemini takes 5 to 15 seconds): a route that keeps flowing between three
// stops, and one line saying what's happening. The words are read out; the drawing is decoration.
export function Composing({ words }: { words: string }) {
  return (
    <div className="composing" role="status">
      <svg viewBox="0 0 240 48" aria-hidden="true">
        <path d="M14 34C50 6 78 44 120 24S190 8 226 22" />
        <circle cx="14" cy="34" r="6" />
        <circle cx="120" cy="24" r="6" />
        <circle cx="226" cy="22" r="6" />
      </svg>
      <p>{words}</p>
    </div>
  )
}
