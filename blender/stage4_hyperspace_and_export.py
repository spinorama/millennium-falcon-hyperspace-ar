"""
Stage 4 & 5: Hyperspace Star-Streak Tunnel, Cinematic Warm-vs-Cyan Anime Lighting,
Hero Progress Renders (1600x900), and 1:1 Asset Exports:
  - assets/falcon_cockpit.glb        (Clean 1:1 model for Three.js Anime + GLSL Hyperspace WebGL/WebXR)
  - assets/falcon_cockpit_ar.usdz    (Native 1:1 Apple Quick Look USDZ w/ animated hyperspace tunnel)
  - assets/falcon_cockpit_ar.glb     (Standalone 1:1 Android Scene Viewer GLB w/ animated hyperspace tunnel)
  - assets/poster.png                (Hero hallway-to-hyperspace render)
"""
import math
import os
import random
import shutil
import bpy
import bmesh
from mathutils import Vector

PROJECT_DIR = r"C:\Users\paque\.gemini\antigravity\scratch\millennium-falcon-hyperspace-ar"
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders")
BLENDER_DIR = os.path.join(PROJECT_DIR, "blender")
ASSETS_DIR  = os.path.join(PROJECT_DIR, "assets")
BLEND_PATH  = os.path.join(BLENDER_DIR, "millennium_falcon_cockpit.blend")
HERO_BLEND  = os.path.join(BLENDER_DIR, "millennium_falcon_hyperspace_hero.blend")


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def remove_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)


def link_obj(obj, col_name):
    col = get_or_create_collection(col_name)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def generate_hyperspace_vortex_texture(filepath, width=1024, height=512):
    """
    Generates a crisp anime-styled radial/cylindrical hyperspace star-streak vortex PNG texture!
    U (horizontal 0..1) = angle around tunnel (seamless wrap!),
    V (vertical 0..1)   = distance along tunnel (0 = near canopy, 1 = deep glowing core vanishing point!).
    """
    img = bpy.data.images.new("HyperspaceVortexTex", width=width, height=height, alpha=False)
    rng = random.Random(1977)

    # Pre-generate ~220 crisp anime streak bands in U with varying thickness, brightness, and V-offset
    streaks = []
    for _ in range(240):
        u0 = rng.random()
        du = rng.uniform(0.0012, 0.0065)
        v_freq = rng.uniform(1.0, 4.5)
        v_phase = rng.random() * math.tau
        intensity = rng.uniform(0.35, 1.0)
        is_white = rng.random() < 0.28
        streaks.append((u0, du, v_freq, v_phase, intensity, is_white))

    # Build fast 1D U lookup buckets for smooth speed
    u_glow = [0.0] * width
    u_white = [0.0] * width
    u_mod_phase = [0.0] * width
    for (u0, du, vf, vp, inten, is_w) in streaks:
        cx = int(u0 * width)
        rad = max(1, int(du * width))
        for dx in range(-rad, rad + 1):
            px = (cx + dx) % width
            falloff = 1.0 - abs(dx) / (rad + 0.6)
            falloff = falloff * falloff
            val = falloff * inten
            if val > u_glow[px]:
                u_glow[px] = val
                u_mod_phase[px] = vp + vf * 0.7
            if is_w:
                u_white[px] = min(1.0, u_white[px] + val * 0.95)

    # Also build soft swirling anime cobalt cloud bands along U
    u_swirl = [
        0.5 + 0.30 * math.sin(i / width * math.tau * 5.0)
            + 0.20 * math.cos(i / width * math.tau * 11.0 + 1.3)
            + 0.12 * math.sin(i / width * math.tau * 23.0 + 0.5)
        for i in range(width)
    ]

    pixels = [0.0] * (width * height * 4)
    for y in range(height):
        v = y / (height - 1)  # 0 near canopy -> 1 deep glowing vanishing core!
        # Vanishing core flare at high v
        core_glow = pow(max(0.0, (v - 0.55) / 0.45), 2.2)
        mid_boost = 0.55 + 0.45 * math.sin(v * math.pi)
        row_off = y * width * 4

        for x in range(width):
            sw = u_swirl[x]
            # Subtle V modulation so streaks dash along tunnel
            dash = 0.62 + 0.38 * math.sin(v * 14.0 + u_mod_phase[x] + sw * 2.5)
            # Stepped anime cel-like contrast on streaks
            st = u_glow[x] * dash * (0.75 + 0.35 * v)
            if st > 0.52:
                st = 0.72 + (st - 0.52) * 0.75
            wh = u_white[x] * (0.55 + 0.45 * dash)

            # Palette: Deep Indigo Void -> Electric Cobalt -> Vivid Cyan -> Pure White Core
            r = 0.015 + 0.04 * sw + 0.24 * st + 0.72 * wh + 0.78 * core_glow
            g = 0.045 + 0.14 * sw + 0.68 * st + 0.88 * wh + 0.92 * core_glow
            b = 0.160 + 0.34 * sw + 0.96 * st + 0.98 * wh + 1.00 * core_glow

            # Darken slightly near canopy rim v < 0.08 to blend cleanly
            edge_fade = min(1.0, v / 0.08) if v < 0.08 else 1.0
            r = min(1.0, r * (0.55 + 0.45 * edge_fade))
            g = min(1.0, g * (0.60 + 0.40 * edge_fade))
            b = min(1.0, b * (0.65 + 0.35 * edge_fade))

            idx = row_off + x * 4
            pixels[idx]     = r
            pixels[idx + 1] = g
            pixels[idx + 2] = b
            pixels[idx + 3] = 1.0

    img.pixels.foreach_set(pixels)
    img.filepath_raw = filepath
    img.file_format = 'PNG'
    img.save()
    img.pack()
    return img


