"""Register the eyes and tapered whiskers on the actual face as each animal turns its head."""

import random

from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from surface_image import chart
from workshop import ellipsoid, mesh, tube_geometry


def basis(triangle):
    a, b, c = triangle
    x = (b - a).normalized()
    z = x.cross(c - a).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


class Muzzle:
    """The five poses share the same triangles and anatomical markings."""

    def __init__(self, source):
        self.vertices = [v.co.copy() for v in source.vertices]
        self.faces = [tuple(f.vertices) for f in source.polygons]
        self.rest = BVHTree.FromPolygons(self.vertices, self.faces, all_triangles=True)

    def sample(self, posed, start, direction=(0, 1, 0)):
        point, _, index, _ = self.rest.ray_cast(start, direction)
        if point is None:
            raise ValueError("The eye or whisker misses the reference head")
        before = [self.vertices[i] for i in self.faces[index]]
        after = [posed.vertices[i].co for i in self.faces[index]]
        return barycentric_transform(point, *before, *after), before, after

    def anchor(self, posed, start, direction):
        point, before, after = self.sample(posed, start, direction)
        return point, basis(after) @ basis(before).transposed()

    def eyes(self, root, posed):
        for side in (-1, 1):
            centre = (.0578 * side, -1.3, .86)
            _, turn = self.anchor(posed, centre, (0, 1, 0))
            facing = turn @ Vector((.275 * side, -1, .01)).normalized()
            vertices, faces, uv = [], [], []
            columns, rows = 32, 16
            for j in range(rows + 1):
                v = j / rows * 2 - 1
                for i in range(columns + 1):
                    u = i / columns * 2 - 1
                    x = centre[0] + side * .0183 * u
                    z = centre[2] + .0038 * u + .0089 * v * (1.012 - u * u) ** .67
                    hit, _, _ = self.sample(posed, (x, -1.3, z))
                    bulge = .00116 + .00385 * (1 - u ** 2) * (1 - v ** 2)
                    vertices.append(hit + bulge * facing)
                    uv.append((i / columns, j / rows))
                    if i and j:
                        k = len(vertices) - 1
                        face = (k - columns - 2, k - columns - 1, k, k - 1)
                        faces.append(face if side > 0 else face[::-1])
            chart(mesh("Wolf limbus", vertices, faces, "Garnet iris", root, smooth=True), uv)
            spot = vertices[(rows // 2 + 2) * (columns + 1) + columns // 2 - side * 2 - 1]
            ellipsoid("Glint", spot + facing * .00054, (.00172, .00114, .00158), "Sky glint", root, 14, 6)

    def whiskers(self, root, posed, seed):
        rng = random.Random(seed)
        vertices, faces = [], []
        for side in (-1, 1):
            for row in range(3):
                for column in range(5):
                    y = -.738 + .0081 * column + rng.uniform(-.0028, .0028)
                    z = .749 + .0084 * row + rng.uniform(-.0024, .0024)
                    foot, turn = self.anchor(posed, (side * .13, y, z), (-side, 0, 0))
                    reach = rng.uniform(.046, .085) * (1.14 - .07 * row)
                    lift = .042 + .153 * row + rng.uniform(-.081, .086)
                    sweep = rng.uniform(-.32, -.09) + .087 * column
                    path, radii = [], []
                    for k in range(8):
                        t = k / 7
                        bend = (lift - .35 * t) * t
                        step = Vector((side * (t - .002), sweep * t + .24 * t * t, bend))
                        path.append(foot + (turn @ step) * reach)
                        radii.append(.000268 * (1 - .91 * t))
                    points, polygons = tube_geometry(path, radii, 4, guide=(0, 0, 1))
                    faces.extend(tuple(i + len(vertices) for i in face) for face in polygons)
                    vertices.extend(points)
        mesh("Muzzle whiskers", vertices, faces, "Wet whiskers", root, smooth=True)
