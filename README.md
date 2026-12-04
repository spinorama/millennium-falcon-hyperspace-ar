# Millennium Falcon · 1:1 Hyperspace AR

A true **1:1 human-scale** WebXR / Apple USDZ AR & Anime WebGL experience standing inside the padded access hallway before the cockpit of the **Millennium Falcon** while streaking through **hyperspace** — modeled directly in **Blender 5.3** from the original 1976 20th Century Fox *Pirate Starship Cockpit* architectural blueprint.

![Live 60fps Anime Hallway View](renders/05a_live_anime_hallway.png)

## Live Experience
- **Open on Phone, Headset, or Desktop**: https://spinorama.github.io/millennium-falcon-hyperspace-ar/

## Highlights
- **True 1:1 Architectural Scale (`1 unit = 1 meter`)**:
  - Standing spawn right inside the circular ribbed access corridor (`2.56 m` wide × `2.32 m` tall) looking through the `2.02 m` tapered trapezoidal bulkhead doorway into the `3.55 m` deep cockpit (`2.84 m` wide cabin tapering to the circular radial-spoke nose canopy) — complete with the 60° angled corridor bend behind you.
  - **Empty, Walkable Film-Accurate Interior (No Characters)**: Contoured quilted vinyl corridor cushions, backlit louvered shoulder light boxes, elbow valve & gauge alcove, retracted blast-door edge, recessed keypad, dense glowing rear diagnostic console wall, 4 winged Corellian bucket seats with wide walkable center aisle, twin pushed-forward hyperdrive levers, wraparound glare shield with crosshair green radar CRTs, twin fighter yokes, side consoles, and 3-bank overhead switch arch (`46,632 tris` total).
- **80s/90s OVA Sci-Fi Anime Style (Default) + Film PBR Toggle**:
  - Real-time 3-band cel-shading with electric-cyan hyperspace bounce lighting, architectural ink outlines (`EdgesGeometry`), animated cockpit LED telemetry, diagonal anime canopy glass glints, and a 60fps GLSL cel-stepped hyperspace vortex + 320 3D streaking star-spears + interactive **Jump to Lightspeed** sequence.
- **Cross-Platform 1:1 AR + Ultra-Simple UI**:
  - **Android Chrome / XR Headsets**: Native WebXR `immersive-ar` (`local-floor`) — physically walk down the hallway through the doorway into the cockpit while hyperspace rushes outside the glass.
  - **iPhone / iPad Safari**: Native 1:1 Apple AR Quick Look (`assets/falcon_cockpit_ar.usdz`, `1.05 MB`) with embedded animated hyperspace tunnel.
  - **Android Fallback**: Google ARCore Scene Viewer (`assets/falcon_cockpit_ar.glb`, `2.85 MB`).
  - **Desktop / Mobile Browser (No AR)**: Drag to look 360°, `WASD` / Arrow keys (or minimal touch walk stick on phones) to walk through the corridor & cockpit, or tap **Hallway / Cockpit** to glide smoothly.

## Progress Renders

| Stage | Render |
| --- | --- |
| **1. Blueprint 1:1 Structural Shell** | ![Shell Blockout](renders/01_blockout_shell.png) |
| **2. Padded Corridor Ribs & Doorway** | ![Hallway Ribs](renders/02_hallway_padded_ribs.png) |
| **3a. Interior Detail — Hallway to Cockpit** | ![Interior Hallway](renders/03a_hallway_to_cockpit.png) |
| **3b. Interior Detail — Behind Pilot Seats** | ![Interior Cockpit](renders/03b_cockpit_behind_seats.png) |
| **3c. Interior Detail — Rear Bulkhead Wall** | ![Rear Wall](renders/03c_cockpit_rear_wall.png) |
| **3d. 1976 Blueprint Cutaway Verification** | ![Cutaway](renders/03d_cutaway_overview.png) |
| **4a. Blender Hyperspace Hero — Hallway** | ![Hero Hallway](renders/04_hyperspace_hallway_hero.png) |
| **4b. Blender Hyperspace Hero — Cockpit** | ![Hero Cockpit](renders/04b_hyperspace_cockpit_hero.png) |
| **5. Live 60fps Anime WebGL — Cockpit** | ![Live Anime Cockpit](renders/05b_live_anime_cockpit.png) |

## Controls
- **Desktop**: Drag mouse to look · `W A S D` / Arrow keys to walk · `1` / `2` Hallway & Cockpit · `Space` Jump to Lightspeed · `V` Anime / Film toggle
- **Mobile (No AR)**: 1-finger drag to look · Bottom-left stick to walk · Tap **Hallway / Cockpit**
- **1:1 AR**: Tap **Enter 1:1 AR** (or **1:1 AR** on iOS) and physically walk straight down the hallway into the cockpit!
