"""Lin hangs the chart with her left hand. Her right never gives up the pointer."""

from math import pi, sin

from arm_ik import GRIP_WRIST
from brief_chart import BASE, CATCH, DATES, END, MARK, UP, ZERO, board, sheet_shift
from garment import smooth
from geometry import Model
from lin_portrait import SCALE, lin_face
from mathutils import Euler, Quaternion, Vector
from movement import bind, joint
from shaft_hand import shaft_hand
from street_actor import fist, head_and_torso, trousers

LENGTH = 0.93
GRIP = Vector((-0.431, -0.271, 1.151))


def pointer():
    m = Model("Meeting | pointer")
    m.put(
        "ink",
        ZERO,
        UP,
        [(0.017, -0.113), (0.017, -0.097), (0.0145, -0.073), (0.0145, 0.071), (0.016, 0.081), (0.012, 0.139)],
        sides=24,
    )
    for h in (-0.103, 0.088):
        m.hoop("silver", (0, 0, h), 0.0161, 0.0021, sides=24)
    m.pole("ebony", (0, 0, 0.137), (0, 0, LENGTH - 0.027), 0.0093, 0.005, sides=12)
    m.pole("warmred", (0, 0, LENGTH - 0.031), (0, 0, LENGTH), 0.006, 0.0043, sides=11)
    return m


def hold(t):
    at = CATCH + sheet_shift(t)
    at.z -= 0.189 * smooth(3.791, 4.461, t)
    free = smooth(4.491, 5.817, t)
    return at.lerp(Vector((0.316, -0.141, 0.946)), free), Quaternion(UP, 0.141 * free)


def point(t, yaw):
    # Rotate the wrist towards the point on the *stationary* chart even
    # as the waist turns. Carry the grip, not the tip, during the lift.
    sweep = smooth(7.437, 8.947, t) * (1 - smooth(9.447, 10.967, t))
    retreat = smooth(11.561, 13.631, t)
    at = MARK + Vector((0.29 * sweep, 0.017 * sweep, -0.263 * sweep))
    to_body = Quaternion(UP, -yaw)
    ray = at - GRIP
    direction = ray.normalized()
    hand = to_body @ (at - direction * LENGTH)
    lift = smooth(4.191, 6.681, t)
    amount = lift * (1 - retreat)
    waiting = Vector((-0.341, -0.23, 0.974 + 0.014 * sin(t * 1.831)))
    rest = Vector((-0.841, -0.121, -0.526)).normalized()
    axis = rest.lerp(to_body @ direction, amount).normalized()
    return waiting.lerp(hand, amount), UP.rotation_difference(axis)


def adjust_stance(hips, station):
    # Reorient the shoes in two small steps while turning back to the
    # audience. A planted sole never pivots under the moving upper body.
    for side in (-1, 1):
        feet, angles = [], []
        t0 = 11.313 if side < 0 else 11.991
        for t in DATES:
            f = smooth(t0, t0 + 0.657, t)
            angles.append(-(0.841 if side < 0 else 0.597) * f)
            feet.append(Vector((0, 0, 0.043 * sin(pi * f))))
        trousers(f"Lin | leg {side}", BASE, side, hips, feet, laced=True, station=station, turns=angles)


def presenter(rng):
    station = joint("Meeting | speaker mark", BASE, [(t, ZERO, (0, 0, pi)) for t in (0, END)])
    # This scale is constant and baked into the still. All exported
    # motion deltas, including those on the pointer, remain rigid.
    station.scale = (SCALE,) * 3
    board(station)
    hips, body, gaze = [], [], []
    right = []
    for t in DATES:
        turn = smooth(4.491, 6.071, t)
        address = smooth(10.671, 12.963, t)
        yaw = -0.57 * turn - 0.841 * address
        right.append(point(t, yaw))
        lift = smooth(0.417, 2.733, t)
        glance = smooth(3.591, 5.963, t)
        pitch = 0.417 - 0.481 * lift + 0.317 * glance - 0.203 * address + 0.031 * sin(2.13 * t)
        gaze.append((pitch, 0.014 * sin(2.617 * t), 0.321 - 1.193 * glance - 0.137 * address))
        body.append((Vector(), Euler((0, 0, yaw))))
        hips.append((Vector(), Quaternion(UP, -0.731 * address - 0.141 * turn)))

    def fit(name, base, neck):
        lin_face(name, base, neck, END, (0.38, 3.331, 5.613, 8.271, 11.097, 13.741))

    waist = head_and_torso("Lin", BASE, body, gaze, rng, "dyer", "agencyBlue", "fibre", portrait_fit=fit)
    bind(waist, station)
    adjust_stance(hips, station)
    for label, side, poses, tool in (
        ("Lin | pointer", -1, right, pointer()),
        ("Lin | hanger", 1, [hold(t) for t in DATES], None),
    ):
        palm = shaft_hand(label + " | grip", side, GRIP_WRIST)
        fist(label, BASE, side, poses, "dyer", waist, "agencyBlue", tool, ribbed=True, palm=palm)
