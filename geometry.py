"""Tiny helpers that append quads and boxes to a flat vertex list.
Vertex format (matches engine/mesh.py): position(3) normal(3) color(3) material(1).
`material` picks a texture layer in the shader: 0 = none (flat colour + procedural lines)."""

MAT_NONE, MAT_WALL, MAT_FLOOR, MAT_CEILING, MAT_METAL, MAT_WOOD = 0, 1, 2, 3, 4, 5
TEXTURE_FILES = ["wall", "floor", "ceiling", "metal", "wood"]    # layer = material id - 1


def add_quad(verts, p0, p1, p2, p3, normal, color, material=MAT_NONE):
    for p in (p0, p1, p2, p0, p2, p3):      # two triangles per quad
        verts.extend(p)
        verts.extend(normal)
        verts.extend(color)
        verts.append(material)


def add_box(verts, mn, mx, color, material=MAT_NONE):
    """Axis-aligned box from corner mn=(x,y,z) to corner mx=(x,y,z)."""
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    add_quad(verts, (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), (0, 1, 0), color, material)    # top
    add_quad(verts, (x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (0, -1, 0), color, material)   # bottom
    add_quad(verts, (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (0, 0, -1), color, material)   # north
    add_quad(verts, (x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (0, 0, 1), color, material)    # south
    add_quad(verts, (x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (-1, 0, 0), color, material)   # west
    add_quad(verts, (x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (1, 0, 0), color, material)    # east
