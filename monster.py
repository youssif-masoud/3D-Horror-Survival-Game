"""Monster AI: a finite state machine.

    PATROL --(sees/hears player)--> CHASE --(close and visible)--> ATTACK
       ^                              |  ^                            |
       |                  (loses player) |                            |
       |                              v  +---(player steps away)------+
       +-----(waited, looked around)-- SEARCH --(notices player)--> CHASE

The monster walks along grid paths (BFS), opens unlocked doors, and notices you by:
  * sight   - line of sight within range (range is shorter when your flashlight is OFF)
  * hearing - it hears you sprinting nearby, even through walls
"""
import math
import config
from game.pathfinding import find_path

PATROL, CHASE, ATTACK, SEARCH = "patrol", "chase", "attack", "search"


class Monster:
    def __init__(self, level, speed_mult=1.0):
        self.level = level
        self.speed_mult = speed_mult        # harder levels = faster monster
        self.x, self.z = level.monster_start
        self.heading = 0.0                  # radians, same convention as the camera yaw
        self.moving = False
        self.state = PATROL
        self.path = []                      # list of (col,row) cells still to walk
        self.patrol_index = -1
        self.wait_timer = 0.0
        self.last_known = None              # cell where the player was last noticed
        self.lose_timer = 0.0
        self.search_timer = 0.0
        self.repath_timer = 0.0
        self.attack_cooldown = 0.0
        self.grace = config.MONSTER_GRACE
        self.step_timer = 0.0
        self.sees_player = False            # read by the player: you can't hide while watched
        self.check_locker = None            # locker it is walking over to open
        self._checked_lockers = False
        self.events = []                    # sound events: (name, x, z)

    # ------------------------------------------------------------------ senses
    @property
    def cell(self):
        return self.level.cell_of(self.x, self.z)

    def _distance_to(self, pos):
        return math.hypot(pos.x - self.x, pos.z - self.z)

    def _line_of_sight(self, pos):
        """March along the line to the player; walls, closed doors and shelves block it."""
        dist = self._distance_to(pos)
        steps = max(1, int(dist / 0.3))
        for i in range(1, steps):
            t = i / steps
            col, row = self.level.cell_of(self.x + (pos.x - self.x) * t, self.z + (pos.z - self.z) * t)
            if self.level.blocks_sight(col, row):
                return False
        return True

    def _sees(self, player):
        if player.hiding is not None:
            return False                                  # hidden: invisible
        pos = player.camera.position
        rng = config.MONSTER_SIGHT_LIGHT if player.flashlight_on else config.MONSTER_SIGHT_DARK
        return self._distance_to(pos) <= rng and self._line_of_sight(pos)

    def _hears(self, player):
        if player.hiding is not None:
            return False
        pos = player.camera.position
        dist = self._distance_to(pos)
        if player.sprinting and dist <= config.MONSTER_HEAR_SPRINT:
            return True
        return player.moving and dist <= config.MONSTER_HEAR_WALK

    # ------------------------------------------------------------------ movement
    def _set_path(self, goal):
        path = find_path(self.level, self.cell, goal)
        self.path = path[1:] if path else []          # drop the cell we are standing in

    def _follow_path(self, dt, speed):
        self.moving = False
        if not self.path:
            return
        col, row = self.path[0]
        door = self.level.door_at(col, row)
        if door is not None:
            if door.locked:
                self.path = []                        # cannot pass a locked door
                return
            door.opening = True                       # the monster opens doors for itself
            if door.blocking:
                return                                # wait for it to slide up
        tx, tz = self.level.cell_center(col, row)
        dx, dz = tx - self.x, tz - self.z
        dist = math.hypot(dx, dz)
        step = speed * dt
        if dist <= step:
            self.x, self.z = tx, tz
            self.path.pop(0)
        else:
            self.x += dx / dist * step
            self.z += dz / dist * step
        if dist > 1e-4:
            self.heading = math.atan2(dz, dx)
        self.moving = True

    def _move_directly(self, pos, dt, speed):
        """Final approach: walk straight at the player."""
        dx, dz = pos.x - self.x, pos.z - self.z
        dist = math.hypot(dx, dz)
        if dist > 1e-4:
            step = min(speed * dt, dist)
            self.x += dx / dist * step
            self.z += dz / dist * step
            self.heading = math.atan2(dz, dx)
            self.moving = True

    def threat(self, player):
        """0..1 how scary the situation is right now (drives heartbeat, vignette, camera shake)."""
        if player.dead or player.escaped:
            return 0.0
        pos = player.camera.position
        t = max(0.0, min(1.0, 1.0 - (self._distance_to(pos) - 3.0) / 10.0))
        if not self._line_of_sight(pos):
            t *= 0.5                                   # muffled by walls
        if self.state == CHASE:
            t = max(t, 0.6)
        elif self.state == ATTACK:
            t = 1.0
        return t

    # ------------------------------------------------------------------ state machine
    def update(self, dt, player):
        if player.dead or player.escaped:
            self.moving = False
            return
        self.grace = max(0.0, self.grace - dt)
        sees = self.grace <= 0 and self._sees(player)
        self.sees_player = sees
        noticed = sees or (self.grace <= 0 and self._hears(player))

        if self.state == PATROL:
            self._patrol(dt, player, noticed)
        elif self.state == CHASE:
            self._chase(dt, player, sees, noticed)
        elif self.state == ATTACK:
            self._attack(dt, player, sees)
        elif self.state == SEARCH:
            self._search(dt, player, noticed)

        if self.moving:                               # heavy footsteps (faster when chasing)
            self.step_timer -= dt
            if self.step_timer <= 0:
                self.events.append(("monster_step", self.x, self.z))
                self.step_timer = 0.45 if self.state == CHASE else 0.8

    def _notice(self, player):
        pos = player.camera.position
        self.last_known = self.level.cell_of(pos.x, pos.z)
        self.lose_timer = 0.0

    def _start_chase(self, player):
        if self.state != CHASE:                       # it just noticed you: growl + sting
            self.events.append(("growl", self.x, self.z))
            self.events.append(("sting", None, None))
        self.state = CHASE
        self.repath_timer = 0.0
        self._notice(player)

    def _patrol(self, dt, player, noticed):
        if noticed:
            self._start_chase(player)
            return
        points = self.level.patrol_points
        if self.path:
            self._follow_path(dt, config.MONSTER_PATROL_SPEED * self.speed_mult)
        else:
            self.moving = False
            self.wait_timer -= dt
            if self.wait_timer <= 0 and points:
                self.patrol_index = (self.patrol_index + 1) % len(points)
                self._set_path(points[self.patrol_index])
                self.wait_timer = config.MONSTER_PATROL_WAIT

    def _chase(self, dt, player, sees, noticed):
        pos = player.camera.position
        if noticed:
            self._notice(player)
        else:
            self.lose_timer += dt

        if sees and self._distance_to(pos) <= config.MONSTER_ATTACK_RANGE:
            self.state = ATTACK
            self.attack_cooldown = 0.5                # short wind-up before the first hit
            self.moving = False
            return
        if self.lose_timer >= config.MONSTER_LOSE_TIME:
            self.state = SEARCH
            self.check_locker, self._checked_lockers = None, False
            self.search_timer = config.MONSTER_SEARCH_TIME
            self._set_path(self.last_known)
            return

        if sees and (self._distance_to(pos) < 1.8 or not self.path):   # final approach (or the path ran out)
            self.path = []
            self.moving = False
            self._move_directly(pos, dt, config.MONSTER_CHASE_SPEED * self.speed_mult)
            return
        self.repath_timer -= dt
        if self.repath_timer <= 0 or not self.path:
            self._set_path(self.last_known)
            self.repath_timer = config.MONSTER_REPATH_INTERVAL
        self._follow_path(dt, config.MONSTER_CHASE_SPEED * self.speed_mult)

    def _attack(self, dt, player, sees):
        pos = player.camera.position
        self.moving = False
        self.heading = math.atan2(pos.z - self.z, pos.x - self.x)    # face the player
        if not sees or self._distance_to(pos) > config.MONSTER_ATTACK_RANGE + 0.6:
            self.state = CHASE
            self.repath_timer = 0.0
            return
        self.attack_cooldown -= dt
        if self.attack_cooldown <= 0:
            player.take_damage(config.MONSTER_DAMAGE)
            self.attack_cooldown = config.MONSTER_ATTACK_COOLDOWN

    def _open_locker(self, player):
        locker, self.check_locker = self.check_locker, None
        if player.hiding is locker:                    # still inside: caught!
            player.pulled_out()
            player.take_damage(config.MONSTER_DAMAGE)
            self._start_chase(player)

    def _search(self, dt, player, noticed):
        if noticed:
            self._start_chase(player)
            return
        if self.path:
            self._follow_path(dt, config.MONSTER_SEARCH_SPEED * self.speed_mult)
            return
        self.moving = False
        if self.check_locker is not None:              # arrived next to the locker: open it
            self._open_locker(player)
            return
        if not self._checked_lockers:                  # reached the last place it saw you
            self._checked_lockers = True
            locker = player.hiding
            if locker is not None and math.hypot(locker.cx - self.x, locker.cz - self.z) <= config.MONSTER_LOCKER_CHECK_RADIUS:
                self.check_locker = locker             # you hid too close: it goes to check
                self._set_path((locker.col, locker.row))
                if not self.path:
                    self._open_locker(player)
                return
        self.heading += 1.8 * dt                       # look around
        self.search_timer -= dt
        if self.search_timer <= 0:                      # give up: go back to patrolling
            self.state = PATROL
            points = self.level.patrol_points
            if points:
                nearest = min(range(len(points)),
                              key=lambda i: math.hypot(points[i][0] - self.cell[0], points[i][1] - self.cell[1]))
                self.patrol_index = nearest - 1
            self.wait_timer = 0.0
