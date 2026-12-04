"""
Stage 2: Iconic Millennium Falcon Padded Corridor Ribs, 3D Pillowed Quilted Cushions,
Baffled Ceiling Light Trough, Contoured Doorway Bulkhead & Recessed Keypad Console,
Outer Elbow Mechanical Valve/Gauge/Hatch Alcove, and Framed Industrial Floor Grating.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix

PROJECT_DIR = r"C:\Users\paque\.gemini\antigravity\scratch\millennium-falcon-hyperspace-ar"
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders")
BLENDER_DIR = os.path.join(PROJECT_DIR, "blender")
BLEND_PATH  = os.path.join(BLENDER_DIR, "millennium_falcon_cockpit.blend")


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
    raise KeyError(f"Material {name} not initialized! Run Stage 1 init_shared_materials first.")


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


def local_to_segment(x, s, z, seg_origin, seg_yaw):
    c = math.cos(seg_yaw)
    s_sin = math.sin(seg_yaw)
    wx = seg_origin[0] + x * c - s * s_sin
    wy = seg_origin[1] + x * s_sin + s * c
    return Vector((wx, wy, z))


def add_box_in_seg(bm, x0, x1, s0, s1, z0, z1, seg_origin=(0.0, 0.0), seg_yaw=0.0, mat_idx=0):
    corners = [
        (x0, s0, z0), (x1, s0, z0), (x1, s1, z0), (x0, s1, z0),
        (x0, s0, z1), (x1, s0, z1), (x1, s1, z1), (x0, s1, z1),
    ]
    v = [bm.verts.new(local_to_segment(x, s, z, seg_origin, seg_yaw)) for (x, s, z) in corners]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (1, 2, 6, 5), (3, 0, 4, 7),
    ]
    for fidx in faces:
        f = bm.faces.new(tuple(v[i] for i in fidx))
        f.material_index = mat_idx


def add_world_box(bm, x0, x1, y0, y1, z0, z1, mat_idx=0):
    add_box_in_seg(bm, x0, x1, y0, y1, z0, z1, (0.0, 0.0), 0.0, mat_idx=mat_idx)


def add_world_cylinder(bm, p0, p1, radius, sides=8, mat_idx=0):
    p0 = Vector(p0)
    p1 = Vector(p1)
    axis = p1 - p0
    if axis.length < 1e-5:
        return
    axis.normalize()
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    w = axis.cross(u).normalized()
    r0, r1 = [], []
    for k in range(sides):
        a = (k / sides) * math.tau
        off = (u * math.cos(a) + w * math.sin(a)) * radius
        r0.append(bm.verts.new(p0 + off))
        r1.append(bm.verts.new(p1 + off))
    for k in range(sides):
        kn = (k + 1) % sides
        f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
        f.material_index = mat_idx
    bm.faces.new(tuple(reversed(r0))).material_index = mat_idx
    bm.faces.new(tuple(r1)).material_index = mat_idx


def add_arc_extrusion(bm, r_inner, r_outer, z_center, a0_deg, a1_deg, s0, s1,
                      seg_origin, seg_yaw, steps=12, bevel_s=0.0, mat_idx=0):
    """Builds a curved arch band hugging the circular corridor wall."""
    a0 = math.radians(a0_deg)
    a1 = math.radians(a1_deg)
    if bevel_s > 0.001 and (s1 - s0) > 2.2 * bevel_s:
        prof_sr = [
            (s0,           r_outer),
            (s1,           r_outer),
            (s1,           r_inner + bevel_s * 0.55),
            (s1 - bevel_s, r_inner),
            (s0 + bevel_s, r_inner),
            (s0,           r_inner + bevel_s * 0.55),
        ]
    else:
        prof_sr = [
            (s0, r_outer),
            (s1, r_outer),
            (s1, r_inner),
            (s0, r_inner),
        ]

    n_p = len(prof_sr)
    rings = []
    for i in range(steps + 1):
        t = i / steps
        ang = a0 + t * (a1 - a0)
        ca, sa = math.cos(ang), math.sin(ang)
        ring = []
        for s_val, r_val in prof_sr:
            x_val = r_val * ca
            z_val = z_center + r_val * sa
            ring.append(bm.verts.new(local_to_segment(x_val, s_val, z_val, seg_origin, seg_yaw)))
        rings.append(ring)

    for i in range(steps):
        for k in range(n_p):
            kn = (k + 1) % n_p
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i+1][kn], rings[i+1][k]))
            f.material_index = mat_idx

    bm.faces.new(tuple(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(tuple(rings[-1])).material_index = mat_idx


def add_quilted_pad(bm, r_inner, r_outer, z_center, a0_deg, a1_deg, s0, s1,
                    seg_origin, seg_yaw, mat_idx=0):
    """
    True 3D pillowed/quilted corridor vinyl bolster beveled on ALL FOUR edges
    (front/back along s AND top/bottom along angle a) with a plump crowned inner cushion face!
    Produces unmistakable Millennium Falcon quilted cushion highlights AND crisp anime ink edges!
    """
    bev_s = min(0.022, (s1 - s0) * 0.22)
    bev_a = min(1.8, (a1_deg - a0_deg) * 0.20)
    r_mid = r_inner + 0.024
    r_crown = r_inner - 0.008  # slight central pillow puff!

    # 3 concentric rings from back wall -> chamfer shoulder -> crowned face
    # Ring 0 (back against wall): full (a0..a1, s0..s1) at r_outer
    # Ring 1 (sidewall shoulder): full (a0..a1, s0..s1) at r_mid
    # Ring 2 (plush front bevel perimeter): inset (a0+bev_a..a1-bev_a, s0+bev_s..s1-bev_s) at r_inner
    # Center ridge line along mid-angle at r_crown for authentic pillowed roundness!
    def pt(a_deg, s_val, r_val):
        a = math.radians(a_deg)
        return bm.verts.new(local_to_segment(r_val * math.cos(a), s_val, z_center + r_val * math.sin(a), seg_origin, seg_yaw))

    a_mid = 0.5 * (a0_deg + a1_deg)
    # 6 perimeter vertices per loop: (a0,s0), (a_mid,s0), (a1,s0), (a1,s1), (a_mid,s1), (a0,s1)
    def make_loop(a_lo, a_hi, s_lo, s_hi, r_edge, r_mid_ang):
        return [
            pt(a_lo,  s_lo, r_edge),
            pt(a_mid, s_lo, r_mid_ang),
            pt(a_hi,  s_lo, r_edge),
            pt(a_hi,  s_hi, r_edge),
            pt(a_mid, s_hi, r_mid_ang),
            pt(a_lo,  s_hi, r_edge),
        ]

    l0 = make_loop(a0_deg, a1_deg, s0, s1, r_outer, r_outer)
    l1 = make_loop(a0_deg, a1_deg, s0, s1, r_mid, r_mid - 0.004)
    l2 = make_loop(a0_deg + bev_a, a1_deg - bev_a, s0 + bev_s, s1 - bev_s, r_inner, r_crown)

    n = 6
    for la, lb in ((l0, l1), (l1, l2)):
        for k in range(n):
            kn = (k + 1) % n
            f = bm.faces.new((la[k], la[kn], lb[kn], lb[k]))
            f.material_index = mat_idx

    # Crowned pillow front split cleanly into 2 curved quads along the center bolster crest!
    bm.faces.new((l2[0], l2[1], l2[4], l2[5])).material_index = mat_idx
    bm.faces.new((l2[1], l2[2], l2[3], l2[4])).material_index = mat_idx
    # Back cap
    bm.faces.new((l0[5], l0[4], l0[1], l0[0])).material_index = mat_idx
    bm.faces.new((l0[4], l0[3], l0[2], l0[1])).material_index = mat_idx


def add_corridor_pipe(bm, r_wall, z_center, ang_deg, s0, s1, pipe_r,
                      seg_origin, seg_yaw, sides=8, mat_idx=0):
    ang = math.radians(ang_deg)
    cx = r_wall * math.cos(ang)
    cz = z_center + r_wall * math.sin(ang)
    rings = []
    for sv in (s0, s1):
        ring = []
        for k in range(sides):
            pa = (k / sides) * math.tau
            px = cx + pipe_r * math.cos(pa)
            pz = cz + pipe_r * math.sin(pa)
            ring.append(bm.verts.new(local_to_segment(px, sv, pz, seg_origin, seg_yaw)))
        rings.append(ring)
    for k in range(sides):
        kn = (k + 1) % sides
        f = bm.faces.new((rings[0][k], rings[1][k], rings[1][kn], rings[0][kn]))
        f.material_index = mat_idx
    bm.faces.new(tuple(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(tuple(rings[1])).material_index = mat_idx


def add_ceiling_trough_section(bm_trim, bm_steel, bm_lights, s_a, s_b, seg_origin, seg_yaw, R_WALL=1.275, Z_C=1.04):
    """
    Builds a richly detailed Millennium Falcon overhead ceiling spine light trough with:
      - Recessed dark metal side channels (MF_Dark_Metal)
      - Bright continuous cool-white light diffuser (MF_Light_Cool)
      - Crisp transverse metallic cross-baffles every ~0.15m (MF_Bulkhead_Steel)!
    Eliminates any bare/flat ceiling polygons!
    """
    if s_b - s_a < 0.14:
        return
    # Outer dark housing rails framing the light spine (78..102 deg)
    for rail_a0, rail_a1 in [(78.0, 81.5), (98.5, 102.0)]:
        add_arc_extrusion(
            bm_trim, r_inner=R_WALL - 0.068, r_outer=R_WALL + 0.005, z_center=Z_C,
            a0_deg=rail_a0, a1_deg=rail_a1, s0=s_a + 0.01, s1=s_b - 0.01,
            seg_origin=seg_origin, seg_yaw=seg_yaw, steps=2, mat_idx=0
        )
    # Recessed dark ceiling backing plate
    add_arc_extrusion(
        bm_trim, r_inner=R_WALL - 0.025, r_outer=R_WALL + 0.005, z_center=Z_C,
        a0_deg=81.0, a1_deg=99.0, s0=s_a + 0.01, s1=s_b - 0.01,
        seg_origin=seg_origin, seg_yaw=seg_yaw, steps=3, mat_idx=0
    )
    # Glowing recessed frosted diffuser panel
    add_arc_extrusion(
        bm_lights, r_inner=R_WALL - 0.042, r_outer=R_WALL - 0.024, z_center=Z_C,
        a0_deg=82.2, a1_deg=97.8, s0=s_a + 0.03, s1=s_b - 0.03,
        seg_origin=seg_origin, seg_yaw=seg_yaw, steps=3, mat_idx=1  # MF_Light_Cool
    )
    # Crisp transverse mechanical cross-baffles every ~0.15 m!
    n_baffles = max(2, int((s_b - s_a) / 0.15))
    for k in range(n_baffles + 1):
        sb = s_a + 0.035 + (k / max(1, n_baffles)) * (s_b - s_a - 0.07)
        add_arc_extrusion(
            bm_steel, r_inner=R_WALL - 0.070, r_outer=R_WALL - 0.040, z_center=Z_C,
            a0_deg=81.2, a1_deg=98.8, s0=sb - 0.010, s1=sb + 0.010,
            seg_origin=seg_origin, seg_yaw=seg_yaw, steps=3, mat_idx=0
        )


def populate_corridor_segment(bm_ribs, bm_steel, bm_chrome, bm_pads, bm_trim, bm_lights, bm_floor,
                              seg_origin, seg_yaw, s_ribs, s_bays, s_floor_range):
    """Populates one straight corridor segment with riveted C-ribs, 3D quilted pads, light boxes, pipes & grates."""
    R_WALL = 1.275
    Z_C    = 1.04

    # 1. Structural steel ring ribs with recessed dark spine & riveted/bolted steel gusset flange plates!
    flange_angles = [-34.0, 4.0, 34.0, 62.0, 118.0, 146.0, 176.0, 214.0]
    for s_rib in s_ribs:
        add_arc_extrusion(
            bm_ribs, r_inner=R_WALL - 0.105, r_outer=R_WALL + 0.015, z_center=Z_C,
            a0_deg=-52.0, a1_deg=232.0, s0=s_rib - 0.056, s1=s_rib + 0.056,
            seg_origin=seg_origin, seg_yaw=seg_yaw, steps=22, bevel_s=0.014, mat_idx=0
        )
        # Inner dark metal accent channel along rib spine
        add_arc_extrusion(
            bm_trim, r_inner=R_WALL - 0.118, r_outer=R_WALL - 0.095, z_center=Z_C,
            a0_deg=-50.0, a1_deg=230.0, s0=s_rib - 0.020, s1=s_rib + 0.020,
            seg_origin=seg_origin, seg_yaw=seg_yaw, steps=22, bevel_s=0.0, mat_idx=0
        )
        # Raised riveted/bolted steel flange gusset plates + twin chrome bolts!
        for fa in flange_angles:
            add_arc_extrusion(
                bm_steel, r_inner=R_WALL - 0.124, r_outer=R_WALL - 0.098, z_center=Z_C,
                a0_deg=fa - 3.2, a1_deg=fa + 3.2, s0=s_rib - 0.044, s1=s_rib + 0.044,
                seg_origin=seg_origin, seg_yaw=seg_yaw, steps=2, mat_idx=0
            )
            # Twin chrome hex bolts on flange face
            a_r = math.radians(fa)
            for ds_b in (-0.026, +0.026):
                p_in = local_to_segment((R_WALL - 0.129) * math.cos(a_r), s_rib + ds_b,
                                        Z_C + (R_WALL - 0.129) * math.sin(a_r), seg_origin, seg_yaw)
                p_out = local_to_segment((R_WALL - 0.120) * math.cos(a_r), s_rib + ds_b,
                                         Z_C + (R_WALL - 0.120) * math.sin(a_r), seg_origin, seg_yaw)
                add_world_cylinder(bm_chrome, p_in, p_out, 0.008, sides=6, mat_idx=0)

    # 2. Iconic 3D Quilted Padded Wall Cushions, Louvered Light Boxes, Baffled Ceiling Spine & Lower Pipes!
    for (s_a, s_b) in s_bays:
        bay_len = s_b - s_a
        if bay_len < 0.24:
            continue

        # Recessed dark crease backing behind quilted cushion zones (gives crisp shadow lines between bolsters!)
        for (ba0, ba1) in [(-17.0, 19.5), (45.0, 79.0), (101.0, 135.0), (160.5, 197.0)]:
            add_arc_extrusion(
                bm_trim, r_inner=R_WALL - 0.012, r_outer=R_WALL + 0.006, z_center=Z_C,
                a0_deg=ba0, a1_deg=ba1, s0=s_a + 0.01, s1=s_b - 0.01,
                seg_origin=seg_origin, seg_yaw=seg_yaw, steps=4, mat_idx=0
            )

        pad_zones = [
            # Right mid-wall pillows (3 stacked horizontal bolsters)
            (-16.2, -5.0), (-4.0, 7.2), (8.2, 19.0),
            # Right upper curved ceiling pillows
            (45.8, 61.2), (62.4, 77.6),
            # Left upper curved ceiling pillows
            (102.4, 117.6), (118.8, 134.2),
            # Left mid-wall pillows
            (161.0, 171.8), (172.8, 184.0), (185.0, 196.2),
        ]
        n_cols = 2 if bay_len > 0.56 else 1
        col_w = (bay_len - 0.03) / n_cols
        for c_i in range(n_cols):
            cs0 = s_a + 0.015 + c_i * col_w + 0.010
            cs1 = s_a + 0.015 + (c_i + 1) * col_w - 0.010
            for (pa0, pa1) in pad_zones:
                add_quilted_pad(
                    bm_pads, r_inner=R_WALL - 0.074, r_outer=R_WALL - 0.008, z_center=Z_C,
                    a0_deg=pa0, a1_deg=pa1, s0=cs0, s1=cs1,
                    seg_origin=seg_origin, seg_yaw=seg_yaw, mat_idx=0
                )

        # Backlit Shoulder LIGHT BOXES (right: 21..43 deg, left: 137..159 deg)
        for (la0, la1) in [(21.0, 43.0), (137.0, 159.0)]:
            add_arc_extrusion(
                bm_trim, r_inner=R_WALL - 0.052, r_outer=R_WALL + 0.005, z_center=Z_C,
                a0_deg=la0 - 1.4, a1_deg=la1 + 1.4, s0=s_a + 0.035, s1=s_b - 0.035,
                seg_origin=seg_origin, seg_yaw=seg_yaw, steps=4, mat_idx=0
            )
            add_arc_extrusion(
                bm_lights, r_inner=R_WALL - 0.054, r_outer=R_WALL - 0.042, z_center=Z_C,
                a0_deg=la0 + 0.9, a1_deg=la1 - 0.9, s0=s_a + 0.070, s1=s_b - 0.070,
                seg_origin=seg_origin, seg_yaw=seg_yaw, steps=4, mat_idx=0  # MF_Light_Warm
            )
            # 2 crisp horizontal louver grille slats + 1 center vertical divider
            for frac in (0.34, 0.66):
                la_mid = la0 + frac * (la1 - la0)
                add_arc_extrusion(
                    bm_trim, r_inner=R_WALL - 0.066, r_outer=R_WALL - 0.048, z_center=Z_C,
                    a0_deg=la_mid - 0.9, a1_deg=la_mid + 0.9, s0=s_a + 0.055, s1=s_b - 0.055,
                    seg_origin=seg_origin, seg_yaw=seg_yaw, steps=2, mat_idx=0
                )
            s_mid = 0.5 * (s_a + s_b)
            add_arc_extrusion(
                bm_trim, r_inner=R_WALL - 0.064, r_outer=R_WALL - 0.048, z_center=Z_C,
                a0_deg=la0, a1_deg=la1, s0=s_mid - 0.010, s1=s_mid + 0.010,
                seg_origin=seg_origin, seg_yaw=seg_yaw, steps=3, mat_idx=0
            )

        # Baffled Ceiling Spine Light Trough!
        add_ceiling_trough_section(bm_trim, bm_steel, bm_lights, s_a, s_b, seg_origin, seg_yaw, R_WALL, Z_C)

        # Lower Tech Skirting, Dual Hydraulic Conduit Pipes & Clamp Collars!
        for idx_p, side_ang in enumerate((-38.0, -26.0, 206.0, 218.0)):
            target_bm = bm_chrome if (idx_p % 2 == 1) else bm_trim
            add_corridor_pipe(
                target_bm, r_wall=R_WALL - 0.058, z_center=Z_C, ang_deg=side_ang,
                s0=s_a - 0.02, s1=s_b + 0.02, pipe_r=0.022,
                seg_origin=seg_origin, seg_yaw=seg_yaw, sides=8, mat_idx=0
            )
            # Pipe clamp collar at bay midpoint
            s_m = 0.5 * (s_a + s_b)
            add_corridor_pipe(
                bm_steel, r_wall=R_WALL - 0.058, z_center=Z_C, ang_deg=side_ang,
                s0=s_m - 0.018, s1=s_m + 0.018, pipe_r=0.030,
                seg_origin=seg_origin, seg_yaw=seg_yaw, sides=8, mat_idx=0
            )

        # Lower armored kick panels below pipes
        for (ka0, ka1) in [(-52.0, -42.0), (222.0, 232.0)]:
            add_arc_extrusion(
                bm_steel, r_inner=R_WALL - 0.065, r_outer=R_WALL + 0.005, z_center=Z_C,
                a0_deg=ka0, a1_deg=ka1, s0=s_a + 0.02, s1=s_b - 0.02,
                seg_origin=seg_origin, seg_yaw=seg_yaw, steps=2, bevel_s=0.010, mat_idx=0
            )

    # 3. Refined Framed Modular Floor Grating, Side Curbs & Visible Under-Grate Pipes!
    sf0, sf1 = s_floor_range
    # Stepped beveled side kick-curbs along both floor edges
    for sx_sign in (-1.0, 1.0):
        x_in = sx_sign * 0.57
        x_out = sx_sign * 0.76
        add_box_in_seg(bm_trim, min(x_in, x_out), max(x_in, x_out), sf0, sf1, 0.000, 0.042, seg_origin, seg_yaw)
        x_cap_in = sx_sign * 0.62
        add_box_in_seg(bm_steel, min(x_cap_in, x_out), max(x_cap_in, x_out), sf0, sf1, 0.042, 0.056, seg_origin, seg_yaw)

    # Visible under-grate dark steel & chrome pipes running in recessed sub-floor channel (Z=0.006..0.016)!
    for px_idx, px in enumerate((-0.40, -0.14, 0.14, 0.40)):
        p_bm = bm_chrome if (px_idx in (1, 2)) else bm_trim
        p0 = local_to_segment(px, sf0 + 0.02, 0.009, seg_origin, seg_yaw)
        p1 = local_to_segment(px, sf1 - 0.02, 0.009, seg_origin, seg_yaw)
        add_world_cylinder(p_bm, p0, p1, 0.010, sides=6, mat_idx=0)

    # Framed modular floor grate longitudinal border rails & bolted center spine
    for rx, hw in [(-0.555, 0.024), (-0.28, 0.018), (0.00, 0.022), (0.28, 0.018), (0.555, 0.024)]:
        add_box_in_seg(bm_floor, rx - hw, rx + hw, sf0, sf1, 0.012, 0.025, seg_origin, seg_yaw)

    # Cross floor grate tread bars + heavy module border seams every 4th bar!
    s_cur = sf0 + 0.05
    idx = 0
    while s_cur < sf1 - 0.04:
        is_border = (idx % 4 == 0)
        thick = 0.046 if is_border else 0.018
        z_bot = 0.010 if is_border else 0.016
        z_top = 0.026 if is_border else 0.023
        add_box_in_seg(bm_floor, -0.555, 0.555, s_cur, s_cur + thick, z_bot, z_top, seg_origin, seg_yaw)
        s_cur += 0.132
        idx += 1


def add_contoured_bulkhead_pad(bm_pads, bm_trim, side_sign, z0, z1, y_wall=1.845, depth=0.056):
    """
    Creates a sleek contoured chamfered vinyl wall pad hugging the circular corridor wall
    on the outer edge and running cleanly parallel to the trapezoidal doorway jamb on the inner edge!
    Zero blocky amateur rectangles!
    """
    R_ARC = 1.16  # slightly inset inside the R=1.28 circular corridor shell
    Z_C = 1.04

    def x_inner(z):
        # Parallels trapezoidal doorway jamb + dual conduit pipe clearance (~0.69..0.72)
        if z < 1.14:
            return side_sign * (0.67 + (z / 1.14) * 0.045)
        else:
            return side_sign * (0.715 - ((z - 1.14) / 0.88) * 0.095)

    def x_outer(z):
        dz = z - Z_C
        val = max(0.05, R_ARC * R_ARC - dz * dz)
        return side_sign * (math.sqrt(val) - 0.025)

    z_mid = 0.5 * (z0 + z1)
    # 6-point contoured loop (inner-bot, inner-mid, inner-top, outer-top, outer-mid, outer-bot)
    pts_back = [
        (x_inner(z0), z0), (x_inner(z_mid), z_mid), (x_inner(z1), z1),
        (x_outer(z1), z1), (x_outer(z_mid), z_mid), (x_outer(z0), z0),
    ]
    # Ensure consistent CCW winding on -Y face
    if side_sign < 0:
        pts_back = list(reversed(pts_back))

    # Recessed dark trim backing frame
    v_tb = [bm_trim.verts.new(Vector((x, y_wall + 0.004, z))) for (x, z) in pts_back]
    v_tf = [bm_trim.verts.new(Vector((x, y_wall - 0.012, z))) for (x, z) in pts_back]
    n = len(pts_back)
    for k in range(n):
        kn = (k + 1) % n
        bm_trim.faces.new((v_tb[k], v_tb[kn], v_tf[kn], v_tf[k]))
    bm_trim.faces.new((v_tf[0], v_tf[1], v_tf[4], v_tf[5]))
    bm_trim.faces.new((v_tf[1], v_tf[2], v_tf[3], v_tf[4]))

    # Compute inset chamfered front loop for plump beveled pillow look
    cx = sum(p[0] for p in pts_back) / n
    cz = sum(p[1] for p in pts_back) / n
    inset = 0.018
    pts_front = []
    for (x, z) in pts_back:
        dx = x - cx
        dz = z - cz
        L = math.hypot(dx, dz)
        scale = max(0.2, (L - inset) / max(1e-4, L))
        pts_front.append((cx + dx * scale, cz + dz * scale))

    v0 = [bm_pads.verts.new(Vector((x, y_wall - 0.008, z))) for (x, z) in pts_back]
    v1 = [bm_pads.verts.new(Vector((x, y_wall - depth * 0.60, z))) for (x, z) in pts_back]
    v2 = [bm_pads.verts.new(Vector((x, y_wall - depth, z))) for (x, z) in pts_front]

    for la, lb in ((v0, v1), (v1, v2)):
        for k in range(n):
            kn = (k + 1) % n
            bm_pads.faces.new((la[k], la[kn], lb[kn], lb[k]))
    # Front pillow quads
    bm_pads.faces.new((v2[0], v2[1], v2[4], v2[5]))
    bm_pads.faces.new((v2[1], v2[2], v2[3], v2[4]))
    # Back cap
    bm_pads.faces.new((v0[5], v0[4], v0[1], v0[0]))
    bm_pads.faces.new((v0[4], v0[3], v0[2], v0[1]))


def add_elbow_mechanical_alcove(bm_steel, bm_trim, bm_chrome, bm_console, bm_hazard, bm_leds, bm_screens):
    """
    Builds an authentic Millennium Falcon pipe/valve/gauge alcove + latched service access hatch
    on the outer starboard elbow wall (Y = -0.34..+0.32, X > +1.05) so looking right/behind
    from (0, 0, 0) is packed with rich Star Wars mechanical detail!
    """
    R_WALL = 1.275
    Z_C = 1.04

    # Recessed dark metal service bay frame hugging outer starboard arc (-16..+24 deg, Y = -0.30..+0.30)
    add_arc_extrusion(
        bm_trim, r_inner=R_WALL - 0.048, r_outer=R_WALL + 0.006, z_center=Z_C,
        a0_deg=-16.5, a1_deg=23.5, s0=-0.30, s1=0.30,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=6, mat_idx=0
    )
    # Recessed brushed-steel backing plate
    add_arc_extrusion(
        bm_steel, r_inner=R_WALL - 0.025, r_outer=R_WALL - 0.005, z_center=Z_C,
        a0_deg=-14.5, a1_deg=21.5, s0=-0.27, s1=0.27,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=6, mat_idx=0
    )

    # Lower latched maintenance access hatch (Y = -0.24..+0.08, Z = 0.72..1.06, flush along X ~ 1.21)
    add_world_box(bm_steel, 1.185, 1.245, -0.24, 0.06, 0.74, 1.08, mat_idx=0)
    add_world_box(bm_trim,  1.178, 1.190, -0.22, 0.04, 0.76, 1.06, mat_idx=0)
    # Chrome recessed latch handle & 4 corner fasteners
    add_world_cylinder(bm_chrome, (1.168, -0.15, 0.90), (1.168, -0.02, 0.90), 0.011, sides=6)
    for hy in (-0.15, -0.02):
        add_world_cylinder(bm_chrome, (1.168, hy, 0.90), (1.190, hy, 0.90), 0.008, sides=6)
    for cy in (-0.21, 0.03):
        for cz in (0.78, 1.04):
            add_world_cylinder(bm_chrome, (1.172, cy, cz), (1.192, cy, cz), 0.008, sides=6)

    # Vertical & elbowed hydraulic manifold pipes on aft/fore edges of alcove!
    for py, pr, is_ch in [(0.14, 0.022, True), (0.21, 0.018, False), (-0.25, 0.018, True)]:
        pbm = bm_chrome if is_ch else bm_trim
        add_world_cylinder(pbm, (1.175, py, 0.68), (1.175, py, 1.50), pr, sides=8)
        # Clamp collars
        for cz in (0.84, 1.16, 1.40):
            add_world_cylinder(bm_steel, (1.175, py, cz - 0.016), (1.175, py, cz + 0.016), pr + 0.008, sides=8)
    # Cross manifold header pipe at Z=1.34
    add_world_cylinder(bm_trim, (1.170, -0.25, 1.34), (1.170, 0.22, 1.34), 0.020, sides=8)

    # Two classic spoked industrial pressure valve handwheels!
    for vy, vz, vr, v_bm in [(0.14, 1.12, 0.068, bm_hazard), (0.21, 0.94, 0.054, bm_trim)]:
        # Valve stem sticking inward (-X)
        add_world_cylinder(bm_chrome, (1.115, vy, vz), (1.185, vy, vz), 0.012, sides=6)
        # Octagonal handwheel rim
        segs = 10
        for k in range(segs):
            a0 = (k / segs) * math.tau
            a1 = ((k + 1) / segs) * math.tau
            p0 = Vector((1.115, vy + vr * math.cos(a0), vz + vr * math.sin(a0)))
            p1 = Vector((1.115, vy + vr * math.cos(a1), vz + vr * math.sin(a1)))
            add_world_cylinder(v_bm, p0, p1, 0.009, sides=6)
        # 4 spokes
        for k in range(4):
            a = k * (math.pi * 0.5)
            p_end = Vector((1.115, vy + vr * math.cos(a), vz + vr * math.sin(a)))
            add_world_cylinder(v_bm, (1.115, vy, vz), p_end, 0.006, sides=6)

    # Twin recessed pressure gauge cluster above hatch (Y = -0.22..+0.06, Z = 1.14..1.44)!
    add_world_box(bm_console, 1.155, 1.235, -0.22, 0.06, 1.14, 1.44, mat_idx=0)
    # Two circular pressure gauges with TRUE hollow bezel rings + glowing cyan/amber dial faces + indicator needles!
    for gy, is_cyan in [(-0.15, True), (-0.01, False)]:
        # Glowing dial face sitting cleanly in front of console box (X = 1.148..1.156)
        if is_cyan:
            add_world_cylinder(bm_screens, (1.147, gy, 1.32), (1.157, gy, 1.32), 0.038, sides=12, mat_idx=0)
        else:
            add_world_cylinder(bm_leds, (1.147, gy, 1.32), (1.157, gy, 1.32), 0.038, sides=12, mat_idx=1)
        # True hollow circular outer bezel ring (12-segment perimeter around dial face so dial is 100% visible!)
        segs = 12
        r_in_g, r_out_g = 0.036, 0.049
        ri0, ro0, ri1, ro1 = [], [], [], []
        for k in range(segs):
            a = (k / segs) * math.tau
            cy, cz = gy + math.cos(a), 1.32 + math.sin(a)
            dy, dz = math.cos(a), math.sin(a)
            ri0.append(bm_trim.verts.new(Vector((1.158, gy + dy * r_in_g,  1.32 + dz * r_in_g))))
            ro0.append(bm_trim.verts.new(Vector((1.158, gy + dy * r_out_g, 1.32 + dz * r_out_g))))
            ri1.append(bm_trim.verts.new(Vector((1.138, gy + dy * r_in_g,  1.32 + dz * r_in_g))))
            ro1.append(bm_trim.verts.new(Vector((1.138, gy + dy * r_out_g, 1.32 + dz * r_out_g))))
        for k in range(segs):
            kn = (k + 1) % segs
            bm_trim.faces.new((ro0[k], ro0[kn], ro1[kn], ro1[k]))
            bm_trim.faces.new((ri0[kn], ri0[k], ri1[k], ri1[kn]))
            bm_trim.faces.new((ri1[k], ro1[k], ro1[kn], ri1[kn]))
            bm_trim.faces.new((ro0[k], ri0[k], ri0[kn], ro0[kn]))
        # Thin chrome outer accent trim ring at bezel front
        for k in range(segs):
            a0 = (k / segs) * math.tau
            a1 = ((k + 1) / segs) * math.tau
            p0 = Vector((1.137, gy + 0.044 * math.cos(a0), 1.32 + 0.044 * math.sin(a0)))
            p1 = Vector((1.137, gy + 0.044 * math.cos(a1), 1.32 + 0.044 * math.sin(a1)))
            add_world_cylinder(bm_chrome, p0, p1, 0.004, sides=6)
        # Crisp dark pressure dial needle across glowing face!
        na = math.radians(52.0 if is_cyan else 132.0)
        p_n0 = Vector((1.144, gy - 0.007 * math.cos(na), 1.32 - 0.007 * math.sin(na)))
        p_n1 = Vector((1.144, gy + 0.029 * math.cos(na), 1.32 + 0.029 * math.sin(na)))
        add_world_cylinder(bm_trim, p_n0, p_n1, 0.003, sides=6)
    # Row of 4 small status LEDs below gauges
    for k, m_i in enumerate([0, 1, 1, 2]):
        ly = -0.18 + k * 0.052
        add_world_box(bm_leds, 1.146, 1.160, ly, ly + 0.028, 1.18, 1.21, mat_idx=m_i)


def build_hallway_details():
    """Builds the entire refined Falcon_Hallway collection using shared MF_* materials."""
    mat_rib     = get_mat("MF_Corridor_Rib")
    mat_pad     = get_mat("MF_Corridor_Pad")
    mat_trim    = get_mat("MF_Dark_Metal")
    mat_steel   = get_mat("MF_Bulkhead_Steel")
    mat_chrome  = get_mat("MF_Chrome_Steel")
    mat_cbody   = get_mat("MF_Console_Body")
    mat_cpanel  = get_mat("MF_Console_Panel")
    mat_floor   = get_mat("MF_Floor_Grate")
    mat_light_w = get_mat("MF_Light_Warm")
    mat_light_c = get_mat("MF_Light_Cool")
    mat_led_red = get_mat("MF_LED_Red")
    mat_led_amb = get_mat("MF_LED_Amber")
    mat_led_cyn = get_mat("MF_LED_Cyan")
    mat_led_wht = get_mat("MF_LED_White")
    mat_scr_cyn = get_mat("MF_Screen_Cyan")
    mat_hazard  = get_mat("MF_Hazard_Yellow")

    bm_ribs    = bmesh.new()
    bm_steel   = bmesh.new()
    bm_chrome  = bmesh.new()
    bm_pads    = bmesh.new()
    bm_trim    = bmesh.new()
    bm_console = bmesh.new()   # mat 0: MF_Console_Body, mat 1: MF_Console_Panel
    bm_lights  = bmesh.new()   # mat 0: MF_Light_Warm,   mat 1: MF_Light_Cool
    bm_floor   = bmesh.new()
    bm_leds    = bmesh.new()   # mat 0: Red, 1: Amber, 2: Cyan, 3: White
    bm_screens = bmesh.new()   # mat 0: MF_Screen_Cyan
    bm_hazard  = bmesh.new()

    R_WALL = 1.275
    Z_C = 1.04

    # 1. Segment 1: Straight Hallway Vestibule (full rings from Y = +0.40 to Y = +1.80)
    populate_corridor_segment(
        bm_ribs, bm_steel, bm_chrome, bm_pads, bm_trim, bm_lights, bm_floor,
        seg_origin=(0.0, 0.0), seg_yaw=0.0,
        s_ribs=[0.40, 1.12, 1.80],
        s_bays=[(0.46, 1.06), (1.18, 1.74)],
        s_floor_range=(-0.10, 1.82)
    )

    # 2. Starboard Outer Elbow Zone (Y = -0.45..+0.36):
    #    - Continuous baffled ceiling light spine right above user standing at (0, 0)! (NO flat blue ceiling!)
    #    - Upper curved ceiling quilted cushions + right shoulder light box!
    #    - Lower outer elbow mechanical pipe/valve/gauge/hatch alcove!
    add_arc_extrusion(
        bm_ribs, r_inner=R_WALL - 0.105, r_outer=R_WALL + 0.015, z_center=Z_C,
        a0_deg=-52.0, a1_deg=118.0, s0=-0.40, s1=-0.29,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=16, bevel_s=0.012, mat_idx=0
    )
    add_arc_extrusion(
        bm_trim, r_inner=R_WALL - 0.118, r_outer=R_WALL - 0.095, z_center=Z_C,
        a0_deg=-50.0, a1_deg=116.0, s0=-0.365, s1=-0.325,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=16, mat_idx=0
    )
    # Continuous baffled ceiling spine across elbow zone Y = -0.32..+0.38!
    add_ceiling_trough_section(bm_trim, bm_steel, bm_lights, -0.30, 0.36, (0.0, 0.0), 0.0, R_WALL, Z_C)

    # Upper ceiling quilted cushions above user at Y = -0.26..+0.34 (both right & upper-left clear of miter!)
    for (pa0, pa1) in [(45.8, 61.2), (62.4, 77.6)]:
        add_quilted_pad(
            bm_pads, r_inner=R_WALL - 0.074, r_outer=R_WALL - 0.008, z_center=Z_C,
            a0_deg=pa0, a1_deg=pa1, s0=-0.26, s1=0.33,
            seg_origin=(0.0, 0.0), seg_yaw=0.0, mat_idx=0
        )
    # Upper-left partial ceiling cushions clear of the port miter line (Y >= +0.02 at X ~ -0.75)
    for (pa0, pa1) in [(102.4, 117.6), (118.8, 134.2)]:
        add_quilted_pad(
            bm_pads, r_inner=R_WALL - 0.074, r_outer=R_WALL - 0.008, z_center=Z_C,
            a0_deg=pa0, a1_deg=pa1, s0=0.02, s1=0.34,
            seg_origin=(0.0, 0.0), seg_yaw=0.0, mat_idx=0
        )
    # Starboard elbow shoulder light box with louvers
    add_arc_extrusion(
        bm_trim, r_inner=R_WALL - 0.052, r_outer=R_WALL + 0.005, z_center=Z_C,
        a0_deg=20.0, a1_deg=44.0, s0=-0.26, s1=0.33,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=4, mat_idx=0
    )
    add_arc_extrusion(
        bm_lights, r_inner=R_WALL - 0.054, r_outer=R_WALL - 0.042, z_center=Z_C,
        a0_deg=22.0, a1_deg=42.0, s0=-0.22, s1=0.29,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=4, mat_idx=0
    )
    for frac in (0.34, 0.66):
        la_mid = 21.0 + frac * 22.0
        add_arc_extrusion(
            bm_trim, r_inner=R_WALL - 0.066, r_outer=R_WALL - 0.048, z_center=Z_C,
            a0_deg=la_mid - 0.9, a1_deg=la_mid + 0.9, s0=-0.24, s1=0.31,
            seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=2, mat_idx=0
        )

    # Outer Elbow Mechanical Alcove (pipe/valve/gauge/hatch!)
    add_elbow_mechanical_alcove(bm_steel, bm_trim, bm_chrome, bm_console, bm_hazard, bm_leds, bm_screens)

    # Extra Outer Starboard Elbow Bay (Y = -0.96..-0.39 on +X wall, safely inside y_miter = -0.45 - 0.577*x!)
    # Eliminates any bare smooth wall visible through doorway in reverse view (03c) and cutaway (03d)!
    add_arc_extrusion(
        bm_ribs, r_inner=R_WALL - 0.105, r_outer=R_WALL + 0.015, z_center=Z_C,
        a0_deg=-48.0, a1_deg=48.0, s0=-0.94, s1=-0.84,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=12, bevel_s=0.012, mat_idx=0
    )
    add_arc_extrusion(
        bm_trim, r_inner=R_WALL - 0.118, r_outer=R_WALL - 0.095, z_center=Z_C,
        a0_deg=-46.0, a1_deg=46.0, s0=-0.91, s1=-0.87,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=12, mat_idx=0
    )
    for (pa0, pa1, s_lim) in [
        (-16.2, -5.0, -0.84), (-4.0, 7.2, -0.84), (8.2, 19.0, -0.84),
        (45.8, 61.2, -0.68), (62.4, 77.6, -0.52),
    ]:
        add_quilted_pad(
            bm_pads, r_inner=R_WALL - 0.074, r_outer=R_WALL - 0.008, z_center=Z_C,
            a0_deg=pa0, a1_deg=pa1, s0=s_lim, s1=-0.41,
            seg_origin=(0.0, 0.0), seg_yaw=0.0, mat_idx=0
        )
    # Starboard outer-elbow backlit shoulder light box + louvers!
    add_arc_extrusion(
        bm_trim, r_inner=R_WALL - 0.052, r_outer=R_WALL + 0.005, z_center=Z_C,
        a0_deg=20.0, a1_deg=44.0, s0=-0.82, s1=-0.42,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=4, mat_idx=0
    )
    add_arc_extrusion(
        bm_lights, r_inner=R_WALL - 0.054, r_outer=R_WALL - 0.042, z_center=Z_C,
        a0_deg=22.0, a1_deg=42.0, s0=-0.78, s1=-0.45,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=4, mat_idx=0
    )
    for frac in (0.34, 0.66):
        la_mid = 21.0 + frac * 22.0
        add_arc_extrusion(
            bm_trim, r_inner=R_WALL - 0.066, r_outer=R_WALL - 0.048, z_center=Z_C,
            a0_deg=la_mid - 0.9, a1_deg=la_mid + 0.9, s0=-0.80, s1=-0.44,
            seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=2, mat_idx=0
        )
    # Lower hydraulic pipes along starboard outer elbow
    for idx_p, side_ang in enumerate((-38.0, -26.0)):
        pbm = bm_chrome if (idx_p == 1) else bm_trim
        add_corridor_pipe(pbm, R_WALL - 0.058, Z_C, side_ang, -0.96, 0.36, 0.022, (0.0, 0.0), 0.0, sides=8)

    # 3. Segment 2: Angled Corridor Arm (60 deg back-left toward main Falcon hold)
    bend_rad = math.radians(60.0)
    arm_len = 2.75
    arm_start = (0.0 - math.sin(bend_rad) * arm_len, -0.45 - math.cos(bend_rad) * arm_len)
    populate_corridor_segment(
        bm_ribs, bm_steel, bm_chrome, bm_pads, bm_trim, bm_lights, bm_floor,
        seg_origin=arm_start, seg_yaw=-bend_rad,
        s_ribs=[0.08, 0.76, 1.44, 1.98],
        s_bays=[(0.14, 0.70), (0.82, 1.38), (1.50, 1.92)],
        s_floor_range=(0.05, 2.40)
    )
    # Extend angled-arm ceiling light trough right up to the miter pivot (s = 2.02..2.66)!
    add_ceiling_trough_section(bm_trim, bm_steel, bm_lights, 2.02, 2.66, arm_start, -bend_rad, R_WALL, Z_C)

    # Outer Elbow Bend on Angled Arm (+X wall of angled arm: s = 2.04..3.26, safely inside s_miter = 2.75 + 0.577*x!)
    add_arc_extrusion(
        bm_ribs, r_inner=R_WALL - 0.105, r_outer=R_WALL + 0.015, z_center=Z_C,
        a0_deg=-48.0, a1_deg=72.0, s0=2.62, s1=2.72,
        seg_origin=arm_start, seg_yaw=-bend_rad, steps=14, bevel_s=0.012, mat_idx=0
    )
    add_arc_extrusion(
        bm_trim, r_inner=R_WALL - 0.118, r_outer=R_WALL - 0.095, z_center=Z_C,
        a0_deg=-46.0, a1_deg=70.0, s0=2.65, s1=2.69,
        seg_origin=arm_start, seg_yaw=-bend_rad, steps=14, mat_idx=0
    )
    for (pa0, pa1, s_hi) in [
        (-16.2, -5.0, 2.58), (-4.0, 7.2, 2.58), (8.2, 19.0, 2.58),
        (45.8, 61.2, 2.58), (62.4, 77.6, 2.56),
    ]:
        add_quilted_pad(
            bm_pads, r_inner=R_WALL - 0.074, r_outer=R_WALL - 0.008, z_center=Z_C,
            a0_deg=pa0, a1_deg=pa1, s0=2.04, s1=s_hi,
            seg_origin=arm_start, seg_yaw=-bend_rad, mat_idx=0
        )
    # Second outer-elbow bay between s=2.76 and miter seam (~3.18 at mid-wall)
    for (pa0, pa1, s_hi) in [(-16.2, -5.0, 3.16), (-4.0, 7.2, 3.22), (8.2, 19.0, 3.18)]:
        add_quilted_pad(
            bm_pads, r_inner=R_WALL - 0.074, r_outer=R_WALL - 0.008, z_center=Z_C,
            a0_deg=pa0, a1_deg=pa1, s0=2.76, s1=s_hi,
            seg_origin=arm_start, seg_yaw=-bend_rad, mat_idx=0
        )
    # Outer-bend shoulder light box on angled arm (s = 2.06..2.56 and 2.78..3.12)
    for (ls0, ls1) in [(2.06, 2.56), (2.78, 3.10)]:
        add_arc_extrusion(
            bm_trim, r_inner=R_WALL - 0.052, r_outer=R_WALL + 0.005, z_center=Z_C,
            a0_deg=20.0, a1_deg=44.0, s0=ls0, s1=ls1,
            seg_origin=arm_start, seg_yaw=-bend_rad, steps=4, mat_idx=0
        )
        add_arc_extrusion(
            bm_lights, r_inner=R_WALL - 0.054, r_outer=R_WALL - 0.042, z_center=Z_C,
            a0_deg=22.0, a1_deg=42.0, s0=ls0 + 0.03, s1=ls1 - 0.03,
            seg_origin=arm_start, seg_yaw=-bend_rad, steps=4, mat_idx=0
        )
        for frac in (0.34, 0.66):
            la_mid = 21.0 + frac * 22.0
            add_arc_extrusion(
                bm_trim, r_inner=R_WALL - 0.066, r_outer=R_WALL - 0.048, z_center=Z_C,
                a0_deg=la_mid - 0.9, a1_deg=la_mid + 0.9, s0=ls0 + 0.02, s1=ls1 - 0.02,
                seg_origin=arm_start, seg_yaw=-bend_rad, steps=2, mat_idx=0
            )
    for idx_p, side_ang in enumerate((-38.0, -26.0)):
        pbm = bm_chrome if (idx_p == 1) else bm_trim
        add_corridor_pipe(pbm, R_WALL - 0.058, Z_C, side_ang, 2.00, 3.16, 0.022, arm_start, -bend_rad, sides=8)

    # Precision 5-vertex Mitered Elbow Landing Deck Plate joining straight floor (Y=-0.10) & angled floor (s=2.40) cleanly!
    p_a_port = local_to_segment(-0.56, 2.40, 0.0, arm_start, -bend_rad)
    p_a_stbd = local_to_segment(+0.56, 2.40, 0.0, arm_start, -bend_rad)
    miter_poly = [
        (-0.56, -0.10),
        (+0.56, -0.10),
        (+0.56, -0.773),
        (p_a_stbd.x, p_a_stbd.y),
        (p_a_port.x, p_a_port.y),
    ]
    vb_mp = [bm_floor.verts.new(Vector((x, y, 0.011))) for (x, y) in miter_poly]
    vt_mp = [bm_floor.verts.new(Vector((x, y, 0.025))) for (x, y) in miter_poly]
    n_mp = len(miter_poly)
    for k in range(n_mp):
        kn = (k + 1) % n_mp
        bm_floor.faces.new((vb_mp[k], vb_mp[kn], vt_mp[kn], vt_mp[k]))
    bm_floor.faces.new(tuple(vt_mp))
    bm_floor.faces.new(tuple(reversed(vb_mp)))
    # Machined anti-slip tread ribs running cleanly along the 30-degree miter bisector!
    c30, s30 = math.cos(math.radians(-30.0)), math.sin(math.radians(-30.0))
    for off_t in (-0.16, 0.00, +0.16):
        nx_t, ny_t = -s30 * off_t, c30 * off_t
        p_t0 = Vector((-0.44 * c30 + nx_t, -0.45 - 0.44 * s30 + ny_t, 0.025))
        p_t1 = Vector((+0.44 * c30 + nx_t, -0.45 + 0.44 * s30 + ny_t, 0.025))
        add_world_cylinder(bm_trim, p_t0, p_t1, 0.0055, sides=6)

    # Crisp diagonal miter structural rib along the 30-degree elbow seam!
    miter_rad = -math.radians(30.0)
    miter_scale = 1.0 / math.cos(math.radians(30.0))
    mr_pts_in, mr_pts_out = [], []
    for i in range(21):
        a = math.radians(-52.0 + (i / 20.0) * 284.0)
        for r_val, dst in [(R_WALL - 0.11, mr_pts_in), (R_WALL + 0.01, mr_pts_out)]:
            lx = r_val * math.cos(a) * miter_scale
            lz = Z_C + r_val * math.sin(a)
            dst.append((lx, lz))
    c_m, s_m = math.cos(miter_rad), math.sin(miter_rad)
    nx_m, ny_m = -s_m, c_m
    v_mf_i, v_mb_i, v_mf_o, v_mb_o = [], [], [], []
    for (xi, zi), (xo, zo) in zip(mr_pts_in, mr_pts_out):
        pxi, pyi = xi * c_m, -0.45 + xi * s_m
        pxo, pyo = xo * c_m, -0.45 + xo * s_m
        v_mf_i.append(bm_ribs.verts.new(Vector((pxi + nx_m * 0.045, pyi + ny_m * 0.045, zi))))
        v_mb_i.append(bm_ribs.verts.new(Vector((pxi - nx_m * 0.045, pyi - ny_m * 0.045, zi))))
        v_mf_o.append(bm_ribs.verts.new(Vector((pxo + nx_m * 0.045, pyo + ny_m * 0.045, zo))))
        v_mb_o.append(bm_ribs.verts.new(Vector((pxo - nx_m * 0.045, pyo - ny_m * 0.045, zo))))
    for i in range(20):
        bm_ribs.faces.new((v_mf_i[i], v_mb_i[i], v_mb_i[i+1], v_mf_i[i+1])).material_index = 0
        bm_ribs.faces.new((v_mf_o[i], v_mf_i[i], v_mf_i[i+1], v_mf_o[i+1])).material_index = 0
        bm_ribs.faces.new((v_mb_i[i], v_mb_o[i], v_mb_o[i+1], v_mb_i[i+1])).material_index = 0

    # =========================================================================
    # 4. REFINED TRAPEZOIDAL DOORWAY BULKHEAD (Y = 1.85) — ZERO BLOCKY BOXES!
    # =========================================================================
    door_half = [
        (0.46, 0.00), (0.48, 0.34), (0.51, 0.74), (0.52, 1.14),
        (0.49, 1.48), (0.43, 1.76), (0.32, 1.98), (0.14, 2.02),
    ]
    door_pts = list(door_half) + [(-x, z) for (x, z) in reversed(door_half)]

    # Heavy beveled metallic doorway casing on corridor face (Y = 1.79..1.86)
    n_d = len(door_pts)
    vf_in, vf_out, vb_in, vb_out = [], [], [], []
    for (x, z) in door_pts:
        v_dir = Vector((x, 0.0, z - 1.0)).normalized()
        ox = x + v_dir.x * 0.088
        oz = max(0.0, z + v_dir.z * 0.088)
        vf_in.append(bm_trim.verts.new(Vector((x, 1.792, z))))
        vf_out.append(bm_trim.verts.new(Vector((ox, 1.816, oz))))
        vb_in.append(bm_trim.verts.new(Vector((x, 1.860, z))))
        vb_out.append(bm_trim.verts.new(Vector((ox, 1.860, oz))))
    for i in range(n_d - 1):
        bm_trim.faces.new((vf_in[i], vf_out[i], vf_out[i+1], vf_in[i+1]))
        bm_trim.faces.new((vb_in[i], vf_in[i], vf_in[i+1], vb_in[i+1]))
        bm_trim.faces.new((vf_out[i], vb_out[i], vb_out[i+1], vf_out[i+1]))

    # Contoured circular bulkhead outer trim ring hugging corridor inner wall at Y=1.84!
    add_arc_extrusion(
        bm_steel, r_inner=R_WALL - 0.13, r_outer=R_WALL + 0.01, z_center=Z_C,
        a0_deg=-52.0, a1_deg=232.0, s0=1.815, s1=1.855,
        seg_origin=(0.0, 0.0), seg_yaw=0.0, steps=22, bevel_s=0.008, mat_idx=0
    )

    # Dual vertical exposed hydraulic/electrical conduit pipes + machined clamp collars flanking BOTH sides!
    for sx_sign in (-1.0, 1.0):
        # Follow doorway flank angle smoothly via 3-segment polyline!
        for p_idx, x_off in enumerate((0.0, 0.044)):
            pbm = bm_chrome if (p_idx == 0) else bm_trim
            pr = 0.014 if (p_idx == 0) else 0.012
            pts_pipe = [
                Vector((sx_sign * (0.59 + x_off), 1.812, 0.05)),
                Vector((sx_sign * (0.63 + x_off), 1.812, 1.14)),
                Vector((sx_sign * (0.56 + x_off), 1.812, 1.72)),
                Vector((sx_sign * (0.45 + x_off), 1.812, 1.98)),
            ]
            for k in range(len(pts_pipe) - 1):
                add_world_cylinder(pbm, pts_pipe[k], pts_pipe[k+1], pr, sides=8)
                # Clamp collar midpoint
                pm = pts_pipe[k].lerp(pts_pipe[k+1], 0.5)
                d_v = (pts_pipe[k+1] - pts_pipe[k]).normalized() * 0.016
                add_world_cylinder(bm_steel, pm - d_v, pm + d_v, pr + 0.007, sides=8)

        # Lower Sleek Louvered Technical Intake Vent Bay (Z = 0.08..0.52) on BOTH flanks!
        vx0 = sx_sign * 0.68
        vx1 = sx_sign * 0.96
        x_lo, x_hi = min(vx0, vx1), max(vx0, vx1)
        # Outer dark frame bezel
        add_world_box(bm_trim, x_lo, x_hi, 1.805, 1.852, 0.08, 0.52)
        # Recessed inner vent cavity
        add_world_box(bm_steel, x_lo + 0.025, x_hi - 0.025, 1.825, 1.850, 0.105, 0.495)
        # 5 crisp horizontal louver blades
        for k in range(5):
            lz = 0.145 + k * 0.072
            add_world_box(bm_trim, x_lo + 0.022, x_hi - 0.022, 1.798, 1.832, lz, lz + 0.022)

    # Port Side (-X): 3 Contoured Chamfered Quilted Bulkhead Pads following exact circular corridor curve!
    for (zb, zt) in [(0.56, 0.92), (0.95, 1.32), (1.35, 1.70)]:
        add_contoured_bulkhead_pad(bm_pads, bm_trim, -1.0, zb, zt, y_wall=1.848, depth=0.054)

    # Starboard Side (+X): Lower & Upper Contoured Pads + Dedicated Recessed Angled Door-Control Keypad Console!
    add_contoured_bulkhead_pad(bm_pads, bm_trim, +1.0, 0.56, 0.94, y_wall=1.848, depth=0.054)
    add_contoured_bulkhead_pad(bm_pads, bm_trim, +1.0, 1.54, 1.74, y_wall=1.848, depth=0.054)

    # Dedicated Recessed Angled Metallic Door-Control Keypad Console (X = +0.70..+1.06, Z = 0.98..1.50)!
    # Outer bolted steel bulkhead mounting flange
    add_world_box(bm_steel, 0.68, 1.07, 1.815, 1.855, 0.97, 1.51)
    # Recessed sculpted angled console housing (sloping gently outward at bottom for ergonomic hand reach!)
    # 8-vertex trapezoidal wedge: top Y = 1.785, bottom Y = 1.755
    kc = [
        Vector((0.70, 1.825, 0.99)), Vector((1.04, 1.825, 0.99)),
        Vector((1.04, 1.752, 0.99)), Vector((0.70, 1.752, 0.99)),
        Vector((0.70, 1.825, 1.49)), Vector((1.04, 1.825, 1.49)),
        Vector((1.04, 1.786, 1.49)), Vector((0.70, 1.786, 1.49)),
    ]
    kv = [bm_console.verts.new(p) for p in kc]
    for fidx in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        f = bm_console.faces.new(tuple(kv[i] for i in fidx))
        f.material_index = 0  # MF_Console_Body

    # Angled recessed grey faceplate bezel on front of keypad console!
    def keypad_face_y(z):
        t = (z - 0.99) / (1.49 - 0.99)
        return 1.752 + t * (1.786 - 1.752)

    fp_corners = [
        Vector((0.725, keypad_face_y(1.02) + 0.004, 1.02)), Vector((1.015, keypad_face_y(1.02) + 0.004, 1.02)),
        Vector((1.015, keypad_face_y(1.02) - 0.008, 1.02)), Vector((0.725, keypad_face_y(1.02) - 0.008, 1.02)),
        Vector((0.725, keypad_face_y(1.46) + 0.004, 1.46)), Vector((1.015, keypad_face_y(1.46) + 0.004, 1.46)),
        Vector((1.015, keypad_face_y(1.46) - 0.008, 1.46)), Vector((0.725, keypad_face_y(1.46) - 0.008, 1.46)),
    ]
    fv = [bm_console.verts.new(p) for p in fp_corners]
    for fidx in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        f = bm_console.faces.new(tuple(fv[i] for i in fidx))
        f.material_index = 1  # MF_Console_Panel

    # Small glowing cyan status strip at top of keypad console (Z = 1.38..1.43)
    y_st = keypad_face_y(1.405)
    add_world_box(bm_screens, 0.75, 0.99, y_st - 0.014, y_st - 0.004, 1.385, 1.432, mat_idx=0)
    # 4x3 crisp backlit retro sci-fi rectangular pushbuttons (Cyan, Amber, Red, White)!
    btn_pattern = [
        [2, 2, 3, 0],  # top row: cyan, cyan, white, red
        [1, 1, 3, 1],  # mid row: amber, amber, white, amber
        [2, 3, 1, 0],  # bot row: cyan, white, amber, red
    ]
    for r_i, row in enumerate(btn_pattern):
        bz0 = 1.295 - r_i * 0.080
        bz1 = bz0 + 0.048
        yb = keypad_face_y(0.5 * (bz0 + bz1))
        for c_i, m_i in enumerate(row):
            bx0 = 0.748 + c_i * 0.062
            bx1 = bx0 + 0.046
            add_world_box(bm_leds, bx0, bx1, yb - 0.017, yb - 0.005, bz0, bz1, mat_idx=m_i)

    # Vertical brushed-chrome guard rail along left edge of keypad console + lower drop conduit
    add_world_cylinder(bm_chrome, (0.708, keypad_face_y(1.03) - 0.018, 1.03),
                       (0.708, keypad_face_y(1.45) - 0.018, 1.45), 0.007, sides=6)
    add_world_cylinder(bm_chrome, (0.708, keypad_face_y(1.03) - 0.018, 1.03),
                       (0.708, keypad_face_y(1.03) + 0.004, 1.03), 0.006, sides=6)
    add_world_cylinder(bm_chrome, (0.708, keypad_face_y(1.45) - 0.018, 1.45),
                       (0.708, keypad_face_y(1.45) + 0.004, 1.45), 0.006, sides=6)
    # Armored conduit tucked flush along bulkhead wall from keypad housing into bulkhead duct!
    add_world_cylinder(bm_trim, (0.72, 1.825, 0.99), (0.72, 1.842, 0.94), 0.013, sides=8)

    # Sculpted Beveled Over-Doorway Header Console & Retracted Blast Door Mechanism (Z = 2.01..2.24)!
    # Trapezoidal outer steel header sealing cleanly up into circular ceiling arch!
    hc = [
        Vector((-0.44, 1.855, 2.015)), Vector((0.44, 1.855, 2.015)),
        Vector((0.42,  1.775, 2.025)), Vector((-0.42, 1.775, 2.025)),
        Vector((-0.34, 1.855, 2.245)), Vector((0.34, 1.855, 2.245)),
        Vector((0.31,  1.792, 2.215)), Vector((-0.31, 1.792, 2.215)),
    ]
    hv = [bm_console.verts.new(p) for p in hc]
    for fidx in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]:
        f = bm_console.faces.new(tuple(hv[i] for i in fidx))
        f.material_index = 0
    # Overhead blast-door track bar spanning doorway jamb
    add_world_box(bm_trim, -0.44, 0.44, 1.84, 2.12, 2.01, 2.055)
    # 6 crisp recessed header annunciator lenses (cyan, white, amber, red, amber, cyan)
    for k, m_i in enumerate([2, 3, 1, 0, 1, 2]):
        dx = -0.22 + k * 0.078
        add_world_box(bm_leds, dx, dx + 0.050, 1.772, 1.788, 2.065, 2.105, mat_idx=m_i)
    # Recessed thin chrome trim strip above LEDs
    add_world_box(bm_chrome, -0.26, 0.26, 1.778, 1.792, 2.122, 2.134)

    # Retracted ribbed steel blast door edge peeking cleanly from starboard pocket!
    add_world_box(bm_steel, 0.465, 0.525, 1.94, 2.03, 0.025, 1.98)
    for rz in (0.45, 0.95, 1.45):
        add_world_box(bm_trim, 0.458, 0.470, 1.95, 2.02, rz, rz + 0.08)
    add_world_box(bm_hazard, 0.460, 0.472, 1.938, 1.950, 0.06, 1.92)

    # Heavy machined doorway threshold plate with grip grooves & recessed hazard trim!
    add_world_box(bm_floor,  -0.46, 0.46, 1.82, 2.14, 0.000, 0.022)
    add_world_box(bm_hazard, -0.46, 0.46, 1.815, 1.845, 0.002, 0.024)
    for gy in (1.89, 1.95, 2.01, 2.07):
        add_world_box(bm_trim, -0.43, 0.43, gy, gy + 0.016, 0.020, 0.025)

    # Commit all meshes into Falcon_Hallway!
    create_mesh_obj("Hallway_Structural_Ribs",  bm_ribs,    "Falcon_Hallway", mat_rib)
    create_mesh_obj("Hallway_Steel_Hardware",   bm_steel,   "Falcon_Hallway", mat_steel)
    create_mesh_obj("Hallway_Chrome_Conduits",  bm_chrome,  "Falcon_Hallway", mat_chrome)
    create_mesh_obj("Hallway_Padded_Cushions",  bm_pads,    "Falcon_Hallway", mat_pad, smooth=False)
    create_mesh_obj("Hallway_Trim_And_Pipes",   bm_trim,    "Falcon_Hallway", mat_trim)
    create_mesh_obj("Hallway_Door_Consoles",    bm_console, "Falcon_Hallway", [mat_cbody, mat_cpanel])
    create_mesh_obj("Hallway_Light_Boxes",      bm_lights,  "Falcon_Hallway", [mat_light_w, mat_light_c])
    create_mesh_obj("Hallway_Floor_Grates",     bm_floor,   "Falcon_Hallway", mat_floor)
    create_mesh_obj("Hallway_Indicator_LEDs",   bm_leds,    "Falcon_Hallway", [mat_led_red, mat_led_amb, mat_led_cyn, mat_led_wht])
    create_mesh_obj("Hallway_Display_Screens",  bm_screens, "Falcon_Hallway", mat_scr_cyn)
    create_mesh_obj("Hallway_Hazard_Trim",      bm_hazard,  "Falcon_Hallway", mat_hazard)


def build_stage2(open_file=True, render_preview=True):
    if open_file:
        bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    # Remove any previous Falcon_Hallway collection if re-running
    if "Falcon_Hallway" in bpy.data.collections:
        col = bpy.data.collections["Falcon_Hallway"]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)

    build_hallway_details()

    if render_preview:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
        scene = bpy.context.scene
        scene.render.engine = 'BLENDER_EEVEE'
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        out_path = os.path.join(RENDERS_DIR, "02_hallway_padded_ribs.png")
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print("Stage 2 complete! Rendered:", out_path)


if __name__ == "__main__":
    build_stage2(open_file=True, render_preview=True)
