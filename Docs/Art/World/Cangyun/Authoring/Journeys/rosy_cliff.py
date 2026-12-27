"""Luoxia Peak. Three disciples laid on the cliff, four elders behind
their master. The camera can stay on the path all the way to the stone lip.
"""

from math import sin, cos, tau
from random import Random
from mathutils import Vector
from garment import smooth
from jiange_house import eyes, Bearing, master, arm_path, hand_pose, lowered, elder
from movement import clip
from sect_pupils import recline
from geometry import Model, track, weather, light
from garden import tree, blades, fringe
from craft import hall, stone_lamp
from cliff_pines import ledges
from mountains import distant_grove, mesa, watershed
from stonework import boulder, cliff_path
from voyage import field
from inspections import examine
from replay_camera import moves, dolly

H = 10.751
END = 13.25
STILL = 5.25
SU = Vector((0.239, 25.947, H))
PATIENTS = ((-1.487, 23.829, -0.061), (0.057, 23.676, 0.131), (1.624, 23.641, -0.196))


def vigil(t):
    concern = smooth(0.514, 2.617, t) * (1 - smooth(4.279, 6.013, t))
    held = smooth(5.226, 6.316, t) * (1 - smooth(9.943, 11.613, t))
    turn = (
        0.327
        - 0.633 * smooth(1.172, 4.17, t)
        + 0.321 * smooth(4.431, 6.234, t)
        - 0.681 * smooth(7.41, 8.917, t)
        + 0.797 * smooth(9.814, 11.676, t)
    )
    check = smooth(9.091, 9.364, t) * (1 - smooth(9.418, 9.936, t))
    return Bearing(
        chest=(
            0.094 + 0.147 * concern - 0.066 * held + 0.01 * sin(3.23 * t),
            0.017 * sin(1.276 * t),
            0.433 * turn * smooth(0, 0.741, t),
        ),
        head=(0.381 + 0.077 * concern - 0.295 * held + 0.152 * check + 0.015 * sin(3.539 * t), -0.043 * turn, turn),
    )


def alarm(s, t, palm):
    def gesture(x, y, z, u, v):
        return hand_pose(s, x, y, z, (u * s, -1, v))

    reach = gesture(0.316, -0.434, 1.089, -0.317, -0.714)
    mid = gesture(0.409, -0.316, 1.029, 0.401, -0.441)
    raised = gesture(0.284, -0.383, 1.296, -0.454, 0.794)
    near = gesture(0.243, -0.317, 1.187, -0.619, -0.07)
    return arm_path(
        s,
        t,
        [
            (0.871, mid),
            (2.417, reach),
            (3.576, gesture(0.229, -0.469, 1.136, -0.371, -0.66)),
            (4.731, reach),
            (5.917, near if s < 0 else mid),
            (7.614, raised if s < 0 else lowered(s)),
            (8.179, near if s < 0 else mid),
            (9.293, gesture(0.293, -0.426, 1.223, 0.037, -0.19) if s < 0 else mid),
            (10.211, near if s < 0 else mid),
            (11.516, mid),
            (END, lowered(s)),
        ],
    )


