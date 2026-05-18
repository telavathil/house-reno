# VR Walkthrough V1 — Design Spec

**Date:** 2026-05-16
**Status:** Approved (awaiting implementation plan)
**Author:** Tobin Elavathil

## Goal

Produce a Meta Quest 3 application that lets the author walk around a 3D model
of 60 Blackthorn Ave in VR. The primary purpose is **documentation / time
capsule**: capturing the house in its current state so future-Tobin can step
back into it after the renovation is complete. A secondary purpose is using
the project as a vehicle to learn Unity + Meta XR SDK + Quest deployment.

## Decisions summary

| Question | Decision |
|---|---|
| Engine | Unity 6 LTS + Meta XR All-in-One SDK |
| V1 scope | Exterior shell only (already modeled in `build_60_blackthorn_exterior.py`) |
| Audience | Author only (no distribution) |
| Locomotion | Teleport (Meta XR Interaction SDK) |
| Versioning across reno stages | Deferred — V1 is a single snapshot |
| Fidelity | Recognizable as a house: 5 PBR materials, baked lighting, sun, skybox, ground |
| `.blend` in git | Git LFS |
| `.glb` in git | Git LFS |

## Architecture

Four units, each with one responsibility, communicating through file artifacts:

```
Blender script  →  .blend file  →  .glb file  →  Unity project  →  Quest 3 APK
(CAD → meshes)    (Blender SoT)    (interchange)  (XR + materials)
```

- **Blender script** (`build_60_blackthorn_exterior.py`, already exists):
  authoritative source of geometry. CAD measurements live as named constants.
- **`.blend` file**: Blender working file. Treated as a build artifact —
  regenerable from the script. Stored in git via LFS.
- **`.glb` file**: glTF 2.0 binary. The contract between Blender and the game
  engine. Stored in git via LFS.
- **Unity project**: imports the `.glb`, adds the XR rig, teleport,
  materials, lighting, and builds an Android APK targeting Quest 3.

**Why this shape:** each unit can be reasoned about and changed in isolation.
The Unity layer could be replaced with Unreal/Godot in the future by swapping
only the last box. The Blender script can be rewritten without touching Unity
as long as the `.glb` interface stays stable. Treating the `.blend` as
regenerable keeps the Python script as the reviewed source of truth.

## Components

### Blender script — `build_60_blackthorn_exterior.py`

Exists. Builds CAD-accurate exterior geometry organized into named
collections (`01_Exterior/Shell`, `01_Exterior/Roof`, `01_Exterior/Openings`,
`01_Exterior/Trim`, `01_Exterior/Front_Porch`, `01_Exterior/Ground`, plus
empty placeholder collections for later stages).

- **Interface:** run inside Blender → writes a `.blend` file to disk
- **V1 changes:** likely none; may add named material assignments for
  downstream Unity material binding

### glTF export step (manual for V1)

Manual `File → Export → glTF 2.0` step inside Blender.

- **Settings:** Format = GLB, +Y up, apply transforms, include normals + UVs,
  no animations
- **Output:** `exports/60_blackthorn.glb`
- **Future:** could be automated as a script entry-point; out of scope for V1

### Unity project (`unity/` folder)

A new Unity 6 LTS project configured for Quest 3.

- **Render pipeline:** URP, mobile preset, single-pass instanced rendering,
  MSAA 4x
- **XR stack:** Meta XR All-in-One SDK, OpenXR backend, Quest 3 target
- **Scene `Walkthrough.unity`:**
  - Imported house glTF (under `Assets/Models/`)
  - Ground plane (allows teleport)
  - Sun (directional light) oriented to match the real site
  - Procedural skybox
  - `OVRPlayerController` rig
  - Teleport interactor + teleport-allowed surface on the ground plane
- **Materials:** 5 URP/Lit materials — siding, roof, window-glass, trim,
  foundation. Generic but plausible PBR values.
- **Lighting:** baked to lightmaps. No real-time GI (not viable on Quest).
- **Build target:** Android ARM64, IL2CPP, Quest 3 specifically.

### Quest 3 deployment

Sideload via Meta Quest Developer Hub (or `adb install`) over USB-C. No App
Lab, no SideQuest distribution.

## Data flow

**One-time setup:**
1. Install Unity 6 LTS + Android Build Support + Meta Quest Developer Hub
2. Enable Developer Mode on the Quest via the Meta Horizon phone app
3. Create the Unity project, add Meta XR SDK, configure URP for Quest
4. Build the scene scaffolding: ground, sun, skybox, player rig, teleport

