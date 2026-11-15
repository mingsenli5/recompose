import type { DirectRequest, EasierAnswer, PlanAnswer, PlanRequest, RerouteAnswer, RerouteRequest } from './types'

// Every call to the back end about plans goes through here.
// The page calls /api/... only; vite.config.ts passes it on to FastAPI on port 8000.
export const planAPI = {
  getPlan: (request: PlanRequest) => post<PlanAnswer>('/api/plan', request, "Couldn't make a plan"),
  // Straight there from the first map ("Go" / "Go here"), worked out by code.
  direct: (request: DirectRequest) => post<PlanAnswer>('/api/plan/direct', request, "Couldn't plan the way there"),
  // Feature 13: the same day, re-routed round blocked parts.
  reroute: (request: RerouteRequest) => post<RerouteAnswer>('/api/plan/reroute', request, "Couldn't re-route"),
  // Easier options for the same day: for each hard stop, an easier place of the same kind, or an honest "none".
  easier: (request: RerouteRequest) => post<EasierAnswer>('/api/plan/easier', request, "Couldn't look for easier options"),
}

async function post<T>(url: string, body: unknown, failed: string): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    // The back end explains refusals in plain words (e.g. a start outside the area we cover, or a block that
    // leaves no way round): show them.
    const answer = await response.json().catch(() => null)
    throw new Error(
      typeof answer?.detail === 'string' ? answer.detail : `${failed} (error ${response.status}). Please try again.`,
    )
  }
  return await response.json()
}
