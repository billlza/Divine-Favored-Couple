"""Standing ranks outside the walk corridor, in metres. Reserve fitted
faces and fingers for the foreground. Individuals share material batches,
but keep their own posture, hem, sash, hands and hair ornaments.
"""

from math import tau, sin, cos
from mathutils import Vector

COMMON = (
    "elm",
    "teal",
    "ink",
    "indigo",
    "mulberry",
    "sandFlax",
    "hemp",
    "peacockCloth",
    "deepBand",
    "moonFlax",
    "linen",
)
UP = Vector((0, 0, 1))


def standing(m, origin, yaw, rng, *, coat=None, trim=None, hats=True, pilgrim=False, sword=False, middle=False, hairpin=False):
    p = Vector(origin)
    height = rng.uniform(0.899, 1.099)
    width = rng.uniform(0.824, 1.137)
    x = Vector((cos(yaw), sin(yaw), 0)) * width
    d = Vector((sin(yaw), -cos(yaw), 0))
    h = UP * height
    skin = "tanned" if rng.random() < 0.47 else "skin"
    cloth = coat or rng.choice(COMMON)
    sash = trim or rng.choice(("teal", "sandFlax", "bronze", "ink", "silver"))
    lean = rng.uniform(-0.059, 0.109)
    head = rng.uniform(-0.619, 0.517)
    turn = Vector((sin(yaw + head), -cos(yaw + head), 0))
    across = Vector((cos(yaw + head), sin(yaw + head), 0))
    hip = p + h * 0.961
    shoulder = p + h * 1.331 + d * lean
    # One continuous robe with a slightly irregular lower edge.
    last = None
    phase = rng.random() * tau
    density = 24 if middle else 13
    for key, depth, z, w in (
        (cloth, 0.19, 0.083, 0.267),
        (sash, 0.19, 0.123, 0.259),
        (cloth, 0.146, 0.76, 0.192),
        (cloth, 0.107, 0.937, 0.149),
        (sash, 0.117, 1.016, 0.153),
        (cloth, 0.116, 1.302, 0.218),
        (cloth, 0.072, 1.415, 0.087),
    ):
        ring = []
        for j in range(density):
            a = tau * j / density
            f = 1 + 0.081 * sin(5 * a + phase + 0.73 * z)
            centre = p + h * z + d * (lean * max(0, z - 1) * 2.56)
            ring.append(m.point(centre + f * (x * w * cos(a) - d * depth * sin(a))))
        if last:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(last)))
            m.join(key, last, ring)
        last = ring
    m.face(cloth, *last)
    neck = shoulder + h * 0.081
    m.pole(skin, neck - h * 0.045, neck + h * 0.116, 0.056, 0.059, 6)
    face = neck + h * 0.137 + turn * 0.023
    # Retain the fitted face and sleeve at both hem densities. In a
    # first-person walk even the back row can come close to the lens.
    middle_face(m, face, yaw + head, across, turn, h, skin, phase)
    cap = face + h * 0.164 - turn * 0.029
    if hats and rng.random() < 0.273:
        m.lathe("sandFlax", cap - h * 0.103, [(0.276, 0), (0.284, 0.017), (0.074, 0.139), (0.011, 0.147)], sides=13)
        m.pole("deepBand", cap + h * 0.031, cap + h * 0.059, 0.082, 0.047, 9)
    else:
        m.cushion("hair", cap, (0.057, 0.057, 0.065), loops=3, sides=6)
        if rng.random() > 0.39:
            m.pole(sash, cap + 0.124 * across, cap - 0.137 * across, 0.007, 0.005, 5)
    if hairpin:
        fall = rng.uniform(.491, .856)
        ribbon = rng.choice(("teal", "cerise", "silver", "indigo"))
        root = face - turn * .096 + h * .053
        path = [root, root - turn * .047 - h * .117,
                neck - d * .19 - h * .117, neck - d * (.21 + lean) - h * .271,
                neck - d * (.214 + lean) - h * fall + across * (.113 * sin(phase))]
        m.cable("hair", path, .061 * width, sides=7, end_radius=.014)
        m.pole("silver", cap - .117 * across, cap + .113 * across, .0043, .0031, 5)
        m.cushion(ribbon, cap + .11 * across, (.021, .017, .019), sides=7, loops=4)
        m.cable(ribbon, [cap + .109 * across, cap + .117 * across - .097 * h,
                         cap + .127 * across - .219 * h], .006, sides=4)
        for side in (-1,1):
            jewel = face + across * (.089 * side) - turn * .017
            m.cable("silver",[jewel-h*.023,jewel-h*.067,jewel+turn*.01-h*.089], .0024,sides=4)
            m.cushion(ribbon,jewel+turn*.01-h*.089,(.005,.006,.013),loops=4,sides=7)
        bow = hip + d * .123
        m.hoop("bronze", bow, .027, .004, sides=11)
        for sign in (-1,1):
            m.cable(ribbon,[bow,bow+d*.044+x*.037*sign-h*.131,
                bow+d*.079+x*.057*sign-h*(.373+.08*sin(phase+sign))],.012,sides=4,end_radius=.006)
    salute = rng.random() < 0.28 or (not hats and not hairpin)
    speaking = hairpin and not salute and rng.random() < .41
    for s in (-1, 1):
        shoe = p + x * (s * 0.119) + h * 0.051 + d * (0.042 + 0.033 * s)
        m.cushion("ink", shoe, (0.064, 0.143, 0.053 * height), loops=3, sides=6, yaw=yaw)
        elbow = p + x * (s * 0.245) + h * 1.107 + d * (0.087 + lean)
        wrist = (
            hip + d * (0.309 + lean) + s * x * 0.064 + h * 0.14
            if salute
            else p + x * (s * 0.263) + d * 0.131 + h * 0.879
        )
        if speaking and s == (1 if head > 0 else -1):
            wrist = hip + d * (.334 + lean) + s * x * .207 + h * (.233 + .117 * sin(phase))
        meeting_sleeve(m, shoulder + x * (s * 0.147), elbow, wrist, cloth, sash, skin, phase + s)
        m.pole(sash, neck + x * (s * 0.068), shoulder + d * 0.138 + x * (s * 0.041) - h * 0.166, 0.017, 0.009, 5)
    if sword or (pilgrim and rng.random() < 0.21):
        back = hip - d * 0.194
        blade = h * 0.94 + x * 0.427
        m.pole("ink", back - blade * 0.438, back + blade * 0.521, 0.033, 0.027, 6)
        grip = back + 0.527 * blade
        m.pole("bronze", grip + 0.084 * x - 0.033 * h, grip - 0.084 * x + 0.033 * h, 0.014, 0.016, 6)
        m.pole("teal", grip, grip + blade * 0.206, 0.017, 0.014, 6)
    elif pilgrim and rng.random() < 0.4:
        m.cushion("hemp", shoulder - d * 0.193 - h * 0.094, (0.164, 0.121, 0.172), yaw=yaw, loops=4, sides=7)
        m.pole("elm", shoulder - d * 0.187 - 0.267 * x, shoulder - d * 0.187 + 0.267 * x, 0.044, 0.046, 7)


