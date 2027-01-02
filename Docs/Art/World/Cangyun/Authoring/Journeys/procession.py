"""Foot contacts, support transfers and alternate skirt folds for Yaochi.

Distances are in Blender metres. A landing occupies a whole film tick.
Use a straight stride on the side path and sample its real longitudinal
profile under each outsole, including the break at the top of the ascent.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from math import sin, cos, atan, tau, pi
from random import Random

from mathutils import Vector, Euler

from company import attendant
from arm_ik import elbow
from street_actor import link
from garment import smooth, sculpt
from movement import FPS, joint
from travellers import footfalls

ZERO = (0, 0, 0)
HIPS = Vector((0, 0, 0.983))
NECK = Vector((0, -0.011, 1.447))
SIDES = (-1, 1)
SOLED = 0.006
SECTIONS = 32


def outline(side):
    """The front is slightly wider than the heel. Height is measured
    from the same strip that is used for the physical fit below."""
    for i in range(SECTIONS):
        a = tau * i / SECTIONS
        yield 0.107 * side + 0.052 * cos(a) * (1 - 0.124 * sin(a)), -0.037 + 0.135 * sin(a), SOLED


def shoes(leg, x, side):
    prior = None
    for k, (h, w, d, offset) in enumerate(
        (
            (0.006, 1, 1, 0),
            (0.013, 1.017, 1.009, 0),
            (0.024, 1.017, 1.008, 0),
            (0.026, 0.977, 0.99, 0),
            (0.044, 0.969, 0.947, 0.004),
            (0.053, 0.906, 0.866, 0.011),
            (0.059, 0.834, 0.694, 0.026),
            (0.081, 0.803, 0.491, 0.043),
            (0.116, 0.849, 0.38, 0.052),
            (0.149, 0.961, 0.387, 0.047),
        )
    ):
        row = []
        for u, v, _ in outline(side):
            toe = smooth(-0.073, -0.191, v)
            curl = 0.021 * toe * smooth(0.024, 0.073, h) * (1 - smooth(0.077, 0.172, h))
            row.append(leg.point((x + (u - x) * w, -0.037 + (v + 0.037) * d + offset, h + curl)))
        if prior:
            leg.smooth.extend(range(len(leg.faces), len(leg.faces) + SECTIONS))
            leg.join("gold" if k == 3 else "vinyl" if k in (1, 2) else "ink", prior, row)
        else:
            leg.face("vinyl", *reversed(row))
        prior = row
    leg.face("ink", *prior)


def sockets(loc, angles, feet, *, tuck=0.0):
    """Solve the highest common pelvic level with a small reserve of
    flexion in the standing knee. On the grade a long stride lowers the
    pelvis inside the sash. Neither shank is lengthened to reach a shoe."""
    rotation = Euler(angles).to_matrix()
    centre = Vector(loc)
    limits = []
    positions = {}
    for s in SIDES:
        offset, ankle = feet[s]
        pivot = centre + rotation @ Vector((s * 0.071, 0, 0))
        heel = Vector(offset) + ankle.to_matrix() @ Vector((s * 0.107, 0.014, 0.111))
        reach = (0.418 + 0.401 - 0.0041) ** 2 - (heel - pivot).xy.length_squared
        if reach <= 0:
            raise ValueError("Step exceeds leg length")
        limits.append(heel.z - pivot.z + reach**0.5)
        positions[s] = (pivot, heel)
    level = min(0.918 - tuck, *limits)
    if level < 0.811:
        raise ValueError("The stance would pull the waist out of the sash")
    return {s: (pivot + Vector((0, 0, level)), heel, rotation) for s, (pivot, heel) in positions.items()}


def leg_pair(label, base, hips, feet, end, *, prelude=None):
    """Two fixed-length links keep the shins clear of the cloth even
    where the ankle inclines over the last stone of the ascent."""
    poses = []
    for i, (t, loc, angles) in enumerate(hips):
        # The femur seats lower inside the sash as the pelvis rolls back.
        # Keep the lengths of both articulated leg links unchanged.
        tuck = prelude(t)[1] if prelude else 0.0
        poses.append(sockets(loc, angles, {s: feet[s][i][1:] for s in SIDES}, tuck=tuck))
    for s in SIDES:
        joints = []
        knees = []
        ankles = []
        for pair in poses:
            hip, heel, rotation = pair[s]
            pole = rotation @ Vector((s * 0.029, -1.0, 0.093))
            knee = elbow(hip, heel, pole, upper=0.418, forearm=0.401)
            joints.append(hip)
            knees.append(knee)
            ankles.append(heel)

        def full(series):
            start = round(hips[0][0] * FPS)
            tail = round((end - hips[-1][0]) * FPS)
            return [series[0]] * start + series + [series[-1]] * tail

        for part, a, b, section in (
            (
                "shin",
                knees,
                ankles,
                ((-0.086, 0.033), (0.181, 0.054), (0.483, 0.057), (0.842, 0.043), (1.072, 0.037)),
            ),
            (
                "thigh",
                joints,
                knees,
                ((0.031, 0.041), (0.219, 0.047), (0.611, 0.056), (0.941, 0.051), (1.091, 0.023)),
            ),
        ):
            link(f"{label} | {part} {s:+}", base, None, full(a), full(b), "vinyl", section)


@dataclass(frozen=True)
class ProcessionPath:
    """Longitudinal walk in either direction. Timing uses whole film ticks."""

    x: float
    first: float
    last: float
    start: int
    steps: int
    frames: int

    rest: tuple[int, int] | None = None
    departure_frames: int | None = None
    settle: Callable | None = None

    def runs(self):
        """An optional rest names the number of full steps before
        gathering both feet and the tick of the first departing step."""
        if self.rest is None:
            if self.departure_frames is not None:
                raise ValueError("A second cadence needs a stop between strides")
            return (self,)
        n, start = self.rest
        if n % 2 or n < 2 or self.steps - n < 2:
            raise ValueError("Stop between full pairs of steps")
        mid = self.first + (self.last - self.first) * n / self.steps
        cadence = self.frames if self.departure_frames is None else self.departure_frames
        if not isinstance(cadence, int) or cadence <= 0:
            raise ValueError("Invalid departing cadence")
        approach = replace(self, last=mid, steps=n, rest=None, departure_frames=None)
        departure = replace(self, first=mid, start=start, steps=self.steps - n, frames=cadence,
                            rest=None, departure_frames=None)
        if approach.finish >= departure.start:
            raise ValueError("No supported rest before departure")
        return approach, departure

    @property
    def finish(self):
        if self.rest is not None:
            return self.runs()[-1].finish
        return self.start + (self.steps + 1) * self.frames

    def active(self, t):
        return next((r for r in self.runs() if r.start <= t * FPS <= r.finish), None)

    def effort(self, t):
        run = self.active(t)
        if run is None:
            return 0.0
        beat = (t * FPS - run.start) / run.frames
        return smooth(0, 0.931, beat) * (1 - smooth(run.steps + 0.031, run.steps + 1, beat))

    def swing(self, t):
        run = self.active(t)
        if run is None:
            return 0.0
        return self.effort(t) * sin(pi * ((t * FPS - run.start) / run.frames - 0.49))

    def gait(self, label, elevation, end, *, prelude=None):
        if self.first == self.last or self.start < 0 or self.finish >= round(end * FPS):
            raise ValueError(f"{label}: motion out of range")
        a = Vector((self.x, self.first, elevation(self.first) - SOLED + 0.00042))
        step = (self.last - self.first) / self.steps
        outsoles = {s: list(outline(s)) for s in SIDES}

        direction = 1 if step > 0 else -1
        bearing = pi if direction == 1 else 0

        def plant(side, pos, arc):
            x, y, _ = pos
            d = self.first + y
            grade = (elevation(d + 0.167) - elevation(d - 0.091)) / 0.258
            angle = Euler((-direction * atan(grade), 0, bearing))
            rotation = angle.to_matrix()
            sole = [rotation @ Vector(q) for q in outsoles[side]]
            surface = max(elevation(d + u.y) - u.z for u in sole)
            return (x, y, surface - a.z + 0.00042 + arc), angle

        hip = []
        feet = {s: [] for s in SIDES}
        for run in self.runs():
            start = Vector((self.x, run.first, elevation(run.first) - SOLED + 0.00042))
            stop = Vector((self.x, run.last, elevation(run.last) - SOLED + 0.00042))
            offset = run.first - self.first
            vertical = elevation(run.first) - elevation(self.first)

            # The ankle solve measures against the entire walk, including
            # the distance already covered before the rest.
            def plant_step(s, pos, arc):
                x, y, _ = pos
                return plant(s, (x, y + offset, 0), arc)

            core, shoes_on_run, yaw = footfalls(
                label,
                start,
                stop,
                run.start / FPS,
                run.finish / FPS,
                run.steps,
                heave=0.017,
                lift=0.071,
                ground=lambda _, d: elevation(d) - SOLED + 0.00042,
                plant=plant_step,
            )
            if abs(yaw - bearing) > 0.001:
                raise ValueError(f"Unexpected travel bearing on {label}")
            while self.start + len(hip) < run.start:
                t = (self.start + len(hip)) / FPS
                hip.append((t, *hip[-1][1:]))
                for s in SIDES:
                    feet[s].append((t, *feet[s][-1][1:]))
            for t, (x, y, z), angles in core:
                hip.append((t, (x, y + offset, z + vertical), angles))
            for s in SIDES:
                feet[s].extend(shoes_on_run[s])
        yaw = bearing
        # Keep shoulder sway subtle. The gaze and carried props have
        # their own counter-rotation on top of the moving pelvis.
        keys = []
        weights = [(0.0, 0.0) for _ in range(1 + round(end * FPS))]
        for i, (t, (x, y, z), angles) in enumerate(hip):
            keys.append((t, (0.771 * x, y, z), (0.22 * angles[0], 0.297 * angles[1], yaw + 0.627 * angles[2])))
            differential = (feet[1][i][1][1] - feet[-1][i][1][1]) / step
            value = min(1.0, abs(differential))
            weights[self.start + i] = (value, 0.0) if differential > 0 else (0.0, value)
        if prelude:
            # A seated departure has planted feet from frame zero. Solve
            # both knee chains through the transfer to the first stride.
            before = [i / FPS for i in range(self.start)]
            keys = [(t, prelude(t)[0], ZERO) for t in before] + keys
            for s in SIDES:
                locked = feet[s][0][1:]
                feet[s] = [(t, *locked) for t in before] + feet[s]
        if self.settle is not None:
            # A shift after the last step still needs a complete knee
            # solve. Each change is relative to the same planted pose.
            hip = keys[-1][1:]
            soles = {side: feet[side][-1][1:] for side in SIDES}
            for tick in range(self.finish + 1, 1 + round(end * FPS)):
                t = tick / FPS
                body, shoes = self.settle(t, hip, soles)
                keys.append((t, *body))
                for s in SIDES:
                    feet[s].append((t, *shoes[s]))
        root = joint(label + " | stride", a, keys)
        boots = {s: joint(f"{label} | sole {s:+}", a, feet[s]) for s in SIDES}
        leg_pair(label, a, keys, feet, end, prelude=prelude)
        return a, root, boots, weights


def pleats(hem, weights=None, *, lift=0.046, stride=0.0):
    # Ungathered travelling skirts need room for the toe of the longer
    # strides. Short steps and the shaped leading pleats keep their cut.
    spread = 0.53 if weights is not None else 0.69 + 1.36 * max(0.0, stride - 0.398)
    # The loose silk picks up at both shins and falls back into long
    # straight folds above the knee. The two sides alternate throughout.
    for v in hem.data.vertices:
        x, y, z = v.co
        flare = smooth(0.926, 0.583, z)
        knee = smooth(0.924, 0.636, z) * (1 - smooth(0.529, 0.164, z))
        leading = smooth(0.01, -0.13, y)
        v.co = (
            x * (1 + 0.161 * flare),
            y * (1 + spread * flare) - 0.092 * knee * leading,
            z + lift * smooth(0.41, 0.091, z),
        )
    hem.data.update()
    if weights is None:
        return

    def dressed(x, y, z):
        heel = smooth(0.872, 0.481, z)
        span = smooth(0.021, 0.213, abs(y))

        def shape(side):
            forward = -1 if y < 0 else 1
            panel = smooth(-0.226, 0.067, -x * side * forward)
            carry = (0.032 + 0.118 * panel) * span * heel
            rake = 0.0147 * sin(19 * x + 9 * z + 2 * y) * heel
            return (
                x + 0.0151 * side * heel + span * rake,
                y + forward * carry,
                z + (0.021 + side * 0.006) * panel * heel,
            )

        return shape(1), shape(-1)

    sculpt(hem, dressed, lambda i: weights[i], len(weights))


def procession(
    label,
    path,
    elevation,
    end,
    pose,
    portrait,
    hands,
    *,
    role,
    coat,
    edge,
    belt,
    shaped=True,
    lift=0.046,
    adornments=None,
    prelude=None,
    drape=None,
    free_side=None,
    together=False,
):
    if free_side is not None and hands is None:
        raise ValueError("A detached arm requires an articulated hand")
    a, root, feet, weights = path.gait(label, elevation, end, prelude=prelude)
    times = tuple(i / FPS for i in range(1 + round(end * FPS)))
    chest = []
    look = []
    for t in times:
        lean, turn = pose(t)
        chest.append((t, ZERO, lean))
        look.append((t, ZERO, turn))
    upper = joint(label + " | chest", a + HIPS, chest, parent=root)
    neck = joint(label + " | neck", a + NECK, look, parent=upper)
    objects = attendant(
        label,
        a,
        0,
        Random(label),
        role=role,
        height=1.69,
        coat=coat,
        trim=edge,
        belt=belt,
        portrait=portrait,
        neck=neck,
        waist=upper,
        hem=root,
        feet=feet,
        boot_cut=shoes,
        together=together,
        separate_arms=hands is not None and free_side is None,
        free_side=free_side,
        brocade=True,
        ranked=adornments is None,
        adornments=adornments,
    )
    for side in SIDES:
        boot = next(o for o in objects if o.name == f"{label} | boot {side}")
        boot["sole_marks"] = (0.107 * side, -0.037, SOLED, 0.0)
    hem = next(o for o in objects if o.name == label + " | hem and shoes")
    if drape is not None:
        if not shaped:
            raise ValueError("A tailored motion needs a shaped hem")
        drape(hem, weights)
    else:
        pleats(hem, weights if shaped else None, lift=lift, stride=abs(path.last - path.first) / path.steps)
    if hands:
        hands(label, a, upper, times)
    return a, root