def party():
    for i, (x, y, yaw) in enumerate(PATIENTS):
        recline(i, (x, y, H), yaw, END)
    phrases = (
        (5.97, 0.27, 0.181),
        (6.243, 0.217, 0.834),
        (6.57, 0.237, 0.29),
        (6.9167, 0.27, 1.0),
        (7.231, 0.213, 0.077),
        (7.56, 0.197, 0.827),
        (7.873, 0.159, 0.331),
        (8.16, 0.216, 0.614),
        (8.671, 0.27, 0.471),
        (8.9167, 0.197, 0),
        (9.174, 0.225, 0.631),
        (9.713, 0.329, 0.876),
        (10.073, 0.27, 0.179),
        (10.362, 0.264, 0.633),
        (10.641, 0.313, 0.13),
        (11.207, 0.193, 0.141),
    )
    brows = (
        (0, -0.417),
        (2.367, -0.657),
        (4.719, -0.36),
        (5.776, -0.446),
        (6.377, -0.697),
        (7.364, -0.894),
        (8.741, -0.716),
        (10.111, -0.872),
        (11.616, -0.753),
        (END, -0.534),
    )
    master(
        SU, END, vigil, alarm, blinks=[1.342, 3.791, 5.617, 8.421, 11.811], words=phrases, brows=brows, upset=True
    )
    rng = Random("Jiange.elders")
    for k in range(4):
        side = -1 if k < 2 else 1
        x = side * (1.744 if k in (1, 2) else 3.217)
        yaw = -side * (0.351 if abs(x) < 2 else 0.767)
        y = 26.541 if abs(x) < 2 else 25.477
        delay = 0.143 * k
        turn = [
            (t + delay if t and t < END else t, (pitch * cos(yaw), pitch * sin(yaw), angle * side))
            for t, pitch, angle in (
                (0, 0.166, -0.033),
                (2.713, 0.203, -0.051),
                (5.341, 0.187, 0.057),
                (7.916, 0.031, -0.224),
                (9.23, 0.091, -0.307),
                (11.214, 0.043, -0.139),
                (END, 0.163, -0.027),
            )
        ]
        face = listen(k, yaw) if k in (1, 2) else None
        elder(k, (x, y, H), yaw, rng, turn=turn, likeness=face)


def strata(m, p, rng):
    """The path widens into one ledge. Ripple only its outer cut so
    that the patients' contact plane stays level right up to the edge."""
    outline = [
        (-4.43, 2.73),
        (-7.48, 6.51),
        (-9.146, 12.747),
        (-8.574, 19.977),
        (-7.894, 24.373),
        (-4.836, 27.927),
        (-1.137, 28.513),
        (4.936, 27.711),
        (7.211, 24.467),
        (7.83, 19.353),
        (8.266, 13.611),
        (7.057, 6.41),
        (5.346, 2.73),
    ]
    outline.reverse()
    for i, (scale, height, thick) in enumerate(
        ((1.154, -5.437, 7.617), (1.077, -2.434, 3.66), (1.032, -0.737, 2.121), (1.0, -0.019, 0.963))
    ):
        corners = [(x * scale, 15.0 + (y - 15.0) * scale, H + height) for x, y in outline]
        m.slab("shale" if i % 2 else "rock", corners, H + height - thick, bevel=0.144)
    for x in range(-3, 3):
        for j in range(4):
            d = 22.676 + j * 1.381
            m.box("rock", (x * 1.907 + 0.954, d, H - 0.11), (1.902, 1.378, 0.22))
    for j in range(102):
        side = 1 if j % 2 else -1
        d = rng.uniform(3.1, 25.31)
        width = p.edge(min(d, 22), side)
        x = side * rng.uniform(max(5.11, abs(width) + 0.714), 7.17)
        r = rng.uniform(0.092, 0.721)
        boulder(m, "moss" if j % 9 == 0 else "rock", (x, d, H - 0.182), (r, r * 0.767, 0.661 * r), rng, sides=7)
        if j % 3:
            blades(m, (x + 0.137, d, H - 0.081), rng.uniform(0.267, 0.717), rng, stems=16)
    for x, d, h in (
        (-5.711, 8.821, 9.147),
        (6.061, 15.276, 12.271),
        (-6.861, 20.426, 8.627),
        (5.63, 22.371, 8.41),
        (-5.417, 25.618, 6.311),
    ):
        tree(m, (x, d, H - 0.301), h, rng, full=True, fine=True, species="maple" if d > 24 else "pine")


