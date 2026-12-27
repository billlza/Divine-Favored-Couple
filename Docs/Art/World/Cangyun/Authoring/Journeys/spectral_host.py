"""The two halves of Qionghua's small world. Fit the cut against the
actual posed sword, then move both the ridges of soldiers and the cloud
volume along the same oblique separation plane.
"""

from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector
from arm_ik import UP
from garment import smooth
from geometry import Model
from movement import bind, FPS, joint
from piper import BREAK, END, ZERO

CENTRE = Vector((1.873, 11.157, 12.291))
LAUNCH = 201
WINGS = 3


def shroud(m, at, rng, near):
    """A lamellar skirt breaks into trailing, irregular strips of mist.
    The first rows retain their sash, rear ranks dissolve earlier.
    """
    phase = rng.random() * tau
    last = None
    columns = 18 if near else 11
    for k in range(10):
        u = k / 9
        w = 0.194 + 0.15 * u + 0.087 * u**2
        row = []
        for j in range(columns + 1):
            a = tau * (j % columns) / columns
            r = 1 + 0.063 * sin(5 * a + u + phase) + 0.214 * u**2 * sin(3 * a - 2.143 * u + phase)
            z = 0.944 - u * (1.106 + 0.287 * sin(5 * a + phase) + 0.116 * cos(7 * a + phase))
            p = at(w * r * cos(a) + 0.211 * u * u * sin(phase), w * 0.817 * r * sin(a) - 0.429 * u**2, z)
            row.append(m.mapped(p, j * 2 / columns, u))
        if last:
            m.band("blackSteel" if k < 3 else "ghostHem", row, last, smooth=True)
        last = row
    # A low crest of dark vapour moves with each rank. Form it in
    # three dimensions so it also occludes the trailing foot from below.
    last = None
    for k in range(10):
        t = k / 9
        a = -1.421 + 2.846 * t
        row = []
        for j in range(17):
            phi = tau * (j % 16) / 16
            rim = cos(a) * (1 + 0.139 * sin(5 * phi + phase + 2 * t) + 0.143 * cos(3 * phi - phase))
            x = 0.927 * rim * cos(phi) + 0.19 * sin(phase)
            y = 0.806 * rim * sin(phi) - 0.531
            z = -0.134 + 0.293 * sin(a) + 0.061 * sin(5 * phi + phase)
            row.append(m.mapped(at(x, y, z), 2 * j / 16, 0.263 + 0.704 * rim))
        if last:
            m.band("ghostHem", last, row, smooth=True)
        else:
            m.face("ghostHem", *reversed(row[:-1]))
        last = row
    m.face("ghostHem", *last[:-1])
    if near:
        # Foreground standards carry two tails of different lengths.
        for side in (-1, 1):
            m.cable(
                "warmred",
                [
                    at(side * 0.177, 0.041, 1.283),
                    at(side * 0.267, -0.124, 1.013),
                    at(side * 0.271, -0.42, 0.711),
                    at(side * 0.331, -0.691, 0.853),
                    at(side * 0.241, -0.91, 0.514 + side * 0.191),
                ],
                0.031,
                sides=6,
                end_radius=0.004,
            )


