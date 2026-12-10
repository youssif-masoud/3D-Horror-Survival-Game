"""2D user interface: rectangles and text, drawn with their own tiny shader.
OpenGL concepts: orthographic (pixel) coordinates, alpha blending, a dynamic VBO that is
re-filled every frame, and drawing with the depth test switched off.

Text uses a built-in 5x7 pixel font (no font files, no libraries). Every lit pixel becomes
a rectangle; runs of pixels are merged to keep the vertex count small."""
import ctypes
from functools import lru_cache
import numpy as np
from OpenGL.GL import (
    glGenVertexArrays, glBindVertexArray, glGenBuffers, glBindBuffer, glBufferData,
    glEnableVertexAttribArray, glVertexAttribPointer, glDrawArrays, glEnable, glDisable,
    glBlendFunc, GL_ARRAY_BUFFER, GL_STREAM_DRAW, GL_FLOAT, GL_FALSE, GL_TRIANGLES, GL_BLEND,
    GL_DEPTH_TEST, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA,
)
from engine.shader import Shader

GLYPH_W, GLYPH_H, ADVANCE = 5, 7, 6      # 5 px wide, 7 px tall, 1 px gap

_FONT = """
=A
.###.
#...#
#...#
#####
#...#
#...#
#...#
=B
####.
#...#
#...#
####.
#...#
#...#
####.
=C
.###.
#...#
#....
#....
#....
#...#
.###.
=D
####.
#...#
#...#
#...#
#...#
#...#
####.
=E
#####
#....
#....
####.
#....
#....
#####
=F
#####
#....
#....
####.
#....
#....
#....
=G
.###.
#...#
#....
#.###
#...#
#...#
.###.
=H
#...#
#...#
#...#
#####
#...#
#...#
#...#
=I
.###.
..#..
..#..
..#..
..#..
..#..
.###.
=J
..###
...#.
...#.
...#.
...#.
#..#.
.##..
=K
#...#
#..#.
#.#..
##...
#.#..
#..#.
#...#
=L
#....
#....
#....
#....
#....
#....
#####
=M
#...#
##.##
#.#.#
#.#.#
#...#
#...#
#...#
=N
#...#
##..#
#.#.#
#..##
#...#
#...#
#...#
=O
.###.
#...#
#...#
#...#
#...#
#...#
.###.
=P
####.
#...#
#...#
####.
#....
#....
#....
=Q
.###.
#...#
#...#
#...#
#.#.#
#..#.
.##.#
=R
####.
#...#
#...#
####.
#.#..
#..#.
#...#
=S
.####
#....
#....
.###.
....#
....#
####.
=T
#####
..#..
..#..
..#..
..#..
..#..
..#..
=U
#...#
#...#
#...#
#...#
#...#
#...#
.###.
=V
#...#
#...#
#...#
#...#
#...#
.#.#.
..#..
=W
#...#
#...#
#...#
#.#.#
#.#.#
##.##
#...#
=X
#...#
#...#
.#.#.
..#..
.#.#.
#...#
#...#
=Y
#...#
#...#
.#.#.
..#..
..#..
..#..
..#..
=Z
#####
....#
...#.
..#..
.#...
#....
#####
=0
.###.
#...#
#..##
#.#.#
##..#
#...#
.###.
=1
..#..
.##..
..#..
..#..
..#..
..#..
.###.
=2
.###.
#...#
....#
...#.
..#..
.#...
#####
=3
#####
...#.
..#..
...#.
....#
#...#
.###.
=4
...#.
..##.
.#.#.
#..#.
#####
...#.
...#.
=5
#####
#....
####.
....#
....#
#...#
.###.
=6
..##.
.#...
#....
####.
#...#
#...#
.###.
=7
#####
....#
...#.
..#..
.#...
.#...
.#...
=8
.###.
#...#
#...#
.###.
#...#
#...#
.###.
=9
.###.
#...#
#...#
.####
....#
...#.
.##..
=.
.....
.....
.....
.....
.....
.##..
.##..
=,
.....
.....
.....
.....
.##..
..#..
.#...
=:
.....
.##..
.##..
.....
.##..
.##..
.....
=!
..#..
..#..
..#..
..#..
..#..
.....
..#..
=?
.###.
#...#
....#
...#.
..#..
.....
..#..
=-
.....
.....
.....
#####
.....
.....
.....
=/
....#
....#
...#.
..#..
.#...
#....
#....
=%
##..#
##..#
...#.
..#..
.#...
#..##
#..##
=(
...#.
..#..
.#...
.#...
.#...
..#..
...#.
=)
.#...
..#..
...#.
...#.
...#.
..#..
.#...
=[
.###.
.#...
.#...
.#...
.#...
.#...
.###.
=]
.###.
...#.
...#.
...#.
...#.
...#.
.###.
='
..#..
..#..
.#...
.....
.....
.....
.....
=+
.....
..#..
..#..
#####
..#..
..#..
.....
=>
#....
.#...
..#..
...#.
..#..
.#...
#....
=<
....#
...#.
..#.. 
.#...
..#..
...#.
....#
"""


