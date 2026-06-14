# VR Walkthrough V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a Meta Quest 3 APK that lets the author teleport around an exterior shell of 60 Blackthorn Ave, rendered with 5 simple PBR materials, baked lighting, sun matching the site, procedural skybox, and ground plane.

**Architecture:** Four-unit pipeline — Blender Python script generates geometry → `.blend` → glTF (`.glb`) → Unity 6 LTS project with Meta XR All-in-One SDK → Android APK on Quest 3. The `.glb` is the only contract crossing the Blender→Unity boundary.

**Tech Stack:** Blender 4.x, Python 3 (Blender's bundled), Unity 6 LTS (6000.0.x), URP (mobile preset), Meta XR All-in-One SDK, OpenXR, Android SDK/NDK (ARM64, IL2CPP), Git LFS.

**Spec:** `docs/superpowers/specs/2026-05-16-vr-walkthrough-design.md`

**Total scope:** 18 tasks across 5 phases.

**Important note on this plan's nature:** Unlike a typical TDD codebase plan, most tasks here are configuration / GUI work in Unity and Blender. The "tests" are the functional checks defined in the spec (verified on the Quest 3 in the final phase). Each task ends with a concrete verification step and a commit.

---

## Phase 1 — Repo prep & geometry export (Tasks 1–4)

### Task 1: Set up Git LFS for binary artifacts

**Files:**
- Create: `.gitattributes`

- [ ] **Step 1: Install Git LFS on the machine (one-time)**

Run: `git lfs install`
Expected: `Updated Git hooks. Git LFS initialized.`

If `git lfs` is not found on macOS, install with: `brew install git-lfs`, then re-run the install command.

- [ ] **Step 2: Create `.gitattributes` tracking `.blend` and `.glb`**

Create `/Users/tobinelavathil/dev/house-reno/.gitattributes` with this content:

```
*.blend filter=lfs diff=lfs merge=lfs -text
*.glb   filter=lfs diff=lfs merge=lfs -text
```

- [ ] **Step 3: Verify LFS sees the patterns**

Run: `git lfs track`
Expected output includes:
```
*.blend (.gitattributes)
*.glb (.gitattributes)
```

- [ ] **Step 4: Commit the LFS setup**

```bash
git add .gitattributes
git commit -m "chore: enable Git LFS for .blend and .glb binaries"
```

---

### Task 2: Run the Blender script to produce the .blend

**Files:**
- Modify: `build_60_blackthorn_exterior.py:55` (OUTPUT_PATH)
- Create: `models/60_blackthorn.blend` (LFS-tracked output)

> **⚠️ Superseded — done differently.** This task was completed by **moving the
> existing hand-fixed `.blend`** into `models/` (commit `f6bdabc`), not by
> re-running the script. Fixes were applied directly in the `.blend` via the
> Blender MCP and never written back to the script, so the two have diverged.
> **Do not run the script to regenerate the `.blend`** — it would lose those
> fixes. The `.blend` is now the source of truth. See [`../../blender-mcp.md`](../../blender-mcp.md)
> and the project README. The `OUTPUT_PATH` edit (Step 2) was still applied so
> the path is correct if the script is ever brought back in sync.

- [ ] **Step 1: Create the models directory**

```bash
mkdir -p /Users/tobinelavathil/dev/house-reno/models
```

- [ ] **Step 2: Edit OUTPUT_PATH in the script to point at the repo's models folder**

In `build_60_blackthorn_exterior.py`, change line 55 from:

```python
OUTPUT_PATH = os.path.expanduser("~/Documents/60_Blackthorn.blend")
```

to:

```python
OUTPUT_PATH = os.path.expanduser("~/dev/house-reno/models/60_blackthorn.blend")
```

- [ ] **Step 3: Open Blender and run the script**

1. Launch Blender 4.x
2. Top menu → switch to the **Scripting** workspace tab
3. In the text editor: click **Open** → select `build_60_blackthorn_exterior.py` from the repo
4. With the editor focused, press **Alt+P** (or click the play button) to run the script
5. Wait 5–15 seconds for completion

Expected: a `.blend` file appears at `models/60_blackthorn.blend`. The script's console output mentions the save path. The Blender 3D viewport shows the house geometry.

- [ ] **Step 4: Verify the .blend exists and has reasonable size**

Run: `ls -lh models/60_blackthorn.blend`
Expected: file exists, size ~1–3 MB.

- [ ] **Step 5: Commit the script edit and the .blend (via LFS)**

```bash
git add build_60_blackthorn_exterior.py models/60_blackthorn.blend
git commit -m "feat: build initial .blend from exterior script"
```

The .blend should appear as an LFS pointer in the commit — check via:
```bash
git lfs ls-files
```
Expected: one entry, `models/60_blackthorn.blend`.

---

### Task 3: Export the .glb from Blender

**Files:**
- Create: `exports/60_blackthorn.glb` (LFS-tracked)

- [ ] **Step 1: Create the exports directory**

```bash
mkdir -p /Users/tobinelavathil/dev/house-reno/exports
```

- [ ] **Step 2: Export from Blender as glTF 2.0 (.glb)**

In Blender, with the house scene open:

1. Top menu → **File → Export → glTF 2.0 (.glb/.gltf)**
2. In the export dialog (right-side panel):
   - **Format:** `glTF Binary (.glb)`
   - **Include → Limit to:** uncheck all (export everything)
   - **Transform → +Y Up:** checked (this is the default)
   - **Geometry → Apply Modifiers:** checked
   - **Geometry → UVs:** checked
   - **Geometry → Normals:** checked
   - **Geometry → Vertex Colors:** unchecked (we don't use them)
   - **Geometry → Materials:** `Export`
   - **Animation:** uncheck the whole Animation section (no animations)
3. Filename: `60_blackthorn.glb`
4. Path: `/Users/tobinelavathil/dev/house-reno/exports/`
5. Click **Export glTF 2.0**

- [ ] **Step 3: Verify the .glb file**

Run: `ls -lh exports/60_blackthorn.glb`
Expected: file exists, size ~500 KB – 5 MB.

- [ ] **Step 4: Commit the .glb (via LFS)**

```bash
git add exports/60_blackthorn.glb
git commit -m "feat: export exterior to glTF for Unity consumption"
```

Verify with:
```bash
git lfs ls-files
```
Expected: two entries now — the `.blend` and the `.glb`.

---

### Task 4: Add Unity gitignore patterns ahead of project creation

**Files:**
- Modify: `.gitignore`

- [ ] **Step 1: Append Unity-standard ignore patterns to `.gitignore`**

Append the following to `/Users/tobinelavathil/dev/house-reno/.gitignore` (do not remove existing entries):

```

# Unity generated folders (under unity/)
unity/Library/
unity/Temp/
unity/Logs/
unity/UserSettings/
unity/Builds/
unity/MemoryCaptures/
unity/obj/
unity/Recordings/

# Unity build artifacts
*.csproj
*.unityproj
*.sln
*.suo
*.tmp
*.user
*.userprefs
*.pidb
*.booproj
*.svd
*.pdb
*.mdb
*.opendb
*.VC.db
*.apk
*.aab

# Crashlytics / IL2CPP
unity/Assets/StreamingAssets/aas/
unity/Assets/AddressableAssetsData/*/*.bin*
```

- [ ] **Step 2: Verify the gitignore parses (no broken patterns)**

Run: `git check-ignore -v unity/Library/foo`
Expected: matches the `unity/Library/` rule. (The path doesn't need to exist for `check-ignore` to evaluate.)

- [ ] **Step 3: Commit**

```bash
git add .gitignore
git commit -m "chore: add Unity standard gitignore patterns"
```

---

## Phase 2 — Unity project bootstrap (Tasks 5–8)

### Task 5: Install Unity 6 LTS + Android Build Support

**Files:** None (machine setup only)

This task is one-time machine setup. If Unity 6 LTS is already installed with Android modules, skip to verification.

- [ ] **Step 1: Install Unity Hub**

Download from https://unity.com/download. Install the .dmg.

- [ ] **Step 2: Install Unity 6 LTS via Unity Hub**

1. Open Unity Hub
2. Sign in with a free Unity account
3. **Installs** tab → **Install Editor**
4. Select the latest **Unity 6.x LTS** release (e.g., `6000.0.x LTS`)
5. On the **Add modules** screen, check:
   - **Android Build Support**
   - **OpenJDK** (sub-module of Android)
   - **Android SDK & NDK Tools** (sub-module of Android)
6. Continue → wait for download/install (~15–30 minutes, ~10 GB)

- [ ] **Step 3: Install Meta Quest Developer Hub (MQDH)**

Download from https://developer.oculus.com/downloads/package/oculus-developer-hub-mac. Install the .dmg.

- [ ] **Step 4: Enable Developer Mode on the Quest 3**

1. Install the **Meta Horizon** app on your phone (App Store / Play Store)
2. Sign into the same Meta account that owns the Quest
3. App → **Menu** → **Devices** → select your Quest 3
4. **Headset Settings** → **Developer Mode** → toggle ON
5. Reboot the Quest 3

- [ ] **Step 5: Verify the install**

Run: `ls "/Applications/Unity/Hub/Editor/" | head`
Expected: at least one folder like `6000.0.xx`.

Run: `ls /Applications/ | grep -i meta`
Expected: `Meta Quest Developer Hub.app` appears.

- [ ] **Step 6: Verify the Quest is reachable**

Connect Quest 3 to the Mac via USB-C. Put the headset on, approve the "Allow USB debugging" prompt.

Open MQDH → **Devices** tab. Expected: your Quest 3 appears as a connected device.

No commit for this task — it's machine setup, not a repo change.

---

### Task 6: Create the Unity project inside `unity/`

**Files:**
- Create: `unity/` directory with the full Unity URP project scaffold

- [ ] **Step 1: Create the Unity project via Unity Hub**

1. Unity Hub → **Projects** tab → **New project**
2. Editor version: the Unity 6 LTS you just installed
3. Template: **Universal 3D** (URP — critical for Quest performance)
4. Project name: `unity`
5. Location: `/Users/tobinelavathil/dev/house-reno/`
6. **Create project**

The full path will become `/Users/tobinelavathil/dev/house-reno/unity/`.

- [ ] **Step 2: Let Unity finish first-time package resolution**

Unity will open the new project. Wait until the bottom-right progress spinner finishes (3–10 minutes the first time as packages download).

- [ ] **Step 3: Verify the project structure exists**

Run:
```bash
ls /Users/tobinelavathil/dev/house-reno/unity
```
Expected: directories including `Assets/`, `Packages/`, `ProjectSettings/`, `Library/`, `Logs/`, `Temp/`.

- [ ] **Step 4: Confirm gitignore is doing its job**

Run: `git status --short | head -20`

Expected: many files under `unity/Assets/`, `unity/Packages/`, `unity/ProjectSettings/` show as untracked. **No** files from `unity/Library/`, `unity/Temp/`, `unity/Logs/`, or `unity/UserSettings/` should appear.

If gitignore is misbehaving, fix it before proceeding (do not commit the Library/ folder — it's gigabytes).

- [ ] **Step 5: Commit the bare project**

```bash
git add unity/Assets unity/Packages unity/ProjectSettings
git commit -m "feat: scaffold Unity 6 URP project for VR walkthrough"
```

This is a large commit (a few hundred files). That's normal for the first Unity commit.

---

### Task 7: Add the Meta XR All-in-One SDK

**Files:**
- Modify: `unity/Packages/manifest.json` (Unity will edit it)
- Modify: `unity/ProjectSettings/` (multiple files updated by SDK)

- [ ] **Step 1: Open the Unity Asset Store page for Meta XR All-in-One SDK**

In a browser, go to: https://assetstore.unity.com/packages/tools/integration/meta-xr-all-in-one-sdk-269657

Click **Add to My Assets** (requires being signed into the same Unity account as the editor).

- [ ] **Step 2: Import the SDK into the project**

In Unity:

1. **Window → Package Manager**
2. Top-left dropdown → **My Assets**
3. Find **Meta XR All-in-One SDK**
4. Click **Download** → then **Import**
5. In the import dialog, accept all defaults → click **Import**

Unity will recompile (1–3 minutes).

- [ ] **Step 3: Verify the SDK installed**

In Unity Editor: **Window** menu should now contain a **Meta** sub-menu. The Hierarchy's GameObject menu should now offer `XR → Convert Main Camera To OVRCameraRig` and similar.

- [ ] **Step 4: Commit the package additions**

```bash
git add unity/Packages/manifest.json unity/Packages/packages-lock.json unity/ProjectSettings
git commit -m "feat: add Meta XR All-in-One SDK"
```

---

### Task 8: Run Meta XR Project Setup Tool

**Files:**
- Modify: `unity/ProjectSettings/` (the Setup Tool edits several settings files)

- [ ] **Step 1: Open the Project Setup Tool**

In Unity: **Meta → Tools → Project Setup Tool**

A window opens showing a list of issues categorized by **Outstanding Issues** and **Recommended Items**.

- [ ] **Step 2: Set the platform to Android**

In the Setup Tool, top dropdown: switch **Platform** to **Android**.

If a switch-platform dialog appears, click through it. Unity will recompile (2–10 minutes the first time).

- [ ] **Step 3: Fix all Outstanding Issues**

For each item in **Outstanding Issues**: click **Fix** (or **Fix All** at the top).

Common items the tool fixes automatically:
- Switch Color Space to Linear
- Set Texture Compression to ASTC
- Enable IL2CPP and ARM64
- Set minimum Android SDK to 29
- Enable OpenXR feature for Meta Quest

- [ ] **Step 4: Apply recommended items selectively**

For **Recommended Items**: review each one. For V1, apply them all (click **Apply** / **Apply All**). They're recommended for Quest perf and stability.

- [ ] **Step 5: Verify zero outstanding issues**

Re-open **Meta → Tools → Project Setup Tool**.

Expected: **Outstanding Issues** count is **0**. **Recommended Items** count is **0** (or has only items you intentionally skipped).

- [ ] **Step 6: Commit the settings changes**

```bash
git add unity/ProjectSettings
git commit -m "feat: configure Unity project for Quest via Meta Project Setup Tool"
```

---

## Phase 3 — Scene scaffolding (Tasks 9–11)

### Task 9: Create the Walkthrough scene with ground, sun, skybox

**Files:**
- Create: `unity/Assets/Scenes/Walkthrough.unity`
- Modify: `unity/Assets/Settings/` (skybox/lighting settings)

- [ ] **Step 1: Create the new scene**

In Unity:

1. **File → New Scene**
2. Select the **Basic (URP)** template → **Create**
3. **File → Save As** → navigate to `Assets/Scenes/` → name it `Walkthrough.unity` → **Save**

The basic URP scene already includes a directional light (the sun), a main camera (delete this in Task 10), and a default skybox.

- [ ] **Step 2: Add a ground plane**

1. Hierarchy → right-click → **3D Object → Plane**
2. Rename to `Ground`
3. With `Ground` selected, Inspector:
   - Transform → Position: `(0, 0, 0)`
   - Transform → Scale: `(5, 1, 5)` (gives a 50m × 50m plane — plenty of room around a 9m house)

- [ ] **Step 3: Create a simple ground material**

1. Project window → `Assets/Materials/` (create the folder if needed)
2. Right-click → **Create → Material** → name it `Ground_Grass`
3. Inspector:
   - Shader: `Universal Render Pipeline/Lit`
   - Base Map (color swatch): a muted green, hex `#5A7A4A`
   - Smoothness: `0.1`
4. Drag `Ground_Grass` onto the `Ground` GameObject in the scene

- [ ] **Step 4: Configure the sun**

Select `Directional Light` in the Hierarchy.

Inspector → Transform:
- Rotation: `(50, -30, 0)` (high afternoon sun coming from the south-west — east-facing house front gets soft side-light)

Inspector → Light component:
- Intensity: `1.2`
- Mode: **Mixed** (allows baked + real-time)

- [ ] **Step 5: Confirm the skybox is the default procedural**

**Window → Rendering → Lighting → Environment** tab.

Skybox Material: `Default-Skybox` (should already be set).

If empty, click the small circle next to Skybox Material → select `Default-Skybox`.

- [ ] **Step 6: Save the scene**

**File → Save** (or Cmd+S).

- [ ] **Step 7: Verify the scene loads cleanly**

1. Press the **Play** button at the top of the editor
2. Expected: editor view shows the green ground plane under a blue sky, with the default URP scene camera floating above
3. Press **Play** again to stop

- [ ] **Step 8: Commit**

```bash
git add unity/Assets/Scenes/Walkthrough.unity unity/Assets/Materials
git commit -m "feat: scaffold Walkthrough scene with ground, sun, skybox"
```

---

### Task 10: Replace Main Camera with OVRCameraRig and verify "hello headset" build

**Files:**
- Modify: `unity/Assets/Scenes/Walkthrough.unity`

This is the critical pipeline-validation task. Before importing the house, prove the full pipeline (Unity → APK → Quest → render) works end-to-end.

- [ ] **Step 1: Delete the default Main Camera**

In Hierarchy: select `Main Camera` → press **Delete** (or Cmd+Backspace).

- [ ] **Step 2: Drop in the OVRCameraRig prefab**

1. Project window: search for `OVRCameraRig` (filter type: Prefab)
2. Drag the `OVRCameraRig` prefab from `Packages/Meta XR Core SDK/Prefabs/` into the Hierarchy
3. With `OVRCameraRig` selected:
   - Transform → Position: `(0, 1.6, -5)` (1.6m eye height, 5m in front of origin)
   - Transform → Rotation: `(0, 0, 0)`

- [ ] **Step 3: Set the scene's build target**

**File → Build Profiles** (Unity 6 — formerly Build Settings)

1. Make sure **Android** is the selected platform
2. **Add Open Scenes** → `Walkthrough` should appear in the Scenes In Build list, checked
3. **Texture Compression:** `ASTC` (should already be set from Task 8)
4. **Run Device:** select your Quest 3 from the dropdown (it must be connected via USB-C and authorized)

- [ ] **Step 4: Build And Run**

Click **Build And Run** (in the Build Profiles window).

1. First time: Unity will prompt for a build output location. Choose `unity/Builds/` and name the APK `house_reno_v1.apk`.
2. Unity compiles the project (3–15 minutes the first time, faster after).
3. APK installs to the Quest automatically.
4. The Quest launches the app.

- [ ] **Step 5: Verify "hello headset" works**

Put on the Quest 3. Expected:
- You are standing on a green ground plane under a procedurally-lit blue sky
- Head tracking works (look around)
- No house yet — that's the next task
- No errors visible

If anything fails (black screen, app crashes, doesn't launch): stop and debug before proceeding. Check MQDH **Device Logs** for errors.

- [ ] **Step 6: Take off the headset and commit**

```bash
git add unity/Assets/Scenes/Walkthrough.unity
git commit -m "feat: add OVRCameraRig and verify Quest 3 pipeline end-to-end"
```

---

### Task 11: Add teleport interactor with ground as teleport surface

**Files:**
- Modify: `unity/Assets/Scenes/Walkthrough.unity`

- [ ] **Step 1: Add the OVRPlayerController instead of bare OVRCameraRig**

The `OVRPlayerController` wraps `OVRCameraRig` with locomotion support.

1. Hierarchy: delete the existing `OVRCameraRig`
2. Project window: search for `OVRPlayerController` (filter type: Prefab)
3. Drag `OVRPlayerController` into the Hierarchy
4. Position: `(0, 1.6, -5)`

- [ ] **Step 2: Add a TeleportInteractor to the right controller**

The Meta XR Interaction SDK provides ready-made teleport rigs.

1. Project window: search for `TeleportInteractor` (filter type: Prefab) — look in `Packages/Meta XR Interaction SDK/Runtime/Prefabs/`
2. Drag the `TeleportInteractor` prefab onto the **RightControllerAnchor** child of `OVRPlayerController`
3. (If the prefab path differs in your SDK version, check **Meta → Samples** → **Interaction SDK Samples** → import the `LocomotionTeleport` sample, which gives you a known-good teleport setup.)

- [ ] **Step 3: Mark the Ground as a teleport-allowed surface**

1. Select the `Ground` GameObject in the Hierarchy
2. Inspector → **Add Component** → search for `TeleportSurface` (or `TeleportInteractable` in some SDK versions)
3. Add it. Leave defaults.

- [ ] **Step 4: Build And Run to verify teleport**

**File → Build Profiles** → **Build And Run**.

On the Quest 3:
- Point the right controller at the ground → expected: an arc appears
- Squeeze the trigger or thumbstick (depends on default binding) → expected: you teleport to that spot
- Verify you can move around the empty ground

If teleport doesn't work: most common cause is the SDK version expecting a different sample. Fall back to importing the **Locomotion** sample from `Meta → Samples`.

- [ ] **Step 5: Commit**

```bash
git add unity/Assets/Scenes/Walkthrough.unity
git commit -m "feat: add teleport interactor with ground as teleport surface"
```

---

## Phase 4 — Import the house (Tasks 12–15)

### Task 12: Import the .glb and place it in the scene

**Files:**
- Create: `unity/Assets/Models/60_blackthorn.glb` (copied from `exports/`)
- Modify: `unity/Assets/Scenes/Walkthrough.unity`

- [ ] **Step 1: Copy the glTF into the Unity Assets folder**

```bash
mkdir -p unity/Assets/Models
cp exports/60_blackthorn.glb unity/Assets/Models/
```

Unity will detect the new file when you return to the editor and auto-import it (you'll see a brief progress bar). The import produces a model prefab and one or more material slots.

- [ ] **Step 2: Verify the import succeeded**

In Unity Project window → `Assets/Models/`:

- `60_blackthorn.glb` shows up with a chevron — expand it
- Expected children: meshes corresponding to the script's collections (`Shell`, `Roof`, `Openings`, `Trim`, `Front_Porch`, `Ground` or similar)

If you see warnings like "missing UVs" — that's expected; Unity auto-generates lightmap UVs.

- [ ] **Step 3: Configure the import settings for lightmap UVs**

Click on `60_blackthorn.glb` in the Project window. Inspector → **Model** tab:

- **Generate Lightmap UVs:** ✓ checked
- **Scale Factor:** `1` (Blender exports in metres; Unity uses metres)
- **Material → Material Creation Mode:** `Import via MaterialDescription`

Click **Apply**.

- [ ] **Step 4: Drag the model into the scene**

1. Drag `60_blackthorn.glb` from the Project window into the Hierarchy (the scene window also works)
2. With it selected:
   - Transform → Position: `(0, 0, 0)`
   - Transform → Rotation: `(0, 0, 0)`
   - Transform → Scale: `(1, 1, 1)`

You should now see the house geometry sitting on the ground plane in the Scene view.

- [ ] **Step 5: Verify house orientation matches the script's coordinates**

The script states: `+X = east (front of house, toward Blackthorn Avenue)`. In Unity's scene view, the **red axis = X**. Confirm the front porch is on the +X side of the model.

If the house lies on its side or is rotated 90°: glTF Y-up vs Z-up conversion went sideways. Adjust the model's import setting **+Y Up** to flip it, or set the model's Rotation in the scene to compensate.

- [ ] **Step 6: Commit**

```bash
git add unity/Assets/Models unity/Assets/Scenes/Walkthrough.unity
git commit -m "feat: import 60 Blackthorn exterior glTF into Unity scene"
```

---

### Task 13: Create the 5 URP/Lit materials and assign by name

**Files:**
- Create: `unity/Assets/Materials/Siding.mat`
- Create: `unity/Assets/Materials/Roof.mat`
- Create: `unity/Assets/Materials/Trim.mat`
- Create: `unity/Assets/Materials/Window_Glass.mat`
- Create: `unity/Assets/Materials/Foundation.mat`
- Modify: imported model's material assignments

- [ ] **Step 1: Create the five materials**

In Unity Project window → `Assets/Materials/`. For each of the five materials below: right-click → **Create → Material** → name it as listed. Then in the Inspector, set:

| Material | Shader | Base Map color (hex) | Smoothness | Metallic | Surface Type |
|---|---|---|---|---|---|
| `Siding` | URP/Lit | `#C8A878` (warm tan) | 0.2 | 0.0 | Opaque |
| `Roof` | URP/Lit | `#3A3A3A` (charcoal) | 0.1 | 0.0 | Opaque |
| `Trim` | URP/Lit | `#F5F1E8` (off-white) | 0.4 | 0.0 | Opaque |
| `Window_Glass` | URP/Lit | `#B8D4E0` (pale blue) | 0.95 | 0.0 | Transparent (Alpha 0.3) |
| `Foundation` | URP/Lit | `#7A7A78` (concrete grey) | 0.05 | 0.0 | Opaque |

For `Window_Glass`: in the Surface Options section, set **Surface Type** to **Transparent** and set the Base Map color's Alpha channel to about `80/255` (≈ 0.3).

- [ ] **Step 2: Assign materials to the imported model's submeshes**

The cleanest way:

1. Select the house GameObject in the scene Hierarchy
2. Expand its children — you should see one MeshRenderer per collection (Shell, Roof, Openings, Trim, Front_Porch, Ground inside the .glb)
3. For each child:
   - Click the child → Inspector → Mesh Renderer → Materials → drag the matching material into the slot
4. Mapping:
   - `Shell` mesh → `Siding`
   - `Roof` mesh → `Roof`
   - `Openings` mesh (windows + doors) → `Window_Glass` (for V1, door also uses glass material; revisit later)
   - `Trim` mesh → `Trim`
   - `Front_Porch` mesh → `Siding` (good-enough V1; porch posts could be Trim later)
   - `Foundation` (if present as a separate mesh) → `Foundation`
   - `Ground` (inside the .glb, if present) → leave default or the `Ground_Grass` material

If your script created differently-named submeshes, map by what visually corresponds.

- [ ] **Step 3: Verify the 5 materials read distinctly**

In the Scene view, orbit around the house. Expected:
- Walls are tan
- Roof is dark
- Trim is off-white
- Windows are pale blue and slightly translucent (the wall behind them shows through faintly)
- Foundation, if visible, is grey

If two surfaces look identical: a mesh got the wrong material — fix the assignment.

- [ ] **Step 4: Commit**

```bash
git add unity/Assets/Materials unity/Assets/Scenes/Walkthrough.unity
git commit -m "feat: add 5 PBR materials and assign to exterior submeshes"
```

---

### Task 14: Position the sun to match the site orientation

**Files:**
- Modify: `unity/Assets/Scenes/Walkthrough.unity`

The script's coordinates: `+X = east` (front), `+Y = north`, `+Z = up` in Blender. In Unity (Y-up), after the glTF import: `+X = east` (front), `+Z = north`, `+Y = up`.

A late-afternoon Toronto sun (the front of the house faces east/Blackthorn Ave) means the sun is in the west — behind the back of the house — casting long shadows toward the front porch. For a more flattering "for a 3D model" look, we'll go with a mid-morning sun coming over the front-right.

- [ ] **Step 1: Adjust the Directional Light rotation**

Select `Directional Light` in Hierarchy.

Inspector → Transform → Rotation:
- `(50, 215, 0)` — sun above and behind-left, hitting the front-right of the house

Inspector → Light:
- **Intensity:** `1.1`
- **Color:** slightly warm white, hex `#FFF4E0`
- **Mode:** `Mixed`
- **Shadow Type:** `Soft Shadows`
- **Strength:** `0.8`

- [ ] **Step 2: Preview the lighting in the Scene view**

Orbit the camera around the house. Expected:
- Front of house and roof are well-lit
- A soft shadow falls on the ground on the west side of the house

If shadows look harsh or wrong: tweak rotation X (sun altitude — higher = more overhead) and rotation Y (compass direction).

- [ ] **Step 3: Commit**

```bash
git add unity/Assets/Scenes/Walkthrough.unity
git commit -m "feat: orient sun for east-facing front and soft afternoon shadows"
```

---

### Task 15: Bake lighting to lightmaps

**Files:**
- Create: `unity/Assets/Scenes/Walkthrough/` (auto-generated lightmap folder)
- Modify: `unity/Assets/Scenes/Walkthrough.unity`

Real-time global illumination is not viable on Quest. We bake static GI to lightmaps and live with the result.

- [ ] **Step 1: Mark static GameObjects as static for lighting**

For each of the following objects in the Hierarchy, click → Inspector → top-right **Static** dropdown → check **Contribute GI** (and the parent **Static** checkbox if available):

- `Ground`
- The imported house GameObject and all its children (use the **Yes, change children** dialog when prompted)

Do **not** make the `OVRPlayerController` static.

- [ ] **Step 2: Configure baked lighting**

**Window → Rendering → Lighting**

In the Lighting window:

1. **Scene** tab → **Mixed Lighting:**
   - Baked Global Illumination: ✓ checked
   - Lighting Mode: `Baked Indirect`
2. **Lightmapping Settings:**
   - Lightmapper: `Progressive GPU` (or `Progressive CPU` if GPU is unsupported)
   - Direct Samples: `32`
   - Indirect Samples: `128`
   - Bounces: `2`
   - Lightmap Resolution: `20` texels per unit (low for V1 — increase later if you want more detail)
   - Lightmap Size: `1024`

- [ ] **Step 3: Bake**

At the bottom of the Lighting window: click **Generate Lighting**.

Expected: progress bar bottom-right of the editor. Bake takes 1–10 minutes depending on geometry and your machine.

- [ ] **Step 4: Verify bake completed without errors**

Bottom-right of the editor: progress bar finishes, message changes to "Lighting baked successfully" (or similar).

Check the Console (**Window → General → Console**): expected zero errors. Warnings about "UV overlap" are common and tolerable for V1 — they may show as splotchy shadows on some surfaces.

- [ ] **Step 5: Preview the baked result**

Disable the Directional Light temporarily (Inspector → uncheck the checkbox next to its name) and observe the scene. The house should still be lit — that's the baked indirect lighting.

Re-enable the Directional Light. The scene should look noticeably more grounded — soft shadows on the walls, ambient occlusion in corners.

- [ ] **Step 6: Commit**

```bash
git add unity/Assets/Scenes unity/Assets/Settings unity/ProjectSettings
git commit -m "feat: bake lighting for exterior scene"
```

Note: lightmaps are stored under `Assets/Scenes/Walkthrough/` (a folder Unity creates automatically). They are large textures — commit them but watch the repo size.

---

## Phase 5 — Build & verify on Quest (Tasks 16–18)

### Task 16: Build the production APK

**Files:**
- Create: `unity/Builds/house_reno_v1.apk` (gitignored)

- [ ] **Step 1: Confirm build settings**

**File → Build Profiles** → Android selected. Verify:

- **Texture Compression:** ASTC
- **Scripting Backend:** IL2CPP
- **Target Architectures:** ARM64 (only)
- **Run Device:** your Quest 3
- **Development Build:** checked (gives you better logs in MQDH during V1)
- **Scenes In Build:** only `Walkthrough` is checked

- [ ] **Step 2: Build (without running)**

Click **Build** (not Build And Run yet — we want to inspect the APK separately).

Output: `unity/Builds/house_reno_v1.apk`. Build takes 3–15 minutes.

- [ ] **Step 3: Verify the APK exists and is sane**

Run: `ls -lh unity/Builds/house_reno_v1.apk`
Expected: file exists, ~50–200 MB.

No commit — the APK is gitignored.

---

### Task 17: Sideload the APK to the Quest 3

**Files:** None (deployment)

- [ ] **Step 1: Open MQDH and connect the Quest**

Plug the Quest 3 into the Mac via USB-C. Approve "Allow USB debugging" inside the headset if prompted.

Open Meta Quest Developer Hub. Verify the Quest 3 shows in **Devices**.

- [ ] **Step 2: Install the APK**

In MQDH: **Devices → your Quest → Apps** tab → **Add Build** → select `unity/Builds/house_reno_v1.apk` → wait for install (10–30 seconds).

Alternative via CLI:
```bash
adb install -r unity/Builds/house_reno_v1.apk
```
Expected output: `Success`.

- [ ] **Step 3: Launch the app on the Quest**

In the Quest's home menu: **Library → Unknown Sources** → select the app (default name will be the Unity project name, `unity`, or whatever you set under Player Settings → Product Name).

- [ ] **Step 4: Confirm the app launches**

The app should load into the Walkthrough scene within ~5 seconds. You should see the house standing on green ground under a sky.

If the app crashes or doesn't launch:
- Open MQDH → **Device Logs** tab → filter by your app's package name
- Look for stack traces in the moments after launch
- Common culprits: missing scene in build, XR plugin not enabled, OpenXR runtime mismatch

No commit — this is the deployment step.

---

### Task 18: Run the verification checklist on the Quest

**Files:** None (verification)

This task verifies every functional check from the spec. V1 is complete when all eight pass.

- [ ] **Step 1: Functional check — APK installs cleanly**

Already verified in Task 17. ✓ if Task 17 succeeded.

- [ ] **Step 2: Functional check — App launches in ≤5 seconds**

Force-quit the app (Quest menu → app card → close), relaunch from Library. Time the launch.
Expected: ≤5 seconds from tap-to-scene-visible.

- [ ] **Step 3: Functional check — House is visible on ground under sky**

Confirm in-headset. ✓ if you see the house and ground and sky.

- [ ] **Step 4: Functional check — Head rotation reveals house from all angles**

Rotate your head left, right, up, down. House remains visible appropriately. ✓.

- [ ] **Step 5: Functional check — Teleport arc appears and works**

Point the right controller at the ground. Expected: visible arc indicator. Squeeze the trigger / press the thumbstick (per your SDK's default binding). Expected: you teleport to the indicated spot.

- [ ] **Step 6: Functional check — Teleport reaches front, sides, and back of the house**

Teleport to the front porch. Teleport to the north side. Teleport to the back. Teleport to the south side. Each should work without obstruction. ✓.

- [ ] **Step 7: Functional check — 5 materials read distinctly**

Stand close to a wall. Observe: tan siding ≠ dark roof ≠ off-white trim ≠ blue glass windows ≠ grey foundation. ✓ when all five are clearly different.

- [ ] **Step 8: Functional check — No obvious stutter**

Rotate your head quickly side to side. Teleport rapidly. Watch for hitches.
Expected: smooth motion, no jarring drops.

- [ ] **Step 9: Quantitative check — Frame rate ≥72 fps**

Enable the Quest's developer overlay:
- On the Quest, open **Settings → System → Developer → OVR Metrics Tools** (or via MQDH: enable Metrics)
- While the app runs, the overlay shows current FPS
Expected: sustained ≥72 fps. Ideally 90 fps.

If consistently below 72: reduce lightmap resolution, lower texture sizes, or reduce shadow distance. (Out of scope for V1 unless egregiously bad.)

- [ ] **Step 10: Editor-side check — Meta XR Project Setup Tool reports zero outstanding**

Back in Unity: **Meta → Tools → Project Setup Tool**.
Expected: zero outstanding issues.

- [ ] **Step 11: Editor-side check — Scene runs in Play Mode**

In Unity: press Play. Expected: scene plays without console errors. The Meta XR Simulator may or may not render the headset view — that's fine, we only need the editor to not error.

- [ ] **Step 12: Final commit — V1 milestone tag**

```bash
git tag -a v1-exterior-walkthrough -m "V1: Exterior walkthrough APK passes all functional + quantitative + editor checks"
git push --tags  # only if a remote is configured
```

If no remote is configured, the tag is local. That's fine for a solo project.

---

## Spec coverage check

Mapping each spec section to tasks:

| Spec requirement | Implemented by |
|---|---|
| Blender script remains source of truth | Existing file, no changes other than OUTPUT_PATH (Task 2) |
| .blend stored in `models/` via LFS | Tasks 1, 2 |
| .glb stored in `exports/` via LFS | Tasks 1, 3 |
| Unity 6 LTS + URP mobile preset | Tasks 5, 6, 8 |
| Meta XR All-in-One SDK + OpenXR | Tasks 7, 8 |
| Walkthrough scene with ground, sun, skybox, OVRPlayerController, teleport | Tasks 9, 10, 11 |
| 5 URP/Lit materials assigned by submesh | Task 13 |
| Sun matching site orientation | Task 14 |
| Baked lightmaps, no real-time GI | Task 15 |
| Android ARM64 / IL2CPP APK on Quest 3 | Tasks 8, 16, 17 |
| 8 functional checks pass | Task 18 steps 1–8 |
| 72 fps sustained | Task 18 step 9 |
| Editor checks (Setup Tool, Play Mode) | Task 18 steps 10–11 |
| LFS for .blend and .glb | Task 1 |
| Unity gitignore | Task 4 |

No uncovered requirements.

## Risk mitigations in the plan

- **Object-name brittleness**: Task 12 step 5 verifies orientation; Task 13 step 3 verifies material distinctness. Both catch name-drift issues from the Blender script.
- **Lightmap UV gotchas**: Task 12 step 3 enables auto-generated lightmap UVs at import time.
- **Material scope creep**: Task 13 hard-codes exactly 5 materials with specific values; deviation is a V2 concern.
- **Quest performance surprises**: Task 18 step 9 verifies frame rate on the actual headset, not the simulator.
