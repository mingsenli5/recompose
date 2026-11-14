import type { Plan, PlanRequest } from './types'

// Every call to the back end about plans goes through here.
// The page calls /api/... only; vite.config.ts passes it on to FastAPI on port 8000.
export const planAPI = {
  getPlan: async (request: PlanRequest): Promise<Plan> => {
    const response = await fetch('/api/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(request),
    })
    if (!response.ok) throw new Error(`Couldn't make a plan (error ${response.status}). Please try again.`)
    return await response.json()
  },
}
