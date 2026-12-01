"""Silk pendants, wooden screens, pottery and the riverside stall."""

import math
import random

import bpy
from mathutils import Vector
import numpy as np

from architecture import beam, box
from landscape import grid, mesh_object


def cord(name, points, radius, collection, material):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius
    data.bevel_resolution = 3
    data.use_fill_caps = True
    spline = data.splines.new("POLY")
    spline.points.add(len(points) - 1)
    spline.points.foreach_set("co", [coordinate for point in points for coordinate in (*point, 1)])
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    data.materials.append(material)
    return obj


def turned(name, center, profile, collection, material, sides=36):
    x, y, z = center
    angles = np.linspace(0, math.tau, sides, endpoint=False)
    vertices = [(x + r * math.cos(a), y + r * math.sin(a), z + h) for h, r in profile for a in angles]
    faces = [(j + i, j + (i + 1) % sides, j + (i + 1) % sides + sides, j + i + sides)
             for j in range(0, len(vertices) - sides, sides) for i in range(sides)]
    faces.extend((tuple(reversed(range(sides))), tuple(range(len(vertices) - sides, len(vertices)))))
    obj = mesh_object(name, vertices, faces, collection, material, "turned_detail")
    for face in obj.data.polygons[:-2]:
        face.use_smooth = True
    return obj


def pendant(name, center, size, collection, m, *, energy=39):
    x, y, z = center
    profile = []
    for t in np.linspace(0, 1, 81):
        radius = .39 + .61 * (math.sin(math.pi * t) ** .55)
        rib = 1 + .026 * math.cos(t * math.tau * 16)
        profile.append(((t - .5) * 1.51 * size, .5 * size * radius * rib))
    shell = turned(f"{name} ribbed silk", center, profile, collection, m["silk"])
    shell["asset_role"] = "festival_lantern"
    shell.visible_shadow = False
    for sign in (-1, 1):
        height = sign * .745 * size
        turned(f"{name} cap", (x, y, z + height), ((-.044 * size, .223 * size), (.054 * size, .223 * size)),
               collection, m["metal"], sides=20)
    beam(f"{name} hanger", (x, y, z + .80 * size), (x, y, z + 1.20 * size), .015 * size, collection, m["rope"])
    cord(f"{name} tassel", [(x, y, z - .80 * size), (x + .032 * size, y, z - 1.08 * size),
                            (x + .068 * size, y + .024 * size, z - 1.35 * size)], .033 * size, collection, m["rope"])
    data = bpy.data.lights.new(f"{name} flame", "POINT")
    data.energy = energy * size
    data.color = (1, .42, .145)
    data.shadow_soft_size = .21 * size
    lamp = bpy.data.objects.new(data.name, data)
    collection.objects.link(lamp)
    lamp.location = (x, y - .07 * size, z - .05 * size)


def screen(name, center, dimensions, collection, m, *, columns=6, facing=-1):
    x, y, z = center
    width, height = dimensions
    box(f"{name} glowing rice paper", (x, y - facing * .032, z), (width, .039, height), collection, m["paper"], .004)
    for u in np.linspace(-.49, .49, columns + 1):
        thickness = .073 if abs(u) > .47 else .030
        box(f"{name} vertical lattice", (x + u * width, y, z), (thickness, .067, height + .069),
            collection, m["wood"], .003)
    for v in (-.50, -.34, -.17, 0, .17, .34, .50):
        box(f"{name} horizontal lattice", (x, y + facing * .014, z + v * height),
            (width + .062, .071, .069 if abs(v) > .49 else .026), collection, m["oldwood"], .004)


def jar(center, scale, collection, material, name="Turned pottery jar"):
    profile = ((0, .39), (.055, .47), (.20, .62), (.56, .68), (.87, .52), (.99, .35),
               (1.06, .34), (1.09, .44), (1.15, .43), (1.15, .32), (1.05, .28), (.84, .37), (.20, .30))
    return turned(name, center, [(h * scale, r * scale) for h, r in profile], collection, material)


def basket(center, scale, collection, m):
    x, y, z = center
    turned("Open woven wicker basket", center,
           [(h * scale, r * scale) for h, r in ((0, .40), (.07, .43), (.67, .56), (.705, .56),
                                                 (.705, .51), (.62, .49), (.10, .35))], collection, m["cane"])
    a = np.linspace(0, math.tau, 71)
    for t in np.linspace(.08, .70, 13):
        r = scale * (.426 + .204 * t)
        points = [(x + r * math.cos(b), y + r * math.sin(b), z + scale * (t + .007 * math.sin(17 * b))) for b in a]
        cord("Raised basket weave", points, .011 * scale, collection, m["cane"])


def mooring_line(name, start, end, sag, collection, material):
    a, b = Vector(start), Vector(end)
    points = [a.lerp(b, t) - Vector((0, 0, 4 * sag * t * (1 - t))) for t in np.linspace(0, 1, 36)]
    return cord(name, points, .031, collection, material)


def market_stall(collection, m):
    rng = random.Random(6651)
    for x in (-1.30, 1.30):
        for y in (-.55, .55):
            box("Stall table leg", (x, y, .48), (.097, .098, 1.01), collection, m["wood"], .014)
        beam("Reed awning upright", (x * 1.04, -.84, .025), (x * 1.04, -.84, 2.39),
             .056, collection, m["wood"])
        beam("Reed awning back upright", (x * 1.04, .62, .024), (x * 1.04, .62, 2.76),
             .056, collection, m["wood"])
        beam("Awning diagonal brace", (x * 1.04, -.84, 1.89), (x * 1.04, -.10, 2.55),
             .032, collection, m["wood"])
    for y in np.linspace(-.57, .57, 5):
        box("Table board", (0, y, 1.02), (2.93, .261, .095), collection, m["oldwood"], .018)
    u, v = np.meshgrid(np.linspace(-1.69, 1.69, 55), np.linspace(-1.04, .79, 30))
    z = 2.45 + .227 * (v + .75) - .095 * (1 - (u / 1.70) ** 2)
    grid("Catenary reed shade", u, v, z, collection, m["cane"], "stall_awning")
    for x in np.linspace(-1.68, 1.68, 90):
        sag = -.095 * (1 - (x / 1.70) ** 2)
        beam("Individually tied canopy reed", (x, rng.uniform(-1.12, -1.02), 2.40 + sag),
             (x, .80, 2.80 + sag), rng.uniform(.009, .020), collection, m["cane"], vertices=6)
    for y, z in ((-.84, 2.39), (.66, 2.74)):
        beam("Canopy cross-rail", (-1.57, y, z), (1.57, y, z), .041, collection, m["wood"])
    for x, y, z, size in ((-.75, -.16, 1.068, .57), (.17, .21, 1.067, .48),
                          (.95, -.18, .027, .71), (-.19, -.45, .028, .61)):
        basket((x, y, z), size, collection, m)
    jar((-1.76, -.10, .01), .67, collection, m["clay"])
    turned("Tied indigo bundle", (.87, .02, 1.06), ((0, .24), (.084, .30), (.16, .23),
                                                  (.23, .09), (.264, .063)), collection, m["cloth"])
