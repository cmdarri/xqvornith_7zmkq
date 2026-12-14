# Narrator Studio — 3D Set

A private, self-contained kit for the **narrator studio** scene: the studio set, the
staged scene, and both elderly narrator characters.

Everything here is glTF 2.0 binary (`.glb`), opens by double-click with the included
viewer, and needs no engine, no plugins and no internet.

---

## What is inside

| # | Asset | File | Size | Triangles | Animations |
|---|-------|------|------|-----------|------------|
| 1 | **Full scene** — studio set *with* the seated narrator | `models/studio_v2_full_scene.glb` | 28.38 MB | 264,435 | **16** |
| 2 | **Studio set** — the empty room | `models/room_interior_set.glb` | 9.50 MB | 136,170 | 7 |
| 3 | **Old man narrator** — overcoat, standalone | `models/narrator_old_man_M008.glb` | 12.99 MB | 128,265 | 6 |
| 4 | **Old woman narrator** — hair physics, standalone | `models/narrator_old_woman_M009.glb` | 14.25 MB | 195,583 | 6 |

Total: **65.1 MB**.

### 1. `studio_v2_full_scene.glb` — the shot, ready to play

The complete studio: room, furniture, props, exterior backdrop **and** the rigged old-man
narrator seated in the chair. This is the one to open if you want to see the scene as it
is meant to look.

| | |
|---|---|
| Meshes / materials | 69 / 93 |
| Textures | 27 images (36 texture slots) |
| Rig | 1 skin, **179 joints**, 67 blendshapes |
| Extent | 23.82 × 9.60 × 23.33 m (includes exterior backdrop) |
| Extensions | `KHR_lights_punctual`, `KHR_materials_emissive_strength`, `KHR_materials_specular`, `KHR_materials_unlit` |

Animations (16):

```
WindowOpen   DrawersOpen  LampSwing    Ambient      NotebookOpen  OnAirBlink
CameraPushIn SitIdle      SitTalk      SitWave      StandUp       SitDown
StandIdle    SipCoffee    Gag_WindowOpen            Gag_WindowClose
```

`SitIdle / SitTalk / SitWave / SipCoffee` drive the narrator **in the chair**;
`SitDown / StandUp / StandIdle` are the transitions; the first seven drive the room props;
`CameraPushIn` is an authored camera move.

> **How it was built — verified, not assumed:** the file contains exactly the room's
> 66 meshes + 3 character meshes (`Body`, `Face`, `Hair`), and 67 room materials + 26
> character materials. All 26 character materials (`coat_vc`, `hair_white`, `skin`, …) are
> an exact name match for the M008 old-man narrator, and the skin is the same **179-joint**
> rig as M008 (M009 uses 227). So: *this scene = `room_interior_set` + `narrator_old_man_M008`*.

### 2. `room_interior_set.glb` — the empty set

Same room without the character, so you can drop in either narrator yourself.

Meshes / materials 66 / 67 · 27 images · 7 prop animations · **no rig**.
Same 23.82 × 9.60 × 23.33 m extent. Use it when you need the set clean for a custom shot.

### 3. `narrator_old_man_M008.glb` — old man narrator

| | |
|---|---|
| Meshes / materials | 3 (`Body`, `Face`, `Hair`) / 26 |
| Rig | 1 skin, **179 joints**, 67 blendshapes |
| Textures | none — vertex colours + parametric materials (26 material slots) |
| Height | **1.72 m** (0.95 × 1.72 × 0.41 m) |
| Animations | `Idle` `Walk` `Wave` `Talk` `ExpressionTour` `ExpressionSheet` |

White hair, buttoned overcoat with simulated coat tails, bowtie, shoes.

### 4. `narrator_old_woman_M009.glb` — old woman narrator

