"""Sliding door: a slab that moves up into the ceiling.
It blocks the player until it is open enough to walk under.
Locked doors (red) unlock when the generator is started."""
import numpy as np
import config
from game.geometry import add_box, MAT_METAL

COLOR_UNLOCKED = (0.30, 0.38, 0.46)
COLOR_LOCKED = (0.55, 0.18, 0.15)
BLOCKING_UNTIL = 0.7      # door bottom must be above head height before we can pass


class Door:
    def __init__(self, col, row, center_x, center_z, spans_x, locked=False):
        self.col, self.row = col, row
        self.cx, self.cz = center_x, center_z
        self.spans_x = spans_x          # True: slab is wide along X (door in an east-west corridor)
        self.locked = locked
        self.requires_power = locked    # locked doors unlock when the generator starts
        self.opening = False            # target state
        self.open_amount = 0.0          # 0 = closed, 1 = fully raised

    @property
    def blocking(self):
        return self.open_amount < BLOCKING_UNTIL

    def unlock(self):
        self.locked = False

    def toggle(self):
        if self.locked:
            return False
        self.opening = not self.opening
        return True

    def update(self, dt):
        step = dt / config.DOOR_OPEN_TIME
        target = 1.0 if self.opening else 0.0
        if self.open_amount < target:
            self.open_amount = min(target, self.open_amount + step)
        else:
            self.open_amount = max(target, self.open_amount - step)

    @property
    def height_offset(self):
        """How far up the slab is raised (used as a translation in the model matrix)."""
        return self.open_amount * config.WALL_HEIGHT

    def build_geometry(self, locked=None):
        if locked is None:
            locked = self.locked
        half_long = config.CELL_SIZE / 2
        half_thin = config.DOOR_THICKNESS / 2
        hx, hz = (half_long, half_thin) if self.spans_x else (half_thin, half_long)
        color = COLOR_LOCKED if locked else COLOR_UNLOCKED
        verts = []
        add_box(verts, (self.cx - hx, 0.0, self.cz - hz),
                (self.cx + hx, config.WALL_HEIGHT, self.cz + hz), color, MAT_METAL)
        return np.array(verts, dtype=np.float32)
