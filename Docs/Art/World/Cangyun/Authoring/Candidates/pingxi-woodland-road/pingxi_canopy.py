"""Folded elm leaves and tapered wood on the two trees above the landing."""

import math
import random

import bpy
import numpy as np
from build_valley import prism
from landscape import mesh_object
from mathutils import Vector
from pingxi_foliage import Leaves


def blade(leaves, foot, direction, rng):
    """Each leaf turns around its own midrib and tapers to a narrow, drooping tip."""
    length = rng.uniform(.092, .178)
    breadth = length * rng.uniform(.228, .307)
    roll = rng.uniform(-.76, .66)
    normal = direction.cross(Vector((0, 0, 1))).normalized()
    lift = normal.cross(direction)
    sections = []
    for t, width in ((0., .023), (.143, .556), (.362, 1.), (.611, .847), (.835, .411), (1., .012)):
        angle = roll * (.61 + .67 * t)
        across = normal * math.cos(angle) + lift * math.sin(angle)
        edge = width * breadth
        axis = foot + length * (direction * t + lift * (.12 * math.sin(t * math.pi) - .14 * t**3))
        sections.append((t, axis, across * edge, across.cross(direction) * (-.34 * edge)))
    leaves.blade(rng.randrange(8, 12), sections)


def spray(index, materials):
    """Both meshes live in one editable collection and share an origin at the cut twig."""
    name = f"Elm spray {index + 1}"
    collection = bpy.data.collections.new(name)
    rng = random.Random(3773 + index)
    vertices, faces, shades = [], [], []
    leaves = Leaves()
    rise = rng.uniform(.094, .252)
    stem = [Vector((.805 * t, .053 * math.sin(4 * t), rise * t - .176 * t**2)) for t in np.linspace(0, 1, 10)]
    prism(vertices, faces, shades, stem, np.linspace(.0071, .00138, len(stem)).tolist(), 6, 0)
    for i, base in enumerate(stem[1:-1]):
        for sign in (-1, 1):
            length = rng.uniform(.213, .369) * (1 - .38 * (i / 7)**2)
            tilt = rng.uniform(-.26, .19)
            reach = Vector((rng.uniform(.14, .224), sign * length, tilt * length))
            start = base.lerp(stem[i + 2], .19 if sign > 0 else .34)
            tip = start + reach
            mid = start.lerp(tip, .56) + Vector((0, 0, .037))
            prism(vertices, faces, shades, (start, mid, tip), (.00265, .00186, .00084), 4, 0)
            for j, foot in enumerate((start.lerp(mid, .59), mid.lerp(tip, .34), tip)):
                yaw = math.atan2(reach.y, reach.x) + sign * (-.95, .89, -.24)[j]
                along = Vector((math.cos(yaw), math.sin(yaw), rng.uniform(-.62, .64))).normalized()
                blade(leaves, foot, along, rng)
    wood = mesh_object(name + " wood", vertices, faces, collection, materials["bark"], "elm_twigs")
    wood.data.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    leaves.emit(name + " blades", collection, materials["herbs"], "elm_leaves")
    return collection


def place(collection, library, sites, rng):
    for index, (tip, tangent, large) in enumerate(sites):
        route = bpy.data.objects.new("Elm twig at the landing", None)
        route.instance_type = "COLLECTION"
        route.instance_collection = library[index % len(library)]
        route.empty_display_size = .057
        route["asset_role"] = "elm_spray"
        route.location = tip
        roll = rng.uniform(-.49, .49)
        rise = rng.uniform(-.46, -.08) if tip.z < 2.52 else rng.uniform(-.65, .51)
        yaw = math.atan2(tangent.y, tangent.x) + rng.uniform(-.56, .56)
        route.rotation_euler = (roll, rise, yaw)
        scale = rng.uniform(1.09, 1.36) if large else rng.uniform(.73, 1.17)
        route.scale = (scale,) * 3
        collection.objects.link(route)
