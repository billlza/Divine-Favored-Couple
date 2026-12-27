"""Modern chapter outfits, worn over the shared face and wrist studies.
All attachment points are in the same local frame, facing down the Y axis.
"""

from math import cos, sin, pi, tau
from mathutils import Vector

from company import face, hand, sew, support_hand
from geometry import Model


def tube(m, key, sections, *, sides=19):
    """Seamed trouser or sleeve taper, with rings perpendicular to its tangent."""
    path = [Vector(point) for point, _ in sections]
    rings = []
    across = Vector((1, 0, 0))
    for i, (pt, (_, radius)) in enumerate(zip(path, sections)):
        tangent = (path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]).normalized()
        normal = tangent.cross(across).normalized()
        across = normal.cross(tangent)
        row = []
        for j in range(sides):
            a = tau * j / sides
            dr = radius * (1 + 0.041 * sin(5 * a + i * 0.47) + 0.023 * sin(9 * a - i * 0.76))
            row.append(pt + (cos(a) * across + sin(a) * normal) * dr)
        rings.append(row)
    sew(m, key, rings, ends=True)


def cut(m, role, coat, trim, drop):
    """Shoulder yoke, folded lapels, piping, breast welt, collar and fastening."""
    scale = 1.074 if role == "porter" else 0.938
    outlines = []
    for z, w, d in (
        (0.797, 0.201, 0.132),
        (0.831, 0.202, 0.133),
        (0.914, 0.191, 0.129),
        (1.017, 0.154, 0.11),
        (1.13, 0.165, 0.114),
        (1.23, 0.184, 0.128),
        (1.324, 0.203, 0.117),
        (1.379, 0.198, 0.101),
        (1.411, 0.145, 0.079),
        (1.434, 0.071, 0.06),
    ):

        def contour(a):
            fold = 0.0036 * cos(12 * a - 5 * z) + 0.0023 * sin(7 * a + 3 * z)
            return ((w + fold) * scale * sin(a), -(d + fold) * cos(a), z - drop + 0.007 * cos(4 * a))

        outlines.append([contour(j * tau / 36) for j in range(36)])
    sew(m, coat, outlines, ends=True)
    m.pole("skin", (0, -0.014, 1.39 - drop), (0, -0.028, 1.506 - drop), 0.059, 0.054, 16)
    m.cushion("linen", (0, -0.086, 1.326 - drop), (0.079, 0.051, 0.112), loops=8, sides=13)
    for s in (-1, 1):
        lapels = []
        for x, y, z, w in (
            (0.046, -0.066, 1.448, 0.027),
            (0.064, -0.125, 1.374, 0.046),
            (0.053, -0.134, 1.332, 0.028),
            (0.052, -0.137, 1.32, 0.057),
            (0.028, -0.142, 1.235, 0.029),
            (0.001, -0.127, 1.127, 0.003),
        ):
            lapels.append([(s * x, y - 0.009, z - drop), (s * (x + w), y + 0.006, z - drop - 0.011)])
        # Orient both facing triangles towards the exterior, away from
        # the shirt. Keep the overlap at the fastening below the V.
        if s > 0:
            lapels = [row[::-1] for row in lapels]
        sew(m, trim, lapels, closed=False)
        m.cable(
            trim,
            [
                (s * 0.057, -0.099, 1.443 - drop),
                (s * 0.029, -0.133, 1.383 - drop),
                (s * 0.016, -0.143, 1.354 - drop),
            ],
            0.0083,
            end_radius=0.004,
        )
        m.cable(trim, [(s * 0.099, -0.111, 0.989 - drop), (s * 0.177, -0.071, 0.943 - drop)], 0.005)
    m.cable("fibre", [(0.084, -0.121, 1.25 - drop), (0.161, -0.067, 1.26 - drop)], 0.0054)
    for h in (1.12, 1.044, 0.968):
        m.cushion(
            "ink", (0.003, -0.118 - 0.019 * abs(h - 1.01) * 7, h - drop), (0.0098, 0.0051, 0.0098), loops=4, sides=9
        )


def chain(m, drop):
    """Individually interlocked oval links hanging from the collar."""
    for j in range(33):
        t = pi * (j / 32 - 0.5)
        u = 0.151 * sin(t)
        v = -0.046 - 0.132 * cos(t)
        z = 1.421 - 0.247 * cos(t) ** 2 - drop
        tangent = Vector((0.151 * cos(t), 0.132 * sin(t), 0.494 * cos(t) * sin(t))).normalized()
        lateral = Vector((0, 1, 0)).cross(tangent).normalized()
        depth = tangent.cross(lateral)
        turn = 0.39 + pi * 0.5 * (j % 2)
        across = cos(turn) * lateral + sin(turn) * depth
        ring = [
            Vector((u, v, z)) + 0.0214 * cos(a) * tangent + 0.0127 * sin(a) * across
            for a in (tau * h / 14 for h in range(14))
        ]
        m.cable("gold", ring, 0.00481, sides=7, closed=True)
    for s in (-1, 1):
        m.cushion(
            "slateGlass", (0.035 * s, -0.128, 1.562 - drop), (0.033, 0.006, 0.022), sides=19, loops=7, yaw=0.15 * s
        )
        m.rim("gold", (0.035 * s, -0.128, 1.562 - drop), 0.033, 0.00169, width=0.707, angle=0.15 * s, sides=21)
        m.cable(
            "ink",
            [
                (0.067 * s, -0.125, 1.571 - drop),
                (0.084 * s, -0.087, 1.571 - drop),
                (0.084 * s, -0.021, 1.569 - drop),
                (0.078 * s, 0.003, 1.554 - drop),
            ],
            0.0022,
        )
    m.cable(
        "gold", [(-0.011, -0.136, 1.573 - drop), (0, -0.139, 1.576 - drop), (0.011, -0.136, 1.573 - drop)], 0.0021
    )


