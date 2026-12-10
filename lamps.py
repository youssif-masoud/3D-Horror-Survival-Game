"""Ceiling lamps. They are real point lights in the shader.
  * Before the generator is started the power is out: steady lamps are dead and
    'flicker' lamps only give short flashes - you glimpse the room, then it's dark again.
  * Starting the generator makes every lamp strobe for a moment (power surge), then steady
    lamps stay on and flicker lamps keep randomly stuttering."""
import random
import numpy as np
import config
from game.geometry import add_box


class Lamp:
    def __init__(self, x, y, z, kind):
        self.x, self.y, self.z = x, y, z
        self.kind = kind                    # "steady" or "flicker"
        self.level = 0.0                    # current brightness 0..1 (sent to the shader)
        self.timer = random.uniform(0.0, 2.0)
        self.burst_left = 0
        self.surge = 0.0

    def update(self, dt, power_on):
        steady = 1.0 if power_on else 0.0
        if self.surge > 0:                  # power surge: wild strobing
            self.surge -= dt
            self.timer -= dt
            if self.timer <= 0:
                self.level = random.choice((0.0, 0.5, 1.0))
                self.timer = random.uniform(0.03, 0.1)
            if self.surge <= 0:
                self.level = steady
            return
        if self.kind == "steady":
            self.level = steady
            return
        self.timer -= dt
        if self.timer > 0:
            return
        if self.burst_left > 0:             # in the middle of a flicker burst
            self.burst_left -= 1
            if self.burst_left > 0:
                self.level = random.choice((0.0, 0.4, 1.0))
                self.timer = random.uniform(0.03, 0.1)
            else:
                self.level = steady
                self.timer = random.uniform(2.0, 6.0)      # calm period before the next burst
        else:
            self.level = steady
            self.burst_left = random.randint(3, 9)
            self.timer = 0.0


def build_lamp_fixture():
    """A flat light fixture, centred on the origin. main.py places it with a model matrix."""
    v = []
    add_box(v, (-0.5, -0.06, -0.15), (0.5, 0.0, 0.15), (1.0, 0.95, 0.85))
    return np.array(v, dtype=np.float32)
