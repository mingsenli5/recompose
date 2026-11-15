import type { PlanAnswer, PlanRequest } from './types'

// Every call to the back end about plans goes through here.
// The page calls /api/... only; vite.config.ts passes it on to FastAPI on port 8000.
export const planAPI = {
  getPlan: async (request: PlanRequest): Promise<PlanAnswer> => {
    const response = await fetch('/api/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    })
    if (!response.ok) {
      // The back end explains refusals in plain words (e.g. a start outside the area we cover): show them.
      const body = await response.json().catch(() => null)
      throw new Error(
        typeof body?.detail === 'string'
          ? body.detail
          : `Couldn't make a plan (error ${response.status}). Please try again.`,
      )
    }
    return await response.json()
  },
}
