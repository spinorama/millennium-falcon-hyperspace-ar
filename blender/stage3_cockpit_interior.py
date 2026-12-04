"""
Stage 3: Museum-Grade 1:1 Millennium Falcon Cockpit Interior (NO Characters!)
Builds ALL iconic cockpit interior elements in collection 'Falcon_Cockpit_Interior':
  1. Iconic Rear Bulkhead Console Wall (Blueprint Elevation DD, wrapping Port, Starboard & over-doorway arch)
  2. Four Sculpted Corellian Winged Bucket Seats (Pilot, Co-Pilot, Rear Port, Rear Starboard — NO Characters!)
  3. Center Pedestal Console & Iconic Hyperdrive Throttle Quadrant (Twin T-bar levers pushed full forward!)
  4. Wraparound Forward Instrument Dashboard, Glare Shield, Twin Fighter Yokes & Rudder Pedals
  5. Port & Starboard Wraparound Side Consoles & Ribbed Flex-Conduit Hoses
  6. Iconic Overhead Ceiling Switch Console Arch & Main Canopy Structural Arch Stiffeners / Grab Bars
  7. Modular Cockpit Floor Deck, Central Walkable Aisle Scuff Plates & Recessed Cable Trenches
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

PROJECT_DIR = r"C:\Users\paque\.gemini\antigravity\scratch\millennium-falcon-hyperspace-ar"
BLENDER_DIR = os.path.join(PROJECT_DIR, "blender")
BLEND_PATH  = os.path.join(BLENDER_DIR, "millennium_falcon_cockpit.blend")


# =============================================================================
# SHARED HELPERS & PROCEDURAL PRIMITIVES
# =============================================================================

def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col_name):
    col = get_or_create_collection(col_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def get_mat(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    raise KeyError(f"Material '{name}' missing! Run Stage 1 init_shared_materials() first.")


def create_mesh_obj(name, bm, col_name, mat, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_name)
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                obj.data.materials.append(m)
        else:
            obj.data.materials.append(mat)
    return obj


def add_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=0, xform=None):
    xa, xb = min(x0, x1), max(x0, x1)
    ya, yb = min(y0, y1), max(y0, y1)
    za, zb = min(z0, z1), max(z0, z1)
    pts = [
        Vector((xa, ya, za)), Vector((xb, ya, za)), Vector((xb, yb, za)), Vector((xa, yb, za)),
        Vector((xa, ya, zb)), Vector((xb, ya, zb)), Vector((xb, yb, zb)), Vector((xa, yb, zb)),
    ]
    if xform is not None:
        pts = [xform @ p for p in pts]
    v = [bm.verts.new(p) for p in pts]
    for fidx in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        f = bm.faces.new(tuple(v[i] for i in fidx))
        f.material_index = mat_idx


def add_bevel_box(bm, x0, x1, y0, y1, z0, z1, bev=0.012, mat_idx=0, xform=None):
    """Crisp chamfered box (beveled on top/bottom/front/back or prism) — great for cushions & console pods!"""
    xa, xb = min(x0, x1), max(x0, x1)
    ya, yb = min(y0, y1), max(y0, y1)
    za, zb = min(z0, z1), max(z0, z1)
    b = min(bev, (xb - xa) * 0.28, (yb - ya) * 0.28, (zb - za) * 0.28)
    # 3 z-slices: bottom inset, mid full, top inset
    slices = [
        (xa + b, xb - b, ya + b, yb - b, za),
        (xa,     xb,     ya,     yb,     za + b),
        (xa,     xb,     ya,     yb,     zb - b),
        (xa + b, xb - b, ya + b, yb - b, zb),
    ]
    rings = []
    for sx0, sx1, sy0, sy1, sz in slices:
        pts = [Vector((sx0, sy0, sz)), Vector((sx1, sy0, sz)), Vector((sx1, sy1, sz)), Vector((sx0, sy1, sz))]
        if xform is not None:
            pts = [xform @ p for p in pts]
        rings.append([bm.verts.new(p) for p in pts])
    for r in range(len(rings) - 1):
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((rings[r][k], rings[r][kn], rings[r+1][kn], rings[r+1][k])).material_index = mat_idx
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0])).material_index = mat_idx
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3])).material_index = mat_idx


def add_prism_8(bm, pts8, mat_idx=0, xform=None):
    """Creates a general 8-corner hexahedron: pts8[0..3]=bottom CCW, pts8[4..7]=top CCW."""
    pts = [Vector(p) for p in pts8]
    if xform is not None:
        pts = [xform @ p for p in pts]
    v = [bm.verts.new(p) for p in pts]
    for fidx in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        bm.faces.new(tuple(v[i] for i in fidx)).material_index = mat_idx


def add_cylinder(bm, p0, p1, r0, r1=None, sides=10, mat_idx=0, xform=None):
    if r1 is None:
        r1 = r0
    p0 = Vector(p0)
    p1 = Vector(p1)
    if xform is not None:
        p0 = xform @ p0
        p1 = xform @ p1
    axis = p1 - p0
    if axis.length < 1e-5:
        return
    axis.normalize()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    w = axis.cross(u).normalized()
    ring0, ring1 = [], []
    for k in range(sides):
        a = (k / sides) * math.tau
        d = u * math.cos(a) + w * math.sin(a)
        ring0.append(bm.verts.new(p0 + d * r0))
        ring1.append(bm.verts.new(p1 + d * r1))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((ring0[k], ring0[kn], ring1[kn], ring1[k])).material_index = mat_idx
    bm.faces.new(tuple(reversed(ring0))).material_index = mat_idx
    bm.faces.new(tuple(ring1)).material_index = mat_idx


def add_tube_polyline(bm, pts, radius, sides=8, mat_idx=0, xform=None):
    """Builds a smooth connected cylindrical pipe/hose along a 3D polyline."""
    wpts = [xform @ Vector(p) if xform is not None else Vector(p) for p in pts]
    for k in range(len(wpts) - 1):
        add_cylinder(bm, wpts[k], wpts[k+1], radius, radius, sides=sides, mat_idx=mat_idx)


def add_ribbed_hose(bm, pts, radius=0.024, rib_step=0.045, sides=8, mat_idx=0, xform=None):
    """Builds an authentic Star Wars corrugated/ribbed flex conduit hose along a polyline!"""
    wpts = [xform @ Vector(p) if xform is not None else Vector(p) for p in pts]
    for k in range(len(wpts) - 1):
        a, b = wpts[k], wpts[k+1]
        seg_len = (b - a).length
        if seg_len < 1e-4:
            continue
        add_cylinder(bm, a, b, radius * 0.86, radius * 0.86, sides=sides, mat_idx=mat_idx)
        n_ribs = max(1, int(seg_len / rib_step))
        d = (b - a).normalized()
        for r_i in range(n_ribs):
            t = (r_i + 0.5) / n_ribs
            c = a.lerp(b, t)
            add_cylinder(bm, c - d * 0.009, c + d * 0.009, radius * 1.12, radius * 1.12, sides=sides, mat_idx=mat_idx)


def add_oriented_panel_box(bm, origin, u_axis, v_axis, n_axis, u0, u1, v0, v1, d0, d1, mat_idx=0):
    """Adds a crisp box in an arbitrary local panel frame (origin + u*u_axis + v*v_axis + d*n_axis)."""
    def pt(u, v, d):
        return origin + u_axis * u + v_axis * v + n_axis * d
    pts8 = [
        pt(u0, v0, d0), pt(u1, v0, d0), pt(u1, v1, d0), pt(u0, v1, d0),
        pt(u0, v0, d1), pt(u1, v0, d1), pt(u1, v1, d1), pt(u0, v1, d1),
    ]
    add_prism_8(bm, pts8, mat_idx=mat_idx)


def add_button_grid(bm_leds, bm_dark, origin, u_axis, v_axis, n_axis,
                    u0, u1, v0, v1, rows, cols, pattern, d_base=0.006, d_pop=0.014):
    """
    Populates an authentic 1970s retro sci-fi annunciator pushbutton matrix inside [u0..u1] x [v0..v1]!
    pattern is a flat or nested list of LED material indices (0=Red, 1=Amber, 2=Cyan, 3=Green, 4=White, -1=dark unlit).
    """
    # Recessed dark button-tray bezel
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0 - 0.005, u1 + 0.005, v0 - 0.005, v1 + 0.005, 0.0, d_base)
    du = (u1 - u0) / cols
    dv = (v1 - v0) / rows
    gap_u = min(0.006, du * 0.16)
    gap_v = min(0.006, dv * 0.18)
    idx = 0
    for r in range(rows):
        rv0 = v1 - (r + 1) * dv + gap_v
        rv1 = v1 - r * dv - gap_v
        for c in range(cols):
            cu0 = u0 + c * du + gap_u
            cu1 = u0 + (c + 1) * du - gap_u
            m_i = pattern[idx % len(pattern)]
            idx += 1
            if m_i < 0:
                add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, cu0, cu1, rv0, rv1, d_base, d_pop - 0.002)
            else:
                add_oriented_panel_box(bm_leds, origin, u_axis, v_axis, n_axis, cu0, cu1, rv0, rv1, d_base, d_pop, mat_idx=m_i)


def add_toggle_row(bm_chrome, bm_dark, origin, u_axis, v_axis, n_axis, u0, u1, v_mid, count=6, d_base=0.005):
    """Adds a neat row of miniature machined chrome toggle switches on a dark mount bar!"""
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0 - 0.008, u1 + 0.008, v_mid - 0.010, v_mid + 0.010, 0.0, d_base)
    for k in range(count):
        t = (k + 0.5) / count
        uu = u0 + t * (u1 - u0)
        base = origin + u_axis * uu + v_axis * v_mid + n_axis * d_base
        # Alternate slightly up/down toggle tilt for realistic flight-ready feel!
        tilt = 0.007 if (k % 2 == 0) else -0.006
        tip = base + n_axis * 0.022 + v_axis * tilt
        add_cylinder(bm_chrome, base, tip, 0.0038, 0.0030, sides=6)


def add_hollow_bezel_ring(bm, center, u_axis, v_axis, n_axis, r_inner, r_outer, d0, d1, sides=14, mat_idx=0):
    """Builds a true HOLLOW circular bezel ring so glowing radar/meter faces inside are 100% unobstructed!"""
    r_in0, r_out0, r_in1, r_out1 = [], [], [], []
    for k in range(sides):
        a = (k / sides) * math.tau
        rad = u_axis * math.cos(a) + v_axis * math.sin(a)
        r_in0.append(bm.verts.new(center + rad * r_inner + n_axis * d0))
        r_out0.append(bm.verts.new(center + rad * r_outer + n_axis * d0))
        r_in1.append(bm.verts.new(center + rad * r_inner + n_axis * d1))
        r_out1.append(bm.verts.new(center + rad * r_outer + n_axis * d1))
    for k in range(sides):
        kn = (k + 1) % sides
        # Outer cylindrical wall
        bm.faces.new((r_out0[k], r_out0[kn], r_out1[kn], r_out1[k])).material_index = mat_idx
        # Inner cylindrical wall (facing center)
        bm.faces.new((r_in0[kn], r_in0[k], r_in1[k], r_in1[kn])).material_index = mat_idx
        # Front bezel lip
        bm.faces.new((r_in1[k], r_out1[k], r_out1[kn], r_in1[kn])).material_index = mat_idx
        # Back rim
        bm.faces.new((r_out0[k], r_in0[k], r_in0[kn], r_out0[kn])).material_index = mat_idx


def add_crt_display(bm_dark, bm_screens, origin, u_axis, v_axis, n_axis,
                    u0, u1, v0, v1, scr_mat_idx=0, hood_depth=0.032):
    """Adds a recessed hooded 1970s CRT diagnostic monitor proud of console faceplates (mat 0=Cyan, 1=Green)!"""
    t_b = 0.011
    d_base = 0.008  # sits cleanly atop console faceplate (d=0.009..0.010)!
    # Deep sculpted bezel hood around all 4 perimeter sides
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0, u1, v1 - t_b, v1, d_base, d_base + hood_depth)
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0, u1, v0, v0 + t_b, d_base, d_base + hood_depth * 0.65)
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0, u0 + t_b, v0, v1, d_base, d_base + hood_depth * 0.82)
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u1 - t_b, u1, v0, v1, d_base, d_base + hood_depth * 0.82)
    # Glowing recessed CRT phosphor screen — PROUD of faceplate so it NEVER gets buried!
    add_oriented_panel_box(bm_screens, origin, u_axis, v_axis, n_axis,
                           u0 + t_b, u1 - t_b, v0 + t_b, v1 - t_b, d_base + 0.003, d_base + 0.010, mat_idx=scr_mat_idx)
    # Crisp dark vector calibration grid bars right on top of the glowing CRT face!
    um = 0.5 * (u0 + u1)
    vm = 0.5 * (v0 + v1)
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0 + t_b, u1 - t_b, vm - 0.0020, vm + 0.0020, d_base + 0.010, d_base + 0.0125)
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, um - 0.0020, um + 0.0020, v0 + t_b, v1 - t_b, d_base + 0.010, d_base + 0.0125)


def add_circular_radar_scope(bm_dark, bm_chrome, bm_screens, center, u_axis, v_axis, n_axis,
                             radius=0.068, scr_mat_idx=1):
    """Adds an iconic circular hooded green/cyan Falcon cockpit radar/targeting scope with TRUE hollow bezel!"""
    # Thin dark rear backing disc flush on faceplate
    add_cylinder(bm_dark, center, center + n_axis * 0.006, radius + 0.012, radius + 0.012, sides=14)
    # Glowing circular phosphor screen proud in front of backing disc!
    add_cylinder(bm_screens, center + n_axis * 0.006, center + n_axis * 0.012, radius - 0.002, radius - 0.002, sides=14, mat_idx=scr_mat_idx)
    # TRUE HOLLOW sculpted dark hood ring + machined chrome outer rim ring!
    add_hollow_bezel_ring(bm_dark,   center, u_axis, v_axis, n_axis, radius - 0.004, radius + 0.012, 0.005, 0.026, sides=14)
    add_hollow_bezel_ring(bm_chrome, center, u_axis, v_axis, n_axis, radius - 0.001, radius + 0.006, 0.024, 0.030, sides=14)
    # Crisp dark crosshair reticle bars right across glowing radar face!
    add_oriented_panel_box(bm_dark, center, u_axis, v_axis, n_axis, -radius * 0.88, radius * 0.88, -0.0022, 0.0022, 0.012, 0.0145)
    add_oriented_panel_box(bm_dark, center, u_axis, v_axis, n_axis, -0.0022, 0.0022, -radius * 0.88, radius * 0.88, 0.012, 0.0145)
    # Small inner concentric range reticle ring
    add_hollow_bezel_ring(bm_dark, center, u_axis, v_axis, n_axis, radius * 0.42, radius * 0.47, 0.012, 0.0145, sides=12)


def add_bar_meter(bm_dark, bm_leds, origin, u_axis, v_axis, n_axis, u0, u1, v0, v1, level=4):
    """Adds a vertical 5-segment glowing LED power/shield bar-graph meter (green -> amber -> red)!"""
    add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0 - 0.004, u1 + 0.004, v0 - 0.004, v1 + 0.004, 0.0, 0.007)
    colors = [3, 3, 1, 1, 0]  # green, green, amber, amber, red
    dv = (v1 - v0) / 5.0
    for k in range(5):
        bv0 = v0 + k * dv + 0.003
        bv1 = v0 + (k + 1) * dv - 0.003
        if k < level:
            add_oriented_panel_box(bm_leds, origin, u_axis, v_axis, n_axis, u0, u1, bv0, bv1, 0.007, 0.013, mat_idx=colors[k])
        else:
            add_oriented_panel_box(bm_dark, origin, u_axis, v_axis, n_axis, u0, u1, bv0, bv1, 0.007, 0.011)


# =============================================================================
# COCKPIT PROFILE HELPERS (EXACT MATCH WITH STAGE 1 SHELL!)
# =============================================================================

REAR_WALL_PTS = [
    (1.02, 0.00), (1.24, 0.36), (1.40, 0.78), (1.42, 1.18),
    (1.32, 1.56), (1.08, 1.90), (0.74, 2.16), (0.36, 2.28),
]
DOOR_HALF_PTS = [
    (0.46, 0.00), (0.48, 0.34), (0.51, 0.74), (0.52, 1.14),
    (0.49, 1.48), (0.43, 1.76), (0.32, 1.98), (0.14, 2.02),
]


def interp_profile_x(pts, z):
    if z <= pts[0][1]:
        return pts[0][0]
    for k in range(len(pts) - 1):
        x0, z0 = pts[k]
        x1, z1 = pts[k+1]
        if z <= z1:
            t = (z - z0) / max(1e-5, z1 - z0)
            return x0 + t * (x1 - x0)
    return pts[-1][0]


def cockpit_wall_x(z):
    return interp_profile_x(REAR_WALL_PTS, z)


def door_half_x(z):
    return interp_profile_x(DOOR_HALF_PTS, z)


# =============================================================================
# 1. ICONIC REAR BULKHEAD CONSOLE WALL (ELEVATION DD, Y = 2.12..2.34)
# =============================================================================

def build_rear_bulkhead_wall(bms):
    """
    Dense multi-module 1970s retro sci-fi diagnostic bays wrapping Port, Starboard, and
    Over-Doorway arch at Y = 2.12..2.34, plus curved brushed-steel doorway grab handles,
    quilted upper bumper pads, lower kick vents, and curved cable looms!
    """
    bm_cbody  = bms["cbody"]
    bm_cpanel = bms["cpanel"]
    bm_dark   = bms["dark"]
    bm_steel  = bms["steel"]
    bm_chrome = bms["chrome"]
    bm_pads   = bms["pads"]
    bm_leds   = bms["leds"]
    bm_scr    = bms["screens"]

    # Cockpit-side heavy beveled steel doorway surround frame (Y = 2.11..2.185)
    door_full = list(DOOR_HALF_PTS) + [(-x, z) for (x, z) in reversed(DOOR_HALF_PTS)]
    n_d = len(door_full)
    vb_in, vb_out, vf_in, vf_out = [], [], [], []
    for (x, z) in door_full:
        vd = Vector((x, 0.0, z - 1.0)).normalized()
        ox = x + vd.x * 0.075
        oz = max(0.0, z + vd.z * 0.075)
        vb_in.append(bm_dark.verts.new(Vector((x, 2.115, z))))
        vb_out.append(bm_dark.verts.new(Vector((ox, 2.115, oz))))
        vf_in.append(bm_dark.verts.new(Vector((x, 2.185, z))))
        vf_out.append(bm_dark.verts.new(Vector((ox, 2.165, oz))))
    for i in range(n_d - 1):
        bm_dark.faces.new((vf_in[i], vf_in[i+1], vf_out[i+1], vf_out[i]))
        bm_dark.faces.new((vb_in[i], vb_in[i+1], vf_in[i+1], vf_in[i]))
        bm_dark.faces.new((vf_out[i], vf_out[i+1], vb_out[i+1], vb_out[i]))

    # Dual Curved Brushed-Steel Doorway Grab Handles (X = +/- 0.57, Y = 2.18..2.26, Z = 0.94..1.48)!
    for s in (-1.0, 1.0):
        hx = s * 0.575
        pts_h = [
            Vector((hx, 2.165, 0.96)),
            Vector((hx, 2.245, 1.01)),
            Vector((hx, 2.245, 1.43)),
            Vector((hx, 2.165, 1.48)),
        ]
        add_tube_polyline(bm_chrome, pts_h, 0.015, sides=8)
        for hz in (0.96, 1.48):
            add_cylinder(bm_dark, (hx, 2.150, hz), (hx, 2.182, hz), 0.026, sides=8)

    # Port (-1) and Starboard (+1) Multi-Module Console Walls!
    # Local face coordinate frame facing +Y into cockpit: u = (+X), v = (+Z), n = (+Y)
    u_ax = Vector((1, 0, 0))
    v_ax = Vector((0, 0, 1))
    n_ax = Vector((0, 1, 0))

    for s in (-1.0, 1.0):
        is_port = (s < 0)

        # A. Lower Kick Vent & Bolted Access Bay (Z = 0.02..0.46)
        x_in0 = s * 0.61
        x_out0 = s * (cockpit_wall_x(0.05) - 0.03)
        x_out1 = s * (cockpit_wall_x(0.46) - 0.03)
        xa_l, xb_l = min(x_in0, x_out0), max(x_in0, x_out0)
        add_box(bm_cbody, xa_l, xb_l, 2.12, 2.24, 0.02, 0.46)
        # Recessed louvered air intake grille
        gx0 = s * 0.65
        gx1 = s * 0.98
        g_lo, g_hi = min(gx0, gx1), max(gx0, gx1)
        add_box(bm_dark, g_lo, g_hi, 2.235, 2.255, 0.08, 0.40)
        for k in range(5):
            lz = 0.12 + k * 0.056
            add_box(bm_steel, g_lo + 0.015, g_hi - 0.015, 2.248, 2.266, lz, lz + 0.018)

        # B. Lower-Mid Sloped Diagnostic Console Shelf (Z = 0.46..0.86, projecting to Y = 2.34 at bottom -> 2.24 at top)
        x_in_b = s * 0.615
        x_out_b = s * (cockpit_wall_x(0.55) - 0.04)
        x_out_t = s * (cockpit_wall_x(0.86) - 0.04)
        p_in = x_in_b
        p_ob = x_out_b
        p_ot = x_out_t
        # Ensure proper X ordering for add_prism_8
        xl_b, xh_b = min(p_in, p_ob), max(p_in, p_ob)
        xl_t, xh_t = min(p_in, p_ot), max(p_in, p_ot)
        shelf_pts = [
            (xl_b, 2.12, 0.46), (xh_b, 2.12, 0.46), (xh_b, 2.34, 0.46), (xl_b, 2.34, 0.46),
            (xl_t, 2.12, 0.86), (xh_t, 2.12, 0.86), (xh_t, 2.24, 0.86), (xl_t, 2.24, 0.86),
        ]
        add_prism_8(bm_cbody, shelf_pts)

        # Sloped faceplate frame on front of lower desk shelf!
        # Slope vector from (y=2.34, z=0.46) to (y=2.24, z=0.86): dy=-0.10, dz=+0.40
        v_sl = Vector((0.0, -0.10, 0.40)).normalized()
        n_sl = Vector((0.0, 0.40, 0.10)).normalized()
        orig_sl = Vector((0.0, 2.34, 0.46))
        # Panel spans u in [min(x_in, x_out)+0.03 .. max-0.05]
        u_lo = min(s * 0.64, s * 1.18)
        u_hi = max(s * 0.64, s * 1.18)
        add_oriented_panel_box(bm_cpanel, orig_sl, u_ax, v_sl, n_sl, u_lo, u_hi, 0.04, 0.37, -0.002, 0.010)
        # Rows of glowing pushbuttons & circuit breaker toggles on sloped desk!
        u_mid = 0.5 * (u_lo + u_hi)
        pat_desk = [1, 1, 4, 2, 1, 0, 2, 2, 4, 1, 3, 3] if is_port else [2, 2, 1, 1, 4, 0, 3, 1, 2, 4, 1, 0]
        add_button_grid(bm_leds, bm_dark, orig_sl, u_ax, v_sl, n_sl, u_lo + 0.03, u_mid - 0.02, 0.16, 0.33, 2, 4, pat_desk, d_base=0.010, d_pop=0.020)
        add_button_grid(bm_leds, bm_dark, orig_sl, u_ax, v_sl, n_sl, u_mid + 0.02, u_hi - 0.03, 0.16, 0.33, 2, 4, pat_desk[4:] + pat_desk[:4], d_base=0.010, d_pop=0.020)
        add_toggle_row(bm_chrome, bm_dark, orig_sl, u_ax, v_sl, n_sl, u_lo + 0.04, u_hi - 0.04, 0.095, count=10, d_base=0.010)

        # C. Main Vertical Multi-Module Diagnostic Wall Bays (Z = 0.88..1.72, 2 tiers x 2 columns per side!)
        tiers = [
            (0.88, 1.28, 2.25),   # mid diagnostic tier
            (1.30, 1.69, 2.23),   # upper diagnostic tier
        ]
        for t_idx, (zb, zt, yf) in enumerate(tiers):
            z_m = 0.5 * (zb + zt)
            xin = s * (door_half_x(z_m) + 0.105)
            xout = s * (min(cockpit_wall_x(zb), cockpit_wall_x(zt)) - 0.045)
            x_l, x_h = min(xin, xout), max(xin, xout)
            add_box(bm_cbody, x_l, x_h, 2.12, yf, zb, zt)

            # Split cleanly into 2 crisp recessed console module bays (inner & outer)!
            xm = 0.5 * (x_l + x_h)
            bays = [(x_l + 0.02, xm - 0.015), (xm + 0.015, x_h - 0.02)]
            orig_w = Vector((0.0, yf, 0.0))
            for b_idx, (bu0, bu1) in enumerate(bays):
                add_oriented_panel_box(bm_cpanel, orig_w, u_ax, v_ax, n_ax, bu0, bu1, zb + 0.022, zt - 0.022, -0.002, 0.010)

                # Fill each bay with distinct iconic 1970s Falcon instrumentation!
                if t_idx == 0 and b_idx == (1 if is_port else 0):
                    # Inner-mid bay: Hooded Diagnostic CRT Display + 2x4 glowing button bar below!
                    scr_i = 1 if is_port else 0  # Port green scope, Starboard cyan scope
                    add_crt_display(bm_dark, bm_scr, orig_w, u_ax, v_ax, n_ax,
                                    bu0 + 0.022, bu1 - 0.022, zb + 0.155, zt - 0.042, scr_mat_idx=scr_i, hood_depth=0.028)
                    pat_b = [1, 4, 2, 0, 3, 1, 4, 2]
                    add_button_grid(bm_leds, bm_dark, orig_w, u_ax, v_ax, n_ax,
                                    bu0 + 0.022, bu1 - 0.022, zb + 0.040, zb + 0.130, 2, 4, pat_b, d_base=0.010, d_pop=0.021)
                elif t_idx == 0:
                    # Outer-mid bay: Dense 4x4 Backlit Annunciator Matrix + Bar-Graph Meter + Toggle Row!
                    pat_m = [1, 1, 4, 0, 2, 2, 4, 1, 3, 3, 1, -1, 4, 2, 1, 0]
                    add_button_grid(bm_leds, bm_dark, orig_w, u_ax, v_ax, n_ax,
                                    bu0 + 0.020, bu1 - 0.075, zb + 0.115, zt - 0.045, 4, 4, pat_m, d_base=0.010, d_pop=0.021)
                    add_bar_meter(bm_dark, bm_leds, orig_w, u_ax, v_ax, n_ax,
                                  bu1 - 0.058, bu1 - 0.022, zb + 0.115, zt - 0.045, level=4 if is_port else 5)
                    add_toggle_row(bm_chrome, bm_dark, orig_w, u_ax, v_ax, n_ax,
                                   bu0 + 0.028, bu1 - 0.028, zb + 0.068, count=6, d_base=0.010)
                elif t_idx == 1 and b_idx == (0 if is_port else 1):
                    # Outer-upper bay: Classic Falcon Horizontal Illuminated Strip Array + Circuit Breakers!
                    pat_u = [4, 4, 1, 1, 0, 2, 2, 4, 1, 3, 3, 1]
                    add_button_grid(bm_leds, bm_dark, orig_w, u_ax, v_ax, n_ax,
                                    bu0 + 0.020, bu1 - 0.020, zb + 0.155, zt - 0.045, 3, 4, pat_u, d_base=0.010, d_pop=0.021)
                    add_toggle_row(bm_chrome, bm_dark, orig_w, u_ax, v_ax, n_ax,
                                   bu0 + 0.028, bu1 - 0.028, zb + 0.105, count=7, d_base=0.010)
                    add_toggle_row(bm_chrome, bm_dark, orig_w, u_ax, v_ax, n_ax,
                                   bu0 + 0.028, bu1 - 0.028, zb + 0.055, count=7, d_base=0.010)
                else:
                    # Inner-upper bay: Recessed Analog Power Meters with TRUE hollow bezels + indicator needles!
                    for m_k, frac in enumerate((0.29, 0.71)):
                        mc = Vector((bu0 + frac * (bu1 - bu0), yf + 0.010, zt - 0.105))
                        add_cylinder(bm_leds, mc + n_ax * 0.002, mc + n_ax * 0.008, 0.036, sides=12, mat_idx=4 if m_k == 0 else 1)
                        add_hollow_bezel_ring(bm_dark,   mc, u_ax, v_ax, n_ax, 0.034, 0.047, 0.000, 0.019, sides=12)
                        add_hollow_bezel_ring(bm_chrome, mc, u_ax, v_ax, n_ax, 0.036, 0.042, 0.017, 0.023, sides=12)
                        # Crisp dark analog needle angled across dial face!
                        n_ang = math.radians(48.0 if m_k == 0 else 125.0)
                        p_n0 = mc + n_ax * 0.010 - (u_ax * math.cos(n_ang) + v_ax * math.sin(n_ang)) * 0.008
                        p_n1 = mc + n_ax * 0.010 + (u_ax * math.cos(n_ang) + v_ax * math.sin(n_ang)) * 0.028
                        add_cylinder(bm_dark, p_n0, p_n1, 0.0025, 0.0018, sides=6)
                    pat_s = [2, 1, 4, 0, 1, 3, 2, 4]
                    add_button_grid(bm_leds, bm_dark, orig_w, u_ax, v_ax, n_ax,
                                    bu0 + 0.022, bu1 - 0.022, zb + 0.045, zb + 0.170, 2, 4, pat_s, d_base=0.010, d_pop=0.021)

        # D. Upper Curved Quilted Bulkhead Bumper Cushions (Z = 1.72..2.02, flanking doorway arch!)
        xin_u0 = s * (door_half_x(1.74) + 0.09)
        xout_u0 = s * (cockpit_wall_x(1.74) - 0.06)
        xin_u1 = s * (door_half_x(1.98) + 0.10)
        xout_u1 = s * (cockpit_wall_x(2.00) - 0.06)
        # Two stacked contoured chamfered vinyl pads
        for zb_p, zt_p, xa_p, xb_p in [
            (1.72, 1.86, xin_u0, xout_u0),
            (1.88, 2.02, xin_u1, xout_u1),
        ]:
            add_bevel_box(bm_pads, min(xa_p, xb_p), max(xa_p, xb_p), 2.13, 2.21, zb_p, zt_p, bev=0.018)

        # E. Exposed Ribbed Cable Loom hugging tightly along the curved outer corner wall into side console!
        loom_pts = [
            (s * 1.15, 2.18, 1.66),
            (s * 1.29, 2.22, 1.48),
            (s * 1.37, 2.26, 1.26),
            (s * 1.38, 2.30, 1.00),
        ]
        add_ribbed_hose(bm_dark, loom_pts, radius=0.022, rib_step=0.044, sides=8)
        # Bolted steel conduit end flanges at top & bottom of cable loom!
        add_cylinder(bm_steel, (s * 1.13, 2.12, 1.66), (s * 1.17, 2.21, 1.66), 0.032, sides=8)
        add_cylinder(bm_steel, (s * 1.38, 2.30, 0.94), (s * 1.38, 2.30, 1.02), 0.032, sides=8)

    # F. Over-Doorway Curved Diagnostic Header Console Arch (X = -0.56..+0.56, Z = 2.02..2.25)!
    add_box(bm_cbody, -0.56, 0.56, 2.12, 2.24, 2.02, 2.24)
    add_box(bm_cpanel, -0.52, 0.52, 2.238, 2.250, 2.045, 2.215)
    orig_hdr = Vector((0.0, 2.250, 0.0))
    # Iconic 2x10 horizontal status annunciator strip right over the cockpit doorway!
    pat_hdr = [2, 2, 4, 1, 1, 0, 0, 1, 4, 2,  3, 3, 4, 1, 2, 2, 1, 4, 3, 0]
    add_button_grid(bm_leds, bm_dark, orig_hdr, u_ax, v_ax, n_ax, -0.48, 0.48, 2.085, 2.195, 2, 10, pat_hdr, d_base=0.008, d_pop=0.019)
    # Recessed lower vent strip above doorway lintel
    add_box(bm_dark, -0.42, 0.42, 2.245, 2.260, 2.048, 2.072)


# =============================================================================
# 2. FOUR ICONIC CORELLIAN WINGED BUCKET SEATS (NO CHARACTERS!)
# =============================================================================

def build_falcon_seat(bms, center_xy, inward_yaw_deg=0.0, is_front=True):
    """
    Sculpts an unmistakable, museum-grade Corellian Millennium Falcon winged bucket seat:
      - Heavy bolted octagonal pedestal base, cylindrical hydraulic column, chrome slide rails
      - Sculpted fiberglass/steel rear bucket shell with twin vertical structural ribs,
        shoulder harness pass-through slots, chrome headrest bracket & rear utility grab bar!
      - Plump horizontally-ribbed tan/cream vinyl seat pan & ergonomic reclined backrest bolsters
      - Swept forward torso side-wings & tall angled winged headrest with dark leather/vinyl trim!
      - Tubular chrome armrest chassis & chamfered dark padded armrests!
    inward_yaw_deg: positive turns seat +Y toward +X (Port seat facing right toward aisle),
                    negative turns seat +Y toward -X (Starboard seat facing left toward aisle).
    """
    bm_shell  = bms["seat_shell"]
    bm_cush   = bms["seat_cush"]
    bm_trim   = bms["seat_trim"]
    bm_dark   = bms["dark"]
    bm_chrome = bms["chrome"]

    # Local seat coordinates: +y = forward (facing canopy), +x = right, +z = up from floor (0.0)
    # Construct transform where local +y points along (sin(ang), cos(ang), 0)
    ang = math.radians(inward_yaw_deg)
    c, s = math.cos(ang), math.sin(ang)
    rot_m = Matrix((
        (c,  s, 0.0, center_xy[0]),
        (-s, c, 0.0, center_xy[1]),
        (0.0, 0.0, 1.0, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))

    sw = 1.00 if is_front else 0.88   # width scale
    sh = 1.00 if is_front else 0.90   # height scale
    sd = 1.00 if is_front else 0.90   # depth scale

    # --- A. Heavy Floor-Bolted Swivel Pedestal Base & Slide Rails ---
    # Heavy grounded octagonal floor plate + tapered industrial pedestal shroud (Z = 0.00..0.32)!
    r_base = 0.175 * sw
    add_cylinder(bm_dark, (0, 0, 0.000), (0, 0, 0.028), r_base, r_base * 0.94, sides=8, xform=rot_m)
    # 6 chrome anchor bolts around flange
    for k in range(6):
        ba = (k / 6.0) * math.tau + 0.25
        bx, by = (r_base * 0.80) * math.cos(ba), (r_base * 0.80) * math.sin(ba)
        add_cylinder(bm_chrome, (bx, by, 0.026), (bx, by, 0.038), 0.009, sides=6, xform=rot_m)
    # Tapered lower armored shroud + ribbed hydraulic rubber boot + chrome hydraulic piston!
    add_cylinder(bm_dark,   (0, -0.02, 0.026), (0, -0.02, 0.125 * sh), 0.132 * sw, 0.095 * sw, sides=10, xform=rot_m)
    for rb in range(3):
        rz = (0.125 + rb * 0.032) * sh
        add_cylinder(bm_trim, (0, -0.02, rz), (0, -0.02, rz + 0.022 * sh), 0.082 * sw, 0.072 * sw, sides=10, xform=rot_m)
    add_cylinder(bm_chrome, (0, -0.02, 0.210 * sh), (0, -0.02, 0.275 * sh), 0.064 * sw, 0.064 * sw, sides=10, xform=rot_m)
    add_cylinder(bm_dark,   (0, -0.02, 0.260 * sh), (0, -0.02, 0.318 * sh), 0.098 * sw, 0.098 * sw, sides=10, xform=rot_m)
    # Under-seat steel cradle box + twin chrome longitudinal slide rails
    z_cradle = 0.315 * sh
    add_box(bm_dark, -0.17 * sw, 0.17 * sw, -0.19 * sd, 0.17 * sd, z_cradle, z_cradle + 0.055, xform=rot_m)
    for rx in (-0.145 * sw, 0.145 * sw):
        add_cylinder(bm_chrome, (rx, -0.21 * sd, z_cradle + 0.025), (rx, 0.20 * sd, z_cradle + 0.025), 0.011, sides=8, xform=rot_m)
    # Side recline lever knob
    add_cylinder(bm_chrome, (0.17 * sw, 0.04, z_cradle + 0.03), (0.24 * sw, 0.06, z_cradle + 0.03), 0.007, sides=6, xform=rot_m)
    add_cylinder(bm_dark,   (0.23 * sw, 0.058, z_cradle + 0.03), (0.26 * sw, 0.065, z_cradle + 0.03), 0.016, sides=8, xform=rot_m)

    # --- B. Iconic Molded Rear Bucket Seat Shell (MF_Seat_Shell) ---
    # Seat pan under-bucket (Z = z_pan .. z_pan + 0.06)
    z_pan = z_cradle + 0.055  # ~0.37 m front, ~0.33 m rear
    pan_pts = [
        (-0.21 * sw, -0.21 * sd, z_pan),       (0.21 * sw, -0.21 * sd, z_pan),
        (0.22 * sw,   0.22 * sd, z_pan + 0.02), (-0.22 * sw, 0.22 * sd, z_pan + 0.02),
        (-0.245 * sw, -0.22 * sd, z_pan + 0.065), (0.245 * sw, -0.22 * sd, z_pan + 0.065),
        (0.245 * sw,   0.23 * sd, z_pan + 0.085), (-0.245 * sw, 0.23 * sd, z_pan + 0.085),
    ]
    add_prism_8(bm_shell, pan_pts, xform=rot_m)

    # Reclined faceted sculpted backrest shell!
    # Spine curve in (y, z) + half-width hw(z) giving unmistakable Falcon tapered-shoulder silhouette!
    # Stations from seat pan rear -> lumbar -> mid-back -> shoulders -> neck taper -> winged headrest crown!
    shell_stations = [
        # (y_back, z,      half_w_back, half_w_wing, wing_fwd_dy)
        (-0.225 * sd, z_pan + 0.05,  0.235 * sw, 0.255 * sw, 0.14 * sd),
        (-0.275 * sd, z_pan + 0.26 * sh, 0.230 * sw, 0.268 * sw, 0.16 * sd),
        (-0.320 * sd, z_pan + 0.49 * sh, 0.218 * sw, 0.262 * sw, 0.15 * sd),
        (-0.345 * sd, z_pan + 0.67 * sh, 0.185 * sw, 0.220 * sw, 0.12 * sd),  # shoulder taper
        (-0.335 * sd, z_pan + 0.78 * sh, 0.150 * sw, 0.195 * sw, 0.14 * sd),  # headrest lower wings
        (-0.315 * sd, z_pan + 0.93 * sh, 0.135 * sw, 0.175 * sw, 0.13 * sd),  # headrest top crown!
    ]
    shell_thick = 0.036

    # Loft sculpted 6-point C-channel cross-section up through shell_stations!
    # Cross-section at each station: outer-left wing -> outer-left rear -> outer-right rear -> outer-right wing
    # plus inner offset creating thick sculpted molded fiberglass shell!
    rings_out, rings_in = [], []
    for (yb, zs, hwb, hww, wdy) in shell_stations:
        pts_o = [
            Vector((-hww, yb + wdy, zs)),
            Vector((-hwb, yb,       zs)),
            Vector((+hwb, yb,       zs)),
            Vector((+hww, yb + wdy, zs)),
        ]
        pts_i = [
            Vector((-(hww - shell_thick), yb + wdy - 0.010, zs)),
            Vector((-(hwb - shell_thick), yb + shell_thick, zs)),
            Vector((+(hwb - shell_thick), yb + shell_thick, zs)),
            Vector((+(hww - shell_thick), yb + wdy - 0.010, zs)),
        ]
        rings_out.append([bm_shell.verts.new(rot_m @ p) for p in pts_o])
        rings_in.append([bm_shell.verts.new(rot_m @ p) for p in pts_i])

    for r in range(len(shell_stations) - 1):
        for k in range(3):
            # Outer back & side shell faces
            bm_shell.faces.new((rings_out[r][k], rings_out[r][k+1], rings_out[r+1][k+1], rings_out[r+1][k]))
            # Inner shell cavity faces
            bm_shell.faces.new((rings_in[r][k+1], rings_in[r][k], rings_in[r+1][k], rings_in[r+1][k+1]))
        # Left & right swept wing front thickness rims
        bm_shell.faces.new((rings_in[r][0], rings_out[r][0], rings_out[r+1][0], rings_in[r+1][0]))
        bm_shell.faces.new((rings_out[r][3], rings_in[r][3], rings_in[r+1][3], rings_out[r+1][3]))
    # Cap top crown & bottom rim of shell
    for k in range(3):
        bm_shell.faces.new((rings_out[-1][k], rings_out[-1][k+1], rings_in[-1][k+1], rings_in[-1][k]))
        bm_shell.faces.new((rings_in[0][k], rings_in[0][k+1], rings_out[0][k+1], rings_out[0][k]))

    # --- Signature Rear Shell Details (Prominently visible right through the doorway!) ---
    # 1. Twin vertical molded stiffening spine ribs running down the back of the shell!
    for rx in (-0.075 * sw, +0.075 * sw):
        for r in range(len(shell_stations) - 2):
            yb0, z0 = shell_stations[r][0], shell_stations[r][1]
            yb1, z1 = shell_stations[r+1][0], shell_stations[r+1][1]
            rib_pts = [
                (rx - 0.018, yb0 - 0.024, z0), (rx + 0.018, yb0 - 0.024, z0),
                (rx + 0.024, yb0 + 0.004, z0), (rx - 0.024, yb0 + 0.004, z0),
                (rx - 0.016, yb1 - 0.022, z1), (rx + 0.016, yb1 - 0.022, z1),
                (rx + 0.022, yb1 + 0.004, z1), (rx - 0.022, yb1 + 0.004, z1),
            ]
            add_prism_8(bm_shell, rib_pts, xform=rot_m)
    # Recessed dark spine plate between the twin rear ribs!
    yb_lo, z_lo = shell_stations[0][0], shell_stations[0][1] + 0.06
    yb_hi, z_hi = shell_stations[3][0], shell_stations[3][1] - 0.04
    spine_pts = [
        (-0.052 * sw, yb_lo - 0.012, z_lo), (0.052 * sw, yb_lo - 0.012, z_lo),
        (0.052 * sw,  yb_lo + 0.005, z_lo), (-0.052 * sw, yb_lo + 0.005, z_lo),
        (-0.046 * sw, yb_hi - 0.012, z_hi), (0.046 * sw, yb_hi - 0.012, z_hi),
        (0.046 * sw,  yb_hi + 0.005, z_hi), (-0.046 * sw, yb_hi + 0.005, z_hi),
    ]
    add_prism_8(bm_dark, spine_pts, xform=rot_m)

    # 2. Twin shoulder harness pass-through slot bezels (visible from BOTH front & rear!)
    z_slot = z_pan + 0.63 * sh
    y_slot = -0.342 * sd
    for sx in (-0.072 * sw, +0.072 * sw):
        add_box(bm_dark, sx - 0.036, sx + 0.036, y_slot - 0.014, y_slot + 0.045, z_slot - 0.020, z_slot + 0.020, xform=rot_m)
        add_box(bm_chrome, sx - 0.026, sx + 0.026, y_slot - 0.018, y_slot - 0.010, z_slot - 0.010, z_slot + 0.010, xform=rot_m)

    # 3. Chrome headrest bracket & rear horizontal grab bar across upper back!
    z_bar = z_pan + 0.72 * sh
    y_bar = -0.352 * sd
    add_tube_polyline(bm_chrome, [
        (-0.12 * sw, y_bar + 0.02, z_bar),
        (-0.12 * sw, y_bar - 0.035, z_bar),
        (+0.12 * sw, y_bar - 0.035, z_bar),
        (+0.12 * sw, y_bar + 0.02, z_bar),
    ], 0.009, sides=6, xform=rot_m)

    # --- C. Plump Horizontally-Ribbed Tan/Cream Vinyl Cushions (MF_Seat_Cushion) ---
    # 1. Seat Pan: 4 horizontal quilted bolsters + sculpted front thigh roll!
    pan_y0 = -0.18 * sd
    pan_y1 = +0.23 * sd
    n_pan = 4
    dy_p = (pan_y1 - pan_y0) / n_pan
    for k in range(n_pan):
        by0 = pan_y0 + k * dy_p + 0.005
        by1 = pan_y0 + (k + 1) * dy_p - 0.005
        # Slight upward thigh tilt toward front edge!
        zt_off = k * 0.008
        add_bevel_box(bm_cush, -0.195 * sw, 0.195 * sw, by0, by1,
                      z_pan + 0.055 + zt_off, z_pan + 0.122 + zt_off, bev=0.018, xform=rot_m)
    # Recessed dark crease backing under bolsters
    add_box(bm_trim, -0.205 * sw, 0.205 * sw, pan_y0, pan_y1, z_pan + 0.048, z_pan + 0.068, xform=rot_m)

    # 2. Backrest: 5 stacked plump horizontally-ribbed bolsters following the reclined shell!
    # Interpolate backrest line from station 0 (z_pan+0.09) to station 3 (z_pan+0.64)
    n_back = 5
    for k in range(n_back):
        t0 = k / n_back
        t1 = (k + 1) / n_back
        tm = 0.5 * (t0 + t1)
        # Recline interpolation
        z0_b = z_pan + (0.095 + t0 * 0.56) * sh
        z1_b = z_pan + (0.095 + t1 * 0.56) * sh
        ym_b = (-0.195 - tm * 0.115) * sd
        hw_b = (0.192 - max(0.0, tm - 0.55) * 0.075) * sw
        add_bevel_box(bm_cush, -hw_b, +hw_b, ym_b, ym_b + 0.078 * sd, z0_b + 0.004, z1_b - 0.004, bev=0.018, xform=rot_m)

    # 3. Winged Headrest Cushion (2 plush ribbed bolsters + angled dark side cheek pads!)
    z_hr0 = z_pan + 0.72 * sh
    z_hr1 = z_pan + 0.92 * sh
    add_bevel_box(bm_cush, -0.118 * sw, 0.118 * sw, -0.305 * sd, -0.220 * sd, z_hr0, z_hr0 + 0.095 * sh, bev=0.018, xform=rot_m)
    add_bevel_box(bm_cush, -0.112 * sw, 0.112 * sw, -0.295 * sd, -0.210 * sd, z_hr0 + 0.098 * sh, z_hr1, bev=0.018, xform=rot_m)

    # 4. Swept Forward Padded Dark-Trim Side Bolster Wings (tucked strictly INSIDE sculpted outer bucket shell!)
    for side in (-1.0, 1.0):
        # Lower/torso side wing bolster pad (inside inner shell wall — zero poke-through on rear!)
        wx_in = side * 0.178 * sw
        wx_out = side * 0.218 * sw
        add_bevel_box(bm_trim, min(wx_in, wx_out), max(wx_in, wx_out), -0.215 * sd, -0.115 * sd,
                      z_pan + 0.12 * sh, z_pan + 0.56 * sh, bev=0.014, xform=rot_m)
        # Upper angled winged headrest cheek pads (tucked cleanly inside headrest shell wings!)
        hx_in = side * 0.104 * sw
        hx_out = side * 0.138 * sw
        add_bevel_box(bm_trim, min(hx_in, hx_out), max(hx_in, hx_out), -0.262 * sd, -0.188 * sd,
                      z_hr0 + 0.012, z_hr1 - 0.012, bev=0.012, xform=rot_m)

    # --- D. Tubular Chrome Side Chassis & Padded Dark-Vinyl Armrests ---
    z_arm = z_pan + 0.24 * sh  # ~0.61 m front, ~0.55 m rear
    for side in (-1.0, 1.0):
        ax = side * 0.252 * sw
        # Tubular chrome armrest support frame sweeping from under-seat cradle up to armrest
        arm_frame = [
            (side * 0.16 * sw, -0.14 * sd, z_cradle + 0.03),
            (ax,               -0.14 * sd, z_cradle + 0.06),
            (ax,               -0.14 * sd, z_arm),
            (ax,               +0.13 * sd, z_arm),
            (ax,               +0.13 * sd, z_pan + 0.06),
            (side * 0.17 * sw, +0.13 * sd, z_cradle + 0.03),
        ]
        add_tube_polyline(bm_chrome, arm_frame, 0.011, sides=8, xform=rot_m)
        # Sculpted chamfered dark-leather padded armrest top!
        add_bevel_box(bm_trim, ax - 0.030 * sw, ax + 0.030 * sw, -0.16 * sd, 0.17 * sd,
                      z_arm, z_arm + 0.048, bev=0.012, xform=rot_m)


# =============================================================================
# 3. CENTER PEDESTAL CONSOLE & ICONIC HYPERDRIVE THROTTLE QUADRANT
# =============================================================================

def build_center_pedestal_and_hyperdrive(bms):
    """
    Sloped multi-tier center console bridge between Pilot & Co-Pilot (X = -0.18..+0.18, Y = 3.72..4.98),
    featuring the ICONIC HYPERDRIVE THROTTLE QUADRANT with twin T-bar levers pushed ALL THE WAY FORWARD!
    """
    bm_cbody  = bms["cbody"]
    bm_cpanel = bms["cpanel"]
    bm_dark   = bms["dark"]
    bm_chrome = bms["chrome"]
    bm_leds   = bms["leds"]
    bm_scr    = bms["screens"]
    bm_haz    = bms["hazard"]

    # Pedestal base chassis (3 connected sloped tiers seated solidly at Z = 0.00!)
    # Tier 1: Aft auxiliary console (Y = 3.72..4.08, Z = 0.00..0.58 -> 0.64)
    add_prism_8(bm_cbody, [
        (-0.18, 3.72, 0.00), (0.18, 3.72, 0.00), (0.18, 4.08, 0.00), (-0.18, 4.08, 0.00),
        (-0.17, 3.74, 0.56), (0.17, 3.74, 0.56), (0.17, 4.08, 0.64), (-0.17, 4.08, 0.64),
    ])
    # Aft vertical cooling vent louver bay facing the rear aisle (Y = 3.72)!
    add_box(bm_dark, -0.13, 0.13, 3.712, 3.735, 0.10, 0.46)
    for k in range(5):
        lz = 0.14 + k * 0.062
        add_box(bm_cpanel, -0.115, 0.115, 3.705, 3.724, lz, lz + 0.020)

    # Tier 2: Mid Hyperdrive Throttle Bridge (Y = 4.08..4.58, Z = 0.00..0.64 -> 0.72)
    add_prism_8(bm_cbody, [
        (-0.18, 4.08, 0.00), (0.18, 4.08, 0.00), (0.18, 4.58, 0.00), (-0.18, 4.58, 0.00),
        (-0.17, 4.08, 0.64), (0.17, 4.08, 0.64), (0.17, 4.58, 0.71), (-0.17, 4.58, 0.71),
    ])

    # Tier 3: Forward Sloped Navicomputer Bridge rising into Forward Dashboard (Y = 4.58..4.98, Z = 0.00..0.71 -> 0.89)
    add_prism_8(bm_cbody, [
        (-0.18, 4.58, 0.00), (0.18, 4.58, 0.00), (0.18, 5.04, 0.00), (-0.18, 5.04, 0.00),
        (-0.17, 4.58, 0.71), (0.17, 4.58, 0.71), (0.18, 4.98, 0.89), (-0.18, 4.98, 0.89),
    ])

    u_ax = Vector((1, 0, 0))

    # --- Tier 1 Top Faceplate (Comms & Power Trim, Y = 3.76..4.06) ---
    v_t1 = Vector((0.0, 0.34, 0.08)).normalized()
    n_t1 = Vector((0.0, -0.08, 0.34)).normalized()
    o_t1 = Vector((0.0, 3.74, 0.56))
    add_oriented_panel_box(bm_cpanel, o_t1, u_ax, v_t1, n_t1, -0.145, 0.145, 0.02, 0.32, 0.0, 0.010)
    add_button_grid(bm_leds, bm_dark, o_t1, u_ax, v_t1, n_t1, -0.125, 0.125, 0.16, 0.29, 2, 5,
                    [2, 1, 4, 1, 0,  3, 2, 4, 1, 2], d_base=0.010, d_pop=0.019)
    # Twin rotary comms knobs aft of buttons
    for kx in (-0.075, 0.075):
        kc = o_t1 + u_ax * kx + v_t1 * 0.085 + n_t1 * 0.010
        add_cylinder(bm_dark,   kc, kc + n_t1 * 0.024, 0.024, 0.020, sides=10)
        add_cylinder(bm_chrome, kc + n_t1 * 0.022, kc + n_t1 * 0.028, 0.016, sides=10)

    # --- Tier 2: THE ICONIC HYPERDRIVE THROTTLE QUADRANT (Y = 4.08..4.58)! ---
    v_t2 = Vector((0.0, 0.50, 0.07)).normalized()
    n_t2 = Vector((0.0, -0.07, 0.50)).normalized()
    o_t2 = Vector((0.0, 4.08, 0.64))
    # Brushed steel throttle quadrant deck plate
    add_oriented_panel_box(bm_cpanel, o_t2, u_ax, v_t2, n_t2, -0.150, 0.150, 0.02, 0.48, 0.0, 0.012)
    # Recessed metallic slotted throttle housing box raised cleanly on center bridge
    add_oriented_panel_box(bm_chrome, o_t2, u_ax, v_t2, n_t2, -0.132, 0.132, 0.13, 0.45, 0.010, 0.024)
    # Yellow/amber hyperdrive engagement limit strip at the VERY TOP of the throttle slots!
    add_oriented_panel_box(bm_haz, o_t2, u_ax, v_t2, n_t2, -0.128, -0.002, 0.415, 0.445, 0.022, 0.027)
    # 4 precision dark slotted throttle tracks (left pair = Hyperdrive, right pair = Sublight!)
    slot_xs = [-0.098, -0.036, 0.036, 0.098]
    for sx in slot_xs:
        add_oriented_panel_box(bm_dark, o_t2, u_ax, v_t2, n_t2, sx - 0.009, sx + 0.009, 0.155, 0.425, 0.018, 0.027)

    # TWIN MAIN HYPERDRIVE LEVERS — PUSHED ALL THE WAY FORWARD (ENGAGED IN LIGHTSPEED!)
    p_hd_l0 = o_t2 + u_ax * (-0.098) + v_t2 * 0.378 + n_t2 * 0.020
    p_hd_r0 = o_t2 + u_ax * (-0.036) + v_t2 * 0.378 + n_t2 * 0.020
    # Levers angle dramatically forward (+28 deg toward canopy!)
    lever_dir = (n_t2 * 0.88 + v_t2 * 0.48).normalized()
    p_hd_l1 = p_hd_l0 + lever_dir * 0.172
    p_hd_r1 = p_hd_r0 + lever_dir * 0.172
    add_cylinder(bm_chrome, p_hd_l0, p_hd_l1, 0.010, 0.009, sides=8)
    add_cylinder(bm_chrome, p_hd_r0, p_hd_r1, 0.010, 0.009, sides=8)
    # Iconic thick knurled black/chrome horizontal T-bar Hyperdrive Handle bridging BOTH stalks!
    tbar_c0 = p_hd_l1 - u_ax * 0.032
    tbar_c1 = p_hd_r1 + u_ax * 0.032
    add_cylinder(bm_dark,   tbar_c0, tbar_c1, 0.022, 0.022, sides=10)
    add_cylinder(bm_chrome, tbar_c0 - u_ax * 0.014, tbar_c0, 0.023, 0.023, sides=10)
    add_cylinder(bm_chrome, tbar_c1, tbar_c1 + u_ax * 0.014, 0.023, 0.023, sides=10)
    # Glowing cyan hyperdrive-engaged indicator strip embedded in T-bar top!
    add_box(bm_leds, tbar_c0.x + 0.012, tbar_c1.x - 0.012, tbar_c0.y - 0.006, tbar_c0.y + 0.006,
            tbar_c0.z + 0.016, tbar_c0.z + 0.025, mat_idx=2)

    # TWIN ADJACENT SUBLIGHT / THRUSTER LEVERS (pushed ~75% forward, distinct ribbed cylindrical knobs!)
    sub_dir = (n_t2 * 0.94 + v_t2 * 0.34).normalized()
    for idx_s, (sx, dist_v, led_m) in enumerate([(0.036, 0.335, 1), (0.098, 0.305, 0)]):
        ps0 = o_t2 + u_ax * sx + v_t2 * dist_v + n_t2 * 0.020
        ps1 = ps0 + sub_dir * 0.125
        add_cylinder(bm_chrome, ps0, ps1, 0.0075, 0.007, sides=8)
        # Cylindrical grip knob with glowing amber/red tip ring!
        add_cylinder(bm_dark, ps1 - u_ax * 0.018, ps1 + u_ax * 0.018, 0.014, 0.014, sides=8)
        add_cylinder(bm_leds, ps1 - u_ax * 0.006, ps1 + u_ax * 0.006, 0.0155, 0.0155, sides=8, mat_idx=led_m)

    # Silver Flip-Guard Toggle Row right aft of throttle quadrant!
    add_toggle_row(bm_chrome, bm_dark, o_t2, u_ax, v_t2, n_t2, -0.120, 0.120, 0.072, count=6, d_base=0.012)
    # Raised chrome safety guard rails flanking the toggle bank!
    for gx in (-0.128, -0.042, 0.042, 0.128):
        p_g0 = o_t2 + u_ax * gx + v_t2 * 0.052 + n_t2 * 0.012
        p_g1 = o_t2 + u_ax * gx + v_t2 * 0.095 + n_t2 * 0.012
        add_tube_polyline(bm_chrome, [p_g0, p_g0 + n_t2 * 0.024, p_g1 + n_t2 * 0.024, p_g1], 0.004, sides=6)

    # --- Tier 3: Angled Navicomputer Vector Display Bridge (Y = 4.58..4.98) ---
    v_t3 = Vector((0.0, 0.40, 0.18)).normalized()
    n_t3 = Vector((0.0, -0.18, 0.40)).normalized()
    o_t3 = Vector((0.0, 4.58, 0.71))
    add_oriented_panel_box(bm_cpanel, o_t3, u_ax, v_t3, n_t3, -0.150, 0.150, 0.02, 0.41, 0.0, 0.010)
    # Hooded Cyan Navicomputer CRT Display
    add_crt_display(bm_dark, bm_scr, o_t3, u_ax, v_t3, n_t3, -0.125, 0.125, 0.175, 0.375, scr_mat_idx=0, hood_depth=0.024)
    # 2x4 Illuminated Astrogation Entry Keypad right below screen
    add_button_grid(bm_leds, bm_dark, o_t3, u_ax, v_t3, n_t3, -0.120, 0.120, 0.045, 0.148, 2, 4,
                    [2, 4, 1, 0,  1, 2, 4, 3], d_base=0.010, d_pop=0.020)


# =============================================================================
# 4. WRAPAROUND FORWARD DASHBOARD, GLARE SHIELD, TWIN YOKES & RUDDER PEDALS
# =============================================================================

def build_forward_dashboard_and_yokes(bms):
    """
    Sculpted faceted wraparound glare-shield cowling hugging the conical canopy lower sill
    and circular nose ring seamlessly (ZERO gaps, ZERO spoke clipping!), loaded with dual green/cyan
    radar & nav scopes, bar-graph meters, glowing button arrays, Twin Corellian Fighter Yokes,
    and Foot Rudder Pedals!
    """
    bm_cbody  = bms["cbody"]
    bm_cpanel = bms["cpanel"]
    bm_dark   = bms["dark"]
    bm_chrome = bms["chrome"]
    bm_trim   = bms["seat_trim"]
    bm_leds   = bms["leds"]
    bm_scr    = bms["screens"]

    # 8-station wraparound arc from Far Port (-X) around nose (+Y) to Far Starboard (+X)!
    # Outer edge hugs Stage 1 canopy sill EXACTLY; inner edge overhangs the recessed angled instrument bays!
    # Z_top ~ 0.94..0.97 hugs right below nose inner bullseye (Z=1.005) — zero spoke clipping!
    outer_arc = [
        Vector((-0.95, 4.68, 0.90)),
        Vector((-0.82, 4.98, 0.94)),
        Vector((-0.62, 5.28, 0.965)),
        Vector((-0.34, 5.50, 0.965)),
        Vector((+0.34, 5.50, 0.965)),
        Vector((+0.62, 5.28, 0.965)),
        Vector((+0.82, 4.98, 0.94)),
        Vector((+0.95, 4.68, 0.90)),
    ]
    inner_top = [
        Vector((-0.80, 4.66, 0.89)),
        Vector((-0.67, 4.84, 0.925)),
        Vector((-0.46, 4.96, 0.945)),
        Vector((-0.20, 5.01, 0.948)),
        Vector((+0.20, 5.01, 0.948)),
        Vector((+0.46, 4.96, 0.945)),
        Vector((+0.67, 4.84, 0.925)),
        Vector((+0.80, 4.66, 0.89)),
    ]
    # Recessed lower instrument panel bottom edge (angled ~25 deg forward at bottom -> shaded under brow!)
    inner_bot = [
        Vector((-0.78, 4.74, 0.56)),
        Vector((-0.68, 4.94, 0.57)),
        Vector((-0.49, 5.07, 0.58)),
        Vector((-0.20, 5.11, 0.59)),
        Vector((+0.20, 5.11, 0.59)),
        Vector((+0.49, 5.07, 0.58)),
        Vector((+0.68, 4.94, 0.57)),
        Vector((+0.78, 4.74, 0.56)),
    ]
    # Outer lower hull backing (meets Stage 1 lower nose/chin hull cleanly so ZERO light leaks!)
    outer_bot = [
        Vector((-1.02, 4.68, 0.42)),
        Vector((-0.86, 5.02, 0.44)),
        Vector((-0.64, 5.28, 0.52)),
        Vector((-0.36, 5.54, 0.68)),
        Vector((+0.36, 5.54, 0.68)),
        Vector((+0.64, 5.28, 0.52)),
        Vector((+0.86, 5.02, 0.44)),
        Vector((+1.02, 4.68, 0.42)),
    ]

    # Loft sculpted thick wraparound dashboard & glare-shield hood across all 7 segments!
    for k in range(len(outer_arc) - 1):
        # Glare-shield top deck + overhanging brow lip (thickened by 3.5 cm)
        brow_pts = [
            outer_arc[k] - Vector((0, 0, 0.045)), outer_arc[k+1] - Vector((0, 0, 0.045)),
            inner_top[k+1] - Vector((0, 0, 0.036)), inner_top[k] - Vector((0, 0, 0.036)),
            outer_arc[k], outer_arc[k+1], inner_top[k+1], inner_top[k],
        ]
        add_prism_8(bm_cbody, brow_pts)

        # Recessed angled main instrument bay chassis below brow!
        bay_pts = [
            outer_bot[k], outer_bot[k+1], inner_bot[k+1], inner_bot[k],
            outer_arc[k] - Vector((0, 0, 0.04)), outer_arc[k+1] - Vector((0, 0, 0.04)),
            inner_top[k+1] - Vector((0, 0, 0.032)) + Vector((0, 0.045, 0)),
            inner_top[k]   - Vector((0, 0, 0.032)) + Vector((0, 0.045, 0)),
        ]
        add_prism_8(bm_cbody, bay_pts)

    # Solid dark forward footwell firewall sealing lower nose cavity cleanly down to flat floor (Z=0.00)!
    add_prism_8(bm_dark, [
        (-0.56, 5.12, 0.00), (0.56, 5.12, 0.00), (0.56, 5.26, 0.00), (-0.56, 5.26, 0.00),
        (-0.68, 5.06, 0.60), (0.68, 5.06, 0.60), (0.68, 5.32, 0.60), (-0.68, 5.32, 0.60),
    ])

    # Master Caution Annunciator Pod atop center glare-shield brow (X = -0.22..+0.22, Z = 0.94..1.00)!
    add_prism_8(bm_dark, [
        (-0.22, 5.03, 0.942), (0.22, 5.03, 0.942), (0.20, 5.24, 0.955), (-0.20, 5.24, 0.955),
        (-0.20, 5.05, 0.992), (0.20, 5.05, 0.992), (0.18, 5.22, 0.992), (-0.18, 5.22, 0.992),
    ])
    # 6 bright master warning lenses facing back toward pilots!
    for k, m_i in enumerate([0, 1, 2, 4, 1, 0]):
        lx = -0.165 + k * 0.058
        add_box(bm_leds, lx, lx + 0.042, 5.025, 5.042, 0.954, 0.980, mat_idx=m_i)

    # Populate ALL 5 main recessed angled instrument bays (indices 1..5) with rich Falcon avionics!
    for seg_i in range(1, 6):
        # Compute exact local panel frame on the recessed instrument face of segment seg_i
        p_bl = inner_bot[seg_i]
        p_br = inner_bot[seg_i + 1]
        p_tl = inner_top[seg_i]   - Vector((0, 0, 0.032)) + Vector((0, 0.045, 0))
        p_tr = inner_top[seg_i+1] - Vector((0, 0, 0.032)) + Vector((0, 0.045, 0))

        u_vec = (p_br - p_bl)
        u_len = u_vec.length
        u_ax  = u_vec.normalized()
        v_vec = (p_tl - p_bl)
        v_len = v_vec.length
        v_ax  = v_vec.normalized()
        # Face normal pointing BACK (-Y / +Z) into cockpit!
        n_ax  = v_ax.cross(u_ax).normalized()
        if n_ax.y > 0:
            n_ax = -n_ax
        orig = p_bl

        # Recessed grey faceplate
        add_oriented_panel_box(bm_cpanel, orig, u_ax, v_ax, n_ax, 0.015, u_len - 0.015, 0.018, v_len - 0.018, 0.0, 0.009)

        if seg_i == 3:
            # CENTER DASHBOARD BAY (above navicomputer bridge): Dual Radar/Vector Status + Bar Meters!
            add_crt_display(bm_dark, bm_scr, orig, u_ax, v_ax, n_ax,
                            0.095, u_len - 0.095, 0.145, v_len - 0.035, scr_mat_idx=0, hood_depth=0.026)
            add_bar_meter(bm_dark, bm_leds, orig, u_ax, v_ax, n_ax, 0.032, 0.072, 0.125, v_len - 0.040, level=5)
            add_bar_meter(bm_dark, bm_leds, orig, u_ax, v_ax, n_ax, u_len - 0.072, u_len - 0.032, 0.125, v_len - 0.040, level=4)
            add_button_grid(bm_leds, bm_dark, orig, u_ax, v_ax, n_ax,
                            0.040, u_len - 0.040, 0.035, 0.115, 2, 6,
                            [1, 1, 2, 2, 4, 0,  3, 4, 1, 2, 1, 0], d_base=0.009, d_pop=0.019)
        elif seg_i in (2, 4):
            # PILOT (seg 4) & CO-PILOT (seg 2) PRIMARY FLIGHT BAYS!
            # Circular glowing GREEN radar scope + adjacent cyan vector display + annunciators + toggles!
            radar_u = u_len * (0.34 if seg_i == 4 else 0.66)
            radar_c = orig + u_ax * radar_u + v_ax * (v_len * 0.62) + n_ax * 0.009
            add_circular_radar_scope(bm_dark, bm_chrome, bm_scr, radar_c, u_ax, v_ax, n_ax, radius=0.068, scr_mat_idx=1)

            # Adjacent glowing annunciator button matrix
            if seg_i == 4:
                add_button_grid(bm_leds, bm_dark, orig, u_ax, v_ax, n_ax,
                                u_len * 0.58, u_len - 0.028, 0.120, v_len - 0.035, 3, 3,
                                [2, 4, 0,  1, 1, 4,  3, 2, 1], d_base=0.009, d_pop=0.019)
            else:
                add_button_grid(bm_leds, bm_dark, orig, u_ax, v_ax, n_ax,
                                0.028, u_len * 0.42, 0.120, v_len - 0.035, 3, 3,
                                [1, 4, 2,  0, 1, 3,  2, 4, 1], d_base=0.009, d_pop=0.019)
            # Lower chrome toggle switch bank right above yoke column
            add_toggle_row(bm_chrome, bm_dark, orig, u_ax, v_ax, n_ax, 0.035, u_len - 0.035, 0.062, count=6, d_base=0.009)
        else:
            # OUTER WING BAYS (seg 1 Co-Pilot left wing, seg 5 Pilot right wing):
            # Cyan astrogation CRT + twin analog dials + power bar meter!
            add_crt_display(bm_dark, bm_scr, orig, u_ax, v_ax, n_ax,
                            0.028, u_len - 0.078, 0.150, v_len - 0.038, scr_mat_idx=0, hood_depth=0.024)
            add_bar_meter(bm_dark, bm_leds, orig, u_ax, v_ax, n_ax, u_len - 0.060, u_len - 0.026, 0.145, v_len - 0.042, level=4)
            add_button_grid(bm_leds, bm_dark, orig, u_ax, v_ax, n_ax,
                            0.028, u_len - 0.028, 0.038, 0.122, 2, 4,
                            [1, 2, 4, 0,  3, 1, 2, 4], d_base=0.009, d_pop=0.019)

    # --- TWIN CORELLIAN FIGHTER FLIGHT YOKES (Pilot X = +0.49, Co-Pilot X = -0.49) ---
    for sx in (-0.49, +0.49):
        # Articulated twin-column steering shaft emerging cleanly from lower dashboard bay!
        p_col0 = Vector((sx, 5.04, 0.62))
        p_col1 = Vector((sx, 4.62, 0.77))
        # Ribbed flexible boot at dashboard wall
        add_cylinder(bm_dark, p_col0, p_col0.lerp(p_col1, 0.25), 0.044, 0.034, sides=10)
        # Main brushed chrome telescoping shaft + lower parallel damper rod
        add_cylinder(bm_chrome, p_col0.lerp(p_col1, 0.22), p_col1, 0.020, 0.018, sides=10)
        add_cylinder(bm_dark,   p_col0 + Vector((0, 0, -0.045)), p_col1 + Vector((0, 0.02, -0.048)), 0.012, 0.011, sides=8)

        # Sculpted trapezoidal chamfered yoke hub housing (Y = 4.57..4.65, Z = 0.72..0.83)
        add_bevel_box(bm_cbody, sx - 0.076, sx + 0.076, 4.568, 4.648, 0.722, 0.828, bev=0.016)
        add_box(bm_cpanel, sx - 0.056, sx + 0.056, 4.562, 4.574, 0.742, 0.808)
        # Micro status LEDs + trim bar on yoke hub face
        add_box(bm_leds, sx - 0.040, sx - 0.010, 4.556, 4.566, 0.780, 0.795, mat_idx=2)
        add_box(bm_leds, sx + 0.010, sx + 0.040, 4.556, 4.566, 0.780, 0.795, mat_idx=1)
        add_box(bm_dark, sx - 0.036, sx + 0.036, 4.558, 4.566, 0.754, 0.766)

        # Horizontal yoke crossbar arms connecting hub out to twin fighter grip horns!
        for side in (-1.0, 1.0):
            arm_pts = [
                (sx + side * 0.062, 4.605, 0.768),
                (sx + side * 0.140, 4.585, 0.746),
                (sx + side * 0.160, 4.565, 0.765),
            ]
            add_tube_polyline(bm_dark, arm_pts, 0.019, sides=8)

            # Iconic Swept Ergonomic Fighter Grip Horn with finger-grip rib collars!
            gx = sx + side * 0.160
            grip_pts = [
                (gx,                 4.565, 0.718),
                (gx + side * 0.010,  4.555, 0.788),
                (gx + side * 0.015,  4.560, 0.862),
                (gx + side * 0.004,  4.574, 0.916),
            ]
            add_tube_polyline(bm_trim, grip_pts, 0.024, sides=8)
            # Ergonomic finger-grip ribs along dark handle!
            for fz in (0.76, 0.80, 0.84, 0.88):
                add_cylinder(bm_dark, (gx + side * 0.011, 4.558, fz), (gx + side * 0.011, 4.558, fz + 0.012), 0.026, sides=8)
            # Chrome pommel cap & top firing trigger hood!
            add_cylinder(bm_chrome, (gx, 4.565, 0.702), (gx, 4.565, 0.722), 0.025, 0.024, sides=8)
            add_cylinder(bm_dark,   (gx + side * 0.004, 4.574, 0.912), (gx + side * 0.002, 4.578, 0.940), 0.026, 0.020, sides=8)
            # Bright Red / Amber thumb weapon & trim trigger buttons atop each horn!
            m_trig = 0 if (side > 0) else 1
            add_cylinder(bm_leds, (gx + side * 0.002, 4.552, 0.924), (gx + side * 0.002, 4.584, 0.924), 0.010, sides=8, mat_idx=m_trig)

        # --- TWIN FOOT RUDDER PEDALS (Mounted cleanly to flat cockpit floor Z=0.00 in footwells!) ---
        for p_off in (-0.115, +0.115):
            px = sx + p_off
            # Floor-bolted hinge bracket & twin linkage arms
            add_box(bm_dark, px - 0.028, px + 0.028, 4.86, 4.94, 0.002, 0.032)
            add_cylinder(bm_chrome, (px, 4.90, 0.025), (px, 4.84, 0.19), 0.009, sides=6)
            # Angled ribbed chrome footplate
            ped_pts = [
                (px - 0.044, 4.85, 0.06), (px + 0.044, 4.85, 0.06),
                (px + 0.044, 4.87, 0.06), (px - 0.044, 4.87, 0.06),
                (px - 0.044, 4.80, 0.21), (px + 0.044, 4.80, 0.21),
                (px + 0.044, 4.82, 0.21), (px - 0.044, 4.82, 0.21),
            ]
            add_prism_8(bm_chrome, ped_pts)


# =============================================================================
# 5. PORT & STARBOARD WRAPAROUND SIDE CONSOLES & FLEX CONDUITS (Y = 2.24..4.74)
# =============================================================================

def build_side_consoles(bms):
    """
    Sloped wraparound side instrument desks tucked neatly beneath the side canopy windows
    and rear cabin curved walls — leaving generous clearance for the Rear Passenger Seats (X=+/-0.82)
    and Pilot/Co-Pilot Seats (X=+/-0.49)!
    """
    bm_cbody  = bms["cbody"]
    bm_cpanel = bms["cpanel"]
    bm_dark   = bms["dark"]
    bm_chrome = bms["chrome"]
    bm_leds   = bms["leds"]
    bm_scr    = bms["screens"]

    for s in (-1.0, 1.0):
        # ------------------------------------------------------------------
        # Section A: Rear Cabin Side Console Ledge (Y = 2.26..3.68)
        # Tucked neatly at |X| = 1.13..1.40, Z = 0.64..1.02 so Rear Seats at +/-0.82 have zero clipping!
        # ------------------------------------------------------------------
        x_in  = s * 1.135
        x_out_b = s * 1.36
        x_out_t = s * 1.41
        # Sloped desk body
        xl_b, xh_b = min(x_in, x_out_b), max(x_in, x_out_b)
        xl_t, xh_t = min(x_in + s * 0.04, x_out_t), max(x_in + s * 0.04, x_out_t)
        add_prism_8(bm_cbody, [
            (xl_b, 2.26, 0.64), (xh_b, 2.26, 0.64), (xh_b, 3.68, 0.64), (xl_b, 3.68, 0.64),
            (xl_t, 2.26, 0.94), (xh_t, 2.26, 0.94), (xh_t, 3.68, 0.94), (xl_t, 3.68, 0.94),
        ])
        # Under-console diagonal structural support brackets bolted to lower wall (3 stations)
        for by in (2.42, 3.05, 3.58):
            add_prism_8(bm_dark, [
                (min(s * 1.24, s * 1.30), by - 0.03, 0.36), (max(s * 1.24, s * 1.30), by - 0.03, 0.36),
                (max(s * 1.24, s * 1.30), by + 0.03, 0.36), (min(s * 1.24, s * 1.30), by + 0.03, 0.36),
                (min(s * 1.15, s * 1.34), by - 0.03, 0.64), (max(s * 1.15, s * 1.34), by - 0.03, 0.64),
                (max(s * 1.15, s * 1.34), by + 0.03, 0.64), (min(s * 1.15, s * 1.34), by + 0.03, 0.64),
            ])

        # Sloped top instrument tray facing inward-upward!
        # Frame: u along +Y, v up-outward across tray, n inward-upward!
        u_side = Vector((0, 1, 0))
        v_side = Vector((s * 0.24, 0.0, 0.14)).normalized()
        n_side = Vector((-s * 0.14, 0.0, 0.24)).normalized()
        o_side = Vector((x_in, 2.26, 0.80))
        # Angled upper instrument bezel capping the rear side console (Z = 0.80..0.98)
        add_oriented_panel_box(bm_cbody, o_side, u_side, v_side, n_side, 0.0, 1.42, -0.02, 0.27, -0.10, 0.002)

        # 3 modular illuminated trays along rear side console (Y = 2.30..3.64)!
        for m_k, (yu0, yu1) in enumerate([(0.04, 0.44), (0.48, 0.94), (0.98, 1.38)]):
            add_oriented_panel_box(bm_cpanel, o_side, u_side, v_side, n_side, yu0, yu1, 0.015, 0.235, 0.0, 0.010)
            if m_k == 1:
                # Mid bay: Small glowing comms/sensor CRT + status LED strip
                add_crt_display(bm_dark, bm_scr, o_side, u_side, v_side, n_side,
                                yu0 + 0.03, yu0 + 0.24, 0.04, 0.21, scr_mat_idx=(0 if s > 0 else 1), hood_depth=0.022)
                add_button_grid(bm_leds, bm_dark, o_side, u_side, v_side, n_side,
                                yu0 + 0.26, yu1 - 0.025, 0.04, 0.21, 3, 2, [1, 4, 2, 1, 3, 0], d_base=0.010, d_pop=0.019)
            else:
                pat_sc = [2, 1, 4, 1, 0,  3, 2, 1, 4, 2]
                add_button_grid(bm_leds, bm_dark, o_side, u_side, v_side, n_side,
                                yu0 + 0.025, yu1 - 0.025, 0.10, 0.215, 2, 5, pat_sc, d_base=0.010, d_pop=0.019)
                add_toggle_row(bm_chrome, bm_dark, o_side, u_side, v_side, n_side,
                               yu0 + 0.035, yu1 - 0.035, 0.055, count=5, d_base=0.010)

        # Upper rear cabin glowing wall status light bar (Blueprint Elevation BB 'LIGHT BOX' on cockpit rear wall!)
        add_box(bm_dark, min(s * 1.34, s * 1.41), max(s * 1.34, s * 1.41), 2.34, 3.60, 1.18, 1.34)
        add_box(bm_cpanel, min(s * 1.33, s * 1.36), max(s * 1.33, s * 1.36), 2.38, 3.56, 1.21, 1.31)
        # 6 crisp warm/amber/white backlit annunciator light box tiles along rear cabin shoulder!
        for k in range(6):
            ly0 = 2.42 + k * 0.185
            m_lb = [4, 1, 2, 4, 1, 3][k] if s > 0 else [2, 4, 1, 3, 4, 1][k]
            add_box(bm_leds, min(s * 1.32, s * 1.345), max(s * 1.32, s * 1.345), ly0, ly0 + 0.145, 1.225, 1.295, mat_idx=m_lb)

        # ------------------------------------------------------------------
        # Section B: Forward Tapered Side Console beneath Canopy Sill (Y = 3.68..4.72)
        # Tapers smoothly inward following conical canopy sill to join forward dashboard wing!
        # ------------------------------------------------------------------
        x_in0, x_out0 = s * 1.135, s * 1.39
        x_in1, x_out1 = s * 0.800, s * 0.96
        add_prism_8(bm_cbody, [
            (min(x_in0, x_out0), 3.68, 0.62), (max(x_in0, x_out0), 3.68, 0.62),
            (max(x_in1, x_out1), 4.72, 0.60), (min(x_in1, x_out1), 4.72, 0.60),
            (min(x_in0, x_out0), 3.68, 0.80), (max(x_in0, x_out0), 3.68, 0.80),
            (max(x_in1, x_out1), 4.72, 0.89), (min(x_in1, x_out1), 4.72, 0.89),
        ])
        # Compute local tapered top frame along forward side console
        p0_f = Vector((x_in0, 3.68, 0.79))
        p1_f = Vector((x_in1, 4.72, 0.88))
        p0_o = Vector((x_out0, 3.68, 0.81))
        uf = (p1_f - p0_f)
        uf_len = uf.length
        uf_ax = uf.normalized()
        vf_ax = (p0_o - p0_f).normalized()
        nf_ax = uf_ax.cross(vf_ax).normalized()
        if nf_ax.z < 0:
            nf_ax = -nf_ax
        add_oriented_panel_box(bm_cpanel, p0_f, uf_ax, vf_ax, nf_ax, 0.05, uf_len - 0.05, 0.02, 0.16, 0.0, 0.010)
        # Backlit side-flight button strip + side shield/trim lever!
        add_button_grid(bm_leds, bm_dark, p0_f, uf_ax, vf_ax, nf_ax, 0.08, 0.56, 0.035, 0.145, 2, 5,
                        [2, 1, 4, 2, 0,  1, 3, 4, 1, 2], d_base=0.010, d_pop=0.019)
        # Side trim/deflector lever box & chrome handle
        add_oriented_panel_box(bm_dark, p0_f, uf_ax, vf_ax, nf_ax, 0.64, 0.92, 0.045, 0.135, 0.010, 0.022)
        pl0 = p0_f + uf_ax * 0.80 + vf_ax * 0.09 + nf_ax * 0.020
        pl1 = pl0 + nf_ax * 0.085 + uf_ax * 0.025
        add_cylinder(bm_chrome, pl0, pl1, 0.006, sides=6)
        add_cylinder(bm_dark, pl1 - vf_ax * 0.018, pl1 + vf_ax * 0.018, 0.012, sides=8)

        # Thick Ribbed Flex-Conduit Hose curving from side console up into the main canopy arch (Y = 3.64)!
        arch_hose = [
            (s * 1.32, 3.62, 0.96),
            (s * 1.36, 3.62, 1.24),
            (s * 1.26, 3.62, 1.56),
            (s * 1.04, 3.62, 1.88),
        ]
        add_ribbed_hose(bm_dark, arch_hose, radius=0.022, rib_step=0.044, sides=8)


# =============================================================================
# 6. ICONIC OVERHEAD CEILING SWITCH CONSOLE ARCH & CANOPY RING STIFFENERS
# =============================================================================

def build_overhead_console_and_framing(bms):
    """
    Hanging faceted 3-bank Overhead Switch Console Arch (Y = 3.50..4.50, Z = 1.93..2.26)
    directly above Han & Chewie's eyeline, plus heavy interior canopy arch stiffeners,
    twin overhead cockpit grab bars, and rear ceiling structural spine lights!
    """
    bm_cbody  = bms["cbody"]
    bm_cpanel = bms["cpanel"]
    bm_dark   = bms["dark"]
    bm_steel  = bms["steel"]
    bm_chrome = bms["chrome"]
    bm_leds   = bms["leds"]
    bm_lights = bms["lights"]

    # --- A. Center Overhead Switch Bank (X = -0.28..+0.28, Y = 3.52..4.48) ---
    # Flush against solid roof spine (Z=2.27 at Y=3.52 sloping to Z=2.07 at Y=4.48),
    # angled smoothly downward toward pilots' eyeline!
    add_prism_8(bm_cbody, [
        (-0.27, 3.56, 2.13), (0.27, 3.56, 2.13), (0.24, 4.46, 1.94), (-0.24, 4.46, 1.94),
        (-0.30, 3.52, 2.27), (0.30, 3.52, 2.27), (0.26, 4.50, 2.07), (-0.26, 4.50, 2.07),
    ])

    # Local frame on underside of center overhead console (normal pointing DOWN & AFT toward pilots!)
    u_ov = Vector((1, 0, 0))
    v_ov = Vector((0.0, 0.90, -0.19)).normalized()
    n_ov = Vector((0.0, -0.19, -0.90)).normalized()
    o_ov = Vector((0.0, 3.56, 2.13))
    add_oriented_panel_box(bm_cpanel, o_ov, u_ov, v_ov, n_ov, -0.225, 0.225, 0.05, 0.86, 0.0, 0.009)

    # 3 dense banks of backlit rectangular indicator bars + 16 chrome overhead toggle switches!
    pat_ov1 = [4, 4, 1, 1, 2, 2,  1, 0, 4, 4, 2, 3]
    pat_ov2 = [2, 1, 4, 0, 1, 2,  3, 3, 1, 4, 2, 1]
    add_button_grid(bm_leds, bm_dark, o_ov, u_ov, v_ov, n_ov, -0.20, 0.20, 0.56, 0.80, 2, 6, pat_ov1, d_base=0.009, d_pop=0.019)
    add_toggle_row(bm_chrome, bm_dark, o_ov, u_ov, v_ov, n_ov, -0.19, 0.19, 0.48, count=8, d_base=0.009)
    add_button_grid(bm_leds, bm_dark, o_ov, u_ov, v_ov, n_ov, -0.20, 0.20, 0.22, 0.42, 2, 6, pat_ov2, d_base=0.009, d_pop=0.019)
    add_toggle_row(bm_chrome, bm_dark, o_ov, u_ov, v_ov, n_ov, -0.19, 0.19, 0.13, count=8, d_base=0.009)

    # --- B. Port & Starboard Angled Overhead Wing Switch Banks (X = +/-0.27..+/-0.58) ---
    for s in (-1.0, 1.0):
        x_in0, x_out0 = s * 0.27, s * 0.60
        x_in1, x_out1 = s * 0.24, s * 0.50
        # Ensure proper ordering for prism
        w_pts = [
            (min(x_in0, x_out0), 3.58, 2.07 if s < 0 else 2.13),
            (max(x_in0, x_out0), 3.58, 2.13 if s < 0 else 2.07),
            (max(x_in1, x_out1), 4.44, 1.94 if s < 0 else 1.90),
            (min(x_in1, x_out1), 4.44, 1.90 if s < 0 else 1.94),
            (min(x_in0, x_out0), 3.54, 2.18 if s < 0 else 2.26),
            (max(x_in0, x_out0), 3.54, 2.26 if s < 0 else 2.18),
            (max(x_in1, x_out1), 4.48, 2.06 if s < 0 else 1.99),
            (min(x_in1, x_out1), 4.48, 1.99 if s < 0 else 2.06),
        ]
        add_prism_8(bm_cbody, w_pts)

        # Local wing panel face tilted inward & down toward pilot/co-pilot!
        p_w0 = Vector((s * 0.27, 3.60, 2.125))
        p_w1 = Vector((s * 0.56, 3.60, 2.065))
        p_w2 = Vector((s * 0.24, 4.42, 1.940))
        uw = (p_w1 - p_w0).normalized()
        vw = (p_w2 - p_w0).normalized()
        nw = uw.cross(vw).normalized()
        if nw.z > 0:
            nw = -nw
        add_oriented_panel_box(bm_cpanel, p_w0, uw, vw, nw, 0.02, 0.24, 0.04, 0.78, 0.0, 0.008)
        add_button_grid(bm_leds, bm_dark, p_w0, uw, vw, nw, 0.035, 0.225, 0.36, 0.72, 3, 3,
                        [1, 4, 2,  2, 1, 0,  4, 3, 1], d_base=0.008, d_pop=0.018)
        add_toggle_row(bm_chrome, bm_dark, p_w0, uw, vw, nw, 0.04, 0.22, 0.26, count=4, d_base=0.008)

        # Recessed circular warm cockpit overhead reading/instrument spot housing!
        spot_c = p_w0 + uw * 0.13 + vw * 0.12 + nw * 0.008
        add_cylinder(bm_dark,   spot_c, spot_c + nw * 0.024, 0.040, 0.035, sides=10)
        add_cylinder(bm_lights, spot_c + nw * 0.014, spot_c + nw * 0.022, 0.028, sides=10, mat_idx=0)

    # --- C. Heavy Interior Main Canopy Arch Stiffener Rib (Y = 3.66..3.74) & Grab Bars! ---
    # Wraps around cockpit_rear_profile_2d right at the canopy transition arch!
    arch_pts = list(REAR_WALL_PTS) + [(-x, z) for (x, z) in reversed(REAR_WALL_PTS)]
    for k in range(len(arch_pts) - 1):
        x0, z0 = arch_pts[k]
        x1, z1 = arch_pts[k+1]
        p0 = Vector((x0, 3.68, z0))
        p1 = Vector((x1, 3.68, z1))
        # Inward radial direction
        in_dir = (Vector((0, 3.68, 1.05)) - p0.lerp(p1, 0.5)).normalized()
        add_cylinder(bm_steel, p0 + in_dir * 0.03, p1 + in_dir * 0.03, 0.032, sides=6)

    # Twin Overhead Brushed-Chrome Cockpit Grab Handles flanking overhead console (X = +/-0.62, Y = 3.66)!
    for s in (-1.0, 1.0):
        gb_pts = [
            (s * 0.72, 3.65, 2.11),
            (s * 0.66, 3.62, 2.02),
            (s * 0.88, 3.62, 1.84),
            (s * 0.98, 3.65, 1.89),
        ]
        add_tube_polyline(bm_chrome, gb_pts, 0.013, sides=8)

    # --- D. Rear Cockpit Ceiling Structural Spine Rails & Recessed Utility Strip Lights (Y = 2.18..3.54)! ---
    for sx in (-0.34, +0.34):
        add_box(bm_steel, sx - 0.038, sx + 0.038, 2.16, 3.56, 2.215, 2.285)
    # Recessed dark ceiling channel + twin glowing cool utility strips with cross-baffles!
    add_box(bm_dark, -0.30, 0.30, 2.20, 3.54, 2.245, 2.285)
    for lx in (-0.16, +0.16):
        add_box(bm_lights, lx - 0.075, lx + 0.075, 2.26, 3.48, 2.240, 2.256, mat_idx=1)
    # Cross-baffles across rear cockpit ceiling channel
    for k in range(7):
        by = 2.34 + k * 0.18
        add_box(bm_steel, -0.30, 0.30, by - 0.012, by + 0.012, 2.222, 2.246)


# =============================================================================
# 7. MODULAR COCKPIT FLOOR DECK, AISLE SCUFF PLATES & CABLE TRENCHES
# =============================================================================

def build_cockpit_floor_deck(bms):
    """
    Modular paneled dark-steel cockpit floor plates with recessed seams, brushed-steel central
    walkable aisle scuff plates (Y = 2.14..3.72, X = -0.34..+0.34), recessed floor cable trenches,
    and lower perimeter wall kick-curbs! Keeps floor super clean & flat at Z = 0.00..0.018!
    """
    bm_floor  = bms["floor"]
    bm_dark   = bms["dark"]
    bm_steel  = bms["steel"]
    bm_chrome = bms["chrome"]

    # Central Walkable Aisle Modular Brushed-Steel Scuff Plates (Y = 2.14..3.72, X = -0.35..+0.35)!
    # Leads user straight from doorway threshold right up behind the front seats!
    add_box(bm_dark, -0.38, 0.38, 2.14, 3.72, 0.000, 0.010)
    for k in range(5):
        y0 = 2.17 + k * 0.305
        y1 = y0 + 0.275
        add_box(bm_floor, -0.34, 0.34, y0, y1, 0.006, 0.017)
        # Subtle machined anti-slip tread ribs across aisle plates
        for tr in (0.06, 0.14, 0.22):
            add_box(bm_steel, -0.28, 0.28, y0 + tr, y0 + tr + 0.016, 0.016, 0.020)

    # Side Cockpit Deck Plates under Rear Seats & Front Seats (Y = 2.16..4.95)
    for s in (-1.0, 1.0):
        # Rear cabin side floor panels
        for k in range(4):
            y0 = 2.18 + k * 0.37
            y1 = y0 + 0.34
            xa, xb = min(s * 0.41, s * 0.98), max(s * 0.41, s * 0.98)
            add_box(bm_steel, xa, xb, y0, y1, 0.002, 0.012)
        # Forward cockpit pilot footwell floor plates (tapered to match Stage 1 flat floor width!)
        add_prism_8(bm_steel, [
            (min(s * 0.22, s * 0.94), 3.70, 0.002), (max(s * 0.22, s * 0.94), 3.70, 0.002),
            (max(s * 0.22, s * 0.50), 5.06, 0.002), (min(s * 0.22, s * 0.50), 5.06, 0.002),
            (min(s * 0.22, s * 0.94), 3.70, 0.012), (max(s * 0.22, s * 0.94), 3.70, 0.012),
            (max(s * 0.22, s * 0.50), 5.06, 0.012), (min(s * 0.22, s * 0.50), 5.06, 0.012),
        ])
        # Recessed under-seat floor cable trench & exposed conduits running between rear & front seats!
        cx = s * 0.40
        add_box(bm_dark, cx - 0.032, cx + 0.032, 2.16, 3.74, 0.001, 0.013)
        add_cylinder(bm_chrome, (cx - 0.012, 2.18, 0.009), (cx - 0.012, 3.72, 0.009), 0.006, sides=6)
        add_cylinder(bm_dark,   (cx + 0.012, 2.18, 0.009), (cx + 0.012, 3.72, 0.009), 0.006, sides=6)

        # Lower Perimeter Cabin Wall Floor Kick-Curb (Y = 2.14..3.68, X = +/-0.98..+/-1.04)
        add_box(bm_dark, min(s * 0.96, s * 1.04), max(s * 0.96, s * 1.04), 2.14, 3.68, 0.000, 0.055)


# =============================================================================
# STAGE 3 ENTRYPOINT
# =============================================================================

def build_stage3(open_file=False, save_file=False):
    if open_file:
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    # Clean previous Falcon_Cockpit_Interior collection if rebuilding
    col_name = "Falcon_Cockpit_Interior"
    if col_name in bpy.data.collections:
        col = bpy.data.collections[col_name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)

    bms = {
        "cbody":      bmesh.new(),
        "cpanel":     bmesh.new(),
        "dark":       bmesh.new(),
        "steel":      bmesh.new(),
        "chrome":     bmesh.new(),
        "pads":       bmesh.new(),
        "floor":      bmesh.new(),
        "seat_shell": bmesh.new(),
        "seat_cush":  bmesh.new(),
        "seat_trim":  bmesh.new(),
        "hazard":     bmesh.new(),
        "lights":     bmesh.new(),   # 0: MF_Light_Warm, 1: MF_Light_Cool
        "leds":       bmesh.new(),   # 0: Red, 1: Amber, 2: Cyan, 3: Green, 4: White
        "screens":    bmesh.new(),   # 0: MF_Screen_Cyan, 1: MF_Screen_Green
    }

    # 1. Iconic Rear Bulkhead Console Wall (Elevation DD)
    build_rear_bulkhead_wall(bms)

    # 2. Four Iconic Corellian Winged Bucket Seats (NO Characters!)
    # Pilot (Starboard front) & Co-Pilot (Port front)
    build_falcon_seat(bms, (+0.49, 4.02), inward_yaw_deg=0.0, is_front=True)
    build_falcon_seat(bms, (-0.49, 4.02), inward_yaw_deg=0.0, is_front=True)
    # Rear Port Passenger Seat (yawed +16 deg inward toward +X aisle) & Rear Starboard (-16 deg toward -X aisle)
    build_falcon_seat(bms, (-0.82, 2.86), inward_yaw_deg=+16.0, is_front=False)
    build_falcon_seat(bms, (+0.82, 2.86), inward_yaw_deg=-16.0, is_front=False)

    # 3. Center Pedestal Console & Hyperdrive Throttle Quadrant
    build_center_pedestal_and_hyperdrive(bms)

    # 4. Wraparound Forward Dashboard, Glare Shield, Twin Fighter Yokes & Rudder Pedals
    build_forward_dashboard_and_yokes(bms)

    # 5. Port & Starboard Wraparound Side Consoles & Ribbed Flex-Conduit Hoses
    build_side_consoles(bms)

    # 6. Overhead Ceiling Switch Console Arch & Canopy Ring Stiffeners
    build_overhead_console_and_framing(bms)

    # 7. Modular Cockpit Floor Deck & Walkable Aisle Scuff Plates
    build_cockpit_floor_deck(bms)

    # Commit clean grouped semantic meshes into Falcon_Cockpit_Interior!
    create_mesh_obj("Cockpit_Console_Housings",  bms["cbody"],      col_name, get_mat("MF_Console_Body"))
    create_mesh_obj("Cockpit_Console_Panels",    bms["cpanel"],     col_name, get_mat("MF_Console_Panel"))
    create_mesh_obj("Cockpit_Dark_Hardware",     bms["dark"],       col_name, get_mat("MF_Dark_Metal"))
    create_mesh_obj("Cockpit_Steel_Structure",   bms["steel"],      col_name, get_mat("MF_Bulkhead_Steel"))
    create_mesh_obj("Cockpit_Chrome_Controls",   bms["chrome"],     col_name, get_mat("MF_Chrome_Steel"))
    create_mesh_obj("Cockpit_Upper_Pads",        bms["pads"],       col_name, get_mat("MF_Corridor_Pad"))
    create_mesh_obj("Cockpit_Floor_AislePlates", bms["floor"],      col_name, get_mat("MF_Floor_Grate"))
    create_mesh_obj("Cockpit_Seat_Shells",       bms["seat_shell"], col_name, get_mat("MF_Seat_Shell"))
    create_mesh_obj("Cockpit_Seat_Cushions",     bms["seat_cush"],  col_name, get_mat("MF_Seat_Cushion"))
    create_mesh_obj("Cockpit_Seat_Trim_Grips",   bms["seat_trim"],  col_name, get_mat("MF_Seat_Trim"))
    create_mesh_obj("Cockpit_Hazard_Accents",    bms["hazard"],     col_name, get_mat("MF_Hazard_Yellow"))
    create_mesh_obj("Cockpit_Utility_Lights",    bms["lights"],     col_name, [get_mat("MF_Light_Warm"), get_mat("MF_Light_Cool")])
    create_mesh_obj("Cockpit_Indicator_LEDs",    bms["leds"],       col_name, [
        get_mat("MF_LED_Red"), get_mat("MF_LED_Amber"), get_mat("MF_LED_Cyan"),
        get_mat("MF_LED_Green"), get_mat("MF_LED_White"),
    ])
    create_mesh_obj("Cockpit_CRT_Displays",      bms["screens"],    col_name, [
        get_mat("MF_Screen_Cyan"), get_mat("MF_Screen_Green"),
    ])

    if save_file:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Stage 3 Cockpit Interior built cleanly!")


if __name__ == "__main__":
    build_stage3(open_file=True, save_file=True)
