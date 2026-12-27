"""Climb to the guest house and follow the alchemist along the colonnade."""

from math import cos, sin, tau
from random import Random

import bpy
from mathutils import Vector

from craft import hall, stone_lamp
from garden import valley, tree, blades, flowers
from garment import smooth
from geometry import Model, light
from guest_room import H, guest_room
from hill_path import hill_path
from inspections import examine
from lotus_heights import medicinal, stand, ranges, high_pool
from movement import bind, clip, joint, FPS
from peach_storm import petals
from pilgrim import END, MARK, STILL, PROBE, pair
from replay_camera import moves, dolly
from stonework import boulder

TIMES = tuple(i / FPS for i in range(1 + round(END * FPS)))


def landscape(p, rng):
    m = Model("Yaochi | southern ridge")
    ranges(m, rng)
    valley(m, p, -83, 101, rng, width=73, rise=7.19, apron=18.422)
    # The house is set on the upper pool, leaving room for the waterfall
    # beyond the round window, and the shoulder of the long approach.
    for q, (x, y, z) in enumerate(m.points):
        # Only grade the thin riverbank under the shelf, never the peaks.
        if 37.61 < y < 60.79 and abs(x) < 9.22 and H - 1.1 < z <= H:
            m.points[q] = (x, y, H - 3.17)
    high_pool(m, rng, 0.137, 47.918, H - 0.821)
    # The central road is continuous at the open threshold.
    m.panel("quartz", (0, 11.33, H - 0.286), (7.172, 14.66, 0.572), spacing=0.567)
    m.box("brick", (0, 11.33, H - 1.476), (7.098, 14.599, 1.947))
    for s in (-1, 1):
        hill = p.edge(-8, s) + s * 17.611
        m.box("brick", (hill, -8, H - 3.614), (11.326, 11.931, 6.291))
        hall(m, (hill, -8, H - 0.413), 10.144, 10.413, 4.762, timber="walnut", roof_key="celadon", lit=True)
        for j in range(141):
            y = rng.uniform(-57, -0.133)
            if -29 < y < -11 and s > 0:
                x = rng.uniform(7.246, 12.117)
            else:
                x = p.edge(y, s) + s * rng.uniform(0.879, 6.831)
            z = p.elevation(y) - 0.381
            r = rng.uniform(0.093, 0.737)
            boulder(
                m,
                rng.choice(("shale", "moss", "earth", "fern")),
                (x, y, z - 0.04),
                (r * 1.297, r * 0.924, r),
                rng,
                sides=7,
            )
            blades(m, (x + r * 0.413, y, z), rng.uniform(0.29, 0.938), rng, stems=9)
            if j % 7 == 0:
                medicinal(m, (x + r * 0.621, y, z + 0.021), rng.uniform(0.617, 1.141), rng)
        for j in range(12):
            y = -52 + j * 6.961
            x = p.edge(y, s) + s * rng.uniform(3.369, 6.347)
            if -29 < y < -10 and s > 0:
                x = 9.364
            if y > 3:
                x = s * rng.uniform(9.75, 13.39)
            z = p.elevation(y) - 0.361
            if j % 3 == 1:
                stand(m, x, y, z, rng)
            else:
                species = "peach" if (j + int(s > 0)) % 3 == 2 else "pine"
                tree(m, (x, y, z), rng.uniform(4.11, 8.39), rng, species=species, full=True)
        for j in range(10):
            y = -51.45 + j * 5.87
            x = p.edge(y, s) + s * 1.201
            if s > 0 and -30 < y < -11:
                x = 7.674
            z = p.elevation(y)
            m.lathe("shingle", (x, y, z - 0.672), [(0.393, 0), (0.411, 0.527), (0.344, 0.683)], sides=13)
            stone_lamp(m, x, y, z + 0.01, 0.747, lit=j % 2 == 1)
    m.build()