def make_emissive_mat(name, color, strength=4.0, img=None):
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name=name)
    if not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = strength
    if img is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if "Emission Color" in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    else:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = color
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_hyperspace_tunnel(col_name="Hyperspace_Tunnel", compact_ar=False, tex_img=None):
    """
    Builds a jaw-dropping Hyperspace Star-Streak Tunnel positioned strictly OUTSIDE
    the cockpit canopy!
      - compact_ar=False (for Blender Hero Renders): Deep 30m dramatic tunnel + 260 glowing 3D star spears!
      - compact_ar=True  (for native 1:1 USDZ / Scene Viewer AR): Sleek canopy-hugging 4.2m warp envelope
        with dark armored exterior occlusion shell (so it never floats weirdly in a living room!)
        plus animated looping star-spear rings shooting straight past the canopy glass!
    """
    remove_collection(col_name)

    mat_vortex = make_emissive_mat("MF_Hyper_Vortex", (0.25, 0.72, 1.0, 1.0),
                                   strength=3.6 if not compact_ar else 2.2, img=tex_img)
    mat_star_w = make_emissive_mat("MF_Hyper_Star_White", (0.94, 0.98, 1.0, 1.0), strength=14.0 if not compact_ar else 4.5)
    mat_star_c = make_emissive_mat("MF_Hyper_Star_Cyan",  (0.32, 0.88, 1.0, 1.0), strength=10.5 if not compact_ar else 3.5)
    mat_star_b = make_emissive_mat("MF_Hyper_Star_Blue",  (0.18, 0.52, 1.0, 1.0), strength=8.0  if not compact_ar else 2.8)
    mat_shroud = bpy.data.materials.get("MF_Outer_Hull")

    # 1. Paraboloid / Conical Hyperspace Vortex Dome wrapping outside canopy from Y = 3.55 forward!
    #    Centered on canopy sightline (X = 0, Z = 1.22).
    #    IMPORTANT: At Y=3.68, cockpit outer shell has radius ~1.60m; at Y=5.62, nose outer shell has radius ~0.72m.
    #    So keeping the inner vortex envelope at r >= 1.88m at Y=3.60 expanding/tapering forward guarantees ZERO clipping!
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs_u = 48
    if compact_ar:
        # Compact AR canopy warp bubble: wraps neatly from Y=3.55 to Y=9.40!
        profile_yv = [
            (3.55, 1.82, 0.00),
            (4.45, 2.02, 0.12),
            (5.65, 2.05, 0.28),
            (7.10, 1.78, 0.55),
            (8.35, 1.18, 0.80),
            (9.10, 0.45, 0.95),
            (9.35, 0.02, 1.00),
        ]
    else:
        # Deep cinematic hero render tunnel: Y=3.55 out to Y=34.0!
        profile_yv = [
            (3.55, 1.92, 0.00),
            (4.80, 2.45, 0.08),
            (7.50, 3.30, 0.22),
            (12.5, 4.10, 0.42),
            (19.5, 4.20, 0.64),
            (26.5, 3.10, 0.82),
            (31.5, 1.45, 0.94),
            (34.0, 0.04, 1.00),
        ]

    z_ctr = 1.22
    rings = []
    for (yv, rv, vv) in profile_yv:
        ring = []
        for i in range(segs_u):
            a = (i / segs_u) * math.tau
            ring.append(bm.verts.new(Vector((rv * math.cos(a), yv, z_ctr + rv * math.sin(a)))))
        rings.append((ring, vv))

    # Faces facing INWARD toward cockpit!
    for r_i in range(len(rings) - 1):
        r0, v0 = rings[r_i]
        r1, v1 = rings[r_i + 1]
        for i in range(segs_u):
            inext = (i + 1) % segs_u
            u0 = i / segs_u
            u1 = (i + 1) / segs_u
            # Inward normal along -radial: (r0[i], r1[i], r1[inext], r0[inext])
            f = bm.faces.new((r0[i], r1[i], r1[inext], r0[inext]))
            uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
            f.smooth = True

    mesh_v = bpy.data.meshes.new("Hyperspace_Vortex_Envelope")
    bm.to_mesh(mesh_v)
    bm.free()
    obj_v = bpy.data.objects.new("Hyperspace_Vortex_Envelope", mesh_v)
    link_obj(obj_v, col_name)
    obj_v.data.materials.append(mat_vortex)

    # For AR USDZ: add a clean dark outer shroud covering the back/sides of the compact bubble so outside view is tidy!
    if compact_ar and mat_shroud is not None:
        bm_s = bmesh.new()
        s_rings = []
        for (yv, rv, _) in profile_yv:
            ro = rv + 0.06
            ring = []
            for i in range(segs_u):
                a = (i / segs_u) * math.tau
                ring.append(bm_s.verts.new(Vector((ro * math.cos(a), yv, z_ctr + ro * math.sin(a)))))
            s_rings.append(ring)
        for r_i in range(len(s_rings) - 1):
            for i in range(segs_u):
                inext = (i + 1) % segs_u
                # Outward normal
                f = bm_s.faces.new((s_rings[r_i][i], s_rings[r_i][inext], s_rings[r_i+1][inext], s_rings[r_i+1][i]))
                f.smooth = True
        mesh_s = bpy.data.meshes.new("Hyperspace_AR_Outer_Shroud")
        bm_s.to_mesh(mesh_s); bm_s.free()
        obj_s = bpy.data.objects.new("Hyperspace_AR_Outer_Shroud", mesh_s)
        link_obj(obj_s, col_name)
        obj_s.data.materials.append(mat_shroud)

    # 2. 3D Needle-Sharp Luminous Star-Streak Spears rushing past the canopy!
    #    We build 2 animated wave groups for AR looping (or 1 massive rich cloud for hero renders)!
    rng = random.Random(2026)

    def add_spear(bm_t, cx, y0, y1, cz, rad, mat_idx):
        # 4-sided diamond needle tapering cleanly to sharp tips at both ends!
        v_tip0 = bm_t.verts.new(Vector((cx, y0, cz)))
        v_tip1 = bm_t.verts.new(Vector((cx, y1, cz)))
        ym0 = y0 + (y1 - y0) * 0.14
        ym1 = y0 + (y1 - y0) * 0.86
        offs = [(rad, 0), (0, rad), (-rad, 0), (0, -rad)]
        rm0 = [bm_t.verts.new(Vector((cx + ox, ym0, cz + oz))) for ox, oz in offs]
        rm1 = [bm_t.verts.new(Vector((cx + ox, ym1, cz + oz))) for ox, oz in offs]
        for k in range(4):
            kn = (k + 1) % 4
            bm_t.faces.new((v_tip0, rm0[kn], rm0[k])).material_index = mat_idx
            bm_t.faces.new((rm0[k], rm0[kn], rm1[kn], rm1[k])).material_index = mat_idx
            bm_t.faces.new((rm1[k], rm1[kn], v_tip1)).material_index = mat_idx

    if not compact_ar:
        bm_st = bmesh.new()
        for idx in range(280):
            ang = rng.random() * math.tau
            # Concentrate denser streaks around upper/side canopy & front bullseye sightline!
            y_start = rng.uniform(4.2, 26.5)
            streak_len = rng.uniform(2.2, 7.8)
            y_end = y_start + streak_len
            # Min safe radius so zero spears penetrate the cockpit shell (at Y<=5.9 keep r >= 1.72; at Y>6.1 allow central stars!)
            if y_start < 6.1:
                rad_ring = rng.uniform(1.78, 3.15)
            else:
                rad_ring = rng.uniform(0.18, 3.65)
            cx = rad_ring * math.cos(ang)
            cz = z_ctr + rad_ring * math.sin(ang)
            spear_r = rng.uniform(0.012, 0.042) * (1.0 + (y_start - 4.0) * 0.03)
            m_idx = 0 if (idx % 4 == 0) else (1 if idx % 2 == 0 else 2)
            add_spear(bm_st, cx, y_start, y_end, cz, spear_r, m_idx)

        mesh_st = bpy.data.meshes.new("Hyperspace_Star_Spears")
        bm_st.to_mesh(mesh_st); bm_st.free()
        obj_st = bpy.data.objects.new("Hyperspace_Star_Spears", mesh_st)
        link_obj(obj_st, col_name)
        for m in (mat_star_w, mat_star_c, mat_star_b):
            obj_st.data.materials.append(m)
    else:
        # Animated looping star-spear wave objects for Apple USDZ & Android AR!
        # 2 staggered waves translating smoothly from Y=+1.6 -> Y=-1.6 inside the canopy warp bubble!
        scene = bpy.context.scene
        scene.frame_start = 1
        scene.frame_end = 96
        scene.render.fps = 24
        for w_idx in range(2):
            bm_st = bmesh.new()
            for idx in range(64):
                ang = rng.random() * math.tau
                y_base = rng.uniform(5.95, 8.15)
                slen = rng.uniform(0.65, 1.35)
                rad_ring = rng.uniform(0.14, 1.45) if y_base > 6.35 else rng.uniform(0.95, 1.68)
                cx = rad_ring * math.cos(ang)
                cz = z_ctr + rad_ring * math.sin(ang)
                add_spear(bm_st, cx, y_base, y_base + slen, cz, rng.uniform(0.008, 0.022), idx % 3)
            mesh_st = bpy.data.meshes.new(f"Hyperspace_AR_Wave_{w_idx}")
            bm_st.to_mesh(mesh_st); bm_st.free()
            obj_st = bpy.data.objects.new(f"Hyperspace_AR_Wave_{w_idx}", mesh_st)
            link_obj(obj_st, col_name)
            for m in (mat_star_w, mat_star_c, mat_star_b):
                obj_st.data.materials.append(m)
            # Smooth pulsating/streaming oscillation along -Y (strictly keeping inside the bubble!)
            for frame, dy in [(1, 0.35 if w_idx == 0 else -0.35),
                              (48, -0.35 if w_idx == 0 else 0.35),
                              (96, 0.35 if w_idx == 0 else -0.35)]:
                obj_st.location = (0.0, dy, 0.0)
                obj_st.keyframe_insert(data_path="location", frame=frame)


