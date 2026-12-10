"""Sound, with no audio files needed: every effect is synthesised with NumPy at start-up.
pygame is OPTIONAL. If it is missing (or there is no sound device) the game runs silently.

Positional sound: volume falls off with distance and is panned left/right relative to where
the player is looking."""
import math
import numpy as np

SR = 22050
_rng = np.random.default_rng(7)


# ------------------------------------------------------------------ synthesis helpers
def _t(seconds):
    return np.arange(int(SR * seconds)) / SR

def _noise(n):
    return _rng.standard_normal(n)

def _lowpass(x, cutoff):
    spectrum = np.fft.rfft(x)
    spectrum[np.fft.rfftfreq(len(x), 1 / SR) > cutoff] = 0
    return np.fft.irfft(spectrum, len(x))

def _decay(t, rate):
    return np.exp(-t * rate)

def _tone(t, freq):
    return np.sin(2 * np.pi * freq * t)

def _saw(phase):
    return 2.0 * (phase % 1.0) - 1.0

def _norm(x, peak=0.9):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def _build_sounds():
    s = {}
    t = _t(0.16)
    s["footstep"] = _norm(_lowpass(_noise(len(t)), 900) * _decay(t, 28) + _tone(t, 80) * _decay(t, 40) * 0.8)

    t = _t(0.35)
    s["monster_step"] = _norm(_tone(t, 45) * _decay(t, 11) + _lowpass(_noise(len(t)), 300) * _decay(t, 14) * 0.6)

    t = _t(0.9)
    slide = np.sin(np.pi * t / 0.9)
    s["door"] = _norm(_lowpass(_noise(len(t)), 1400) * slide * 0.6 + _tone(t, 70) * slide * 0.5, 0.7)

    t = _t(0.35)
    s["pickup"] = _norm(_tone(t, 660) * _decay(t, 12) * (t < 0.1) +
                        _tone(t, 990) * _decay(t - 0.08, 9) * (t >= 0.08), 0.6)

    t = _t(0.04)
    s["click"] = _norm(_noise(len(t)) * _decay(t, 120), 0.5)

    t = _t(0.4)
    buzz = np.sign(_tone(t, 110)) * ((t < 0.15) | ((t > 0.22) & (t < 0.37)))
    s["locked"] = _norm(_lowpass(buzz.astype(float), 600), 0.5)

    t = _t(3.0)
    freq = 40 + 90 * (t / 3.0) ** 2
    phase = np.cumsum(freq) / SR
    rise = np.minimum(1.0, t / 2.0)
    clunk = _tone(t, 55) * _decay(t, 9)
    s["power"] = _norm((_tone(phase, 1) + 0.5 * _tone(phase * 2, 1)) * rise + clunk * 1.2 +
                       _lowpass(_noise(len(t)), 400) * rise * 0.3, 0.8)

    t = _t(1.4)                                                   # monster growl
    phase = np.cumsum(np.linspace(70, 45, len(t))) / SR
    growl = _lowpass(_saw(phase), 500) * (0.6 + 0.4 * _tone(t, 25)) + _lowpass(_noise(len(t)), 600) * 0.4
    s["growl"] = _norm(growl * np.minimum(1.0, t / 0.1) * _decay(t, 1.2), 0.9)

    t = _t(0.9)                                                   # jump-scare sting
    sting = (_tone(t, 466) + _tone(t, 494) + 0.6 * _tone(t, 698) + 0.5 * _tone(t * (1 + t), 1100)
             + _noise(len(t)) * 0.3)
    s["sting"] = _norm(sting * _decay(t, 4), 0.85)

    t = _t(0.9)
    beat = lambda t0, amp: _tone(t - t0, 60) * _decay(np.maximum(t - t0, 0), 22) * (t >= t0) * amp
    s["heartbeat"] = _norm(beat(0.0, 1.0) + beat(0.25, 0.7), 0.9)

    t = _t(0.35)
    sweep = np.cumsum(np.linspace(150, 60, len(t))) / SR
    s["hurt"] = _norm(_lowpass(_noise(len(t)), 1200) * _decay(t, 12) + _tone(sweep, 1) * _decay(t, 8), 0.9)

    s["win"] = _norm(np.concatenate([_tone(_t(0.3), f) * _decay(_t(0.3), 5) for f in (523, 659, 784, 1046)]), 0.6)
    s["lose"] = _norm(np.concatenate([(_tone(_t(0.7), f) + 0.5 * _tone(_t(0.7), f * 1.06)) * _decay(_t(0.7), 3)
                                      for f in (220, 185, 147, 110)]), 0.7)

    # ---- seamless loops: frequencies are whole cycles per loop; noise is made periodic via FFT
    t = _t(8.0)
    drone = (_tone(t, 55) + 0.7 * _tone(t, 82.5) + 0.5 * _tone(t, 41.25)) * (0.6 + 0.4 * _tone(t, 0.25))
    s["ambient"] = _norm(drone + _lowpass(_noise(len(t)), 300) * 1.5, 0.5)

    t = _t(2.0)
    s["hum"] = _norm(_tone(t, 60) + 0.5 * _tone(t, 120) + 0.25 * _tone(t, 180) + _lowpass(_noise(len(t)), 400) * 0.2, 0.4)
    return s


