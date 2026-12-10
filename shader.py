"""Shader loading.
OpenGL concept: compile vertex + fragment shaders, link them into a program, set uniforms."""
import glm
import numpy as np
from OpenGL.GL import (
    glCreateShader, glShaderSource, glCompileShader, glGetShaderiv, glGetShaderInfoLog,
    glCreateProgram, glAttachShader, glLinkProgram, glGetProgramiv, glGetProgramInfoLog,
    glDeleteShader, glUseProgram, glGetUniformLocation, glUniformMatrix4fv, glUniform1f,
    glUniform2f, glUniform3f, glUniform1i, glUniform1fv, glUniform3fv, GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_COMPILE_STATUS, GL_LINK_STATUS,
    GL_FALSE,
)


def _compile(path, shader_type):
    with open(path, "r", encoding="utf-8") as f:
        source = f.read()
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        raise RuntimeError(f"Shader error in {path}:\n{glGetShaderInfoLog(shader).decode()}")
    return shader


class Shader:
    def __init__(self, vertex_path, fragment_path):
        vs = _compile(vertex_path, GL_VERTEX_SHADER)
        fs = _compile(fragment_path, GL_FRAGMENT_SHADER)
        self.program = glCreateProgram()
        glAttachShader(self.program, vs)
        glAttachShader(self.program, fs)
        glLinkProgram(self.program)
        if not glGetProgramiv(self.program, GL_LINK_STATUS):
            raise RuntimeError(f"Shader link error:\n{glGetProgramInfoLog(self.program).decode()}")
        glDeleteShader(vs)
        glDeleteShader(fs)
        self._locations = {}

    def use(self):
        glUseProgram(self.program)

    def _loc(self, name):
        if name not in self._locations:
            self._locations[name] = glGetUniformLocation(self.program, name)
        return self._locations[name]

    def set_float(self, name, value):
        glUniform1f(self._loc(name), value)

    def set_int(self, name, value):
        glUniform1i(self._loc(name), value)

    def set_float_array(self, name, values):
        glUniform1fv(self._loc(name + "[0]"), len(values), np.asarray(values, dtype=np.float32))

    def set_vec3_array(self, name, values):
        glUniform3fv(self._loc(name + "[0]"), len(values), np.asarray(values, dtype=np.float32).reshape(-1, 3))

    def set_vec2(self, name, v):
        glUniform2f(self._loc(name), v[0], v[1])

    def set_vec3(self, name, v):
        glUniform3f(self._loc(name), v[0], v[1], v[2])

    def set_mat4(self, name, m):
        glUniformMatrix4fv(self._loc(name), 1, GL_FALSE, glm.value_ptr(m))
