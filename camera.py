"""First-person camera.
OpenGL concept: view matrix (lookAt) and projection matrix (perspective)."""
import math
import glm


class Camera:
    def __init__(self, position, yaw=-90.0, pitch=0.0, fov=70.0, near=0.05, far=100.0):
        self.position = glm.vec3(position)
        self.yaw = math.radians(yaw)      # rotation around Y (left/right)
        self.pitch = math.radians(pitch)  # rotation around X (up/down)
        self.fov, self.near, self.far = fov, near, far

    def rotate(self, dx, dy, sensitivity):
        self.yaw += dx * sensitivity
        self.pitch -= dy * sensitivity
        limit = math.radians(89.0)
        self.pitch = max(-limit, min(limit, self.pitch))

    @property
    def front(self):
        """Unit vector the camera looks along."""
        return glm.normalize(glm.vec3(
            math.cos(self.yaw) * math.cos(self.pitch),
            math.sin(self.pitch),
            math.sin(self.yaw) * math.cos(self.pitch)))

    @property
    def flat_front(self):
        """Forward direction on the floor plane (used for walking)."""
        return glm.vec3(math.cos(self.yaw), 0.0, math.sin(self.yaw))

    @property
    def flat_right(self):
        return glm.vec3(-math.sin(self.yaw), 0.0, math.cos(self.yaw))

    def view_matrix(self, offset=None):
        """offset: small vector added to the eye position (camera shake)."""
        eye = self.position + offset if offset is not None else self.position
        return glm.lookAt(eye, eye + self.front, glm.vec3(0, 1, 0))

    def projection_matrix(self, aspect):
        return glm.perspective(glm.radians(self.fov), aspect, self.near, self.far)
