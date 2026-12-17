# READ ME FIRST: AI_stops_Racists_9x16_Eiwilmf.html

Note from Claude to the next Claude session (written 2026-12-17).
The user said we have work to do on this video file and will point you to this note.
They have **not said what changes yet**. Read this, then ask/wait for the actual task. Don't edit anything before that.

## What it is
`renders/AI_stops_Racists_9x16_Eiwilmf.html` (~20.6 MB). One self-contained HTML file that plays and records a
9:16 video (1080x1920). Page title: "AI Rates Racists - 9:16". On-screen title: "AI RATES RACISTS".
The narrator counts down the "top five most racist people in history" (images: Hitler, Rhodes, Jackson, Leopold, Himmler).

## Layout
- Top half (1080x960, 2D canvas): portraits with Ken Burns moves + article cards with animated yellow highlights.
- Bottom half (1080x960): live three.js render of the 3D studio/narrator.
- Seam at y=960: white line that opens up around the title text (`__seam(t)`).

## What's inside
- `<script type=text/plain id=glb>`   base64 of a gzipped GLB (~13.5 MB text), the 3D scene/model
- `<script type=text/plain id=voice>` base64 MP3, voiceover (~1.45 MB)
- `<script type=text/plain id=music>` base64 MP3, music (~1.26 MB)
- `<script type=text/plain id=vis>`   JSON, top-half visuals (~3.1 MB):
  - `img`: data URLs `p_*` = portraits (jpeg), `a_*` = article images (png; himmler, hitler, rhodes, jackson)
  - `seq`: ordered layers. `kind:"photo"` {img,t0,t1,z0,z1,f0,f1,fit} or
    `kind:"art"` {img,t0,t1,cam:[[t,x,y,zoom]...],hl:[{x0,y0,x1,y1,a,b,seed}]}
    (hl = highlight box in image px, drawn from time a to b)
  - `fade`: crossfade seconds (0.3)
- `<script type=module>` at the end: minified three.js + scene code + player (~745 KB). There is no unminified source in the file.

## Useful spots in the minified code
- `__top(t)`, `__photo`, `__art`: top-half drawing
- `__seam(t)`: divider + title and when the title shows
- `__cam`: 3D camera keyframes
- `words:[[start,end,"word"],...]`: word timings for the voiceover
- `Pi=cs.dur`: video duration
- `rc.onclick`: recording (MediaRecorder, 30 fps, 12 Mbps, mp4 or webm)
- `window.__dbg.at(t, zoom)`: render a given second (handy for headless screenshots)

## How to work on it
- Never cat/Read the whole file, it will flood context. Use Python (regex on the script ids) and print slices.
- Image / timing / highlight changes: parse the `vis` JSON, edit, write it back into the same tag.
- Voice or music swap: replace the base64 in that tag (new voice means `words` timings and `seq` times need redoing).
- Code changes: targeted string replace in the module script, assert the match is unique.
- Verify by rendering frames in headless Chrome (`__dbg.at`) before sending or pushing.
- Controls when opened: play/space, arrows ±5s, Face zoom, Music on/off, Record video. Recording needs desktop Chrome.

## User's standing likes for these videos
- Article cards in their own style, text from real web pages, source link clearly visible.
- If unsure what they want, just ask.

## Related
- Newer outfit-switchable couple model is in the repo (`models/couple_studio_outfits.glb`, see `outfit_work/HANDOFF.md`). Separate work, not used by this video as far as I know.
