"""Danzong, chapter 313. One weight transfer, three full bows and a standing turn.

The moving pelvis, shoulders, hands, feet and editable cloth targets share a
clock. Local -Y is forward. The actor's mark is the stone under his knees.
"""

from dataclasses import dataclass, replace
from math import sin, cos, pi, exp
from random import Random

from mathutils import Vector, Euler
import numpy as np

from arm_ik import free_hand
from company import attendant
from disciple_groom import tied_knot
from garment import smooth, sculpt
from movement import FPS, joint
from palm_fit import glove, frame, blend
from seated_portrait import Portrait, heads

PAVEMENT = 9.231
ZHOU = Vector((-4.273, 24.913, PAVEMENT))
CHEN = Vector((-4.661, 22.434, PAVEMENT))
END = 14.75
START = 0.541
UPRIGHT = 2.25
RISE = 9.813
STAND = 11.926
BOWS = (
    (2.354, 3.463, 3.741, 4.516),
    (4.581, 5.514, 5.855, 6.668),
    (6.812, 7.964, 8.572, 9.644),
)
PIVOT = Vector((0, 0, 0.983))
NECK = Vector((0, -0.013, 1.444))
ZERO = Vector()
COAT, EDGE = "moonFlax", "deepBand"


@dataclass(frozen=True)
class Gesture:
    """The two non-negative shape channels also position the sash."""

    time: float
    kneel: float
    fold: float
    turn: float

    @property
    def weights(self):
        return self.kneel - self.fold, self.fold

    @property
    def settle(self):
        # Settle back towards the heels on each bow. Keep the knees fixed.
        return Vector((0, -0.111 * self.kneel + 0.157 * self.fold, -0.479 * self.kneel - 0.108 * self.fold))

    def pitch(self, deep):
        shift = self.kneel * (1 - self.kneel)
        lean = 0.051 + 1.31 * shift + 0.011 * sin(2.77 * self.time) + 0.087 * self.kneel
        return (1 - self.fold) * lean + self.fold * deep

    def rotation(self, deep):
        roll = 0.061 * sin(2 * pi * self.kneel) * (1 - self.kneel)
        return Euler((self.pitch(deep), roll, -0.697 * self.turn))

    def head(self, deep):
        # The head leads the shoulders into the bow and the eyes lead the
        # shoulders towards the fallen hall as the abbot straightens.
        t = self.time
        look = 0.817 * smooth(11.497, 12.845, t) + 0.231 * smooth(13.069, 14.369, t)
        lower = 0.267 * smooth(0.331, 1.541, t) * (1 - smooth(1.693, 2.189, t))
        nod = 0.058 + 0.103 * self.kneel + lower - 0.147 * smooth(11.892, 13.275, t)
        return (nod * (1 - self.fold) + (HEAD_PITCH - deep) * self.fold, 0.018 * look, -look + 0.214 * self.turn)


def gesture(t):
    kneel = smooth(START, UPRIGHT, t) * (1 - smooth(RISE, STAND, t))
    fold = sum(smooth(start, low, t) * (1 - smooth(lift, end, t)) for start, low, lift, end in BOWS)
    if not 0 <= fold <= kneel <= 1:
        raise ValueError("The bow needs both knees")
    return Gesture(t, kneel, fold, smooth(11.968, 13.569, t))


