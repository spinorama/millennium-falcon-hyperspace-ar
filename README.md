# Millennium Falcon · 1:1 Hyperspace AR (Photo Real + Anime)

A true **1:1 human-scale** WebXR / Apple USDZ AR & Dual-Style (**Photo Real** + **Anime**) WebGL experience standing inside the padded access hallway before the cockpit of the **Millennium Falcon** while streaking through **hyperspace** — modeled and ray-traced in **Blender 5.3 (Cycles OptiX)** from the original 1976 20th Century Fox *Pirate Starship Cockpit* architectural blueprint.

![Cycles OptiX Photo-Real Hallway View](renders/06a_photoreal_hallway_cycles.png)

## Live Experience
- **Open on Phone, Headset, or Desktop**: https://spinorama.github.io/millennium-falcon-hyperspace-ar/
  - Defaults to **Photo Real** (`?style=photo`) · 1-tap switch to **Anime** (`?style=anime`)

## Highlights
- **Photo Real "Used Future" Engine (Default)**:
  - Full weathered PBR texture suite generated & baked in Blender 5.3: dirty pebbled corridor vinyl cushions, scratched painted Corellian hull steel, fine aviation satin-enamel dark consoles & canopy mullions, scuffed oiled steel floor grates, distressed saddle-tan aviation leather bucket seats, brushed chrome levers, frosted acrylic corridor light diffusers, and backlit green crosshair radar + cyan astrogation CRT displays.
  - Real-time procedural HDR reflection map (`PMREMGenerator`), `PCFSoftShadowMap` dynamic shadows streaming through the radial canopy mullions, `MeshPhysicalMaterial` reflective cockpit glass, and an ILM optical-printer multi-layer GLSL hyperspace vortex + 360 streaking star-needles.
- **80s/90s OVA Sci-Fi Anime Counterpart (`Photo | Anime` Switch)**:
  - Instant 1-tap toggle (hotkey `V`) between **Photo Real** and hand-inked 3-band **Anime Cel-Shading** (`EdgesGeometry` outlines, bold stepped cobalt/cyan hyperspace vortex, diagonal glass glint streaks) — works live in Desktop, Mobile, AND 1:1 WebXR AR!
- **True 1:1 Architectural Scale (`1 unit = 1 meter`, Empty Walkable Interior — No Characters)**:
  - Circular padded corridor (`2.56 m` × `2.32 m`) with 60° angled bend, louvered shoulder light boxes, mechanical elbow valve/gauge alcove, recessed keypad, retracted blast-door edge, trapezoidal doorway (`2.02 m` tall), dense glowing rear diagnostic wall, 4 winged Corellian bucket seats with wide walkable central aisle, pushed-forward twin hyperdrive levers, twin fighter yokes, side consoles, and 3-bank overhead switch arch (`46,632` triangles).
- **Cross-Platform 1:1 AR + Ultra-Simple UI**:
  - **Android Chrome / XR Headsets**: Native WebXR `immersive-ar` (`local-floor`) — physically walk down the hallway through the doorway into the cockpit.
  - **iPhone / iPad Safari**: Native 1:1 Apple AR Quick Look ([falcon_cockpit_ar.usdz](assets/falcon_cockpit_ar.usdz), `~4 MB`) with full weathered PBR textures & animated photoreal hyperspace tunnel.
  - **Desktop & Mobile Browsers (No AR)**: Drag to look 360°, `WASD` / Arrows or touch walk stick, or tap **Hallway / Cockpit** to glide smoothly.

## Progress & Look-Dev Renders

| Stage | Render |
| --- | --- |
| **1. Blueprint 1:1 Structural Shell** | ![Shell Blockout](renders/01_blockout_shell.png) |
| **2. Padded Corridor Ribs & Doorway** | ![Hallway Ribs](renders/02_hallway_padded_ribs.png) |
| **3a. Interior Detail — Hallway to Cockpit** | ![Interior Hallway](renders/03a_hallway_to_cockpit.png) |
| **3b. Interior Detail — Behind Pilot Seats** | ![Interior Cockpit](renders/03b_cockpit_behind_seats.png) |
| **3c. Interior Detail — Rear Bulkhead Wall** | ![Rear Wall](renders/03c_cockpit_rear_wall.png) |
| **3d. 1976 Blueprint Cutaway Verification** | ![Cutaway](renders/03d_cutaway_overview.png) |
| **4. Live 60fps Anime WebGL — Hallway** | ![Live Anime Hallway](renders/05a_live_anime_hallway.png) |
| **5. Live 60fps Anime WebGL — Cockpit** | ![Live Anime Cockpit](renders/05b_live_anime_cockpit.png) |
| **6a. Cycles OptiX Photo-Real — Hallway** | ![Photo Hallway](renders/06a_photoreal_hallway_cycles.png) |
| **6b. Cycles OptiX Photo-Real — Cockpit** | ![Photo Cockpit](renders/06b_photoreal_cockpit_cycles.png) |
| **6c. Cycles OptiX Photo-Real — Rear Wall & Leather Seats** | ![Photo Rear](renders/06c_photoreal_rear_cycles.png) |
| **6d. Cycles OptiX Photo-Real — Avionics & Hyperdrive Levers** | ![Photo Console](renders/06d_photoreal_console_closeup_cycles.png) |
| **7a. Live 60fps Photo-Real WebGL — Hallway** | ![Live Photo Hallway](renders/07a_live_photoreal_hallway.png) |
| **7b. Live 60fps Photo-Real WebGL — Cockpit** | ![Live Photo Cockpit](renders/07b_live_photoreal_cockpit.png) |

## Controls
- **Desktop**: Drag mouse to look · `W A S D` / Arrow keys to walk · `1` / `2` Hallway & Cockpit · `V` Photo / Anime toggle · `Space` Jump to Lightspeed
- **Mobile (No AR)**: 1-finger drag to look · Bottom-left stick to walk · Tap **Hallway / Cockpit** & **Photo / Anime**
- **1:1 AR**: Tap **Enter 1:1 AR** (or **1:1 AR** on iOS) and physically walk straight down the hallway into the cockpit!
