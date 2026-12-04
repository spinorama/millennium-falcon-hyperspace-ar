"""
Stage 1: Millennium Falcon Cockpit & Access Hallway — 1:1 Blueprint Shell (Refined)
Based on the 1976 20th Century Fox 'Pirate Starship Cockpit' Detailed Plan & Elevation.

Coordinate convention (Blender Z-up, meters, true 1:1 scale):
  - Origin (0, 0, 0): Hallway floor center where user stands before the cockpit.
  - +Y: Forward toward the cockpit bulkhead doorway (Y=1.85..2.12), rear cockpit (2.12..3.68),
        tapered conical canopy (3.68..5.60), and hyperspace!
  - +X: Starboard (Pilot / Han Solo side).
  - -X: Port (Co-pilot / Chewbacca side; angled 60-deg hallway bends back-left from pivot (0, -0.45)).
  - +Z: Up (Continuous dead-flat walkable floor at Z = 0.0 all the way to forward chin Y = 5.12!).
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

PROJECT_DIR = r"C:\Users\paque\.gemini\antigravity\scratch\millennium-falcon-hyperspace-ar"
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders")
BLENDER_DIR = os.path.join(PROJECT_DIR, "blender")
ASSETS_DIR  = os.path.join(PROJECT_DIR, "assets")
os.makedirs(RENDERS_DIR, exist_ok=True)
os.makedirs(BLENDER_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)


def clear_scene():
    """Safely clear scene data without resetting Blender preferences/addons."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for light in list(bpy.data.lights):
        bpy.data.lights.remove(light)
    for cam in list(bpy.data.cameras):
        bpy.data.cameras.remove(cam)
    for world in list(bpy.data.worlds):
        bpy.data.worlds.remove(world)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col_name="Falcon_Shell"):
    col = get_or_create_collection(col_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def make_material(name, base_color=(0.7, 0.7, 0.7, 1.0), metallic=0.0, roughness=0.5,
                  emission_color=None, emission_strength=0.0, alpha=1.0):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if emission_color is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 0.99:
        if hasattr(mat, "blend_method"):
            try:
                mat.blend_method = 'BLEND'
            except Exception:
                pass
    return mat


def init_shared_materials():
    """Creates the curated, semantic MF_* material library shared across Stages 1, 2, and 3."""
    return {
        "MF_Corridor_Wall":  make_material("MF_Corridor_Wall",  (0.54, 0.52, 0.47, 1.0), metallic=0.14, roughness=0.66),
        "MF_Corridor_Pad":   make_material("MF_Corridor_Pad",   (0.76, 0.71, 0.60, 1.0), metallic=0.02, roughness=0.72),
        "MF_Corridor_Rib":   make_material("MF_Corridor_Rib",   (0.36, 0.38, 0.41, 1.0), metallic=0.40, roughness=0.48),
        "MF_Outer_Hull":     make_material("MF_Outer_Hull",     (0.20, 0.22, 0.25, 1.0), metallic=0.48, roughness=0.56),
        "MF_Floor_Deck":     make_material("MF_Floor_Deck",     (0.07, 0.08, 0.09, 1.0), metallic=0.62, roughness=0.50),
        "MF_Floor_Grate":    make_material("MF_Floor_Grate",    (0.18, 0.20, 0.23, 1.0), metallic=0.74, roughness=0.38),
        "MF_Bulkhead_Steel": make_material("MF_Bulkhead_Steel", (0.17, 0.19, 0.22, 1.0), metallic=0.58, roughness=0.44),
        "MF_Cockpit_Wall":   make_material("MF_Cockpit_Wall",   (0.24, 0.26, 0.29, 1.0), metallic=0.38, roughness=0.54),
        "MF_Console_Body":   make_material("MF_Console_Body",   (0.09, 0.10, 0.12, 1.0), metallic=0.45, roughness=0.44),
        "MF_Console_Panel":  make_material("MF_Console_Panel",  (0.20, 0.22, 0.25, 1.0), metallic=0.52, roughness=0.42),
        "MF_Dark_Metal":     make_material("MF_Dark_Metal",     (0.06, 0.07, 0.08, 1.0), metallic=0.72, roughness=0.40),
        "MF_Chrome_Steel":   make_material("MF_Chrome_Steel",   (0.68, 0.72, 0.76, 1.0), metallic=0.92, roughness=0.22),
        "MF_Canopy_Frame":   make_material("MF_Canopy_Frame",   (0.06, 0.07, 0.09, 1.0), metallic=0.65, roughness=0.42),
        "MF_Canopy_Glass":   make_material("MF_Canopy_Glass",   (0.45, 0.80, 1.00, 1.0), metallic=0.05, roughness=0.06, alpha=0.12),
        "MF_Seat_Shell":     make_material("MF_Seat_Shell",     (0.27, 0.26, 0.24, 1.0), metallic=0.22, roughness=0.46),
        "MF_Seat_Cushion":   make_material("MF_Seat_Cushion",   (0.60, 0.46, 0.29, 1.0), metallic=0.02, roughness=0.68),
        "MF_Seat_Trim":      make_material("MF_Seat_Trim",      (0.07, 0.06, 0.06, 1.0), metallic=0.06, roughness=0.58),
        "MF_Hazard_Yellow":  make_material("MF_Hazard_Yellow",  (0.82, 0.56, 0.07, 1.0), metallic=0.15, roughness=0.48),
        "MF_Light_Warm":     make_material("MF_Light_Warm",     (1.00, 0.92, 0.78, 1.0), metallic=0.0, roughness=0.20,
                                           emission_color=(1.00, 0.88, 0.68, 1.0), emission_strength=3.8),
        "MF_Light_Cool":     make_material("MF_Light_Cool",     (0.84, 0.94, 1.00, 1.0), metallic=0.0, roughness=0.20,
                                           emission_color=(0.74, 0.90, 1.00, 1.0), emission_strength=3.6),
        "MF_LED_Red":        make_material("MF_LED_Red",        (0.95, 0.06, 0.04, 1.0), metallic=0.0, roughness=0.20,
                                           emission_color=(1.00, 0.08, 0.04, 1.0), emission_strength=5.8),
        "MF_LED_Amber":      make_material("MF_LED_Amber",      (1.00, 0.42, 0.03, 1.0), metallic=0.0, roughness=0.20,
                                           emission_color=(1.00, 0.46, 0.04, 1.0), emission_strength=5.2),
        "MF_LED_Cyan":       make_material("MF_LED_Cyan",       (0.04, 0.78, 1.00, 1.0), metallic=0.0, roughness=0.20,
                                           emission_color=(0.06, 0.82, 1.00, 1.0), emission_strength=5.2),
        "MF_LED_Green":      make_material("MF_LED_Green",      (0.05, 0.90, 0.22, 1.0), metallic=0.0, roughness=0.20,
                                           emission_color=(0.06, 0.92, 0.24, 1.0), emission_strength=4.8),
        "MF_LED_White":      make_material("MF_LED_White",      (1.00, 0.93, 0.78, 1.0), metallic=0.0, roughness=0.20,
                                           emission_color=(1.00, 0.90, 0.72, 1.0), emission_strength=4.0),
        "MF_Screen_Cyan":    make_material("MF_Screen_Cyan",    (0.04, 0.58, 0.90, 1.0), metallic=0.0, roughness=0.14,
                                           emission_color=(0.06, 0.68, 0.98, 1.0), emission_strength=3.6),
        "MF_Screen_Green":   make_material("MF_Screen_Green",   (0.05, 0.78, 0.24, 1.0), metallic=0.0, roughness=0.14,
                                           emission_color=(0.06, 0.88, 0.28, 1.0), emission_strength=3.8),
    }


def create_mesh_obj(name, bm, col_name="Falcon_Shell", mat=None, smooth=False, recalc_normals=True):
    if recalc_normals:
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


# =============================================================================
# GEOMETRY PROFILES (1976 Blueprint Section AA, Elevation BB, CC & DD)
# =============================================================================

def corridor_profile_2d(radius=1.28, z_center=1.04, floor_z=0.0, arc_steps=18):
    """
    Returns ordered 2D (x, z) points around the circular corridor cross-section
    starting at bottom-right floor corner, sweeping CCW up over ceiling to bottom-left.
    """
    sin_a = max(-0.98, min(0.98, (floor_z - z_center) / radius))
    a_start = math.asin(sin_a)
    a_end   = math.pi - a_start
    pts = []
    for i in range(arc_steps + 1):
        t = i / arc_steps
        a = a_start + t * (a_end - a_start)
        pts.append((radius * math.cos(a), z_center + radius * math.sin(a)))
    return pts


def transform_profile_3d(pts_2d, origin_xy, yaw_rad, x_scale=1.0):
    c = math.cos(yaw_rad)
    s = math.sin(yaw_rad)
    ox, oy = origin_xy
    out = []
    for x, z in pts_2d:
        xs = x * x_scale
        wx = ox + xs * c
        wy = oy + xs * s
        out.append(Vector((wx, wy, z)))
    return out


def build_loft_tube(name, rings_in, rings_out, col_name="Falcon_Shell",
                    mat_in=None, mat_out=None, mat_floor=None, cap_ends=(False, False)):
    """
    Builds a thick-walled shell with guaranteed INWARD-facing interior normals
    and OUTWARD-facing exterior normals (safe for single-sided WebGL / AR!).
    """
    bm = bmesh.new()
    n_rings = len(rings_in)
    n_pts = len(rings_in[0])

    v_in  = [[bm.verts.new(p) for p in ring] for ring in rings_in]
    v_out = [[bm.verts.new(p) for p in ring] for ring in rings_out]

    for r in range(n_rings - 1):
        # Inner wall faces (normal pointing INWARD toward room center!)
        # At +X wall: i->i+1 is +Z, r->r+1 is +Y => (+Z) x (+Y) = (-X) INWARD!
        for i in range(n_pts - 1):
            f = bm.faces.new((v_in[r][i], v_in[r][i+1], v_in[r+1][i+1], v_in[r+1][i]))
            f.material_index = 0

        # Flat inner floor (connects -X [n_pts-1] to +X [0], normal pointing +Z UP!)
        # e1 = (+X), e2 = (+Y) => (+X) x (+Y) = (+Z) UP!
        f_fl = bm.faces.new((v_in[r][n_pts-1], v_in[r][0], v_in[r+1][0], v_in[r+1][n_pts-1]))
        f_fl.material_index = 2

        # Outer hull walls (normal pointing OUTWARD!)
        for i in range(n_pts - 1):
            f = bm.faces.new((v_out[r][i], v_out[r+1][i], v_out[r+1][i+1], v_out[r][i+1]))
            f.material_index = 1

        # Outer bottom keel (normal pointing -Z DOWN!)
        f_bt = bm.faces.new((v_out[r][n_pts-1], v_out[r+1][n_pts-1], v_out[r+1][0], v_out[r][0]))
        f_bt.material_index = 1

    # Cap ends (thickness rim between inner and outer rings)
    for end_idx, do_cap in ((0, cap_ends[0]), (n_rings - 1, cap_ends[1])):
        if not do_cap:
            continue
        for i in range(n_pts):
            j = (i + 1) % n_pts
            if end_idx == 0:
                f = bm.faces.new((v_in[0][j], v_in[0][i], v_out[0][i], v_out[0][j]))
            else:
                f = bm.faces.new((v_in[end_idx][i], v_in[end_idx][j], v_out[end_idx][j], v_out[end_idx][i]))
            f.material_index = 1

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_name)
    for m in (mat_in, mat_out, mat_floor):
        if m is not None:
            obj.data.materials.append(m)
    return obj


