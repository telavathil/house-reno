"""
60 Blackthorn Ave - Stage 1: Exterior shell + front porch
=========================================================

Builds the exterior of the house in Blender from measured CAD dimensions.
Saves a project file with empty placeholder collections for future stages.

HOW TO RUN
----------
1. Open Blender (3.0+). A new empty scene is fine - this script clears it.
2. Switch to the "Scripting" workspace (top tabs).
3. Click "Open" in the text editor, point it at this file.
4. (Optional) Edit OUTPUT_PATH below to where you want the .blend saved.
5. Press "Run Script" (the play button, or Alt+P with the editor focused).

The script runs in ~5-15 seconds and saves 60_Blackthorn.blend to OUTPUT_PATH.

COORDINATE SYSTEM
-----------------
  +X = east (front of house, toward Blackthorn Avenue)
  +Y = north
  +Z = up
  Origin (0,0,0) = south-west corner of main house body, at grade level.

UNITS: metres (all values converted from the CAD inches).

PROJECT STRUCTURE (collections)
-------------------------------
  00_Reference          - empty, for reference images later
  01_Exterior           - this stage
      Shell             - foundation, walls, gables
      Roof              - main roof slopes
      Openings          - windows, doors
      Trim              - corner boards, eaves, casings
      Front_Porch       - base, posts, railings, roof, steps
      Ground            - simple lot plane
  02_Back_Porch         - empty placeholder (future)
  03_Interior_Ground    - empty placeholder (future)
  04_Interior_Second    - empty placeholder (future)
  05_Interior_Basement  - empty placeholder (future)
  06_Landscape          - empty placeholder (future)
  07_Lighting_Camera    - sun light + 3 cameras (front, back, 3/4)
"""

import bpy
import bmesh
import math
import os
from mathutils import Vector

# ============================================================================
# CONFIGURATION
# ============================================================================

OUTPUT_PATH = os.path.expanduser("~/dev/house-reno/models/60_blackthorn.blend")
CLEAR_EXISTING = True   # wipe current scene before building

# --- House body (from CAD) -------------------------------------------------
HOUSE_W = 4.27      # width  N-S    14'-0"
HOUSE_D = 9.45      # depth  E-W    31'-0" (13+9+9)
WALL_THK = 0.15     # exterior wall thickness (~6")

# --- Kitchen bump-out (NORTH side, at back/west end) ---
# Per CAD image: small projection at the rear of the kitchen.
BUMP_W = 1.35       # along house depth   4'-5"
BUMP_D = 0.94       # projects north      3'-1"
BUMP_X0 = 0.0       # starts at back of house

# --- Heights (CAD-confirmed) -----------------------------------------------
FOUNDATION_H = 0.60   # foundation visible above grade
GROUND_CEIL  = 2.64   # 8'-8"
FLOOR_THK    = 0.30   # floor/joist sandwich
SECOND_CEIL  = 2.44   # 8'-0"

# Derived Z heights (above grade Z=0)
Z_GRADE     = 0.0
Z_FOUND_TOP = FOUNDATION_H                  # 0.60
Z_GROUND_FL = Z_FOUND_TOP                   # 0.60
Z_GROUND_CL = Z_GROUND_FL + GROUND_CEIL     # 3.24
Z_SECOND_FL = Z_GROUND_CL + FLOOR_THK       # 3.54
Z_SECOND_CL = Z_SECOND_FL + SECOND_CEIL     # 5.98
Z_EAVE      = Z_SECOND_CL + 0.20            # 6.18 (top plate)

# --- Roof -----------------------------------------------------------------
ROOF_PITCH    = 10/12                       # rise / run
GABLE_RISE    = (HOUSE_W / 2) * ROOF_PITCH  # ~1.78 m
Z_RIDGE       = Z_EAVE + GABLE_RISE         # ~7.96 m
EAVE_OVERHANG = 0.30                        # 12" beyond side walls
RAKE_OVERHANG = 0.20                        # 8" beyond gable ends

# --- Windows (width, height) in metres ------------------------------------
WIN_LIVING_FRONT = (1.22, 1.68)   # 4'-0"  x 5'-6"   east, ground
WIN_KITCHEN_N    = (0.74, 1.60)   # 2'-5"  x 5'-3"   north, ground (kitchen)
WIN_DINING_S     = (0.74, 1.68)   # 2'-5"  x 5'-6"   south, ground (dining)
WIN_MASTER_FRONT = (1.52, 1.52)   # 5'-0"  x 5'-0"   east, second
WIN_BED3_WEST    = (0.81, 1.52)   # 2'-8"  x 5'-0"   west, second (bedroom 3)
WIN_BED2_S       = (0.81, 1.52)   # 2'-8"  x 5'-0"   south, second
WIN_BATH_N       = (0.43, 1.22)   # 1'-5"  x 4'-0"   north, second
WIN_GABLE_R      = 0.40           # half-round radius (front gable)
WIN_BASEMENT_S   = [(0.61, 0.20), (0.91, 0.20), (0.91, 0.20)]  # 3 windows, south foundation

# Sill heights from finished floor
SILL_GROUND = 0.90    # bottom of ground-floor window above ground floor
SILL_SECOND = 0.80    # bottom of 2nd-floor window above second floor
SILL_BMT    = 0.30    # basement windows above grade

# --- Doors ----------------------------------------------------------------
DOOR_FRONT = (0.91, 2.03)   # 36" x 80"
DOOR_BACK  = (0.81, 2.03)   # 32" x 80"

# --- Front porch (from CAD) -----------------------------------------------
PORCH_W = 4.72        # 15'-6"  (wider than house by ~0.45m)
PORCH_D = 2.03        # 6'-8"
PORCH_OVERHANG = (PORCH_W - HOUSE_W) / 2   # ~0.225 each side
PORCH_FLOOR_TOP = Z_FOUND_TOP              # 0.60 (same as foundation)
PORCH_BRICK_H   = PORCH_FLOOR_TOP          # brick base 0 to 0.60
PORCH_DECK_THK  = 0.05                     # wood deck thickness on top
PORCH_RAIL_H    = 0.91                     # railing top
PORCH_RAIL_BOT  = 0.10                     # bottom rail above deck
PORCH_TOPRAIL_THK = 0.06
PORCH_BOTRAIL_THK = 0.05
PORCH_POST_SZ   = 0.13                     # square post 5"
PORCH_SPINDLE_SZ = 0.030                   # 30mm square
PORCH_SPINDLE_SPACING = 0.12               # 12cm centre-to-centre
PORCH_ROOF_AT_HOUSE_Z = Z_SECOND_FL - 0.10 # roof attaches just below 2nd floor
PORCH_ROOF_PITCH = 2/12                    # shallow shed
PORCH_ROOF_THK = 0.10
PORCH_STEPS_W = 1.20                       # ~4 ft wide steps
PORCH_STEP_RISE = 0.18
PORCH_STEP_TREAD = 0.28
PORCH_STEP_COUNT = 3                       # 3 risers @ 18cm = 54cm (porch is at 60cm)

# --- Lot (from survey) ----------------------------------------------------
LOT_W = 5.49    # 18 ft
LOT_D = 27.74   # 91 ft

# House setbacks from lot edges (approx from survey — house roughly centered N-S
# with porch facing east onto Blackthorn). Adjust if your survey numbers differ.
SETBACK_S = (LOT_W - HOUSE_W) / 2          # ~0.61 each side
SETBACK_E_TO_PORCH = 3.0                   # front yard depth (approx)

# --- Colours (sRGB 0-1, sampled from listing photos) ----------------------
COLORS = {
    'siding_cream': (0.86, 0.84, 0.78),
    'siding_white': (0.95, 0.95, 0.92),
    'brick_red':    (0.51, 0.28, 0.22),
    'roof_dark':    (0.20, 0.18, 0.17),
    'trim_white':   (0.97, 0.97, 0.95),
    'door_red':     (0.70, 0.13, 0.12),
    'glass':        (0.55, 0.65, 0.72),
    'frame_white':  (0.96, 0.96, 0.94),
    'porch_white':  (0.97, 0.97, 0.95),
    'deck_wood':    (0.55, 0.42, 0.30),
    'concrete':     (0.70, 0.68, 0.65),
    'grass':        (0.29, 0.43, 0.20),
}

# ============================================================================
# UTILITIES
# ============================================================================

def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def lin_rgba(srgb, a=1.0):
    r, g, b = srgb
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), a)

def make_material(name, color_srgb, roughness=0.75, metallic=0.0, alpha=1.0):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs['Base Color'].default_value = lin_rgba(color_srgb, alpha)
        bsdf.inputs['Roughness'].default_value = roughness
        bsdf.inputs['Metallic'].default_value = metallic
        # alpha input name varies across Blender versions
        if 'Alpha' in bsdf.inputs:
            bsdf.inputs['Alpha'].default_value = alpha
    if alpha < 1.0:
        mat.blend_method = 'BLEND'
    return mat

def ensure_collection(name, parent=None):
    parent = parent or bpy.context.scene.collection
    if name in bpy.data.collections:
        coll = bpy.data.collections[name]
        if coll.name not in [c.name for c in parent.children]:
            parent.children.link(coll)
        return coll
    coll = bpy.data.collections.new(name)
    parent.children.link(coll)
    return coll