def paddock(m, s, rng):
    """Interrupted lines of flowering herbs. A few clumps have seeded
    onto the paving at the two landings, just out of the footpath."""
    for j in range(4):
        y = 5.293 + j * 3.483
        x = 5.837 * s
        m.panel("moss", (x, y, H - 0.337), (4.463, 3.334, 1.097), spacing=0.39)
        m.panel("earth", (x, y, H + 0.193), (4.311, 3.139, 0.141), spacing=0.47)
        for k in range(18):
            a = x + rng.uniform(-1.989, 1.986)
            b = y + rng.uniform(-1.439, 1.343)
            size = rng.uniform(0.477, 1.391)
            medicinal(m, (a, b, H + 0.247), size, rng)
            blades(m, (a + 0.041, b + 0.132, H + 0.219), 0.629 * size, rng, stems=11)
            if k % 4 == 2:
                flowers(m, (a - 0.21, b - 0.107, H + 0.251), rng, heads=5)
        for k in range(9):
            v = y + (k - 4) * 0.367
            u = s * (3.573 + rng.uniform(-0.074, 0.127))
            boulder(m, "moss", (u, v, H + 0.047), (0.171, 0.357, 0.26), rng, sides=9)
            blades(m, (u, v, H + 0.106), rng.uniform(0.279, 0.761), rng, stems=9)
        if j in (1, 2):
            b = y + 0.471
            u = s * (2.717 if s < 0 else 3.071)
            m.lathe(
                "celadon",
                (u, b, H),
                [
                    (0.187, 0),
                    (0.257, 0.063),
                    (0.291, 0.317),
                    (0.337, 0.349),
                    (0.334, 0.391),
                    (0.299, 0.396),
                    (0.283, 0.321),
                ],
                sides=32,
            )
            m.hoop("gold", (u, b, H + 0.379), 0.335, 0.004, sides=29)
            m.lathe("earth", (u, b, H + 0.304), [(0.285, 0), (0.291, 0.043)], sides=28)
            medicinal(m, (u, b, H + 0.337), 1.39 if s < 0 else 1.18, rng, close=True)


def scrutiny(p, rng):
    """A cool wave passes the brow and is lost in the bamboo behind
    him. The ankles and hips maintain the same walking cadence."""
    for layer in range(3):
        offset = 0.193 * layer
        center = Vector((4.846, -22.47, 10.41))
        m = Model(f"Awareness | fine ripple {layer}")
        for j in range(6):

            def point(t):
                a = j * tau / 6 + t * 0.756
                r = 1.101 + 0.044 * layer + 0.062 * sin(7.14 * t + j)
                return center + Vector((r * cos(a), 0.136 * sin(4.45 * t) + 0.117 * t, r * sin(a)))

            m.cable("sealBlue", [point(i / 28) for i in range(29)], 0.0033, sides=6, end_radius=0.00047)
        for j in range(102):
            a = rng.random() * tau
            r = rng.uniform(0.786, 1.36)
            q = center + Vector((r * cos(a), rng.uniform(-0.26, 0.26), r * sin(a)))
            size = rng.uniform(0.0018, 0.0079)
            m.cushion("dew" if j % 2 else "sealBlue", q, (size, size * 1.913, size), sides=5, loops=3)
        first = PROBE - 1.781 + offset
        last = PROBE + 1.083 + offset
        keys = []
        for t in TIMES:
            u = smooth(first, last, t)
            y = -15.766 - 11.271 * u
            h = p.elevation(y) + 1.45
            keys.append((t, Vector((center.x, y, h)) - center, (0, 1.037 * u + 0.88 * layer, 0)))
        joint_name = f"Awareness | pass {layer}"
        carrier = joint(joint_name, center, keys, appearance=(first, first + 0.663, last - 0.76, last))
        bind(m.build(), carrier)