def soldier(m, p, sight, rng, scale, near):
    """A cuirass, two split skirts of lamellar armour, helmet and spear.
    Group by rank. The distant troops share the motion of a closer rank."""
    forward = Vector((sight.x - p.x, sight.y - p.y, 0)).normalized()
    right = UP.cross(forward)

    def at(x, y, z):
        return p + scale * (x * right + y * forward + z * UP)

    shroud(m, at, rng, near)
    m.put(
        "ink",
        at(0, 0, 0.766),
        UP,
        [(r * scale, h * scale) for r, h in ((0.247, 0), (0.17, 0.21), (0.235, 0.531), (0.114, 0.676))],
        sides=10,
    )
    m.pole("blackSteel", at(-0.293, 0, 1.276), at(0.296, 0, 1.276), 0.114 * scale, 0.126 * scale, sides=8)
    m.put(
        "charcoal",
        at(0, 0, 1.361),
        UP,
        [
            (r * scale, h * scale)
            for r, h in ((0.083, 0), (0.129, 0.133), (0.176, 0.211), (0.117, 0.286), (0.019, 0.37))
        ],
        sides=10,
    )
    m.pole("iron", at(-0.134, 0.112, 1.551), at(0.134, 0.112, 1.551), 0.026 * scale, sides=5)
    m.pole("sulphur", at(-0.067, 0.121, 1.499), at(0.067, 0.123, 1.499), 0.011 * scale, sides=5)
    end = at(0.326, 0.171, 1.141)
    tip = end + scale * (
        UP * rng.uniform(1.24, 1.619) + forward * rng.uniform(0.04, 0.417) + right * rng.uniform(-0.174, 0.041)
    )
    axis = (tip - end).normalized()
    m.pole("ebony", end - 1.019 * scale * axis, tip, 0.021 * scale, sides=5)
    m.put("blade", tip, axis, [(0.023 * scale, 0), (0.057 * scale, 0.073 * scale), (0.004, 0.389 * scale)], sides=5)
    m.pole("ink", at(0.27, 0, 1.29), end, 0.09 * scale, 0.063 * scale, sides=6)
    m.pole("ink", at(-0.263, 0, 1.29), at(-0.31, 0.093, 0.83), 0.095 * scale, 0.064 * scale, sides=6)
    if near:
        for j in range(4):
            h = 1.259 - 0.073 * j
            m.pole("blade", at(-0.159, 0.127, h), at(0.159, 0.127, h), 0.032 * scale, sides=6)
        for s in (-1, 1):
            m.pole(
                "blackSteel",
                at(0.245 * s, 0, 1.417),
                at(0.304 * s, 0.051, 1.207),
                0.147 * scale,
                0.112 * scale,
                sides=9,
            )
            m.pole(
                "bronze",
                at(0.041 * s, 0.049, 1.631),
                at(0.127 * s, 0.023, 1.768),
                0.024 * scale,
                0.005 * scale,
                sides=6,
            )
        m.cable(
            "warmred",
            [
                tip - axis * 0.032 * scale,
                tip - 0.093 * UP + 0.183 * right,
                tip - 0.173 * UP + 0.316 * right,
                tip - 0.266 * UP + 0.353 * right,
            ],
            0.037 * scale,
            end_radius=0.004,
            sides=5,
        )


def ranks(normal):
    rng = Random("The ranks inside Lingxi")
    # Keep a blade's width clear on both sides of the seam. The people in
    # front are visible in relief against a second and third, receding bank.
    skew = Vector((normal.x, normal.y, 0)).normalized()
    for wing in range(WINGS):
        groups = {s: Model(f"Host | {wing} | {s}") for s in (-1, 1)}
        for i in range(3):
            row = 3 * wing + i
            for j in range(-17, 18):
                x = 1.411 * j + (row % 2) * 0.654 + 1.739
                y = 8.937 + 2.314 * row - 0.163 * x + 0.517 * sin(0.411 * x + row * 0.63)
                z = (
                    6.442
                    + 0.849 * row
                    + 0.0083 * (x - 1.74) ** 2
                    + 0.273 * sin(1.117 * j)
                    + rng.uniform(-0.13, 0.13)
                )
                centre = Vector((x, y, z))
                zone = (centre + UP * 0.913 - CENTRE).dot(normal)
                if abs(zone) < 0.621 or (abs(j) > 13 and rng.random() < 0.236):
                    continue
                m = groups[1 if zone > 0 else -1]
                soldier(m, centre, Vector((-3.07, -4.71, 2.143)), rng, rng.uniform(0.871, 1.13), row < 3)
        for side, m in groups.items():
            keys = []
            peak = BREAK + 0.033 * wing
            for i in range(round(END * FPS) + 1):
                t = i / FPS
                march = smooth(2.413 + 0.347 * wing, peak, t)
                part = smooth(peak, peak + 1.31, t)
                scatter = smooth(peak + 0.351, peak + 3.139, t)
                roll = 0.031 * sin(t * 2.138 + wing + 0.619 * side)
                p = Vector(
                    (0.087 * sin(t * 2.711), 3.114 * (1 - march), 0.14 * sin(t * 1.951 + wing) + 1.19 * (1 - march))
                )
                p += side * skew * (8.31 * part + 6.394 * scatter) + UP * (2.173 * part + 5.17 * scatter)
                keys.append((t, p, (0.057 * scatter, side * 0.071 * scatter, roll + side * 0.117 * part)))
            drift = joint(
                f"Host | divide {wing}.{side}",
                CENTRE,
                keys,
                appearance=(2.241 + wing * 0.614, 4.29 + 0.531 * wing, 9.354 + 0.271 * wing, 11.173 + 0.419 * wing),
            )
            bind(m.build(), drift)


