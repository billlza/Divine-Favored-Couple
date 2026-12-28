"""Modern chapter outfits, worn over the shared face and wrist studies.
All attachment points are in the same local frame, facing down the Y axis.
"""

from math import cos, sin, pi, tau
from mathutils import Vector
from mathutils.bvhtree import BVHTree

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


def windbreaker(m, outlines, coat, trim, drop):
    """Route the zipper, placket, waist tabs and pockets directly on the
    tailored shell. The back of the hood hangs between the shoulder blades.
    """
    for j in (-1, 1):
        path = [(row[0][0] + j * 0.014, row[0][1] - 0.006, row[0][2]) for row in outlines]
        m.cable(trim, path, 0.0067, sides=6)
        for start in (2, 14):
            seam = []
            for row in outlines[3:-1]:
                x, y, h = row[(j * start) % len(row)]
                seam.append((x * 1.018, 1.018 * y, h))
            m.cable(trim, seam, 0.00273, sides=5)
        vent = []
        for idx, col in ((1, 5), (2, 4), (3, 3), (4, 3)):
            x, y, h = outlines[idx][j * col]
            vent.append((x * 1.041, y * 1.04, h))
        m.cable(trim, vent, 0.0091, end_radius=0.0057, sides=6)
        m.cable("silver", [(x, y - 0.009, z) for x, y, z in vent], 0.0018, sides=5)
    m.cable("silver", [(row[0][0], row[0][1] - 0.006, row[0][2]) for row in outlines], 0.0043, sides=6)
    for row in (outlines[1], outlines[5], outlines[7]):
        m.cable(trim, [(x * 1.01, y * 1.013, h - 0.007) for x, y, h in row], 0.0041, sides=5, closed=True)
    rows = []
    for f in range(12):
        row = []
        v = f / 11
        for i in range(37):
            a = 2 * pi * i / 36
            t = 1 - cos(a)
            x = (0.093 + 0.053 * v) * sin(a)
            y = (0.079 + 0.047 * v) * -cos(a) + 0.061 * v
            z = 1.459 - drop - 0.021 * v - 0.097 * t * v + 0.009 * sin(7 * a + 4 * v) * v
            row.append((x, y, z))
        rows.append(row[:-1])
    sew(m, coat, rows)
    m.cable(trim, rows[-1], 0.0067, sides=8, closed=True)
    m.box("silver", (0, -0.119, 1.387 - drop), (0.01, 0.012, 0.044))
    for s in (-1, 1):
        m.cable(
            "ink",
            [
                (s * 0.034, -0.081, 1.447 - drop),
                (s * 0.047, -0.136, 1.364 - drop),
                (s * 0.067, -0.147, 1.312 - drop),
                (s * 0.069, -0.137, 1.261 - drop),
            ],
            0.0033,
            sides=6,
        )


def cut(m, role, coat, trim, drop, *, eased=False, hood=False, neck_tube=True, tailored=False):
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
        if eased:
            hem = max(0, min(1, (1.039 - z) / 0.147))
            w += 0.041 * hem
            d += 0.045 * hem

        def contour(a):
            fold = 0.0036 * cos(12 * a - 5 * z) + 0.0023 * sin(7 * a + 3 * z)
            return ((w + fold) * scale * sin(a), -(d + fold) * cos(a), z - drop + 0.007 * cos(4 * a))

        outlines.append([contour(j * tau / 36) for j in range(36)])
    sew(m, coat, outlines, ends=True)
    if neck_tube:
        m.pole("skin", (0, -0.014, 1.39 - drop), (0, -0.028, 1.506 - drop), 0.059, 0.054, 16)
    else:
        # The fitted portrait includes its own throat and nape. An extra
        # flat-ended cylinder would show through on a backward nod.
        m.lathe(coat, (0, -0.007, 1.417 - drop),
                ((0.086, 0), (0.075, 0.025), (0.073, 0.035),
                 (0.068, 0.036), (0.063, 0.023), (0.068, 0.0)),
                sides=44, oval=0.919, closed=True)
    if hood:
        windbreaker(m, outlines, coat, trim, drop)
        return
    if tailored:
        from shirt_front import suit

        if drop:
            raise ValueError("A fitted shirt requires an upright jacket")
        suit(m, outlines, coat)
        return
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