def middle_face(m, centre, a, u, v, w, skin, phase):
    """The next rank needs a chin, temples and eyes. Keep it on a single
    compact radial grid, with the cheek and lips in the skin pigment.
    """
    rows = (
        (-0.106, 0.021, 0.041, 0.027),
        (-0.094, 0.047, 0.064, 0.019),
        (-0.067, 0.063, 0.079, 0.011),
        (-0.043, 0.071, 0.084, 0.009),
        (-0.015, 0.078, 0.088, 0.006),
        (0.012, 0.08, 0.089, 0.004),
        (0.037, 0.081, 0.096, 0.002),
        (0.063, 0.079, 0.09, -0.003),
        (0.093, 0.069, 0.076, -0.007),
        (0.114, 0.047, 0.056, -0.013),
        (0.124, 0.013, 0.019, -0.018),
    )
    wide = 1 + 0.084 * sin(phase)
    last = None
    for z, r, b, front in rows:
        band = []
        for k in range(18):
            q = tau * k / 18
            x = r * wide * sin(q)
            size = cos(q)
            plane = b * size + front
            if size > 0.41:
                plane -= 0.005 * max(0, 1.0 - abs(z - 0.01) * 23.0) * max(0, 1.0 - abs(abs(x) - 0.027) * 49.0)
            position = centre + u * x + v * plane + w * z
            index = m.point(position)
            if -0.05 < z < 0 and size > 0.637:
                m.paint[index] = (0.537, 0.226, 0.164, 0.328)
            band.append(index)
        if last:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(band)))
            m.join(skin, last, band)
        else:
            m.face(skin, *reversed(band))
        last = band
    m.face(skin, *last)
    # The hair wraps over the crown and returns behind the ear.
    last = None
    for j in range(7):
        row = []
        for k in range(20):
            q = tau * k / 20
            angle = (0.471 * cos(q) - 0.172 + 0.081 * sin(3 * q + phase)) * (1 - j / 6) + 1.493 * j / 6
            q += 0.731 * j / 6
            point = (
                centre
                + u * (0.092 * wide * sin(q) * cos(angle))
                + v * (0.108 * cos(q) * cos(angle) - 0.018)
                + w * (0.028 + 0.131 * sin(angle))
            )
            row.append(m.point(point))
        if last:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(row)))
            m.join("hair", last, row)
        last = row
    m.face("hair", *last)
    m.cushion(skin, centre + v * 0.093 - w * 0.018, (0.013, 0.014, 0.029), loops=4, sides=7, yaw=a)
    m.cushion(skin, centre + v * 0.101 - w * 0.037, (0.016, 0.013, 0.011), loops=4, sides=6, yaw=a)
    for s in (-1, 1):
        side = u * s * wide
        m.cushion(skin, centre + side * 0.078 - w * 0.011, (0.011, 0.015, 0.026), loops=4, sides=6, yaw=a)
        eye = centre + side * 0.031 + w * 0.005 + v * 0.085
        m.cushion("linen", eye, (0.014, 0.004, 0.0053), loops=3, sides=8, yaw=a)
        m.cushion("hair", eye + v * 0.003, (0.0061, 0.003, 0.0056), loops=3, sides=6, yaw=a)
        for y, z, r in ((0.089, 0.011, 0.0016), (0.095, 0.024, 0.003)):
            m.cable(
                "hair",
                [
                    centre + side * x + v * (y + depth) + w * (z + dz)
                    for x, depth, dz in (
                        (0.014, 0.002, -0.002),
                        (0.031, -0.002, 0.001),
                        (0.043, -0.008, 0.001),
                        (0.052, -0.016, -0.004),
                    )
                ],
                r,
                sides=4,
                end_radius=0.00091,
            )
    m.cable(
        "warmred",
        [
            centre + u * x + v * (0.093 - abs(x) * 0.132) - w * (0.061 - abs(x) * 0.056)
            for x in (-0.02, -0.008, 0, 0.008, 0.02)
        ],
        0.00241,
        sides=4,
    )


