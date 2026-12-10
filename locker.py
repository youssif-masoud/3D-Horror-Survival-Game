"""Lockers are hiding spots. Stand near one and press E to climb in; press E again to leave.
While you are inside the monster cannot see or hear you - but if it loses you close to your
locker it will check it, and then you are in big trouble.

The locker stands against a wall of its map cell (it faces away from the wall)."""
import math
import numpy as np
from game.geometry import add_box, MAT_METAL

METAL = (0.30, 0.34, 0.36)
DARK = (0.08, 0.09, 0.10)
NORTH, SOUTH, WEST, EAST = (0, -1), (0, 1), (-1, 0), (1, 0)


class Locker:
    def __init__(self, col, row, cell_x, cell_z, wall_dir):
        self.col, self.row = col, row
        wx, wz = wall_dir                              # unit vector pointing at the wall behind it
        fx, fz = -wx, -wz                              # the way the door faces
        self.cx, self.cz = cell_x + wx * 0.7, cell_z + wz * 0.7
        self.yaw = math.atan2(fz, fx)                  # camera yaw that looks out of the door
        self.hide_pos = (self.cx + fx * 0.1, self.cz + fz * 0.1)
        self.exit_pos = (self.cx + fx * 0.8, self.cz + fz * 0.8)
        hx, hz = (0.3, 0.5) if wx != 0 else (0.5, 0.3)
        self.aabb = (self.cx - hx, self.cz - hz, self.cx + hx, self.cz + hz)    # collision box


def build_locker_geometry():
    """One locker, centred on the origin and facing +X. main renderer rotates/places it."""
    v = []
    add_box(v, (-0.30, 0.0, -0.50), (0.30, 2.1, 0.50), METAL, MAT_METAL)                       # body
    add_box(v, (0.30, 0.05, -0.46), (0.33, 2.05, 0.46), (0.26, 0.30, 0.32), MAT_METAL)         # door panel
    for i in range(4):                                                              # vent slits
        y = 1.55 + i * 0.12
        add_box(v, (0.33, y, -0.28), (0.34, y + 0.04, 0.28), DARK)
    add_box(v, (0.33, 1.0, 0.33), (0.38, 1.25, 0.39), (0.75, 0.75, 0.78))           # handle
    return np.array(v, dtype=np.float32)