def garden_lenses():
    examine("visit", (0.116, -21.797, 10.927), (4.33, -16.761, 10.413), 38.311)
    examine("garden", (-1.817, 8.664, H + 1.241), (-2.657, 9.236, H + 1.115), 35.161)
    examine("room", (2.971, 28.981, H + 1.76), (3.573, 30.319, H + 1.098), 49.62)
    dolly(
        "visit",
        moves(
            (0, (2.381, -21.104, 9.779), (4.814, -24.574, 9.911), 32.47),
            (1.761, (4.019, -21.782, 10.132), (4.786, -23.48, 10.241), 22.971),
            (3.327, (5.518, -21.093, 10.556), (4.971, -22.273, 10.493), 24.063),
            (4.29, (6.157, -20.276, 10.891), (4.966, -21.548, 10.684), 25.867),
            (5.826, (6.321, -18.47, 10.696), (4.871, -20.173, 10.659), 29.629),
            (7.147, (5.758, -17.29, 10.812), (4.669, -18.653, 10.672), 31.367),
            (8.629, (5.819, -16.311, 10.892), (4.667, -17.067, 10.766), 41.061),
            (10.067, (6.269, -16.116, 10.914), (3.827, -16.057, 10.723), 42.419),
            (11.761, (4.712, -18.982, 10.689), (3.799, -15.931, 10.582), 33.287),
            (13.175, (4.171, -16.937, 10.871), (2.947, -15.376, 10.746), 25.731),
            (END, (3.484, -14.177, 11.039), (4.726, -16.463, 10.698), 33.741),
            turn=True,
        ),
    )


def yaochi_garden(p, rng):
    clip(END, MARK, 14.91, still=STILL)
    bpy.context.scene["mist_bank"] = [-9.541, 19.017, 5.691, 0.0464]
    landscape(p, rng)
    hill_path(p, rng)
    beds = Model("Yaochi | rare herbs along the path")
    for s in (-1, 1):
        paddock(beds, s, rng)
    petals(beds, ((-7.57, 7.27), (-31.0, 16.0), (H - 0.37, H + 4.33)), 264, rng)
    beds.build()
    light("Yaochi | sky through the pass", (3.72, -17.116, 12.317), 1.353, color=(0.628, 0.937, 0.779))
    guest_room(Random("Yaochi | guest"))
    pair(p)
    scrutiny(p, rng)
    garden_lenses()


def offering_lenses(stop):
    examine("silk", (-2.206, -33.927, 14.316), (-4.411, -31.939, 13.715), 46.18)
    examine("procession", (2.711, -0.367, 14.883), (3.884, -1.527, 14.712), 40.671)
    examine("scent", (3.393, 10.581, 15.191), (3.917, 10.541, 14.683), 18.716)
    interval = 7.5
    rail = moves(
        (0, (1.163, -1.413, 16.581), (0.003, 1.331, 0.007), 43.941),
        (1.719, (1.997, -1.913, 15.219), (0.0, 0.263, 0.034), 44.117),
        (3.093, (2.948, -1.227, 14.946), (0.0, -0.167, 0.283), 35.461),
        (4.051, (2.907, -0.741, 14.719), (0.0, 0.0, 0.043), 36.223),
        (4.874, (2.53, 0.196, 14.698), (0.0, -0.073, 0.079), 40.119),
        (5.841, (1.966, 0.763, 15.014), (0.0, -0.133, 0.196), 37.413),
        (6.473, (1.497, 0.611, 15.41), (0.037, -0.209, 0.071), 38.923),
        (interval, (1.281, 0.819, 15.417), (0.271, 0.296, -0.089), 40.13),
    )

    def on_bearer(t, scene):
        eye, offset, lens = rail(t, scene)
        furnace = scene.objects["Danyun | bronze vessel placement"].matrix_world.translation
        # Rise above the near guide before moving to the furnace.
        eye.z += 1.33 * smooth(0.21, 0.966, t) * (1 - smooth(1.614, 2.87, t))
        return eye, furnace + Vector(offset), lens

    dolly("procession", on_bearer, span=(0, interval))
    arrival = moves(
        (0, (1.241, 9.073, 15.281), (4.163, 4.519, 14.519), 41.243),
        (interval, (1.241, 9.073, 15.281), (4.163, 4.519, 14.519), 41.243),
        (8.687, (1.396, 9.78, 15.918), (4.368, 5.431, 14.578), 45.862),
        (10.287, (2.051, 10.421, 15.886), (3.953, 6.351, 14.565), 34.711),
        (11.747, (2.34, 10.671, 15.237), (3.897, 8.527, 14.632), 38.347),
        (12.531, (2.321, 10.667, 14.913), (3.936, 9.693, 14.693), 37.37),
        (13.637, (2.668, 10.314, 14.969), (3.978, 10.612, 14.789), 34.077),
        (14.619, (3.166, 10.47, 15.023), (3.961, 10.561, 14.753), 29.173),
        (15.537, (3.379, 10.499, 15.138), (3.924, 10.544, 14.727), 22.441),
        (16.364, (3.441, 10.542, 15.213), (3.918, 10.549, 14.681), 14.816),
        (16.907, (3.456, 10.581, 15.234), (3.923, 10.54, 14.676), 13.847),
        (17.971, (3.294, 10.246, 15.131), (3.913, 10.957, 15.068), 34.817),
        (19.161, (3.319, 10.261, 15.141), (3.974, 10.981, 15.029), 28.547),
        (stop, (3.389, 10.221, 15.156), (3.991, 10.961, 15.027), 28.717),
        turn=True,
    )

    def on_lid(t, scene):
        # Track along the central aisle between the moving attendants.
        # Return to the left only after the procession comes to rest.
        eye, target, lens = arrival(t, scene)
        eye = Vector(eye)
        eye.x += 1.269 * smooth(8.374, 10.171, t) * (1 - smooth(12.019, 13.467, t))
        eye.z += 0.421 * smooth(8.337, 10.473, t) * (1 - smooth(12.187, 13.473, t))
        return eye, target, lens

    dolly("scent", on_lid, span=(interval, stop))


