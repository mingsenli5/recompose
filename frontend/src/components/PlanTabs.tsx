// Above the plan map: "Your route" (the map, against the ordinary shortest way) and "Easier options" (easier
// places for the stops that make the day hard). The page shows the chosen one under these tabs.
export type PlanTab = 'route' | 'easier'

export function PlanTabs({ tab, onTab, hard }: { tab: PlanTab; onTab: (tab: PlanTab) => void; hard: boolean }) {
  const tabs: [PlanTab, string][] = [
    ['route', 'Your route'],
    ['easier', hard ? 'Easier options' : 'Easier options (your day is already good)'],
  ]
  return (
    <div className="plan-tabs big-map" role="tablist" aria-label="Plan map">
      {tabs.map(([id, label]) => (
        <button key={id} type="button" role="tab" aria-selected={tab === id} className={tab === id ? 'active' : ''} onClick={() => onTab(id)}>
          {label}
        </button>
      ))}
    </div>
  )
}