def head_study(crown, portrait, role, rng, drop):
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


def shoe(m, ankle, side):
    for h, w, key in ((0.027, 0.024, "ink"), (0.064, 0.048, "slateGlass")):
        m.cushion(key, (ankle.x + 0.018 * side, ankle.y - 0.058, h), (0.066, 0.147, w), yaw=0.136 * side)
    m.cushion("ink", (ankle.x, ankle.y, 0.104), (0.059, 0.079, 0.056))
    # The centre of the actual lowest section, before scale and yaw.
    return (ankle.x + 0.018 * side, ankle.y - 0.058, 0.003, 0.136 * side)


def laced_shoe(m, ankle, side):
    """Tapered toe, edge of the sole and a laced tongue under the trouser cuff."""
    sole = Vector((ankle.x + 0.018 * side, ankle.y - 0.058, 0))
    angle = 0.136 * side

    def point(x, y, z):
        return sole + Vector((x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle), z))

    rings = []
    for z, w, d, a in (
        (0.003, 0.056, 0.132, 0),
        (0.009, 0.061, 0.143, 0),
        (0.026, 0.063, 0.144, 0),
        (0.033, 0.062, 0.142, 0),
        (0.047, 0.062, 0.14, 0),
        (0.061, 0.059, 0.133, 0.005),
        (0.073, 0.057, 0.116, 0.019),
        (0.093, 0.054, 0.094, 0.036),
        (0.114, 0.051, 0.08, 0.049),
        (0.13, 0.05, 0.064, 0.054),
    ):
        row = []
        for i in range(26):
            f = i * tau / 26
            row.append(point(w * sin(f) * (1 + 0.099 * cos(f)), -d * cos(f) + a, z))
        rings.append(row)
    sew(m, "ink", rings[:4], ends=True)
    sew(m, "vinyl", rings[3:], ends=True)
    for i in (2, 4):
        m.cable("iron", rings[i], 0.0027, sides=6, closed=True)
    for step in range(5):
        y = -0.069 + 0.0147 * step
        z = 0.086 + 0.0077 * step
        for s in (-1, 1):
            m.cable(
                "ink",
                [
                    point(0.033 * s, y, z - 0.013),
                    point(0, y + 0.004, z + 0.001),
                    point(-0.032 * s, y + 0.011, z - 0.007),
                ],
                0.0024,
                sides=5,
            )
            m.cushion("iron", point(0.029 * s, y, z - 0.009), (0.004, 0.004, 0.0031), sides=7, loops=4)
    return (sole.x, sole.y, 0.003, angle)


def settle_hand(m, faces, role, side, elbow, wrist):
    """Find the supporting knee after the cloth taper and folds have been sewn."""
    surface = BVHTree.FromPolygons(m.points, faces)
    for _ in range(14):
        palm = Model("Palm fitting")
        hand(palm, role, wrist, (wrist - elbow).normalized(), (1, 0, 0), side, gesture="rest")
        distance = 0.311
        for p in palm.points:
            hit = surface.ray_cast(Vector(p) + Vector((0, 0, 0.1)), (0, 0, -1), distance)
            if hit[0] is not None:
                distance = hit[3]
        if distance >= 0.311:
            raise ValueError("No support below seated hand")
        adjustment = distance - 0.102
        if abs(adjustment) < 0.00013:
            return wrist
        wrist.z -= adjustment * 0.65
    raise ValueError("Seated hand did not settle")


