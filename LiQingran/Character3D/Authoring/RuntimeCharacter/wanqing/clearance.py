"""Validate the posed geometry against the stage in metres. Always evaluate the animation first."""

from collections import Counter

import bpy
import numpy as np
from lib.paths import require
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree
from wanqing_layout import (
    ACTOR_MARK,
    BED_CLEARANCE,
    BED_HIDE,
    BED_PIVOT,
    BED_ROTATION,
    FLOOR,
    INCLINE,
    SEAT,
    TABLE_LEVEL,
)

from . import contacts, expression, rain_folds, ravel
from .binding import positions
from .geometry import unit

BED_PARTS = ("Bed ", "Qingran complexion", "Tailored shirt", "Tailored robe", "Living Eye", "Swept forelocks")
TABLE_PARTS = ("Supper ", "Taking ", "Await ", "HeldChopstick")


def check_bed(stage, graph, frame):
    """Measure her physical extent, including loose hair and the hand supporting the turning head."""
    rotation = np.array(Euler(BED_ROTATION).to_matrix())
    low, high = np.inf, -np.inf
    for obj in stage.objects:
        if obj.type != "MESH" or not obj.name.startswith(BED_PARTS):
            continue
        points = positions(obj.evaluated_get(graph))
        z = (points - BED_PIVOT) @ rotation[2] + BED_HIDE[2]
        require(np.min(z) >= FLOOR and np.max(z) < BED_CLEARANCE,
                f"{obj.name} through floor or bed at frame {frame}, heights {z.min():.6f} to {z.max():.6f}")
        low = min(low, z.min())
        high = max(high, z.max())
    require(low < FLOOR + .005 and high > .46, "No folded figure resting on the planks")
    head = BVHTree.FromObject(stage.objects["Qingran complexion"], graph)
    wet = BVHTree.FromObject(stage.objects["Bed Damp wisps"], graph)
    for part in (o for o in stage.objects if o.name.startswith("Bed hand R")):
        surface = BVHTree.FromObject(part, graph)
        require(not head.overlap(surface), f"{part.name} crosses the cheek at frame {frame}")
        require(not wet.overlap(surface), f"Wet locks pass through {part.name} at frame {frame}")
    hand = stage.objects["Bed hand R"].evaluated_get(graph)
    margin = min(head.find_nearest(v.co)[3] for v in hand.data.vertices)
    require(.0 < margin < .0006, f"Hand no longer supports the cheek at frame {frame}: {margin:.6f} m")
    return low, high, margin


def rolled_wrist(stage, graph):
    """An open end just inside the cuff shows through the low side of the lining in close-up."""
    from .shelter_sleeve import COLUMNS

    arm = stage.objects["Storm hand R"].evaluated_get(graph)
    counts = Counter(edge for face in arm.data.polygons for edge in face.edge_keys)
    rim = sorted({i for edge, n in counts.items() if n == 1 for i in edge})
    require(rim, "Missing wrist boundary")
    fold = positions(stage.objects["Storm turned cuff R"].evaluated_get(graph)).reshape(-1, COLUMNS, 3)
    mouth = fold[-1].mean(axis=0)
    axis = unit(fold[0].mean(axis=0) - mouth)
    depth = (positions(arm)[rim] - mouth) @ axis
    require(depth.min() > .030, f"Exposed end of forearm, minimum cover {1000 * depth.min():.2f} mm")


def opening_view(obj, graph, cloth, skin):
    """Trace between both banks of the tear across the seated and lying camera angles."""
    grid = positions(obj.evaluated_get(graph))[:-1].reshape(-1, rain_folds.SKIRT_COLUMNS, 3)
    t, v = np.mgrid[0:8 * (ravel.RIGHT - ravel.LEFT), 0:12]
    col = ravel.LEFT + t.ravel() // 8
    u, v = (t.reshape(-1, 1) % 8 + .5) / 8, (v.reshape(-1, 1) + .5) / 12
    a, b = grid[ravel.ROW:ravel.ROW + 2]
    samples = (1 - v) * ((1 - u) * a[col] + u * a[col + 1]) + v * ((1 - u) * b[col] + u * b[col + 1])
    # Aim through the fold. Count only unobstructed rays within the thickness
    # of the cut, excluding the far side of the skirt and the opposite leg.
    for tilt in (-.12, .4):
        for yaw in (-.26, 0., .26):
            ray = Vector((yaw, 1., -tilt)).normalized()
            seen = 0
            for point in samples:
                origin = Vector(point) - .022 * ray
                if cloth.ray_cast(origin, ray, .028)[0] is not None:
                    continue
                require(skin.ray_cast(origin, ray, .048)[0] is not None, f"Open silhouette behind {obj.name}, {tilt}, {yaw}")
                seen += 1
            require(seen > .75 * len(samples), f"Obscured opening on {obj.name}")


