"""Collectible items and the generator.
Pickups are small glowing models that float and spin; you collect them by walking into them.
Geometry is built around the origin, and main.py moves/rotates it with a model matrix."""
import numpy as np
from game.geometry import add_box, MAT_METAL

KEYCARD, BATTERY, MEDKIT = "keycard", "battery", "medkit"


class Pickup:
    def __init__(self, kind, x, z, phase=0.0):
        self.kind = kind
        self.x, self.z = x, z
        self.phase = phase          # offsets the bobbing so items don't all move together
        self.collected = False


def build_pickup_geometry(kind):
    v = []
    if kind == KEYCARD:
        add_box(v, (-0.22, -0.14, -0.015), (0.22, 0.14, 0.015), (0.95, 0.80, 0.20))   # gold card
        add_box(v, (-0.20, -0.06, -0.02), (0.20, -0.01, 0.02), (0.10, 0.10, 0.10))    # magnetic stripe
    elif kind == BATTERY:
        add_box(v, (-0.10, -0.18, -0.10), (0.10, 0.12, 0.10), (0.20, 0.90, 0.30))
        add_box(v, (-0.05, 0.12, -0.05), (0.05, 0.18, 0.05), (0.80, 0.80, 0.80))      # terminal cap
    elif kind == MEDKIT:
        add_box(v, (-0.22, -0.15, -0.15), (0.22, 0.15, 0.15), (0.90, 0.90, 0.90))
        add_box(v, (-0.15, -0.04, -0.16), (0.15, 0.04, 0.16), (0.85, 0.10, 0.10))     # red cross
        add_box(v, (-0.04, -0.12, -0.16), (0.04, 0.12, 0.16), (0.85, 0.10, 0.10))
    return np.array(v, dtype=np.float32)


class Generator:
    """Emergency generator. Needs all keycards to start. Starting it restores power (unlocks doors)."""

    def __init__(self, col, row, cx, cz):
        self.col, self.row = col, row
        self.cx, self.cz = cx, cz
        self.active = False

    def build_body_geometry(self):
        v = []
        x, z = self.cx, self.cz
        add_box(v, (x - 0.7, 0.0, z - 0.5), (x + 0.7, 1.3, z + 0.5), (0.28, 0.30, 0.30), MAT_METAL)   # main body
        add_box(v, (x - 0.6, 1.3, z - 0.4), (x + 0.6, 1.4, z + 0.4), (0.20, 0.20, 0.22), MAT_METAL)   # top plate
        add_box(v, (x + 0.35, 1.4, z - 0.1), (x + 0.55, 1.9, z + 0.1), (0.35, 0.35, 0.38)) # exhaust pipe
        return np.array(v, dtype=np.float32)

    def build_lamp_geometry(self, active):
        color = (0.1, 1.0, 0.2) if active else (1.0, 0.1, 0.1)    # green = running, red = off
        v = []
        add_box(v, (self.cx - 0.3, 1.4, self.cz - 0.12), (self.cx + 0.1, 1.55, self.cz + 0.12), color)
        return np.array(v, dtype=np.float32)
