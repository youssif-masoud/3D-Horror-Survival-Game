"""Game states: MENU -> PLAYING <-> PAUSED -> ENDED (win or lose) -> back to MENU / PLAYING.
This class has no OpenGL in it: it reads input, decides the state, and plays sounds."""
import glfw
from game.world import World

MENU, PLAYING, PAUSED, ENDED = "menu", "playing", "paused", "ended"
END_SCREEN_DELAY = 1.6          # seconds between dying/escaping and the end screen appearing

UP_KEYS = (glfw.KEY_UP, glfw.KEY_W)
DOWN_KEYS = (glfw.KEY_DOWN, glfw.KEY_S)
SELECT_KEYS = (glfw.KEY_ENTER, glfw.KEY_KP_ENTER, glfw.KEY_SPACE)


class Game:
    def __init__(self, levels, audio):
        self.levels = levels            # list of {"path", "name", "monster_speed"}
        self.level_index = 0            # level shown behind the menu / being played
        self.audio = audio
        self.state = MENU
        self.screen = "main"            # "main" or "controls" (sub-screen of the main menu)
        self.index = 0                  # highlighted menu item
        self.world = World(self.levels[0])  # shown (idle) behind the main menu
        self.end_timer = 0.0
        self.won = False
        self.quit_requested = False
        self._ended_audio_done = False
        audio.start_loop("ambient", "ambient", 0.5)

    # ------------------------------------------------------------ menus
    def items(self):
        if self.state == MENU:
            if self.screen == "controls":
                return []
            name = self.levels[self.level_index]["name"]
            return ["PLAY", f"LEVEL {self.level_index + 1}/{len(self.levels)}: {name}", "CONTROLS", "QUIT"]
        if self.state == PAUSED:
            return ["RESUME", "RESTART", "MAIN MENU", "QUIT"]
        if self.state == ENDED:
            if not self.won:
                first = "TRY AGAIN"
            elif self.has_next_level:
                first = "NEXT LEVEL"
            else:
                first = "PLAY AGAIN"
            return [first, "MAIN MENU", "QUIT"]
        return []

    @property
    def has_next_level(self):
        return self.level_index + 1 < len(self.levels)

    def _navigate(self, window):
        items = self.items()
        if not items:
            return None
        if any(window.key_pressed(k) for k in UP_KEYS):
            self.index = (self.index - 1) % len(items)
            self.audio.play("click", 0.6)
        if any(window.key_pressed(k) for k in DOWN_KEYS):
            self.index = (self.index + 1) % len(items)
            self.audio.play("click", 0.6)
        if any(window.key_pressed(k) for k in SELECT_KEYS):
            self.audio.play("click", 1.0)
            return items[self.index]
        return None

    def _select(self, item):
        if item.startswith("LEVEL"):                      # cycle the level shown in the menu
            self.level_index = (self.level_index + 1) % len(self.levels)
            self.world = World(self.levels[self.level_index])
        elif item == "NEXT LEVEL":
            self.level_index += 1
            self.start_new_game()
        elif item == "PLAY AGAIN":                        # finished the last level: start over
            self.level_index = 0
            self.start_new_game()
        elif item in ("PLAY", "TRY AGAIN", "RESTART"):
            self.start_new_game()
        elif item == "RESUME":
            self.state = PLAYING
            self.audio.resume_all()
        elif item == "CONTROLS":
            self.screen = "controls"
        elif item == "MAIN MENU":
            self.go_to_menu()
        elif item == "QUIT":
            self.quit_requested = True

    def start_new_game(self):
        self.world = World(self.levels[self.level_index])  # a brand-new level state = restart
        self.state, self.index, self.end_timer, self.won = PLAYING, 0, 0.0, False
        self._ended_audio_done = False
        self.audio.resume_all()
        self.audio.stop_loop("hum")
        self.audio.start_loop("ambient", "ambient", 0.5)

    def go_to_menu(self):
        self.world = World(self.levels[self.level_index])
        self.state, self.screen, self.index = MENU, "main", 0
        self.audio.resume_all()
        self.audio.stop_loop("hum")
        self.audio.start_loop("ambient", "ambient", 0.5)

    # ------------------------------------------------------------ per frame
    def update(self, dt, window):
        if self.state == MENU:
            self.world.idle(dt)
            if self.screen == "controls":
                if window.key_pressed(glfw.KEY_ESCAPE) or any(window.key_pressed(k) for k in SELECT_KEYS):
                    self.screen = "main"
                    self.audio.play("click", 0.6)
            else:
                self._select_if(self._navigate(window))
        elif self.state == PLAYING:
            if window.key_pressed(glfw.KEY_ESCAPE):
                self.state, self.index = PAUSED, 0
                self.audio.pause_all()
                return
            self._update_world(dt, window)
            if self.world.finished:
                self.end_timer += dt
                if self.end_timer >= END_SCREEN_DELAY:
                    self.state, self.index = ENDED, 0
                    self.won = self.world.player.escaped
        elif self.state == PAUSED:
            if window.key_pressed(glfw.KEY_ESCAPE):
                self._select("RESUME")
            else:
                self._select_if(self._navigate(window))
        elif self.state == ENDED:
            self._update_world(dt, window)               # world keeps animating behind the end screen
            self._select_if(self._navigate(window))

    def _select_if(self, item):
        if item is not None:
            self._select(item)

    def _update_world(self, dt, window):
        world = self.world
        world.update(dt, window)
        for name, x, z, volume in world.events:
            if x is None:
                self.audio.play(name, volume)
            else:
                self.audio.play_at(name, x, z, world.camera, volume)
        world.events.clear()
        gen = world.level.generator
        if world.finished and not self._ended_audio_done:   # silence the drone at the end
            self._ended_audio_done = True
            self.audio.stop_loop("ambient")
            self.audio.stop_loop("hum")
        elif world.level.power_on and gen is not None and not world.finished:
            self.audio.start_loop("hum", "hum", 0.0)
            self.audio.set_loop_at("hum", gen.cx, gen.cz, world.camera, 0.6)