def check_folded(stage, graph, frame):
    """Fingers may follow the cloth as it moves but may neither cut the folds nor hang in the air."""
    # The actor leans around the seat on the wet mat. Transform the hem
    # and all of its stitches about that same pivot before testing contact.
    up = np.array(Euler((INCLINE, 0., 0.)).to_matrix())[2]
    for part in ("Storm gathered skirt", "Storm patched hem"):
        mesh = stage.objects[part].evaluated_get(graph)
        height = (positions(mesh) - (0., 0., SEAT)) @ up
        require(0. <= height.min() < .01, f"{part} escapes the mat at {frame}: {height.min():.6f} m")
    for label, sides in (("Storm", "RL"), ("Bed", "L")):
        cloth = stage.objects[label + " gathered skirt"]
        skirt = BVHTree.FromObject(cloth, graph)
        if frame == stage.frame_start:
            knee = BVHTree.FromObject(stage.objects[label + " knee"], graph)
            opening_view(cloth, graph, skirt, knee)
        for side in sides:
            name = f"{label} hand {side}"
            gaps = []
            for part in (o for o in stage.objects if o.name.startswith(name)):
                require(not skirt.overlap(BVHTree.FromObject(part, graph)), f"{part.name} through skirt at frame {frame}")
                hand = part.evaluated_get(graph)
                gaps.append(min(skirt.find_nearest(v.co)[3] for v in hand.data.vertices))
            require(gaps and 0 < min(gaps) < .005, f"{name} missed the fold at frame {frame}, separation {min(gaps, default=None)}")


def check_table(stage, graph, frame):
    """Check the open and gripping variants together. The folded variants are measured separately."""
    require("Supper lap" in stage.objects and "Await hand R" in stage.objects, "Missing table posture")
    for obj in stage.objects:
        if obj.type != "MESH" or not obj.name.startswith(TABLE_PARTS):
            continue
        points = positions(obj.evaluated_get(graph)) + ACTOR_MARK
        require(points[:, 2].min() >= FLOOR, f"{obj.name} penetrates the planks at frame {frame}")
        over = (points[:, 1] < -.006) & (points[:, 1] > -.88)
        if over.any():
            z = points[over, 2]
            if obj.name == "Supper lap":
                require(z.max() < TABLE_LEVEL - .134, f"Lap above the table apron at {frame}: {z.max():.5f}")
            else:
                require(z.min() >= TABLE_LEVEL, f"{obj.name} through tabletop at {frame}: {z.min():.5f}")


def wet_forelocks(stage):
    """Exercise the live combinations of pain and composure with an open and a closed jaw."""
    from . import eyelids, lid_arc

    face = stage.objects[eyelids.FACE]
    shapes = face.data.shape_keys.key_blocks
    lids = [stage.objects[name].data.shape_keys.key_blocks for name in eyelids.SURFACES]
    channels = [block[key] for block in lids for key in ("Blink", "LidArc")]
    frown = [stage.objects[name].data.shape_keys.key_blocks["Pain"] for name in (expression.FACE, *expression.BROWS)]
    channels.extend([*frown, shapes["Composed"], shapes["Speak"]])
    original = [key.value for key in channels]
    targets = [face, *(stage.objects[n] for n in (*eyelids.LASHES, "Living Eye_R", "Living Eye_L",
                                                  *expression.BROWS))]
    graph = bpy.context.evaluated_depsgraph_get()
    layers = contacts.damp_roots(stage, graph)
    inspected = 0
    try:
        for pain, composed in ((.84, 1.), (.52, 1.), (0., .16)):
            for key in frown:
                key.value = pain
            shapes["Composed"].value = composed
            for jaw in (0., 1.):
                shapes["Speak"].value = jaw
                for blink in np.linspace(0., 1., 9):
                    for block in lids:
                        block["Blink"].value = blink
                        block["LidArc"].value = lid_arc.weight(blink)
                    graph.update()
                    for obj in targets:
                        tree = BVHTree.FromObject(obj, graph)
                        if obj == face:
                            for name in expression.BROWS:
                                contacts.brow_clearance(stage.objects[name], graph, tree)
                        for roots in layers:
                            roots.check(obj, tree, face)
                    inspected += 1
    finally:
        for key, value in zip(channels, original, strict=True):
            key.value = value
        graph.update()
    print(f"Verified {len(layers[0].anchors)} damp wisps per pose and {len(layers[-1].anchors)} storm locks "
          f"through {inspected} expressions")


def verify():
    stage = bpy.context.scene
    original = stage.frame_current
    turns = []
    try:
        stage.frame_set(stage.frame_start)
        wet_forelocks(stage)
        rolled_wrist(stage, bpy.context.evaluated_depsgraph_get())
        for frame in range(stage.frame_start, stage.frame_end + 1):
            stage.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            turns.append(contacts.clothing(stage, graph))
            low, high, margin = check_bed(stage, graph, frame)
            check_folded(stage, graph, frame)
            check_table(stage, graph, frame)
            if (frame - 1) % 24 == 0:
                print(f"Checked supper and shelter frame {frame}, height {low:.4f}–{high:.4f} m, cheek {1000 * margin:.3f} mm")
    finally:
        stage.frame_set(original)
    print(f"Checked 10 turned cuffs in {len(turns)} poses, largest hem turn {max(turns):.2f} degrees")
