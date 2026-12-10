"""World = everything that exists during one playthrough: level, camera, player, monster.
Creating a new World is how the game restarts. update() also collects the sound events
(footsteps, doors, monster...) so the caller only has to play them."""
import config
from engine.camera import Camera
from game.level import Level
from game.player import Player
from game.monster import Monster

SOUND_VOLUME = {"growl": 1.0, "monster_step": 0.9, "door": 0.8, "footstep": 0.35}


class World:
    def __init__(self, level_def):
        """level_def: dict with "path", "name" and "monster_speed" (see config.LEVELS)."""
        self.level_path = level_def["path"]
        self.level_name = level_def["name"]
        self.level = Level.from_file(self.level_path)
        sx, sz = self.level.player_start
        self.camera = Camera((sx, config.EYE_HEIGHT, sz), yaw=0.0, fov=config.FOV_DEGREES,
                             near=config.NEAR_PLANE, far=config.FAR_PLANE)
        self.player = Player(self.camera, self.level)
        self.monster = Monster(self.level, level_def.get("monster_speed", 1.0)) if self.level.monster_start is not None else None
        self.fear = 0.0
        self.time_played = 0.0
        self.events = []                    # (name, x, z, volume); x/z None = not positional
        self._step_timer = 0.0
        self._heart_timer = 0.0
        self._door_state = {id(d): d.opening for d in self.level.doors}

    @property
    def finished(self):
        return self.player.dead or self.player.escaped

    def idle(self, dt):
        """Used behind the main menu: lamps keep flickering and the camera drifts slowly."""
        self.level.update(dt)
        self.camera.yaw += 0.08 * dt

    def update(self, dt, window):
        if self.monster is not None:
            self.player.monster_sees = self.monster.sees_player
        self.player.update(window, dt)
        if self.monster is not None:
            self.monster.update(dt, self.player)
        self.level.update(dt)                               # doors + lamps
        if not self.finished:
            self.time_played += dt

        # fear rises quickly when the monster is near and fades slowly
        target = self.monster.threat(self.player) if self.monster is not None else 0.0
        self.fear += (target - self.fear) * min(1.0, dt * (3.0 if target > self.fear else 1.0))
        self.player.fear = self.fear

        self._collect_sound_events(dt)

    def _collect_sound_events(self, dt):
        sources = [self.player.events]
        if self.monster is not None:
            sources.append(self.monster.events)
        for events in sources:
            for name, x, z in events:
                self.events.append((name, x, z, SOUND_VOLUME.get(name, 1.0)))
            events.clear()
        for door in self.level.doors:                       # a door starts moving -> slide sound
            if door.opening != self._door_state[id(door)]:
                self._door_state[id(door)] = door.opening
                self.events.append(("door", door.cx, door.cz, SOUND_VOLUME["door"]))
        if self.finished:
            return
        if self.player.moving:                              # player footsteps
            self._step_timer -= dt
            if self._step_timer <= 0:
                self.events.append(("footstep", None, None, SOUND_VOLUME["footstep"]))
                self._step_timer = 0.3 if self.player.sprinting else 0.5
        if self.fear > 0.35:                                # heartbeat, faster when more scared
            self._heart_timer -= dt
            if self._heart_timer <= 0:
                self.events.append(("heartbeat", None, None, min(1.0, self.fear)))
                self._heart_timer = 1.0 - 0.55 * self.fear
