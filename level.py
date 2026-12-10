"""Level: text map -> 3D geometry + collision + doors + furniture.
Pure Python/NumPy (no OpenGL), so it is easy to test and explain.

Map legend
  #  wall           .  floor          P  player start
  D  door           L  locked door (unlocked with a keycard in Stage 3)
  C  crate          T  table          S  shelf / server rack
  K  keycard        B  battery        H  medkit
  G  generator      E  exit zone (reach it to win)
  M  monster start  1-9 patrol waypoints (the monster visits them in numeric order)
  *  ceiling lamp (every 3rd lamp flickers)
  O  locker = hiding spot (must touch a wall; it faces away from it)
Anything else that is not '#' or ' ' is walkable floor."""
import math
import numpy as np
import config
from game.door import Door
from game.lamps import Lamp
from game.locker import Locker, NORTH, SOUTH, WEST, EAST
from game.items import Pickup, Generator, KEYCARD, BATTERY, MEDKIT
from game.geometry import add_quad, add_box, MAT_WALL, MAT_FLOOR, MAT_CEILING, MAT_METAL, MAT_WOOD

FLOOR_COLOR = (0.35, 0.37, 0.40)
CEILING_COLOR = (0.22, 0.22, 0.25)
WALL_COLOR = (0.45, 0.50, 0.45)
CRATE_COLOR = (0.45, 0.30, 0.15)
TABLE_COLOR = (0.38, 0.27, 0.20)
SHELF_COLOR = (0.25, 0.30, 0.36)


