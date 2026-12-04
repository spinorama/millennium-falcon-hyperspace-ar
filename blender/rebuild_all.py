"""
Master Runner: Rebuilds Stage 1 (Shell) -> Stage 2 (Hallway) -> Stage 3 (Cockpit Interior),
prints exact vertex/triangle budgets & semantic material inventory, saves the intact
'millennium_falcon_cockpit.blend', and renders 4 diagnostic verification views in EEVEE (1280x720):
  - renders/03a_hallway_to_cockpit.png
  - renders/03b_cockpit_behind_seats.png
  - renders/03c_cockpit_rear_wall.png
  - renders/03d_cutaway_overview.png
"""
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

PROJECT_DIR = r"C:\Users\paque\.gemini\antigravity\scratch\millennium-falcon-hyperspace-ar"
BLENDER_DIR = os.path.join(PROJECT_DIR, "blender")
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders")
BLEND_PATH  = os.path.join(BLENDER_DIR, "millennium_falcon_cockpit.blend")

if BLENDER_DIR not in sys.path:
    sys.path.insert(0, BLENDER_DIR)

import stage1_shell
import stage2_hallway
import stage3_cockpit_interior


def add_light(name, ltype, loc, rot_deg, energy, color, size=1.0, size_y=None):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'AREA':
        ld.size = size
        if size_y is not None:
            ld.shape = 'RECTANGLE'
            ld.size_y = size_y
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    stage1_shell.link_obj(lo, "Lights")
    return lo


def make_camera(name, loc, target, lens=22.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    co = bpy.data.objects.new(name, cd)
    co.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    co.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    stage1_shell.link_obj(co, "Cameras")
    return co


def setup_diagnostic_lighting():
    # Clean any old lights/cameras
    for cname in ("Lights", "Cameras"):
        if cname in bpy.data.collections:
            col = bpy.data.collections[cname]
            for obj in list(col.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(col)

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = True
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Punchy'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = -0.35

    # World: vivid deep hyperspace sapphire-cyan outside the canopy!
    if scene.world is None:
        scene.world = bpy.data.worlds.new("FalconWorld")
    scene.world.use_nodes = True
    bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.02, 0.14, 0.44, 1.0)
    bg.inputs["Strength"].default_value = 1.9

    # 1. Iconic Hyperspace Cyan Key Light pouring dramatically through the dark canopy ribs!
    add_light("Key_Hyperspace_Front", 'AREA', (0.0, 6.4, 1.35), (-90, 0, 0), 340.0, (0.30, 0.72, 1.00), size=2.2)
    add_light("Key_Hyperspace_Top",   'AREA', (0.0, 5.2, 2.65), (-38, 0, 0), 130.0, (0.40, 0.80, 1.00), size=1.8)

    # 2. Warm tungsten-ivory Hallway lights (making cream quilted pads & elbow alcove glow warmly!)
    add_light("Hallway_Warm_Vestibule", 'AREA', (0.0, 0.85, 2.00), (0, 0, 0), 48.0, (1.00, 0.90, 0.75), size=0.85, size_y=1.35)
    add_light("Hallway_Warm_Elbow",     'AREA', (-0.30, -0.45, 1.98), (0, 0, -30), 44.0, (1.00, 0.89, 0.74), size=0.85, size_y=1.35)
    add_light("Hallway_Arm_Fill",       'AREA', (-1.70, -1.42, 1.98), (0, 0, -60), 38.0, (1.00, 0.90, 0.76), size=0.80, size_y=1.20)

    # 3. Balanced Cockpit interior lights (rich warm instrument & seat highlights + subtle overhead contrast!)
    add_light("Cockpit_Rear_Overhead",  'AREA', (0.0, 2.85, 2.08), (0, 0, 0), 44.0, (0.94, 0.90, 0.84), size=1.1, size_y=1.2)
    add_light("Cockpit_Front_Fill",     'AREA', (0.0, 4.15, 1.82), (0, 0, 0), 32.0, (0.76, 0.86, 1.00), size=1.0, size_y=0.9)
    add_light("Cockpit_RearWall_Glow",  'AREA', (0.0, 2.62, 1.25), (90, 0, 0), 18.0, (1.00, 0.80, 0.56), size=1.5, size_y=0.9)
    add_light("Cockpit_Dash_Bounce",    'AREA', (0.0, 4.45, 1.08), (-72, 0, 0), 16.0, (0.48, 0.86, 1.00), size=1.3, size_y=0.5)


def print_geometry_and_material_stats():
    print("\n" + "=" * 72)
    print("MILLENNIUM FALCON 1:1 INTERIOR — GEOMETRY & MATERIAL AUDIT")
    print("=" * 72)
    total_verts = 0
    total_tris  = 0
    for col_name in ("Falcon_Shell", "Falcon_Hallway", "Falcon_Cockpit_Interior"):
        if col_name not in bpy.data.collections:
            continue
        c_verts, c_tris = 0, 0
        col = bpy.data.collections[col_name]
        print(f"\n[{col_name}] ({len(col.objects)} objects)")
        for obj in sorted(col.objects, key=lambda o: o.name):
            if obj.type != 'MESH':
                continue
            m = obj.data
            nv = len(m.vertices)
            nt = sum(max(0, len(p.vertices) - 2) for p in m.polygons)
            c_verts += nv
            c_tris  += nt
            print(f"  - {obj.name:<30s}: {nv:6d} verts | {nt:6d} tris")
        print(f"  >> Subtotal {col_name:<22s}: {c_verts:6d} verts | {c_tris:6d} tris")
        total_verts += c_verts
        total_tris  += c_tris

    print("\n" + "-" * 72)
    print(f"TOTAL SCENE: {total_verts:,} vertices | {total_tris:,} triangles")
    mats = sorted(bpy.data.materials, key=lambda m: m.name)
    print(f"TOTAL MATERIALS ({len(mats)}): " + ", ".join(m.name for m in mats))
    print("=" * 72 + "\n")


def apply_cutaway_slice_above_z(z_cut=1.78):
    """
    Temporarily slices away roof/upper shell geometry above z_cut (ONLY for 03d_cutaway_overview.png,
    AFTER saving the intact .blend!) so we get a crystal-clear dollhouse architectural cutaway!
    """
    slice_names = {
        "Hallway_Shell", "Cockpit_Rear_Shell", "Cockpit_Nose_Solid",
        "Cockpit_Canopy_Mullions", "Cockpit_Canopy_Glass", "Cockpit_Bulkhead_Doorway",
        "Hallway_Structural_Ribs", "Hallway_Steel_Hardware", "Hallway_Chrome_Conduits",
        "Hallway_Padded_Cushions", "Hallway_Trim_And_Pipes", "Hallway_Light_Boxes",
        "Cockpit_Steel_Structure", "Cockpit_Utility_Lights", "Cockpit_Upper_Pads",
        "Cockpit_Console_Housings", "Cockpit_Console_Panels", "Cockpit_Indicator_LEDs",
        "Cockpit_Dark_Hardware", "Cockpit_Chrome_Controls",
    }
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.name not in slice_names:
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        # Delete any face whose centroid is above z_cut (clean cutaway without jagged caps!)
        del_faces = [f for f in bm.faces if f.calc_center_median().z > z_cut]
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context='FACES')
            bm.to_mesh(obj.data)
        bm.free()


