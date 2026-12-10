"""Entry point: python main.py

main.py only wires the pieces together:
    Window   (engine/window.py)    GLFW window + input
    Audio    (engine/audio.py)     synthesised sound, optional
    Renderer (game/renderer.py)    draws the 3D world
    UI       (engine/ui.py)        draws 2D rectangles and text
    Game     (game/game.py)        menus / pause / win / lose state machine
    hud      (game/hud.py)         what the 2D layer shows in each state
"""
import os
import glfw

import config
from engine.window import Window
from engine.audio import Audio
from engine.ui import UI
from game.game import Game
from game.renderer import Renderer
from game import hud


def path(*parts):
    return os.path.join(config.BASE_DIR, *parts)


def main():
    window = Window(config.WINDOW_WIDTH, config.WINDOW_HEIGHT, config.WINDOW_TITLE, config.VSYNC)
    audio = Audio(config.MASTER_VOLUME, config.AUDIO_ENABLED)
    renderer = Renderer(path("shaders", "basic.vert"), path("shaders", "basic.frag"))
    ui = UI(path("shaders", "ui.vert"), path("shaders", "ui.frag"))
    levels = [{"path": path("levels", entry["file"]), "name": entry["name"], "monster_speed": entry["monster_speed"]}
              for entry in config.LEVELS]
    game = Game(levels, audio)

    show_fps, fps = False, 60.0
    while not window.should_close():
        dt = window.begin_frame()
        if window.key_pressed(glfw.KEY_F3):
            show_fps = not show_fps
        game.update(dt, window)
        if game.quit_requested:
            window.close()
        now = glfw.get_time()
        fps += (1.0 / max(dt, 1e-4) - fps) * 0.05           # smoothed frames per second

        renderer.draw(game.world, window, now)              # 3D layer
        ui.begin(window.width, window.height)               # 2D layer on top
        hud.draw_screen(ui, game, window.width, window.height, now, fps if show_fps else None)
        ui.end()
        window.end_frame()

    window.destroy()


if __name__ == "__main__":
    main()
