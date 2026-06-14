# Blender MCP

This project uses the **official Blender Lab MCP server**
(<https://www.blender.org/lab/mcp-server/>) to inspect and edit the house
`.blend` through natural language, backed by Blender's Python API.

It requires **Blender 5.1 or newer** (this machine runs 5.1.1).

> **Security note:** the MCP server executes LLM-generated Python inside Blender
> with no guards. Only use it on files you trust.

## Architecture

```
MCP client (Claude Code)  ⇄ stdio ⇄  blender-mcp  ⇄ TCP socket ⇄  Blender add-on
```

- The **MCP server** (`~/blender_mcp/mcp`, package `blender-mcp`) is launched by
  the client over stdio.
- For interactive work it relays requests to a **Blender add-on** running inside
  an open Blender session over a TCP socket.
- For one-shot inspection it can instead spawn a **background Blender** process.

## Setup (already done on this machine)

1. **Server source** cloned to `~/blender_mcp`:

   ```bash
   git clone https://projects.blender.org/lab/blender_mcp.git ~/blender_mcp
   ```

2. **Client config** — registered in the repo's [`.mcp.json`](../.mcp.json) as
   the `blender` server:

   ```json
   {
     "mcpServers": {
       "blender": {
         "command": "/Users/tobinelavathil/.local/bin/uv",
         "args": ["--directory", "/Users/tobinelavathil/blender_mcp/mcp", "run", "blender-mcp"],
         "env": { "BLENDER_PATH": "/Applications/Blender.app/Contents/MacOS/Blender" }
       }
     }
   }
   ```

   `uv` resolves the Python dependencies (`mcp[cli]`, `docutils`, `pyyaml`)
   automatically. `BLENDER_PATH` points the `*_for_cli` tools at the Blender
   binary.

3. **Load it** — MCP servers load at Claude Code startup. After editing
   `.mcp.json`, **restart Claude Code** and approve the `blender` server; the
   `mcp__blender__*` tools then become available.

## Two families of tools

| Family | Needs a running Blender + add-on? | Use for |
|---|---|---|
| Interactive — `get_objects_summary`, `execute_blender_code`, screenshots, viewport jumps | **Yes** — Blender open with the Blender Lab add-on installed and enabled | Live editing / visual inspection |
| `*_for_cli` — `execute_blender_code_for_cli`, `get_blendfile_summary_datablocks_for_cli`, etc. | **No** — spawns `blender --background <file>` | Headless, read-only inspection of a `.blend` |

The `*_for_cli` tools never save the file, so they are safe for inspecting
`models/60_blackthorn.blend` without risking the hand-applied fixes it contains
(see the source-of-truth note in the [README](../README.md)).

### Installing the interactive add-on (only if you need live tools)

Download the add-on zip from
<https://projects.blender.org/lab/blender_mcp/releases> and drag-and-drop it into
Blender **twice** (first to add the Blender Lab repository, then to install the
add-on), or install it from disk. Enable it, then keep Blender open while using
the interactive tools.