def causeway(p, rng):
    from crossings import lotus

    m = Model("Yaochi | high valley and water gardens")
    ranges(m, rng)
    valley(m, p, -81, 93, rng, width=73, rise=6.891, apron=23)
    for k, (x, y, z) in enumerate(m.points):
        if -61.241 < y < 18.762 and abs(x) < 23.738 and 10.947 <= z <= 13.945:
            m.points[k] = (x, y, 9.314 + z * 0.064)
        if 35.91 < y < 62.87 and abs(x) < 10.39 and 12.1 < z <= 14.44:
            m.points[k] = (x, y, 10.174)
    m.panel("pond", (0, -25.713, 11.661), (43.232, 70.91, 0.337), spacing=0.749)
    for side in (-1, 1):
        for j in range(64):
            y = -58.931 + j * 1.11
            a = rng.uniform(1.121, 2.383)
            x = side * rng.uniform(18.367, 22.873)
            boulder(m, "moss" if j % 4 == 2 else "shale", (x, y, 11.011), (a * 1.34, a, 1.519 * a), rng, sides=13)
            if j % 7 == 4:
                tree(m, (x, y, 11.196 + a * 0.611), rng.uniform(6.0, 9.13), rng, species="willow", full=False)
        for j in range(4):
            y = -51.417 + j * 17.621
            x = side * rng.uniform(13.69, 16.814)
            boulder(m, "moss", (x, y, 11.841), (4.17, 4.23, 2.091), rng, sides=21)
            stand(m, x, y, 13.31, rng)
        for j in range(62):
            y = rng.uniform(-52.4, 7.6)
            x = p.edge(y, side) + side * rng.uniform(1.83 if y < -22 else 8.273, 11.783)
            if x < 0 and -36 < y < -28:
                x -= 6.71
            lotus(m, (x, y, 11.831), rng.uniform(0.771, 1.67), rng)
        for j in range(14):
            y = 12.616 + j * 3.791
            x = side * rng.uniform(11.736, 21.03)
            boulder(m, "moss", (x, y, 12.491), (2.116, 3.217, 1.671), rng, sides=12)
            if j % 3 == 1:
                tree(m, (x, y, 13.291), rng.uniform(5.714, 8.317), rng, species="pine", full=False)
            for k in range(3):
                medicinal(m, (x + side * k * 0.46, y + 1.3, 13.371), rng.uniform(0.713, 1.11), rng)
    high_pool(m, rng, 0.341, 46.321, 12.87)
    m.build()


def yaochi_elixir(p, rng):
    from long_gallery import long_gallery
    from spring_bath import changing
    from offering import present, END as duration, STILL as rest, MARK as origin

    clip(duration, origin, 26.77, still=rest)
    bpy.context.scene["mist_bank"] = [-48.713, -22.661, 4.716, 0.0183]
    causeway(p, rng)
    changing(Random("Yaochi | bath"))
    long_gallery(p, rng)
    present(p)
    offering_lenses(duration)