def cockpit_rear_profile_2d(scale_x=1.0, scale_z=1.0, z_shift=0.0):
    """
    1976 Blueprint Elevation DD cockpit cross-section (16 faceted arch points, right floor CCW to left floor).
    Wide shoulder (~2.84m), flat floor (~2.04m), vaulted ceiling (~2.28m).
    """
    half_pts = [
        (1.02, 0.00),   # 0: right floor edge
        (1.24, 0.36),   # 1: lower wall cant
        (1.40, 0.78),   # 2: console sill / elbow level
        (1.42, 1.18),   # 3: mid shoulder max width
        (1.32, 1.56),   # 4: upper wall curve
        (1.08, 1.90),   # 5: upper shoulder
        (0.74, 2.16),   # 6: ceiling cant
        (0.36, 2.28),   # 7: ceiling crown right
    ]
    pts = [(x * scale_x, z * scale_z + z_shift) for (x, z) in half_pts]
    for x, z in reversed(half_pts):
        pts.append((-x * scale_x, z * scale_z + z_shift))
    return pts  # 16 points


def cockpit_nose_profile_2d(radius=0.56, z_center=1.24):
    """
    Matching 16-point circular nose ring aligned VERTEX-FOR-VERTEX with the iconic 8 radial
    Elevation CC nose viewport spokes (-67.5, -22.5, +22.5, +67.5, +112.5, +157.5, +202.5, +247.5 deg)!
    """
    half_deg = [-67.5, -45.0, -22.5, 0.0, 22.5, 45.0, 67.5, 81.0]
    pts = []
    for d in half_deg:
        a = math.radians(d)
        pts.append((radius * math.cos(a), z_center + radius * math.sin(a)))
    for d in reversed(half_deg):
        a = math.radians(180.0 - d)
        pts.append((radius * math.cos(a), z_center + radius * math.sin(a)))
    return pts


