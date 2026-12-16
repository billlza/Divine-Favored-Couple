"""Twisted thread swept over a model-space centreline, using a transported frame at bends."""

import math
from itertools import pairwise

from mathutils import Vector
from workshop import mesh


def samples(points, step):
    nodes = [Vector(point) for point in points]
    path = [nodes[0]]
    distance = [0.]
    for a, b in pairwise(nodes):
        length = (b - a).length
        if length < 1e-8:
            raise ValueError("Zero-length segment in cord")
        count = max(1, math.ceil(length / step))
        for j in range(count):
            path.append(a.lerp(b, (j + 1) / count))
            distance.append(distance[-1] + length / count)
    return path, distance


def braid(name, path, radius, finishes, parent, *, pitch=.007):
    """The caller supplies the outside radius. Three twisted plies share one smooth path."""
    path, arc = samples(path, pitch / 11)
    closed = (path[-1] - path[0]).length < 1e-6
    length = arc[-1]
    twist = math.tau * length / pitch
    if closed:
        twist = math.tau * max(1, round(length / pitch))
        path, arc = path[:-1], arc[:-1]
    plies = len(finishes)
    if plies != 3:
        raise ValueError("A three-ply cord requires three colours")
    staves = [[] for _ in finishes]
    sections = 6
    ribs = len(path)
    u = (path[1] - path[0]).orthogonal().normalized()
    bases = []
    for i in range(ribs):
        forward = (i + 1) % ribs if closed else min(ribs - 1, i + 1)
        back = i - 1 if closed else max(i - 1, 0)
        axis = (path[forward] - path[back]).normalized()
        u = (u - u.dot(axis) * axis).normalized()
        v = axis.cross(u)
        if u.length < .99 or v.length < .99:
            raise ValueError(f"Reverse bend at {i} on {name}")
        bases.append((u, v))
    if closed:
        # After parallel transport around a nonplanar loop the terminal frame has rotated.
        # Distribute that residual over the whole length, instead of twisting through the last span.
        first, second = bases[0]
        twist -= math.atan2(u.dot(second), u.dot(first))
    for p, s, (u, v) in zip(path, arc, bases, strict=True):
        for j, vertices in enumerate(staves):
            a = twist * s / length + math.tau * j / plies
            centre = p + .522 * radius * (math.cos(a) * u + math.sin(a) * v)
            for k in range(sections):
                t = math.tau * k / sections + a
                vertices.append(tuple(centre + radius * .478 * (math.cos(t) * u + math.sin(t) * v)))
    faces = []
    for i in range(1, ribs + int(closed)):
        for k in range(sections):
            a, b = i * sections + k, i * sections + (k + 1) % sections
            faces.append((a - sections, b - sections, b % (ribs * sections), a % (ribs * sections)))
    if not closed:
        faces.extend((tuple(reversed(range(sections))), tuple(range((ribs - 1) * sections, ribs * sections))))
    return [mesh(f"{name} ply {i}", vertices, faces, finish, parent, smooth=True)
            for i, (vertices, finish) in enumerate(zip(staves, finishes, strict=True))]
