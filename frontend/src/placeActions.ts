import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { venuesAPI } from './services/venues/api'
import { venuesQueries } from './services/venues/queries'
import type { PhotoCheck, Venue } from './services/venues/types'

// Feature 18: what can be done to one place on the Places page (from its pin's window, or the list): add or
// delete photos (Gemini then checks them all together), ask Gemini again, use the TLC's ready-made result, or
// delete the place. After each change, every map and list asks for the places again.
export function usePlaceActions(venue: Venue) {
  const queryClient = useQueryClient()
  const refresh = () => queryClient.invalidateQueries({ queryKey: venuesQueries.all() })
  const [result, setResult] = useState<PhotoCheck | null>(null)
  const done = (r: PhotoCheck) => {
    setResult(r)
    refresh()
  }
  const upload = useMutation({ mutationFn: (files: File[]) => venuesAPI.addPhotos(venue.id, files), onSuccess: done })
  const deletePhoto = useMutation({ mutationFn: (file: string) => venuesAPI.deletePhoto(venue.id, file), onSuccess: done })
  const again = useMutation({ mutationFn: () => venuesAPI.checkAgain(venue.id), onSuccess: done })
  const backup = useMutation({
    mutationFn: () => venuesAPI.useBackup(venue.id),
    onSuccess: () => {
      setResult(null)
      refresh()
    },
  })
  const remove = useMutation({ mutationFn: () => venuesAPI.deleteVenue(venue.id), onSuccess: refresh })
  const all = [upload, deletePhoto, again, backup, remove]
  return {
    upload, deletePhoto, again, backup, remove, result,
    busy: upload.isPending || deletePhoto.isPending || again.isPending,
    error: all.find((m) => m.isError)?.error?.message ?? null,
  }
}

// The place's state in words, the same everywhere.
export function placeStatus(v: Venue) {
  if (!v.checklist) return v.photos.length ? 'Photos not checked yet' : 'Not known: no photo yet'
  return v.checklist.checked_by ? 'Checked from photos' : 'Filled in by Gemini, not checked yet'
}

export const RESULT_CLASS: Record<PhotoCheck['gemini'], string> = {
  done: 'places-done', backup: 'places-note', failed: 'error', no_photos: 'places-note',
}