def main():
    # 1. Rebuild Stage 1 -> Stage 2 -> Stage 3 cleanly in one pass
    stage1_shell.build_stage1(render_preview=False)
    stage2_hallway.build_stage2(open_file=False, render_preview=False)
    stage3_cockpit_interior.build_stage3(open_file=False, save_file=False)

    # 2. Lighting & Cameras
    setup_diagnostic_lighting()
    cam_a = make_camera("Cam_03a_Hallway",      (0.0, -0.32, 1.58), (0.0, 5.20, 1.22), lens=22.0)
    cam_b = make_camera("Cam_03b_BehindSeats",  (0.0,  2.55, 1.56), (0.0, 5.55, 1.15), lens=18.5)
    cam_c = make_camera("Cam_03c_RearWall",     (0.0,  4.35, 1.48), (0.0, 1.85, 1.25), lens=22.0)
    cam_d = make_camera("Cam_03d_Cutaway",      (4.30, 1.65, 5.10), (-0.15, 2.35, 0.70), lens=26.0)
    cam_e = make_camera("Cam_03e_PilotClose",   (0.0,  3.30, 1.50), (0.0, 5.30, 1.02), lens=22.0)
    cam_f = make_camera("Cam_03f_ElbowAlcove",  (-0.35, 0.35, 1.44), (1.18, -0.10, 1.06), lens=24.0)

    # Set hero camera & save INTACT .blend before cutaway!
    scene = bpy.context.scene
    scene.camera = cam_a
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved intact master blend: {BLEND_PATH}")

    # 3. Print exact triangle/vertex budget & material inventory
    print_geometry_and_material_stats()

    # 4. Render diagnostic views A, B, C, E, F (intact enclosed interior!)
    for cam, fname in [
        (cam_a, "03a_hallway_to_cockpit.png"),
        (cam_b, "03b_cockpit_behind_seats.png"),
        (cam_c, "03c_cockpit_rear_wall.png"),
        (cam_e, "03e_pilot_station_closeup.png"),
        (cam_f, "03f_elbow_alcove_check.png"),
    ]:
        scene.camera = cam
        out_path = os.path.join(RENDERS_DIR, fname)
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"Rendered: {out_path}")

    # 5. Temporarily slice upper roof above Z = 1.72 & add overhead inspection key for 03d_cutaway_overview.png!
    apply_cutaway_slice_above_z(z_cut=1.72)
    add_light("Cutaway_Top_Sun", 'AREA', (1.5, 2.2, 6.0), (12, 18, 0), 1600.0, (0.95, 0.97, 1.00), size=5.0)
    scene.camera = cam_d
    out_d = os.path.join(RENDERS_DIR, "03d_cutaway_overview.png")
    scene.render.filepath = out_d
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out_d}")
    print("\nALL DIAGNOSTIC RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
