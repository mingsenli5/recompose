import { queryOptions } from '@tanstack/react-query'
import { venuesAPI } from './api'

// A name for each piece of venue data, so each venue is fetched once and remembered.
export const venuesQueries = {
  all: () => ['venues'] as const,
  list: () =>
    queryOptions({
      queryKey: [...venuesQueries.all(), 'list'] as const,
      queryFn: () => venuesAPI.getVenues(),
      retry: 1,
    }),
  detail: (id: string) =>
    queryOptions({
      queryKey: [...venuesQueries.all(), 'detail', id] as const,
      queryFn: () => venuesAPI.getVenue(id),
      retry: 1, // the venue list is a local file: if it fails once, say so rather than wait 7 s
    }),
}