def meeting_sleeve(m, shoulder, elbow, wrist, cloth, sash, skin, phase):
    """Connect the forearm to the upper sleeve with a loose curved fold."""
    shaft = (wrist - elbow).normalized()
    reach = (elbow - shoulder).normalized()
    across = reach.cross(shaft)
    if across.length < 0.03:
        across = reach.orthogonal()
    across.normalize()
    last = None
    for centre, tilt, r, sag, pigment in (
        (shoulder, 0.0, 0.057, 0.011, cloth),
        (shoulder.lerp(elbow, 0.29), 0.0, 0.091, 0.018, cloth),
        (shoulder.lerp(elbow, 0.73), 0.171, 0.096, 0.027, cloth),
        (elbow, 0.5, 0.089, 0.044, cloth),
        (elbow.lerp(wrist, 0.364), 0.839, 0.091, 0.048, cloth),
        (elbow.lerp(wrist, 0.83), 1.0, 0.105, 0.067, cloth),
        (wrist, 1.0, 0.103, 0.071, sash),
        (wrist - shaft * 0.014, 1.0, 0.077, 0.052, sash),
        (wrist - shaft * 0.029, 1.0, 0.029, 0.001, "deepBand"),
    ):
        axis = reach.lerp(shaft, tilt).normalized()
        cross = axis.cross(across)
        row = []
        for j in range(16):
            a = tau * j / 16
            radius = r * (1 + 0.051 * sin(5 * a + phase))
            towards = across * cos(a) + cross * sin(a)
            row.append(m.point(centre + towards * radius - UP * sag * (1 - 0.667 * towards.z)))
        if last:
            m.smooth.extend(range(len(m.faces), len(m.faces) + len(row)))
            m.join(pigment, last, row)
        last = row
    m.pole(skin, wrist - shaft * 0.032, wrist + shaft * 0.038, 0.027, 0.03, 9)
    m.cushion(skin, wrist + shaft * 0.047, (0.037, 0.036, 0.039), loops=4, sides=7)
