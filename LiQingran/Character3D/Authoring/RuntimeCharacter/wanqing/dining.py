"""Compare the two independently exported parts of the supper performance.

Only the small moving meshes and world-space samples are retained across a Blender
file change. Never keep a pointer to an object in an unloaded library.
"""

from dataclasses import dataclass

import bpy
import numpy as np
from lib.paths import require
from mathutils import Matrix
from wanqing_layout import ACTOR_MARK

from .contacts import Surface, evaluated_surface


@dataclass(frozen=True)
class Lift:
    frame: int
    bite: Surface
    sticks: tuple[Surface, Surface]


def sample(stage):
    """The bite moves with both sticks. The other hand on the bowl must not ride the breathing loop."""
    mark = Matrix.Translation(ACTOR_MARK)
    support = {}
    lifts = []
    start = stage.frame_current
    try:
        for frame in range(stage.frame_start, stage.frame_end + 1):
            stage.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            bite = evaluated_surface(stage.objects["Taking bite"], graph, mark)
            sticks = tuple(evaluated_surface(stage.objects[f"HeldChopstick{i}"], graph, mark) for i in (0, 1))
            for stick in sticks:
                require(not bite.tree.overlap(stick.tree), f"Chopstick goes through the rice at {frame}")
                gap = stick.gap(bite.points)
                require(.0001 < gap < .0004, f"Rice lost its grip at {frame}: {gap}")
            lifts.append(Lift(frame, bite, sticks))
            if frame == stage.frame_start:
                for obj in stage.objects:
                    if obj.name.startswith(("Taking hand L", "Taking hanging sleeve L", "Taking turned cuff L", "Taking mended sleeve L")):
                        support[obj.name] = evaluated_surface(obj, graph, mark)
                require(len(support) == 9, "Missing fingers, sleeve, patch or wrist")
            else:
                hand = evaluated_surface(stage.objects["Taking hand L"], graph, mark)
                require(np.max(np.abs(hand.points - support["Taking hand L"].points)) < .00001,
                        f"Supporting hand drifted at {frame}")
    finally:
        stage.frame_set(start)
    return support, lifts


def verify(stage, performance):
    """Run on the reopened room with its real ceramic trim, tabletop, rice and bowl placement."""
    support, lifts = performance
    graph = bpy.context.evaluated_depsgraph_get()
    # The particle origin is an explicit zero-volume point, separate from
    # the six physical pieces. Losing any ceramic trim still fails this check.
    bowl = stage.objects["Rice bowl"]
    steam = stage.objects["RiceSteam"]
    require(steam.parent == bowl and steam.type == "EMPTY", "The steam origin is not mounted on the bowl")
    props = [part for part in bowl.children if part != steam]
    require(all(part.type == "MESH" for part in props) and sum(part.name.startswith("Cobalt slip") for part in props) == 3
            and {"Wheel thrown bowl", "Steamed grains", "Rice mound"} <= {part.name for part in props}, "Incomplete bowl assembly")
    props.extend(o for o in stage.objects if o.name.startswith(("Plank", "Lipped edge", "Recessed apron")))
    surfaces = {obj.name: evaluated_surface(obj, graph) for obj in props}
    palm = support["Taking hand L"]
    margin = surfaces["Wheel thrown bowl"].gap(palm.points)
    require(0. < margin < .00075, f"Her hand left the bowl by {margin} m")
    for name, part in support.items():
        for label, surface in surfaces.items():
            require(not part.tree.overlap(surface.tree), f"{name} cuts into {label}")
    grain = surfaces["Steamed grains"]
    travel = []
    for lift in lifts:
        for label, surface in surfaces.items():
            for mesh in (*lift.sticks, lift.bite):
                require(not mesh.tree.overlap(surface.tree), f"Supper lift intersects {label} at {lift.frame}")
        travel.append(grain.gap(lift.bite.points))
    require(0 < min(travel) and max(travel[0], travel[-1]) < .00075 and .06 < max(travel) < .09, "Lost the rice lift")
    print(f"Checked all {len(lifts)} supper frames, palm to bowl {margin * 1000:.3f} mm, "
          f"rice clearance {min(travel) * 1000:.3f}–{max(travel) * 1000:.3f} mm")
