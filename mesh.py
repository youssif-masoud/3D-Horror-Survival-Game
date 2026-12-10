"""Mesh wrapper.
OpenGL concept: VAO (remembers the vertex layout) + VBO (holds vertex data on the GPU).
Vertex layout: position(3) normal(3) color(3) material(1) = 10 floats per vertex."""
import ctypes
import numpy as np
from OpenGL.GL import (
    glGenVertexArrays, glBindVertexArray, glGenBuffers, glBindBuffer, glBufferData,
    glEnableVertexAttribArray, glVertexAttribPointer, glDrawArrays, glDeleteBuffers,
    glDeleteVertexArrays, GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE, GL_TRIANGLES,
)

FLOATS_PER_VERTEX = 10


class Mesh:
    def __init__(self, vertices):
        data = np.ascontiguousarray(vertices, dtype=np.float32)
        self.vertex_count = len(data) // FLOATS_PER_VERTEX
        stride = FLOATS_PER_VERTEX * 4  # bytes

        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STATIC_DRAW)

        for location, (size, offset) in enumerate(((3, 0), (3, 3), (3, 6), (1, 9))):   # pos, normal, color, material
            glEnableVertexAttribArray(location)
            glVertexAttribPointer(location, size, GL_FLOAT, GL_FALSE, stride,
                                  ctypes.c_void_p(offset * 4))
        glBindVertexArray(0)

    def draw(self):
        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES, 0, self.vertex_count)
        glBindVertexArray(0)

    def delete(self):
        glDeleteBuffers(1, [self.vbo])
        glDeleteVertexArrays(1, [self.vao])