class Level:
    def __init__(self, rows):
        width = max(len(r) for r in rows)
        self.rows = [r.ljust(width, "#") for r in rows]   # pad ragged lines with wall
        self.height = len(self.rows)
        self.width = width
        self.player_start = (1.5 * config.CELL_SIZE, 1.5 * config.CELL_SIZE)
        self.doors = []
        self._door_at = {}          # (col,row) -> Door
        self.props = []             # visual boxes: (min_corner, max_corner, color)
        self.obstacles = []         # collision boxes: (x0, z0, x1, z1)
        self.pickups = []
        self.generator = None
        self.exit_cell = None
        self.keycards_total = 0
        self.monster_start = None
        self.lamps = []
        self.lockers = []
        self.patrol_points = []
        self.static_blocked = set()   # cells filled by furniture (the monster walks around them)
        self._parse()

    @classmethod
    def from_file(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            rows = [line.rstrip("\n") for line in f if line.strip()]
        return cls(rows)

    # ---------------------------------------------------------------- parsing
    def _parse(self):
        waypoints = []
        for r, line in enumerate(self.rows):
            for c, ch in enumerate(line):
                cx, cz = self.cell_center(c, r)
                if ch == "P":
                    self.player_start = (cx, cz)
                elif ch in "DL":
                    spans_x = self.is_wall(c - 1, r) and self.is_wall(c + 1, r)
                    door = Door(c, r, cx, cz, spans_x, locked=(ch == "L"))
                    self.doors.append(door)
                    self._door_at[(c, r)] = door
                elif ch in "KBH":
                    kind = {"K": KEYCARD, "B": BATTERY, "H": MEDKIT}[ch]
                    self.pickups.append(Pickup(kind, cx, cz, phase=len(self.pickups) * 1.3))
                    if ch == "K":
                        self.keycards_total += 1
                elif ch == "G":
                    self.generator = Generator(c, r, cx, cz)
                    self.obstacles.append((cx - 0.7, cz - 0.5, cx + 0.7, cz + 0.5))
                elif ch == "E":
                    self.exit_cell = (c, r)
                elif ch == "*":
                    kind = "flicker" if len(self.lamps) % 3 == 0 else "steady"
                    self.lamps.append(Lamp(cx, config.WALL_HEIGHT - 0.01, cz, kind))
                elif ch == "O":
                    wall = next((d for d in (NORTH, SOUTH, WEST, EAST) if self.is_wall(c + d[0], r + d[1])), None)
                    if wall is None:
                        raise ValueError(f"Locker at column {c}, row {r} must touch a wall")
                    locker = Locker(c, r, cx, cz, wall)
                    self.lockers.append(locker)
                    x0, z0, x1, z1 = locker.aabb
                    self.obstacles.append((x0, z0, x1, z1))
                elif ch == "M":
                    self.monster_start = (cx, cz)
                elif ch.isdigit():
                    waypoints.append((int(ch), (c, r)))
                elif ch == "C":
                    self._add_prop((cx - 0.55, 0, cz - 0.55), (cx + 0.55, 1.1, cz + 0.55), CRATE_COLOR)
                elif ch == "S":
                    self._add_prop((cx - 0.9, 0, cz - 0.35), (cx + 0.9, 2.2, cz + 0.35), SHELF_COLOR, material=MAT_METAL)
                elif ch == "T":
                    self._add_table(cx, cz)

        self.patrol_points = [cell for _, cell in sorted(waypoints)]
        for r, line in enumerate(self.rows):
            for c, ch in enumerate(line):
                if ch in "CTSGO":
                    self.static_blocked.add((c, r))

    def _add_prop(self, mn, mx, color, solid=True, material=MAT_WOOD):
        self.props.append((mn, mx, color, material))
        if solid:
            self.obstacles.append((mn[0], mn[2], mx[0], mx[2]))

    def _add_table(self, cx, cz):
        hx, hz, leg = 0.8, 0.5, 0.1
        self._add_prop((cx - hx, 0.75, cz - hz), (cx + hx, 0.85, cz + hz), TABLE_COLOR)   # top (solid)
        for sx in (-1, 1):                                                                  # four legs
            for sz in (-1, 1):
                lx, lz = cx + sx * (hx - leg), cz + sz * (hz - leg)
                self._add_prop((lx - leg / 2, 0, lz - leg / 2), (lx + leg / 2, 0.75, lz + leg / 2),
                               TABLE_COLOR, solid=False)

    # ---------------------------------------------------------------- queries
    def cell_center(self, col, row):
        return ((col + 0.5) * config.CELL_SIZE, (row + 0.5) * config.CELL_SIZE)

    def cell_of(self, x, z):
        return math.floor(x / config.CELL_SIZE), math.floor(z / config.CELL_SIZE)

    def is_wall(self, col, row):
        if row < 0 or row >= self.height or col < 0 or col >= self.width:
            return True
        return self.rows[row][col] in "# "

    def door_at(self, col, row):
        return self._door_at.get((col, row))

    def is_walkable(self, col, row):
        """For the monster's pathfinding: not a wall, not furniture, not a locked door."""
        if self.is_wall(col, row) or (col, row) in self.static_blocked:
            return False
        door = self._door_at.get((col, row))
        return door is None or not door.locked

    def blocks_sight(self, col, row):
        """Walls, closed doors and tall shelves hide the player from the monster."""
        if self.is_wall(col, row) or self.rows[row][col] == "S":
            return True
        door = self._door_at.get((col, row))
        return door is not None and door.blocking

    def collides(self, x, z, radius):
        """Is a player box centred at (x, z) touching a wall, a closed door or furniture?"""
        for cx in (x - radius, x + radius):
            for cz in (z - radius, z + radius):
                col, row = self.cell_of(cx, cz)
                if self.is_wall(col, row):
                    return True
                door = self._door_at.get((col, row))
                if door is not None and door.blocking:
                    return True
        for x0, z0, x1, z1 in self.obstacles:
            if x + radius > x0 and x - radius < x1 and z + radius > z0 and z - radius < z1:
                return True
        return False

    def update(self, dt):
        for door in self.doors:
            door.update(dt)
        for lamp in self.lamps:
            lamp.update(dt, self.power_on)

    @property
    def power_on(self):
        return self.generator is not None and self.generator.active

    def set_power(self, on):
        """Starting the generator unlocks every door that was waiting for power."""
        if self.generator is not None:
            self.generator.active = on
        if on:
            for lamp in self.lamps:
                lamp.surge = config.LAMP_SURGE_TIME     # power surge
            for door in self.doors:
                if door.requires_power:
                    door.unlock()

    # ---------------------------------------------------------------- geometry
    def build_glow_geometry(self):
        """Things that glow in the dark (drawn with emissive lighting): the exit pad."""
        verts = []
        if self.exit_cell is not None:
            cx, cz = self.cell_center(*self.exit_cell)
            add_box(verts, (cx - 0.7, 0.0, cz - 0.7), (cx + 0.7, 0.03, cz + 0.7), (0.1, 0.9, 0.3))
        return np.array(verts, dtype=np.float32)

    def build_geometry(self):
        """Static geometry (floor, ceiling, walls, furniture) as ONE flat float array = one draw call.
        Doors are separate because they move."""
        s, h = config.CELL_SIZE, config.WALL_HEIGHT
        verts = []
        for r in range(self.height):
            for c in range(self.width):
                if self.is_wall(c, r):
                    continue
                x0, x1 = c * s, (c + 1) * s
                z0, z1 = r * s, (r + 1) * s
                add_quad(verts, (x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1), (0, 1, 0), FLOOR_COLOR, MAT_FLOOR)
                add_quad(verts, (x0, h, z0), (x0, h, z1), (x1, h, z1), (x1, h, z0), (0, -1, 0), CEILING_COLOR, MAT_CEILING)
                # Only build wall faces that border a walkable cell (hidden faces are skipped)
                if self.is_wall(c, r - 1):
                    add_quad(verts, (x0, 0, z0), (x1, 0, z0), (x1, h, z0), (x0, h, z0), (0, 0, 1), WALL_COLOR, MAT_WALL)
                if self.is_wall(c, r + 1):
                    add_quad(verts, (x1, 0, z1), (x0, 0, z1), (x0, h, z1), (x1, h, z1), (0, 0, -1), WALL_COLOR, MAT_WALL)
                if self.is_wall(c - 1, r):
                    add_quad(verts, (x0, 0, z1), (x0, 0, z0), (x0, h, z0), (x0, h, z1), (1, 0, 0), WALL_COLOR, MAT_WALL)
                if self.is_wall(c + 1, r):
                    add_quad(verts, (x1, 0, z0), (x1, 0, z1), (x1, h, z1), (x1, h, z0), (-1, 0, 0), WALL_COLOR, MAT_WALL)
        for mn, mx, color, material in self.props:
            add_box(verts, mn, mx, color, material)
        return np.array(verts, dtype=np.float32)