def robe(x, y, z):
    """Gather a pleated hem around the knees without moving its lower edge.
    Waist samples use the exact translations of the chest pivot. Both
    targets retain increasing height and the closed original topology.
    """
    weight = smooth(0.846, 0.114, z)
    rim = smooth(0.219, 0.082, z)
    press = smooth(0.233, 0.738, z)
    knee = exp(-(((abs(x) - 0.134) / 0.076) ** 2)) * smooth(0, -0.137, y)
    ridge = 0.013 * sin(21 * x + 8 * y) * cos(8.71 * z - 0.763)

    def fold(full):
        # Linear below the overlap with the sash to preserve fine horizontal piping.
        # Integrate a positive slope from the stone to the sash. Blending
        # absolute heights here can invert a row at maximum compression.
        shift = gesture(3.562 if full else UPRIGHT).settle
        top, start, seam = 0.939, 0.723, 0.072
        rise = top - start
        rate = (top + shift.z - 0.006 - rise * 0.5) / (top - seam - rise * 0.5)
        u = min(max(z - start, 0.0), rise)
        h = 0.006 + rate * (z - seam) + (1 - rate) * (0.5 * u**2 / rise + max(z - top, 0))
        h += ridge * smooth(0.091, 0.321, z) * smooth(0.724, 0.395, z) * 0.591
        h += rim * 0.003 * cos(21 * x)
        a = x * (1 + weight * (0.113 + 0.087 * full)) + ridge * 0.41 * weight
        b = (
            y
            + shift.y * press
            + weight
            * (
                0.125 * y
                + 0.067 * smooth(0, 0.164, y)
                - (0.066 + 0.027 * full) * smooth(0, -0.119, y)
                - 0.044 * knee
                + 0.014 * full
            )
        )
        # The shins push the back panel out when settled on the heels,
        # then press into the front folds while the toes roll under.
        shin = exp(-(((abs(x) - 0.104) / 0.091) ** 2 + ((z - 0.571) / 0.181) ** 2))
        b += shin * (0.086 * smooth(0.043, 0.133, y) * (1 - full) - 0.071 * smooth(-0.031, -0.101, y) * full)
        # At full flexion the outer knee pleat is drawn back under
        # the elbow. Move it along the thigh, away from the sleeve edge.
        tuck = exp(-(((abs(x) - 0.193) / 0.073) ** 2 + ((z - 0.411) / 0.168) ** 2))
        b += full * 0.038 * tuck * smooth(-0.037, -0.124, y)
        # The woven belt follows the waist into the deepest flexion. Keep
        # the bottom seam and the contact patches fixed to the stone.
        tilt = (0.061 + 0.086 * full) * smooth(0.691, 0.937, z)
        y0 = b - shift.y
        z0 = h - shift.z - PIVOT.z
        return a, b + y0 * (cos(tilt) - 1) - z0 * sin(tilt), h + y0 * sin(tilt) + z0 * (cos(tilt) - 1)

    return fold(0), fold(1)


# A pitched head places the brow, rather than the nose, at the stone.
HEAD_PITCH = 1.797


def reach_stone(objects, label="Zhou", *, pitch=HEAD_PITCH):
    """Find the spine angle for the actual head topography, including hair."""
    parts = [p for p in objects if p.type == "MESH" and p.name.startswith(label + " | ")]
    pts = np.array([v.co[:] for p in parts for v in p.data.vertices])
    if len(pts) < 100:
        raise ValueError("Missing portrait")
    low = ((pts[:, 1] - NECK.y) * sin(pitch) + (pts[:, 2] - NECK.z) * cos(pitch)).min()
    pelvis = gesture(3.541).settle.z + PIVOT.z

    def margin(angle):
        return pelvis + (NECK - PIVOT).y * sin(angle) + (NECK - PIVOT).z * cos(angle) + low - 0.0025

    a, b = 1.5, 2.5
    if not margin(a) > 0 > margin(b):
        raise ValueError("Forehead cannot reach the pavement")
    for _ in range(22):
        m = 0.5 * (a + b)
        if margin(m) > 0:
            a = m
        else:
            b = m
    return a


def hands(base, side, samples, angle, body):
    label = f"Zhou | {'left' if side > 0 else 'right'}"
    palm = glove(label, side, role="porter", gesture="clap")
    contact = frame((-side * 0.319, -1, 0.009), (0, 0, -1))
    low = min((contact @ Vector(v)).z for v in palm.points)
    stone = Vector((0.212 * side, -0.649, 0.002 - low))
    rest = Vector((side * 0.339, -0.147, 0.887)), frame((-0.254 * side, -0.471, -1), (-side, 0, 0.149))
    ready = Vector((side * 0.308, -0.394, 1.009)), frame((-0.319 * side, -0.879, -0.371), (-side, 0, -0.617))
    poses = []
    for pose in samples:
        rot = pose.rotation(angle).to_quaternion()
        local = PIVOT + rot.inverted() @ (stone - PIVOT - pose.settle)
        planted = local, rot.inverted() @ contact
        held = blend(rest, ready, pose.kneel)
        reach = smooth(0.162 + side * 0.037, 0.791 + side * 0.011, pose.fold)
        wrist, turn = blend(held, planted, reach)
        # Clear the fingertips while rolling the palm face down. Use a
        # C1 arc that meets the fixed slabs without horizontal sliding.
        lift = 0.116 * 16 * reach**2 * (1 - reach) ** 2
        poses.append((wrist + rot.inverted() @ Vector((0, 0, lift)), turn))
    free_hand(
        label,
        base,
        side,
        poses,
        COAT,
        EDGE,
        body,
        palm=palm,
        tied=True,
        layered=True,
        outward=1.523,
        setback=0.091,
        role="porter",
    )


def ankle_at(side):
    return Vector((0.107 * side, 0.017 * side, 0.057))