def _parse_font(blob):
    glyphs, lines, i = {}, blob.split("\n"), 0
    while i < len(lines):
        if lines[i].startswith("="):
            rows = [r.strip() for r in lines[i + 1:i + 1 + GLYPH_H]]
            assert len(rows) == GLYPH_H and all(len(r) == GLYPH_W for r in rows), lines[i]
            glyphs[lines[i][1:]] = rows
            i += 1 + GLYPH_H
        else:
            i += 1
    glyphs[" "] = ["." * GLYPH_W] * GLYPH_H
    return glyphs


GLYPHS = _parse_font(_FONT)


@lru_cache(maxsize=512)
def text_rects(text):
    """Rectangles (x, y, w, h) in font-pixel units that draw `text`. Cached, so repeated text is free."""
    rects = []
    for index, ch in enumerate(text.upper()):
        rows = GLYPHS.get(ch, GLYPHS["?"])
        for y, row in enumerate(rows):
            x = 0
            while x < GLYPH_W:
                if row[x] == "#":
                    start = x
                    while x < GLYPH_W and row[x] == "#":
                        x += 1
                    rects.append((index * ADVANCE + start, y, x - start, 1))   # merge a run of pixels
                else:
                    x += 1
    return np.array(rects, dtype=np.float32).reshape(-1, 4)


def text_width(text, scale):
    return max(0.0, (len(text) * ADVANCE - 1) * scale)


def rects_to_vertices(rects, color):
    """(n,4) array of x,y,w,h -> (6n, 6) float32 array of x,y,r,g,b,a (two triangles each)."""
    if len(rects) == 0:
        return np.zeros((0, 6), dtype=np.float32)
    x0, y0 = rects[:, 0], rects[:, 1]
    x1, y1 = x0 + rects[:, 2], y0 + rects[:, 3]
    xy = np.stack([x0, y0, x1, y0, x1, y1, x0, y0, x1, y1, x0, y1], axis=1).reshape(-1, 2)
    return np.hstack([xy, np.tile(np.asarray(color, dtype=np.float32), (len(xy), 1))]).astype(np.float32)


class UI:
    def __init__(self, vertex_path, fragment_path):
        self.shader = Shader(vertex_path, fragment_path)
        self.vao = glGenVertexArrays(1)
        self.vbo = glGenBuffers(1)
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        stride = 6 * 4
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 4, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))
        glBindVertexArray(0)
        self.width = self.height = 1
        self._chunks = []
        self.vertex_count = 0                 # last frame's size, handy for the FPS/debug display

    # ---- frame API
    def begin(self, width, height):
        self.width, self.height = width, height
        self._chunks = []

    text_width = staticmethod(text_width)

    def rect(self, x, y, w, h, color):
        self._chunks.append(rects_to_vertices(np.array([[x, y, w, h]], dtype=np.float32), color))

    def text(self, text, x, y, scale, color, align="left", shadow=True):
        width = text_width(text, scale)
        if align == "center":
            x -= width / 2
        elif align == "right":
            x -= width
        rects = text_rects(text) * scale
        if shadow:                                          # dark offset copy keeps text readable
            self._chunks.append(rects_to_vertices(rects + np.array([x + scale, y + scale, 0, 0], dtype=np.float32),
                                                  (0, 0, 0, color[3] * 0.8)))
        self._chunks.append(rects_to_vertices(rects + np.array([x, y, 0, 0], dtype=np.float32), color))

    def end(self):
        data = np.concatenate(self._chunks) if self._chunks else np.zeros((0, 6), dtype=np.float32)
        self.vertex_count = len(data)
        if not len(data):
            return
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)                                  # alpha blending for transparent overlays
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        self.shader.use()
        self.shader.set_vec2("uScreen", (self.width, self.height))
        glBindVertexArray(self.vao)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STREAM_DRAW)   # re-upload every frame
        glDrawArrays(GL_TRIANGLES, 0, len(data))
        glBindVertexArray(0)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
