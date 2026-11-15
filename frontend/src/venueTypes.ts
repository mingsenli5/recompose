import type { Venue } from './services/venues/types'

// Each kind of venue in words, the same on every map and list.
export const TYPE_WORDS: Record<Venue['type'], string> = {
  cafe: 'Café',
  food: 'Food',
  attraction: 'Attraction',
  library: 'Library or study space',
  shop: 'Shop',
  station: 'Station',
}