def build_bulkhead_doorway(name, y_corridor=1.85, y_cockpit=2.12, col_name="Falcon_Shell",
                           mat_corridor=None, mat_cockpit=None, mat_jamb=None):
    """
    Builds the structural bulkhead separating the circular hallway (Y=1.85) from the wider cockpit (Y=2.12),
    with the iconic Blueprint Section AA / Elevation DD tapered trapezoidal doorway cut cleanly through!
    """
    outer_pts = cockpit_rear_profile_2d(scale_x=1.08, scale_z=1.05, z_shift=-0.04)
    door_half = [
        (0.46, 0.00),   # 0: bottom-right sill
        (0.48, 0.34),   # 1
        (0.51, 0.74),   # 2
        (0.52, 1.14),   # 3: widest point
        (0.49, 1.48),   # 4
        (0.43, 1.76),   # 5: upper corner bevel start
        (0.32, 1.98),   # 6: top bevel
        (0.14, 2.02),   # 7: top lintel right
    ]
    inner_pts = list(door_half) + [(-x, z) for (x, z) in reversed(door_half)]

    bm = bmesh.new()
    n = len(outer_pts)
    vo_f = [bm.verts.new(Vector((x, y_corridor, z))) for x, z in outer_pts]
    vi_f = [bm.verts.new(Vector((x, y_corridor, z))) for x, z in inner_pts]
    vo_b = [bm.verts.new(Vector((x, y_cockpit, z)))  for x, z in outer_pts]
    vi_b = [bm.verts.new(Vector((x, y_cockpit, z)))  for x, z in inner_pts]

    for i in range(n):
        j = (i + 1) % n
        if i == n - 1:
            # Flat doorway threshold facing +Z UP into doorway
            f_thr = bm.faces.new((vi_f[i], vi_f[j], vi_b[j], vi_b[i]))
            f_thr.material_index = 2
            f_bot_f = bm.faces.new((vo_f[i], vo_f[j], vi_f[j], vi_f[i]))
            f_bot_f.material_index = 0
            f_bot_b = bm.faces.new((vo_b[j], vo_b[i], vi_b[i], vi_b[j]))
            f_bot_b.material_index = 1
            f_bot_out = bm.faces.new((vo_f[j], vo_f[i], vo_b[i], vo_b[j]))
            f_bot_out.material_index = 2
            continue

        # Corridor-facing wall (-Y normal)
        f1 = bm.faces.new((vo_f[i], vo_f[j], vi_f[j], vi_f[i]))
        f1.material_index = 0
        # Cockpit-facing rear bulkhead (+Y normal)
        f2 = bm.faces.new((vo_b[j], vo_b[i], vi_b[i], vi_b[j]))
        f2.material_index = 1
        # Inner doorway jamb (facing inward into doorway)
        f3 = bm.faces.new((vi_f[i], vi_f[j], vi_b[j], vi_b[i]))
        f3.material_index = 2
        # Outer rim closure
        f4 = bm.faces.new((vo_f[j], vo_f[i], vo_b[i], vo_b[j]))
        f4.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_name)
    for m in (mat_corridor, mat_cockpit, mat_jamb):
        if m is not None:
            obj.data.materials.append(m)
    return obj


