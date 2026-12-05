"""
Stage 5: Photorealistic "Used Future" ILM 1977 Look-Dev, PBR Texture Suite,
Smart Metric Box UVs + Fitted CRT Screen UVs, Cycles OptiX Hero Renders,
and Textured 1:1 GLB / Apple USDZ Exports!

Generates compact, tileable photorealistic PBR textures (Albedo + Normal + Roughness/Metallic)
using NumPy directly inside Blender 5.3, wires complete Principled BSDF shader trees,
renders 4 ray-traced Cycles OptiX photoreal shots, and exports:
  - assets/falcon_cockpit.glb      (Textured PBR 1:1 model for Three.js Photo + Anime modes & WebXR)
  - assets/falcon_cockpit_ar.usdz  (Textured 1:1 Apple Quick Look AR w/ photoreal animated hyperspace)
  - assets/falcon_cockpit_ar.glb   (Textured 1:1 Android Scene Viewer AR w/ photoreal animated hyperspace)
"""
import math
import os
import random
import shutil
import numpy as np
import bpy
import bmesh
from mathutils import Vector

PROJECT_DIR = r"C:\Users\paque\.gemini\antigravity\scratch\millennium-falcon-hyperspace-ar"
RENDERS_DIR = os.path.join(PROJECT_DIR, "renders")
BLENDER_DIR = os.path.join(PROJECT_DIR, "blender")
ASSETS_DIR  = os.path.join(PROJECT_DIR, "assets")
TEX_DIR     = os.path.join(ASSETS_DIR, "textures")
BLEND_BASE  = os.path.join(BLENDER_DIR, "millennium_falcon_cockpit.blend")
BLEND_PHOTO = os.path.join(BLENDER_DIR, "millennium_falcon_photoreal.blend")

os.makedirs(TEX_DIR, exist_ok=True)


# =============================================================================
# 1. FAST SEAMLESS NUMPY PROCEDURAL PBR TEXTURE GENERATOR
# =============================================================================

def tileable_noise(size, freq, seed=0):
    """Smooth bilinear-interpolated periodic value noise on a [size x size] grid."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    coords = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    i0 = np.floor(coords).astype(np.int32) % freq
    i1 = (i0 + 1) % freq
    f = coords - np.floor(coords)
    f = f * f * (3.0 - 2.0 * f)
    fx = f[None, :]
    fy = f[:, None]
    v00 = grid[i0[:, None], i0[None, :]]
    v10 = grid[i0[:, None], i1[None, :]]
    v01 = grid[i1[:, None], i0[None, :]]
    v11 = grid[i1[:, None], i1[None, :]]
    top = v00 * (1.0 - fx) + v10 * fx
    bot = v01 * (1.0 - fx) + v11 * fx
    return top * (1.0 - fy) + bot * fy


def tileable_fbm(size, base_freq=8, octaves=5, persistence=0.52, seed=1):
    acc = np.zeros((size, size), dtype=np.float32)
    amp = 1.0
    norm = 0.0
    f = base_freq
    for o in range(octaves):
        if f > size // 2:
            break
        acc += amp * tileable_noise(size, f, seed=seed + o * 37)
        norm += amp
        amp *= persistence
        f *= 2
    return acc / max(norm, 1e-6)


def tileable_aniso_noise(size, fx, fy, seed=10):
    """Anisotropic periodic noise for brushed metal, scratches, and vertical oil streaks."""
    rng = np.random.default_rng(seed)
    grid = rng.random((fy, fx), dtype=np.float32)
    cx = np.linspace(0, fx, size, endpoint=False, dtype=np.float32)
    cy = np.linspace(0, fy, size, endpoint=False, dtype=np.float32)
    ix0 = np.floor(cx).astype(np.int32) % fx
    ix1 = (ix0 + 1) % fx
    iy0 = np.floor(cy).astype(np.int32) % fy
    iy1 = (iy0 + 1) % fy
    tx = cx - np.floor(cx); tx = tx * tx * (3.0 - 2.0 * tx)
    ty = cy - np.floor(cy); ty = ty * ty * (3.0 - 2.0 * ty)
    v00 = grid[iy0[:, None], ix0[None, :]]
    v10 = grid[iy0[:, None], ix1[None, :]]
    v01 = grid[iy1[:, None], ix0[None, :]]
    v11 = grid[iy1[:, None], ix1[None, :]]
    return (v00 * (1 - tx[None, :]) + v10 * tx[None, :]) * (1 - ty[:, None]) + \
           (v01 * (1 - tx[None, :]) + v11 * tx[None, :]) * ty[:, None]


def height_to_normal(height, strength=3.0):
    """Converts a [H, W] periodic heightfield in 0..1 to a tangent-space RGB normal map."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv_len) * 0.5 + 0.5,
                    (ny * inv_len) * 0.5 + 0.5,
                    (nz * inv_len) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb, 0.0, 1.0)


def save_np_image(name, arr_rgb, filepath, colorspace='sRGB', fmt='JPEG', quality=88):
    """Saves a [H, W, 3] or [H, W] float32 array in 0..1 via Blender Image API and packs it."""
    if arr_rgb.ndim == 2:
        arr_rgb = np.stack([arr_rgb, arr_rgb, arr_rgb], axis=-1)
    h, w, _ = arr_rgb.shape
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(arr_rgb, 0.0, 1.0)

    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name, width=w, height=h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = fmt
    scene = bpy.context.scene
    old_fmt = scene.render.image_settings.file_format
    old_q = scene.render.image_settings.quality
    scene.render.image_settings.file_format = fmt
    scene.render.image_settings.quality = quality
    img.save_render(filepath=filepath) if False else img.save()
    scene.render.image_settings.file_format = old_fmt
    scene.render.image_settings.quality = old_q
    # Reload cleanly from disk so glTF/USDZ gets compressed JPEG/PNG directly!
    bpy.data.images.remove(img)
    loaded = bpy.data.images.load(filepath, check_existing=False)
    loaded.name = name
    try:
        loaded.colorspace_settings.name = colorspace
    except Exception:
        pass
    loaded.pack()
    return loaded


