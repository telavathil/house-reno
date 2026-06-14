# 60 Blackthorn Ave — VR Walkthrough

A Meta Quest 3 walkthrough of 60 Blackthorn Ave, built as a **documentation /
time capsule** of the house before renovation (and as a vehicle for learning
Unity + the Meta XR SDK + Quest deployment).

## Pipeline

```
Blender (.blend)  →  glTF (.glb)  →  Unity 6 (URP + Meta XR SDK)  →  Quest 3 APK
```

The `.glb` is the only artifact that crosses the Blender → Unity boundary.

## Repository layout

| Path | What it is |
|---|---|
| `build_60_blackthorn_exterior.py` | Blender Python script that originally generated the exterior geometry from CAD measurements |
| `models/60_blackthorn.blend` | The house model (Git LFS). **Source of truth — see below** |
| `exports/` | glTF exports for Unity (Git LFS) — created during the pipeline |
| `unity/` | Unity project (created during the pipeline) |
| `Documents/` | Source CAD: survey PDF + `.dwg` |
| `Original House Pictures/` | Reference photos |
| `docs/blender-mcp.md` | Blender MCP server setup and usage |
| `docs/superpowers/specs/` | Design spec |
| `docs/superpowers/plans/` | Implementation plan (18 tasks across 5 phases) |

## Source of truth: the `.blend`, not the script

The design spec originally treated the `.blend` as a regenerable build artifact
of `build_60_blackthorn_exterior.py`. **That is no longer true.** Fixes have been
applied directly in `models/60_blackthorn.blend` (via the Blender MCP) that were
never written back into the Python script. The two have diverged.

> ⚠️ **Do not run `build_60_blackthorn_exterior.py` to regenerate the `.blend`** —
> it would overwrite the file and silently lose those fixes. Treat
> `models/60_blackthorn.blend` as the authoritative geometry. Derive the `.glb`
> from it.

## Blender MCP

This project is wired up to the official Blender Lab MCP server for inspecting
and editing the `.blend` through natural language. See
[`docs/blender-mcp.md`](docs/blender-mcp.md) for setup and usage. In short:

- Configured in [`.mcp.json`](.mcp.json) as the `blender` server (requires
  Blender 5.1+; restart Claude Code to load it).
- `*_for_cli` tools inspect the `.blend` headlessly and read-only — ideal for
  comparing it against the script without touching the file.

## Git LFS

`.blend` and `.glb` binaries are tracked via Git LFS (see `.gitattributes`).
Run `git lfs install` once after cloning.
