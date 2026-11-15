import type { Plan, RerouteRequest } from './types'

// The day as the back end needs it to work on it again (re-route round blocks, or find easier options):
// the plan's own stops, start, start time, stays and deadlines, and any blocked parts.
export function dayRequest(plan: Plan, blocked: string[]): RerouteRequest {
  const stays = Object.fromEntries(plan.stops.filter((s) => s.stay_minutes != null).map((s) => [s.venue_id, s.stay_minutes!]))
  return {
    profile: plan.profile,
    text: plan.request_text,
    start: plan.start,
    venue_ids: plan.stops.map((s) => s.venue_id),
    end: plan.end_point ?? null,
    blocked,
    start_time: plan.timing?.start ?? '10:00',
    start_asked: plan.timing?.start_asked ?? false,
    stays,
    arrive_by: plan.timing?.arrive_by ?? {},
  }
}