def generate_all_pbr_textures():
    """Creates a compact, museum-grade photorealistic 'Used Future' PBR texture library."""
    S = 512
    tex = {}

    # --- 1. AGED QUILTED CORRIDOR VINYL (Pebbled leatherette + warm tobacco grime) ---
    grain = tileable_fbm(S, 32, 4, 0.58, seed=101)
    broad = tileable_fbm(S, 4, 4, 0.55, seed=102)
    smudge = np.clip((tileable_fbm(S, 6, 3, 0.5, seed=103) - 0.48) * 2.2, 0.0, 1.0)
    # Subtle micro-stitch / vinyl pebble
    pebble = 0.55 * grain + 0.45 * tileable_noise(S, 128, seed=104)
    h_vinyl = 0.65 * pebble + 0.35 * broad

    col_clean = np.array([0.80, 0.77, 0.70], dtype=np.float32)
    col_grime = np.array([0.48, 0.44, 0.37], dtype=np.float32)
    mix_v = np.clip(0.18 + 0.42 * smudge + 0.22 * (1.0 - broad) + 0.10 * (1.0 - grain), 0.0, 0.85)
    alb_vinyl = col_clean * (1.0 - mix_v[:, :, None]) + col_grime * mix_v[:, :, None]
    rough_vinyl = np.clip(0.42 + 0.32 * smudge + 0.14 * (1.0 - pebble), 0.30, 0.84)
    norm_vinyl = height_to_normal(h_vinyl, strength=2.6)

    tex['vinyl_col']   = save_np_image("Tex_Vinyl_Col",   alb_vinyl,   os.path.join(TEX_DIR, "vinyl_col.jpg"), 'sRGB', 'JPEG')
    tex['vinyl_rough'] = save_np_image("Tex_Vinyl_Rough", rough_vinyl, os.path.join(TEX_DIR, "vinyl_rough.jpg"), 'Non-Color', 'JPEG')
    tex['vinyl_norm']  = save_np_image("Tex_Vinyl_Norm",  norm_vinyl,  os.path.join(TEX_DIR, "vinyl_norm.png"), 'Non-Color', 'PNG')

    # --- 2. WEATHERED CORELLIAN PAINTED HULL STEEL (Scratches, soot streaks, subtle panel lines) ---
    base_n = tileable_fbm(S, 6, 5, 0.55, seed=201)
    streaks = tileable_aniso_noise(S, 48, 6, seed=202) * 0.65 + tileable_aniso_noise(S, 96, 12, seed=203) * 0.35
    scratch_h = tileable_aniso_noise(S, 8, 128, seed=204)
    scratch_v = tileable_aniso_noise(S, 128, 8, seed=205)
    scratches = np.clip((np.maximum(scratch_h, scratch_v) - 0.84) * 7.5, 0.0, 1.0)
    chips = np.clip((tileable_fbm(S, 24, 3, 0.6, seed=206) - 0.72) * 5.0, 0.0, 1.0)
    # Subtle welded plate seam grid
    yy, xx = np.mgrid[0:S, 0:S]
    seam = ((xx % 256 < 2) | (yy % 256 < 2)).astype(np.float32)
    grime_h = np.clip(0.35 * streaks + 0.45 * (1.0 - base_n) + 0.35 * seam, 0.0, 1.0)

    paint_c = np.array([0.52, 0.54, 0.56], dtype=np.float32)
    soot_c  = np.array([0.22, 0.24, 0.26], dtype=np.float32)
    bare_c  = np.array([0.76, 0.78, 0.80], dtype=np.float32)
    alb_hull = paint_c * (1.0 - grime_h[:, :, None] * 0.62) + soot_c * (grime_h[:, :, None] * 0.62)
    wear_m = np.clip(scratches * 0.7 + chips * 0.55, 0.0, 1.0)
    alb_hull = alb_hull * (1.0 - wear_m[:, :, None] * 0.65) + bare_c * (wear_m[:, :, None] * 0.65)
    rough_hull = np.clip(0.46 + 0.30 * grime_h - 0.28 * wear_m, 0.18, 0.85)
    h_hull = np.clip(0.55 + 0.25 * base_n - 0.18 * seam - 0.20 * chips + 0.12 * scratches, 0.0, 1.0)
    norm_hull = height_to_normal(h_hull, strength=3.4)

    tex['hull_col']   = save_np_image("Tex_Hull_Col",   alb_hull,   os.path.join(TEX_DIR, "hull_col.jpg"), 'sRGB', 'JPEG')
    tex['hull_rough'] = save_np_image("Tex_Hull_Rough", rough_hull, os.path.join(TEX_DIR, "hull_rough.jpg"), 'Non-Color', 'JPEG')
    tex['hull_norm']  = save_np_image("Tex_Hull_Norm",  norm_hull,  os.path.join(TEX_DIR, "hull_norm.png"), 'Non-Color', 'PNG')

    # --- 3. AVIATION SATIN-ENAMEL DARK CONSOLE METAL (Ultra-fine aircraft grain + oily wear + micro-scratches) ---
    crinkle = tileable_noise(S, 256, seed=301) * 0.65 + tileable_noise(S, 128, seed=302) * 0.35
    oily = tileable_fbm(S, 4, 4, 0.50, seed=303)
    fine_sc = np.clip((tileable_aniso_noise(S, 140, 14, seed=304) - 0.87) * 8.5, 0.0, 1.0)

    c_dark = np.array([0.10, 0.12, 0.15], dtype=np.float32)
    c_mid  = np.array([0.17, 0.20, 0.24], dtype=np.float32)
    c_sc   = np.array([0.52, 0.57, 0.64], dtype=np.float32)
    alb_con = c_dark * (1.0 - oily[:, :, None] * 0.65) + c_mid * (oily[:, :, None] * 0.65)
    alb_con = alb_con * (1.0 - fine_sc[:, :, None] * 0.42) + c_sc * (fine_sc[:, :, None] * 0.42)
    rough_con = np.clip(0.28 + 0.34 * (1.0 - oily) + 0.08 * crinkle - 0.16 * fine_sc, 0.20, 0.72)
    norm_con = height_to_normal(crinkle * 0.45 + oily * 0.15 - fine_sc * 0.40, strength=1.15)

    tex['console_col']   = save_np_image("Tex_Console_Col",   alb_con,   os.path.join(TEX_DIR, "console_col.jpg"), 'sRGB', 'JPEG')
    tex['console_rough'] = save_np_image("Tex_Console_Rough", rough_con, os.path.join(TEX_DIR, "console_rough.jpg"), 'Non-Color', 'JPEG')
    tex['console_norm']  = save_np_image("Tex_Console_Norm",  norm_con,  os.path.join(TEX_DIR, "console_norm.png"), 'Non-Color', 'PNG')

    # --- 4. SCUFFED INDUSTRIAL STEEL FLOOR GRATE (Boot wear + oil grime + bright brushed steel) ---
    brush = tileable_aniso_noise(S, 12, 160, seed=401) * 0.6 + tileable_aniso_noise(S, 160, 12, seed=402) * 0.4
    oil_p = tileable_fbm(S, 6, 4, 0.55, seed=403)
    scuff = np.clip((tileable_fbm(S, 14, 4, 0.58, seed=404) - 0.52) * 2.8, 0.0, 1.0)
    f_dark = np.array([0.14, 0.15, 0.17], dtype=np.float32)
    f_brt  = np.array([0.46, 0.49, 0.53], dtype=np.float32)
    alb_flr = f_dark * (1.0 - (0.35 * brush + 0.55 * scuff)[:, :, None]) + f_brt * (0.35 * brush + 0.55 * scuff)[:, :, None]
    alb_flr *= (0.72 + 0.28 * oil_p[:, :, None])
    rough_flr = np.clip(0.24 + 0.48 * (1.0 - scuff) + 0.16 * (1.0 - brush), 0.18, 0.80)
    norm_flr = height_to_normal(brush * 0.5 + scuff * 0.35 + oil_p * 0.15, strength=3.6)

    tex['floor_col']   = save_np_image("Tex_Floor_Col",   alb_flr,   os.path.join(TEX_DIR, "floor_col.jpg"), 'sRGB', 'JPEG')
    tex['floor_rough'] = save_np_image("Tex_Floor_Rough", rough_flr, os.path.join(TEX_DIR, "floor_rough.jpg"), 'Non-Color', 'JPEG')
    tex['floor_norm']  = save_np_image("Tex_Floor_Norm",  norm_flr,  os.path.join(TEX_DIR, "floor_norm.png"), 'Non-Color', 'PNG')

    # --- 5. DISTRESSED SADDLE-TAN AVIATION LEATHER (Pilot & passenger bucket seats!) ---
    l_grain = tileable_fbm(S, 40, 4, 0.6, seed=501)
    l_crease = np.abs(tileable_aniso_noise(S, 8, 28, seed=502) - 0.5) * 2.0
    l_wear = tileable_fbm(S, 5, 4, 0.54, seed=503)
    h_leath = 0.50 * l_grain + 0.32 * l_crease + 0.18 * l_wear

    l_light = np.array([0.66, 0.48, 0.30], dtype=np.float32)
    l_deep  = np.array([0.30, 0.20, 0.12], dtype=np.float32)
    mix_l = np.clip(0.18 + 0.52 * (1.0 - l_wear) + 0.22 * (1.0 - l_crease), 0.0, 0.88)
    alb_leath = l_light * (1.0 - mix_l[:, :, None]) + l_deep * mix_l[:, :, None]
    rough_leath = np.clip(0.34 + 0.36 * (1.0 - l_wear) + 0.12 * (1.0 - l_grain), 0.26, 0.78)
    norm_leath = height_to_normal(h_leath, strength=3.8)

    tex['leather_col']   = save_np_image("Tex_Leather_Col",   alb_leath,   os.path.join(TEX_DIR, "leather_col.jpg"), 'sRGB', 'JPEG')
    tex['leather_rough'] = save_np_image("Tex_Leather_Rough", rough_leath, os.path.join(TEX_DIR, "leather_rough.jpg"), 'Non-Color', 'JPEG')
    tex['leather_norm']  = save_np_image("Tex_Leather_Norm",  norm_leath,  os.path.join(TEX_DIR, "leather_norm.png"), 'Non-Color', 'PNG')

    # --- 6. BRUSHED CHROME & HYDRAULIC STEEL ---
    ch_brush = tileable_aniso_noise(S, 8, 192, seed=601)
    ch_var   = tileable_fbm(S, 6, 3, 0.5, seed=602)
    alb_ch = np.stack([0.74 + 0.12 * ch_brush, 0.76 + 0.12 * ch_brush, 0.79 + 0.12 * ch_brush], axis=-1) * (0.86 + 0.14 * ch_var[:, :, None])
    rough_ch = np.clip(0.16 + 0.22 * (1.0 - ch_brush) + 0.12 * (1.0 - ch_var), 0.12, 0.44)
    norm_ch = height_to_normal(ch_brush * 0.75 + ch_var * 0.25, strength=2.0)

    tex['chrome_col']   = save_np_image("Tex_Chrome_Col",   alb_ch,   os.path.join(TEX_DIR, "chrome_col.jpg"), 'sRGB', 'JPEG')
    tex['chrome_rough'] = save_np_image("Tex_Chrome_Rough", rough_ch, os.path.join(TEX_DIR, "chrome_rough.jpg"), 'Non-Color', 'JPEG')
    tex['chrome_norm']  = save_np_image("Tex_Chrome_Norm",  norm_ch,  os.path.join(TEX_DIR, "chrome_norm.png"), 'Non-Color', 'PNG')

    # --- 7. HIGH-DETAIL PHOSPHOR VECTOR CRT RADAR (GREEN) & NAVICOMPUTER (CYAN) ---
    u = np.linspace(-1.0, 1.0, S, dtype=np.float32)[None, :]
    v = np.linspace(-1.0, 1.0, S, dtype=np.float32)[:, None]
    rad = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)
    scan = 0.82 + 0.18 * np.sin(v * S * 0.55)
    vig = np.clip(1.0 - 0.55 * (rad ** 2.4), 0.12, 1.0)

    # Green Target Radar Scope
    ring1 = np.exp(-((rad - 0.26) * 48.0) ** 2)
    ring2 = np.exp(-((rad - 0.54) * 48.0) ** 2)
    ring3 = np.exp(-((rad - 0.82) * 42.0) ** 2)
    cross = np.exp(-((u) * 58.0) ** 2) * (rad < 0.86) + np.exp(-((v) * 58.0) ** 2) * (rad < 0.86)
    # Radar sweep wedge
    sweep_a = (ang - 0.65) % (2.0 * math.pi)
    sweep = np.exp(-sweep_a * 2.8) * (rad < 0.83) * 0.68
    sweep_edge = np.exp(-((sweep_a) * 35.0) ** 2) * (rad < 0.83)
    # Glowing target blips
    blips = (np.exp(-(((u - 0.34)**2 + (v - 0.22)**2) * 420.0)) +
             np.exp(-(((u + 0.42)**2 + (v - 0.18)**2) * 520.0)) +
             np.exp(-(((u - 0.12)**2 + (v + 0.48)**2) * 480.0)))
    g_lum = np.clip(0.08 + (ring1 + ring2 + ring3) * 0.65 + cross * 0.55 + sweep + sweep_edge * 0.9 + blips * 1.4, 0.0, 1.4) * scan * vig
    crt_green = np.stack([g_lum * 0.22 + blips * 0.55, g_lum * 0.96, g_lum * 0.38 + blips * 0.35], axis=-1)
    tex['crt_green'] = save_np_image("Tex_CRT_Green", crt_green, os.path.join(TEX_DIR, "crt_green.jpg"), 'sRGB', 'JPEG', quality=92)

    # Cyan Navicomputer / Astrogation Display
    grid_x = np.exp(-((np.abs((u * 5.0 + 0.5) % 1.0 - 0.5)) * 42.0) ** 2) * 0.35
    grid_y = np.exp(-((np.abs((v * 5.0 + 0.5) % 1.0 - 0.5)) * 42.0) ** 2) * 0.35
    # Astrogation hyperspace curve + glowing rings
    nav_ring = np.exp(-((rad - 0.42) * 44.0) ** 2) + np.exp(-((rad - 0.70) * 38.0) ** 2) * 0.6
    nav_arc = np.exp(-(((v - 0.32 * np.sin(u * 3.2)) * 34.0) ** 2)) * (np.abs(u) < 0.85)
    # Telemetry bars along top/bottom
    bars = ((np.abs(v) > 0.74) & (np.abs(v) < 0.84) & ((np.floor((u + 1.0) * 14.0) % 2) == 0)).astype(np.float32) * 0.72
    c_lum = np.clip(0.10 + grid_x + grid_y + nav_ring * 0.85 + nav_arc * 0.95 + bars, 0.0, 1.35) * scan * vig
    crt_cyan = np.stack([c_lum * 0.26, c_lum * 0.84, c_lum * 1.00], axis=-1)
    tex['crt_cyan'] = save_np_image("Tex_CRT_Cyan", crt_cyan, os.path.join(TEX_DIR, "crt_cyan.jpg"), 'sRGB', 'JPEG', quality=92)

    # --- 8. FROSTED CORRIDOR FLUORESCENT LIGHT BOX DIFFUSER ---
    fl_tube = np.exp(-((np.abs(v) - 0.34) * 3.2) ** 2) * 0.55 + np.exp(-(v * 2.2) ** 2) * 0.35
    fl_rib = 0.92 + 0.08 * np.sin(u * 120.0)
    fl_edge = np.clip(1.0 - 0.45 * (u ** 4 + v ** 4), 0.35, 1.0)
    fl_lum = np.clip((0.58 + fl_tube * 0.52) * fl_rib * fl_edge, 0.25, 1.0)
    light_diff = np.stack([fl_lum * 1.00, fl_lum * 0.92, fl_lum * 0.78], axis=-1)
    tex['light_diff'] = save_np_image("Tex_Light_Diffuser", light_diff, os.path.join(TEX_DIR, "light_diff.jpg"), 'sRGB', 'JPEG', quality=90)

    # --- 9. PHOTOREALISTIC ILM 1977 OPTICAL-PRINTER HYPERSPACE VORTEX (1536 x 768) ---
    W, H = 1536, 768
    uu = np.linspace(0.0, 1.0, W, endpoint=False, dtype=np.float32)[None, :]
    vv = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]

    # Silky multi-scale cosmic nebula tunnel clouds (periodic along U!)
    def periodic_u_fbm(w, h, fu, fv, seed):
        rng = np.random.default_rng(seed)
        g = rng.random((fv, fu), dtype=np.float32)
        cx = np.linspace(0, fu, w, endpoint=False, dtype=np.float32)
        cy = np.linspace(0, fv, h, endpoint=False, dtype=np.float32)
        ix0 = np.floor(cx).astype(np.int32) % fu; ix1 = (ix0 + 1) % fu
        iy0 = np.floor(cy).astype(np.int32) % fv; iy1 = (iy0 + 1) % fv
        tx = cx - np.floor(cx); tx = tx * tx * (3 - 2 * tx)
        ty = cy - np.floor(cy); ty = ty * ty * (3 - 2 * ty)
        return ((g[iy0[:, None], ix0[None, :]] * (1 - tx[None, :]) + g[iy0[:, None], ix1[None, :]] * tx[None, :]) * (1 - ty[:, None]) +
                (g[iy1[:, None], ix0[None, :]] * (1 - tx[None, :]) + g[iy1[:, None], ix1[None, :]] * tx[None, :]) * ty[:, None])

    cloud1 = periodic_u_fbm(W, H, 14, 5, 701)
    cloud2 = periodic_u_fbm(W, H, 32, 10, 702)
    cloud3 = periodic_u_fbm(W, H, 80, 16, 703)
    fine_s = periodic_u_fbm(W, H, 220, 10, 704)
    filaments = np.clip((cloud2 * 0.45 + cloud3 * 0.55 - 0.38) * 2.2, 0.0, 1.0) ** 1.6
    needle_s  = np.clip((fine_s - 0.60) * 3.8, 0.0, 1.0) ** 2.2

    # Sprinkle 480 razor-fine photographic stretched starlight trails directly onto U/V!
    rng_s = np.random.default_rng(1977)
    star_buf = np.zeros((H, W), dtype=np.float32)
    star_col_w = np.zeros((H, W), dtype=np.float32)
    for _ in range(480):
        x0 = int(rng_s.integers(0, W))
        y0 = int(rng_s.integers(int(H * 0.04), int(H * 0.88)))
        slen = int(rng_s.integers(int(H * 0.14), int(H * 0.48)))
        y1 = min(H - 1, y0 + slen)
        rad_x = int(rng_s.choice([1, 1, 2, 2, 3]))
        bright = float(rng_s.uniform(0.45, 1.35))
        is_hot = rng_s.random() < 0.42
        yv = np.linspace(0.0, 1.0, y1 - y0, dtype=np.float32)
        env_y = np.maximum(0.0, np.sin(yv * math.pi)) ** 0.75
        for dx in range(-rad_x, rad_x + 1):
            px = (x0 + dx) % W
            fx = math.exp(-((dx / (rad_x * 0.65 + 0.3)) ** 2))
            contrib = env_y * fx * bright
            star_buf[y0:y1, px] = np.maximum(star_buf[y0:y1, px], contrib)
            if is_hot:
                star_col_w[y0:y1, px] = np.maximum(star_col_w[y0:y1, px], contrib * 0.9)

    # Luminous vanishing corona at v -> 1.0!
    core = np.clip((vv - 0.52) / 0.48, 0.0, 1.0) ** 2.6
    mid_mist = np.clip(vv * 0.75 + 0.15, 0.0, 1.0) * (0.45 + 0.55 * cloud1)

    r_h = 0.008 + 0.045 * mid_mist + 0.18 * filaments + 0.34 * needle_s + 0.45 * star_buf + 0.75 * star_col_w + 0.88 * core
    g_h = 0.025 + 0.150 * mid_mist + 0.48 * filaments + 0.74 * needle_s + 0.78 * star_buf + 0.88 * star_col_w + 0.94 * core
    b_h = 0.090 + 0.420 * mid_mist + 0.92 * filaments + 1.00 * needle_s + 1.05 * star_buf + 0.95 * star_col_w + 1.00 * core

    hyper_rgb = np.clip(np.stack([r_h, g_h, b_h], axis=-1), 0.0, 1.0)
    tex['hyper_photo'] = save_np_image("Tex_Hyper_Photoreal", hyper_rgb,
                                       os.path.join(ASSETS_DIR, "hyperspace_photoreal.jpg"), 'sRGB', 'JPEG', quality=92)
    print("Generated all 9 photorealistic PBR texture sets!")
    return tex