def stationary_leg(m, side, drop, *, seated=False, laced=False):
    """Share the resting trouser and shoe between portraits and moving torsos."""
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
    leg_start = len(m.faces)
    tube(m, "tailoredWool" if laced else "vinyl", leg)
    knee_faces = m.faces[leg_start:]
    if laced:
        tube(
            m,
            "tailoredWool",
            [
                (ankle + Vector((0, 0, h)), r)
                for h, r in ((0.073, 0.068), (0.053, 0.071), (0.037, 0.064), (0.023, 0.071), (0.017, 0.07))
            ],
        )
    footwear = laced_shoe if laced else shoe
    return knee_faces, footwear(m, ankle, side)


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
    eased=False,
    hood=False,
    look=None,
    seated_fit=None,
    standing_fit=None,
):
    if standing_fit is not None and (seated or look is not None or neck or height != 1.69):
        raise ValueError(f"{label}: incompatible standing portrait")
    if seated_fit is not None and look is None:
        raise ValueError(f"{label}: seated portrait without a look direction")
    m, portrait = Model(label), Model(label + " | face")
    drop = 0.409 if seated else 0.0
    crown = Model(label + " | hair") if neck else m
    arms = arms or {}
    if not set(arms).issubset({-1, 1}):
        raise ValueError(f"{label}: invalid articulated shoulder")
    pieces = {s: Model(f"{label} | arm {s:+}") for s in arms}
    if standing_fit is not None:
        standing_fit(label, role, xyz, yaw)
    elif look is None:
        head_study(crown, portrait, role, rng, drop)
    else:
        from street_portrait import seated_head

        if neck or role != "porter" or not seated or height != 1.69:
            raise ValueError("Invalid seated portrait")
        fit = seated_fit or seated_head
        fit(label, xyz, yaw, drop, look, glazed=not hood)
    cut(m, role, coat, trim, drop, eased=eased, hood=hood)
    soles = []
    for side in (-1, 1):
        knee_faces, markers = stationary_leg(m, side, drop, seated=seated, laced=pose == "at_rest")
        soles.extend(markers)
        shoulder = Vector((side * 0.196, 0, 1.338 - drop))
        elbow = Vector((side * 0.243, -0.024, 1.056 - drop))
        wrist = Vector((side * 0.237, -0.128, 0.833 - drop))
        if finery and side == -1:
            elbow = Vector((-0.254, -0.032, 1.076))
            wrist = Vector((-0.138, -0.21, 1.184))
        elif finery:
            elbow = Vector((0.268, 0.084, 1.051))
            wrist = Vector((0.203, -0.026, 0.872))
        elif eased and pose == "waiting":
            elbow = Vector((side * 0.269, -0.008, 1.073))
            wrist = Vector((side * 0.177, -0.23, 1.004))
        elif pose == "at_gate" and side == 1:
            elbow = Vector((0.302, 0.006, 1.078))
            wrist = Vector((0.414, -0.04, 0.854))
        elif seated and pose == "at_rest":
            elbow = Vector((side * 0.226, -0.071, 0.664))
            wrist = settle_hand(m, knee_faces, role, side, elbow, Vector((side * 0.141, -0.327, 0.648)))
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
                (shoulder + Vector((-side * 0.047, 0, 0.049)), 0.031)
                if pose == "at_rest"
                else (shoulder + Vector((-side * 0.035, 0, 0.043)), 0.047),
                *([(shoulder + Vector((-side * 0.021, 0, 0.023)), 0.067)] if pose == "at_rest" else []),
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
            vertical if braced else (Vector((1, 0, 0)) if pose == "at_rest" else (cos(turn), sin(turn), 0)),
            side,
            gesture="brace"
            if braced
            else ("grip" if pose == "vigil" and side == 1 else ("rest" if eased else None)),
        )
    if finery:
        chain(m, drop)
    rigged = {pieces[s]: bone for s, bone in arms.items()}
    if neck:
        rigged.update({portrait: neck, crown: neck})
    for part in dict.fromkeys((m, portrait, *rigged) if look is None and standing_fit is None else (m, *rigged)):
        obj = part.build()
        obj.location = xyz
        obj.rotation_euler.z = yaw
        obj.scale = (height / 1.69,) * 3
        if eased and part is m:
            obj["sole_marks"] = soles
        if part in rigged:
            from movement import bind

            bind(obj, rigged[part])