def setup_cinematic_hyperspace_lighting():
    """
    Sets up dramatic 80s/90s Sci-Fi Anime contrast lighting:
      - Electric cyan-blue hyperspace flood streaming from the front canopy (+Y -> -Y)
      - Warm ivory-amber practical corridor lighting from the hallway light boxes
      - Crisp subtle instrument uplight inside the cockpit
      - Subtle Compositor Fog Glow bloom for authentic retro-anime film halation!
    """
    remove_collection("Lights")
    scene = bpy.context.scene

    # Deep space world (pitch cobalt-black outside so hyperspace streaks pop!)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("HyperspaceWorld")
    world = scene.world
    if not world.use_nodes:
        world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.008, 0.025, 0.075, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    def add_area(name, loc, target, energy, color, size_x, size_y=None):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        if size_y is not None:
            ld.shape = 'RECTANGLE'
            ld.size = size_x
            ld.size_y = size_y
        else:
            ld.size = size_x
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = Vector(target) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(lo, "Lights")
        return lo

    def add_point(name, loc, energy, color, radius=0.18):
        ld = bpy.data.lights.new(name, type='POINT')
        ld.energy = energy
        ld.color = color
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        link_obj(lo, "Lights")
        return lo

    # 1. Hero Hyperspace Flood pouring IN through the canopy glass!
    add_area("Key_Hyperspace_Beam",   (0.0, 5.45, 1.38), (0.0, 1.0, 0.95), 340.0, (0.32, 0.78, 1.00), 1.25, 0.95)
    add_area("Hyperspace_Rim_Left",   (-1.15, 4.85, 1.48), (0.35, 3.2, 1.05), 115.0, (0.28, 0.74, 1.00), 0.9, 0.7)
    add_area("Hyperspace_Rim_Right",  ( 1.15, 4.85, 1.48), (-0.35, 3.2, 1.05), 115.0, (0.28, 0.74, 1.00), 0.9, 0.7)

    # 2. Cockpit Practical Ambient & Console Uplight (subtle warm/cyan balance)
    add_point("Cockpit_Dash_Glow",    (0.0, 4.55, 1.12), 26.0, (0.45, 0.90, 1.00), 0.25)
    add_point("Cockpit_Rear_Console", (0.0, 2.55, 1.65), 32.0, (0.95, 0.84, 0.72), 0.35)
    add_area("Cockpit_Overhead_Wash", (0.0, 3.15, 2.12), (0.0, 3.15, 0.0), 42.0, (0.72, 0.88, 1.00), 1.1, 0.8)

    # 3. Warm Ivory/Amber Corridor Practical Lighting (iconic warm-vs-cool Star Wars contrast!)
    add_area("Hallway_Warm_Key1",     (0.0, 1.32, 2.12), (0.0, 1.25, 0.0), 68.0, (1.00, 0.90, 0.74), 0.95, 0.65)
    add_area("Hallway_Warm_Key2",     (0.0, 0.25, 2.12), (0.0, 0.25, 0.0), 62.0, (1.00, 0.88, 0.70), 0.95, 0.65)
    add_area("Hallway_Elbow_Warm",    (-0.95, -0.95, 2.08), (-0.95, -0.95, 0.0), 52.0, (1.00, 0.86, 0.68), 0.85, 0.65)
    add_area("Hallway_Arm_Warm",      (-2.05, -1.62, 2.08), (-2.05, -1.62, 0.0), 45.0, (1.00, 0.84, 0.65), 0.85, 0.65)

    # Subtle bounce fill right behind hero camera so doorway pads never crush pitch black
    add_point("Hallway_Camera_Fill",  (0.0, -0.45, 1.45), 22.0, (1.00, 0.92, 0.80), 0.45)

    # Boost emissive console LEDs & canopy glass transparency cleanly for hero renders
    mat_glass = bpy.data.materials.get("MF_Canopy_Glass")
    if mat_glass and mat_glass.use_nodes:
        bsdf = next((n for n in mat_glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.55, 0.88, 1.0, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.06
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = 0.09
            if hasattr(mat_glass, "blend_method"):
                try:
                    mat_glass.blend_method = 'BLEND'
                except Exception:
                    pass

    # Color management: AgX Punchy / High Contrast for crisp cinematic anime pop!
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = 0.15


def render_hero_views():
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = 'PNG'
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 64

    remove_collection("Cameras")

    def shoot(name, loc, target, lens, filepath):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 150.0
        co = bpy.data.objects.new(name, cd)
        co.location = loc
        co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        link_obj(co, "Cameras")
        scene.camera = co
        scene.render.filepath = filepath
        bpy.ops.render.render(write_still=True)
        print("Rendered:", filepath)

    hero_hallway = os.path.join(RENDERS_DIR, "04_hyperspace_hallway_hero.png")
    hero_cockpit = os.path.join(RENDERS_DIR, "04b_hyperspace_cockpit_hero.png")
    hero_rear    = os.path.join(RENDERS_DIR, "04c_hyperspace_rear_hallway.png")

    # 1. Hero 1:1 Hallway View (standing at Y=-0.34, eye height 1.56 looking through doorway into hyperspace!)
    shoot("Cam_Hero_Hallway", (0.0, -0.34, 1.54), (0.0, 5.60, 1.22), 21.0, hero_hallway)
    # 2. Hero Cockpit View (standing right behind Han & Chewie's seats looking straight into hyperspace!)
    shoot("Cam_Hero_Cockpit", (0.0, 3.24, 1.54), (0.0, 5.80, 1.20), 21.0, hero_cockpit)
    # 3. Hero Rear View (looking back across the glowing console wall down the 60-deg padded corridor!)
    shoot("Cam_Hero_Rear",    (0.0, 4.18, 1.48), (-0.18, 1.20, 1.22), 22.0, hero_rear)

    # Copy hero hallway render as assets/poster.png
    shutil.copy2(hero_hallway, os.path.join(ASSETS_DIR, "poster.png"))
    print("Copied poster:", os.path.join(ASSETS_DIR, "poster.png"))


def select_collections(col_names):
    bpy.ops.object.select_all(action='DESELECT')
    count = 0
    for cname in col_names:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for obj in col.objects:
            if obj.type == 'MESH':
                obj.hide_viewport = False
                obj.hide_render = False
                obj.select_set(True)
                count += 1
    return count


def export_all_assets(tex_img):
    # 1. Export CLEAN 1:1 WebGL/WebXR GLB (NO baked hyperspace — Three.js renders 60fps GLSL Anime Hyperspace!)
    n_clean = select_collections(["Falcon_Shell", "Falcon_Hallway", "Falcon_Cockpit_Interior"])
    glb_clean = os.path.join(ASSETS_DIR, "falcon_cockpit.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_clean,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_lights=False,
        export_cameras=False,
        export_animations=False,
    )
    print(f"Exported clean WebGL/WebXR GLB ({n_clean} meshes): {glb_clean} ({os.path.getsize(glb_clean)/1024:.1f} KB)")

    # 2. Swap Hyperspace_Tunnel to compact AR-friendly animated warp bubble for Native USDZ & Scene Viewer!
    build_hyperspace_tunnel(col_name="Hyperspace_Tunnel", compact_ar=True, tex_img=tex_img)

    n_ar = select_collections(["Falcon_Shell", "Falcon_Hallway", "Falcon_Cockpit_Interior", "Hyperspace_Tunnel"])

    # Export Standalone Android ARCore Scene Viewer GLB (with animated hyperspace tunnel!)
    glb_ar = os.path.join(ASSETS_DIR, "falcon_cockpit_ar.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_ar,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_lights=False,
        export_cameras=False,
        export_animations=True,
    )
    print(f"Exported AR Scene Viewer GLB ({n_ar} meshes): {glb_ar} ({os.path.getsize(glb_ar)/1024:.1f} KB)")

    # Export Native 1:1 Apple iOS Quick Look USDZ (with embedded texture & animated hyperspace tunnel!)
    usdz_ar = os.path.join(ASSETS_DIR, "falcon_cockpit_ar.usdz")
    try:
        bpy.ops.wm.usd_export(
            filepath=usdz_ar,
            selected_objects_only=True,
            export_animation=True,
            export_materials=True,
            generate_preview_surface=True,
            export_textures=True,
            use_instancing=False,
        )
        print(f"Exported Apple 1:1 AR USDZ ({n_ar} meshes): {usdz_ar} ({os.path.getsize(usdz_ar)/1024:.1f} KB)")
    except Exception as e:
        print("USD export with full args failed, trying fallback args:", e)
        bpy.ops.wm.usd_export(
            filepath=usdz_ar,
            selected_objects_only=True,
            export_animation=True,
            export_materials=True,
        )
        print(f"Exported Apple 1:1 AR USDZ (fallback): {usdz_ar} ({os.path.getsize(usdz_ar)/1024:.1f} KB)")


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    tex_path = os.path.join(ASSETS_DIR, "hyperspace_vortex.png")
    tex_img = generate_hyperspace_vortex_texture(tex_path, width=1024, height=512)

    # Build full cinematic deep hyperspace tunnel for hero progress renders
    build_hyperspace_tunnel(col_name="Hyperspace_Tunnel", compact_ar=False, tex_img=tex_img)
    setup_cinematic_hyperspace_lighting()

    # Save hero blend file with deep hyperspace
    bpy.ops.wm.save_as_mainfile(filepath=HERO_BLEND)

    # Render all 3 cinematic 1600x900 hero progress renders!
    render_hero_views()

    # Export all 1:1 GLB + USDZ assets!
    export_all_assets(tex_img)
    print("Stage 4 & 5 ALL COMPLETE!")


if __name__ == "__main__":
    main()
