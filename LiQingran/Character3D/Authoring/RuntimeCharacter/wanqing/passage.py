"""Retime the breath, the combed lengths and the stopping fingers to one complete sound loop."""

import math
import wave

import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from build_wanqing import RESOURCES
from flute_performance import AXIS
from lib.paths import require
from mathutils import Matrix, Quaternion, Vector
from rental_melody import FLUTE_NOTES, LOOP_SECONDS

from .loom import smooth

FPS = 24
END = 1 + LOOP_SECONDS * FPS
# A relaxed gaze with six brief closures. The first breath is four seconds
# long, but repeating its blink with the same period looks mechanical.
GAZE = (
    (1, .11), (25, .095), (60, .158), (62, 1.), (63, 1.), (67, .126),
    (107, .097), (144, .136), (147, 1.), (151, .148), (181, .198),
    (236, .128), (238, .98), (239, 1.), (244, .113), (279, .086),
    (330, .152), (333, 1.), (334, 1.), (338, .139), (370, .108),
    (399, .098), (401, 1.), (405, .119), (456, .155),
    (522, .12), (525, 1.), (526, 1.), (531, .169), (563, .11), (END, .11),
)
# From the embouchure outwards both index fingers now precede their ring fingers.
# Each item is (hand, finger, index in the hand pattern).
STOPS = (("R", "index", 1), ("R", "middle", 2), ("R", "ring", 3),
         ("L", "index", 1), ("L", "middle", 2), ("L", "ring", 3))

# Expressive movements for this six-hole prop, not a tuning chart. Keep at least
# one pad down on each hand and leave both supporting thumbs undisturbed.
LIFTS = {66: (), 69: (5,), 71: (4, 5), 73: (2, 4), 74: (2, 4, 5), 76: (1, 2, 4, 5)}


def level(stop, time):
    amount = 0.
    for onset, pitch, duration, grace in FLUTE_NOTES:
        if stop not in LIFTS[pitch] or not onset - .14 <= time < onset + duration + .094:
            continue
        attack = smooth(onset - .14, onset + .039, time)
        release = smooth(onset + duration + .094, onset + duration - .112, time)
        lead = 1 + .064 * grace * math.exp(-((time - onset) / .068) ** 2)
        amount = max(amount, attack * release * lead)
    return float(amount)


def inspection_frames():
    closed = {frame for frame, weight in GAZE if weight == 1.}
    held = {1 + round((start + duration * .5) * FPS) for start, _, duration, _ in FLUTE_NOTES}
    return sorted({1, 25, 49, 62, 73, 96, END} | closed | held)


def glance(scene):
    """Replace just the short eyelid tracks. Leave the embouchure and breathing in sync."""
    from . import eyelids

    require(GAZE[0] == (scene.frame_start, GAZE[-1][1]) and GAZE[-1][0] == scene.frame_end, "Open eyelid loop")
    for name in eyelids.SURFACES:
        curve = eyelids.channel(scene.objects[name], "Blink")
        modifier, = curve.modifiers
        require(modifier.type == "CYCLES", f"Unexpected blink interpolation on {name}")
        curve.modifiers.remove(modifier)
        curve.keyframe_points.clear()
        curve.keyframe_points.add(len(GAZE))
        for point, sample in zip(curve.keyframe_points, GAZE, strict=True):
            point.co = sample
            point.interpolation = "BEZIER"
            point.handle_left_type = point.handle_right_type = "AUTO_CLAMPED"
        curve.update()


def repeat_breath():
    """The 95-frame distance between equivalent end poses becomes four seconds exactly."""
    for action in bpy.data.actions:
        require(len(action.slots) == 1, f"Unexpected action slots in {action.name}")
        bag = action_get_channelbag_for_slot(action, action.slots[0])
        require(bag is not None, f"No channels in {action.name}")
        for curve in bag.fcurves:
            require(not curve.modifiers, f"Unexpected filter on {curve.data_path}")
            for key in curve.keyframe_points:
                key.co_ui.x = 1 + (key.co.x - 1) * 96 / 95
            curve.update()
            if len(curve.keyframe_points) > 1:
                curve.modifiers.new("CYCLES")


def animate(rig, hands):
    """Rotate a digit about the measured proximal joint. Apply the same transform to nail and pad."""
    recording = RESOURCES.parent / "RentalRoom/hut_flute_phrase.wav"
    with wave.open(str(recording), "rb") as cue:
        require(cue.getnframes() == LOOP_SECONDS * cue.getframerate(), "Flute performance and soundtrack differ in length")
    stage = bpy.context.scene
    require(stage.frame_start == 1 and stage.frame_end == 96 and stage.render.fps == FPS, "Unexpected breath length")
    repeat_breath()
    stage.frame_end = END
    glance(stage)
    stage.frame_set(1)
    pose = rig.pose.bones
    parts = []
    for index, (side, digit, row) in enumerate(STOPS):
        if all(index not in pattern for pattern in LIFTS.values()):
            continue
        hand = pose["hand_" + side]
        bone = pose[f"{digit}_1_{side}"]
        pivot = Vector(hands[side][row, 1])
        # Opposing palms lift the pads by opposite rotations around the pipe.
        axis = hand.matrix.to_3x3().inverted() @ (-AXIS if side == "R" else AXIS)
        root = hand.matrix.inverted() @ pivot
        initial = hand.matrix.inverted() @ bone.matrix
        parent = bone.parent.bone.matrix_local.inverted() @ bone.bone.matrix_local
        parts.append((index, hand, bone, root, axis, initial, parent))
    # The original notes give the parent hand motion. Replace only the four fitted
    # control tracks which now follow the full phrase instead of its first breath.
    bag = action_get_channelbag_for_slot(rig.animation_data.action, rig.animation_data.action_slot)
    replace = {bone.path_from_id("rotation_quaternion") for _, _, bone, *_ in parts}
    for curve in list(bag.fcurves):
        if curve.data_path in replace:
            bag.fcurves.remove(curve)
    for frame in range(1, END + 1, 2):
        stage.frame_set(frame)
        for stop, hand, bone, root, axis, initial, parent in parts:
            height = level(stop, (frame - 1) / FPS)
            rotation = Quaternion(axis, -.163 * height).to_matrix().to_4x4()
            desired = hand.matrix @ Matrix.Translation(root) @ rotation @ Matrix.Translation(-root) @ initial
            bone.matrix_basis = parent.inverted() @ bone.parent.matrix.inverted() @ desired
            for channel in ("rotation_quaternion", "location"):
                require(bone.keyframe_insert(data_path=channel, frame=frame, group=bone.name), f"Missed {bone.name}/{frame}")
    stage.frame_set(1)
