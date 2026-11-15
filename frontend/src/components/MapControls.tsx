import { LAYER_ORDER, LAYER_WORDS, type Layer, type MapView } from '../mapLayers'

// Above the plan map: colour the route by how sure we are or by steepness, and which layers to show.
export function MapControls({ view, onView, layers, onLayers }: {
  view: MapView
  onView: (view: MapView) => void
  layers: Layer[]
  onLayers: (layers: Layer[]) => void
}) {
  return (
    <div className="map-controls">
      <fieldset>
        <legend>Colour the route by</legend>
        <label>
          <input type="radio" name="map-view" checked={view === 'steep'} onChange={() => onView('steep')} /> Steepness
        </label>
        <label>
          <input type="radio" name="map-view" checked={view === 'sure'} onChange={() => onView('sure')} /> How sure we are
        </label>
      </fieldset>
      <fieldset>
        <legend>Show on the map</legend>
        {LAYER_ORDER.map((layer) => (
          <label key={layer}>
            <input
              type="checkbox"
              checked={layers.includes(layer)}
              onChange={(e) => onLayers(e.target.checked ? [...layers, layer] : layers.filter((l) => l !== layer))}
            />{' '}
            {LAYER_WORDS[layer]}
          </label>
        ))}
      </fieldset>
    </div>
  )
}