def cutting_edge(blade):
    """The bright edge is swept through successive 24 Hz blade positions.
    The spark leaving the tip reaches the break in exactly six frames.
    """
    scene = bpy.context.scene

    def points(frame):
        scene.frame_set(frame + 1)
        coords = blade.data.vertices
        hilt = sum((blade.matrix_world @ v.co for v in coords[24:48]), Vector()) / 24
        tip = sum((blade.matrix_world @ v.co for v in coords[-10:]), Vector()) / 10
        return hilt, tip

    track = {k: points(k) for k in range(195, 208)}
    scene.frame_set(scene["chapter_still"])
    origin = track[LAUNCH][1]
    axis = (CENTRE - origin).normalized()
    # Project the edge's travel perpendicular to the forward wave.
    tangent = track[LAUNCH + 1][1] - track[LAUNCH - 1][1]
    normal = axis.cross(tangent).normalized()
    diagonal = normal.cross(axis)
    if normal.length < 0.99 or abs(normal.z) > 0.958:
        raise ValueError("The blade and the wave must define a stable oblique plane")
    scene["cut_plane"] = [*normal, BREAK]
    for k in range(197, 207):
        m = Model(f"Afterimage | {k}")

        def contour(j, u):
            # Local cubic Hermite curves through the actual blade poses.
            # Consecutive arcs share a tangent as well as a common endpoint.
            f = (1.0, 0.951, 0.916)[j]

            def edge(index):
                hilt, tip = track[index]
                return hilt.lerp(tip, f)

            a, b = edge(k - 1), edge(k)
            left = 0.5 * (b - edge(k - 2))
            right = 0.5 * (edge(k + 1) - a)
            return a.lerp(b, u * u * (3 - 2 * u)) + u * (1 - u) * ((1 - u) * left - u * right)

        # Only one swept blade. The quiet edge tapers off radially and
        # temporally in the fragment pass, without three parallel rails.
        previous = None
        for i in range(15):
            u = i / 14
            tip = contour(0, u)
            line = contour(2, u) - tip
            row = []
            for v in (0.0, 0.051, 0.113, 0.237, 0.451, 0.74, 1.0):
                p = tip + v * line + 0.0074 * v * (1 - v) * normal
                row.append(m.mapped(p, (k - 1 + u) / FPS, v))
            if previous:
                m.band("swordTrace", previous, row, smooth=True)
            previous = row
        # Feather the outside of the arc with short spun filaments. Use
        # a single track for the segment and its highlights.
        for j in range(7):
            first = (0.1137 * j) % 1
            span = 0.091 + 0.027 * (j % 3)
            path = [
                contour(0, first + i * span / 6)
                + normal * (0.0042 * j + 0.0061 * sin(i * 0.317 + j))
                + axis * (0.0049 * j)
                for i in range(7)
            ]
            m.cable("afterglow", path, 0.0029, end_radius=0.00063, sides=5)
        stamp = k / FPS
        keys = [(0, ZERO, ZERO), (stamp, ZERO, ZERO), (stamp + 0.19, 0.007 * axis, ZERO), (END, 0.007 * axis, ZERO)]
        bind(
            m.build(),
            joint(
                f"Blade trace | {k}",
                track[k][1],
                keys,
                appearance=(stamp - 0.041, stamp, stamp + 0.037, stamp + 0.19),
            ),
        )
    # Successive fronts grow from one sword length to the width of the bank.
    for j, size in enumerate((0.863, 2.736, 6.741, 12.23)):
        front = Model(f"Blade | wave {j}")
        for k in range(3):
            points = []
            for i in range(43):
                u = i / 21 - 1
                shape = 0.317 * u * u + 0.056 * k
                points.append(origin + size * (u * diagonal - shape * axis) + 0.023 * k * normal)
            front.cable(
                ("strikeCold", "silverline", "afterglow")[k],
                points,
                (0.007 + 0.0037 * size) / (k + 1),
                sides=8,
                end_radius=0.0081,
            )
        start = LAUNCH / FPS
        arrival = BREAK
        travel = CENTRE - origin
        begin = start + 0.063 * j
        # The finite fronts are drawn and shadow-tested at their physical
        # location even on either side of their visibility intervals.
        # Keep each one on its section of the ray, including while hidden.
        keys = []
        for i in range(1 + round(END * FPS)):
            t = i / FPS
            at = max(start + j / 16, min(t, begin + 0.31))
            keys.append((t, travel * ((at - start) / (arrival - start)), ZERO))
        bind(
            front.build(),
            joint(
                f"Wave | {j}",
                origin,
                keys,
                appearance=(begin, begin + 0.031, begin + 0.071, begin + (0.093 if j < 3 else 0.29)),
            ),
        )
    return normal
