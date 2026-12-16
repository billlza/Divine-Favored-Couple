"""Place adult bystanders in the margins of the authored walking corridor."""

import bpy
import numpy as np
from build_wanqing_region_study import ground_height
from landscape import group, terrain_tree
from mathutils import Matrix
from pingxi_layout import RESIDENT_SITES

from . import arms, burdens, clothing, heads
from .forms import PEOPLE, Figure, palette, smooth

CAST = "Townsfolk at the eaves"


def fit_ground(person, support):
    x, y, yaw = RESIDENT_SITES[person.pattern.role]
    height = ground_height(support, x, y)
    person.root.location = (x, y, height)
    person.root.rotation_euler.z = yaw
    person.root["resident"] = person.pattern.role
    person.root["neck"] = (0, -.014, person.h - .128)
    rotate = np.array(Matrix.Rotation(yaw, 3, "Z"))[:2, :2]
    # The sole conforms to the actual mesh, including the cross-slope.
    # Carry the difference up through the gaiters, with no offset at the knee.
    for part in person.home.objects:
        if part.type != "MESH":
            continue
        points = np.empty((len(part.data.vertices), 3), dtype=np.float32)
        part.data.vertices.foreach_get("co", points.ravel())
        indices = np.flatnonzero(points[:, 2] < .264)
        if len(indices):
            local = points[indices]
            at = local[:, :2] @ rotate.T + (x, y)
            floor = np.array([ground_height(support, a, b) for a, b in at])
            points[indices, 2] += (floor - height + .00035) * smooth(.264, .068, local[:, 2])
            part.data.vertices.foreach_set("co", points.ravel())
            part.data.update()


def build(land):
    support = terrain_tree([land])
    target = group(CAST)
    paints = palette()
    for pattern in PEOPLE:
        person = Figure(pattern, target, paints)
        neck = heads.build(person)
        # Mark only the portrait and its hair, tie and hat. The carried
        # objects and all the clothing below the collar remain in world space.
        for part in person.home.objects:
            if part.type == "MESH":
                part["looks_at_road"] = True
        person.root["face_yaw"] = pattern.look
        coat = clothing.build(person, neck)
        arms.build(person, coat)
        burdens.build(person, coat)
        fit_ground(person, support)
    bpy.context.view_layer.update()
