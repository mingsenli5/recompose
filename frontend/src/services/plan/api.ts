import type { PlanAnswer, PlanRequest, RerouteAnswer, RerouteRequest } from './types'

// Every call to the back end about plans goes through here.
// The page calls /api/... only; vite.config.ts passes it on to FastAPI on port 8000.
export const planAPI = {
  getPlan: (request: PlanRequest) => post<PlanAnswer>('/api/plan', request, "Couldn't make a plan"),
  // Feature 13: the same day, re-routed round blocked parts.
  reroute: (request: RerouteRequest) => post<RerouteAnswer>('/api/plan/reroute', request, "Couldn't re-route"),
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
