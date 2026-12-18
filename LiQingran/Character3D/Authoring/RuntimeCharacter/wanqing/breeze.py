"""The wind at the crossing. Keep a stationary parting and propagate the gust towards the tips."""

import math

import bpy
import numpy as np
from lib.paths import require
from mathutils import Quaternion, Vector
from rental_melody import LOOP_SECONDS

from . import hair_frames, silk_motion
from .binding import mesh_weights, positions
from .fringe import LOCK_COLUMNS, LOCK_ROWS
from .geometry import fibres
from .loom import smooth

HEM = "Trailing silk R"
CORNER = "Silk corner R"
HINGE = Vector((-.128, -.222, 1.254))
WIND_AXIS = Vector((.323, .947, 0.)).normalized()


def relax(grid, loose, passes):
    """Relax each fabric section towards its four neighbours without changing the turned hem."""
    free = (loose[:, None] * smooth(1.32, 1.072, grid[:, :, 2]))[:, :, None]
    for _ in range(passes):
        neighbours = sum(np.roll(grid, step, axis=axis) for step in (-1, 1) for axis in (0, 1))
        grid += .205 * free * (neighbours - 4 * grid)


def trailing_panel(panel_grid, rows):
    """Carry the folded corner forward at the elbow. Only the free skirt of the sleeve flutters."""
    x, y, z = panel_grid.reshape(-1, 3).T
    drop = np.clip((1.14 - z) / .238, 0, 1)
    free = np.clip(.183 - x, 0., .297)
    x -= .183 * drop ** 1.38 * (3.65 * free + .24)
    y -= .118 * drop ** 1.29
    z += .013 * drop ** 2 * np.sin(28 * x - 12 * y + .5)
    # The upper edge catches the wind first. The underside drops into an oblique opening.
    billow = smooth(1.308, 1.031, z) * smooth(.064, -.163, x)
    x -= .148 * billow
    panel = smooth(1.236, .901, z) * smooth(.057, -.194, x)
    # The weight of the hanging silk draws the seam beneath the elbow.
    # Leave the material above the bend free to turn towards the hand.
    z -= .296 * smooth(1.063, .871, z)
    x -= .073 * smooth(.953, .778, z)
    y += .012 * billow * np.sin(27 * x + 26 * z)
    y += .009 * billow * np.sin(59 * z - 27 * x)
    z += .017 * panel * np.sin(20.2 * x + 9 * y + 1.7)
    # Relax the elbow between the anchored shoulder and the turned-in cuff. These are closed
    # rings around the arm. Along the sleeve the ends have zero freedom and stay on their seams.
    cut = np.arange(len(panel_grid)) / (rows - 1)
    loose = smooth(.135, .344, cut) * smooth(.887, .658, cut)
    relax(panel_grid, loose, 10)
    # The long creases converge towards the inner wrist.
    span = smooth(.048, -.164, x) * smooth(1.287, 1.013, z)
    arch = (1.383 - z) / (.94 - x)
    # Broad bias folds carry most of the weight. Two smaller folds merge
    # into the underside where the silk curls back towards the trailing seam.
    ridge = 45 * arch - 6 * x
    free_hem = smooth(.98, .665, z)
    y += span * (.013 * np.sin(ridge) + .006 * np.sin(86 * arch + 1.71))
    y += free_hem * (.015 * np.sin(29 * x + 9 * z) - .009 * np.cos(52 * x - 17 * z))
    z += span * .019 * np.sin(18.1 * x - 4.1)
    relax(panel_grid, loose, 3)


def bias_distance(grid):
    """Signed distance along the hanging diagonal in the playing pose."""
    return .584 * (HINGE.x - grid[..., 0]) + .812 * (HINGE.z - grid[..., 2])


def hang_silk(rig):
    """The elbow leads the corner. The hand and inner cuff stay on the original rig."""
    require(all(name not in rig.data.bones for name in (HEM, CORNER)), "Duplicated sleeve joint")
    elbow = rig.pose.bones["upperarm_R"]
    inverse = elbow.bone.matrix_local @ elbow.matrix.inverted()
    layer = bpy.context.view_layer
    previous = layer.objects.active
    layer.objects.active = rig
    try:
        require(bpy.ops.object.mode_set(mode="EDIT") == {"FINISHED"}, "Cannot edit the performance armature")
        panel = rig.data.edit_bones.new(HEM)
        panel.parent = rig.data.edit_bones["upperarm_R"]
        panel.head = inverse @ HINGE
        pivot = HINGE + Vector((-.175, 0., -.244))
        panel.tail = inverse @ pivot
        corner = rig.data.edit_bones.new(CORNER)
        corner.parent = panel
        corner.head = panel.tail
        corner.tail = inverse @ (pivot + Vector((-.14, 0., -.195)))
    finally:
        if rig.mode == "EDIT":
            require(bpy.ops.object.mode_set(mode="OBJECT") == {"FINISHED"}, "Cannot finish the sleeve joint")
        layer.objects.active = previous
    layer.update()