def person(
    label,
    xyz,
    yaw,
    rng,
    *,
    coat="indigo",
    trim="vinyl",
    role="porter",
    seated=False,
    pose="idle",
    finery=False,
    height=1.69,
    neck=None,
    arms=None,
):
    m, portrait = Model(label), Model(label + " | face")
    drop = 0.409 if seated else 0.0
    crown = Model(label + " | hair") if neck else m
    arms = arms or {}
    if not set(arms).issubset({-1, 1}):
        raise ValueError(f"{label}: invalid articulated shoulder")
    pieces = {s: Model(f"{label} | arm {s:+}") for s in arms}
    face(crown, role, portrait, 1.568 - drop, rng, topknot=False)
    if role != "porter":
        crown.cable(
            "hair",
            [
                (0, 0.064, 1.612 - drop),
                (0, 0.114, 1.568 - drop),
                (0.018, 0.109, 1.473 - drop),
                (0.045, 0.112, 1.361 - drop),
                (0.048, 0.12, 1.268 - drop),
            ],
            0.039,
            sides=11,
            end_radius=0.015,
        )
        crown.hoop("ink", (0, 0.111, 1.543 - drop), 0.041, 0.005)
    cut(m, role, coat, trim, drop)
    for side in (-1, 1):
        shift = 0.035 * side
        knee = Vector((side * 0.134, -0.431 if seated else -0.049 + shift, 0.481))
        ankle = Vector((side * 0.141, -0.467 if seated else 0.047 + shift, 0.102))
        hip = Vector((side * 0.092, 0, 0.883 - drop))
        leg = [
            (hip, 0.108),
            (hip.lerp(knee, 0.44), 0.108),
            (hip.lerp(knee, 0.87), 0.089),
            (knee, 0.086),
            (knee.lerp(ankle, 0.144), 0.081),
            (knee.lerp(ankle, 0.38), 0.08),
            (knee.lerp(ankle, 0.71), 0.066),
            (knee.lerp(ankle, 0.94), 0.064),
            (ankle, 0.068),
        ]
        tube(m, "vinyl", leg)
        for h, w, key in ((0.027, 0.024, "ink"), (0.064, 0.048, "slateGlass")):
            m.cushion(key, (ankle.x + 0.018 * side, ankle.y - 0.058, h), (0.066, 0.147, w), yaw=0.136 * side)
        m.cushion("ink", (ankle.x, ankle.y, 0.104), (0.059, 0.079, 0.056))
        shoulder = Vector((side * 0.196, 0, 1.338 - drop))
        elbow = Vector((side * 0.243, -0.024, 1.056 - drop))
        wrist = Vector((side * 0.237, -0.128, 0.833 - drop))
        if finery and side == -1:
            elbow = Vector((-0.254, -0.032, 1.076))
            wrist = Vector((-0.138, -0.21, 1.184))
        elif finery:
            elbow = Vector((0.268, 0.084, 1.051))
            wrist = Vector((0.203, -0.026, 0.872))
        elif pose == "at_gate" and side == 1:
            elbow = Vector((0.302, 0.006, 1.078))
            wrist = Vector((0.414, -0.04, 0.854))
        elif seated or pose == "writing" or (pose == "raised" and side == 1):
            elbow = Vector((side * 0.241, -0.076, 1.057 - drop))
            wrist = Vector((side * 0.142, -0.317, 1.049 - drop))
            if pose == "raised" and side == 1:
                wrist = Vector((0.083, -0.324, 1.215 - drop))
        braced = seated and pose == "brace" and side == 1
        if braced:
            elbow, wrist, vertical, _ = support_hand()
        sleeve = pieces.get(side, m)
        tube(
            sleeve,
            coat,
            [
                (shoulder + Vector((-side * 0.035, 0, 0.043)), 0.047),
                (shoulder, 0.082),
                (shoulder.lerp(elbow, 0.62), 0.077),
                (elbow, 0.071),
                (elbow.lerp(wrist, 0.21), 0.075),
                (elbow.lerp(wrist, 0.55), 0.064),
                (elbow.lerp(wrist, 0.944), 0.054),
            ],
        )
        axis = (wrist - elbow).normalized()
        sleeve.pole("linen", wrist - axis * 0.024, wrist, 0.049, 0.047, 13)
        turn = 0.338 * side if seated or pose == "raised" else 1.12 * side
        hand(
            sleeve,
            role,
            wrist,
            axis,
            vertical if braced else (cos(turn), sin(turn), 0),
            side,
            gesture="brace" if braced else ("grip" if pose == "vigil" and side == 1 else None),
        )
    if finery:
        chain(m, drop)
    rigged = {pieces[s]: bone for s, bone in arms.items()}
    if neck:
        rigged.update({portrait: neck, crown: neck})
    for part in dict.fromkeys((m, portrait, *rigged)):
        obj = part.build()
        obj.location = xyz
        obj.rotation_euler.z = yaw
        obj.scale = (height / 1.69,) * 3
        if part in rigged:
            from movement import bind

            bind(obj, rigged[part])
