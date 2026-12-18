"""Fit the interrupted wash to the crockery, then check the seat inside the door."""

import bpy
import numpy as np
from lib.paths import require
from mathutils import Euler, Matrix
from wanqing_eaves import REFUGE, REFUGE_ROTATION, WASH, WASH_ROTATION
from wanqing_mesh import assembly

from .binding import positions
from .contacts import evaluated_surface


def placement(point, rotation):
    return Matrix.Translation(point) @ Euler(rotation).to_matrix().to_4x4()


def sample(stage):
    """Carry only evaluated surfaces across the change of Blender file."""
    basin = placement(WASH, WASH_ROTATION)
    door = placement(REFUGE, REFUGE_ROTATION)
    hands = ("Rinse hand R", "Rinse hand L")
    folded = ("Storm gathered skirt", "Storm patched hem")
    original = stage.frame_current
    try:
        stage.frame_set(stage.frame_start)
        graph = bpy.context.evaluated_depsgraph_get()
        outside = {obj.name: evaluated_surface(obj, graph, basin) for obj in stage.objects
                   if obj.name.startswith(("Rinse ", *folded))}
        inside = {obj.name: evaluated_surface(obj, graph, door) for obj in stage.objects
                  if obj.name.startswith(("Storm ", "Upright ", "Qingran complexion"))}
        for frame in range(stage.frame_start + 1, stage.frame_end + 1):
            stage.frame_set(frame)
            for name in hands:
                item = stage.objects[name].evaluated_get(graph)
                coords = positions(item)
                transform = np.asarray(basin @ item.matrix_world)
                world = coords @ transform[:3, :3].T + transform[:3, 3]
                require(np.max(abs(world - outside[name].points)) < .00001, f"{name} drifted at {frame}")
        return outside, inside
    finally:
        stage.frame_set(original)


def verify(stage, samples):
    """Use the saved marks and meshes, including metal straps, rolled hems and fingernails."""
    for name, position, angles in (("WashMark", WASH, WASH_ROTATION), ("RefugeMark", REFUGE, REFUGE_ROTATION)):
        require(np.allclose(stage.objects[name].matrix_world, placement(position, angles), atol=1.e-6),
                f"Moved actor anchor {name}")
    outside, inside = samples
    tub = stage.objects["WashBasin"]
    _, wood = assembly(tub.children_recursive)
    _, rim = assembly(o for o in tub.children if o.name.startswith("Basin stave"))
    _, platter = assembly(stage.objects["Washed platter"].children_recursive)
    _, pail = assembly(stage.objects["Rain pail"].children_recursive)
    _, ground = assembly([stage.objects["Saturated trail"]])
    _, boards = assembly(o for o in stage.objects if o.name.startswith("Floor plank"))
    _, door = assembly(o for o in stage.objects if o.name.startswith(
        ("Door", "Keeper", "Oak bolt", "Bolt band", "Bronze grip", "Plank", "Lipped edge", "East jamb")))
    for parts, solids in ((outside, (wood, pail, ground)), (inside, (boards, door))):
        for name, surface in parts.items():
            require(not any(surface.tree.overlap(other) for other in solids), f"Room intersects {name}")
    for parts, support, limit in ((outside, ground, .001), (inside, boards, .0025)):
        gap = min(support.find_nearest(p)[-1] for p in parts["Storm gathered skirt"].points)
        require(0 < gap < limit, f"Unsupported skirt at {gap}")
    for hand, target in (("L", rim), ("R", platter)):
        points = outside["Rinse hand " + hand].points
        gap = min(target.find_nearest(p)[-1] for p in points)
        require(0 < gap < .00075, f"Wash hand {hand} lost contact at {gap}")
        print(f"Wash hand {hand} to {'rim' if hand == 'L' else 'platter'} {gap * 1000:.3f} mm")