# ------------------------------------------------------------------ player-facing class
class Audio:
    def __init__(self, master_volume=0.8, enabled=True):
        self.enabled = False
        self.master = master_volume
        self.sounds = {}
        self.loops = {}
        if not enabled:
            return
        try:
            import pygame
            pygame.mixer.init(frequency=SR, size=-16, channels=2, buffer=512, allowedchanges=0)
            pygame.mixer.set_num_channels(24)
            self._pygame = pygame
            for name, mono in _build_sounds().items():
                stereo = np.column_stack((mono, mono))
                data = (stereo * 32767).astype(np.int16).tobytes()
                self.sounds[name] = pygame.mixer.Sound(buffer=data)
            self.enabled = True
        except Exception as error:                      # missing pygame / no sound device
            print(f"[audio] Sound disabled ({error}). The game will run silently.")

    @staticmethod
    def _gains(volume, pan):
        """Equal-power panning: pan -1 = left, +1 = right."""
        angle = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi / 4.0
        return volume * math.cos(angle), volume * math.sin(angle)

    def play(self, name, volume=1.0, pan=0.0):
        if not self.enabled or name not in self.sounds:
            return
        channel = self.sounds[name].play()
        if channel:
            channel.set_volume(*self._gains(volume * self.master, pan))

    def _spatial(self, x, z, camera, max_dist):
        dx, dz = x - camera.position.x, z - camera.position.z
        dist = math.hypot(dx, dz)
        volume = max(0.0, 1.0 - dist / max_dist) ** 1.5
        right = camera.flat_right
        pan = (dx * right.x + dz * right.z) / dist if dist > 0.01 else 0.0
        return volume, pan

    def play_at(self, name, x, z, camera, volume=1.0, max_dist=18.0):
        vol, pan = self._spatial(x, z, camera, max_dist)
        if vol > 0.01:
            self.play(name, volume * vol, pan)

    # ---- looping sounds (ambient drone, generator hum)
    def start_loop(self, key, name, volume=0.5):
        if not self.enabled or key in self.loops:
            return
        channel = self.sounds[name].play(loops=-1)
        if channel:
            channel.set_volume(*self._gains(volume * self.master, 0.0))
            self.loops[key] = channel

    def set_loop_at(self, key, x, z, camera, volume=1.0, max_dist=14.0):
        channel = self.loops.get(key)
        if channel:
            vol, pan = self._spatial(x, z, camera, max_dist)
            channel.set_volume(*self._gains(volume * vol * self.master, pan))

    def stop_loop(self, key):
        channel = self.loops.pop(key, None)
        if channel:
            channel.fadeout(600)

    def pause_all(self):
        if self.enabled:
            self._pygame.mixer.pause()

    def resume_all(self):
        if self.enabled:
            self._pygame.mixer.unpause()
