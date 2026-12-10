"""GLFW window + input.
OpenGL concept: creating an OpenGL 3.3 Core context and receiving keyboard/mouse events."""
import glfw
from OpenGL.GL import glViewport


class Window:
    def __init__(self, width, height, title, vsync=True):
        if not glfw.init():
            raise RuntimeError("Could not initialise GLFW")
        glfw.window_hint(glfw.SAMPLES, 4)                    # 4x anti-aliasing (smooth edges)
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, True)  # needed on macOS
        self.handle = glfw.create_window(width, height, title, None, None)
        if not self.handle:
            glfw.terminate()
            raise RuntimeError("Could not create window (is OpenGL 3.3 supported?)")
        glfw.make_context_current(self.handle)
        glfw.swap_interval(1 if vsync else 0)

        # Capture the mouse for first-person look
        glfw.set_input_mode(self.handle, glfw.CURSOR, glfw.CURSOR_DISABLED)

        self.width, self.height = glfw.get_framebuffer_size(self.handle)
        self._pressed = set()        # keys pressed this frame (one-shot events)
        self._mouse_dx = 0.0
        self._mouse_dy = 0.0
        self._last_mouse = None
        self._last_time = glfw.get_time()

        glfw.set_key_callback(self.handle, self._on_key)
        glfw.set_cursor_pos_callback(self.handle, self._on_mouse)
        glfw.set_framebuffer_size_callback(self.handle, self._on_resize)

    # ---- callbacks
    def _on_key(self, win, key, scancode, action, mods):
        if action == glfw.PRESS:
            self._pressed.add(key)

    def _on_mouse(self, win, x, y):
        if self._last_mouse is not None:
            self._mouse_dx += x - self._last_mouse[0]
            self._mouse_dy += y - self._last_mouse[1]
        self._last_mouse = (x, y)

    def _on_resize(self, win, w, h):
        self.width, self.height = max(w, 1), max(h, 1)
        glViewport(0, 0, self.width, self.height)

    # ---- per-frame API
    def begin_frame(self):
        """Poll events and return delta time in seconds."""
        self._pressed.clear()
        self._mouse_dx = self._mouse_dy = 0.0
        glfw.poll_events()
        now = glfw.get_time()
        dt = min(now - self._last_time, 0.1)   # clamp so a hiccup doesn't teleport us
        self._last_time = now
        return dt

    def end_frame(self):
        glfw.swap_buffers(self.handle)

    def set_title(self, title):
        glfw.set_window_title(self.handle, title)

    def should_close(self):
        return glfw.window_should_close(self.handle)

    def close(self):
        glfw.set_window_should_close(self.handle, True)

    def key_down(self, key):
        return glfw.get_key(self.handle, key) == glfw.PRESS

    def key_pressed(self, key):
        return key in self._pressed

    def mouse_delta(self):
        return self._mouse_dx, self._mouse_dy

    @property
    def aspect(self):
        return self.width / self.height

    def destroy(self):
        glfw.terminate()
