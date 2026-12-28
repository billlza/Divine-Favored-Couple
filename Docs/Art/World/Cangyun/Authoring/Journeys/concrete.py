"""A real open hole in a non-load-bearing test slab. All nine prisms
are cut from the matching boundary and exist on the frame before impact.
No visibility substitution or second wall is involved.
"""

from math import atan2, cos, pi, sin, sqrt, tau
from random import Random

from mathutils import Euler, Vector

from brief_chart import FLOOR
from felines import rigid
from garment import smooth
from geometry import Model
from movement import FPS, joint
from trial_punch import END

# First contact measured on the leading knuckle, three film ticks
# before maximum extension. There are 0.36 mm between the surfaces.
CONTACT = 75 / FPS
FRONT = 4.653
DEPTH = 0.081
CENTRE = Vector((FRONT + DEPTH / 2, 3.967, 6.157))
WIDTH = 3.47
BASE = FLOOR - CENTRE.z
CROWN = BASE + 2.93
GRAVITY = 9.81
N = 3


def rim():
    """Sharp fracture, keeping all four outer corners on the fan."""
    corners = {atan2(h, w) % tau for h in (BASE, CROWN) for w in (-WIDTH / 2, WIDTH / 2)}
    angles = sorted(corners | {i * tau / 32 for i in range(32)})
    rng = Random("cast concrete breach")
    edge = []
    outer = []
    for a in angles:
        y, z = cos(a), sin(a)
        amp = 0.193 + 0.021 * sin(3 * a + 0.23) + rng.uniform(-0.037, 0.043)
        edge.append(Vector((amp * y, amp * z * 0.893)))
        reach = min(WIDTH / 2 / max(0.00001, abs(y)), (CROWN if z > 0 else -BASE) / max(0.00001, abs(z)))
        outer.append(Vector((y * reach, z * reach)))
    return edge, outer


def sides(m, ring):
    return [[m.point(CENTRE + Vector((s * DEPTH * 0.5, p.x, p.y))) for p in ring] for s in (-1, 1)]


def wall():
    m = Model("Practice | slab")
    inside, outside = rim()
    front, back = sides(m, inside)
    left, right = sides(m, outside)
    for i in range(len(inside)):
        m.face("formwork", front[i - 1], front[i], left[i], left[i - 1])
        m.face("formwork", right[i - 1], right[i], back[i], back[i - 1])
        m.face("coal", front[i - 1], back[i - 1], back[i], front[i])
    m.join("cement", left, right)
    m.build()


def split(polygon, a, b):
    """Clip a cell to the half-plane containing generator a."""
    normal = (b - a).normalized()
    # Inset the fracture bisectors by 0.11 mm each. Shrinking individual
    # concave cells about their seeds can push a corner outside the bore.
    middle = (a + b) / 2 - 0.00011 * normal
    result = []
    for k, p in enumerate(polygon):
        q = polygon[k - 1]
        start = (q - middle).dot(normal)
        stop = (p - middle).dot(normal)
        if (start < 0) != (stop < 0):
            result.append(q.lerp(p, start / (start - stop)))
        if stop < 0:
            result.append(p)
    return result


def pieces():
    rng = Random("fractured infill")
    marks = [
        Vector((x * 0.114 + rng.uniform(-0.023, 0.023), z * 0.097 + rng.uniform(-0.017, 0.017)))
        for z in (-1, 0, 1)
        for x in (-1, 0, 1)
    ]
    edge, _ = rim()
    # The rim is star shaped, so contract only along the radial fan.
    boundary = [p * 0.9981 for p in edge]
    for i, focus in enumerate(marks):
        p = boundary
        for j, other in enumerate(marks):
            if i != j:
                p = split(p, focus, other)
        if len(p) < 3:
            raise ValueError(f"Missing Voronoi cell {i}")
        yield p


def path(index, pivot):
    row, col = divmod(index, N)
    # Give adjoining courses different normal velocities. The pieces leave
    # the skin of the wall before the tangential separation and tumble.
    speed = 2.417 + row * 1.031 + (0.163, -0.137, 0.047)[col]
    side = (col - 1) * 1.137 + (0.031, -0.091, 0.137)[row]
    lift = (row - 1) * 0.317 + 0.073 * (col - 1)
    height = pivot.z - FLOOR - DEPTH * 0.5 - 0.00037
    flight = (lift + sqrt(lift * lift + 2 * GRAVITY * height)) / GRAVITY
    # The flat face lands parallel to the floor. End the contact on
    # an authored tick, including a short lower-energy rebound and skid.
    fall = round(flight * FPS) / FPS
    lift = (0.5 * GRAVITY * fall**2 - height) / fall
    skid = 0.231 + index * 0.011
    bounce = 3 / FPS if row == 0 else 4 / FPS
    turn = 1 if (row + col) % 2 else -1
    result = []
    for i in range(round(END * FPS) + 1):
        t = max(0, i / FPS - CONTACT)
        elapsed = max(0, t - fall)
        u = min(1, elapsed / skid)
        travel = min(t, fall) + skid * (u - 0.5 * u * u)
        z = (
            lift * t - 0.5 * GRAVITY * t * t
            if t < fall
            else -height + 0.5 * GRAVITY * elapsed * max(0, bounce - elapsed)
        )
        # At the first tick the plugs translate along the punch normal.
        if 0 < t < 0.091:
            z *= smooth(1 / FPS, 0.097, t)
        f = smooth(0.147, fall - 0.041, t)
        turn_z = (0.417 * col - 0.317 * row - 0.21) * f + 0.079 * turn * u
        result.append(
            (i / FPS, (speed * travel, side * max(0, travel - 1 / FPS), z), (0, turn * 0.5 * pi * f, turn_z))
        )
    return result


