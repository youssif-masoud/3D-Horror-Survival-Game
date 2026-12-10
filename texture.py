"""Texture loading.
OpenGL concepts: a 2D texture ARRAY (one layer per material, all in one texture object),
mipmaps (smaller pre-filtered copies, so distant walls don't shimmer), repeat wrapping
(the image tiles across the wall) and anisotropic filtering (sharp at grazing angles).

Pillow is OPTIONAL: if it or the image files are missing, the game falls back to flat colours."""
import os
import numpy as np
from OpenGL.GL import (
    glGenTextures, glBindTexture, glTexImage3D, glTexParameteri, glTexParameterf, glGenerateMipmap,
    glActiveTexture, glGetFloatv, GL_TEXTURE_2D_ARRAY, GL_RGBA8, GL_RGBA, GL_UNSIGNED_BYTE,
    GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR,
    GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE0,
)

TEXTURE_SIZE = 256
GL_TEXTURE_MAX_ANISOTROPY = 0x84FE
GL_MAX_TEXTURE_MAX_ANISOTROPY = 0x84FF


def load_layers(names, folder):
    """Read <folder>/<name>.png for each name -> uint8 array (layers, h, w, 4). Raises on any problem."""
    from PIL import Image                                      # imported here so Pillow stays optional
    layers = []
    for name in names:
        image = Image.open(os.path.join(folder, name + ".png")).convert("RGBA")
        if image.size != (TEXTURE_SIZE, TEXTURE_SIZE):
            image = image.resize((TEXTURE_SIZE, TEXTURE_SIZE))
        image = image.transpose(Image.FLIP_TOP_BOTTOM)          # image row 0 is the top; OpenGL's v=0 is the bottom
        layers.append(np.asarray(image, dtype=np.uint8))
    return np.ascontiguousarray(np.stack(layers))


class TextureArray:
    def __init__(self, layers):
        count, height, width, _ = layers.shape
        self.id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D_ARRAY, self.id)
        glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA8, width, height, count, 0, GL_RGBA, GL_UNSIGNED_BYTE, layers)
        glGenerateMipmap(GL_TEXTURE_2D_ARRAY)
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT)
        try:                                                    # anisotropic filtering, if the GPU supports it
            glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAX_ANISOTROPY,
                            min(8.0, float(glGetFloatv(GL_MAX_TEXTURE_MAX_ANISOTROPY))))
        except Exception:
            pass

    def bind(self, unit=0):
        glActiveTexture(GL_TEXTURE0 + unit)
        glBindTexture(GL_TEXTURE_2D_ARRAY, self.id)