def ridge(p, rng):
    sky = Model("Luoxia | low cloud rolling between the shoulders")
    field(sky, "cloudSea", 259, 274, 127, 121, -8.31)
    watershed(
        rng, base=-46.0, radii=(74.0, 141.0, 261.0), heights=(67.0, 123.0, 192.0), terrain="spires", window=104.0
    )
    for j in range(22):
        a = j * tau / 22
        radius = rng.uniform(34.0, 73.0)
        x, d = cos(a) * radius, sin(a) * radius
        if abs(x) < 16:
            x += 23 if x > 0 else -23
        z = rng.uniform(1.41, 31.317)
        r = rng.uniform(5.613, 10.367)
        mesa(sky, (x, d, z), (r, 0.836 * r, z + 17.741), rng)
        if j % 4 == 0:
            pavilion_foot(sky, x, d, z - 0.254, 6.781, 5.719, Random(f"Luoxia.foot.{j}"))
            hall(sky, (x, d, z - 0.254), 6.781, 5.719, 3.671, roof_key="celadon")
        distant_grove(sky, (x, d, z - 0.157), 3.617, rng, 11)
    # The far range carries across the gap beyond the patients. A lower
    # shoulder leaves a strip of cool cloud between the nearer silhouettes.
    crowns = Random("Luoxia.far")
    for j, (x, y, z, w, h) in enumerate(
        (
            (-8.146, 43.818, 14.664, 6.55, 4.71),
            (12.266, 52.313, 22.73, 7.78, 5.33),
            (0.917, 68.347, 19.147, 9.137, 6.13),
            (-22.38, 67.631, 31.667, 12.17, 9.357),
            (4.117, 38.341, 4.736, 4.821, 3.761),
        )
    ):
        ledges(sky, x, y, z, w, h, crowns)
        distant_grove(sky, (x, y, z - 0.061), 2.916 if j != 1 else 3.817, crowns, 17)
        if j in (0, 1):
            tree(sky, (x + 0.327, y - 0.713, z - 0.511), 4.47, crowns, full=False)
        if j == 0:
            pavilion_foot(sky, x - 0.611, y + 0.351, z - 0.19, 4.733, 3.424, crowns)
            hall(sky, (x - 0.611, y + 0.351, z - 0.19), 4.733, 3.424, 2.74, roof_key="celadon", gate=True)
    sky.build()
    cliff = Model("Luoxia | the exposed ridge")
    cliff_path(cliff, p, -45, 3, rng, apron=1.913, depth=29.64, key="ridge")
    track(
        cliff,
        p,
        -45,
        22,
        columns=4,
        span=0.689,
        apron=0.451,
        bed="shale",
        keys=("rock", "stone", "grey", "quartz"),
        rng=rng,
    )
    fringe(cliff, p, -43, 18, rng, left=0.47, right=1.693, scale=0.57, density=5.119)
    for i in range(11):
        sign = 1 if i % 2 else -1
        y = -41.617 + 3.794 * i
        x = p.edge(y, sign) + sign * 1.337
        h = p.elevation(y)
        if i % 3:
            tree(cliff, (x, y, h - 0.327), rng.uniform(5.93, 10.79), rng, full=i % 3 == 1, fine=True)
        else:
            stone_lamp(cliff, x - sign * 0.574, y, h - 0.093, 1.17)
        for j in range(6):
            r = rng.uniform(0.061, 0.536)
            boulder(
                cliff,
                "rock",
                (x + sign * 0.161, y + 0.483 * j - 0.617, h - 0.226),
                (r, r * 0.9, r * 1.331),
                rng,
                sides=8,
            )
    strata(cliff, p, rng)
    weather(cliff, "petals", ((-7.04, 7.33), (6.736, 27.238), (H + 0.17, H + 8.273)), 336, 0.023, rng)
    cliff.build()
    # Amber light bouncing from the exposed face of the rock. The two
    # cooler contributions are openings in the canopy towards the sky.
    light("Cliff | reflected sun", (-1.061, 24.468, H + 2.381), 3.427, color=(1.0, 0.689, 0.441), landmark=True)
    light("Cliff | skylight", (1.897, 23.017, H + 3.61), 4.813, color=(0.561, 0.733, 1.0), landmark=True)
    light("Cliff | eastern rim", (1.71, 27.161, H + 2.793), 5.864, color=(1.0, 0.586, 0.38), landmark=True)
    light("Cliff | pine opening", (-2.981, 22.637, H + 2.613), 3.913, color=(0.453, 0.637, 1.0), landmark=True)