# =============================================================================
# 2. METRIC BOX UV UNWRAP + EXACT PER-SCREEN UV FIT + SMOOTH SHADING
# =============================================================================

def apply_smart_uvs_and_smoothing():
    """
    Applies clean distortion-free 1:1 world-metric Box UVs to every interior/hull mesh
    AND exact 0..1 planar UVs to every CRT display face (so radar reticles center dead-on!).
    """
    screen_mats = {"MF_Screen_Green", "MF_Screen_Cyan", "MF_Light_Warm", "MF_Light_Cool"}

    # Scale per material (meters per UV tile)
    tile_scale = {
        "MF_Corridor_Pad": 0.75,
        "MF_Corridor_Wall": 1.10,
        "MF_Corridor_Rib": 0.95,
        "MF_Outer_Hull": 1.40,
        "MF_Floor_Deck": 0.90,
        "MF_Floor_Grate": 0.65,
        "MF_Bulkhead_Steel": 0.95,
        "MF_Cockpit_Wall": 1.15,
        "MF_Console_Body": 0.60,
        "MF_Console_Panel": 0.50,
        "MF_Dark_Metal": 0.65,
        "MF_Chrome_Steel": 0.50,
        "MF_Canopy_Frame": 0.85,
        "MF_Seat_Shell": 0.70,
        "MF_Seat_Cushion": 0.42,
        "MF_Seat_Trim": 0.45,
        "MF_Hazard_Yellow": 0.50,
    }

    smooth_objs = {
        "Cockpit_Seat_Cushions", "Cockpit_Seat_Shells", "Cockpit_Seat_Trim_Grips",
        "Cockpit_Chrome_Hardware", "Hallway_Chrome_Conduits", "Hallway_Padded_Cushions",
    }

    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.name.startswith("Hyperspace_"):
            continue
        mesh = obj.data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        uv_layer = bm.loops.layers.uv.verify()
        mat_names = [m.name if m else "" for m in mesh.materials]

        # Group connected coplanar faces sharing a screen material so multi-face circular radar discs fit 0..1 cleanly!
        visited_screen = set()
        for f in bm.faces:
            mname = mat_names[f.material_index] if f.material_index < len(mat_names) else ""
            if mname in screen_mats:
                if f.index in visited_screen:
                    continue
                # Flood-fill connected coplanar faces with same material
                island = []
                stack = [f]
                visited_screen.add(f.index)
                ref_n = f.normal.normalized()
                while stack:
                    cur = stack.pop()
                    island.append(cur)
                    for e in cur.edges:
                        for nf in e.link_faces:
                            if nf.index not in visited_screen and nf.material_index == f.material_index:
                                if nf.normal.normalized().dot(ref_n) > 0.92:
                                    visited_screen.add(nf.index)
                                    stack.append(nf)
                # Build tangent basis on island plane
                up_ref = Vector((0, 0, 1)) if abs(ref_n.z) < 0.92 else Vector((0, 1, 0))
                tx = up_ref.cross(ref_n).normalized()
                ty = ref_n.cross(tx).normalized()
                pts_2d = []
                for inf in island:
                    for lp in inf.loops:
                        co = lp.vert.co
                        pts_2d.append((co.dot(tx), co.dot(ty)))
                min_u = min(p[0] for p in pts_2d); max_u = max(p[0] for p in pts_2d)
                min_v = min(p[1] for p in pts_2d); max_v = max(p[1] for p in pts_2d)
                du = max(max_u - min_u, 1e-4)
                dv = max(max_v - min_v, 1e-4)
                for inf in island:
                    for lp in inf.loops:
                        co = lp.vert.co
                        lp[uv_layer].uv = ((co.dot(tx) - min_u) / du, (co.dot(ty) - min_v) / dv)
            else:
                # Crisp world-metric tri-planar Box UV!
                sc = tile_scale.get(mname, 0.85)
                n = f.normal
                ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
                for lp in f.loops:
                    co = lp.vert.co
                    if az >= ax and az >= ay:
                        u_c, v_c = co.x / sc, co.y / sc
                    elif ay >= ax and ay >= az:
                        u_c, v_c = co.x / sc, co.z / sc
                    else:
                        u_c, v_c = co.y / sc, co.z / sc
                    lp[uv_layer].uv = (u_c, v_c)

        bm.to_mesh(mesh)
        bm.free()

        # Subtle smooth shading on organic/tubular objects only (preserves razor crisp architectural hard edges!)
        if obj.name in smooth_objs:
            for poly in mesh.polygons:
                poly.use_smooth = True
            # Keep hard creases crisp via Edge Split modifier (only on >36 deg edges, applied cleanly on export!)
            mod = obj.modifiers.new("AutoSharpSplit", 'EDGE_SPLIT')
            mod.split_angle = math.radians(36.0)
            mod.use_edge_angle = True


