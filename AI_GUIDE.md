# `couple_studio.glb` — guide for the AI making the video

Old husband (left) and wife (right), seated side by side in their room. glTF 2.0,
self-contained, **metres, Y up, front facing +Z**.
Target output: **9:16 video, 1080×1920**, rendered with three.js.

Reference render: [`preview.png`](preview.png) — both seated · his close-up · both waving.

---

## 0. What is in the file

| | |
|---|---|
| File | `models/couple_studio.glb` — 50.38 MB |
| Nodes / meshes | 496 / 72 (in 78 mesh nodes — chair and tree meshes are reused) |
| Triangles | 460,018 |
| Materials | 118 (67 room + 26 husband + 25 wife) |
| Textures | 27 images / 36 texture slots |
| Skins | **2** — 179 joints (husband), 227 joints (wife, includes hair chains) |
| Blendshapes | 67 per character |
| Extensions | `KHR_lights_punctual`, `KHR_materials_emissive_strength`, `KHR_materials_specular`, `KHR_materials_unlit` |
| Extent | 23.82 × 12.34 × 23.33 m — this includes the exterior garden backdrop |

The interior set, the two characters, three lights and six cameras are all in this one
file. It needs no external textures and no external binaries.

---

## 1. Scene graph contract

The scene is **flat**: 82 root nodes, no wrapper transform. Everything sits at the root.
Grouped by role below — the left-hand labels are *not* nodes, only the right-hand names are.

```
Narrator        → 4 children   Body, Face, Hair  + rig root "Hips"      (179 joints)
Wife            → 4 children   Wife_Armature, Wife_Body, Wife_Face, Wife_Hair (227 joints)
Chair_Husband   → translation (-0.31, 0, -2.14)
Chair_Wife      → translation ( 0.67, 0, -2.14)
room set        → Floor, Ceiling, Wall_*, Window_*, Daybed_*, Pillow_*,
                  Painting_*, Lamp_*, SideTable, Books, Vase, Flowers,
                  Plant_*, Rug, Desk, Mic_BoomArm, Headphones, Mug,
                  Notebook*, Pencil, OnAir_Sign, OnAir_Glow
exterior        → Ground_Grass, Backdrop_Garden, Bush_0…12, Hydrangea_0…3,
                  Tree_Oak_*, Tree_Birch_*
lights          → Light_Sun (directional), Light_Fill (point), Light_Lamp (point)
cameras         → Cam_Room, Cam_Talk, Cam_Close,
                  Cam_Two_9x16, Cam_Husband_9x16, Cam_Wife_9x16
```

- The two chairs are **0.98 m apart** on the same Z plane (`z = -2.14`); the couple faces
  `+Z`, toward the cameras.
- Husband's rig root is `Hips`; the wife's is `Wife_Hips`, and all of her bones are
  prefixed `Wife_`. That prefix is how you tell their bones apart.
- `Wife` carries 12 hair chains (`Wife_Hair_s00…s11`, four bones each) — 48 joints of
  secondary motion. Do not disable them; they are the difference between her hair hanging
  and her hair moving.
- Both characters have **67 blendshapes**. Mesh node names are prefixed for the wife:
  the husband is `Body` / `Face` / `Hair` (`skin 0`), the wife is `Wife_Body` /
  `Wife_Face` / `Wife_Hair` (`skin 1`). The `Narrator` group also holds the rig root
  `Hips`; the `Wife` group holds `Wife_Armature` plus her three meshes.
- 72 unique meshes are instanced across **78 mesh nodes** — `Chair_Wife` reuses the
  husband's chair mesh, and the trees reuse theirs. Count nodes, not meshes, when you
  iterate the scene.

---

## 2. Cameras (inside the file)

Six perspective cameras, no rotation on any node — each looks down its own **−Z**.
`yfov` is **vertical**; set the render aspect to 9/16 to get the authored framing.

| Node | Use | yfov | Position (x, y, z) |
|---|---|---|---|
| `Cam_Two_9x16` | **both of them** — the default shot | 42.0° | 0.18, 1.18, 2.00 |
| `Cam_Husband_9x16` | his close-up | 36.0° | −0.20, 1.18, −0.45 |
| `Cam_Wife_9x16` | her close-up | 36.0° | 0.56, 1.12, −0.45 |
| `Cam_Room` | wide room establishing shot | 76.3° | 0.00, 1.10, 0.00 |
| `Cam_Talk` | medium, room only | 42.0° | 0.06, 1.13, 0.12 |
| `Cam_Close` | tighter single, room only | 33.0° | 0.17, 1.19, −0.95 |

Use the three `_9x16` cameras for the deliverable. `Cam_Room` / `Cam_Talk` / `Cam_Close`
are landscape-ish and will not compose cleanly in 9:16.

> Names are exact — `Cam_Two_9x16`, not `Cam_Two`. Look them up with `getObjectByName`
> and fail loudly if the result is null, rather than silently falling back to a default
> view.

---

## 3. Animation contract — read this before you blend

**Each couple clip drives BOTH characters equally.** Measured per clip:

| Clip | Husband channels | Wife channels | Scene channels | Duration |
|---|---|---|---|---|
| `Both_Idle` | 538 | 538 | 0 | 8.04 s |
| `Husband_Talks` | 538 | 538 | 0 | 8.04 s |
| `Wife_Talks` | 538 | 538 | 0 | 8.04 s |
| `Both_Talk` | 538 | 538 | 0 | 6.25 s |
| `Husband_Waves` | 538 | 538 | 0 | 8.04 s |
| `Wife_Waves` | 538 | 538 | 0 | 8.04 s |
| `Both_Wave` | 538 | 538 | 0 | 3.62 s |
| `Ambient` | 0 | 0 | 26 | 4.04 s |
| `LampSwing` | 0 | 0 | 1 | 3.54 s |
| `WindowOpen` | 0 | 0 | 2 | 4.38 s |