def rosy_cliff(p, rng):
    clip(END, (0.119, 24.112, H + 1.041), 8.914, still=STILL)
    ridge(p, rng)
    party()
    examine("guard", (-1.917, -31.866, 10.109), (-0.871, -21.459, 10.703), 39.65)
    examine("found", (1.193, 4.631, H + 2.276), (1.131, 6.23, H + 2.138), 18.175)
    examine("wounded", (-0.061, 19.991, H + 2.737), (0.037, 24.271, H + 0.844), 45.17)
    dolly(
        "wounded",
        moves(
            (0, (-0.061, 19.991, H + 2.737), (0.037, 24.271, H + 0.844), 45.17),
            (3.41, (0.381, 22.434, H + 1.627), (0.049, 24.054, H + 0.139), 46.113),
            (6.897, (0.183, 24.176, H + 1.253), (0.226, 25.87, H + 1.425), 27.43),
            (9.438, (-0.847, 25.079, H + 1.362), (0.217, 25.867, H + 1.563), 22.431),
            (END, (-0.173, 21.981, H + 2.199), (0.119, 24.627, H + 0.862), 51.744),
        ),
    )


def pavilion_foot(m, x, y, z, width, depth, rng):
    """Carry the outer ends of the sill beams back to the cliff."""
    for j in range(5):
        scale = 1.0 - 0.093 * j
        hz = z - 0.554 - j * 0.349
        m.box("shale", (x, y, hz - 0.173), ((width + 1.014) * scale, (depth + 0.799) * scale, 0.351))
    for side in (-1, 1):
        for row in (-1, 1):
            toe = Vector((x + side * (width * 0.458), y + row * depth * 0.446, z - 0.221))
            root = Vector((x + side * 0.69, y + row * 0.412, z - 2.62))
            m.pole("elm", root, toe, 0.171, 0.166, sides=9)
            m.pole("bronze", toe.lerp(root, 0.217), toe.lerp(root, 0.164), 0.186, sides=9)
            for j in range(5):
                point = root + Vector((0.43 * side, 0.163 * row, -j * 0.69))
                boulder(m, "ridge", point, (1.633, 0.994, 1.406), rng, sides=10, lean=0.091)


def listen(index, yaw):
    """Two older faces come into focus behind Su during his reply. Keep
    the same robes and greying hair as the walk across the bronze gate."""
    from dataclasses import replace
    from seated_portrait import Portrait, heads
    from movement import joint

    def fit(name, role, origin, neck, h):
        head = Portrait(name, role, origin, h)
        gray = (0.457, 0.462, 0.437) if head.man else (0.376, 0.392, 0.407)
        head.pattern = replace(
            head.pattern, skin=(0.423, 0.251, 0.172) if head.man else (0.54, 0.322, 0.227), hair=gray
        )
        heads.build(head, beard=head.man, headwear=not head.man)
        if head.man:
            tuft = next(p for p in head.pieces if p.name.endswith("sun-browned beard"))
            layer = tuft.data.color_attributes.active_color
            for v, sample in zip(tuft.data.vertices, layer.data, strict=True):
                weight = min(1, 0.77 * sample.color[0] / 0.043)
                sample.color = (*[amount * weight for amount in gray], sample.color[3])
                v.co.z -= 0.036 * smooth(h - 0.109, h - 0.128, v.co.z)
            tuft.data.update()
        bearing = joint(name + " | sight", origin, [(t, (0, 0, 0), (0, 0, yaw)) for t in (0, END)], parent=neck)
        beats = [1.816, 5.327, 8.661, 11.527] if index == 1 else [2.837, 6.293, 9.743, 12.631]
        head.attach(bearing, eyes(beats, END))

    return fit
