// Above the plan map: how to use it, in a few plain lines. Open at first; it can be folded away.
export function MapHelp() {
  return (
    <details className="map-help big-map" open>
      <summary>How to use this map</summary>
      <ul>
        <li>
          <strong>Tap a part of the route</strong> to see its street, how steep it is and its surface.
        </li>
        <li>
          <strong>Can't get through somewhere?</strong> (roadworks, a lift that's out) Tap that part, then{' '}
          <strong>Block this part</strong>. We'll find a way round and show the detour. You can go back to the
          original route at any time.
        </li>
        <li>
          <strong>Tap a numbered stop</strong> for the place's details and photos.
        </li>
        <li>
          <strong>Zoom in</strong> (pinch, or scroll) to see street labels, crossings and toilets. Everything on the
          map is also listed under <strong>Along the route</strong>.
        </li>
      </ul>
    </details>
  )
}
