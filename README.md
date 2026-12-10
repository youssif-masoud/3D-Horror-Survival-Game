# Underground Facility — 3D Horror Escape Game

A first-person 3D horror survival game built with **Python and OpenGL 3.3 Core**. The player wakes up inside an abandoned underground research facility and must collect keycards, restore power, avoid a creature, and escape.

> **Gameplay video:** [Watch the gameplay recording](PASTE_YOUR_UNLISTED_YOUTUBE_LINK_HERE)
>
> Replace the placeholder above with your YouTube Unlisted video link before submitting.

## Game Overview

An experiment has gone wrong in an underground research facility. A creature now roams its corridors. Explore the facility, collect the required items, restore the emergency generator, and reach the exit without being caught.

### Main Objectives

1. Explore the underground facility.
2. Find all **three gold keycards**.
3. Reach the generator in the bottom-left corridor and press **E** to restore power.
4. Once the red exit door is unlocked, reach the green glowing exit zone.
5. Avoid the creature while managing your health and flashlight battery.

Batteries recharge the flashlight, and medkits restore health. The creature can detect the player from farther away when the flashlight is on, and it can hear the player sprinting. Breaking line of sight can make it search before giving up.

## Controls

| Input | Action |
|---|---|
| W / A / S / D | Move |
| Mouse | Look around |
| Left Shift | Sprint (the creature can hear it) |
| F | Toggle flashlight |
| E | Interact with doors and generator |
| Esc | Pause |
| F3 | Show / hide FPS |
| Up / Down arrows | Navigate menus |
| Enter / Space | Select a menu option |

## Technologies

- **Python 3.9+** — game application and logic
- **OpenGL 3.3 Core** — rendering the 3D scene directly, without a game engine
- **GLFW** — window creation and keyboard/mouse input
- **PyOpenGL** — Python access to OpenGL
- **PyGLM** — vector and matrix operations
- **NumPy** — numerical operations
- **GLSL** — vertex and fragment shaders
- **Pygame** — optional audio support

## Project Structure

```text
horror_game/
├── main.py                 # Application entry point and main loop
├── config.py               # Game settings and tunable values
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
├── assets/                 # Reserved for game assets
├── levels/
│   └── level1.txt          # Text-based level map
├── engine/
│   ├── window.py           # OpenGL window and input handling
│   ├── shader.py           # GLSL shader compilation and uniforms
│   ├── mesh.py             # VAO/VBO mesh handling
│   ├── camera.py           # First-person camera and matrices
│   ├── ui.py               # 2D interface rendering and text
│   └── audio.py            # Synthesised sound effects (optional)
├── game/
│   ├── game.py             # Menu, pause, win and lose states
│   ├── world.py            # World setup and gameplay update
│   ├── level.py            # Map loading, geometry and collision
│   ├── player.py           # Player movement, health and flashlight
│   ├── monster.py          # Creature behaviour and AI
│   ├── monster_model.py    # Creature model geometry
│   ├── pathfinding.py      # Breadth-first search pathfinding
│   ├── renderer.py         # 3D scene rendering
│   ├── hud.py              # HUD and game screens
│   ├── door.py             # Door behaviour
│   ├── items.py            # Collectible items
│   ├── lamps.py            # Light sources
│   └── geometry.py         # Geometry helpers
└── shaders/
    ├── basic.vert          # 3D vertex shader
    ├── basic.frag          # 3D fragment shader
    ├── ui.vert             # 2D UI vertex shader
    └── ui.frag             # 2D UI fragment shader
```

## OpenGL Concepts Demonstrated

| Concept | Where it is used |
|---|---|
| VAOs and VBOs | `engine/mesh.py`, `engine/ui.py` |
| Shader compilation, linking and uniforms | `engine/shader.py` |
| Model, View and Projection matrices | `engine/camera.py`, `shaders/basic.vert` |
| Depth testing and alpha blending | `game/renderer.py`, `engine/ui.py` |
| Spotlight and soft flashlight edge | `shaders/basic.frag` |
| Point lights, attenuation and fog | `shaders/basic.frag` |
| Procedural visual patterns | `shaders/basic.frag` |
| Emissive glow, vignette and film grain | `shaders/basic.frag` |
| Orthographic 2D interface rendering | `engine/ui.py`, `shaders/ui.vert` |
| Batched level geometry | `game/level.py` (`build_geometry`) |

## Installation and Running

### Requirements

- Python 3.9 or newer
- A graphics card and driver supporting OpenGL 3.3

### Steps

1. Download or clone this repository.
2. Open a terminal in the project folder (the folder containing `main.py`).
3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the game:

   ```bash
   python main.py
   ```

Pygame is used for optional audio. The game can run without it, but audio will be unavailable.

## Notes and Limitations

- Lighting does not use shadows, so light may faintly appear through walls in adjacent rooms.
- Visual textures are generated procedurally in the shaders; separate image texture files are not required.
- Game difficulty and other adjustable values can be changed in `config.py`.

---

**Project:** Underground Facility — 3D Horror Escape Game  
**Rendering:** Python + OpenGL 3.3 Core