# =============================================================================
# 3. WIRE PHOTOREALISTIC PRINCIPLED BSDF SHADERS (glTF + USDZ + CYCLES COMPATIBLE!)
# =============================================================================

def wire_pbr_material(mat_name, col_img=None, rough_img=None, norm_img=None,
                      tint=(1.0, 1.0, 1.0, 1.0), metallic=0.0, rough_default=0.5,
                      norm_strength=0.65, emission_img=None, emission_color=None,
                      emission_strength=0.0, alpha=1.0, ior=1.45):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        return None
    if not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_default
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha

    if col_img is not None:
        tex_c = nt.nodes.new("ShaderNodeTexImage")
        tex_c.image = col_img
        if tint != (1.0, 1.0, 1.0, 1.0):
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = tint
            nt.links.new(tex_c.outputs["Color"], mix.inputs["A"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex_c.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tint

    if rough_img is not None:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = rough_img
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if norm_img is not None:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = norm_img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = norm_strength
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if emission_img is not None and "Emission Color" in bsdf.inputs:
        tex_e = nt.nodes.new("ShaderNodeTexImage")
        tex_e.image = emission_img
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex_e.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    elif emission_color is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission_color
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if alpha < 0.99 and hasattr(mat, "blend_method"):
        try:
            mat.blend_method = 'BLEND'
        except Exception:
            pass
    return mat


def upgrade_all_materials_to_photoreal(tex):
    # Hallway aged vinyl cushions & structural ribs
    wire_pbr_material("MF_Corridor_Pad",   tex['vinyl_col'],   tex['vinyl_rough'],   tex['vinyl_norm'],
                      tint=(0.98, 0.96, 0.92, 1.0), metallic=0.02, norm_strength=0.55)
    wire_pbr_material("MF_Corridor_Wall",  tex['hull_col'],    tex['hull_rough'],    tex['hull_norm'],
                      tint=(0.86, 0.85, 0.82, 1.0), metallic=0.22, norm_strength=0.45)
    wire_pbr_material("MF_Corridor_Rib",   tex['hull_col'],    tex['hull_rough'],    tex['hull_norm'],
                      tint=(0.74, 0.76, 0.78, 1.0), metallic=0.38, norm_strength=0.55)
    wire_pbr_material("MF_Outer_Hull",     tex['hull_col'],    tex['hull_rough'],    tex['hull_norm'],
                      tint=(0.45, 0.47, 0.50, 1.0), metallic=0.52, norm_strength=0.70)

    # Scuffed oiled industrial floor grating & bulkhead steel
    wire_pbr_material("MF_Floor_Deck",     tex['floor_col'],   tex['floor_rough'],   tex['floor_norm'],
                      tint=(0.68, 0.70, 0.74, 1.0), metallic=0.76, norm_strength=0.65)
    wire_pbr_material("MF_Floor_Grate",    tex['floor_col'],   tex['floor_rough'],   tex['floor_norm'],
                      tint=(0.92, 0.95, 1.00, 1.0), metallic=0.84, norm_strength=0.80)
    wire_pbr_material("MF_Bulkhead_Steel", tex['hull_col'],    tex['hull_rough'],    tex['hull_norm'],
                      tint=(0.48, 0.52, 0.56, 1.0), metallic=0.68, norm_strength=0.65)
    wire_pbr_material("MF_Cockpit_Wall",   tex['hull_col'],    tex['hull_rough'],    tex['hull_norm'],
                      tint=(0.56, 0.60, 0.65, 1.0), metallic=0.44, norm_strength=0.55)

    # Aviation satin-enamel consoles & canopy mullions (crisp machined look, subtle micro-grain)
    wire_pbr_material("MF_Console_Body",   tex['console_col'], tex['console_rough'], tex['console_norm'],
                      tint=(0.86, 0.90, 0.96, 1.0), metallic=0.58, norm_strength=0.28)
    wire_pbr_material("MF_Console_Panel",  tex['console_col'], tex['console_rough'], tex['console_norm'],
                      tint=(0.60, 0.64, 0.70, 1.0), metallic=0.50, norm_strength=0.22)
    wire_pbr_material("MF_Dark_Metal",     tex['console_col'], tex['console_rough'], tex['console_norm'],
                      tint=(0.74, 0.78, 0.85, 1.0), metallic=0.80, norm_strength=0.28)
    wire_pbr_material("MF_Canopy_Frame",   tex['console_col'], tex['console_rough'], tex['console_norm'],
                      tint=(0.62, 0.68, 0.76, 1.0), metallic=0.84, norm_strength=0.26)

    # Brushed chrome levers, yokes, pipes, grab handles
    wire_pbr_material("MF_Chrome_Steel",   tex['chrome_col'],  tex['chrome_rough'],  tex['chrome_norm'],
                      tint=(0.96, 0.98, 1.00, 1.0), metallic=0.94, norm_strength=0.35)

    # Distressed vintage aviation leather seats & satin molded fiberglass shells
    wire_pbr_material("MF_Seat_Cushion",   tex['leather_col'], tex['leather_rough'], tex['leather_norm'],
                      tint=(1.00, 0.96, 0.90, 1.0), metallic=0.02, norm_strength=0.75)
    wire_pbr_material("MF_Seat_Shell",     tex['hull_col'],    tex['hull_rough'],    tex['hull_norm'],
                      tint=(0.82, 0.80, 0.76, 1.0), metallic=0.20, norm_strength=0.35)
    wire_pbr_material("MF_Seat_Trim",      tex['leather_col'], tex['leather_rough'], tex['leather_norm'],
                      tint=(0.24, 0.25, 0.28, 1.0), metallic=0.10, norm_strength=0.55)
    wire_pbr_material("MF_Hazard_Yellow",  tex['hull_col'],    tex['hull_rough'],    tex['hull_norm'],
                      tint=(0.96, 0.70, 0.14, 1.0), metallic=0.18, norm_strength=0.50)

    # Frosted fluorescent diffusers, CRT phosphor radar/nav screens, backlit acrylic LEDs
    wire_pbr_material("MF_Light_Warm", emission_img=tex['light_diff'], rough_default=0.22, emission_strength=4.2)
    wire_pbr_material("MF_Light_Cool", emission_img=tex['light_diff'],
                      tint=(0.82, 0.94, 1.0, 1.0), rough_default=0.22, emission_strength=3.8)
    wire_pbr_material("MF_Screen_Green", emission_img=tex['crt_green'], rough_default=0.08, emission_strength=3.6)
    wire_pbr_material("MF_Screen_Cyan",  emission_img=tex['crt_cyan'],  rough_default=0.08, emission_strength=3.6)

    led_defs = [
        ("MF_LED_Red",   (1.00, 0.16, 0.10, 1.0), 5.2),
        ("MF_LED_Amber", (1.00, 0.62, 0.12, 1.0), 4.6),
        ("MF_LED_Cyan",  (0.18, 0.88, 1.00, 1.0), 4.8),
        ("MF_LED_Green", (0.20, 0.96, 0.42, 1.0), 4.4),
        ("MF_LED_White", (0.94, 0.97, 1.00, 1.0), 4.2),
    ]
    for lname, lcol, lstr in led_defs:
        wire_pbr_material(lname, tint=lcol, rough_default=0.14, emission_color=lcol, emission_strength=lstr)

    # Physical subtly dusty/reflective canopy glass (low alpha so hyperspace blazes through!)
    wire_pbr_material("MF_Canopy_Glass", tint=(0.74, 0.92, 1.00, 1.0), metallic=0.05,
                      rough_default=0.06, alpha=0.09, ior=1.52)


# =============================================================================
# 4. PHOTOREALISTIC HYPERSPACE TUNNEL & CYCLES OPTIX STUDIO LIGHTING
# =============================================================================

def remove_collection(name):
    if name in bpy.data.collections:
        col = bpy.data.collections[name]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)


def link_obj(obj, col_name):
    if col_name not in bpy.data.collections:
        col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(col)
    else:
        col = bpy.data.collections[col_name]
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def build_photoreal_hyperspace(tex_hyper, compact_ar=False):
    col_name = "Hyperspace_Tunnel"
    remove_collection(col_name)

    def make_hyper_mat(name, col, strength, img=None):
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        if not mat.use_nodes:
            mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.95
        bsdf.inputs["Emission Strength"].default_value = strength
        if img is not None:
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = col
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    mat_vortex = make_hyper_mat("MF_Hyper_Vortex", (0.3, 0.75, 1.0, 1.0), 2.35 if not compact_ar else 2.2, tex_hyper)
    mat_star_w = make_hyper_mat("MF_Hyper_Star_White", (0.95, 0.98, 1.0, 1.0), 9.5 if not compact_ar else 4.5)
    mat_star_c = make_hyper_mat("MF_Hyper_Star_Cyan",  (0.32, 0.84, 1.0, 1.0), 6.5 if not compact_ar else 3.5)
    mat_star_b = make_hyper_mat("MF_Hyper_Star_Blue",  (0.16, 0.46, 1.0, 1.0), 5.0 if not compact_ar else 2.8)

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs_u = 64
    if compact_ar:
        profile_yv = [
            (3.55, 1.84, 0.00), (4.50, 2.04, 0.14), (5.70, 2.06, 0.30),
            (7.15, 1.76, 0.56), (8.40, 1.15, 0.80), (9.15, 0.42, 0.95), (9.40, 0.02, 1.00),
        ]
    else:
        profile_yv = [
            (3.55, 1.92, 0.00), (5.00, 2.55, 0.09), (8.50, 3.55, 0.24),
            (14.0, 4.25, 0.46), (21.5, 4.10, 0.68), (28.5, 2.85, 0.85),
            (33.0, 1.20, 0.95), (35.5, 0.03, 1.00),
        ]

    # Slightly lowered deep tip (z=1.22 -> 0.84) so the blazing core centers right inside the circular bullseye!
    rings = []
    for (yv, rv, vv) in profile_yv:
        zc = 1.22 - (vv ** 1.35) * 0.34
        ring = []
        for i in range(segs_u):
            a = (i / segs_u) * math.tau
            ring.append(bm.verts.new(Vector((rv * math.cos(a), yv, zc + rv * math.sin(a)))))
        rings.append((ring, vv))

    for r_i in range(len(rings) - 1):
        r0, v0 = rings[r_i]
        r1, v1 = rings[r_i + 1]
        for i in range(segs_u):
            inext = (i + 1) % segs_u
            f = bm.faces.new((r0[i], r1[i], r1[inext], r0[inext]))
            for lp, uv in zip(f.loops, [(i/segs_u, v0), (i/segs_u, v1), ((i+1)/segs_u, v1), ((i+1)/segs_u, v0)]):
                lp[uv_layer].uv = uv
            f.smooth = True

    mesh_v = bpy.data.meshes.new("Hyperspace_Vortex_Envelope")
    bm.to_mesh(mesh_v); bm.free()
    obj_v = bpy.data.objects.new("Hyperspace_Vortex_Envelope", mesh_v)
    link_obj(obj_v, col_name)
    obj_v.data.materials.append(mat_vortex)

    # Outer dark hull occluder for compact AR USDZ/GLB
    if compact_ar:
        mat_shroud = bpy.data.materials.get("MF_Outer_Hull")
        bm_s = bmesh.new()
        s_rings = []
        for (yv, rv, vv) in profile_yv:
            zc = 1.22 - (vv ** 1.35) * 0.34
            ro = rv + 0.06
            s_rings.append([bm_s.verts.new(Vector((ro * math.cos((i/segs_u)*math.tau), yv, zc + ro * math.sin((i/segs_u)*math.tau)))) for i in range(segs_u)])
        for r_i in range(len(s_rings) - 1):
            for i in range(segs_u):
                inext = (i + 1) % segs_u
                f = bm_s.faces.new((s_rings[r_i][i], s_rings[r_i][inext], s_rings[r_i+1][inext], s_rings[r_i+1][i]))
                f.smooth = True
        mesh_s = bpy.data.meshes.new("Hyperspace_AR_Outer_Shroud")
        bm_s.to_mesh(mesh_s); bm_s.free()
        obj_s = bpy.data.objects.new("Hyperspace_AR_Outer_Shroud", mesh_s)
        link_obj(obj_s, col_name)
        if mat_shroud:
            obj_s.data.materials.append(mat_shroud)

    # Razor-fine optical star-streaks rushing outside the canopy!
    rng = random.Random(1980)
    def add_needle(bm_t, cx, y0, y1, cz, rad, mat_idx):
        vt0 = bm_t.verts.new(Vector((cx, y0, cz)))
        vt1 = bm_t.verts.new(Vector((cx, y1, cz)))
        ym0 = y0 + (y1 - y0) * 0.12
        ym1 = y0 + (y1 - y0) * 0.88
        offs = [(rad, 0), (0, rad), (-rad, 0), (0, -rad)]
        r0 = [bm_t.verts.new(Vector((cx + ox, ym0, cz + oz))) for ox, oz in offs]
        r1 = [bm_t.verts.new(Vector((cx + ox, ym1, cz + oz))) for ox, oz in offs]
        for k in range(4):
            kn = (k + 1) % 4
            bm_t.faces.new((vt0, r0[kn], r0[k])).material_index = mat_idx
            bm_t.faces.new((r0[k], r0[kn], r1[kn], r1[k])).material_index = mat_idx
            bm_t.faces.new((r1[k], r1[kn], vt1)).material_index = mat_idx

    if not compact_ar:
        bm_st = bmesh.new()
        for idx in range(360):
            ang = rng.random() * math.tau
            ys = rng.uniform(4.1, 28.0)
            slen = rng.uniform(2.6, 9.0)
            rr = rng.uniform(1.78, 3.25) if ys < 6.1 else rng.uniform(0.14, 3.65)
            cx = rr * math.cos(ang)
            cz = 1.16 + rr * math.sin(ang)
            nr = rng.uniform(0.007, 0.024) * (1.0 + (ys - 4.0) * 0.025)
            add_needle(bm_st, cx, ys, ys + slen, cz, nr, 0 if idx % 3 == 0 else (1 if idx % 2 == 0 else 2))
        mesh_st = bpy.data.meshes.new("Hyperspace_Star_Needles")
        bm_st.to_mesh(mesh_st); bm_st.free()
        obj_st = bpy.data.objects.new("Hyperspace_Star_Needles", mesh_st)
        link_obj(obj_st, col_name)
        for m in (mat_star_w, mat_star_c, mat_star_b):
            obj_st.data.materials.append(m)
    else:
        scene = bpy.context.scene
        scene.frame_start = 1; scene.frame_end = 96; scene.render.fps = 24
        for w_idx in range(2):
            bm_st = bmesh.new()
            for idx in range(72):
                ang = rng.random() * math.tau
                yb = rng.uniform(5.95, 8.15)
                slen = rng.uniform(0.65, 1.35)
                rr = rng.uniform(0.14, 1.45) if yb > 6.35 else rng.uniform(0.95, 1.68)
                add_needle(bm_st, rr * math.cos(ang), yb, yb + slen, 1.16 + rr * math.sin(ang), rng.uniform(0.006, 0.018), idx % 3)
            mesh_st = bpy.data.meshes.new(f"Hyperspace_AR_Wave_{w_idx}")
            bm_st.to_mesh(mesh_st); bm_st.free()
            obj_st = bpy.data.objects.new(f"Hyperspace_AR_Wave_{w_idx}", mesh_st)
            link_obj(obj_st, col_name)
            for m in (mat_star_w, mat_star_c, mat_star_b):
                obj_st.data.materials.append(m)
            for frame, dy in [(1, 0.35 if w_idx == 0 else -0.35), (48, -0.35 if w_idx == 0 else 0.35), (96, 0.35 if w_idx == 0 else -0.35)]:
                obj_st.location = (0.0, dy, 0.0)
                obj_st.keyframe_insert(data_path="location", frame=frame)


def setup_cycles_optix_and_lighting():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'

    # Configure NVIDIA RTX 2070 SUPER OptiX GPU acceleration!
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = (d.type == 'OPTIX')
    scene.cycles.device = 'GPU'
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPTIX'
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6

    # Dramatic filmic color management (AgX Medium High Contrast!)
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = 0.05

    # Subtle 1977 Cinema Fog Glow Glare in Compositor for optical halation on hyperspace & LEDs!
    scene.use_nodes = True
    try:
        ct = scene.node_tree
        ct.nodes.clear()
        rl = ct.nodes.new("CompositorNodeRLayers")
        glare = ct.nodes.new("CompositorNodeGlare")
        glare.glare_type = 'FOG_GLOW'
        glare.quality = 'HIGH'
        glare.threshold = 1.45
        glare.size = 7
        glare.mix = -0.55
        comp = ct.nodes.new("CompositorNodeComposite")
        ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
        ct.links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception as e:
        print("Compositor note:", e)

    # World: pitch-black deep space so all light comes physically from hyperspace & practical fixtures!
    if scene.world is None:
        scene.world = bpy.data.worlds.new("CyclesSpaceWorld")
    world = scene.world
    if not world.use_nodes:
        world.use_nodes = True
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = (0.002, 0.005, 0.015, 1.0)
        bg.inputs["Strength"].default_value = 0.2

    remove_collection("Lights")

    def add_area(name, loc, target, energy, color, sx, sy=None):
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        if sy is not None:
            ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
        else:
            ld.size = sx
        # Hide area light rectangle directly from camera rays so zero floating squares block hyperspace!
        lo = bpy.data.objects.new(name, ld)
        lo.visible_camera = False
        lo.visible_glossy = True
        lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        link_obj(lo, "Lights")
        return lo

    def add_point(name, loc, energy, color, rad=0.14):
        ld = bpy.data.lights.new(name, type='POINT')
        ld.energy = energy; ld.color = color; ld.shadow_soft_size = rad
        lo = bpy.data.objects.new(name, ld)
        lo.visible_camera = False
        lo.location = loc
        link_obj(lo, "Lights")
        return lo

    # 1. Intense Optical-Printer Electric Blue-White Hyperspace Flood streaming IN through canopy!
    add_area("Hyper_Key_Nose",   (0.0, 5.55, 1.36), (0.0, 0.6, 0.92), 240.0, (0.34, 0.76, 1.00), 1.30, 0.95)
    add_area("Hyper_Rim_Port",   (-1.25, 4.75, 1.48), (0.45, 3.1, 0.95), 95.0, (0.28, 0.70, 1.00), 1.1, 0.65)
    add_area("Hyper_Rim_Stbd",   ( 1.25, 4.75, 1.48), (-0.45, 3.1, 0.95), 95.0, (0.28, 0.70, 1.00), 1.1, 0.65)

    # 2. Cockpit Subtle Practical Avionics & Overhead Reading Pools
    add_point("Dash_Cyan_Glow",  (0.0, 4.65, 1.05), 18.0, (0.35, 0.92, 1.00), 0.22)
    add_point("Rear_Wall_Warm",  (0.0, 2.55, 1.65), 24.0, (1.00, 0.82, 0.64), 0.30)
    add_area("Cockpit_Top_Soft", (0.0, 3.10, 2.10), (0.0, 3.10, 0.0), 22.0, (0.72, 0.88, 1.00), 0.9, 0.7)

    # 3. Warm Vintage Tungsten Corridor Practicals (warm dirty ivory hallway vs cyan hyperspace cockpit!)
    add_area("Hall_Warm_Front",  (0.0, 1.38, 2.08), (0.0, 1.30, 0.0), 58.0, (1.00, 0.86, 0.66), 0.85, 0.55)
    add_area("Hall_Warm_Mid",    (0.0, 0.28, 2.08), (0.0, 0.28, 0.0), 54.0, (1.00, 0.84, 0.62), 0.85, 0.55)
    add_area("Hall_Warm_Elbow",  (-0.98, -0.98, 2.04), (-0.98, -0.98, 0.0), 46.0, (1.00, 0.82, 0.58), 0.80, 0.55)
    add_area("Hall_Warm_Arm",    (-2.05, -1.62, 2.04), (-2.05, -1.62, 0.0), 42.0, (1.00, 0.80, 0.56), 0.80, 0.55)
    add_point("Hall_Fill_Soft",  (0.0, -0.45, 1.48), 14.0, (1.00, 0.88, 0.72), 0.45)


def render_cycles_photoreal_shots():
    scene = bpy.context.scene
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = 'PNG'
    remove_collection("Cameras")

    def shoot(name, loc, target, lens, filepath, fstop=2.8):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 150.0
        # Subtle cinema depth of field (deep enough that interior + hyperspace stay crisp!)
        cd.dof.use_dof = True
        cd.dof.focus_distance = (Vector(target) - Vector(loc)).length * 0.72
        cd.dof.aperture_fstop = fstop
        co = bpy.data.objects.new(name, cd)
        co.location = loc
        co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        link_obj(co, "Cameras")
        scene.camera = co
        scene.render.filepath = filepath
        bpy.ops.render.render(write_still=True)
        print("Rendered Cycles Photo-Real:", filepath)

    p_hall = os.path.join(RENDERS_DIR, "06a_photoreal_hallway_cycles.png")
    p_cock = os.path.join(RENDERS_DIR, "06b_photoreal_cockpit_cycles.png")
    p_rear = os.path.join(RENDERS_DIR, "06c_photoreal_rear_cycles.png")
    p_dash = os.path.join(RENDERS_DIR, "06d_photoreal_console_closeup_cycles.png")

    shoot("Cam_Photo_Hallway", (0.0, -0.34, 1.54), (0.0, 5.60, 1.18), 21.0, p_hall, fstop=5.6)
    shoot("Cam_Photo_Cockpit", (0.0, 3.22, 1.54), (0.0, 5.80, 1.16), 21.0, p_cock, fstop=5.6)
    shoot("Cam_Photo_Rear",    (0.0, 4.18, 1.48), (-0.18, 1.20, 1.22), 22.0, p_rear, fstop=5.6)
    shoot("Cam_Photo_Console", (0.0, 3.88, 1.34), (0.0, 5.15, 0.96), 28.0, p_dash, fstop=4.0)

    # Save crisp photoreal poster too!
    shutil.copy2(p_hall, os.path.join(ASSETS_DIR, "poster.png"))


def select_collections(col_names):
    bpy.ops.object.select_all(action='DESELECT')
    n = 0
    for cname in col_names:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for obj in col.objects:
            if obj.type == 'MESH':
                obj.hide_viewport = False
                obj.hide_render = False
                obj.select_set(True)
                n += 1
    return n


def export_photoreal_assets(tex_hyper):
    # 1. Clean 1:1 PBR Textured GLB (for Three.js Photo Real + Anime Dual Engine & WebXR AR!)
    n_clean = select_collections(["Falcon_Shell", "Falcon_Hallway", "Falcon_Cockpit_Interior"])
    glb_clean = os.path.join(ASSETS_DIR, "falcon_cockpit.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_clean,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_lights=False,
        export_cameras=False,
        export_animations=False,
    )
    print(f"Exported Textured Photo-Real GLB ({n_clean} meshes): {glb_clean} ({os.path.getsize(glb_clean)/1024:.1f} KB)")

    # 2. Compact AR Animated Photoreal Hyperspace Tunnel for iOS USDZ & Android Scene Viewer!
    build_photoreal_hyperspace(tex_hyper, compact_ar=True)
    n_ar = select_collections(["Falcon_Shell", "Falcon_Hallway", "Falcon_Cockpit_Interior", "Hyperspace_Tunnel"])

    glb_ar = os.path.join(ASSETS_DIR, "falcon_cockpit_ar.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_ar,
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_lights=False,
        export_cameras=False,
        export_animations=True,
    )
    print(f"Exported Textured Photo-Real AR GLB ({n_ar} meshes): {glb_ar} ({os.path.getsize(glb_ar)/1024:.1f} KB)")

    usdz_ar = os.path.join(ASSETS_DIR, "falcon_cockpit_ar.usdz")
    bpy.ops.wm.usd_export(
        filepath=usdz_ar,
        selected_objects_only=True,
        export_animation=True,
        export_materials=True,
    )
    print(f"Exported Textured Photo-Real 1:1 USDZ ({n_ar} meshes): {usdz_ar} ({os.path.getsize(usdz_ar)/1024:.1f} KB)")


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_BASE)

    tex = generate_all_pbr_textures()
    apply_smart_uvs_and_smoothing()
    upgrade_all_materials_to_photoreal(tex)

    build_photoreal_hyperspace(tex['hyper_photo'], compact_ar=False)
    setup_cycles_optix_and_lighting()

    # Save photoreal Cycles .blend
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PHOTO)

    # Render all 4 RTX OptiX Cycles Photoreal Hero Renders!
    render_cycles_photoreal_shots()

    # Export textured 1:1 GLB + USDZ assets!
    export_photoreal_assets(tex['hyper_photo'])
    print("STAGE 5 PHOTOREAL COMPLETE!")


if __name__ == "__main__":
    main()
