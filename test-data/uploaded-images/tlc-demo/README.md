# The TLC, for the live demo

`test-data/uploaded-images/` is where photos uploaded on the Places page live (a folder per added place, plus
added.json and removed.json); "Reset to defaults" empties it, except this folder. Only this folder is in git.

The Teaching and Learning Centre was taken out of the default venues on purpose: in the demo the team adds it
live on the Places page, uploads these 4 photos, and Gemini fills its checklist and boxes the problems.

- The 4 photos are the team's own (location and time removed), picked to show Gemini best: the entrance
  (IMG_5535), the café counter (IMG_5539), a toilet (IMG_5543) and the seating area (IMG_5545). The other 9 are
  in `test-data/tlc-more-photos/`.
- `checklist.json` is the ready-made result for these 4 photos: filled by Gemini, then checked by an AI review
  (Claude Code), not a person, which changed 6 answers and boxed 4 problems (marked "ai_review"). If Gemini fails on
  these photos (an error, no key, or no answer within 45 s), it loads by itself, with a plain note saying so;
  the "Use the TLC's ready-made result" button loads it by hand.
- Gemini isn't consistent: on these 4 photos it once boxed the counter and once boxed nothing. Rehearse.
- `venue.json` is the TLC's old entry in venues.json, for reference (name, type, where it is).