def turned_boot(leg, x, side):
    """Fit toe, heel and shin to one ankle axis. The leg then folds
    under the apron while the turned shoe stays beneath the train."""
    ankle = ankle_at(side)
    leg.cushion("ink", ankle, (0.051, 0.124, 0.049), sides=19, loops=9)
    leg.cushion("ebony", (x, ankle.y, 0.023), (0.053, 0.127, 0.019), sides=19, loops=7)
    leg.pole("ink", ankle, ankle + Vector((-0.014 * side, 0, 0.221)), 0.043, 0.055, sides=17)
    for z in (0.062, 0.084, 0.101):
        p = ankle + Vector((0, 0, z))
        leg.pole("deepBand", p, p + Vector((0, 0, 0.013)), 0.048 + z * 0.029, sides=17)


def footwear(foot, control, side, samples):
    """Roll onto each toe in turn. Use the lowest point on the actual sole."""
    ankle = ankle_at(side)
    verts = np.array([v.co[:] for v in foot.data.vertices]) - np.array(ankle[:])
    for i, pose in enumerate(samples):
        t = pose.time
        step = 0.36 if side < 0 else 1.343
        return_step = 9.791 if side > 0 else 10.856
        lift = smooth(step, step + 0.947, t) * (1 - smooth(return_step, return_step + 1.023, t))
        angle = lift * 1.596
        low = np.min(verts[:, 1] * sin(angle) + verts[:, 2] * cos(angle))
        bearing = 0.0037 + 0.057 * sin(lift * pi) ** 2
        dy = lift * (0.071 - ankle.y)
        control.location = Vector(control["chapter_pivot"]) + Vector((0, dy, bearing - low - ankle.z))
        control.rotation_euler = (angle, 0, 0)
        for key in ("location", "rotation_euler"):
            control.keyframe_insert(data_path=key, frame=i + 1)


def gratitude():
    base = ZHOU
    samples = [gesture(i / FPS) for i in range(round(END * FPS) + 1)]
    yaw = -0.154
    root = joint("Zhou | mark", base, [(t, ZERO, (0, 0, yaw)) for t in (0, END)])

    def fixed(label, offset, parent):
        return joint("Zhou | " + label, base + offset, [(t, ZERO, ZERO) for t in (0, END)], parent=parent)

    drape = fixed("silk", ZERO, root)
    feet = {s: fixed(f"toe {s}", ankle_at(s), root) for s in (-1, 1)}
    body = fixed("trunk", PIVOT, root)
    neck = fixed("neck", NECK, body)

    def head(name, role, origin, collar, height):
        portrait = Portrait(name, role, origin, height)
        portrait.pattern = replace(portrait.pattern, skin=(0.489, 0.273, 0.186), hair=(0.116, 0.091, 0.074))
        heads.build(portrait, beard=False, headwear=False)
        tied_knot(portrait, collar)
        timing = [(0, 0), (0.57, 0), (0.66, 1), (0.83, 0)]
        for start, low, lift, end in BOWS:
            timing.extend(((start + 0.16, 0), (start + 0.437, 1), (lift + 0.183, 1), (end - 0.066, 0)))
        timing.extend(((10.71, 0), (10.804, 1), (10.966, 0), (12.234, 0), (12.356, 1), (12.48, 0), (END, 0)))
        portrait.attach(collar, timing)
        import bpy

        deep = reach_stone(bpy.context.scene.objects)
        for i, p in enumerate(samples):
            body.location = base + PIVOT + p.settle
            body.rotation_euler = p.rotation(deep)
            neck.rotation_euler = p.head(deep)
            body.keyframe_insert("location", frame=i + 1)
            body.keyframe_insert("rotation_euler", frame=i + 1)
            neck.keyframe_insert("rotation_euler", frame=i + 1)
        for s in (-1, 1):
            hands(base, s, samples, deep, body)

    pieces = attendant(
        "Zhou",
        base,
        0,
        Random("Danzong"),
        coat=COAT,
        trim=EDGE,
        belt="deepBand",
        together=False,
        role="porter",
        height=1.69,
        waist=body,
        hem=drape,
        feet=feet,
        boot_cut=turned_boot,
        neck=neck,
        portrait=head,
        plain=True,
        brocade=True,
        separate_arms=True,
    )
    cloth = next(p for p in pieces if p.parent == drape)
    sculpt(cloth, robe, lambda i: samples[i].weights, len(samples))
    for side, ankle in feet.items():
        footwear(next(p for p in pieces if p.parent == ankle), ankle, side, samples)
