"""The monster's 3D model, built from boxes. Origin = feet, it faces +X.
Body is dark (you only see it in the flashlight beam); the eyes are drawn glowing red."""
import numpy as np
from game.geometry import add_box

SKIN = (0.16, 0.18, 0.15)
DARK = (0.10, 0.11, 0.10)


def build_monster_body():
    v = []
    add_box(v, (-0.12, 0.0, -0.26), (0.14, 0.95, -0.08), DARK)       # legs
    add_box(v, (-0.12, 0.0, 0.08), (0.14, 0.95, 0.26), DARK)
    add_box(v, (-0.26, 0.95, -0.32), (0.26, 1.75, 0.32), SKIN)        # torso
    add_box(v, (-0.10, 0.45, -0.46), (0.12, 1.70, -0.32), DARK)       # long arms
    add_box(v, (-0.10, 0.45, 0.32), (0.12, 1.70, 0.46), DARK)
    add_box(v, (-0.18, 1.75, -0.20), (0.20, 2.15, 0.20), SKIN)        # head
    return np.array(v, dtype=np.float32)


def build_monster_eyes():
    v = []
    red = (1.0, 0.05, 0.05)
    add_box(v, (0.20, 1.93, -0.14), (0.23, 2.01, -0.05), red)
    add_box(v, (0.20, 1.93, 0.05), (0.23, 2.01, 0.14), red)
    return np.array(v, dtype=np.float32)