def pinholes():
    """Tie-rod sockets, board joints and tiny casting voids on both faces."""
    rng = Random("shuttering")
    m = Model("Practice | casting marks")
    for sign, x in ((-1, FRONT), (1, FRONT + DEPTH)):
        for k in range(5):
            y = CENTRE.y + (k - 2) * 0.719
            for h in (0.317, 1.787, 2.673):
                for key, r, offset in (
                    ("concrete", 0.028, 0.00093),
                    ("cement", 0.019, 0.00139),
                    ("coal", 0.012, 0.00183),
                ):
                    m.pole(key, (x, y, FLOOR + h), (x + sign * offset, y, FLOOR + h), r, sides=17)
            if k < 4:
                a = x + sign * 0.00033
                m.box("cement", (a, y + 0.36, FLOOR + 1.46), (0.00063, 0.00191, 2.903))
        for k in range(717):
            y = rng.uniform(-1.71, 1.71)
            z = rng.uniform(BASE + 0.01, CROWN - 0.02)
            if (y * y + z * z) < 0.27**2:
                continue
            r = rng.uniform(0.00071, 0.00341)
            h = z + CENTRE.z
            y += CENTRE.y
            m.pole(
                rng.choice(("cement", "concrete", "coal")),
                (x, y, h),
                (x + sign * 0.00079, y, h),
                r,
                r * 0.77,
                sides=5,
            )
    m.build()


def radial_cracks(*, settled=False):
    """Trace staggered fissures away from the failed edge. The undamaged
    face has no radial marks, even at minimum playback speed."""
    edge, _ = rim()
    rng = Random("hairline fracture")
    for side, x in ((-1, FRONT - 0.00061), (1, FRONT + DEPTH + 0.00061)):
        m = Model(f"Practice | cracks {side:+}")

        def fissure(d, start, span, radius, turn, *, x=x, m=m):
            n = Vector((-d.y, d.x))
            path = []
            for k in range(9):
                u = k / 8
                p = start + d * span * u + n * span * (turn * u * u + rng.uniform(-0.063, 0.063) * min(k, 1))
                path.append((x, CENTRE.y + p.x, CENTRE.z + p.y))
            m.cable("coal", path, radius, end_radius=0.00031, sides=5)
            return path

        for i in (1, 4, 7, 10, 14, 17, 19, 23, 26, 30):
            start = edge[i]
            d = start.normalized()
            path = fissure(
                d, start, rng.uniform(0.24, 0.711), rng.uniform(0.0019, 0.00371), rng.uniform(-0.37, 0.317)
            )
            for step in range(1, 7, 2):
                p = Vector((path[step][1] - CENTRE.y, path[step][2] - CENTRE.z))
                a = atan2(d.y, d.x) + rng.choice((-1, 1)) * rng.uniform(0.417, 1.3)
                fissure(Vector((cos(a), sin(a))), p, rng.uniform(0.043, 0.183), 0.00137, 0.11)
        if settled:
            m.build()
            continue
        fixed = joint(
            f"Practice | rupture {side:+}",
            CENTRE,
            [(t, (0, 0, 0), (0, 0, 0)) for t in (0, END)],
            appearance=(CONTACT, CONTACT + 1 / FPS, END, END),
        )
        rigid(m, (0, 0, 0), 0, 1, fixed)


def break_wall(*, settled=False):
    """For a later visit, freeze the same nine pieces at their last
    simulated transforms. No second fracture or playback clock."""
    wall()
    pinholes()
    radial_cracks(settled=settled)
    for i, cell in enumerate(pieces()):
        name = f"Practice | plug {i}"
        m = Model(name)
        front, back = sides(m, cell)
        m.face("formwork", *reversed(front))
        m.face("formwork", *back)
        m.join("coal", front, back)
        offset = sum(cell, Vector((0, 0))) / len(cell)
        pivot = CENTRE + Vector((0, offset.x, offset.y))
        keys = path(i, pivot)
        if settled:
            _, delta, attitude = keys[-1]
            rotation = Euler(attitude).to_matrix()
            m.points = [tuple(pivot + Vector(delta) + rotation @ (Vector(p) - pivot)) for p in m.points]
            m.build()
        else:
            action = joint(f"Practice | blow {i}", pivot, keys)
            rigid(m, (0, 0, 0), 0, 1, action)