**Iteration loop:**
1. Edit dimensions / geometry in `build_60_blackthorn_exterior.py`
2. Run the script inside Blender → `.blend` updates
3. `File → Export → glTF 2.0` → `exports/60_blackthorn.glb` updates
4. Unity auto-reimports the `.glb`
5. Rebake lighting if geometry changed (Window → Rendering → Lighting → Generate)
6. Build And Run → APK pushed to the connected Quest
7. Put on headset, verify, repeat

## Verification & success criteria

V1 is complete when all of the following hold.

### Functional checks (headset on)

1. APK installs without errors via MQDH or `adb install`
2. App launches into the scene within ~5 seconds
3. The house is visible standing on a ground plane under a sky
4. Head rotation reveals the house from all angles
5. Right-controller teleport: aim arc visible, click teleports the player
6. Teleport can reach the front, sides, and back of the house
7. Five materials read distinctly (siding ≠ roof ≠ trim ≠ window ≠ foundation)
8. No obvious stutter during head rotation or teleport

### Quantitative checks (Quest developer overlay)

- Sustained 72 fps minimum (ideally 90 fps)
- No dropped frames during locomotion

### Editor-side checks (before APK build)

- Lightmap bake completes without errors
- Meta XR Project Setup Tool reports zero outstanding issues
- Scene runs in Unity Play Mode using the Meta XR Simulator

## Out of scope for V1

Deliberately deferred:

- Hand tracking
- Passthrough / mixed reality
- Audio or narration
- Interactive elements (doors, light switches, material swaps)
- Multiple snapshots / time-capsule versioning across reno stages
- Photo-realistic materials
- Interior geometry
- Performance optimization beyond default Meta XR settings
- App Lab / SideQuest distribution
- Multi-Quest support

## Risks

- **Object-name brittleness across the Blender→Unity boundary.** If the
  Python script renames objects or collections, Unity scene references and
  material assignments break. *Mitigation:* lock in collection and object
  names in the script before starting Unity work; treat renames as breaking
  changes that require a Unity reassignment pass.
- **Lightmap UV gotchas.** Blender's auto-generated UVs sometimes don't
  lightmap-bake cleanly. *Mitigation:* let Unity auto-generate lightmap UVs
  on glTF import (Unity's default behavior).
- **Material scope creep.** Easy to lose a weekend on "just one more material
  tweak." *Mitigation:* time-box materials to a single session; anything
  beyond the 5 generic PBR materials defined here is V2.
- **Quest performance surprises.** Unity Editor preview lies about
  performance. *Mitigation:* test every meaningful change on the actual
  headset; do not trust the Meta XR Simulator for final verification.

## Repository structure

```
house-reno/
├── build_60_blackthorn_exterior.py    # source of truth for geometry
├── models/
│   └── 60_blackthorn.blend             # LFS-tracked
├── exports/
│   └── 60_blackthorn.glb               # LFS-tracked
├── unity/                              # Unity project (minus standard ignores)
│   ├── Assets/
│   │   ├── Models/                     # imported .glb
│   │   ├── Materials/                  # 5 URP/Lit materials
│   │   ├── Scenes/Walkthrough.unity
│   │   └── Settings/                   # URP config, XR settings
│   ├── Packages/                       # committed
│   ├── ProjectSettings/                # committed
│   ├── Library/                        # gitignored
│   ├── Temp/                           # gitignored
│   ├── Logs/                           # gitignored
│   ├── Builds/                         # gitignored
│   └── UserSettings/                   # gitignored
├── Documents/                          # survey PDF + CAD .dwg (existing)
├── Original House Pictures/            # reference photos (existing)
├── docs/superpowers/specs/2026-05-16-vr-walkthrough-design.md
├── .gitattributes                      # LFS rules for *.blend and *.glb
└── .gitignore                          # Unity ignores + .DS_Store
```

**Committed:** Python script, `.blend` (via LFS), `.glb` (via LFS), Unity
project minus standard ignores, Documents, photos, this spec.

**Gitignored:** `Library/`, `Temp/`, `Logs/`, `UserSettings/`, `Builds/`,
`.DS_Store`.

## Open questions

None at spec time. Any new ambiguities discovered during implementation
should be raised as plan revisions, not silent decisions.