def build_cockpit_shell_and_canopy(col_name="Falcon_Shell",
                                   mat_in=None, mat_out=None, mat_floor=None,
                                   mat_mullion=None, mat_glass=None):
    """
    Builds:
      1. Rear cockpit cabin (Y=2.12..3.68) with flat walkable floor at Z = 0.0.
      2. Forward tapered conical canopy (Y=3.68..5.60) matching Blueprint Elevation BB & CC:
         - Floor stays DEAD FLAT at Z = 0.0 all the way forward under pilot seats & pedals to Y = 5.12!
         - Angled chin bevel rises cleanly from Y = 5.12 (Z = 0.0) up to the circular nose ring!
         - ZERO flat horizontal plate overlapping the nose viewport radial spokes!
         - Circular nose glass ring & 8 radial spokes align vertex-for-vertex with the canopy ribs!
    """
    # 1. Rear cockpit cabin (Y=2.12 to Y=3.68)
    prof_in  = cockpit_rear_profile_2d(1.0, 1.0, 0.0)
    prof_out = cockpit_rear_profile_2d(1.11, 1.08, -0.04)
    rings_in = [
        [Vector((x, 2.12, z)) for x, z in prof_in],
        [Vector((x, 3.68, z)) for x, z in prof_in],
    ]
    rings_out = [
        [Vector((x, 2.12, z)) for x, z in prof_out],
        [Vector((x, 3.68, z)) for x, z in prof_out],
    ]
    rear_obj = build_loft_tube(
        "Cockpit_Rear_Shell", rings_in, rings_out, col_name=col_name,
        mat_in=mat_in, mat_out=mat_out, mat_floor=mat_floor, cap_ends=(False, False)
    )

    # 2. Forward Tapered Conical Cockpit & Faceted Canopy (Y=3.68 to Y=5.60)
    Z_NOSE_C = 1.24
    R_NOSE_IN = 0.56
    R_NOSE_OUT = 0.66
    nose_in  = cockpit_nose_profile_2d(radius=R_NOSE_IN, z_center=Z_NOSE_C)
    nose_out = cockpit_nose_profile_2d(radius=R_NOSE_OUT, z_center=Z_NOSE_C)

    def nose_y(z):
        return 5.60 - (z - Z_NOSE_C) * 0.14

    r0_in  = [Vector((x, 3.68, z)) for x, z in prof_in]
    r0_out = [Vector((x, 3.68, z)) for x, z in prof_out]
    r1_in  = [Vector((x, nose_y(z), z)) for x, z in nose_in]
    r1_out = [Vector((x, nose_y(z) + 0.05, z)) for x, z in nose_out]

    # Station rm (t = 0.44, Y ~ 4.52): mid-canopy ring where solid roof spine ends & overhead glass begins.
    # Station rc (t = 0.74, Y ~ 5.10): forward chin bend where DEAD-FLAT cockpit floor ends and angled lower nose chin rises!
    # For canopy window vertices i=2..13, rm and rc lie EXACTLY along the straight cone r0 -> r1!
    # For lower hull/floor vertices i in (0, 1, 14, 15), Z stays flat at Z=0 (i=0,15) and gentle cant (i=1,14)!
    t_mid  = 0.44
    t_chin = 0.74
    rm_in  = [r0_in[i].lerp(r1_in[i], t_mid) for i in range(16)]
    rm_out = [r0_out[i].lerp(r1_out[i], t_mid) for i in range(16)]
    rc_in  = [r0_in[i].lerp(r1_in[i], t_chin) for i in range(16)]
    rc_out = [r0_out[i].lerp(r1_out[i], t_chin) for i in range(16)]

    # Enforce DEAD-FLAT walkable floor (Z=0.0) & clean lower chin contour (Blueprint Elevation BB!)
    # Station rm (Y = 4.54):
    rm_in[0]   = Vector((+0.78, 4.54, 0.00))
    rm_in[15]  = Vector((-0.78, 4.54, 0.00))
    rm_in[1]   = Vector((+1.04, 4.54, 0.39))
    rm_in[14]  = Vector((-1.04, 4.54, 0.39))
    rm_out[0]  = Vector((+0.88, 4.54, -0.05))
    rm_out[15] = Vector((-0.88, 4.54, -0.05))
    rm_out[1]  = Vector((+1.16, 4.54, 0.36))
    rm_out[14] = Vector((-1.16, 4.54, 0.36))

    # Station rc (Y = 5.12 — under the forward dashboard footwells!):
    rc_in[0]   = Vector((+0.52, 5.12, 0.00))
    rc_in[15]  = Vector((-0.52, 5.12, 0.00))
    rc_in[1]   = Vector((+0.80, 5.12, 0.44))
    rc_in[14]  = Vector((-0.80, 5.12, 0.44))
    rc_out[0]  = Vector((+0.62, 5.12, -0.05))
    rc_out[15] = Vector((-0.62, 5.12, -0.05))
    rc_out[1]  = Vector((+0.92, 5.12, 0.41))
    rc_out[14] = Vector((-0.92, 5.12, 0.41))

    glass_edges_aft  = {2, 3, 4, 5, 9, 10, 11, 12}           # wide side windows; top 6,7,8 solid roof spine for overhead console!
    glass_edges_fore = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12}  # full upper + side panoramic glass to nose ring!

    bm_solid = bmesh.new()
    bm_mull  = bmesh.new()
    bm_glass = bmesh.new()

    def add_thick_quad(bm, a0, a1, b1, b0, oa0, oa1, ob1, ob0, mat_i=0, mat_o=1):
        """Adds a thick hull plate with INWARD interior normal on vi and OUTWARD normal on vo."""
        vi = [bm.verts.new(p) for p in (a0, a1, b1, b0)]
        vo = [bm.verts.new(p) for p in (oa0, oa1, ob1, ob0)]
        # a0->a1 is CCW (+Z at right wall), a0->b0 is +Y => (a0,a1,b1,b0) has normal INWARD (-X / +Z on floor)!
        f_in = bm.faces.new((vi[0], vi[1], vi[2], vi[3]))
        f_in.material_index = mat_i
        f_out = bm.faces.new((vo[0], vo[3], vo[2], vo[1]))
        f_out.material_index = mat_o
        for k in range(4):
            kn = (k + 1) % 4
            fe = bm.faces.new((vi[kn], vi[k], vo[k], vo[kn]))
            fe.material_index = mat_o

    def add_beam_box(bm, p0, p1, radial_out, w=0.045, d=0.075, mat_idx=0):
        """Adds a crisp structural mullion beam along p0->p1 with clean outward normals."""
        axis = (p1 - p0)
        if axis.length < 1e-4:
            return
        axis.normalize()
        ro = radial_out.normalized()
        side = axis.cross(ro)
        if side.length < 1e-4:
            side = Vector((1, 0, 0))
        else:
            side.normalize()
        ro = side.cross(axis).normalized()
        hw = side * (w * 0.5)
        c0 = [p0 - hw, p0 + hw, p0 + hw + ro * d, p0 - hw + ro * d]
        c1 = [p1 - hw, p1 + hw, p1 + hw + ro * d, p1 - hw + ro * d]
        v0 = [bm.verts.new(p) for p in c0]
        v1 = [bm.verts.new(p) for p in c1]
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((v0[k], v0[kn], v1[kn], v1[k]))
            f.material_index = mat_idx
        bm.faces.new((v0[3], v0[2], v0[1], v0[0])).material_index = mat_idx
        bm.faces.new((v1[0], v1[1], v1[2], v1[3])).material_index = mat_idx

    # Build 3 axial segments: (r0->rm), (rm->rc), (rc->r1)
    # Note: glass panes for fore canopy run cleanly rm -> r1 as single crisp quads (no extra seam at rc!),
    # while solid lower hull & floor plates follow r0 -> rm -> rc -> r1 for the flat floor + chin bend!
    for seg_idx, (sa_in, sa_out, sb_in, sb_out, g_set, emit_glass) in enumerate([
        (r0_in, r0_out, rm_in, rm_out, glass_edges_aft,  True),
        (rm_in, rm_out, rc_in, rc_out, glass_edges_fore, False),
        (rc_in, rc_out, r1_in, r1_out, glass_edges_fore, False),
    ]):
        for i in range(15):
            if i in g_set:
                if emit_glass:
                    ga0 = sa_in[i].lerp(sa_out[i], 0.45)
                    ga1 = sa_in[i+1].lerp(sa_out[i+1], 0.45)
                    gb1 = sb_in[i+1].lerp(sb_out[i+1], 0.45)
                    gb0 = sb_in[i].lerp(sb_out[i], 0.45)
                    gv = [bm_glass.verts.new(p) for p in (ga0, ga1, gb1, gb0)]
                    bm_glass.faces.new(gv)
            else:
                add_thick_quad(
                    bm_solid,
                    sa_in[i], sa_in[i+1], sb_in[i+1], sb_in[i],
                    sa_out[i], sa_out[i+1], sb_out[i+1], sb_out[i],
                    mat_i=0, mat_o=1
                )

        # Flat forward floor / angled front chin belly plate (edge 15 -> 0)
        mat_bottom = 2 if seg_idx < 2 else 0  # floor deck up to rc, lower nose inner wall from rc->r1
        add_thick_quad(
            bm_solid,
            sa_in[15], sa_in[0], sb_in[0], sb_in[15],
            sa_out[15], sa_out[0], sb_out[0], sb_out[15],
            mat_i=mat_bottom, mat_o=1
        )

    # Single clean glass quads for fore canopy (rm -> r1)
    for i in glass_edges_fore:
        ga0 = rm_in[i].lerp(rm_out[i], 0.45)
        ga1 = rm_in[i+1].lerp(rm_out[i+1], 0.45)
        gb1 = r1_in[i+1].lerp(r1_out[i+1], 0.45)
        gb0 = r1_in[i].lerp(r1_out[i], 0.45)
        gv = [bm_glass.verts.new(p) for p in (ga0, ga1, gb1, gb0)]
        bm_glass.faces.new(gv)

    # Radial canopy mullions running straight from r0 -> r1 along all window ribs!
    for i in range(2, 14):
        out_dir = ((r0_out[i] - r0_in[i]) + (r1_out[i] - r1_in[i])) * 0.5
        w_mull = 0.056 if i in (2, 6, 9, 13) else 0.040
        add_beam_box(bm_mull, r0_in[i], r1_in[i], out_dir, w=w_mull, d=0.095)

    # Circumferential frame ribs: Canopy aft arch (r0), mid-canopy mullion ring (rm), and circular nose ring (r1)
    for ring_in, ring_out, thick_w, thick_d, idxs in [
        (r0_in, r0_out, 0.088, 0.120, range(16)),
        (rm_in, rm_out, 0.048, 0.085, range(2, 13)),   # mid-ring spans windows cleanly without blocking floor
        (r1_in, r1_out, 0.068, 0.110, range(16)),
    ]:
        for i in idxs:
            j = (i + 1) % 16
            out_dir = ((ring_out[i] - ring_in[i]) + (ring_out[j] - ring_in[j])) * 0.5
            add_beam_box(bm_mull, ring_in[i], ring_in[j], out_dir, w=thick_w, d=thick_d)

    # Iconic Circular Front Nose Glass, Bullseye Inner Ring & 8 Aligned Radial Spokes (Elevation CC!)
    # Angles 22.5 + k*45 deg align VERTEX-FOR-VERTEX with r1_in indices (4, 6, 9, 11, 13, 15, 0, 2)!
    nose_center = Vector((0.0, nose_y(Z_NOSE_C) + 0.025, Z_NOSE_C))
    inner_r = 0.235
    outer_r = R_NOSE_IN + 0.01
    nose_segs = 16
    inner_ring = []
    outer_ring = []
    for k in range(nose_segs):
        a = math.radians(22.5 + k * (360.0 / nose_segs))
        xi, zi = inner_r * math.cos(a), Z_NOSE_C + inner_r * math.sin(a)
        xo, zo = outer_r * math.cos(a), Z_NOSE_C + outer_r * math.sin(a)
        inner_ring.append(Vector((xi, nose_y(zi) + 0.015, zi)))
        outer_ring.append(Vector((xo, nose_y(zo) + 0.015, zo)))

    for k in range(nose_segs):
        kn = (k + 1) % nose_segs
        # Inner circular bullseye frame
        add_beam_box(bm_mull, inner_ring[k], inner_ring[kn], Vector((0, 1, 0)), w=0.032, d=0.055)
        # 8 iconic radial spokes aligned cleanly with the canopy ribs!
        if k % 2 == 0:
            add_beam_box(bm_mull, inner_ring[k], outer_ring[k], Vector((0, 1, 0)), w=0.030, d=0.054)

    # Full unobstructed circular nose glass disc (lower rim meets sculpted glare-shield cleanly in Stage 3!)
    v_c = bm_glass.verts.new(nose_center + Vector((0, 0.02, 0)))
    v_o = [bm_glass.verts.new(p + Vector((0, 0.025, 0))) for p in outer_ring]
    for k in range(nose_segs):
        bm_glass.faces.new((v_c, v_o[(k + 1) % nose_segs], v_o[k]))

    # Convert BMs to objects
    mesh_s = bpy.data.meshes.new("Cockpit_Nose_Solid")
    bm_solid.to_mesh(mesh_s); bm_solid.free()
    obj_s = bpy.data.objects.new("Cockpit_Nose_Solid", mesh_s)
    link_obj(obj_s, col_name)
    for m in (mat_in, mat_out, mat_floor):
        if m:
            obj_s.data.materials.append(m)

    obj_m = create_mesh_obj("Cockpit_Canopy_Mullions", bm_mull, col_name=col_name, mat=mat_mullion, recalc_normals=True)
    obj_g = create_mesh_obj("Cockpit_Canopy_Glass", bm_glass, col_name=col_name, mat=mat_glass, recalc_normals=False)
    return rear_obj, obj_s, obj_m, obj_g