def streamers(ties, rig):
    """Fit the four belt ends in the playing pose and let the gust catch the free lengths."""
    from flute_costume import rest_bind
    from lib import garments
    from wanqing_mesh import components

    from . import folds, side_ribbon

    modifier, = ties.modifiers
    require(modifier.type == "ARMATURE" and modifier.object == ties.parent == rig and not ties.data.shape_keys,
            "Expected a single skinned belt")
    # Near the knot the silk follows the original waist joints. The
    # innermost end turns over the hip and receives little crosswind.
    turns = ((.137, .154), (.345, .236), (.439, .101), (.007, -.052))
    knots = components(ties.data)
    require(len(knots) == len(turns) + 1, "Missing a folded belt end")
    original = mesh_weights(ties)
    xyz = positions(ties.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    air = np.zeros(len(xyz))
    for low, high, angles in zip(knots[:-1], knots[1:], turns, strict=True):
        strip = xyz[low:high].reshape(-1, garments.TAIL_ACROSS, 3)
        result, loose = side_ribbon.in_wind(strip, *angles)
        folds.check_panels(result, "belt end", closed=False)
        strip[:] = result
        air[low:high] = .12 * np.repeat(loose, garments.TAIL_ACROSS)
    weights = np.column_stack((original * (1. - air[:, None]), air))
    require(np.all(np.count_nonzero(weights, axis=1) <= 4), "Too many joints influence the belt")
    names = [group.name for group in ties.vertex_groups]
    ties.modifiers.remove(modifier)
    ties.vertex_groups.clear()
    ties.parent = None
    ties.data.vertices.foreach_set("co", xyz.astype(np.float32).ravel())
    ties.data.update()
    rest_bind(ties, rig, names + [HEM], weights)


def flutter(rig):
    """Drive a delayed response to the same wind as the hair, with a closed 24 s loop."""
    stage = bpy.context.scene
    require(stage.frame_current == stage.frame_start, "Expected the first playing pose")
    sections = [rig.pose.bones[name] for name in (HEM, CORNER)]
    basis = [bone.matrix.to_quaternion() for bone in sections]
    for bone in sections:
        bone.rotation_mode = "QUATERNION"
    duration = stage.frame_end - stage.frame_start
    require(duration == stage.render.fps * LOOP_SECONDS and duration % 4 == 0, "Unexpected river phrase duration")

    def rotation(phase):
        roll, yaw = silk_motion.gust(phase)
        return Quaternion(WIND_AXIS, roll) @ Quaternion((0, 0, 1), yaw)

    for offset in range(0, duration + 1, 4):
        phase = math.tau * offset / duration
        wave = rotation(phase)
        # The child inherits the leading swing. Key only the difference
        # needed to reach the delayed direction in the same world frame.
        lag = wave.inverted() @ rotation(phase - silk_motion.LAG)
        for bone, rest, motion in zip(sections, basis, (wave, lag), strict=True):
            bone.rotation_quaternion = rest.inverted() @ motion @ rest
            require(bone.keyframe_insert(data_path="rotation_quaternion", frame=stage.frame_start + offset,
                                        group=bone.name), f"Cannot animate {bone.name}")
    stage.frame_set(stage.frame_start)


def rising_locks(rest, blown):
    """The exposed locks leave the nape before the dense layer below them."""
    x, _, z = rest.T
    free = smooth(1.55, 1.355, z) * smooth(.016, -.047, x)
    t = np.maximum(0., 1.545 - z)
    wave = np.sin(15.2 * t + 39. * x)
    blown[:, 0] -= free * (.112 + .037 * wave)
    blown[:, 1] += free * .028
    blown[:, 2] += free * (.036 + .034 * wave)


def sprays(original, points):
    """Give different lengths of the rear curtain individual waves, away from the nape."""
    locks = points.reshape(-1, LOCK_ROWS, LOCK_COLUMNS, 3)
    rng = np.random.default_rng(2829)
    u = np.linspace(0., 1., LOCK_ROWS)[None, :, None]
    # Shorter locks pick up less of the gust and taper before the long
    # lengths underneath. Preserve the attachment through the first turn.
    rest = original.reshape(locks.shape)
    long = smooth(1.26, .87, rest[:, -1, 1, 2])[:, None, None]
    t = smooth(.316, 1.055, u) * (.53 + .47 * long)
    phase, wind, curl = rng.uniform(-1, 1, (3, len(locks), 1, 1))
    # A few narrow bunches beyond the shoulder carry the wind across
    # the silhouette while the main curtain hangs lower.
    nape = smooth(-.066, -.104, rest[:, LOCK_ROWS // 2, 1, 0])
    lift = smooth(1.484, 1.243, rest[..., 2]) * nape[:, None, None]
    locks[..., 0] -= lift * (.081 + .035 * curl)
    locks[..., 2] += lift * (.028 + .052 * phase)
    base = wind * t
    eddy = t * np.sin(12.9 * u + 3.1 * phase)
    locks[..., 0] += .084 * base + .033 * curl * t + .028 * eddy
    locks[..., 1] += .063 * curl * t + .017 * eddy
    locks[..., 2] += .061 * base + .034 * curl * t + .027 * eddy
    # These strips already narrow at the ends. Keep the thicker part of the
    # bundle intact while smoothing the last bends up to each free tip.
    for source, lock, gust in zip(rest, locks, wind.ravel(), strict=True):
        hair_frames.comb_lengths(source, lock, smooth(1.525, 1.417, source[:, 1, 2]), tip_width=.88, gust=gust, riverside=True)


def filament_ends(collection, rig):
    """Pick measured curves off the combed locks and let a few strands break free near the ends."""
    sheet = collection.objects["Layered black silk"]
    points = positions(sheet).reshape(-1, LOCK_ROWS, LOCK_COLUMNS, 3)
    rng = np.random.default_rng(3351)
    samples = 42
    sel = np.rint(np.linspace(0, len(points) - 1, samples)).astype(int)
    indices = sel * LOCK_ROWS * LOCK_COLUMNS + 1
    lines = points[sel, :, 1, :].copy()
    t = np.linspace(0, 1, lines.shape[1])
    # The scalp guides have different lengths. Release by height as well
    # as progress so no loose filament starts inside the back of the collar.
    weight = t ** 1.2 * smooth(.085, .48, t)
    for number, guide in enumerate(lines):
        phase = 1.59 * number
        loose = weight * smooth(1.397, 1.235, guide[:, 2])
        lift = smooth(1.503, 1.27, guide[:, 2]) * smooth(-.041, -.192, guide[:, 0])
        guide[:, 0] -= lift * (.077 + .041 * np.cos(10. * t + phase))
        guide[:, 2] += lift * (.025 + .029 * np.sin(13. * t + phase))
        guide[:, 0] += loose * (rng.uniform(-.104, .032) + .026 * np.sin(12 * t + phase))
        guide[:, 1] += loose * (rng.uniform(-.042, .073) + .015 * np.cos(7.5 * t + phase))
        guide[:, 2] += loose * (rng.uniform(-.078, .094) + .033 * np.sin(11 * t + phase))
        for _ in range(4):
            guide[6:-1] = .25 * guide[5:-2] + .5 * guide[6:-1] + .25 * guide[7:]
    width = rng.uniform(.00024, .00048, (samples, 1)) * (1 - .97 * t ** 2)
    # These last filaments turn across the wind and can project to
    # fractions of a pixel over the bright bank. Leave enough room for
    # the opacity profile to integrate the true diameter at scene scale.
    obj = fibres("Flyaway lengths", collection, lines, width, bpy.data.materials["Guard hairs"], padding=.00129)
    obj.parent = rig
    groups = [obj.vertex_groups.new(name=group.name) for group in sheet.vertex_groups]
    for row, first in enumerate(indices):
        for i in range(len(t)):
            pos = (row * len(t) + i) * 2
            for group in sheet.data.vertices[first + i * LOCK_COLUMNS].groups:
                groups[group.group].add([pos, pos + 1], group.weight, "REPLACE")
    require(all(vertex.groups for vertex in obj.data.vertices), "Loose ends detached from the hair")
    obj.modifiers.new("Follow the combed locks", "ARMATURE").object = rig


def sway(rig):
    stage = bpy.context.scene
    duration = stage.frame_end - stage.frame_start
    # Use the existing three-joint chain. Relative lag and falloff keep the roots at the scalp.
    for rank, name in enumerate(("hair_0", "hair_1", "hair_2")):
        bone = rig.pose.bones[name]
        rest = bone.bone.matrix_local.to_quaternion()
        bone.rotation_mode = "QUATERNION"
        delay = .63 * rank
        for i in range(25):
            phase = i * math.tau / 24
            bend = math.sin(phase - delay) + .29 * math.sin(2 * phase + .4 - 2.1 * delay)
            lift = math.cos(phase + .72 - delay) + .22 * math.cos(3 * phase - .5 * delay)
            swing = Quaternion((0, 1, 0), (.022 + rank * .021) * bend)
            swing @= Quaternion((1, 0, 0), (.012 + rank * .013) * lift)
            bone.rotation_quaternion = rest.inverted() @ swing @ rest
            require(bone.keyframe_insert(data_path="rotation_quaternion", frame=stage.frame_start + round(i * duration / 24),
                                         group=name), f"Wind key failed on {name}")
    stage.frame_set(stage.frame_start)
