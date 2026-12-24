# Outfits + cloth drape: finished

Use `models/couple_studio_outfits.glb`. `couple_studio.glb` (original) and `couple_studio_physics_v1.glb` (older attempt) are untouched.

## What is in it
- Husband: `classic` (brown coat) or `parka` (mustard fur-hood parka, grey turtleneck, tweed flat cap, ivory trousers, gold khussa).
- Wife: `classic` (maroon coat) or `granny` (floral long dress, ruffled apron, ivory gloves, black croc pumps with gold chain).
- Both characters can switch independently, at any moment of any clip.

## How to switch
All outfits are in the scene, so a loader must pick one per character. `outfits.js` does that:

```js
const outfits = Outfits.attach(gltf.scene);   // both start classic
outfits.set('wife', 'granny');
const cue = outfits.timeline([{t:0}, {t:12.5, wife:'granny'}, {t:21, husband:'parka'}]);
cue(videoTimeInSeconds);                      // every frame
```

Without this call a viewer shows both outfits on top of each other. `viewer.html` already does it and has buttons.

## How the cloth works
Hips and legs are static in all 7 couple clips, so each coat / skirt / parka hem is draped once on the seated pose
(taut drape over lap, knees and seat + XPBD relax) and stored as a morph target `seated`, set to 1 by every couple clip.
The old `Cloth_Coat_*` bone tracks are not used and were dropped from this file.
If a future clip moves the legs, that clip will need its own drape.

## Rebuild
```
python3 outfit_work/src/outfits/make.py              # writes models/couple_studio_outfits.glb
python3 outfit_work/src/outfits/verify_lossless.py models/couple_studio_outfits.glb
```
Needs numpy, scipy, numba, pillow. `check.py` measures leg poke-through (slow).

## Solo narrator winter looks and glasses (v4, v5, v6)

Built from the 2026-12-19 v3 file by `outfit_work/src/winter_solo/`. v4 = classic + camel overcoat, v5 = classic + knit cardigan,
v6 = classic + shearling jacket. All three have the glasses (`outfits.accessory('glasses', false)` hides them). The black
overcoat is left out of these files and stays in v3. Rebuild: `cd outfit_work/src/winter_solo && python3 tex.py &&
python3 assemble.py OUT.glb camel` (or `knit`, `shearling`).