def build_stage1(render_preview=True):
    clear_scene()
    mats = init_shared_materials()

    # 1. Hallway Shell (Angled 60-deg Corridor Elbow + Straight Vestibule to Cockpit Bulkhead)
    prof_in  = corridor_profile_2d(radius=1.28, z_center=1.04, floor_z=0.0, arc_steps=18)
    prof_out = corridor_profile_2d(radius=1.44, z_center=1.04, floor_z=-0.08, arc_steps=18)

    pivot = (0.0, -0.45)
    bend_deg = 60.0
    bend_rad = math.radians(bend_deg)
    arm_len = 2.75
    arm_start = (
        pivot[0] - math.sin(bend_rad) * arm_len,
        pivot[1] - math.cos(bend_rad) * arm_len
    )
    miter_rad = -math.radians(bend_deg * 0.5)
    miter_scale = 1.0 / math.cos(bend_rad * 0.5)

    rings_in = [
        transform_profile_3d(prof_in, arm_start, -bend_rad, 1.0),
        transform_profile_3d(prof_in, pivot,     miter_rad, miter_scale),
        transform_profile_3d(prof_in, (0.0, 1.85), 0.0, 1.0),
    ]
    rings_out = [
        transform_profile_3d(prof_out, arm_start, -bend_rad, 1.0),
        transform_profile_3d(prof_out, pivot,     miter_rad, miter_scale),
        transform_profile_3d(prof_out, (0.0, 1.85), 0.0, 1.0),
    ]

    build_loft_tube(
        "Hallway_Shell", rings_in, rings_out, col_name="Falcon_Shell",
        mat_in=mats["MF_Corridor_Wall"], mat_out=mats["MF_Outer_Hull"], mat_floor=mats["MF_Floor_Deck"],
        cap_ends=(True, False)
    )

    # 2. Trapezoidal Cockpit Bulkhead Doorway
    build_bulkhead_doorway(
        "Cockpit_Bulkhead_Doorway", y_corridor=1.85, y_cockpit=2.12,
        col_name="Falcon_Shell",
        mat_corridor=mats["MF_Corridor_Wall"], mat_cockpit=mats["MF_Cockpit_Wall"], mat_jamb=mats["MF_Bulkhead_Steel"]
    )

    # 3. Cockpit Rear Cabin + Forward Tapered Conical Canopy + Mullions + Glass
    build_cockpit_shell_and_canopy(
        col_name="Falcon_Shell",
        mat_in=mats["MF_Cockpit_Wall"], mat_out=mats["MF_Outer_Hull"], mat_floor=mats["MF_Floor_Deck"],
        mat_mullion=mats["MF_Canopy_Frame"], mat_glass=mats["MF_Canopy_Glass"]
    )

    # Setup scene defaults & base world
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720

    world = bpy.data.worlds.new("FalconWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.03, 0.11, 0.28, 1.0)
    bg.inputs["Strength"].default_value = 1.8

    if render_preview:
        def add_light(name, ltype, loc, rot_deg, energy, color, size=1.0):
            ld = bpy.data.lights.new(name, type=ltype)
            ld.energy = energy
            ld.color = color
            if ltype == 'AREA':
                ld.size = size
            lo = bpy.data.objects.new(name, ld)
            lo.location = loc
            lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
            link_obj(lo, "Lights")
            return lo

        add_light("Key_Hyperspace_Front", 'AREA', (0.0, 6.2, 1.3), (-90, 0, 0), 420, (0.45, 0.78, 1.0), size=2.2)
        add_light("Hallway_Fill",         'AREA', (0.0, 0.6, 2.15), (0, 0, 0), 75,  (1.0, 0.94, 0.84), size=1.2)
        add_light("Cockpit_Fill",         'AREA', (0.0, 3.3, 2.10), (0, 0, 0), 90,  (0.70, 0.86, 1.0), size=1.4)

        cam_data = bpy.data.cameras.new("Cam_Hallway_Hero")
        cam_data.lens = 22.0
        cam_obj = bpy.data.objects.new("Cam_Hallway_Hero", cam_data)
        cam_obj.location = (0.0, -0.32, 1.58)
        direction = Vector((0.0, 5.2, 1.22)) - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(cam_obj, "Cameras")
        scene.camera = cam_obj

        out_path = os.path.join(RENDERS_DIR, "01_blockout_shell.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLENDER_DIR, "millennium_falcon_cockpit.blend"))
        print("Stage 1 complete! Rendered:", out_path)


if __name__ == "__main__":
    build_stage1(render_preview=True)
