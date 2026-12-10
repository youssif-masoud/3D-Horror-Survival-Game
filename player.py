"""Player: movement + collision, flashlight and battery, health, keycards, interaction.
(No text rendering yet, so messages are shown in the window title. A real HUD comes in Stage 6.)"""
import math
import random
import glfw
import glm
import config
from game.door import Door
from game.locker import Locker
from game.items import KEYCARD, BATTERY, MEDKIT


class Player:
    def __init__(self, camera, level):
        self.camera = camera
        self.level = level
        self.flashlight_on = True
        self.battery = config.BATTERY_MAX
        self.health = config.HEALTH_MAX
        self.keycards = 0
        self.escaped = False
        self.dead = False
        self.message = ""
        self.message_timer = 0.0
        self.moving = False
        self.sprinting = False
        self.hurt_timer = 0.0
        self.hiding = None              # the Locker we are inside, or None
        self.monster_sees = False       # set by World: the monster can see us right now
        self._light_before_hiding = True
        self.fear = 0.0                 # 0..1, set by main.py from the monster's threat
        self.events = []                # sound events: (name, x, z), x/z None = not positional

    # ------------------------------------------------------------ messages / status
    def say(self, text, seconds=3.0):
        self.message, self.message_timer = text, seconds

    def status(self):
        power = "ON" if self.level.power_on else "OFF"
        return (f"Keycards {self.keycards}/{self.level.keycards_total}  |  "
                f"Battery {int(self.battery)}%  |  Health {int(self.health)}  |  Power {power}")

    def emit(self, name, x=None, z=None):
        self.events.append((name, x, z))

    # ------------------------------------------------------------ hiding
    def hide_in(self, locker):
        if self.monster_sees:
            self.say("It can see you! You can't hide now!")
            return
        self.hiding = locker
        self._light_before_hiding = self.flashlight_on
        self.flashlight_on = False                          # hiding in the dark
        self.camera.position.x, self.camera.position.z = locker.hide_pos
        self.camera.yaw, self.camera.pitch = locker.yaw, 0.0
        self.emit("door", locker.cx, locker.cz)
        self.say("Hiding... stay quiet.", 2.5)

    def leave_locker(self):
        locker, self.hiding = self.hiding, None
        if locker is None:
            return
        self.camera.position.x, self.camera.position.z = locker.exit_pos
        self.flashlight_on = self._light_before_hiding and self.battery > 0
        self.emit("door", locker.cx, locker.cz)

    def pulled_out(self):
        """The monster opened our locker."""
        self.leave_locker()
        self.say("It found you!", 2.5)

    def _hiding_update(self, window):
        """Inside a locker: you can only look through the slits and press E to climb out."""
        dx, dy = window.mouse_delta()
        self.camera.rotate(dx, dy, config.MOUSE_SENSITIVITY)
        limit = math.radians(config.LOCKER_LOOK_LIMIT_DEG)
        diff = (self.camera.yaw - self.hiding.yaw + math.pi) % (2 * math.pi) - math.pi
        self.camera.yaw = self.hiding.yaw + max(-limit, min(limit, diff))
        self.camera.pitch = max(-0.45, min(0.45, self.camera.pitch))
        if window.key_pressed(glfw.KEY_E):
            self.leave_locker()

    def take_damage(self, amount):
        """Used by the monster in Stage 4."""
        self.health = max(0, self.health - amount)
        self.hurt_timer = 0.5                               # red screen flash
        self.emit("hurt")
        if self.health <= 0 and not self.dead:
            self.dead = True
            self.emit("lose")
            self.say("YOU DIED", 1e9)

    @property
    def hurt_amount(self):
        return max(0.0, self.hurt_timer / 0.5)

    # ------------------------------------------------------------ flashlight
    def flashlight_power(self):
        """0..1 brightness sent to the shader. Dims and flickers when the battery is low."""
        if not self.flashlight_on:
            return 0.0
        if self.fear > 0.6 and random.random() < 0.10 * self.fear:
            return 0.0                                      # the monster is near: light stutters
        if self.battery >= config.BATTERY_LOW:
            return 1.0
        low = self.battery / config.BATTERY_LOW            # 1 -> 0 as the battery dies
        if random.random() < 0.05 + 0.25 * (1.0 - low):
            return 0.0                                      # flicker off for a frame
        return 0.3 + 0.7 * low

    # ------------------------------------------------------------ per-frame update
    def update(self, window, dt):
        if self.message_timer > 0:
            self.message_timer -= dt
            if self.message_timer <= 0:
                self.message = ""
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        if self.escaped or self.dead:
            self.moving = self.sprinting = False
            return                                          # game over: freeze controls

        self.moving = self.sprinting = False
        if self.hiding is not None:
            self._hiding_update(window)
            return

        dx, dy = window.mouse_delta()
        self.camera.rotate(dx, dy, config.MOUSE_SENSITIVITY)

        if window.key_pressed(glfw.KEY_F):
            if not self.flashlight_on and self.battery <= 0:
                self.say("No battery left! Find a battery.")
            else:
                self.flashlight_on = not self.flashlight_on
                self.emit("click")
        if window.key_pressed(glfw.KEY_E):
            self.interact()

        if self.flashlight_on:                              # battery drains while the light is on
            self.battery = max(0.0, self.battery - config.BATTERY_DRAIN * dt)
            if self.battery == 0.0:
                self.flashlight_on = False
                self.say("The flashlight battery is dead!")
                self.emit("click")

        move = glm.vec3(0)
        if window.key_down(glfw.KEY_W): move += self.camera.flat_front
        if window.key_down(glfw.KEY_S): move -= self.camera.flat_front
        if window.key_down(glfw.KEY_D): move += self.camera.flat_right
        if window.key_down(glfw.KEY_A): move -= self.camera.flat_right
        self.moving = glm.length(move) > 0
        self.sprinting = self.moving and window.key_down(glfw.KEY_LEFT_SHIFT)
        if self.moving:
            speed = config.WALK_SPEED
            if self.sprinting:
                speed *= config.SPRINT_MULTIPLIER
            move = glm.normalize(move) * speed * dt
            self._move(move.x, move.z)

        self._collect_pickups()
        pos = self.camera.position
        if self.level.exit_cell == self.level.cell_of(pos.x, pos.z):
            self.escaped = True
            self.say("YOU ESCAPED!", 1e9)
            self.emit("win")

    def _move(self, dx, dz):
        """Move one axis at a time so we slide along walls instead of sticking."""
        pos = self.camera.position
        if not self.level.collides(pos.x + dx, pos.z, config.PLAYER_RADIUS):
            pos.x += dx
        if not self.level.collides(pos.x, pos.z + dz, config.PLAYER_RADIUS):
            pos.z += dz

    def _collect_pickups(self):
        pos = self.camera.position
        r2 = config.PICKUP_RADIUS ** 2
        for item in self.level.pickups:
            if item.collected or (item.x - pos.x) ** 2 + (item.z - pos.z) ** 2 > r2:
                continue
            if item.kind == KEYCARD:
                self.keycards += 1
                self.say(f"Keycard collected ({self.keycards}/{self.level.keycards_total})")
            elif item.kind == BATTERY:
                if self.battery >= config.BATTERY_MAX:
                    continue                                # leave it for when you need it
                self.battery = min(config.BATTERY_MAX, self.battery + config.BATTERY_PICKUP)
                self.say("Battery collected")
            elif item.kind == MEDKIT:
                if self.health >= config.HEALTH_MAX:
                    continue
                self.health = min(config.HEALTH_MAX, self.health + config.MEDKIT_HEAL)
                self.say("Medkit used")
            item.collected = True
            self.emit("pickup")

    # ------------------------------------------------------------ interaction (doors + generator)
    def _reach(self, x, z):
        """Distance to (x, z) if it is close enough and in front of the camera, else None."""
        pos, front = self.camera.position, self.camera.flat_front
        vx, vz = x - pos.x, z - pos.z
        dist = math.hypot(vx, vz)
        if dist >= config.INTERACT_DISTANCE:
            return None
        if dist > 0.8 and (vx * front.x + vz * front.z) / dist < 0.6:
            return None                                     # not looking at it
        return dist

    def find_target(self):
        """Nearest interactable (door or generator) in reach."""
        candidates = list(self.level.doors) + list(self.level.lockers)
        if self.level.generator is not None:
            candidates.append(self.level.generator)
        best, best_dist = None, float("inf")
        for obj in candidates:
            dist = self._reach(obj.cx, obj.cz)
            if dist is not None and dist < best_dist:
                best, best_dist = obj, dist
        return best

    def hint(self):
        """What E would do right now."""
        if self.hiding is not None:
            return "[E] Leave the locker"
        target = self.find_target()
        if target is None:
            return ""
        if isinstance(target, Locker):
            return "[E] Hide in locker"
        if isinstance(target, Door):
            if target.locked:
                return "Locked - restore power at the generator"
            return "[E] Close door" if target.opening else "[E] Open door"
        if target.active:
            return "The generator is running"
        return f"[E] Start generator ({self.keycards}/{self.level.keycards_total} keycards)"

    def interact(self):
        target = self.find_target()
        if target is None:
            return
        if isinstance(target, Locker):
            self.hide_in(target)
        elif isinstance(target, Door):
            pos = self.camera.position
            if target.locked:
                self.say("The door is locked. Restore power first.")
                self.emit("locked")
            elif target.opening and self.level.cell_of(pos.x, pos.z) == (target.col, target.row):
                return                                      # never close a door on yourself
            else:
                target.toggle()
        else:                                               # the generator
            total = self.level.keycards_total
            if target.active:
                self.say("The generator is already running.")
            elif self.keycards < total:
                self.say(f"The generator needs all {total} keycards ({self.keycards}/{total}).")
            else:
                self.level.set_power(True)
                self.emit("power")
                self.say("Power restored! The exit door is unlocked.", 5.0)