def link_obj(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)

def assign_mat(obj, mat):
    if mat and obj.type == 'MESH':
        obj.data.materials.clear()
        obj.data.materials.append(mat)

def add_box(name, center, size, coll, mat=None):
    """Create an axis-aligned box. center=(x,y,z) of centre, size=(sx,sy,sz)."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0] / 2.0, size[1] / 2.0, size[2] / 2.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    link_obj(obj, coll)
    assign_mat(obj, mat)
    return obj

def add_plane(name, corners, coll, mat=None):
    """Create a planar mesh from 4 corner (x,y,z) points (in order)."""
    mesh = bpy.data.meshes.new(name + '_mesh')
    bm = bmesh.new()
    verts = [bm.verts.new(c) for c in corners]
    bm.faces.new(verts)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    assign_mat(obj, mat)
    return obj

def add_mesh_from_polys(name, verts, faces, coll, mat=None):
    """Create mesh from explicit verts (list of xyz tuples) and faces (lists of indices)."""
    mesh = bpy.data.meshes.new(name + '_mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    assign_mat(obj, mat)
    return obj

# ----------------------------------------------------------------------------
# Wall builder: rectangular wall in plan view, with rectangular openings cut.
# Wall built as flat mesh (single side), thickness added via Solidify modifier.
# ----------------------------------------------------------------------------
def make_wall(name, p1, p2, z_bottom, z_top, openings, mat, coll,
              outward_side='right', thickness=WALL_THK):
    """
    p1, p2:    (x,y) endpoints of wall in plan
    z_bottom, z_top: vertical extent
    openings:  list of (offset_from_p1_along_wall, z_bot, width, height)
    outward_side: 'left' or 'right' of the p1->p2 vector. Determines which
                  way the Solidify extrudes (always inward) and face winding
                  (always outward-facing normals).
    """
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        raise ValueError(f"Zero-length wall {name}")
    ux, uy = dx / length, dy / length

    # Outward normal in plan
    if outward_side == 'right':
        # right of (ux,uy) is rotation by -90: (uy, -ux)
        nx, ny = uy, -ux
    else:
        nx, ny = -uy, ux

    # Build grid of unique x (along wall) and z values
    xs = sorted({0.0, length} | {d for d, _, _, _ in openings}
                                | {d + w for d, _, w, _ in openings})
    zs = sorted({z_bottom, z_top} | {zb for _, zb, _, _ in openings}
                                  | {zb + h for _, zb, _, h in openings})

    bm = bmesh.new()
    grid = {}
    for i, xv in enumerate(xs):
        for j, zv in enumerate(zs):
            wx = p1[0] + ux * xv
            wy = p1[1] + uy * xv
            grid[(i, j)] = bm.verts.new((wx, wy, zv))

    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            x0, x1 = xs[i], xs[i + 1]
            z0, z1 = zs[j], zs[j + 1]
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            if any(d <= cx <= d + w and zb <= cz <= zb + h
                   for d, zb, w, h in openings):
                continue
            v00 = grid[(i, j)]      # along=low,  z=low
            v10 = grid[(i + 1, j)]
            v11 = grid[(i + 1, j + 1)]
            v01 = grid[(i, j + 1)]
            # CCW winding when viewed from the outward side:
            # If outward_side == 'right', moving along wall (+u) appears
            # left->right when looking from outside, so CCW = v00, v01, v11, v10
            # (i.e. up the left edge, across the top, down the right edge).
            if outward_side == 'right':
                bm.faces.new([v00, v01, v11, v10])
            else:
                bm.faces.new([v00, v10, v11, v01])

    bm.normal_update()
    mesh = bpy.data.meshes.new(name + '_mesh')
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    assign_mat(obj, mat)

    mod = obj.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = thickness
    mod.offset = -1   # extrude in -normal direction (inward)
    mod.use_even_offset = True

    return obj

# ============================================================================
# PHASE 1: SCENE SETUP
# ============================================================================

def clear_scene():
    """Remove everything from the current scene."""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    # Purge orphan data
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                bpy.data.cameras, bpy.data.collections):
        for d in list(blk):
            if d.users == 0:
                blk.remove(d)
    # Remove leftover collections under scene root (except master)
    for c in list(bpy.context.scene.collection.children):
        bpy.context.scene.collection.children.unlink(c)
        if c.users == 0:
            bpy.data.collections.remove(c)

def setup_scene():
    if CLEAR_EXISTING:
        clear_scene()

    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    s.unit_settings.scale_length = 1.0
    s.unit_settings.length_unit = 'METERS'

    # Render engine - keep default (EEVEE or Cycles) but set film transparent off
    s.render.film_transparent = False
    s.render.resolution_x = 1920
    s.render.resolution_y = 1080

    # World background - soft sky
    world = s.world or bpy.data.worlds.new("World")
    s.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.75, 0.82, 0.90, 1.0)
        bg.inputs[1].default_value = 1.2

def build_collection_tree():
    """Build the stage-aware collection hierarchy. Returns a dict of leaf colls."""
    c = {}
    c['ref']        = ensure_collection("00_Reference")
    ext             = ensure_collection("01_Exterior")
    c['shell']      = ensure_collection("Shell",        parent=ext)
    c['roof']       = ensure_collection("Roof",         parent=ext)
    c['openings']   = ensure_collection("Openings",     parent=ext)
    c['trim']       = ensure_collection("Trim",         parent=ext)
    c['porch']      = ensure_collection("Front_Porch",  parent=ext)
    c['ground']     = ensure_collection("Ground",       parent=ext)
    c['back_porch'] = ensure_collection("02_Back_Porch")          # empty (future)
    c['int_g']      = ensure_collection("03_Interior_Ground")     # empty
    c['int_2']      = ensure_collection("04_Interior_Second")     # empty
    c['int_b']      = ensure_collection("05_Interior_Basement")   # empty
    c['land']       = ensure_collection("06_Landscape")           # empty
    c['lights']     = ensure_collection("07_Lighting_Camera")
    return c

# ============================================================================
# PHASE 2: MATERIALS
# ============================================================================

def build_materials():
    m = {}
    m['siding']  = make_material('MAT_Siding_Cream',  COLORS['siding_cream'], 0.85)
    m['siding2'] = make_material('MAT_Siding_White',  COLORS['siding_white'], 0.85)
    m['brick']   = make_material('MAT_Brick_Red',     COLORS['brick_red'],    0.95)
    m['roof']    = make_material('MAT_Roof_Dark',     COLORS['roof_dark'],    0.90)
    m['trim']    = make_material('MAT_Trim_White',    COLORS['trim_white'],   0.70)
    m['door']    = make_material('MAT_Door_Red',      COLORS['door_red'],     0.45)
    m['glass']   = make_material('MAT_Glass',         COLORS['glass'],        0.10,
                                  metallic=0.0, alpha=0.35)
    m['frame']   = make_material('MAT_Window_Frame',  COLORS['frame_white'],  0.55)
    m['porch']   = make_material('MAT_Porch_White',   COLORS['porch_white'],  0.65)
    m['deck']    = make_material('MAT_Deck_Wood',     COLORS['deck_wood'],    0.85)
    m['conc']    = make_material('MAT_Concrete',      COLORS['concrete'],     0.95)
    m['grass']   = make_material('MAT_Grass',         COLORS['grass'],        1.00)
    return m

# ============================================================================
# PHASE 3: FOUNDATION
# ============================================================================

def build_foundation(mats, colls):
    """A box matching the building footprint, from grade to foundation top."""
    f_off = 0.02  # tiny outset so foundation reads as a base

    # Main body
    cx = HOUSE_D / 2
    cy = HOUSE_W / 2
    cz = FOUNDATION_H / 2
    main = add_box('EXT_Shell_Foundation_Main',
                   (cx, cy, cz),
                   (HOUSE_D + 2 * f_off, HOUSE_W + 2 * f_off, FOUNDATION_H),
                   colls['shell'], mats['brick'])

    # Kitchen bump-out (north side, west end)
    bump_cx = BUMP_X0 + BUMP_W / 2
    bump_cy = HOUSE_W + BUMP_D / 2
    bump = add_box('EXT_Shell_Foundation_Bump',
                   (bump_cx, bump_cy, cz),
                   (BUMP_W + 2 * f_off, BUMP_D + 2 * f_off, FOUNDATION_H),
                   colls['shell'], mats['brick'])

# ============================================================================
# PHASE 4: WALLS
# ============================================================================

def build_walls(mats, colls):
    """All exterior walls of the house body, ground floor + second floor.
    Walls span from Z_FOUND_TOP up to Z_EAVE for N/S walls,
    and Z_FOUND_TOP up to Z_EAVE for E/W (gable triangles added separately).
    """
    s = mats['siding']

    # Coordinates of house body corners in plan (CCW from SW):
    SW = (0.0,     0.0)
    SE = (HOUSE_D, 0.0)
    NE_main = (HOUSE_D, HOUSE_W)
    NW_main = (0.0,     HOUSE_W)
    # Bump-out corners (N side, x in [0, BUMP_W])
    BSE = (BUMP_W, HOUSE_W)
    BNE = (BUMP_W, HOUSE_W + BUMP_D)
    BNW = (0.0,    HOUSE_W + BUMP_D)

    z_b = Z_FOUND_TOP
    z_t = Z_EAVE

    # -------------------- SOUTH WALL (full length) -------------------------
    # p1=SW, p2=SE, walking east. Outward side = right of (east) = south = correct.
    south_openings = [
        # Ground floor: dining window (south)
        # CAD shows it near the dining area, ~middle of the wall length.
        # The dining/living section is the eastern ~5.4 m of the house.
        # Place dining window centred around x = 5.5 from SW.
        (5.50 - WIN_DINING_S[0]/2,
         Z_GROUND_FL + SILL_GROUND,
         WIN_DINING_S[0], WIN_DINING_S[1]),
        # Second floor: bedroom 2 south window, roughly centred ~x=4.0
        (4.40 - WIN_BED2_S[0]/2,
         Z_SECOND_FL + SILL_SECOND,
         WIN_BED2_S[0], WIN_BED2_S[1]),
        # Basement windows (3) in the foundation portion - but foundation is
        # a separate object, so we cut these into the foundation, not the wall.
    ]
    make_wall('EXT_Shell_Wall_South', SW, SE, z_b, z_t,
              south_openings, s, colls['shell'], outward_side='right')

    # -------------------- NORTH WALL (main, between bump corners) ---------
    # Walk west: from NE_main to BSE (east half) — east of bump only
    # then from BNW to NW_main (west of bump only)
    # Bump-out has its own three walls.
    # Outward side for a wall going from NE_main(east) to BSE(west of bump start):
    #   direction is -X, outward is +Y (north) = right of -X.
    # Simpler: do two separate north-wall segments.
    n_open_east = [
        # Kitchen window (north) - kitchen is the WESTERN ~3.96m of the house,
        # so the kitchen north wall is between bump and back of house...
        # Actually kitchen is at the back (west), and its north wall IS the
        # bump-out wall. The wall east of the bump is over dining/living,
        # which has no north window.
    ]
    # East segment: from NE_main going west to (BUMP_W, HOUSE_W)
    make_wall('EXT_Shell_Wall_North_East', NE_main, BSE, z_b, z_t,
              n_open_east, s, colls['shell'], outward_side='right')

    # West segment: from (0, HOUSE_W+BUMP_D) going west to (0, HOUSE_W)? No -
    # west of bump-out the original north wall doesn't exist (bump replaces it).
    # The bump-out's WEST wall sits at x=0, from y=HOUSE_W to y=HOUSE_W+BUMP_D.
    # That's a separate (short) wall, handled below.

    # -------------------- BUMP-OUT WALLS ----------------------------------
    # West side of bump: from NW_main(0, HOUSE_W) going north to BNW(0, HOUSE_W+BUMP_D)
    # direction +Y, outward = -X (west) = right of +Y? right of +Y is +X. So 'left'.
    make_wall('EXT_Shell_Wall_Bump_West', NW_main, BNW, z_b, z_t,
              [], s, colls['shell'], outward_side='left')

    # North side of bump: from BNW going east to BNE
    # direction +X, outward = +Y (north) = left of +X
    bump_n_open = [
        # Kitchen north window
        (BUMP_W / 2 - WIN_KITCHEN_N[0] / 2,
         Z_GROUND_FL + SILL_GROUND,
         WIN_KITCHEN_N[0], WIN_KITCHEN_N[1]),
    ]
    make_wall('EXT_Shell_Wall_Bump_North', BNW, BNE, z_b, z_t,
              bump_n_open, s, colls['shell'], outward_side='left')

    # East side of bump: from BNE going south to BSE
    # direction -Y, outward = +X (east) = left of -Y? right of -Y is -X. So 'left'.
    make_wall('EXT_Shell_Wall_Bump_East', BNE, BSE, z_b, z_t,
              [], s, colls['shell'], outward_side='left')

    # -------------------- EAST WALL (front, full length) -------------------
    # p1=SE, p2=NE_main, walking north. Outward = east = right of +Y? right of +Y = +X. So 'right'.
    east_openings = [
        # Living room front window — centred around middle of east wall,
        # roughly offset 1.20 from south (front door takes ~1.0m from the south side or center)
        # Door is on the south part of front, window on the north part.
        # Living room window placement: y ~ 2.85 (towards north)
        (2.85 - WIN_LIVING_FRONT[0]/2,
         Z_GROUND_FL + SILL_GROUND,
         WIN_LIVING_FRONT[0], WIN_LIVING_FRONT[1]),
        # Front door — closer to south side
        (1.30 - DOOR_FRONT[0]/2,
         Z_GROUND_FL,
         DOOR_FRONT[0], DOOR_FRONT[1]),
        # Master bedroom front window — second floor, ~centred
        (HOUSE_W / 2 - WIN_MASTER_FRONT[0]/2,
         Z_SECOND_FL + SILL_SECOND,
         WIN_MASTER_FRONT[0], WIN_MASTER_FRONT[1]),
    ]
    make_wall('EXT_Shell_Wall_East', SE, NE_main, z_b, z_t,
              east_openings, s, colls['shell'], outward_side='right')

    # -------------------- WEST WALL (back, between BNW->SW going south) ---
    # Wall from BNW(0, HOUSE_W+BUMP_D) going south to SW(0, 0)
    # direction -Y, outward = -X (west) = right of -Y = +X? no, right of -Y in 2D is -X.
    # So outward_side='right'.
    # The wall is one continuous line at x=0 from y=HOUSE_W+BUMP_D down to y=0.
    west_openings = [
        # Bedroom 3 west window — second floor. Wall length total is HOUSE_W + BUMP_D = 5.21m.
        # Bedroom 3 occupies roughly the south-west corner of the second floor.
        # Place window centred at y=1.20 from north end (so y_along_wall from BNW = HOUSE_W+BUMP_D - 1.20)
        # Easier: place from p1 (BNW) going south, so distance = (BUMP_D + center_of_bedroom_from_house_north).
        # We'll center the west window roughly mid-bedroom 3, around the south half of the wall.
        (BUMP_D + HOUSE_W * 0.75 - WIN_BED3_WEST[0]/2,
         Z_SECOND_FL + SILL_SECOND,
         WIN_BED3_WEST[0], WIN_BED3_WEST[1]),
        # Back door at ground floor, near the south part of the wall
        (BUMP_D + HOUSE_W * 0.55 - DOOR_BACK[0]/2,
         Z_GROUND_FL,
         DOOR_BACK[0], DOOR_BACK[1]),
    ]
    make_wall('EXT_Shell_Wall_West', BNW, SW, z_b, z_t,
              west_openings, s, colls['shell'], outward_side='right')

    # -------------------- North-wall bathroom window ----------------------
    # The W/R (bathroom) window is on the north wall on the second floor,
    # on the east segment between bump and NE_main, but bathroom is at the
    # top-LEFT (north-west) of second floor near the W/R label = above the
    # bump-out area. The bathroom is over the kitchen.
    # We'll add a small dormer-style window on the bump-out's north wall second floor —
    # but the bump is only ground floor in CAD. Looking at second-floor plan,
    # the W/R is on the north side of the second floor, ABOVE the kitchen.
    # So the bathroom window goes on the NORTH wall, second floor, on the
    # EAST-segment (since the bump only exists at ground floor).
    # We need to add this opening to the existing North_East wall by re-creating it
    # or making a second pass. For simplicity, we'll add it as a discrete opening
    # by rebuilding that wall with the new opening included.
    # Rebuild north-east wall with the bathroom window included:
    # (delete and recreate)
    old = bpy.data.objects.get('EXT_Shell_Wall_North_East')
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    n_east_len = math.hypot(NE_main[0] - BSE[0], NE_main[1] - BSE[1])  # = HOUSE_D - BUMP_W
    n_open_east = [
        # Bath window — place near the west end (closer to bump-out side)
        (n_east_len - 1.20,    # 1.2m from BSE going east-->NE_main direction (we walk from NE_main to BSE)
         Z_SECOND_FL + SILL_SECOND,
         WIN_BATH_N[0], WIN_BATH_N[1]),
    ]
    make_wall('EXT_Shell_Wall_North_East', NE_main, BSE, z_b, z_t,
              n_open_east, s, colls['shell'], outward_side='right')

# ============================================================================
# PHASE 5: GABLES (triangular tops of east and west walls)
# ============================================================================

def build_gables(mats, colls):
    """Front (east) and back (west) gables: triangular siding from eave to ridge.
    Front gable has the half-round window with 3 radial dividers.
    """
    s = mats['siding']

    # Front (east) gable triangle vertices:
    # corners along the east wall at eave: (HOUSE_D, 0, Z_EAVE) and (HOUSE_D, HOUSE_W, Z_EAVE)
    # peak at (HOUSE_D, HOUSE_W/2, Z_RIDGE)
    # The half-round window cuts out a semi-circle in the gable.
    east_corners = [
        (HOUSE_D, 0.0,        Z_EAVE),
        (HOUSE_D, HOUSE_W,    Z_EAVE),
        (HOUSE_D, HOUSE_W/2,  Z_RIDGE),
    ]
    # Build the triangle with a semicircular hole using bmesh
    front_gable = make_gable_with_round_window(
        'EXT_Shell_Gable_East', east_corners,
        center=(HOUSE_D, HOUSE_W/2, Z_EAVE + 0.90),
        radius=WIN_GABLE_R,
        normal=(1, 0, 0),
        coll=colls['shell'], mat=s)

    # Back (west) gable - no window
    west_corners = [
        (0.0, HOUSE_W,    Z_EAVE),
        (0.0, 0.0,        Z_EAVE),
        (0.0, HOUSE_W/2,  Z_RIDGE),
    ]
    add_mesh_from_polys('EXT_Shell_Gable_West',
                        west_corners, [[0, 1, 2]],
                        colls['shell'], s)

    # Also need siding to fill the trapezoidal panels above the eave on south/north walls
    # (between the wall top at Z_EAVE and the sloping roof line).
    # For an end-gabled house, the second floor walls already extend up to Z_EAVE
    # on north and south; the GABLE is only the triangular end. So no extra panels.

    # Solidify the gables slightly so they read as 3D
    for nm in ('EXT_Shell_Gable_East', 'EXT_Shell_Gable_West'):
        ob = bpy.data.objects.get(nm)
        if ob:
            mod = ob.modifiers.new('Solidify', 'SOLIDIFY')
            mod.thickness = WALL_THK
            mod.offset = -1


def make_gable_with_round_window(name, triangle_corners, center, radius, normal, coll, mat):
    """Build a triangular gable with a semicircular hole for the half-round window.
    triangle_corners: 3 vertices of the gable in world coords (the last one is the peak).
    center: center of the half-round's straight (bottom) edge (where the diameter sits).
    normal: outward normal direction (used to place radial divider geometry later).
    """
    bm = bmesh.new()

    # Add the triangle as 3 vertices, but with the semicircle as additional edge vertices.
    p1, p2, peak = [Vector(c) for c in triangle_corners]
    # Center of the semicircle, on the wall plane
    cen = Vector(center)

    # Determine in-plane axes (so we can place the semicircle correctly)
    # Plane normal is along +X (east wall). In-plane axes are Y and Z.
    # Bottom edge of semicircle runs along Y at z = cen.z
    # Top of semicircle at z = cen.z + radius
    N_ARC = 16
    arc_verts = []
    for i in range(N_ARC + 1):
        ang = math.pi * (1 - i / N_ARC)   # from pi to 0
        y = cen.y + radius * math.cos(ang)
        z = cen.z + radius * math.sin(ang)
        arc_verts.append(bm.verts.new((cen.x, y, z)))
    # Now arc_verts[0] is at (cen.x, cen.y - radius, cen.z)
    # and arc_verts[-1] is at (cen.x, cen.y + radius, cen.z)
    # The semicircle is above (z > cen.z).

    # Triangle corners
    vc1 = bm.verts.new(p1)
    vc2 = bm.verts.new(p2)
    vpk = bm.verts.new(peak)

    bm.verts.ensure_lookup_table()

    # Build the gable face as a polygon with a "hole".
    # bmesh doesn't directly support faces-with-holes, so we triangulate manually.
    # Approach: the gable area is bounded by:
    #   p1 -> arc_left (cen.y - radius edge) -> arc curve to arc_right -> p2 -> peak -> p1
    # Plus we need to close the bottom of the hole: the diameter line from arc_left to arc_right
    # is the lower edge of the hole, but it's NOT part of the outer boundary - the gable face
    # is solid below the diameter and around the semicircle above.
    #
    # We'll create the gable as:
    #   bottom strip (a thin quad below the diameter, but the diameter IS the gable bottom
    #   only if cen.z == Z_EAVE — generally we have a sill below the window).
    #
    # Cleaner approach: divide gable into pieces.
    #
    # Bottom-left polygon: p1 -> arc[0] -> (cen below arc[0]? no, arc[0] is at z=cen.z) -> 
    # Actually arc[0] is at (cen.x, cen.y - radius, cen.z). That's at the wall plane, at z=cen.z.
    # The triangle is from p1 (cen.y-? , Z_EAVE) up to peak (cen.y, Z_RIDGE).
    # p1.z == Z_EAVE, peak.z == Z_RIDGE, cen.z = Z_EAVE + 0.90 (above eave by 0.90m).
    #
    # The semicircle's diameter is at z=cen.z. From y=cen.y-radius to y=cen.y+radius.
    # All above z=cen.z within radius is the HOLE.
    #
    # Below z=cen.z, the gable is fully filled (it's the area between Z_EAVE and the diameter line).
    # Above z=cen.z, the gable is the triangle minus the semicircle hole.
    #
    # Let's split:
    # Region A (below cen.z): rectangle from (p1.y, Z_EAVE) to (p2.y, cen.z)
    # Region B (above cen.z, around hole): triangle from peak down to diameter, minus semicircle
    #
    # Region A is just a rectangle.

    # ---- Region A: rectangle below the semicircle ----
    # Corners: (p1.y, Z_EAVE), (p2.y, Z_EAVE), (p2.y, cen.z), (p1.y, cen.z)
    a_bl = bm.verts.new((cen.x, p1.y,  Z_EAVE))    # NB: same as vc1 location -> reuse? Use vc1.
    a_br = bm.verts.new((cen.x, p2.y,  Z_EAVE))    # same as vc2
    a_tr = bm.verts.new((cen.x, p2.y,  cen.z))
    a_tl = bm.verts.new((cen.x, p1.y,  cen.z))
    # Hmm vc1 and a_bl are at the same location. To avoid duplicate verts, just reuse.
    # Simpler: rebuild without the original vc1/vc2/vpk. Use only the new verts.
    # Clear and restart:
    bm.clear()

    # Outer triangle corners
    P1 = bm.verts.new(p1)      # bottom-left (low Y)
    P2 = bm.verts.new(p2)      # bottom-right (high Y)
    PK = bm.verts.new(peak)    # peak (middle Y, high Z)

    # Two more verts at the diameter line, on the wall plane at z=cen.z, y=p1.y and y=p2.y
    DL = bm.verts.new((cen.x, p1.y, cen.z))   # bottom-left of region B (rect side)
    DR = bm.verts.new((cen.x, p2.y, cen.z))   # bottom-right of region B

    # Arc verts (semicircle from (cen.y-r, cen.z) to (cen.y+r, cen.z) over the top)
    arc = []
    for i in range(N_ARC + 1):
        ang = math.pi * (1 - i / N_ARC)
        y = cen.y + radius * math.cos(ang)
        z = cen.z + radius * math.sin(ang)
        arc.append(bm.verts.new((cen.x, y, z)))

    bm.verts.ensure_lookup_table()

    # Region A: quad from P1 to P2 to DR to DL
    # But the actual gable bottom edge is at Z_EAVE which equals p1.z and p2.z.
    # P1 = (cen.x, p1.y, Z_EAVE)
    # P2 = (cen.x, p2.y, Z_EAVE)
    # DL = (cen.x, p1.y, cen.z)
    # DR = (cen.x, p2.y, cen.z)
    # Winding for outward (+X) normal: viewed from +X, the gable is to the right of viewer.
    # CCW from +X view: P1 -> DL -> DR -> P2 (going up the left, across top, down the right)
    # Wait that's not right either. Let me think.
    # Viewing from +X (outside), the Y axis points LEFT in screen, Z points UP.
    # P1 (low Y) is on the right of view. P2 (high Y) is on the left of view.
    # CCW from +X view: P1 (lower right) -> P2 (lower left) -> DR ... wait.
    # 
    # Easier: just make both windings and let normal_update decide. Or set both.
    # Let's do CCW assuming +X normal:
    # In a right-handed system, normal = (v2-v1) x (v3-v1).
    # If v1, v2, v3 = P1, P2, PK (going around peak),
    # v2-v1 = (0, p2.y-p1.y, 0)  -- positive Y direction
    # v3-v1 = (0, cen.y-p1.y, Z_RIDGE-Z_EAVE)
    # cross = (Y * dZ - 0, 0 - 0*dY, 0 - dY*(cen.y-p1.y))? Let me compute properly.
    # actually (a × b) where a=(0, ay, 0) and b=(0, by, bz):
    # (ay*bz - 0*by, 0*0 - 0*bz, 0*by - ay*0) = (ay*bz, 0, 0)
    # ay = p2.y - p1.y > 0, bz = Z_RIDGE - Z_EAVE > 0, so cross.x > 0. Normal points +X. Good.
    # So P1, P2, PK winding gives +X normal. Let me use that order convention for all faces.

    # Region A (rectangle):  P1 -> P2 -> DR -> DL
    # P1 lower-low Y, P2 lower-high Y, DR upper-high Y, DL upper-low Y
    # normal: (P2-P1) x (DR-P1) = (0,+,0) x (0,+,+) = (+,0,0). Good, +X.
    bm.faces.new([P1, P2, DR, DL])

    # Region B: the area above the diameter, which is a triangle bounded by DL, DR, PK
    # but with the semicircle hole carved out.
    # We'll create this as a fan of triangles from PK around the perimeter:
    #   PK -> DL -> arc[0]  (left edge below arc)
    #   Then triangles around the arc: PK -> arc[i] -> arc[i+1]
    #   Then PK -> arc[-1] -> DR  (right edge below arc)
    # The "below arc, between DL and arc[0]" portion is a degenerate strip (since
    # arc[0] is at the same y as DL and at z=cen.z), so it's a thin segment.
    # Actually arc[0] = (cen.x, cen.y - radius, cen.z). DL = (cen.x, p1.y, cen.z).
    # These have the same z. arc[0].y > p1.y (since radius < HOUSE_W/2).
    # So DL is to the LEFT of arc[0] in y. We need a triangle: PK, DL, arc[0].
    bm.faces.new([PK, DL, arc[0]])      # left slope panel
    # Fan around the semicircle
    for i in range(N_ARC):
        bm.faces.new([PK, arc[i], arc[i+1]])
    bm.faces.new([PK, arc[N_ARC], DR])  # right slope panel

    # Need to check normals are all +X. The DL/arc[0]/PK triangle:
    # (DL-PK) x (arc[0]-PK)
    # DL-PK = (0, p1.y - cen.y, cen.z - Z_RIDGE) = (0, -(radius+gap), -(gable_rise - 0.9))
    # arc[0]-PK = (0, -radius, cen.z - Z_RIDGE)
    # Cross product x = (DL-PK).y * (arc[0]-PK).z - (DL-PK).z * (arc[0]-PK).y
    # = (-(r+g))*(c.z - Z_R) - (-(grise-0.9))*(-r)
    # = (-(r+g))(c.z - Z_R) + (grise-0.9)(-r)... getting complex.
    # Just trust the winding and run normal_update; flip if needed.

    bm.normal_update()

    # If any face has negative X normal, flip it
    for f in bm.faces:
        if f.normal.x < 0:
            f.normal_flip()
    bm.normal_update()

    mesh = bpy.data.meshes.new(name + '_mesh')
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    assign_mat(obj, mat)

    return obj


def build_gable_window_frame(mats, colls):
    """Half-round window: trim around the perimeter, 3 radial dividers, glass disc."""
    # Position (matches make_gable_with_round_window above)
    cen = Vector((HOUSE_D, HOUSE_W / 2, Z_EAVE + 0.90))
    R = WIN_GABLE_R
    thk_in  = 0.04   # protrusion outward of trim
    thk_out = 0.04
    trim_w  = 0.06   # trim width

    # We'll build a thin half-torus-ish frame as a flat ring + bottom strip.
    # Easier: outer half-circle + inner half-circle, joined as a thin band, extruded.
    bm = bmesh.new()
    N = 24
    outer = []
    inner = []
    for i in range(N + 1):
        ang = math.pi * (1 - i / N)
        # Outer radius vertices
        y_o = cen.y + R * math.cos(ang)
        z_o = cen.z + R * math.sin(ang)
        # Inner radius vertices
        y_i = cen.y + (R - trim_w) * math.cos(ang)
        z_i = cen.z + (R - trim_w) * math.sin(ang)
        outer.append(bm.verts.new((cen.x + thk_out, y_o, z_o)))
        inner.append(bm.verts.new((cen.x + thk_out, y_i, z_i)))
    # Bottom straight piece of trim: from (y=cen.y-R) to (y=cen.y+R) at z=cen.z
    # Use first and last verts already created (outer[0], outer[N])
    # Inner band: same but at inner radius - but the bottom is straight, so we
    # add explicit bottom-rectangle of trim from (cen.y - R, cen.z) to (cen.y + R, cen.z)
    # with trim width trim_w going DOWN (z < cen.z).
    bl = bm.verts.new((cen.x + thk_out, cen.y - R,  cen.z))
    br = bm.verts.new((cen.x + thk_out, cen.y + R,  cen.z))
    bli = bm.verts.new((cen.x + thk_out, cen.y - R, cen.z - trim_w))
    bri = bm.verts.new((cen.x + thk_out, cen.y + R, cen.z - trim_w))
    # Actually the bottom of the half-round is the diameter — the trim along that
    # diameter is the horizontal sill. We'll make it a thin rectangle below.
    bm.faces.new([bl, br, bri, bli])

    # Outer-to-inner band (the curved trim)
    for i in range(N):
        bm.faces.new([outer[i], outer[i+1], inner[i+1], inner[i]])

    # Three radial dividers (white trim crossing the glass):
    # at angles pi/4, pi/2, 3pi/4 — radiating from center
    div_thk = 0.03   # 3cm trim
    div_w   = 0.025
    for ang in (math.pi/4, math.pi/2, 3*math.pi/4):
        y_end = cen.y + (R - trim_w) * math.cos(ang)
        z_end = cen.z + (R - trim_w) * math.sin(ang)
        # Divider runs from (cen.y, cen.z) to (y_end, z_end)
        # Make a thin rectangle aligned to that direction.
        dy = y_end - cen.y
        dz = z_end - cen.z
        length = math.hypot(dy, dz)
        uy, uz = dy/length, dz/length
        # Perpendicular in-plane direction (in YZ plane): rotate 90 degrees
        py, pz = -uz, uy
        hw = div_w / 2
        # Four corners of the divider rectangle
        v1 = bm.verts.new((cen.x + thk_out + 0.001, cen.y + py*hw, cen.z + pz*hw))
        v2 = bm.verts.new((cen.x + thk_out + 0.001, cen.y - py*hw, cen.z - pz*hw))
        v3 = bm.verts.new((cen.x + thk_out + 0.001, cen.y + dy - py*hw, cen.z + dz - pz*hw))
        v4 = bm.verts.new((cen.x + thk_out + 0.001, cen.y + dy + py*hw, cen.z + dz + pz*hw))
        bm.faces.new([v1, v3, v4])  # weird ordering; just need a thin strip
        bm.faces.new([v1, v2, v3])

    bm.normal_update()
    mesh = bpy.data.meshes.new('EXT_Window_Gable_Half_mesh')
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('EXT_Window_Gable_Half', mesh)
    colls['openings'].objects.link(obj)
    assign_mat(obj, mats['frame'])

    # Solidify to give the trim depth
    mod = obj.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = 0.04
    mod.offset = 1

    # Glass disc: a flat half-disc filling the hole, inset slightly
    bm = bmesh.new()
    glass_verts = [bm.verts.new((cen.x + 0.01, cen.y - (R - trim_w - 0.005), cen.z))]
    for i in range(N + 1):
        ang = math.pi * (1 - i / N)
        y = cen.y + (R - trim_w - 0.005) * math.cos(ang)
        z = cen.z + (R - trim_w - 0.005) * math.sin(ang)
        glass_verts.append(bm.verts.new((cen.x + 0.01, y, z)))
    # Triangulate as a fan from the centre point
    centre_v = bm.verts.new((cen.x + 0.01, cen.y, cen.z))
    for i in range(1, len(glass_verts) - 1):
        bm.faces.new([centre_v, glass_verts[i], glass_verts[i+1]])
    bm.normal_update()
    gmesh = bpy.data.meshes.new('EXT_Window_Gable_Glass_mesh')
    bm.to_mesh(gmesh)
    bm.free()
    gobj = bpy.data.objects.new('EXT_Window_Gable_Glass', gmesh)
    colls['openings'].objects.link(gobj)
    assign_mat(gobj, mats['glass'])

# ============================================================================
# PHASE 6: ROOF
# ============================================================================

def build_roof(mats, colls):
    """Main gable roof — two sloped rectangles meeting at the ridge,
    with eave overhangs on N and S sides and rake overhangs on E and W gable ends."""
    r = mats['roof']

    # Slope drop at eave from wall top
    eave_drop = EAVE_OVERHANG * ROOF_PITCH

    # Ridge X range (with rake overhang)
    rx0 = -RAKE_OVERHANG
    rx1 = HOUSE_D + RAKE_OVERHANG

    # South slope: from (x, -EAVE_OVERHANG, Z_EAVE - eave_drop) up to (x, HOUSE_W/2, Z_RIDGE)
    s_lo_z = Z_EAVE - eave_drop
    south_verts = [
        (rx0, -EAVE_OVERHANG, s_lo_z),
        (rx1, -EAVE_OVERHANG, s_lo_z),
        (rx1, HOUSE_W / 2,    Z_RIDGE),
        (rx0, HOUSE_W / 2,    Z_RIDGE),
    ]
    add_plane('EXT_Roof_South', south_verts, colls['roof'], r)

    # North slope - mirror
    north_verts = [
        (rx0, HOUSE_W + EAVE_OVERHANG, s_lo_z),
        (rx0, HOUSE_W / 2,             Z_RIDGE),
        (rx1, HOUSE_W / 2,             Z_RIDGE),
        (rx1, HOUSE_W + EAVE_OVERHANG, s_lo_z),
    ]
    add_plane('EXT_Roof_North', north_verts, colls['roof'], r)

    # Thicken with Solidify
    for nm in ('EXT_Roof_South', 'EXT_Roof_North'):
        ob = bpy.data.objects.get(nm)
        if ob:
            mod = ob.modifiers.new('Solidify', 'SOLIDIFY')
            mod.thickness = 0.10
            mod.offset = 1

    # Small bump-out roof: simple shed roof over the bump area.
    # Bump occupies x in [0, BUMP_W], y in [HOUSE_W, HOUSE_W+BUMP_D].
    # Cap it with a sloped roof from the main house wall (at y=HOUSE_W) down to the
    # bump's outer wall (y=HOUSE_W+BUMP_D), descending slightly.
    bump_high_z = Z_GROUND_CL + 0.30   # just above ground-floor ceiling
    bump_low_z  = bump_high_z - 0.30   # slope down 30cm
    bump_roof_verts = [
        (-0.05,           HOUSE_W,           bump_high_z),
        (BUMP_W + 0.05,   HOUSE_W,           bump_high_z),
        (BUMP_W + 0.05,   HOUSE_W + BUMP_D + 0.10, bump_low_z),
        (-0.05,           HOUSE_W + BUMP_D + 0.10, bump_low_z),
    ]
    bro = add_plane('EXT_Roof_Bump', bump_roof_verts, colls['roof'], r)
    mod = bro.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = 0.08
    mod.offset = 1

# ============================================================================
# PHASE 7: WINDOWS (frames + glass)
# ============================================================================

def build_window(name, wall_plane, position, size, outward, mats, colls,
                 mullion=True):
    """Build a window frame + glass at the given opening.
    wall_plane: 'south', 'north', 'east', 'west', or ('bump_north') — picks orientation
    position: (x_center, y_center, z_bottom_of_opening) in world coords
    size: (width, height)
    outward: outward direction unit vector
    mullion: if True, add a horizontal divider at 2/3 height and vertical divider in lower 1/3
    """
    w, h = size
    frame_w = 0.06     # frame width
    frame_thk = 0.06   # depth (protrusion from wall)
    pos = Vector(position)
    out = Vector(outward)

    # In-plane axes
    if abs(out.x) > 0.5:   # east or west wall, in-plane = Y horizontal, Z vertical
        in_h = Vector((0, 1, 0))   # along wall
    else:                  # north or south wall, in-plane = X horizontal
        in_h = Vector((1, 0, 0))
    in_v = Vector((0, 0, 1))

    centre = pos + in_v * (h / 2)   # center of opening
    # Build frame as 4 thin boxes around the perimeter
    half_w = w / 2
    half_h = h / 2
    # Top frame piece
    top_cen = centre + in_v * (half_h - frame_w / 2)
    top_sz = (frame_thk, w, frame_w) if abs(out.x) > 0.5 else (w, frame_thk, frame_w)
    bot_cen = centre - in_v * (half_h - frame_w / 2)
    bot_sz = top_sz
    left_cen = centre - in_h * (half_w - frame_w / 2)
    left_sz = (frame_thk, frame_w, h) if abs(out.x) > 0.5 else (frame_w, frame_thk, h)
    right_cen = centre + in_h * (half_w - frame_w / 2)
    right_sz = left_sz

    # Push frame outward by half its depth so it sits in the wall plane
    push = out * (frame_thk / 2)
    add_box(name + '_Frame_T', (top_cen + push).to_tuple(),   top_sz,   colls['openings'], mats['frame'])
    add_box(name + '_Frame_B', (bot_cen + push).to_tuple(),   bot_sz,   colls['openings'], mats['frame'])
    add_box(name + '_Frame_L', (left_cen + push).to_tuple(),  left_sz,  colls['openings'], mats['frame'])
    add_box(name + '_Frame_R', (right_cen + push).to_tuple(), right_sz, colls['openings'], mats['frame'])

    # Mullions (2/3 horizontal divider, lower vertical divider)
    if mullion:
        mh = h * (1/3)   # divider at 1/3 from bottom
        m_cen = centre - in_v * (half_h - mh)
        m_sz = (frame_thk, w - 2*frame_w, frame_w*0.7) if abs(out.x) > 0.5 \
               else (w - 2*frame_w, frame_thk, frame_w*0.7)
        add_box(name + '_Mullion_H', (m_cen + push).to_tuple(),
                m_sz, colls['openings'], mats['frame'])
        # Vertical mullion in lower 1/3, centred
        v_cen = centre - in_v * (half_h - mh/2)
        v_sz = (frame_thk, frame_w*0.7, mh - frame_w) if abs(out.x) > 0.5 \
               else (frame_w*0.7, frame_thk, mh - frame_w)
        add_box(name + '_Mullion_V', (v_cen + push).to_tuple(),
                v_sz, colls['openings'], mats['frame'])

    # Glass pane (slightly recessed)
    glass_push = out * (frame_thk / 2 - 0.01)
    glass_sz = (0.01, w - 2*frame_w*0.8, h - 2*frame_w*0.8) if abs(out.x) > 0.5 \
               else (w - 2*frame_w*0.8, 0.01, h - 2*frame_w*0.8)
    add_box(name + '_Glass', (centre + glass_push).to_tuple(),
            glass_sz, colls['openings'], mats['glass'])


def build_windows(mats, colls):
    # East (front) — living room window
    pos = (HOUSE_D, 2.85, Z_GROUND_FL + SILL_GROUND)
    build_window('EXT_Win_LivingFront', 'east', pos, WIN_LIVING_FRONT,
                 (1, 0, 0), mats, colls, mullion=True)

    # East (front) — master bedroom window
    pos = (HOUSE_D, HOUSE_W / 2, Z_SECOND_FL + SILL_SECOND)
    build_window('EXT_Win_MasterFront', 'east', pos, WIN_MASTER_FRONT,
                 (1, 0, 0), mats, colls, mullion=True)

    # South — dining window
    pos = (5.50, 0.0, Z_GROUND_FL + SILL_GROUND)
    build_window('EXT_Win_DiningS', 'south', pos, WIN_DINING_S,
                 (0, -1, 0), mats, colls, mullion=False)

    # South — bedroom 2 second floor
    pos = (4.40, 0.0, Z_SECOND_FL + SILL_SECOND)
    build_window('EXT_Win_Bed2S', 'south', pos, WIN_BED2_S,
                 (0, -1, 0), mats, colls, mullion=False)

    # North bump-out — kitchen window
    pos = (BUMP_W / 2, HOUSE_W + BUMP_D, Z_GROUND_FL + SILL_GROUND)
    build_window('EXT_Win_KitchenN', 'north', pos, WIN_KITCHEN_N,
                 (0, 1, 0), mats, colls, mullion=False)

    # North (east segment) — bathroom window second floor
    n_east_len = HOUSE_D - BUMP_W
    # Wall walked from NE_main toward BSE: we placed opening at n_east_len - 1.20 along that direction
    # In world: x = HOUSE_D - (n_east_len - 1.20 + WIN_BATH_N[0]/2)... easier to compute directly:
    # bath window centred at: starting from BSE = (BUMP_W, HOUSE_W), moving east (toward NE_main),
    # 1.20m from the BSE side -> x_center = BUMP_W + 1.20
    bath_x = BUMP_W + 1.20
    pos = (bath_x, HOUSE_W, Z_SECOND_FL + SILL_SECOND)
    build_window('EXT_Win_BathN', 'north', pos, WIN_BATH_N,
                 (0, 1, 0), mats, colls, mullion=False)

    # West (back) — bedroom 3 window
    # Wall walked from BNW(0, HOUSE_W+BUMP_D) south to SW(0,0): length = HOUSE_W + BUMP_D
    # Opening offset from BNW: BUMP_D + HOUSE_W*0.75
    # y_center = (HOUSE_W + BUMP_D) - (BUMP_D + HOUSE_W*0.75 + WIN_BED3_WEST[0]/2 - WIN_BED3_WEST[0]/2)
    # Simpler: place window centred at y = HOUSE_W * 0.25 (south-west corner of 2nd floor)
    bed3_y = HOUSE_W * 0.25
    pos = (0.0, bed3_y, Z_SECOND_FL + SILL_SECOND)
    build_window('EXT_Win_Bed3W', 'west', pos, WIN_BED3_WEST,
                 (-1, 0, 0), mats, colls, mullion=False)

    # Gable half-round (front)
    build_gable_window_frame(mats, colls)

    # Basement windows on south foundation
    spacings = [1.5, 5.0, 7.5]   # x positions
    for i, (sw, sh) in enumerate(WIN_BASEMENT_S):
        x = spacings[i] if i < len(spacings) else 2.0 + i * 2.5
        # foundation wall surface is at y = 0
        # opening: width sw, height sh, sill at z = SILL_BMT
        z_b = SILL_BMT
        # Frame (simple, no mullions)
        frame_thk = 0.04
        # Push outward into +0 (the foundation is solid; window sits flush)
        # We'll just add a glass plane and a thin frame outset
        # Frame as a thin ring
        add_box(f'EXT_Win_BmtS_{i+1}_Top',
                (x, -0.02, z_b + sh - 0.025),
                (sw, 0.04, 0.05), colls['openings'], mats['frame'])
        add_box(f'EXT_Win_BmtS_{i+1}_Bot',
                (x, -0.02, z_b + 0.025),
                (sw, 0.04, 0.05), colls['openings'], mats['frame'])
        add_box(f'EXT_Win_BmtS_{i+1}_L',
                (x - sw/2 + 0.025, -0.02, z_b + sh/2),
                (0.05, 0.04, sh), colls['openings'], mats['frame'])
        add_box(f'EXT_Win_BmtS_{i+1}_R',
                (x + sw/2 - 0.025, -0.02, z_b + sh/2),
                (0.05, 0.04, sh), colls['openings'], mats['frame'])
        # Glass
        add_box(f'EXT_Win_BmtS_{i+1}_Glass',
                (x, -0.015, z_b + sh/2),
                (sw - 0.1, 0.01, sh - 0.1), colls['openings'], mats['glass'])

# ============================================================================
# PHASE 8: DOORS
# ============================================================================

def build_doors(mats, colls):
    # Front door (red) — east wall, near south side
    dw, dh = DOOR_FRONT
    pos = (HOUSE_D + 0.04, 1.30, Z_GROUND_FL + dh / 2)
    add_box('EXT_Door_Front', pos, (0.05, dw, dh), colls['openings'], mats['door'])
    # Door trim (white) — thin band around the door on the wall surface
    trim_t = 0.025
    add_box('EXT_Door_Front_Trim_T',
            (HOUSE_D + 0.025, 1.30, Z_GROUND_FL + dh + trim_t/2),
            (0.05, dw + 0.14, trim_t * 2), colls['trim'], mats['trim'])
    add_box('EXT_Door_Front_Trim_L',
            (HOUSE_D + 0.025, 1.30 - dw/2 - trim_t, Z_GROUND_FL + dh / 2),
            (0.05, trim_t * 2, dh), colls['trim'], mats['trim'])
    add_box('EXT_Door_Front_Trim_R',
            (HOUSE_D + 0.025, 1.30 + dw/2 + trim_t, Z_GROUND_FL + dh / 2),
            (0.05, trim_t * 2, dh), colls['trim'], mats['trim'])

    # Back door — west wall
    dw, dh = DOOR_BACK
    # Wall walked BNW south, opening offset BUMP_D + HOUSE_W*0.55
    door_y = (HOUSE_W + BUMP_D) - (BUMP_D + HOUSE_W * 0.55) - dw/2 + dw/2  # simplify:
    door_y = HOUSE_W * 0.45  # near south part of west wall
    pos = (-0.04, door_y, Z_GROUND_FL + dh / 2)
    add_box('EXT_Door_Back', pos, (0.05, dw, dh), colls['openings'], mats['door'])

# ============================================================================
# PHASE 9: TRIM (corner boards, eave fascia, casings)
# ============================================================================

def build_trim(mats, colls):
    """Vertical corner boards, eave/rake fascia."""
    t = mats['trim']
    cb_w = 0.10   # corner board width (face)
    cb_t = 0.025  # protrusion

    # Corners of the house body in plan (with bump):
    # The corners where two perpendicular walls meet.
    house_corners = [
        # (x, y, outward_x, outward_y)
        (0.0,     0.0,                 -1, -1),  # SW
        (HOUSE_D, 0.0,                 +1, -1),  # SE
        (HOUSE_D, HOUSE_W,             +1, +1),  # NE main
        (BUMP_W,  HOUSE_W,             +1, +1),  # NE of bump-cut corner (inside)
        (BUMP_W,  HOUSE_W + BUMP_D,    +1, +1),  # NE of bump
        (0.0,     HOUSE_W + BUMP_D,    -1, +1),  # NW of bump
        (0.0,     HOUSE_W,             -1, +1),  # NW corner of main (where bump meets)
    ]
    # The "inside" corner (where the bump joins the main wall) won't get a corner board,
    # only the convex corners. Skip the 4th one (BUMP_W, HOUSE_W) and the 7th (0, HOUSE_W).
    convex_corners = [house_corners[i] for i in (0, 1, 2, 4, 5)]

    z_b = Z_FOUND_TOP
    z_t = Z_EAVE
    for i, (x, y, ox, oy) in enumerate(convex_corners):
        # One vertical board on each face of the corner
        # face perpendicular to X (north or south side)
        add_box(f'EXT_Trim_Corner_{i+1}_X',
                (x + ox * cb_t/2, y + oy * cb_w/2, (z_b + z_t)/2),
                (cb_t, cb_w, z_t - z_b), colls['trim'], t)
        add_box(f'EXT_Trim_Corner_{i+1}_Y',
                (x + ox * cb_w/2, y + oy * cb_t/2, (z_b + z_t)/2),
                (cb_w, cb_t, z_t - z_b), colls['trim'], t)

    # Eave fascia (south and north, at Z_EAVE roughly)
    fascia_h = 0.18
    fascia_t = 0.04
    eave_drop = EAVE_OVERHANG * ROOF_PITCH
    # South fascia: long board at y = -EAVE_OVERHANG, just below the roof edge
    add_box('EXT_Trim_Fascia_S',
            (HOUSE_D / 2, -EAVE_OVERHANG, Z_EAVE - eave_drop - fascia_h / 2 + 0.05),
            (HOUSE_D + 2 * RAKE_OVERHANG, fascia_t, fascia_h),
            colls['trim'], t)
    add_box('EXT_Trim_Fascia_N',
            (HOUSE_D / 2, HOUSE_W + EAVE_OVERHANG, Z_EAVE - eave_drop - fascia_h / 2 + 0.05),
            (HOUSE_D + 2 * RAKE_OVERHANG, fascia_t, fascia_h),
            colls['trim'], t)

# ============================================================================
# PHASE 10: FRONT PORCH
# ============================================================================

def build_front_porch(mats, colls):
    # Porch occupies: x in [HOUSE_D, HOUSE_D + PORCH_D],
    #                 y in [-PORCH_OVERHANG, HOUSE_W + PORCH_OVERHANG]
    px0 = HOUSE_D
    px1 = HOUSE_D + PORCH_D
    py0 = -PORCH_OVERHANG
    py1 = HOUSE_W + PORCH_OVERHANG

    # ---- Brick base (around the perimeter, with steps gap on the east face)
    # Step gap: a span on the east side, centred
    step_gap_y_c = HOUSE_W / 2
    gap_w = PORCH_STEPS_W
    gap_y0 = step_gap_y_c - gap_w / 2
    gap_y1 = step_gap_y_c + gap_w / 2
    brick_t = 0.10   # brick wall thickness

    # East face: split into two pieces around the step gap
    add_box('EXT_Porch_Brick_E_S',
            (px1 - brick_t/2, (py0 + gap_y0)/2, PORCH_BRICK_H/2),
            (brick_t, gap_y0 - py0, PORCH_BRICK_H),
            colls['porch'], mats['brick'])
    add_box('EXT_Porch_Brick_E_N',
            (px1 - brick_t/2, (py1 + gap_y1)/2, PORCH_BRICK_H/2),
            (brick_t, py1 - gap_y1, PORCH_BRICK_H),
            colls['porch'], mats['brick'])
    # South face
    add_box('EXT_Porch_Brick_S',
            ((px0 + px1)/2, py0 + brick_t/2, PORCH_BRICK_H/2),
            (PORCH_D, brick_t, PORCH_BRICK_H),
            colls['porch'], mats['brick'])
    # North face
    add_box('EXT_Porch_Brick_N',
            ((px0 + px1)/2, py1 - brick_t/2, PORCH_BRICK_H/2),
            (PORCH_D, brick_t, PORCH_BRICK_H),
            colls['porch'], mats['brick'])

    # ---- Porch deck (wood plank floor on top of brick base)
    deck_z = PORCH_FLOOR_TOP
    add_box('EXT_Porch_Deck',
            ((px0 + px1)/2, (py0 + py1)/2, deck_z + PORCH_DECK_THK/2),
            (PORCH_D, py1 - py0, PORCH_DECK_THK),
            colls['porch'], mats['deck'])

    # ---- Posts (4 corner posts at porch corners)
    post_z_top = PORCH_ROOF_AT_HOUSE_Z - 0.10   # just below porch ceiling
    post_h = post_z_top - (deck_z + PORCH_DECK_THK)
    post_centres_y = [py0 + PORCH_POST_SZ, py1 - PORCH_POST_SZ]
    # Only front corner posts (the back of porch connects to house wall)
    for i, y in enumerate(post_centres_y):
        add_box(f'EXT_Porch_Post_FE_{i+1}',
                (px1 - PORCH_POST_SZ/2, y, deck_z + PORCH_DECK_THK + post_h/2),
                (PORCH_POST_SZ, PORCH_POST_SZ, post_h),
                colls['porch'], mats['porch'])

    # ---- Railings (front sections on either side of step gap, plus side rails)
    rail_top_z = deck_z + PORCH_DECK_THK + PORCH_RAIL_H
    rail_bot_z = deck_z + PORCH_DECK_THK + PORCH_RAIL_BOT

    def add_railing(name, axis, start, end, axis_y_or_x_constant):
        """Add a railing along an axis.
        axis = 'y' (railing along y axis), 'x' (railing along x axis)
        start, end = positions along that axis
        axis_y_or_x_constant: the perpendicular coordinate
        """
        length = abs(end - start)
        cen = (start + end) / 2
        if axis == 'y':
            # Top rail
            add_box(name + '_TopRail',
                    (axis_y_or_x_constant, cen, rail_top_z),
                    (PORCH_TOPRAIL_THK, length, PORCH_TOPRAIL_THK),
                    colls['porch'], mats['porch'])
            add_box(name + '_BotRail',
                    (axis_y_or_x_constant, cen, rail_bot_z + PORCH_BOTRAIL_THK/2),
                    (PORCH_BOTRAIL_THK, length, PORCH_BOTRAIL_THK),
                    colls['porch'], mats['porch'])
            # Spindles
            n_spindles = max(1, int(length / PORCH_SPINDLE_SPACING))
            spacing = length / (n_spindles + 1)
            sp_h = rail_top_z - (rail_bot_z + PORCH_BOTRAIL_THK)
            for k in range(1, n_spindles + 1):
                y = min(start, end) + k * spacing
                add_box(f'{name}_Sp_{k}',
                        (axis_y_or_x_constant, y, rail_bot_z + PORCH_BOTRAIL_THK + sp_h/2),
                        (PORCH_SPINDLE_SZ, PORCH_SPINDLE_SZ, sp_h),
                        colls['porch'], mats['porch'])
        else:  # axis == 'x'
            add_box(name + '_TopRail',
                    (cen, axis_y_or_x_constant, rail_top_z),
                    (length, PORCH_TOPRAIL_THK, PORCH_TOPRAIL_THK),
                    colls['porch'], mats['porch'])
            add_box(name + '_BotRail',
                    (cen, axis_y_or_x_constant, rail_bot_z + PORCH_BOTRAIL_THK/2),
                    (length, PORCH_BOTRAIL_THK, PORCH_BOTRAIL_THK),
                    colls['porch'], mats['porch'])
            n_spindles = max(1, int(length / PORCH_SPINDLE_SPACING))
            spacing = length / (n_spindles + 1)
            sp_h = rail_top_z - (rail_bot_z + PORCH_BOTRAIL_THK)
            for k in range(1, n_spindles + 1):
                x = min(start, end) + k * spacing
                add_box(f'{name}_Sp_{k}',
                        (x, axis_y_or_x_constant, rail_bot_z + PORCH_BOTRAIL_THK + sp_h/2),
                        (PORCH_SPINDLE_SZ, PORCH_SPINDLE_SZ, sp_h),
                        colls['porch'], mats['porch'])

    # Front railing south of step
    add_railing('EXT_Porch_Rail_FrontS', 'y',
                py0 + PORCH_POST_SZ, gap_y0,
                px1 - PORCH_POST_SZ/2 - 0.02)
    # Front railing north of step
    add_railing('EXT_Porch_Rail_FrontN', 'y',
                gap_y1, py1 - PORCH_POST_SZ,
                px1 - PORCH_POST_SZ/2 - 0.02)
    # Side railing south
    add_railing('EXT_Porch_Rail_SideS', 'x',
                px0 + 0.05, px1 - PORCH_POST_SZ/2,
                py0 + PORCH_POST_SZ/2 + 0.02)
    # Side railing north
    add_railing('EXT_Porch_Rail_SideN', 'x',
                px0 + 0.05, px1 - PORCH_POST_SZ/2,
                py1 - PORCH_POST_SZ/2 - 0.02)

    # ---- Steps (3 risers, 28cm tread)
    for i in range(PORCH_STEP_COUNT):
        rise = PORCH_STEP_RISE
        step_z_top = deck_z - i * rise
        step_z_bot = step_z_top - rise
        step_x_front = px1 + (i + 1) * PORCH_STEP_TREAD
        step_x_back = px1
        # Each step is a slab from step_x_back to step_x_front, at z_bot to z_top
        cx = (step_x_back + step_x_front) / 2
        add_box(f'EXT_Porch_Step_{i+1}',
                (cx, step_gap_y_c, (step_z_bot + step_z_top) / 2),
                (step_x_front - step_x_back, PORCH_STEPS_W, rise),
                colls['porch'], mats['conc'])

    # ---- Porch roof (shed roof attached to house wall)
    # Attach point along east wall at PORCH_ROOF_AT_HOUSE_Z
    # Front drop: slope at PORCH_ROOF_PITCH
    pr_z_house = PORCH_ROOF_AT_HOUSE_Z
    pr_z_front = pr_z_house - PORCH_D * PORCH_ROOF_PITCH
    porch_roof_verts = [
        (px0 - 0.02, py0 - 0.10, pr_z_house),
        (px1 + 0.10, py0 - 0.10, pr_z_front),
        (px1 + 0.10, py1 + 0.10, pr_z_front),
        (px0 - 0.02, py1 + 0.10, pr_z_house),
    ]
    pr = add_plane('EXT_Porch_Roof', porch_roof_verts, colls['porch'], mats['roof'])
    mod = pr.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = PORCH_ROOF_THK
    mod.offset = 1

    # Porch roof fascia (white front edge)
    add_box('EXT_Porch_Roof_Fascia',
            ((px0 + px1)/2 + 0.05, (py0 + py1)/2, pr_z_front - 0.05),
            (PORCH_D + 0.12, py1 - py0 + 0.20, 0.10),
            colls['porch'], mats['porch'])

# ============================================================================
# PHASE 11: GROUND PLANE (simple lot)
# ============================================================================

def build_ground(mats, colls):
    # Simple grass plane sized to lot, with the house roughly centred N-S
    # and offset east by SETBACK_E_TO_PORCH.
    # House origin (0,0) is at the SW of main body. We'll move the ground plane
    # so the lot encompasses the house properly.
    lot_x0 = -(LOT_D - HOUSE_D - PORCH_D - SETBACK_E_TO_PORCH)
    lot_x1 = HOUSE_D + PORCH_D + SETBACK_E_TO_PORCH
    lot_y0 = -SETBACK_S
    lot_y1 = HOUSE_W + SETBACK_S + BUMP_D - SETBACK_S   # rough; just bigger than house
    lot_y1 = max(lot_y1, HOUSE_W + BUMP_D + SETBACK_S)
    verts = [
        (lot_x0, lot_y0, -0.001),
        (lot_x1, lot_y0, -0.001),
        (lot_x1, lot_y1, -0.001),
        (lot_x0, lot_y1, -0.001),
    ]
    add_plane('EXT_Ground_Lot', verts, colls['ground'], mats['grass'])

    # Walkway from front porch to lot edge (simple concrete strip)
    walk_w = 1.20
    walk_y0 = HOUSE_W/2 - walk_w/2
    walk_y1 = HOUSE_W/2 + walk_w/2
    walk_x0 = HOUSE_D + PORCH_D + PORCH_STEP_COUNT * PORCH_STEP_TREAD
    walk_x1 = lot_x1
    verts = [
        (walk_x0, walk_y0, 0.001),
        (walk_x1, walk_y0, 0.001),
        (walk_x1, walk_y1, 0.001),
        (walk_x0, walk_y1, 0.001),
    ]
    add_plane('EXT_Ground_Walkway', verts, colls['ground'], mats['conc'])

# ============================================================================
# PHASE 12: LIGHTING AND CAMERAS
# ============================================================================

def setup_lighting_and_cameras(colls):
    # Sun light from south-west, late afternoon
    sun_data = bpy.data.lights.new('Sun', 'SUN')
    sun_data.energy = 4.0
    sun_data.angle = math.radians(2.0)
    sun = bpy.data.objects.new('Sun', sun_data)
    sun.location = (10, -5, 15)
    sun.rotation_euler = (math.radians(60), math.radians(20), math.radians(-30))
    colls['lights'].objects.link(sun)

    def add_camera(name, location, look_at):
        cam_data = bpy.data.cameras.new(name)
        cam_data.lens = 35
        cam = bpy.data.objects.new(name, cam_data)
        cam.location = location
        # Aim camera at look_at
        direction = Vector(look_at) - Vector(location)
        # Camera looks down -Z by default; convert direction to rotation
        rot_quat = direction.to_track_quat('-Z', 'Y')
        cam.rotation_euler = rot_quat.to_euler()
        colls['lights'].objects.link(cam)
        return cam

    centre_house = (HOUSE_D / 2, HOUSE_W / 2, 3.0)

    add_camera('Cam_Front',  (HOUSE_D + 14, HOUSE_W / 2, 3.0), centre_house)
    add_camera('Cam_Back',   (-12, HOUSE_W / 2, 3.0),         centre_house)
    add_camera('Cam_3Q_SE',  (HOUSE_D + 11, -8, 4.5),         centre_house)
    add_camera('Cam_3Q_NE',  (HOUSE_D + 11, HOUSE_W + 8, 4.5),centre_house)

    bpy.context.scene.camera = bpy.data.objects['Cam_3Q_SE']

# ============================================================================
# MAIN
# ============================================================================

def main():
    print("=" * 60)
    print("Building 60 Blackthorn Ave - Stage 1: Exterior")
    print("=" * 60)

    setup_scene()
    colls = build_collection_tree()
    mats  = build_materials()

    build_foundation(mats, colls)
    build_walls(mats, colls)
    build_gables(mats, colls)
    build_roof(mats, colls)
    build_windows(mats, colls)
    build_doors(mats, colls)
    build_trim(mats, colls)
    build_front_porch(mats, colls)
    build_ground(mats, colls)
    setup_lighting_and_cameras(colls)

    # Save the project
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUTPUT_PATH)
    print(f"\nSaved: {OUTPUT_PATH}")
    print(f"Total objects: {len(bpy.data.objects)}")
    print(f"Total collections: {len(bpy.data.collections)}")
    print("Done.")


# Run on script execution
if __name__ == "__main__":
    main()