| | |
|---|---|
| Meshes / materials | 3 (`Body`, `Face`, `Hair`) / 25 |
| Rig | 1 skin, **227 joints**, 67 blendshapes |
| Textures | none — vertex colours + parametric materials |
| Height | **1.64 m** (0.87 × 1.64 × 0.36 m) |
| Animations | `Idle` `Walk` `Wave` `Talk` `ExpressionTour` `ExpressionSheet` |

The same six clip names as M008, so she is a direct swap for the old man. Her extra
48 joints are the hair-physics chains — her hair swings and settles on its own.

**Both characters share the same 67 blendshapes** (`ExpressionTour` and `ExpressionSheet`
walk through the face set), so facial animation is interchangeable between them.

---

## Open it

### Double-click `START_VIEWER.bat` (recommended)

Starts a tiny local web server and opens the viewer in your browser. Pick any of the four
assets from the buttons on the left. A black console window stays open — close it (or
press `Ctrl+C`) when you are done.

### Or open `viewer.html` directly

No server needed. Drag any `.glb` from `models/` onto the page (or use **Choose .glb…**).
The quick buttons need the server, because browsers block `fetch` on `file://`.

### In the viewer

- **Orbit** — left-drag · **zoom** — scroll · **pan** — right-drag
- **Auto-rotate**, **Wireframe**, **Reset view**
- **Animation dropdown + Play/Pause** — all clips are loaded and switchable
- Live readout: triangles, clip count, and bounding box in metres

---

## Repository layout

```
NARRATOR_STUDIO/
├─ models/
│  ├─ studio_v2_full_scene.glb      full scene (room + seated narrator)
│  ├─ room_interior_set.glb         empty studio set
│  ├─ narrator_old_man_M008.glb     old man narrator
│  └─ narrator_old_woman_M009.glb   old woman narrator
├─ viewer.html                      the 3D viewer (UI)
├─ viewer.bundle.js                 three.js + GLTFLoader + OrbitControls
├─ start_viewer.py                  local server, random free port
├─ START_VIEWER.bat                 double-click launcher
├─ MANIFEST.json                    machine-readable facts per file
├─ SHA256SUMS.txt                   integrity hashes
└─ README.md
```

The `M###` numbers are permanent asset IDs from the main `3D_LIBRARY` catalogue, kept so
this repo stays traceable back to the master index.

---

## Integrity

Verify a download with:

```powershell
Get-FileHash .\models\studio_v2_full_scene.glb -Algorithm SHA256
```

```
0d00fccf627696044c0dda870621b1994abbdf042c5983341cf14f11067c7670  narrator_old_man_M008.glb
f611d49483be667bc672094667e58e7917f824f214eecb605ed73d757a3c4821  narrator_old_woman_M009.glb
843f65b323e0a2b70b7dcc8f234bdd58d81359a8687136effd7e35776e26c71b  room_interior_set.glb
bfdf96b39cc564201bfd30c8a0a447bcade3f9cbf58daf3cf4092308a2bc3929  studio_v2_full_scene.glb
```

---

## Provenance & licensing

All four models are original procedural output. Nothing is licensed in from a third-party
asset store, no stock textures are embedded, and no third-party meshes or rigs are
included.

- Characters — built with a procedural rigged-character builder; the coat is an XPBD cloth
  bake bound to bone chains. Textures are vertex colours only.
- Studio set and full scene — exported from Blender (`Khronos glTF Blender I/O v4.5.51`).

No license file is included because none has been chosen yet. Treat the repository as
private/all-rights-reserved until that decision is made.

---

## Notes

- **WebGL / desktop target.** ~293k triangles and 27 textures in the full scene is
  comfortable on a desktop GPU; it is not tuned for mobile.
- The characters are **1.6–1.7 m** tall, so if you composite them into the 23 m backdrop,
  scale by scene units rather than by eye.
- `studio_v2_full_scene.glb` embeds its own lights (`KHR_lights_punctual`). The viewer dims
  imported lights to 8 % so they do not blow out its own lighting rig.