Consequences:

1. A couple clip is a **complete two-character pose**, not one character's performance.
   `Husband_Talks` also keys the wife into *her* listening pose. You cannot layer
   `Wife_Waves` on top of `Husband_Talks` and expect a clean result — both clips own the
   same 1076 channels.
2. **Play one couple clip at a time**, crossfade **≈ 0.30 s** between them.
3. The three **room loops are safe to layer** — they key only scene nodes, never
   characters. Play `Ambient`, `LampSwing`, `WindowOpen` on a second mixer alongside
   whichever couple clip is running.
4. **Talking is a preset mouth/body motion, not lip sync.** Do not attempt to match
   phonemes. If the read must look synced, cut to the other character or to a prop on the
   syllable boundaries.
5. Clip lengths differ (`Both_Wave` 3.62 s vs `Husband_Talks` 8.04 s), so never schedule
   two 8 s slots blindly — read `clip.duration` and use `LoopOnce`, then hold the last
   frame if a shot runs long.

---

## 4. Render recipe

```js
const {scene, cameras, animations} = await loader.loadAsync('models/couple_studio.glb');
```

1. **Dim the file's own lights to 8 %**, then add your own lighting:
   ```js
   scene.traverse(o => { if (o.isLight) o.intensity *= 0.08; });
   scene.add(new THREE.HemisphereLight(0xcfe0ff, 0x4a3b30, 1.3));
   const key = new THREE.DirectionalLight(0xfff0d8, 1.6);
   key.position.set(2, 4, 3); scene.add(key);
   ```
   (`Light_Sun` is warm directional 2.6, `Light_Fill` point 2.5, `Light_Lamp` point 1.0 —
   the lamp is the orange practical under the wall light.)
2. `renderer.outputColorSpace = THREE.SRGBColorSpace` and
   `renderer.toneMapping = THREE.ACESFilmicToneMapping`.
3. **`frustumCulled = false` on every `SkinnedMesh`.** The skinning bounds are authored
   for a standing pose; without this the seated characters can vanish when the camera
   moves close.
4. Set `renderer.setSize(1080, 1920)`, camera aspect `1080/1920`, and copy the camera
   node's `position` + `quaternion` (plus its FOV) onto your render camera.
5. **Do not move the chairs or the characters.** The seated poses, the hair chains and the
   chair contact are all authored for these two positions. Re-seating them means
   re-authoring everything.
6. Shadows are optional; the set reads fine without them and skipping them is much faster
   at 1080×1920.

A working reference implementation of this exact recipe is [`viewer.html`](viewer.html)
in this repo — it loads this file, dims the lights, disables culling and plays the clips.

---

## 5. Quiz round (~8 s)

1. `Cam_Two_9x16`, `Both_Idle` — offer appears on screen, e.g.
   *"$1,000, but no tea ever again. TAKE or PASS?"*
2. 3-second countdown.
3. `Cam_Husband_9x16`, `Husband_Talks` — his choice.
4. `Cam_Wife_9x16`, `Wife_Talks` — her choice.
5. `Cam_Two_9x16`, `Both_Talk` or a wave — the jab.

Keep question text in the **top quarter** of the frame, clear of faces. Both faces sit in
the middle third of the 9:16 frame; the bottom fifth is the rug and their hands.

---

## 6. Safe edits, and what not to touch

Safe:

- add or remove lights, cameras, render settings
- layer the three room loops
- hide the exterior (`Ground_Grass`, `Backdrop_Garden`, `Bush_*`, `Hydrangea_*`,
  `Tree_*`) if you need a clean interior — the room is closed without them
- swap the room's materials for a re-grade

Not safe:

- renaming nodes, reordering joints, or re-exporting with a different skeleton — the
  clips address bones by index and by name; either breaks silently
- baking or trimming the animations before export
- collapsing the 118 materials — each is a distinct flat colour / vertex-colour source
- moving `Chair_Husband`, `Chair_Wife`, `Narrator`, `Wife`
- targeting mobile — 460k triangles and 27 textures is a desktop/WebGL budget

---

## 7. Verification

```
460,018 triangles · 496 nodes · 72 meshes · 118 materials · 27 images
2 skins (179 + 227 joints) · 67 blendshapes · 10 animations · 6 cameras · 3 lights
SHA-256  907462948945a7f1d2db4fe634dce8baf23f134c4894c02e22b3d75445fe1e29
```

Sanity checks before you render:

- `scene.getObjectByName('Cam_Two_9x16')` is **not** null
- `animations.length === 10` and each clip's `duration` matches the table in §3
- `Narrator` and `Wife` both exist, and `Wife_Hair_s00_b0` exists (if it does not, you
  loaded `studio_v2` or `room` by mistake — this guide is only for `couple_studio.glb`)
- every `SkinnedMesh` has `frustumCulled === false`

---

## 8. Which file am I looking at?

| File | Has | Use it for |
|---|---|---|
| `couple_studio.glb` | room + husband **and** wife, 6 cameras, 10 clips | **this guide** — the quiz / dialogue shot |
| `studio_v2_full_scene.glb` | room + husband only, 16 clips | single-narrator shots |
| `room_interior_set.glb` | room only, 7 clips | your own staging |
| `narrator_old_man_M008.glb` | husband alone | portrait / insert |
| `narrator_old_woman_M009.glb` | wife alone | portrait / insert |
