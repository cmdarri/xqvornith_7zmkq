# AI Street Interview: handoff note (written by Claude for Claude)

## What the user wants (series idea)
- Series "AI street interview": the old-man narrator asks random strangers a question. Each stranger is an AI model (says its name, e.g. "Claude"), then answers a yes/no question like "is there a God?". Each episode: a new random street and stranger. Idea of a "100 AI models" video: a busy street, narrator goes to one NPC, "can I ask you something?", the NPC turns to him, then he moves to the next.
- NPCs come from repo cmdarri/fraz-world-assets (02_MODELS/people, 50 files, about 30 distinct modern people; M001-M007 are the same girl, M012-M020 are 1850s costumes, military ones too). Street pieces are in the same repo (road M131, buildings M102/M107/M108/M114/M115/M121, lamps M053/M070, tree M143, stall M056, vehicles M079/M080/M082/M088/M097).
- The user says the models were made with me, so licence is clean.
- User rule: load only 2 to 3 FULL-detail models at a time (narrator + the answerer, 3rd only if two answer together). Background must be light.
- File size does not matter. Do not compress assets beyond lossless gzip. Deliver a single HTML (no rendered video). Reply: "confused? just ask".

## NEW direction (latest message, not built yet)
Narrator and interviewee stand NEXT TO EACH OTHER, both facing the camera; narrator holds a mic and brings it close to the stranger's mouth when he answers (back to himself when asking). I proposed and they liked: medium two-shot from the front plus push-ins on each speaker (camera moves only, no re-posing), camera on the pavement, people at the kerb so the background is road + traffic + opposite buildings. Episode flow: narrator walks in from the side and stops beside the stranger who is walking past, the stranger stops and turns to the camera, Q and A with mic swing, stranger leaves, narrator turns to find the next one.
TO BUILD: (1) a mic prop (none exists in the repo; make a simple handheld news mic, add it to fraz-world-assets), (2) mic-holding arm pose set by code so it stays in the hand during the swing (like the paper-in-hand in the narrator studio), (3) avoid the mic clipping the face, (4) new camera shots. They also asked me to confirm the mic style (plain black handheld, or small flag with a channel name); they had not answered.
Later ideas: "who are you?" beat with a model name tag and counter (14/100), YES/NO tally, cheap background pedestrians (not built; only traffic exists now).

## Test made (v1, side-on talk version): "AI Street Interview Test 9x16.html"
Test audio street_interview.mp3 (22 s): narrator "Excuse me, can I ask you something?", stranger [hurry][busy][slightly annoyed] "Yeah, yeah, make it quick, mate... I'm already late!", narrator "what you think about GTA 6", stranger surprised / sharp exhale / chuckling / excited, then "Alright, gotta go!". Speakers by time: narrator 0-2.55 and 6.55-8.95 s, stranger 2.72-6.45, 9.0-19.9, 20.4-22.0.
- Narrator = fraz-narrator-studio/models/narrator_old_man_M008.glb (plain, no cloth physics). Stranger = people/M032 (beanie, green bomber).
- All people share the same 179-bone rig, clips Idle/Walk/Talk/Wave/ExpressionTour, 67 face blendshapes (ARKit 52 + viseme_*). Walk: stride 1.28 m per 1.1 s cycle, in place, model faces +Z. People are about 1.72 m (catalog height column is unreliable).
- Gotchas: models contain collider meshes (COL_*, UCX_*, collider_debug, interact_*) and lights: strip them on load or you get green translucent slabs. Road M131 is 20 m long, width 16.2 m, road |z|<4.5, sidewalk top y=0.18, rotate -90 deg about Y to run along X.
- No whisper model could be downloaded (HF blocked) so lipsync is computed from the audio (LPC formants + loudness, lipsync.py -> lip.json, 50 fps, 8 channels: jaw aa E I O U SS close). Word timings (like couple.zip) would make it tighter, ask for them.
- Audio first failed for the user (HTMLAudio + blob URL). Now WebAudio decodeAudioData + BufferSource; tested decoding and running state headless but nobody has confirmed hearing it. If still silent, ask where they open it (Chrome desktop / phone / in-app preview) and ship a separate mp3.
- Page: three.js bundled with esbuild, assets gzip+base64 embedded (about 19 MB). Has play/slider/Record video (MediaRecorder). Deterministic window.__dbg.at(t) for stills; screenshot with playwright + /usr/bin/google-chrome (swiftshader flags).

## Files here
main.js (scene, choreography, camera, moods), build.py (embeds assets; paths point to /home/claude/... clones and the upload path, adjust), lipsync.py (expects /tmp/work/a.wav 16 kHz mono from the mp3), lip.json, the built HTML, the test mp3.
To rebuild: npm i three esbuild in a folder with src/main.js, run build.py after fixing paths. Clone fraz-world-assets and fraz-narrator-studio (one clone at a time, shallow, long timeout).
